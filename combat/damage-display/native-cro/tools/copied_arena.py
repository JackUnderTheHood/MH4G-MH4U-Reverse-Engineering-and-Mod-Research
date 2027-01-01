"""Decode an already-copied R3 contribution arena using the historical layout.

There is no memory acquisition, guest access, or live synchronization here.
The epoch and previous sequence must be supplied from an independent receipt.
"""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import struct


ARENA_BYTES = 0x4000
RECORD_BYTES = 64
CAPACITY = 32
MAX_U32 = 0xFFFFFFFF


class InvalidArena(ValueError):
    """The supplied snapshot cannot be consumed under the historical layout."""


@dataclass(frozen=True)
class Cursor:
    epoch: int = 0
    sequence: int = 0


@dataclass(frozen=True)
class Contribution:
    sequence: int
    epoch: int
    amount: int
    source_class: int
    source_token: int
    victim_token: int
    part: int


@dataclass(frozen=True)
class Result:
    cursor: Cursor
    events: tuple[Contribution, ...]
    missed: int = 0
    baseline_changed: bool = False


def _valid_u32(value: int) -> bool:
    return isinstance(value, int) and 0 <= value <= MAX_U32


def _word(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def decode_record(data: bytes, sequence: int, epoch: int) -> Contribution:
    """Validate one independent historical record against its expected identity."""
    if len(data) != RECORD_BYTES or not _valid_u32(sequence) or not sequence:
        raise InvalidArena("invalid record extent or sequence")
    if not _valid_u32(epoch) or not epoch:
        raise InvalidArena("invalid expected epoch")
    words = struct.unpack("<16I", data)
    _, _, _, _, _, _, victim, kind, amount, kind_copy, source, victim_copy, part, reserved0, reserved1, _ = words
    if (words[:6] != (0x10000, 0x500, RECORD_BYTES, sequence, epoch, 0xD001)
            or not victim or victim != victim_copy or kind not in (1, 2)
            or kind_copy != kind or not 0 < amount <= 0x7FFFFFFF
            or not source or reserved0 or reserved1 or words[15] != 0x32434552):
        raise InvalidArena(f"invalid record at sequence {sequence}")
    return Contribution(sequence, epoch, amount, kind, source, victim, part)


def consume_arena(data: bytes, expected_epoch: int, cursor: Cursor = Cursor()) -> Result:
    """Consume a private snapshot. The caller is responsible for copy coherence.

    A new epoch establishes a baseline without replaying retained old records.
    Every retained record is checked, including records already consumed.
    Invalid snapshots leave the immutable supplied cursor untouched.
    """
    if not isinstance(data, bytes) or len(data) != ARENA_BYTES:
        raise InvalidArena("expected exactly 16384 immutable bytes")
    if not _valid_u32(expected_epoch) or not expected_epoch:
        raise InvalidArena("invalid expected epoch")
    if not _valid_u32(cursor.epoch) or not _valid_u32(cursor.sequence):
        raise InvalidArena("invalid cursor")
    required = {
        0x00: 0x31434444, 0x04: 1, 0x18: 0, 0x1C: expected_epoch,
        0x20: ARENA_BYTES, 0x24: 0x31424752, 0x2C: 0x3143444C, 0x30: 0,
        0x50: CAPACITY, 0x54: RECORD_BYTES, 0x5C: 0x3241544D, 0x3FFC: 0x32424752,
    }
    for offset, value in required.items():
        if _word(data, offset) != value:
            raise InvalidArena(f"invalid arena word at 0x{offset:X}")
    produced = _word(data, 0x58)
    count = _word(data, 0x44)
    if count != min(CAPACITY, produced) or _word(data, 0x40) != produced % CAPACITY:
        raise InvalidArena("inconsistent record count or head")
    if cursor.epoch == expected_epoch and produced < cursor.sequence:
        raise InvalidArena("sequence rollback or wrap")
    first = produced - count
    retained = []
    for sequence in range(first + 1, produced + 1):
        offset = 0x100 + (sequence - 1) % CAPACITY * RECORD_BYTES
        retained.append(decode_record(data[offset:offset + RECORD_BYTES], sequence, expected_epoch))
    new_cursor = Cursor(expected_epoch, produced)
    if cursor.epoch != expected_epoch:
        return Result(new_cursor, (), baseline_changed=True)
    events = tuple(event for event in retained if event.sequence > cursor.sequence)
    return Result(new_cursor, events, missed=max(0, first - cursor.sequence))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Caller-provided immutable arena file")
    parser.add_argument("--epoch", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--previous-epoch", type=lambda value: int(value, 0), default=0)
    parser.add_argument("--previous-sequence", type=lambda value: int(value, 0), default=0)
    args = parser.parse_args()
    try:
        if args.snapshot.stat().st_size != ARENA_BYTES:
            raise InvalidArena("unexpected snapshot size")
        data = args.snapshot.read_bytes()
        result = consume_arena(data, args.epoch, Cursor(args.previous_epoch, args.previous_sequence))
    except (InvalidArena, OSError) as error:
        parser.exit(1, f"Rejected snapshot: {error}\n")
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
