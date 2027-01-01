#!/usr/bin/env python3
"""Build RC3: native fast GP plus red-shield-gated phial burst."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path


BASE, END = 0x00DCDEF8, 0x00DCE000
SIZE = END - BASE
GP_HOOK, GP_ORIGINAL, GP_RETURN = 0x00B56160, 0xE2800A0A, 0x00B56164
CONTACT_HOOK, CONTACT_ORIGINAL, CONTACT_RETURN = 0x00B05538, 0xE5C09371, 0x00B0553C
GP_ENTRY, CONTACT_ENTRY = 0x00DCDEF8, 0x00DCDF64


def branch_word(address: int, target: int, cond: int = 0xE) -> int:
    delta = target - (address + 8)
    if delta % 4:
        raise ValueError("unaligned branch")
    imm = delta // 4
    if not -(1 << 23) <= imm < (1 << 23):
        raise ValueError("branch out of range")
    return (cond << 28) | (0b101 << 25) | (imm & 0xFFFFFF)


def branch_target(address: int, word: int) -> int:
    imm = word & 0xFFFFFF
    if imm & 0x800000:
        imm -= 1 << 24
    return address + 8 + imm * 4


def literal_target(address: int, word: int) -> int:
    imm = word & 0xFFF
    return address + 8 + imm if word & (1 << 23) else address + 8 - imm


def ldr_literal(rd: int, address: int, literal: int, cond: int = 0xE) -> int:
    delta = literal - (address + 8)
    if not 0 <= delta <= 0xFFF:
        raise ValueError("literal out of range or behind instruction")
    return (cond << 28) | 0x059F0000 | (rd << 12) | delta


def put(image: bytearray, address: int, word: int) -> None:
    struct.pack_into("<I", image, address - BASE, word)


def get(image: bytes, address: int) -> int:
    return struct.unpack_from("<I", image, address - BASE)[0]


def ihex_many(pairs: list[tuple[int, int]]) -> str:
    lines: list[str] = []
    current_upper = None
    for address, word in pairs:
        upper = address >> 16
        if upper != current_upper:
            ext = bytes((2, 0, 0, 4, upper >> 8, upper & 0xFF))
            lines.append(":" + ext.hex().upper() + f"{(-sum(ext)) & 0xFF:02X}")
            current_upper = upper
        data = bytes((4, (address >> 8) & 0xFF, address & 0xFF, 0)) + struct.pack("<I", word)
        lines.append(":" + data.hex().upper() + f"{(-sum(data)) & 0xFF:02X}")
    lines.append(":00000001FF")
    return "\n".join(lines) + "\n"


def make_image() -> bytes:
    image = bytearray(SIZE)
    words = {
        # Entry 1: augment only the native mask-2 call at before F0=1.
        0x00DCDEF8: 0xE92D500D,
        0x00DCDEFC: 0xE10F3000,
        0x00DCDF00: 0xE52D3004,
        0x00DCDF04: ldr_literal(2, 0x00DCDF04, 0x00DCDFE8),
        0x00DCDF08: 0xE5922000,
        0x00DCDF0C: 0xE1500002,
        0x00DCDF10: branch_word(0x00DCDF10, 0x00DCDF50, 0x1),
        0x00DCDF14: 0xE3510002,
        0x00DCDF18: branch_word(0x00DCDF18, 0x00DCDF50, 0x1),
        0x00DCDF1C: 0xE2822C11,
        0x00DCDF20: 0xE59220A8,
        0x00DCDF24: ldr_literal(12, 0x00DCDF24, 0x00DCDFEC),
        0x00DCDF28: 0xE152000C,
        0x00DCDF2C: branch_word(0x00DCDF2C, 0x00DCDF3C, 0x0),
        0x00DCDF30: ldr_literal(12, 0x00DCDF30, 0x00DCDFF0),
        0x00DCDF34: 0xE152000C,
        0x00DCDF38: branch_word(0x00DCDF38, 0x00DCDF50, 0x1),
        0x00DCDF3C: 0xE2803A0A,
        0x00DCDF40: 0xE593329C,
        0x00DCDF44: 0xE593C0F0,
        0x00DCDF48: 0xE35C0001,
        0x00DCDF4C: ldr_literal(1, 0x00DCDF4C, 0x00DCDFF4, 0x0),
        0x00DCDF50: 0xE49D3004,
        0x00DCDF54: 0xE128F003,
        0x00DCDF58: 0xE8BD500D,
        0x00DCDF5C: GP_ORIGINAL,
        0x00DCDF60: branch_word(0x00DCDF60, GP_RETURN),

        # Entry 2: successful fast contact, gated by red-shield timer state+60.
        0x00DCDF64: 0xE92D500F,
        0x00DCDF68: 0xE10F3000,
        0x00DCDF6C: 0xE52D3004,
        0x00DCDF70: 0xE5901370,
        0x00DCDF74: ldr_literal(2, 0x00DCDF74, 0x00DCDFEC),
        0x00DCDF78: 0xE1510002,
        0x00DCDF7C: branch_word(0x00DCDF7C, 0x00DCDF8C, 0x0),
        0x00DCDF80: ldr_literal(2, 0x00DCDF80, 0x00DCDFF0),
        0x00DCDF84: 0xE1510002,
        0x00DCDF88: branch_word(0x00DCDF88, 0x00DCDFD4, 0x1),
        0x00DCDF8C: 0xE3590005,
        0x00DCDF90: branch_word(0x00DCDF90, 0x00DCDFD4, 0x1),
        0x00DCDF94: 0xE24A2003,
        0x00DCDF98: 0xE3520002,
        0x00DCDF9C: branch_word(0x00DCDF9C, 0x00DCDFD4, 0x8),
        0x00DCDFA0: ldr_literal(1, 0x00DCDFA0, 0x00DCDFE8),
        0x00DCDFA4: 0xE5911000,
        0x00DCDFA8: 0xE2812C0E,
        0x00DCDFAC: 0xE2822038,
        0x00DCDFB0: 0xE1500002,
        0x00DCDFB4: branch_word(0x00DCDFB4, 0x00DCDFD4, 0x1),
        0x00DCDFB8: 0xE2811A0A,
        0x00DCDFBC: 0xE591129C,
        0x00DCDFC0: 0xE5913060,
        0x00DCDFC4: 0xE3530000,
        0x00DCDFC8: 0x15D12489,
        0x00DCDFCC: 0x13822002,
        0x00DCDFD0: 0x15C12489,
        0x00DCDFD4: CONTACT_ORIGINAL,
        0x00DCDFD8: 0xE49D3004,
        0x00DCDFDC: 0xE128F003,
        0x00DCDFE0: 0xE8BD500F,
        0x00DCDFE4: branch_word(0x00DCDFE4, CONTACT_RETURN),
        0x00DCDFE8: 0x0106C3F4,
        0x00DCDFEC: 0x000B0400,
        0x00DCDFF0: 0x001C0400,
        0x00DCDFF4: 0x00002012,
    }
    for address, word in words.items():
        put(image, address, word)

    literals = {
        0x00DCDF04: 0x00DCDFE8,
        0x00DCDF24: 0x00DCDFEC,
        0x00DCDF30: 0x00DCDFF0,
        0x00DCDF4C: 0x00DCDFF4,
        0x00DCDF74: 0x00DCDFEC,
        0x00DCDF80: 0x00DCDFF0,
        0x00DCDFA0: 0x00DCDFE8,
    }
    for address, expected in literals.items():
        if literal_target(address, get(image, address)) != expected:
            raise SystemExit(f"literal mismatch at {address:08X}")

    branches = {
        0x00DCDF10: 0x00DCDF50,
        0x00DCDF18: 0x00DCDF50,
        0x00DCDF2C: 0x00DCDF3C,
        0x00DCDF38: 0x00DCDF50,
        0x00DCDF60: GP_RETURN,
        0x00DCDF7C: 0x00DCDF8C,
        0x00DCDF88: 0x00DCDFD4,
        0x00DCDF90: 0x00DCDFD4,
        0x00DCDF9C: 0x00DCDFD4,
        0x00DCDFB4: 0x00DCDFD4,
        0x00DCDFE4: CONTACT_RETURN,
    }
    for address, expected in branches.items():
        if branch_target(address, get(image, address)) != expected:
            raise SystemExit(f"branch mismatch at {address:08X}")
    if any(image[0x00DCDFF8 - BASE :]):
        raise SystemExit("tail boundary words are not zero")
    return bytes(image)
