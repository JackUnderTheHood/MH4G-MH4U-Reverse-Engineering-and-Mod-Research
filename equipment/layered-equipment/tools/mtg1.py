"""Inspect MTG1 appearance banks without changing or exposing character data."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import struct


FORMAT = 1
SLOTS = 3
MAX_ITEMS = 1500
HEADER_SIZE = 44
ITEM_SIZE = 30
BANK_SIZE = HEADER_SIZE + MAX_ITEMS * ITEM_SIZE + 4
MASK = 0xffffffff


def checksum(data):
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & MASK
    return value


@dataclass(frozen=True)
class Bank:
    slot: int
    revision: int
    bound: int
    marked: int
    hints: int


def parse_bank(data, slot):
    """Validate one native bank, including the optional feedback metadata."""
    if not 0 <= slot < SLOTS or len(data) != BANK_SIZE:
        raise ValueError("Incorrect slot or bank length")
    magic, version, saved_slot, revision = struct.unpack_from("<4sIII", data)
    sex, = struct.unpack_from("<I", data, 40)
    if (magic, version, saved_slot) != (b"MTG1", FORMAT, slot) or not revision or sex > 1:
        raise ValueError("Unsupported bank format or invalid identity fields")
    stored, = struct.unpack_from("<I", data, BANK_SIZE - 4)
    if checksum(data[:-4]) != stored:
        raise ValueError("MTG1 checksum does not match")
    bound = marked = hints = 0
    for index in range(MAX_ITEMS):
        start = HEADER_SIZE + index * ITEM_SIZE
        original, donor = struct.unpack_from("<28sH", data, start)
        if donor:
            bound += 1
            continue
        marker = original[:4] == b"\xffMT2"
        marked += marker
        hint_offset = 8 if marker else 0
        hints += original[hint_offset] == 0xfe
    return Bank(saved_slot, revision, bound, marked, hints)


def newer_revision(candidate, existing):
    difference = (candidate - existing) & MASK
    return 0 < difference < 0x80000000


def inspect_file(data, slot):
    """Model bank admission and newest-revision selection for an existing file.

    An absent file is represented by None. A present empty or damaged file is
    reported as invalid. Extra bytes are reported because native reads only
    the two fixed-size bank windows.
    """
    if not 0 <= slot < SLOTS:
        raise ValueError("Slot must be zero-based, from 0 through 2")
    if data is None:
        return {"state": "absent", "active": None, "banks": [], "extra_bytes": 0}
    reports = []
    active = None
    revision = 0
    valid_count = 0
    for number in range(2):
        chunk = data[number * BANK_SIZE:(number + 1) * BANK_SIZE]
        try:
            bank = parse_bank(chunk, slot)
        except ValueError:
            reports.append({"index": number, "valid": False})
            continue
        reports.append({"index": number, "valid": True, "revision": bank.revision,
                        "bindings": bank.bound, "markers": bank.marked, "hints": bank.hints})
        if active is None or newer_revision(bank.revision, revision):
            active, revision = number, bank.revision
        valid_count += 1
    states = ("invalid", "single-valid", "both-valid")
    return {"state": states[valid_count], "active": active, "banks": reports,
            "extra_bytes": max(0, len(data) - 2 * BANK_SIZE)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, help="A private MTG1 file for the selected title and slot")
    cli.add_argument("--slot", type=int, choices=(1, 2, 3), required=True, help="One-based save selection slot")
    args = cli.parse_args()
    try:
        with args.file.open("rb") as stream:
            block = stream.read(2 * BANK_SIZE)
            extra_bytes = max(0, stream.seek(0, 2) - 2 * BANK_SIZE)
    except FileNotFoundError:
        block, extra_bytes = None, 0
    result = inspect_file(block, args.slot - 1)
    result["extra_bytes"] = extra_bytes
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
