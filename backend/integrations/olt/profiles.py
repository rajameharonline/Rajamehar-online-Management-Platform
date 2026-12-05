"""SNMP OID profiles. A profile is picked by the capability probe from sysObjectID, then must
also answer a test walk of its serial column — so a firmware that moved its tables is detected
as unsupported instead of being read wrong.

!! The `vsol-epon` column OIDs below are PLACEHOLDERS under V-SOL's enterprise number (37950).
!! They have NOT been confirmed against a real V1600D4-L/D8. Before production, run
!! `snmpwalk -v2c -c <community> <olt> 1.3.6.1.4.1.37950` on one OLT per firmware, then fix
!! them here or override with env OLT_SNMP_PROFILES (JSON list, same shape, tried first).

Row index = the last `index_parts` sub-identifiers of each row: (<pon port>, <onu index>).
Power values: a decimal string ("-21.35", "-21.35 dBm") is taken as dBm; a bare integer is
multiplied by `power_scale` (many OLTs report 0.01 dBm units)."""

import json
import os

SYS_DESCR = "1.3.6.1.2.1.1.1.0"
SYS_OBJECT_ID = "1.3.6.1.2.1.1.2.0"

DEFAULT_PROFILES = [
    {
        "name": "vsol-epon",
        "match_sysobjectid": "1.3.6.1.4.1.37950.",
        "index_parts": 2,
        "columns": {
            "serial": "1.3.6.1.4.1.37950.1.1.5.12.1.25.1.5",
            "status": "1.3.6.1.4.1.37950.1.1.5.12.1.25.1.4",
            "mac": "1.3.6.1.4.1.37950.1.1.5.12.1.25.1.3",
            "model": "1.3.6.1.4.1.37950.1.1.5.12.1.25.1.8",
            "rx": "1.3.6.1.4.1.37950.1.1.5.12.2.1.8.1.7",
            "tx": "1.3.6.1.4.1.37950.1.1.5.12.2.1.8.1.6",
        },
        "online_values": ["1", "online", "up"],
        "power_scale": "0.01",
    }
]


def load_profiles() -> list[dict]:
    extra = os.environ.get("OLT_SNMP_PROFILES")
    return (json.loads(extra) if extra else []) + DEFAULT_PROFILES
