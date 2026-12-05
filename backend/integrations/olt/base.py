"""OLT adapter contract (PRD §5.2: ~100 V-SOL OLTs, mixed firmware → capability probe picks the
adapter per device). Apps call only `integrations.olt.poll_device`."""

from dataclasses import dataclass
from decimal import Decimal

from integrations.base import DeviceUnavailable


class OltError(DeviceUnavailable):
    """SNMP/CLI failure talking to an OLT. Transient as far as the breaker is concerned."""


class OltUnsupported(Exception):
    """Probe found no adapter that can read this OLT (unknown firmware, CLI not built yet)."""


@dataclass(frozen=True)
class OnuReading:
    port_no: int
    onu_index: int
    serial: str
    status: str  # online / offline
    mac: str = ""
    model: str = ""
    rx_power_dbm: Decimal | None = None
    tx_power_dbm: Decimal | None = None


@dataclass(frozen=True)
class ProbeResult:
    method: str  # snmp / cli (the latter = no working adapter yet)
    profile: str
    sys_descr: str
