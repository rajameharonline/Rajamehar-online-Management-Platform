"""Minimal SNMP v2c client (pysnmp 7, asyncio API wrapped for sync Celery workers).
Only GET and a bounded bulk walk — the OLT adapter needs nothing else. Every failure becomes
`OltError` (a `DeviceUnavailable`, so the circuit breaker counts it); the community string is
never put in an error message."""

import asyncio

from integrations.olt.base import OltError

MAX_WALK_ROWS = 5000  # 8 PON x 64 ONU = 512 per column on a V1600D8; this is a runaway guard


class SnmpClient:
    def __init__(self, host: str, community: str, port: int = 161, timeout=2.0, retries=1):
        self.host = host
        self.port = port
        self._community = community
        self.timeout = timeout
        self.retries = retries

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
                hlapi.CommunityData(self._community, mpModel=1),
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
        return value.prettyPrint()

    async def _walk(self, oid: str) -> dict[str, str]:
        from pysnmp.hlapi.v3arch import asyncio as hlapi

        engine = hlapi.SnmpEngine()
        rows: dict[str, str] = {}
        prefix = oid.rstrip(".") + "."
        try:
            async for err_ind, err_stat, _idx, binds in hlapi.bulk_walk_cmd(
                engine,
                hlapi.CommunityData(self._community, mpModel=1),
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
                    full = str(name)
                    if not full.startswith(prefix):
                        return rows
                    rows[full[len(prefix) :]] = value.prettyPrint()
                if len(rows) >= MAX_WALK_ROWS:
                    break
        finally:
            engine.close_dispatcher()
        return rows
