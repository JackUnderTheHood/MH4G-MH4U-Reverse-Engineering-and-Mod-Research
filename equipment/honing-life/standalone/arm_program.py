"""Construct the author's Life v6 ARM instruction layout entirely offline.

The original prototype and v4/v5/v6 generators used an existing GP cave.
This module isolates their Life-owned instruction words before merging them.
"""

from __future__ import annotations


CAVE_BASE = 0x00DCDCE8
CAVE_END = 0x00DCE000
UPDATE_ENTRY = 0x00DCDE8C
APPLY_ENTRY = 0x00DCDF10
ROOT_LITERAL = 0x00DCDFB0
TIMER = 0x00DCDFC8
DURATION = 0x00DCDFCC
LIFE_MIRROR = 0x00DCDFD0
HANDLE_HASH = 0x00DCDFD4
TIMER_POINTER = 0x00DCDFD8
TYPE3_LITERAL = 0x00DCDFDC
ELIGIBILITY_ENTRY = 0x00DCDDE4
ELIGIBILITY_TAIL = 0x00DCDFE0
SHARED_RESULT = 0x00DCDFF8


def branch(address: int, target: int, *, link: bool = False, cond: int = 0xE) -> int:
    delta = target - (address + 8)
    if delta % 4 or not -(1 << 25) <= delta < (1 << 25):
        raise ValueError(f"Unencodable ARM branch {address:08X}->{target:08X}")
    return (cond << 28) | 0x0A000000 | (int(link) << 24) | ((delta >> 2) & 0xFFFFFF)


def branch_target(address: int, word: int) -> int:
    imm = word & 0xFFFFFF
    if imm & 0x800000:
        imm -= 1 << 24
    return address + 8 + (imm << 2)


def rol32(value: int, amount: int) -> int:
    amount &= 31
    return ((value << amount) | (value >> (32 - amount))) & 0xFFFFFFFF if amount else value


def immediate12(value: int) -> int:
    value &= 0xFFFFFFFF
    for rot in range(16):
        candidate = rol32(value, rot * 2)
        if candidate <= 0xFF:
            return (rot << 8) | candidate
    raise ValueError(f"ARM immediate not encodable: 0x{value:08X}")


def dp_imm(opcode: int, rd: int, rn: int, value: int, *, set_flags: bool = False, cond: int = 0xE) -> int:
    return (cond << 28) | 0x02000000 | (opcode << 21) | (int(set_flags) << 20) | (rn << 16) | (rd << 12) | immediate12(value)


def add_imm(rd: int, rn: int, value: int) -> int:
    return dp_imm(4, rd, rn, value)


def mov_imm(rd: int, value: int) -> int:
    return dp_imm(13, rd, 0, value)


def cmp_imm(rn: int, value: int) -> int:
    return dp_imm(10, 0, rn, value, set_flags=True)


def mov_reg(rd: int, rm: int) -> int:
    return 0xE1A00000 | (rd << 12) | rm


def cmp_reg(rn: int, rm: int) -> int:
    return 0xE1500000 | (rn << 16) | rm


def ldr_imm(rd: int, rn: int, offset: int = 0) -> int:
    if not 0 <= offset <= 0xFFF:
        raise ValueError("LDR immediate out of range")
    return 0xE5900000 | (rn << 16) | (rd << 12) | offset


def str_imm(rd: int, rn: int, offset: int = 0) -> int:
    if not 0 <= offset <= 0xFFF:
        raise ValueError("STR immediate out of range")
    return 0xE5800000 | (rn << 16) | (rd << 12) | offset


def ldr_literal(rd: int, address: int, target: int) -> int:
    delta = target - (address + 8)
    if not -0xFFF <= delta <= 0xFFF:
        raise ValueError("Literal offset out of range")
    return (0xE59F0000 if delta >= 0 else 0xE51F0000) | (rd << 12) | abs(delta)


def literal_target(address: int, word: int) -> int:
    offset = word & 0xFFF
    return address + 8 + offset if word & (1 << 23) else address + 8 - offset


