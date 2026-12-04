"""FreeRADIUS adapter: writes the standard SQL schema (radcheck/radreply/radusergroup)
and sends a Disconnect-Request so suspensions take effect immediately."""

from pathlib import Path

from django.db import connections, transaction
from pyrad.client import Client
from pyrad.dictionary import Dictionary
from pyrad.packet import DisconnectACK, DisconnectRequest

from common.secrets_store import get_credential
from integrations.base import DeviceUnavailable, SubscriberState

DB = "radius"
SUSPENDED_GROUP = "suspended"
_DICT = Path(__file__).with_name("dictionary")


class RadiusProvisioner:
    name = "radius"

    def apply(self, device, state: SubscriberState) -> None:
        with transaction.atomic(using=DB), connections[DB].cursor() as cur:
            self._delete(cur, state.username)
            cur.execute(
                "INSERT INTO radcheck (username, attribute, op, value) VALUES (%s, %s, %s, %s)",
                [state.username, "Cleartext-Password", ":=", state.password],
            )
            reply = [("Mikrotik-Rate-Limit", state.rate_limit)]
            if state.static_ip:
                reply.append(("Framed-IP-Address", state.static_ip))
            for attr, value in reply:
                cur.execute(
                    "INSERT INTO radreply (username, attribute, op, value) VALUES (%s, %s, %s, %s)",
                    [state.username, attr, "=", value],
                )
            group = state.profile if state.enabled else SUSPENDED_GROUP
            cur.execute(
                "INSERT INTO radusergroup (username, groupname, priority) VALUES (%s, %s, %s)",
                [state.username, group, 1],
            )
        if not state.enabled and device is not None:
            self.disconnect(device, state.username)

    def remove(self, device, username: str) -> None:
        with transaction.atomic(using=DB), connections[DB].cursor() as cur:
            self._delete(cur, username)
        if device is not None:
            self.disconnect(device, username)

    @staticmethod
    def _delete(cur, username: str) -> None:
        for table in ("radcheck", "radreply", "radusergroup"):
            cur.execute(f"DELETE FROM {table} WHERE username = %s", [username])  # noqa: S608

    def disconnect(self, device, username: str) -> None:
        """RFC 5176 Disconnect-Request to the NAS. NAK (no session) is not an error."""
        if not device.radius_credential:
            return
        secret = get_credential(device.radius_credential.vault_key)["secret"].encode()
        client = Client(
            server=device.mgmt_ip, secret=secret, dict=Dictionary(str(_DICT)), timeout=3, retries=2
        )
        pkt = client.CreateCoAPacket(code=DisconnectRequest, User_Name=username)
        try:
            reply = client.SendPacket(pkt)
        except Exception as exc:  # pyrad raises Timeout / socket errors
            raise DeviceUnavailable(f"{device.name}: CoA {type(exc).__name__}") from exc
        if reply.code != DisconnectACK:
            return  # user had no live session
