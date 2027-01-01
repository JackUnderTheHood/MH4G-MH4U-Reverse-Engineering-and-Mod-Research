"""Generate Valor cancel-table headers from user-local decoded MHXX rows and JPN native code.

Adapted from the original author's step table compiler and test.98 correction.
The source contract is the complete command_tables() result (116 contexts).
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from private_inputs import ROOT, store_inputs

MAIN_BASE = 0x00100000
STEP_COMMANDS = {0x11b: 4, 0x11c: 0x32, 0x11d: 0x31}
NATIVE_ED_II = (0x0102bf86, 0x01029cb4)
JPN_CODE_SHA256 = "eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5"


def decode_ledger(text):
    """Read the source columns of the author's private 747-row action matrix."""
    raw = csv.DictReader(text.splitlines(), delimiter="\t")
    rows = []
    for row in raw:
        rows.append({"table": int(row["Context"]), "row": int(row["Row"]),
                     "active": bool(int(row["Enabled"])),
                     "command": [int(row[field], 16) for field in (
                         "Group", "Action", "Parameter", "Opcode", "Arg0", "Arg1", "Arg2", "Gate")],
                     "frames": [int(row[name]) for name in ("Buffer", "Opening", "Closing")],
                     "name": row["Local ROMFS resource"]})
    if len(rows) != 747 or len({(row["table"], row["row"]) for row in rows}) != 747:
        raise ValueError("Expected a complete, unique action matrix")
    return {"count": 116, "rows": rows}


def command_tables(decoded, style, complete_tables=()):
    if style != "tatsujin" or decoded["count"] != 116:
        raise ValueError("The decoded source must be all 116 Valor contexts")
    rows = decoded["rows"]
    if len(rows) != 747:
        raise ValueError("Expected the complete Valor row inventory, including disabled rows")
    indexes = set(complete_tables)
    return {"count": decoded["count"], "rows": [
        row for row in rows
        if row["table"] in indexes
        or row["name"].endswith(("_019a", "_133a", "_135a"))
    ]}


def native_ed_ii_tables(code):
    tables = []
    for address in NATIVE_ED_II:
        rows = []
        for order in range(10):
            offset = address - MAIN_BASE + order * 22
            group, action, param, opcode, key, arg1, arg2, gate, start, end, pre = struct.unpack_from(
                "<11H", code, offset
            )
            if group == 0xff:
                break
            rows.append({"row": order, "frames": [pre, start, end],
                         "command": [group, action, param, opcode, key, arg1, arg2, gate]})
        assert len(rows) == 9 and order == 9
        tables.append({"pointer": hex(address), "rows": rows})
    return tables


STEP_IDS = {action: 0xb6 + i for i, action in enumerate(STEP_COMMANDS)}
GUARD_IDS = {0x8c: 0xb9, 0x8d: 0xba, 0x8f: 0xbb, 0x8e: 0xbc}
AXE_EVADE_INPUTS = {0x9f: 49, 0xa0: 50, 0x9e: 24}
FOLLOW_UPS = {
    # These MH4G entries use W14's native sword, phial-load and axe handlers.
    0x24: 0x24, 0x23: 0x23, 0x03: 0x03,
    0x89: 0x43, 0x88: 0x47,
    0x8a: 0x26, 0x91: 0x26,  # Native variant 1 bypasses phial consumption.
    0x8b: 0x14, 0x92: 0x14,
    0x90: 0x29, 0x93: 0x1f, 0x94: 0x25,  # ED III high output, slam and morph.
    0x70: 0x25, 0x7e: 0x28, 0x72: 0x08, 0x74: 0x13,
    0x71: 0x06, 0x76: 0x1b, 0x6c: 0x0d, 0x6d: 0x34,
}
END = (0xff,) + (0,) * 10
AERIAL_MORPH_TABLES = {0x01029f1c: (24, 0x4d), 0x0102a5fc: (55, 0x31), 0x0102a66a: (56, 0x32)}

SWORD_MEDIUM_GUARD = 0x0102a394