def life_words(timer_storage: int, selector_fix: bool = False) -> dict[int, int]:
    """Generate only Life-owned words in the Japanese cave layout.

    The timer destination is injected at build time. The original RX timer
    cell remains zero in the payload and is never the mutable destination.
    """
    update = [
        0xE92D4038, mov_reg(4, 0), 0, mov_reg(5, 0),
        0, ldr_imm(1, 1), cmp_reg(4, 1), 0,
        0, ldr_imm(2, 1), cmp_imm(2, 0), 0,
        mov_reg(0, 4), 0, 0, ldr_imm(2, 1), cmp_imm(2, 0), 0,
        mov_imm(2, 0), str_imm(2, 4, 0xD80), add_imm(3, 4, 0x2000), str_imm(2, 3, 0x2B8),
        add_imm(3, 4, 0x3000), str_imm(2, 3, 0x0E0), str_imm(2, 3, 0xF08),
        add_imm(3, 4, 0x4000), str_imm(2, 3, 0xD30), mov_reg(0, 4), mov_imm(1, 0),
        mov_imm(2, 1), 0, mov_reg(0, 5), 0xE8BD8038,
    ]
    update[2] = branch(0x00DCDE94, 0x00AEFE68, link=True)
    update[4] = ldr_literal(1, 0x00DCDE9C, ROOT_LITERAL)
    update[7] = branch(0x00DCDEA8, 0x00DCDF08, cond=0x1)
    update[8] = ldr_literal(1, 0x00DCDEAC, TIMER_POINTER)
    update[11] = branch(0x00DCDEB8, 0x00DCDF08, cond=0x0)
    update[13] = branch(0x00DCDEC0, 0x00AEFE68, link=True)
    update[14] = ldr_literal(1, 0x00DCDEC4, TIMER_POINTER)
    update[17] = branch(0x00DCDED0, 0x00DCDF08, cond=0x1)
    update[30] = branch(0x00DCDF04, 0x00B2ECA4, link=True)

    # Apply the guarded body glow on the inactive-to-active transition. An
    # existing timer is refreshed without a second resource or appearance call.
    apply = [
        0xE92D40F0, mov_reg(4, 0), 0, ldr_imm(1, 6), cmp_imm(1, 0), 0,
        0, str_imm(2, 6), 0,
        add_imm(6, 4, 0x1000), ldr_imm(6, 6, 8), 0, cmp_reg(6, 7), 0,
        ldr_imm(5, 4, 0xE30), add_imm(5, 5, 0x6000), ldr_imm(5, 5, 0x978),
        cmp_imm(5, 0), 0, ldr_imm(6, 5, 0x58), 0, cmp_reg(6, 7), 0,
        str_imm(5, 4, 0xD80), add_imm(6, 4, 0x2000), str_imm(5, 6, 0x2B8),
        add_imm(6, 4, 0x3000), str_imm(5, 6, 0x0E0), str_imm(5, 6, 0xF08),
        add_imm(6, 4, 0x4000), str_imm(5, 6, 0xD30), 0, 0, str_imm(2, 0),
        mov_reg(0, 4), mov_imm(1, 0), mov_imm(2, 0), 0, 0xE8BD80F0,
    ]
    apply[2] = ldr_literal(6, 0x00DCDF18, TIMER_POINTER)
    apply[5] = branch(0x00DCDF24, 0x00DCDF34, cond=0x0)
    apply[6] = ldr_literal(2, 0x00DCDF28, DURATION)
    apply[8] = branch(0x00DCDF30, 0x00DCDFA8)
    apply[11] = ldr_literal(7, 0x00DCDF3C, LIFE_MIRROR)
    apply[13] = branch(0x00DCDF44, 0x00DCDFA8, cond=0x1)
    apply[18] = branch(0x00DCDF58, 0x00DCDFA8, cond=0x0)
    apply[20] = ldr_literal(7, 0x00DCDF60, HANDLE_HASH)
    apply[22] = branch(0x00DCDF68, 0x00DCDFA8, cond=0x1)
    apply[31] = ldr_literal(2, 0x00DCDF8C, DURATION)
    apply[32] = ldr_literal(0, 0x00DCDF90, TIMER_POINTER)
    apply[37] = branch(0x00DCDFA4, 0x00B2ECA4, link=True)

    words = {UPDATE_ENTRY + 4 * i: word for i, word in enumerate(update)}
    words.update((APPLY_ENTRY + 4 * i, word) for i, word in enumerate(apply))
    words.update({
        TIMER: 0,
        DURATION: 0x42F00000,
        LIFE_MIRROR: 0xC0000000,
        HANDLE_HASH: 0x97974513,
        TIMER_POINTER: timer_storage,
        TYPE3_LITERAL: 0x00E4CDD8,
        # Native nonzero mask admission, then the three established classes.
        0x00DCDDE4: 0xE1100001,
        0x00DCDDE8: branch(0x00DCDDE8, 0x00BD1AF8, cond=0x1),
        0x00DCDDEC: ldr_imm(2, 4, 0x0C),
        0x00DCDDF0: cmp_imm(2, 0),
        0x00DCDDF4: branch(0x00DCDDF4, 0x00BD1C5C, cond=0x0),
        0x00DCDDF8: ldr_imm(0, 2),
        0x00DCDDFC: branch(0x00DCDDFC, ELIGIBILITY_TAIL),
        0x00DCDFE0: ldr_literal(1, 0x00DCDFE0, TYPE3_LITERAL),
        0x00DCDFE4: 0xE0500001,
        0x00DCDFE8: branch(0x00DCDFE8, 0x00BD1BC4, cond=0x0),
        0x00DCDFEC: cmp_imm(0, 0xAF0),
        0x00DCDFF0: branch(0x00DCDFF0, 0x00BD1BD8, cond=0x0),
        0x00DCDFF4: cmp_imm(0, 0x380),
        0x00DCDFF8: branch(0x00DCDFF8, 0x00BD1AF8, cond=0x0),
        0x00DCDFFC: branch(0x00DCDFFC, 0x00BD1C5C),
    })
    if selector_fix:
        # v6.1 offline experiment: CMP R7, R6, LSR #30.
        words[0x00DCDF40] = 0xE1570F26
        words[LIFE_MIRROR] = 3
    return words


