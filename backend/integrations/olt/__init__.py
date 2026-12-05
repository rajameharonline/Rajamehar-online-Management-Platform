"""OLT polling: capability probe + SNMP ONU table read (PRD §5.2, §7 V-SOL EPON)."""

import re
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.utils.module_loading import import_string

from common.mac import normalize_mac
from common.secrets_store import MissingCredential, get_credential
from integrations.olt.base import OltError, OltUnsupported, OnuReading, ProbeResult
from integrations.olt.profiles import SYS_DESCR, SYS_OBJECT_ID, load_profiles

__all__ = ["OltError", "OltUnsupported", "OnuReading", "ProbeResult", "poll_device"]

_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def client_for(device):
    if not device.credential_id:
        raise OltError("OLT has no SNMP credential reference")
    try:
        cred = get_credential(device.credential.vault_key)
    except MissingCredential as exc:
        raise OltError("SNMP credential not found in vault") from exc
    community = cred.get("community")
    if not community:
        raise OltError("SNMP credential has no community")
    cls = import_string(settings.OLT_SNMP_CLIENT)
    return cls(device.mgmt_ip, community, port=settings.OLT_SNMP_PORT)


def probe(client) -> tuple[ProbeResult, dict | None]:
    """Pick a profile by sysObjectID, then prove it with a test walk of its serial column."""
    sys_oid = client.get(SYS_OBJECT_ID)
    if sys_oid is None:
        raise OltError("no SNMP response (sysObjectID)")
    descr = client.get(SYS_DESCR) or ""
    for profile in load_profiles():
        if sys_oid.startswith(profile["match_sysobjectid"].rstrip(".")) and client.walk(
            profile["columns"]["serial"]
        ):
            return ProbeResult("snmp", profile["name"], descr[:200]), profile
    return ProbeResult("cli", "", descr[:200]), None


def parse_power(raw: str | None, scale: str) -> Decimal | None:
    if not raw:
        return None
    m = _NUM.search(raw)
    if not m:
        return None
    try:
        value = Decimal(m.group())
        if "." not in m.group():
            value *= Decimal(scale)
    except InvalidOperation:
        return None
    if not Decimal("-50") <= value <= Decimal("10"):  # sentinel values like -65535 = no reading
        return None
    return value.quantize(Decimal("0.01"))


def _mac(raw: str | None) -> str:
    if not raw:
        return ""
    if raw.lower().startswith("0x"):
        raw = raw[2:]
    try:
        return normalize_mac(raw)
    except ValueError:
        return ""


def _text(raw: str | None) -> str:
    if raw and raw.lower().startswith("0x"):  # pysnmp shows non-printable OctetStrings as hex
        try:
            raw = bytes.fromhex(raw[2:]).decode("ascii", "ignore")
        except ValueError:
            pass
    return (raw or "").strip().strip("\x00").upper()


def read_onus(client, profile: dict) -> list[OnuReading]:
    cols = {name: client.walk(oid) for name, oid in profile["columns"].items()}
    n = profile["index_parts"]
    online = {v.lower() for v in profile["online_values"]}
    readings = []
    for suffix, raw_serial in cols["serial"].items():
        parts = suffix.split(".")[-n:]
        serial = _text(raw_serial)
        if len(parts) != 2 or not serial or not all(p.isdigit() for p in parts):
            continue
        status_raw = (cols.get("status", {}).get(suffix) or "").strip().lower()
        readings.append(
            OnuReading(
                port_no=int(parts[0]),
                onu_index=int(parts[1]),
                serial=serial[:64],
                status="online" if status_raw in online else "offline",
                mac=_mac(cols.get("mac", {}).get(suffix)),
                model=_text(cols.get("model", {}).get(suffix))[:50],
                rx_power_dbm=parse_power(cols.get("rx", {}).get(suffix), profile["power_scale"]),
                tx_power_dbm=parse_power(cols.get("tx", {}).get(suffix), profile["power_scale"]),
            )
        )
    return readings


def poll_device(device) -> tuple[ProbeResult, list[OnuReading]]:
    """Raises OltError (transport) or OltUnsupported (no adapter for this firmware)."""
    client = client_for(device)
    result, profile = probe(client)
    if profile is None:
        raise OltUnsupported(result.sys_descr or "unknown OLT firmware")
    return result, read_onus(client, profile)
