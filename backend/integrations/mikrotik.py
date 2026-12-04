"""MikroTik RouterOS adapter: PPP secret upsert/disable over API-SSL, and session kick."""

import socket
import ssl

from django.conf import settings
from librouteros import connect
from librouteros.exceptions import LibRouterosError
from librouteros.query import Key

from common.secrets_store import get_credential
from integrations.base import DeviceUnavailable, SubscriberState

TIMEOUT = 8


def _ssl_wrapper():
    ctx = ssl.create_default_context()
    if not settings.MIKROTIK_VERIFY_TLS:  # RouterOS often has self-signed certs
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx.wrap_socket


class MikrotikProvisioner:
    name = "mikrotik"

    def _connect(self, device):
        cred = get_credential(device.credential.vault_key)
        try:
            return connect(
                host=device.mgmt_ip,
                username=cred["username"],
                password=cred["password"],
                port=device.api_port,
                timeout=TIMEOUT,
                ssl_wrapper=_ssl_wrapper(),
            )
        except (OSError, socket.timeout, LibRouterosError) as exc:
            raise DeviceUnavailable(f"{device.name}: {type(exc).__name__}") from exc

    def apply(self, device, state: SubscriberState) -> None:
        api = self._connect(device)
        try:
            secrets = api.path("ppp", "secret")
            fields = {
                "name": state.username,
                "password": state.password,
                "service": "pppoe",
                "profile": state.profile,
                "rate-limit": state.rate_limit,
                "disabled": "no" if state.enabled else "yes",
            }
            if state.static_ip:
                fields["remote-address"] = state.static_ip
            existing = self._find(secrets, state.username)
            if existing:
                secrets.update(**{".id": existing, **fields})
            else:
                secrets.add(**fields)
            if not state.enabled:
                self._kick(api, state.username)  # disabling a secret does not drop a live session
        except (OSError, LibRouterosError) as exc:
            raise DeviceUnavailable(f"{device.name}: {type(exc).__name__}") from exc
        finally:
            api.close()

    def remove(self, device, username: str) -> None:
        api = self._connect(device)
        try:
            secrets = api.path("ppp", "secret")
            existing = self._find(secrets, username)
            if existing:
                secrets.remove(existing)
            self._kick(api, username)
        except (OSError, LibRouterosError) as exc:
            raise DeviceUnavailable(f"{device.name}: {type(exc).__name__}") from exc
        finally:
            api.close()

    @staticmethod
    def _find(path, username: str) -> str | None:
        for row in path.select(Key(".id")).where(Key("name") == username):
            return row[".id"]
        return None

    @staticmethod
    def _kick(api, username: str) -> None:
        active = api.path("ppp", "active")
        ids = [r[".id"] for r in active.select(Key(".id")).where(Key("name") == username)]
        if ids:
            active.remove(*ids)