def native_patches(*, cave_base: int, update_hook: int, life_entry: int,
                   life_rng: int, formula: int, apply_call: int,
                   recovery_literal: int, cooldown_literal: int) -> dict[int, int]:
    """Reproduce the final native-entry words, including the positive gate."""
    shift = cave_base - CAVE_BASE
    return {
        update_hook: branch(update_hook, UPDATE_ENTRY + shift),
        life_entry: branch(life_entry, ELIGIBILITY_ENTRY + shift),
        life_rng + 0x00: ldr_imm(1, 13, 0x24),
        life_rng + 0x04: cmp_imm(1, 0),
        life_rng + 0x08: branch(life_rng + 0x08, life_rng + 0xA0, cond=0xD),
        life_rng + 0x0C: mov_reg(0, 6),
        life_rng + 0x10: branch(life_rng + 0x10, formula),
        life_rng + 0x14: 0xE5D200FD,
        life_rng + 0x18: cmp_imm(0, 0xED),
        life_rng + 0x1C: dp_imm(10, 0, 0, 0xEE, set_flags=True, cond=0x1),
        life_rng + 0x20: branch(life_rng + 0x20, SHARED_RESULT + shift),
        life_rng + 0x24: 0xE320F000,
        life_rng + 0x28: 0xE5D200FD,
        life_rng + 0x2C: dp_imm(14, 0, 0, 0x03, set_flags=True),
        life_rng + 0x30: branch(life_rng + 0x30, SHARED_RESULT + shift),
        formula + 0x0C: 0xEE200A20,
        formula + 0x10: 0xE1A00006,
        formula + 0x18: 0xEE101A10,
        formula + 0x1C: 0xE3510001,
        formula + 0x20: 0xB3A01001,
        apply_call: branch(apply_call, APPLY_ENTRY + shift, link=True),
        recovery_literal: 0x3D99999A,
        cooldown_literal: 0x41400000,
    }