# Each MH4G sword table has the same B window as its W14 Valor counterpart.
SWORD_ENTRY_TABLES = {
    0x01029a36: 0,   # Drawn idle
    0x0102baf8: 2,   # Sword thrust slash
    0x0102bc58: 3,   # Sword return slash
    0x0102bdb8: 8,   # Sword rising slash
    0x0102c808: 5,   # Phial load
    0x0102cd1a: 42,  # Shield thrust
    0x0102cbe6: 16,  # Axe-to-sword finishing slash
    0x0102c8b8: 4,   # Sword return slash with the alternate command table
    0x0102c3e8: 20,  # Sword landing from the axe slash
    0x01029e14: 23,  # Sword aerial recovery
    0x0102c4f0: 38,  # 057E sword recovery
    0x0102c548: 39,  # 0595 sword recovery
    0x0102c5a0: 41,  # Charged double slash
    0x0102a2ce: 49,  # Guard stance and its small recovery
    SWORD_MEDIUM_GUARD: 50,  # Medium guard recoil
    0x0102a470: 51,  # Large guard recoil
    0x01029c5c: 6,   # Return from the failed phial load, 0573 at clock 76
    0x0102c9c0: 14,  # Sword finishing slash
}
AXE_ENTRY_TABLES = {
    0x0102a9f0: 1,   # Drawn idle and movement
    0x0102bed6: 9,   # Axe slam
    0x0102c25c: 21,  # ED I
    0x0102c062: 12,  # Axe upswing follow-through
    0x0102c196: 19,  # ED I with the timed follow-through
    0x0102c322: 22,  # Alternate ED I opening
    0x01029ff8: 26,  # Sword-to-axe morph
    0x01029f48: 25,  # Aerial sword-to-axe morph landing
    0x0102a0be: 27,  # Aerial morph follow-through, 0583 at clock 128
}
SHEATHE_AED_OPENINGS = {0x0102a788: (101, 0x0102a80c), 0x0102a7ca: (102, 0x0102a84e)}
SHIELD_CHARGE_TABLES = (
    0x0102a6d8, 0x0102a704, 0x0102a730, 0x0102a75c, 0x0102a788, 0x0102a7ca,
    0x0102a80c, 0x0102a84e, 0x0102a890, 0x0102a8bc, 0x0102a8fe, 0x0102a92a,
    0x0102a96c, 0x0102a9ae,
)


def native_row(command, frames):
    pre, start, end = (int(frame) for frame in frames)
    assert tuple(frames) == (pre, start, end) and all(0 <= frame <= 32767 for frame in frames)
    return (*command, start, end, pre)


