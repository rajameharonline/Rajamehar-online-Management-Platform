"""Minimal SNMP v2c/v3 client (pysnmp 7, asyncio API wrapped for sync Celery workers).
Only GET and a bounded bulk walk — the OLT adapter needs nothing else. Every failure becomes
`OltError` (a `DeviceUnavailable`, so the circuit breaker counts it); no community, key or
user secret is ever put in an error message.

Credential (vault JSON, see `validate_credential`):
  v2c: {"community": "..."}                      ("version": "2c" optional)
  v3:  {"version": "3", "user": "...", "auth_protocol": "sha256", "auth_key": "...",
        "priv_protocol": "aes", "priv_key": "..."}  (priv needs auth; keys >= 8 chars)"""

import asyncio

from integrations.olt.base import OltError

MAX_WALK_ROWS = 5000  # 8 PON x 64 ONU = 512 per column on a V1600D8; this is a runaway guard
AUTH_PROTOCOLS = {
    "md5": "USM_AUTH_HMAC96_MD5",
    "sha": "USM_AUTH_HMAC96_SHA",
    "sha224": "USM_AUTH_HMAC128_SHA224",
    "sha256": "USM_AUTH_HMAC192_SHA256",
    "sha384": "USM_AUTH_HMAC256_SHA384",
    "sha512": "USM_AUTH_HMAC384_SHA512",
}
PRIV_PROTOCOLS = {
    "des": "USM_PRIV_CBC56_DES",
    "aes": "USM_PRIV_CFB128_AES",
    "aes192": "USM_PRIV_CFB192_AES",
    "aes256": "USM_PRIV_CFB256_AES",
}


def validate_credential(cred: dict) -> dict:
    """Normalised copy of a v2c/v3 credential, or OltError naming only the bad field."""
    version = str(cred.get("version", "2c")).lower().removeprefix("v")
    if version in ("2", "2c"):
        if not cred.get("community"):
            raise OltError("SNMP v2c credential has no community")
        return {"version": "2c", "community": str(cred["community"])}
    if version != "3":
        raise OltError("SNMP credential version must be 2c or 3")
    out = {"version": "3", "user": str(cred.get("user") or "")}
    if not out["user"]:
        raise OltError("SNMP v3 credential has no user")
    for kind, table in (("auth", AUTH_PROTOCOLS), ("priv", PRIV_PROTOCOLS)):
        key = str(cred.get(f"{kind}_key") or "")
        proto = str(cred.get(f"{kind}_protocol") or "").lower()
        if key:
            if proto not in table:
                raise OltError(f"SNMP v3 {kind}_protocol must be one of {', '.join(table)}")
            if len(key) < 8:
                raise OltError(f"SNMP v3 {kind}_key must be at least 8 characters")
        out[f"{kind}_key"], out[f"{kind}_protocol"] = key, (proto if key else "")
    if out["priv_key"] and not out["auth_key"]:
        raise OltError("SNMP v3 privacy needs authentication too")
    return out


def _text(value) -> str:
    """Values as plain text; OIDs always numeric (pysnmp would render a MIB-resolved
    sysObjectID as "SNMPv2-SMI::enterprises.37950...", breaking prefix matching)."""
    if hasattr(value, "asTuple"):
        return ".".join(str(x) for x in value.asTuple())
    return value.prettyPrint()


def _oid(name) -> str:
    oid = name.get_oid() if hasattr(name, "get_oid") else name
    return ".".join(str(x) for x in tuple(oid))


class SnmpClient:
    def __init__(self, host: str, credential: dict, port: int = 161, timeout=2.0, retries=1):
        self.host = host
        self.port = port
        self._cred = validate_credential(credential)
        self.timeout = timeout
        self.retries = retries

    def __repr__(self) -> str:  # never show secrets in logs/tracebacks
        return f"SnmpClient({self.host}:{self.port}, v{self._cred['version']})"

    def _auth(self, hlapi):
        c = self._cred
        if c["version"] == "2c":
            return hlapi.CommunityData(c["community"], mpModel=1)
        return hlapi.UsmUserData(
            c["user"],
            authKey=c["auth_key"] or None,
            privKey=c["priv_key"] or None,
            authProtocol=(
                getattr(hlapi, AUTH_PROTOCOLS[c["auth_protocol"]])
                if c["auth_key"]
                else hlapi.USM_AUTH_NONE
            ),
            privProtocol=(
                getattr(hlapi, PRIV_PROTOCOLS[c["priv_protocol"]])
                if c["priv_key"]
                else hlapi.USM_PRIV_NONE
            ),
        )

    def get(self, oid: str) -> str | None:
        return asyncio.run(self._get(oid))

    def walk(self, oid: str) -> dict[str, str]:
        """{suffix-after-oid: value} for every row under `oid`."""
        return asyncio.run(self._walk(oid))

    async def _target(self, hlapi):
        try:
            return await hlapi.UdpTransportTarget.create(
                (self.host, self.port), timeout=self.timeout, retries=self.retries
            )
        except Exception as exc:
            raise OltError(f"SNMP transport error: {type(exc).__name__}") from exc

    async def _get(self, oid: str) -> str | None:
        from pysnmp.hlapi.v3arch import asyncio as hlapi

        engine = hlapi.SnmpEngine()
        try:
            err_ind, err_stat, _idx, binds = await hlapi.get_cmd(
                engine,
                self._auth(hlapi),
                await self._target(hlapi),
                hlapi.ContextData(),
                hlapi.ObjectType(hlapi.ObjectIdentity(oid)),
            )
        finally:
            engine.close_dispatcher()
        if err_ind:
            raise OltError(f"SNMP get failed: {err_ind}")
        if err_stat:
            return None  # e.g. noSuchName on v1-style agents
        value = binds[0][1]
        if value.__class__.__name__ in ("NoSuchObject", "NoSuchInstance", "EndOfMibView"):
            return None
        return _text(value)

    async def _walk(self, oid: str) -> dict[str, str]:
        from pysnmp.hlapi.v3arch import asyncio as hlapi

        engine = hlapi.SnmpEngine()
        rows: dict[str, str] = {}
        prefix = oid.rstrip(".") + "."
        try:
            async for err_ind, err_stat, _idx, binds in hlapi.bulk_walk_cmd(
                engine,
                self._auth(hlapi),
                await self._target(hlapi),
                hlapi.ContextData(),
                0,
                25,
                hlapi.ObjectType(hlapi.ObjectIdentity(oid)),
                lexicographicMode=False,
            ):
                if err_ind:
                    raise OltError(f"SNMP walk failed: {err_ind}")
                if err_stat:
                    break
                for name, value in binds:
                    full = _oid(name)
                    if not full.startswith(prefix):
                        return rows
                    rows[full[len(prefix) :]] = _text(value)
                if len(rows) >= MAX_WALK_ROWS:
                    break
        finally:
            engine.close_dispatcher()
        return rows
