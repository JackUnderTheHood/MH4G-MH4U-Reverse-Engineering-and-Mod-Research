"""Synthetic unit tests for the independently executable damage-analysis tools."""

from dataclasses import replace
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest


COMPONENT = Path(__file__).resolve().parents[1] / "combat/damage-display"
sys.path.insert(0, str(COMPONENT / "shared/tools"))
sys.path.insert(0, str(COMPONENT / "native-cro/tools"))

from copied_arena import (ARENA_BYTES, CAPACITY, RECORD_BYTES, Cursor, InvalidArena,
                          consume_arena, decode_record)
from event_model import (EvidenceKind, Link, Observation, Proof, REQUIRED_PROOF,
                         confirm_loss, format_uint32)
from verify_sources import sha256, verify


def synthetic_arena(epoch, produced, amount=39):
    """A deliberately artificial fixture, with identity tokens that are not game pointers."""
    blob = bytearray(ARENA_BYTES)
    words = {0x00: 0x31434444, 0x04: 1, 0x1C: epoch, 0x20: ARENA_BYTES,
             0x24: 0x31424752, 0x2C: 0x3143444C, 0x40: produced % CAPACITY,
             0x44: min(produced, CAPACITY), 0x50: CAPACITY, 0x54: RECORD_BYTES,
             0x58: produced, 0x5C: 0x3241544D, 0x3FFC: 0x32424752}
    for offset, value in words.items():
        struct.pack_into("<I", blob, offset, value)
    for sequence in range(max(0, produced - CAPACITY) + 1, produced + 1):
        offset = 0x100 + ((sequence - 1) % CAPACITY) * RECORD_BYTES
        struct.pack_into("<16I", blob, offset, 0x10000, 0x500, RECORD_BYTES, sequence,
                         epoch, 0xD001, 7, 1, amount, 1, 11, 7, 0, 0, 0, 0x32434552)
    return bytes(blob)


def change_word(blob, offset, value):
    changed = bytearray(blob)
    struct.pack_into("<I", changed, offset, value)
    return bytes(changed)


class CopiedArenaTests(unittest.TestCase):
    def test_baseline_and_independent_equal_hits(self):
        baseline = consume_arena(synthetic_arena(9, 2), 9)
        self.assertTrue(baseline.baseline_changed)
        self.assertEqual(baseline.cursor, Cursor(9, 2))
        self.assertEqual(baseline.events, ())
        batch = consume_arena(synthetic_arena(9, 4), 9, baseline.cursor)
        self.assertEqual([e.sequence for e in batch.events], [3, 4])
        self.assertEqual([e.amount for e in batch.events], [39, 39])
        self.assertEqual(batch.missed, 0)
        self.assertEqual(consume_arena(synthetic_arena(9, 4), 9, batch.cursor).events, ())

    def test_overwrite_rollback_and_new_epoch(self):
        batch = consume_arena(synthetic_arena(1, 34), 1, Cursor(1, 0))
        self.assertEqual(batch.missed, 2)
        self.assertEqual([e.sequence for e in batch.events], list(range(3, 35)))
        with self.assertRaises(InvalidArena):
            consume_arena(synthetic_arena(1, 33), 1, batch.cursor)
        changed = consume_arena(synthetic_arena(2, 1), 2, batch.cursor)
        self.assertTrue(changed.baseline_changed)
        self.assertEqual(changed.events, ())

    def test_validate_consumed_records_and_reject_bad_layout(self):
        blob = synthetic_arena(1, 2)
        cursor = Cursor(1, 2)
        for offset, value in [(0x18, 1), (0x40, 9), (0x44, 3), (0x1C, 2),
                              (0x3FFC, 0), (0x100 + 0x0C, 2), (0x100 + 0x24, 2),
                              (0x100 + 0x20, 0), (0x100 + 0x2C, 8)]:
            with self.subTest(offset=offset), self.assertRaises(InvalidArena):
                consume_arena(change_word(blob, offset, value), 1, cursor)
        with self.assertRaises(InvalidArena):
            consume_arena(blob[:-1], 1, cursor)
        with self.assertRaises(InvalidArena):
            consume_arena(bytearray(blob), 1, cursor)
        self.assertEqual(cursor, Cursor(1, 2))

    def test_record_upper_bound_and_ordinal(self):
        blob = synthetic_arena(3, 1, 0x7FFFFFFF)
        event = decode_record(blob[0x100:0x140], 1, 3)
        self.assertEqual(event.amount, 0x7FFFFFFF)
        with self.assertRaises(InvalidArena):
            decode_record(blob[0x100:0x140], 2, 3)
        with self.assertRaises(InvalidArena):
            decode_record(change_word(blob[0x100:0x140], 0x20, 0x80000000), 1, 3)


class EventEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.c = Observation(EvidenceKind.CONTRIBUTION, 1, 6, 7, 2, 3, 11, 4,
                             source_class=1, source_token=10, contribution=62)
        self.h = Observation(EvidenceKind.HP_COMPLETE, 1, 7, 7, 2, 3, 12, 4,
                             old_hp=18, raw_new_hp=-44, final_hp=0,
                             state_after=4, state_final=4, complete=True)
        self.link = Link(1, 6, 7, 99, REQUIRED_PROOF)

    def test_contribution_vs_completed_hp(self):
        event = confirm_loss(self.c, self.h, self.link)
        self.assertEqual(event.actual_hp_loss, 18)
        self.assertEqual(event.contribution, 62)
        # Raw intermediate HP is not used as the final amount.
        self.assertEqual(confirm_loss(self.c, replace(self.h, raw_new_hp=123), self.link), event)
        other = confirm_loss(replace(self.c, sequence=8), replace(self.h, sequence=9),
                             replace(self.link, contribution_sequence=8, hp_sequence=9))
        self.assertNotEqual(other, event)

    def test_reject_unproved_or_mismatched_attribution(self):
        for change in (dict(victim=8), dict(generation=3), dict(thread=4), dict(state_final=5),
                       dict(complete=False), dict(epoch=2), dict(final_hp=18), dict(final_hp=20),
                       dict(final_hp=-1), dict(old_hp=0x80000000), dict(sequence=6)):
            with self.subTest(change=change):
                self.assertIsNone(confirm_loss(self.c, replace(self.h, **change), self.link))
        self.assertIsNone(confirm_loss(self.c, self.h, replace(self.link, proof=Proof.IDENTITY)))
        self.assertIsNone(confirm_loss(replace(self.c, source_class=2), self.h, self.link))

    def test_format_full_uint32(self):
        for value in (0, 999, 1000, 1234, 0x7FFFFFFF, 0xFFFFFFFF):
            self.assertEqual(int(format_uint32(value)), value)
        with self.assertRaises(ValueError):
            format_uint32(-1)
        with self.assertRaises(ValueError):
            format_uint32(0x100000000)


class AuthoredManifestTests(unittest.TestCase):
    def test_exported_authored_files(self):
        count, errors = verify(COMPONENT, COMPONENT / "native-cro/source-manifest.json", allow_line_endings=True)
        self.assertEqual(count, 82)
        self.assertEqual(errors, [])

    def test_manifest_detects_modification_and_path_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            data = b"fixture\r\n"
            (base / "file.c").write_bytes(data.replace(b"\r\n", b"\n"))
            manifest = dict(schema=1, baseline="EV532", ev532=[], files=[
                dict(path="file.c", sha256=sha256(data), normalized_lf_sha256=sha256(b"fixture\n"))])
            path = base / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertTrue(verify(base, path)[1])
            self.assertEqual(verify(base, path, True)[1], [])
            (base / "file.c").write_bytes(b"changed\n")
            self.assertTrue(verify(base, path, True)[1])
            manifest["files"][0]["path"] = "../outside.c"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertIn("invalid or duplicate manifest path", verify(base, path)[1][0])


if __name__ == "__main__":
    unittest.main()
