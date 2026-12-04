"""Vendor-neutral provisioning contract. Apps talk only to this; adapters implement it."""

from dataclasses import dataclass
from typing import Protocol


class DeviceUnavailable(Exception):
    """Transient failure (timeout, refused, circuit open): safe to retry."""


@dataclass(frozen=True)
class SubscriberState:
    """Desired state of one PPPoE subscriber; adapters make the device match it (idempotent)."""

    username: str
    password: str
    profile: str
    rate_limit: str  # MikroTik format "<up>k/<down>k"
    enabled: bool
    static_ip: str | None = None


class Provisioner(Protocol):
    name: str

    def apply(self, device, state: SubscriberState) -> None: ...

    def remove(self, device, username: str) -> None: ...