def step_tables(data):
    indexes = (*SWORD_ENTRY_TABLES.values(), *AXE_ENTRY_TABLES.values(),
               10, 11, 54, 57, 58, 59, *(index for index, _ in AERIAL_MORPH_TABLES.values()),
               *range(83, 97), *range(101, 105), 107, 108, 109)
    rows = command_tables(data["valor"], "tatsujin", indexes)["rows"]
    source = {idx: [r for r in rows if r["table"] == idx and r["active"]] for idx in indexes}

    # The ordinary neutral evades carry the same four common continuations.
    # Valor keeps their conditions and shifts only the held-R window to clock 40.
    shared_evade_rows = ((0, 0x6b, 12, 0x8016, 0x21, 0, 0, 10, 28, 0, 0),
                         *((0, action, 12, 0x8000, 0, 0, 0, condition, 0, 0, 0)
                           for action, condition in ((0x89, 5), (0x8a, 6), (0x8b, 7))))
    for address in (0x0102a19a, 0x0102a21e):
        assert tuple(struct.unpack_from("<11H", data["g_code"], address - MAIN_BASE + 22 * row)
                     for row in range(1, 5)) == shared_evade_rows

    terrain_exit_rows = {action: (0, action, 12, 0x8020, 0x31c7, 0x4e39, 0, condition)
                         for action, condition in ((4, 5), (5, 6), (0x1d, 7))}
    for order, row in enumerate(terrain_exit_rows.values()):
        assert struct.unpack_from("<11H", data["g_code"], 0xf0f3d8 - MAIN_BASE + 22 * order) == (*row, 0, 0, 0)

    def translate(index, steps=False, follow_up=False, sheathe=False, axe_evades=False):
        result = []
        for row in source[index]:
            group, act, param, opcode, key, arg1, arg2, condition = row["command"]
            if steps and group == 1 and act in STEP_IDS:
                assert opcode == 0x8006 and param == arg1 == arg2 == 0
                assert key == STEP_COMMANDS[act] and condition == 124
                command = (0, STEP_IDS[act], 0, 0x8016, key, 0, 0, 1)
            elif index in (85, 86, 89) and group == 1 and act in terrain_exit_rows:
                command = terrain_exit_rows[act]
                assert (param, opcode, key, arg1, arg2, condition) == (12, 0x800d, *command[4:8])
                assert row["frames"] == [0, 0, 0]
            elif index in (90, 93) and group == 1 and act in (0x6b, 0x89, 0x8a, 0x8b):
                native = next(r for r in shared_evade_rows if r[1] == act)
                assert (param, opcode, key, arg1, arg2, condition) == (
                    native[2], 0x8006 if act == 0x6b else 0x8000, *native[4:8])
                assert row["frames"] == ([0, 40, 0] if act == 0x6b else [0, 0, 0])
                command = native[:8]
            elif axe_evades and group == 1 and act in AXE_EVADE_INPUTS:
                assert (param, opcode, key, arg1, arg2, condition) == (0, 0x8006, AXE_EVADE_INPUTS[act], 0, 0, 1)
                command = (0, act, 0, 0x8016, key, 0, 0, 1)
            elif follow_up and index == 107 and (group, act) == (0x10, 0x10):
                assert (param, opcode, key, arg1, arg2, condition) == (0x4000, 0x8000, 0, 0, 0, 57)
                command = (4, act, param, opcode, key, arg1, arg2, condition)
            elif follow_up and group == 0x10 and act in FOLLOW_UPS:
                assert arg1 == arg2 == 0
                if act in (0x71, 0x76):
                    assert index in (87, 88, 89) and (key, opcode) == (0x21, 8 if act == 0x71 else 0xc)
                    key = 5  # MH4G's R edge used by axe morphs.
                    native_opcode = 0x19 if act == 0x71 else 0x1d
                else:
                    assert opcode in (8, 0x8008)
                    native_opcode = 0x19 | (opcode & 0x8000)
                command = (4, FOLLOW_UPS[act], param, native_opcode, key, 0, 0, condition)
            elif sheathe and group == 1 and act in (0x114, 0x121):
                assert (param, opcode, key, arg1, arg2, condition) == (0, 0x4006, 0x5c, 0, 0, 0)
                command = (0, 2, 0, 0x16, 0x0d, 0, 0, 0)  # Stock MH4G sheathe command.
            else:
                continue
            result.append(native_row(command, row["frames"]))
        return result

    def timing(index):
        step_rows = translate(index, steps=True)
        assert len(step_rows) == (1 if index in (0, 1) else 3)
        assert [r[1] for r in step_rows] == ([0xb6] if index in (0, 1) else [0xb8, 0xb7, 0xb6])
        return step_rows

    def blocked(row):
        # Retain native cache indices while rejecting this command.
        return (*row[:3], row[3] | 0x8000, *row[4:7], 0x68, *row[8:])

    def stock_table(address):
        stock = []
        for offset in range(address - MAIN_BASE, address - MAIN_BASE + 32 * 22, 22):
            row = struct.unpack_from("<11H", data["g_code"], offset)
            if row[0] == 0xff:
                return stock
            stock.append(row)
        raise AssertionError(f"Unterminated command table {address:#x}")

    def sword_weak(index, stock):
        rows = [r for r in source[index] if r["command"][0] == 0x10 and r["command"][4] == 0x20
                and r["command"][1] in (0x33, 0x8c, 0x8d, 0x8e, 0x8f)]
        if not rows:
            return
        reference, = rows
        _, action, param, opcode, _, arg1, arg2, cond = reference["command"]
        assert (param, opcode, arg1, arg2, cond) == (0x1000 if action == 0x33 else 0, 8, 0, 0, 0)
        offset, = (i for i, row in enumerate(stock)
                   if row[0] == 4 and row[1] in (0x0a, 0x34, 0x35, 0x38))
        old = stock[offset]
        assert old[3:8] == (0x19, 0x0a if old[1] == 0x34 else 0x15, 0, 0, 0)
        target = (0, GUARD_IDS[action]) if action in GUARD_IDS else (4, 0x33)
        stock[offset] = native_row((*target, param, 0x19, old[4], 0, 0, 0), reference["frames"])
        return {"source": reference, "native": old, "target": stock[offset]}

    gated_axe_rows = set()

    def gate_axe_morphs(stock, address, index):
        inactive = stock.copy()
        for order, row in enumerate(stock):
            if row[:2] not in ((4, 0x25), (4, 0x40)):
                continue
            reference, = (r for r in source[index] if r["command"][:2] == [0x10, row[1]])
            assert reference["command"] == [0x10, row[1], 0x1000, 0x8008, 5, 0, 0, 0x77]
            assert row == native_row((4, row[1], 0x1000, 0x19, 5, 0, 0, 0), reference["frames"])
            inactive[order] = (*row[:3], 0x8019, 5, 0, 0, 0x68, *row[8:])
            gated_axe_rows.add(address + 22 * order)
        return inactive

    mh4g_ed_ii = native_ed_ii_tables(data["g_code"])
    tables = {}
    for name, index, table in zip(("edIIEmptySteps", "edIILoadedSteps"), (10, 11), mh4g_ed_ii, strict=True):
        stock = [native_row(r["command"], r["frames"]) for r in table["rows"]]
        assert [r[:2] for r in stock[6:]] == [(0, 0x9f), (0, 0xa0), (0, 0x9e)]
        high, = (row for row in source[index] if row["command"][:2] == [0x10, 0x29])
        assert high["command"] == [0x10, 0x29, 0, 8, 0x12, 0, 0, 0]
        assert high["frames"] == [70, 120, 126]
        assert stock[1] == (4, 0x29, 0, 0x19, 0x13, 0, 0, 0, 120, 126, 20)
        assert stock[2] == (4, 0x1f, 0x1000, 0x19, 7, 0, 0, 0, 110, 130, 20)
        if index == 11:
            assert stock[0] == (4, 0x10, 0x4000, 0x8000, 0, 0, 0, 0x62, 4, 0, 0)
            assert not any(r["command"][:2] == [0x10, 0x10] for r in source[index])
            stock[0] = blocked(stock[0])
        assert not any(row["command"][:2] == [0x10, 0x1f] for row in source[index])
        late_x, = (row for row in source[index] if row["command"][:2] == [0x10, 0x20])
        assert late_x["command"] == [0x10, 0x20, 0x1000, 8, 0x11, 0, 0, 0]
        assert stock[4] == native_row((4, 0x20, 0x1000, 0x19, 0x11, 0, 0, 0), late_x["frames"])
        stock[1] = native_row((4, 0x29, 0, 0x19, 0x12, 0, 0, 0), high["frames"])
        stock[2] = blocked(stock[2])
        inactive = gate_axe_morphs(stock, int(table["pointer"], 16), index)
        extra = translate(index, sheathe=True)
        tables[name.replace("Steps", "Inactive")] = [*inactive, *extra, END]
        tables[name.replace("Steps", "Sheathe")] = [*stock, *extra, END]
        tables[name] = [*stock[:6], *timing(index), *stock[6:], *extra, END]
    assert timing(0) == timing(1) and timing(107) == timing(108)
    for name, index in (("edIIIEmpty", 107), ("edIII", 108), ("edIIIRecovery", 109)):
        for active, suffix in ((True, "Steps"), (False, "Inactive")):
            tables[name + suffix] = [*translate(index, steps=active, follow_up=True,
                                                sheathe=True, axe_evades=True), END]
        assert len(translate(index, axe_evades=True)) == len(AXE_EVADE_INPUTS)
    for suffix in ("Steps", "Inactive"):
        empty, loaded = (tables[f"edIII{variant}{suffix}"] for variant in ("Empty", ""))
        assert empty[0] == tables["edIIEmptySteps"][0] and empty[1:] == loaded
    for index in range(90, 96):
        tables[f"afterStep{index}"] = [*translate(index, steps=True, follow_up=True, sheathe=True), END]
        tables[f"afterStepInactive{index}"] = [*translate(index, follow_up=True, sheathe=True), END]
        continuation = [row for row in tables[f"afterStep{index}"] if row[:2] in
                        ((0, 0x6b), (0, 0x89), (0, 0x8a), (0, 0x8b))]
        assert continuation == ([(*shared_evade_rows[0][:8], 40, 0, 0), *shared_evade_rows[1:]]
                                if index in (90, 93) else [])
    for index in range(83, 90):
        rows = translate(index, follow_up=True)
        assert [r[:8] for r in rows if r[1] in terrain_exit_rows and r[0] == 0] == (
            list(terrain_exit_rows.values()) if index in (85, 86, 89) else [])
        tables[f"sheathe{index}"] = [*rows, END]
    for target, index in AXE_ENTRY_TABLES.items():
        stock = stock_table(target)
        if index == 21:
            assert stock[0] == (4, 0x10, 0x4000, 0x8000, 0, 0, 0, 0x62, 4, 0, 0)
            assert not any(r["command"][:2] == [0x10, 0x10] for r in source[index])
            stock[0] = blocked(stock[0])
        inactive = gate_axe_morphs(stock, target, index)
        if index in (1, 12):
            row, = (r for r in source[index] if r["command"][:2] == [0x10, 0x30]
                    and r["command"][4] == 0x23)
            assert row["command"] == [0x10, 0x30, 0, 8, 0x23, 0, 0, 0]
            slot, = (i for i, native in enumerate(stock) if native[:2] == (4, 0x30))
            assert stock[slot][:8] == (4, 0x30, 0, 0x1d, 0x11, 0, 0, 0)
            assert stock[slot][8:] == tuple(row["frames"][i] for i in (1, 2, 0))
            assert stock[slot + 1][:2] == (4, 8)
            special = native_row((4, 0x30, 0, 0x19, 0x23, 0, 0, 0), row["frames"])
            stock.insert(slot + 1, special)
            inactive.insert(slot + 1, special)
        extra = translate(index, sheathe=True)
        tables[f"inactive{target:x}"] = [*inactive, *extra, END]
        tables[f"noSteps{target:x}"] = [*stock, *extra, END]
        if index == 1:
            tables[f"overlay{target:x}"] = [*stock, END]
        else:
            assert [r[:2] for r in stock[-3:]] == [(0, 0x9f), (0, 0xa0), (0, 0x9e)]
            assert [r[8:] for r in stock[-3:]] == [r[8:] for r in timing(index)]
            tables[f"overlay{target:x}"] = [*stock[:-3], *timing(index), *stock[-3:], *extra, END]
    pattern = rb"\x04\x00[\x25\x40]\x00\x00\x10\x19\x00\x05\x00\x00\x00\x00\x00\x00\x00"
    start, stop = 0x01029000, 0x0102d240
    assert len(gated_axe_rows) == 13
    assert gated_axe_rows == {start + m.start() for m in re.finditer(pattern, data["g_code"][start - MAIN_BASE:stop - MAIN_BASE])}
    sword_entries = []
    inactive_sword_gates = []
    sword_morph_gates = []
    for target, index in SWORD_ENTRY_TABLES.items():
        stock = stock_table(target)
        stock_b = [row for row in stock if row[0] == 0 and row[1] in (6, 0x0d, 0x0e)]
        expected = [(6, 4)] if index == 0 else [(0x0d, 0x31), (0x0e, 0x32), (6, 38 if index == 49 else 24)]
        assert [(row[1], row[4]) for row in stock_b] == expected
        original = timing(index)
        assert all(row[8:] == ref[8:] for row, ref in zip(stock_b, original, strict=True))
        assert all(row[2:4] == (0, 0x8016) and row[5:8] == (0, 0, 1) for row in stock_b)
        direct_morphs = [row for row in source[index] if row["command"][:2] in ([0x10, 6], [0x10, 0x1b])]
        sword_entries.append({"mhxx_table": index, "mh4g_table": hex(target),
                              "stock_b_rows": stock_b, "valor_b_rows": original,
                              "direct_morph_rows": direct_morphs, "weak_slash": sword_weak(index, stock)})
        if index == 0:
            special, = (r for r in source[index] if r["command"][:2] == [0x10, 0x43])
            assert special["command"] == [0x10, 0x43, 0x8000, 8, 0x23, 0, 0, 0]
            weak = next(i for i, r in enumerate(stock) if r[:2] == (4, 0x33))
            assert stock[weak + 1][:2] == (4, 4)
            # Match the source order after the two ordinary sword inputs.
            stock.insert(weak + 2, native_row((4, 0x43, 0x8000, 0x19, 0x23, 0, 0, 0), special["frames"]))
        if index == 14:
            shield, weak = (r for r in source[index] if r["command"][:2] in ([0x10, 0x43], [0x10, 0x8f]))
            assert shield["row"] == 7 and weak["row"] == 8
            assert stock[6] == native_row((0, 0xbb, 0, 0x19, 21, 0, 0, 0), weak["frames"])
            assert stock[7] == native_row((4, 0x43, 0x8000, 0x19, 26, 0, 0, 0), shield["frames"])
            # A buffered weak slash yields to shield thrust when both are ready.
            stock[6], stock[7] = stock[7], stock[6]
        if index == 42:
            i, = (i for i, row in enumerate(stock) if row[:2] == (4, 0x44))
            row = stock[i]
            assert row == (4, 0x44, 0, 0x19, 0x1b, 0, 0, 0, 34, 74, 10)
            assert not any(r["command"][:2] == [0x10, 0x44] for r in source[index])
            # Keep the buffer index and reject the MH4G-only sword shield-thrust discharge.
            stock[i] = (*row[:3], row[3] | 0x8000, *row[4:7], 0x68, *row[8:])
        if index in (50, 51):
            assert stock[0] == (4, 0x4b, 0, 0x19, 0x1d, 0, 0, 0, 30 if index == 50 else 42, 0, 10)
            assert not any(r["command"][:2] == [0x10, 0x4b] or r["command"][4] == 0x1d for r in source[index])
            # Keep buffer indices stable when removing the Guild-only guard discharge.
            stock[0] = (*stock[0][:3], 0x8019, 0x1d, 0, 0, 0x68, *stock[0][8:])
        inactive = stock.copy()
        for i, row in enumerate(stock):
            if row[:2] in ((4, 0x34), (4, 0x38)):
                original_charge = [r for r in source[index] if r["command"][:2] == [0x10, 0x84]]
                assert all(r["command"][7] == 0x77 for r in original_charge)
                assert not any(r["command"][:2] == [0x10, 0x6d] for r in source[index])
                # Use a failed native condition so the same table can check the other inputs.
                inactive[i] = (*row[:3], row[3] | 0x8000, *row[4:7], 0x68, *row[8:])
                inactive_sword_gates.append((index, row[1]))
            elif row[:2] in ((4, 6), (4, 0x1b)):
                reference, = (r for r in direct_morphs if r["command"][1] == row[1])
                group, action, param, opcode, key, arg1, arg2, condition = reference["command"]
                assert group == 0x10 and (param, key, arg1, arg2, condition) == (0, 4, 0, 0, 0x77)
                assert (opcode, row[3]) == ((0x8008, 0x19) if action == 6 else (0x800c, 0x1d))
                assert row == native_row((4, action, param, row[3], key, arg1, arg2, 0), reference["frames"])
                inactive[i] = (*row[:3], row[3] | 0x8000, *row[4:7], 0x68, *row[8:])
                sword_morph_gates.append((index, action))
        if index == 0:
            tables[f"inactive{target:x}"] = [*inactive, END]
            tables[f"overlay{target:x}"] = [*stock, END]
        else:
            extra = translate(index, sheathe=True)
            if index in (49, 50, 51):
                fast = [i for i, row in enumerate(stock) if row[:2] in ((4, 0x1c), (4, 0x0b))]
                assert [stock[i][1:8] for i in fast] == [
                    (0x1c, 0, 0x1d, 9, 0, 0, 0), (0x0b, 0, 0x19, 9, 0, 0, 0)]
                for i in fast:
                    # The native condition table rejects 0x68 and clears any buffered input at this index.
                    row = stock[i]
                    inactive[i] = (*row[:3], row[3] | 0x8000, *row[4:7], 0x68, *row[8:])
            if index == 5:
                row, = (r for r in source[index] if r["command"][:2] == [0x10, 0x86])
                _, _, param, opcode, key, arg1, arg2, condition = row["command"]
                assert (opcode, arg1, arg2, condition) == (0x8008, 0, 0, 0x77)
                slot, = (i for i, r in enumerate(stock) if r[:2] == (4, 0x2f))
                assert not any(r["command"][:2] == [0x10, 0x2f] for r in source[index])
                inactive[slot] = blocked(inactive[slot])
                stock[slot] = native_row((4, 0x13, param, 0x19, key, 0, 0, 0), row["frames"])
            if target == SWORD_MEDIUM_GUARD:
                # The source buffers the Valor step and ordinary evade independently.
                offset = stock.index(stock_b[0])
                assert stock[offset:offset + 3] == stock_b
                tables[f"noSteps{target:x}"] = [*stock, *extra, END]
                stock[offset:offset] = original
            tables[f"inactive{target:x}"] = [*inactive, *extra, END]
            tables[f"overlay{target:x}"] = [*stock, *extra, END]
    assert inactive_sword_gates == [(42, 0x38)]
    assert sword_morph_gates == [(index, action) for index in
                                 (0, 2, 3, 8, 42, 16, 4, 20, 23, 41, 14) for action in (0x1b, 6)]
    for target, (index, action) in AERIAL_MORPH_TABLES.items():
        aerial, = (row for row in source[index] if row["command"][:2] == [0x10, action])
        param = 0x100 if index == 24 else 0
        assert aerial["command"] == [0x10, action, param, 0x8008, 0xe, 0, 0, 0x77]
        stock = stock_table(target)
        assert stock[0] == native_row((4, action, param, 0x19, 0xe, 0, 0, 0), aerial["frames"])
        tables[f"airborneInactive{target:x}"] = [blocked(stock[0]), *stock[1:], END]
    launch_rows = [(0x84, 7, 0, 0x8016, 0x12, 0, 0, 0),
                   (0x84, 5, 0, 0x16, 0xa, 0, 0, 0),
                   (0, 0x26, 0xc, 0x8000, 0, 0, 0, 0x41),
                   (0x80, 0xf5, 0, 0, 5, 0, 0, 0)]
    assert [r["command"] for r in source[54]] == [
        [0x8010, 7, 0, 0x8006, 0x12, 0, 0, 0],
        [0x8010, 5, 0, 6, 0xa, 0, 0, 0],
        [1, 0x26, 0xc, 0x8000, 0, 0, 0, 0x41],
        [0x8001, 0xf5, 0, 0, 5, 0, 0, 0]]
    launch = [native_row(command, row["frames"]) for command, row in zip(launch_rows, source[54], strict=True)]
    assert stock_table(0x00f0fc70) == [(*launch_rows[0], 0, 0, 0), *launch[1:]]
    tables["commonAirLaunch"] = [*launch, END]
    # The matched impact launch uses the later morph and jump-attack windows.
    assert [row["frames"] for row in source[57]] == [[999., 30., 0.], [999., 30., 0.], [0., 0., 0.]]
    assert [row["frames"] for row in source[58]] == [row["frames"] for row in source[57]]
    for form, index, target in (("Axe", 57, 0x0102a5fc), ("Sword", 58, 0x0102a66a)):
        stock = stock_table(target)
        morph, attack, land = source[index]
        assert morph["command"] == [0x10, stock[0][1], 0, 0xc008, 0xe, 0, 0, 0x77]
        assert attack["command"] == ([0x10, 0x17, 0x80, 0xc006, 0xa, 0, 0, 0] if index == 57 else
                                      [0x8010, 5, 0, 0x4006, 0xa, 0, 0, 0])
        assert land["command"] == [1, 0x26, 0xc, 0x8000, 0, 0, 0, 0x41]
        result = [native_row(native[:8], row["frames"]) for native, row in zip(stock[:3], source[index], strict=True)]
        tables["impactAir" + form] = [*result, END]
        tables["impactAir" + form + "Inactive"] = [blocked(result[0]), *result[1:], END]
    assert [r["command"] for r in source[59]] == [
        [0x8010, 7, 0, 0xc006, 0x12, 0, 0, 0], [0x8010, 5, 0, 0x4006, 0xa, 0, 0, 0],
        [1, 0x26, 0xc, 0x8000, 0, 0, 0, 0x41], [0x8001, 0xf5, 0, 0, 5, 0, 0, 0]]
    tables["impactAirUndrawn"] = [*(native_row(command, row["frames"])
                                    for command, row in zip(launch_rows, source[59], strict=True)), END]
    roll, = (r for r in source[96] if r["command"][:2] == [1, 6])
    assert roll["command"] == [1, 6, 0, 0xc006, 4, 0, 0, 1]
    assert roll["frames"] == [10, 80, 0]
    native_roll = (0, 6, 0, 0xc016, 4, 0, 0, 1)
    assert struct.unpack_from("<8H", data["g_code"], 0x00f0f5d2 - MAIN_BASE) == native_roll
    tables["sheatheContactRoll"] = [native_row(native_roll, roll["frames"]), END]
    charge_rows = set()
    for target in SHIELD_CHARGE_TABLES:
        stock = stock_table(target)
        assert stock[-1][:8] in ((4, 0x39, 0x1000, 0x19, 5, 0, 0, 0), (4, 0x3a, 0x1000, 0x19, 5, 0, 0, 0))
        charge_rows.add(target + 22 * (len(stock) - 1))
        tables[f"noShieldCharge{target:x}"] = [*stock[:-1], END]
    for opening, (index, finish) in SHEATHE_AED_OPENINGS.items():
        for source_index, target in ((index, opening), (index + 2, finish)):
            row, = source[source_index]
            assert row["command"] == [0x10, 0x7f, 0, 0x11, 0x1c, 0xa38e, 0xdc72, 0]
            native = (4, 0x46, 0, 0x25, 0x1c, 0xa38e, 0xdc72, 0)
            result = native_row(native, row["frames"])
            assert result[8:] == (999, 999, 999) and stock_table(finish)[0] == result
            assert stock_table(target)[0][:8] == native
        tables[f"sheatheAed{opening:x}"] = [result, END]
    pattern = rb"\x04\x00[\x39\x3a]\x00\x00\x10\x19\x00\x05\x00\x00\x00\x00\x00\x00\x00"
    assert charge_rows == {MAIN_BASE + match.start() for match in re.finditer(pattern, data["g_code"])}
    return tables, sword_entries


