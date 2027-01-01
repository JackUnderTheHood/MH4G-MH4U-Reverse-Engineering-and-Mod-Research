"""Host reference for Life's integrated eligibility and recovery rule.

Native engine state and eligibility for ordinary attacks remain external.
The supplied damage is the final positive resolved-damage packet.
"""

from __future__ import annotations

import struct


COOLDOWN_UNITS = 12
GREEN_UNITS = 120


def f32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def honing_selector(word: int) -> int:
    return (word & 0xFFFFFFFF) >> 30


def exact_special_source(region: str, owner: int, vtable: int, family: int, subtype: int) -> bool:
    """Model the integrated 3GX whitelist, including the native source owner."""
    type3, type1c, gunlance = {
        "jpn": (0x00E4CDD8, 0x00E4D8C8, 0x00E4D158),
        "usa": (0x00E6D3DC, 0x00E6DECC, 0x00E6D75C),
        "eur": (0x00E6D3DC, 0x00E6DECC, 0x00E6D75C),
    }[region]
    return owner == 1 and (
        (vtable == type3 and family == 3 and subtype in (0xED, 0xEE))
        or (vtable == type1c and family == 0x1C and 0 <= subtype < 4)
        or (vtable == gunlance and family == 0x0B and 0 <= subtype < 5)
    )


def recovery(damage: int, *, life_selected: bool, cooldown: float, eligible: bool) -> int:
    """Recovery amount before the native health-limit clamp and cooldown update."""
    if not life_selected or cooldown > 0 or not eligible or not 0 < damage <= 0x7FFFFFFF:
        return 0
    return max(1, int(f32(f32(damage) * f32(0.075))))
