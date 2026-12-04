"""MAC address normalisation: always lowercase aa:bb:cc:dd:ee:ff."""

import re

_HEX = re.compile(r"[^0-9a-f]")


def normalize_mac(value: str) -> str:
    digits = _HEX.sub("", value.lower())
    if len(digits) != 12:
        raise ValueError(f"Invalid MAC address: {value!r}")
    return ":".join(digits[i : i + 2] for i in range(0, 12, 2))
