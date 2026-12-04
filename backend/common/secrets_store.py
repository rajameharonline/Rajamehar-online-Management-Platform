"""Resolve device credentials by vault key. Backed by env vars until a vault is wired in.

Env format: VAULT_<KEY>='{"username": "...", "password": "...", "secret": "..."}'
"""

import json
import os


class MissingCredential(LookupError):
    pass


def get_credential(vault_key: str) -> dict:
    raw = os.environ.get(f"VAULT_{vault_key.upper()}")
    if not raw:
        raise MissingCredential(f"No credential for vault key {vault_key!r}")
    return json.loads(raw)