def render_step_header(tables):
    lines = ["#pragma once", "", "// Generated from the pinned W14 Valor tables and MH4G command rows."]
    idle, *evade_tables = SWORD_ENTRY_TABLES
    lines.extend((f"static constexpr unsigned swordIdleTable = {idle:#x};",
                  f"static constexpr unsigned swordMediumGuardTable = {SWORD_MEDIUM_GUARD:#x};",
                  "static constexpr unsigned swordEvadeTables[] = {" +
                  ", ".join(hex(table) for table in evade_tables if table != SWORD_MEDIUM_GUARD) + "};",
                  "static constexpr unsigned axeIdleTable = 0x0102a9f0;",
                  "static constexpr unsigned axeSlashFollowupTable = 0x0102c062;", ""))
    for name, rows in tables.items():
        lines.append(f"static constexpr unsigned short {name}[][11] = {{")
        lines.extend("    {" + ", ".join(f"0x{value:x}" for value in row) + "}," for row in rows)
        lines.append("};")
    lines.extend((
        "static constexpr const unsigned short (*axeStepTables[])[11] = {afterStep90, afterStep91, afterStep92};",
        "static constexpr const unsigned short (*swordStepTables[])[11] = {afterStep93, afterStep94, afterStep95};",
        "static constexpr const unsigned short (*axeStepInactive[])[11] = "
        "{afterStepInactive90, afterStepInactive91, afterStepInactive92};",
        "static constexpr const unsigned short (*swordStepInactive[])[11] = "
        "{afterStepInactive93, afterStepInactive94, afterStepInactive95};",
        "static constexpr struct { unsigned stock; const unsigned short (*valor)[11]; "
        "const unsigned short (*inactive)[11]; const unsigned short (*withoutSteps)[11]; bool axe; } "
        "commandOverlays[] = {",
    ))
    for target in (*AXE_ENTRY_TABLES, *SWORD_ENTRY_TABLES):
        axe = target in AXE_ENTRY_TABLES
        fallback = f"noSteps{target:x}" if axe or target == SWORD_MEDIUM_GUARD else "nullptr"
        lines.append(f"    {{{target:#x}, overlay{target:x}, inactive{target:x}, {fallback}, {str(axe).lower()}}},")
    lines.append("};")
    lines.append("static constexpr struct { unsigned stock; const unsigned short (*inactive)[11]; } aerialMorphOverlays[] = {")
    for target in AERIAL_MORPH_TABLES:
        lines.append(f"    {{{target:#x}, airborneInactive{target:x}}},")
    lines.append("};")
    lines.append("static constexpr struct { unsigned stock; const unsigned short (*valor)[11]; "
                 "const unsigned short (*sheathe)[11]; } shieldChargeOverlays[] = {")
    for target in SHIELD_CHARGE_TABLES:
        sheathe = f"sheatheAed{target:x}" if target in SHEATHE_AED_OPENINGS else "nullptr"
        lines.append(f"    {{{target:#x}, noShieldCharge{target:x}, {sheathe}}},")
    lines.append("};")
    return ("\n".join(lines) + "\n").encode("ascii")

