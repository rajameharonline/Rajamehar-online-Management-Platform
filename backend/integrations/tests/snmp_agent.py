"""In-process SNMP v2c/v3 agent for tests (pysnmp responder on 127.0.0.1, own thread + loop).
Serves a static OID table so the real `SnmpClient` and the OLT poller can be exercised over UDP
without hardware. Values: str -> OctetString, int -> Integer, bytes -> OctetString (raw),
`Oid("1.3...")` -> ObjectIdentifier."""

import asyncio
import bisect
import socket
import threading

from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import cmdrsp, context
from pysnmp.proto.api import v2c
from pysnmp.smi import instrum


class Oid(str):
    pass


def _key(oid: str) -> tuple[int, ...]:
    return tuple(int(x) for x in oid.strip(".").split("."))


def _value(v):
    if isinstance(v, Oid):
        return v2c.ObjectIdentifier(_key(v))
    if isinstance(v, bool | int):
        return v2c.Integer(int(v))
    return v2c.OctetString(v)


class _Table(instrum.AbstractMibInstrumController):
    def __init__(self, data: dict):
        self.keys = sorted(_key(k) for k in data)
        self.values = {_key(k): _value(v) for k, v in data.items()}

    def read_variables(self, *var_binds, **ctx):
        return [(oid, self.values.get(tuple(oid), v2c.NoSuchInstance())) for oid, _ in var_binds]

    def read_next_variables(self, *var_binds, **ctx):
        out = []
        for oid, _ in var_binds:
            i = bisect.bisect_right(self.keys, tuple(oid))
            if i < len(self.keys):
                k = self.keys[i]
                out.append((v2c.ObjectIdentifier(k), self.values[k]))
            else:
                out.append((oid, v2c.EndOfMibView()))
        return out


class SnmpAgent:
    def __init__(self, data: dict, community="public", v3_user: dict | None = None):
        self.data, self.community, self.v3_user = data, community, v3_user
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind(("127.0.0.1", 0))
        self.port = self._sock.getsockname()[1]
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.engine = eng = engine.SnmpEngine()
        config.add_transport(
            eng, udp.DOMAIN_NAME, udp.UdpTransport().open_server_mode(sock=self._sock)
        )
        config.add_v1_system(eng, "area", self.community)
        config.add_vacm_user(eng, 2, "area", "noAuthNoPriv", (1, 3, 6))
        if self.v3_user:
            u = self.v3_user
            config.add_v3_user(
                eng,
                u["user"],
                config.USM_AUTH_HMAC192_SHA256,
                u["auth_key"],
                config.USM_PRIV_CFB128_AES,
                u["priv_key"],
            )
            config.add_vacm_user(eng, 3, u["user"], "authPriv", (1, 3, 6))
        ctx = context.SnmpContext(eng)
        ctx.unregister_context_name(v2c.OctetString(""))  # replace the default MIB tree
        ctx.register_context_name(v2c.OctetString(""), _Table(self.data))
        for responder in (
            cmdrsp.GetCommandResponder,
            cmdrsp.NextCommandResponder,
            cmdrsp.BulkCommandResponder,
        ):
            responder(eng, ctx)
        eng.transport_dispatcher.job_started(1)
        self.loop.call_soon(self._ready.set)
        self.loop.run_forever()
        eng.transport_dispatcher.close_dispatcher()
        self.loop.close()

    def __enter__(self):
        self._thread.start()
        if not self._ready.wait(5):
            raise RuntimeError("SNMP test agent did not start")
        return self

    def __exit__(self, *exc):
        self.loop.call_soon_threadsafe(self.loop.stop)
        self._thread.join(5)
