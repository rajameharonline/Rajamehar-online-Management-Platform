"""Real SnmpClient over UDP against an in-process pysnmp agent: v2c, v3 authPriv, wrong
credentials, walk boundaries and the full OLT probe + ONU read (`integrations.olt`)."""

from decimal import Decimal

import pytest

from integrations.olt import poll_device, probe, read_onus
from integrations.olt.base import OltError
from integrations.olt.profiles import DEFAULT_PROFILES, SYS_DESCR, SYS_OBJECT_ID
from integrations.olt.snmp import SnmpClient, validate_credential
from integrations.tests.snmp_agent import Oid, SnmpAgent

COLS = DEFAULT_PROFILES[0]["columns"]
V3 = {"user": "noc", "auth_key": "auth-secret-1", "priv_key": "priv-secret-1"}
V3_CRED = {
    "version": "3",
    "user": "noc",
    "auth_protocol": "sha256",
    "auth_key": "auth-secret-1",
    "priv_protocol": "aes",
    "priv_key": "priv-secret-1",
}


def olt_table():
    data = {
        SYS_DESCR: "V1600D8 V2.1.6R",
        SYS_OBJECT_ID: Oid("1.3.6.1.4.1.37950.1.1"),
        "1.3.6.1.4.1.37950.9.9": "after-the-table",  # must not leak into a column walk
    }
    rows = {(1, 1): ("VSOL0000AAAA", 1, -2135), (1, 2): ("VSOL0000BBBB", 1, -2860)}
    rows[(8, 64)] = ("VSOL0000CCCC", 2, -65535)
    for (port, idx), (serial, status, rx) in rows.items():
        sfx = f".{port}.{idx}"
        data[COLS["serial"] + sfx] = serial
        data[COLS["status"] + sfx] = status
        data[COLS["rx"] + sfx] = rx
        data[COLS["mac"] + sfx] = bytes.fromhex("0011223344" + f"{idx:02x}")
    return data


@pytest.fixture(scope="module")
def agent():
    with SnmpAgent(olt_table(), community="olt-ro", v3_user=V3) as a:
        yield a


def client(agent, cred):
    return SnmpClient("127.0.0.1", cred, port=agent.port, timeout=1.0, retries=0)


@pytest.mark.parametrize("cred", [{"community": "olt-ro"}, V3_CRED], ids=["v2c", "v3"])
def test_get_walk_and_full_onu_read(agent, cred):
    c = client(agent, cred)
    assert c.get(SYS_OBJECT_ID) == "1.3.6.1.4.1.37950.1.1"
    assert c.get("1.3.6.1.2.1.1.5.0") is None  # absent object
    serials = c.walk(COLS["serial"])
    assert serials == {"1.1": "VSOL0000AAAA", "1.2": "VSOL0000BBBB", "8.64": "VSOL0000CCCC"}

    result, profile = probe(c)
    assert (result.method, result.profile) == ("snmp", "vsol-epon")
    onus = {o.serial: o for o in read_onus(c, profile)}
    a = onus["VSOL0000AAAA"]
    assert (a.port_no, a.onu_index, a.status) == (1, 1, "online")
    assert a.rx_power_dbm == Decimal("-21.35") and a.mac == "00:11:22:33:44:01"
    c8 = onus["VSOL0000CCCC"]
    assert (c8.port_no, c8.onu_index, c8.status, c8.rx_power_dbm) == (8, 64, "offline", None)


@pytest.mark.parametrize(
    "cred",
    [{"community": "wrong"}, {**V3_CRED, "auth_key": "not-the-key"}],
    ids=["bad-community", "bad-v3-key"],
)
def test_wrong_credentials_fail_without_leaking_secret(agent, cred):
    c = client(agent, cred)
    with pytest.raises(OltError) as exc:
        c.get(SYS_OBJECT_ID)
    assert "wrong" not in str(exc.value) and "not-the-key" not in str(exc.value)
    assert "secret" not in repr(c) and "wrong" not in repr(c)


def test_validate_credential_rules():
    assert validate_credential({"community": "x"}) == {"version": "2c", "community": "x"}
    for bad, msg in [
        ({}, "no community"),
        ({"version": "1"}, "version"),
        ({"version": "3"}, "no user"),
        ({**V3_CRED, "auth_protocol": "rot13"}, "auth_protocol"),
        ({**V3_CRED, "priv_key": "short"}, "at least 8"),
        (
            {"version": "3", "user": "u", "priv_key": "12345678", "priv_protocol": "aes"},
            "needs auth",
        ),
    ]:
        with pytest.raises(OltError, match=msg) as exc:
            validate_credential(bad)
        assert "12345678" not in str(exc.value)
    # authNoPriv is allowed
    assert validate_credential({**V3_CRED, "priv_key": ""})["priv_protocol"] == ""


@pytest.mark.django_db
def test_poll_device_end_to_end_with_vault_v3_credential(agent, settings, monkeypatch):
    import json

    from apps.network.models import CredentialRef, Device

    settings.OLT_SNMP_PORT = agent.port
    monkeypatch.setenv("VAULT_OLT_V3", json.dumps(V3_CRED))
    cred = CredentialRef.objects.create(vault_key="olt_v3", kind="snmp")
    device = Device.objects.create(type="olt", name="O", mgmt_ip="127.0.0.1", credential=cred)
    result, readings = poll_device(device)
    assert result.profile == "vsol-epon" and len(readings) == 3