AIR = {"impactAirAxe": 57, "impactAirSword": 58, "impactAirUndrawn": 59}
TURN = 0x4000


def prepare_tables(data, tables):
    """Retain the test.97 active sword A command. Carry only the source turn flag."""
    idle = tables["overlay1029a36"]
    assert idle[13] == (4, 0x33, 0x1000, 25, 10, 0, 0, 0, 0, 0, 0)
    idle[13] = struct.unpack_from("<11H", data["g_code"], 0x1029a36 - 0x100000 + 13*22)
    assert idle[13] == (4, 0x34, 0, 25, 10, 0, 0, 0, 0, 0, 0)
    source = command_tables(data["valor"], "tatsujin", range(116))["rows"]
    y = {tuple(int(r["frames"][n]) for n in (1, 2, 0)) for r in source
         if r["active"] and r["command"][1] in (0x114, 0x121) and r["command"][3] == 0x4006}
    flight = {(r["table"], r["row"]): r for r in source if r["active"] and r["table"] in AIR.values()}
    changed = Counter()
    for key, rows in tables.items():
        context = AIR.get(key.removesuffix("Inactive"))
        for i, row in enumerate(rows):
            if row[:2] in ((0, 2), (0, 3)):
                # Moving and standing Y enter the same Valor action, including buffered releases.
                assert row[:8] in ((0, 2, 0, 0x16, 13, 0, 0, 0), (0, 3, 0, 0x17, 14, 0, 0, 0))
                assert row[8:] in y, (key, row)
                changed["standing_y" if row[1] == 2 else "moving_y"] += 1
            elif context and i < 2 and row[7] != 0x68:
                src = flight[context, i]
                assert src["command"][3] in (0xc008, 0xc006, 0x4006)
                assert src["command"][1:3] == list(row[1:3]) and src["command"][4] == row[4]
                assert row[8:] == (30, 0, 999)
                changed["impact"] += 1
            else:
                continue
            assert not row[3] & TURN
            rows[i] = (*row[:3], row[3] | TURN, *row[4:])
    assert changed == dict(standing_y=75, moving_y=5, impact=8), changed
    return dict(changed)

