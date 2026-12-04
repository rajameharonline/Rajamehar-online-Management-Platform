"""In-memory provisioner for tests and local dev without devices."""

from integrations.base import DeviceUnavailable, SubscriberState

STATE: dict[str, SubscriberState] = {}
FAIL_NEXT: list[bool] = []


class FakeProvisioner:
    name = "fake"

    def apply(self, device, state: SubscriberState) -> None:
        if FAIL_NEXT and FAIL_NEXT.pop(0):
            raise DeviceUnavailable("fake timeout")
        STATE[state.username] = state

    def remove(self, device, username: str) -> None:
        STATE.pop(username, None)
