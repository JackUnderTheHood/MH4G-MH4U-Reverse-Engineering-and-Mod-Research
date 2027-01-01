#!/usr/bin/env python3
"""Relocate the verified JPN native-mechanism merged cave to MH4U USA v1.1."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

import build_mh4g_v4_double_charge_slash_gp_v1 as jp
import build_mh4g_v4_native_fast_gp_phial_burst_rc3 as arm



OLD_BASE = 0x00DCDCE8
NEW_BASE, NEW_END = 0x00DECCE8, 0x00DED000
SIZE = NEW_END - NEW_BASE

GP_HOOK, GP_ORIGINAL, GP_RETURN = 0x00B6D440, 0xE2800A0A, 0x00B6D444
FAST_HOOK, FAST_ORIGINAL, FAST_RETURN = 0x00B1C750, 0xE5C09371, 0x00B1C754
CHARGE_HOOK, CHARGE_ORIGINAL, CHARGE_RETURN = 0x00B1C6A0, 0xE92D5FF0, 0x00B1C6A4
PHIAL_SUBMITTER = 0x00CC4350
PLAYER_ROOT_SLOT = 0x081C7CD0
SIGNATURE = 0x31474355  # "UCG1"

GP_ENTRY = NEW_BASE
FAST_ENTRY = NEW_BASE + 0x78
CHARGE_ENTRY = NEW_BASE + 0x118
ROOT_LITERAL = NEW_BASE + 0x2C8
SIGNATURE_ADDR = NEW_BASE + 0x2DC


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def put(data: bytearray, address: int, value: int) -> None:
    struct.pack_into("<I", data, address - NEW_BASE, value)


def get(data: bytes, address: int) -> int:
    return struct.unpack_from("<I", data, address - NEW_BASE)[0]


def bl_word(address: int, target: int) -> int:
    return arm.branch_word(address, target) | 0x01000000


def make_image() -> bytes:
    source = jp.make_cave()
    if len(source) != SIZE:
        raise SystemExit(f"JPN source cave size mismatch: {len(source)}")
    data = bytearray(source)

    put(data, ROOT_LITERAL, PLAYER_ROOT_SLOT)
    put(data, SIGNATURE_ADDR, SIGNATURE)
    put(data, NEW_BASE + 0x74, arm.branch_word(NEW_BASE + 0x74, GP_RETURN))
    put(data, NEW_BASE + 0xF8, arm.branch_word(NEW_BASE + 0xF8, FAST_RETURN))
    put(data, NEW_BASE + 0x170, bl_word(NEW_BASE + 0x170, PHIAL_SUBMITTER))
    put(data, NEW_BASE + 0x1A0, arm.branch_word(NEW_BASE + 0x1A0, CHARGE_RETURN))

    checks: list[tuple[str, bool]] = []
    checks.append(("size", len(data) == SIZE))
    checks.append(("root_literal", get(data, ROOT_LITERAL) == PLAYER_ROOT_SLOT))
    checks.append(("signature", get(data, SIGNATURE_ADDR) == SIGNATURE))
    checks.append(("gp_return", arm.branch_target(NEW_BASE + 0x74, get(data, NEW_BASE + 0x74)) == GP_RETURN))
    checks.append(("fast_return", arm.branch_target(NEW_BASE + 0xF8, get(data, NEW_BASE + 0xF8)) == FAST_RETURN))
    checks.append(("phial_call", arm.branch_target(NEW_BASE + 0x170, get(data, NEW_BASE + 0x170)) == PHIAL_SUBMITTER))
    checks.append(("phial_link", bool(get(data, NEW_BASE + 0x170) & 0x01000000)))
    checks.append(("charge_return", arm.branch_target(NEW_BASE + 0x1A0, get(data, NEW_BASE + 0x1A0)) == CHARGE_RETURN))
    checks.append(("reserved_tail_zero", not any(data[0x2E0:])))

    for offset in range(0, SIZE, 4):
        old_word = struct.unpack_from("<I", source, offset)[0]
        if (old_word & 0x0E000000) != 0x0A000000:
            continue
        old_address = OLD_BASE + offset
        old_target = arm.branch_target(old_address, old_word)
        if OLD_BASE <= old_target < OLD_BASE + SIZE:
            new_address = NEW_BASE + offset
            expected = NEW_BASE + (old_target - OLD_BASE)
            checks.append((f"internal_branch_{offset:03X}", arm.branch_target(new_address, get(data, new_address)) == expected))

    if not all(passed for _, passed in checks):
        failures = [name for name, passed in checks if not passed]
        raise SystemExit(f"USA relocation validation failed: {failures}")
    return bytes(data)
