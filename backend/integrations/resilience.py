"""Per-device lock and circuit breaker, shared across Celery workers via the cache (Redis)."""

from contextlib import contextmanager

from django.core.cache import cache

from integrations.base import DeviceUnavailable

FAILURE_THRESHOLD = 5
OPEN_SECONDS = 120
LOCK_SECONDS = 60


def _key(kind: str, device_id: int) -> str:
    return f"dev:{kind}:{device_id}"


def is_open(device_id: int) -> bool:
    return bool(cache.get(_key("open", device_id)))


def record_success(device_id: int) -> None:
    cache.delete(_key("fail", device_id))


def record_failure(device_id: int) -> None:
    key = _key("fail", device_id)
    cache.add(key, 0, OPEN_SECONDS)
    if cache.incr(key) >= FAILURE_THRESHOLD:
        cache.set(_key("open", device_id), 1, OPEN_SECONDS)
        cache.delete(key)


@contextmanager
def device_session(device_id: int):
    """One session per device at a time; fail fast while the breaker is open."""
    if is_open(device_id):
        raise DeviceUnavailable(f"circuit open for device {device_id}")
    lock = _key("lock", device_id)
    if not cache.add(lock, 1, LOCK_SECONDS):
        raise DeviceUnavailable(f"device {device_id} busy")
    try:
        yield
        record_success(device_id)
    except DeviceUnavailable:
        record_failure(device_id)
        raise
    finally:
        cache.delete(lock)
