"""Device reachability probe. TCP connect to the management port: needs no root (unlike ICMP)
and proves the service we actually talk to is up. SNMP polling for OLTs comes with the OLT adapter.
"""

import socket
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeResult:
    is_up: bool
    latency_ms: int | None = None
    error: str = ""


def tcp_probe(host: str, port: int, timeout: float = 2.0) -> ProbeResult:
    start = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except OSError as exc:
        return ProbeResult(False, error=f"{type(exc).__name__}: {exc}"[:200])
    return ProbeResult(True, latency_ms=int((time.monotonic() - start) * 1000))