def generate(decoded_rows, clean_code):
    if sha256(clean_code).hexdigest() != JPN_CODE_SHA256:
        raise ValueError("Native JPN v1.2 code image digest mismatch")
    data = {"valor": decoded_rows, "g_code": clean_code}
    tables, _ = step_tables(data)
    weak = tables["overlay1029a36"][13]
    prepare_tables(data, tables)
    # Test.109 retains the weak idle entry while native action admission
    # distinguishes full Valor's active charge path. Preserve the earlier
    # directional sampling flags from test.98.
    tables["overlay1029a36"][13] = weak
    return render_step_header(tables)


def regional_header(header, bindings):
    """Apply the author's checked literal substitutions, keeping data rows intact."""
    def literal(match):
        address = int(match[1], 16)
        return f"0x{bindings[address]:08x}" if address in bindings else match[0]
    return re.sub(r"\b0x([0-9a-fA-F]{6,8})\b", literal, header.decode("ascii")).encode("ascii")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, required=True,
                        help="Private full decoded MHXX Valor command JSON or historical action matrix TSV")
    parser.add_argument("--jpn-code", type=Path, required=True, help="Private pinned update code image")
    parser.add_argument("--region", choices=("jpn", "usa", "eur"), default="jpn")
    parser.add_argument("--bindings", type=Path, help="Private regional R2 bindings.json for western headers")
    parser.add_argument("--out", type=Path, required=True, help="Private content-addressed input store")
    args = parser.parse_args()
    decoded = decode_ledger(args.rows.read_text(encoding="utf-8")) if args.rows.suffix.lower() == ".tsv" else json.loads(args.rows.read_bytes())
    header = generate(decoded, args.jpn_code.read_bytes())
    if args.region != "jpn":
        if args.bindings is None:
            parser.error("Western headers require the checked regional bindings")
        profile = json.loads(args.bindings.read_bytes())["regions"][args.region]
        header = regional_header(header, {int(k, 16): int(v, 16) for group in ("addresses", "displaced_words")
                                          for k, v in profile[group].items()})
    inventory = json.loads((ROOT / "catalog/local-inputs.json").read_bytes())
    key = sha256(header).hexdigest()
    record = inventory.get(key, {})
    if record.get("name") != "source/valor_step_commands.hpp" or not any(
            label.endswith(f"-{args.region}") for label in record["stages"]):
        raise ValueError("Generated command header differs from the pinned release input")
    store_inputs({key: header}, args.out)
    print(f"Generated {len(header)} bytes; SHA-256 {key}")


if __name__ == "__main__":
    main()
