"""Synthetic controls for the v1.2.8 private generators. No titles or old builds needed."""
from __future__ import annotations

from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prepare128
import resources128
import release128
import common_arts as arts
import glyph_inputs as glyph
import quest_arts
import valor_contexts as commands
from stage import digest, read_json


def cue_blob():
    data = bytearray(0x418)
    struct.pack_into("<4sIHHI", data, 0, b"MSS\0", 0x20120123, 1, 512, 0)
    struct.pack_into("<512H", data, 16, 0, *([65535] * 511))
    struct.pack_into("<2I", data, 0x410, 7, len(data))
    return bytes(data) + struct.pack("<4I", 7, 0, 0, 0)


def xfs_scalar(value):
    fields = struct.pack("<3I", 4, 0, 1) + struct.pack("<IB35x", 52, 5) + b"id\0"
    obj = struct.pack("<HHIIH", 1, 0, 10, 1, value)
    return struct.pack("<4sHHqii", b"XFS\0", 15, 1, 1, 1, len(fields)) + fields + obj


class Inputs(unittest.TestCase):
    def test_donor_plan(self):
        rows = resources128.profiles()
        self.assertEqual(rows["usa"], rows["eur"])
        donors = {v for r in rows.values() for v in r["donors"].values()}
        self.assertEqual(len(donors), 9)
        self.assertEqual(len(donors & release128.plan()["kit_inputs"].keys()), 2)
        book = read_json(resources128.kits.BOOK)["kits"]
        for r, n in (("jpn", 65), ("usa", 106), ("eur", 106)):
            self.assertEqual(len(resources128.routes(r, book)), n)
        fields = prepare128.template()["compilation"]
        self.assertEqual(len(fields), 11)
        self.assertFalse(any(fields.values()))

    def test_archive_read_scope(self):
        body = b"example"
        key = digest(body)
        plan = {"jpn": {"donors": {"data/test.arc": key}}}
        with TemporaryDirectory() as folder:
            p = Path(folder) / "donor.zip"
            with ZipFile(p, "x") as out:
                out.writestr("ignored/other.arc", body)
            with self.assertRaisesRegex(ValueError, "Need earlier"):
                resources128.donors([p], plan)
            with ZipFile(p, "a") as out:
                out.writestr("jpn/data/test.arc", body)
            self.assertEqual(resources128.donors([p], plan), {key: body})

    def test_motion_cue_relocation(self):
        original = cue_blob()
        addition = struct.pack("<4I", 2, 0, 0, 0)
        merged = arts.add_blocks(original, {2: addition})
        self.assertEqual(list(arts.blocks(merged)), [2, 7])
        self.assertEqual(arts.blocks(merged)[7], original[-16:])
        with self.assertRaisesRegex(ValueError, "Occupied"):
            arts.add_blocks(original, {7: addition})
        with self.assertRaisesRegex(ValueError, "extent"):
            arts.add_blocks(original, {3: addition})

    def test_direct_request_filter(self):
        sample = bytearray(80)
        sample[17:19] = bytes([10, 15])
        sample[28:30] = bytes([50, 127])
        group = {4: (0, [("sample", sample)])}
        row = bytearray(92)
        row[2:4] = bytes([10, 50])
        struct.pack_into("<I", row, 8, 1)
        struct.pack_into("<H", row, 30, 4)
        self.assertEqual(arts.sample_for(row, group)[0], "sample")
        for selector, velocity in ((9, 50), (16, 50), (12, 49)):
            row[2:4] = bytes([selector, velocity])
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                arts.sample_for(row, group)
        row[2:4] = bytes([255, 255])
        sample[8] = 1
        with self.assertRaisesRegex(ValueError, "weighted"):
            arts.sample_for(row, group)

    def test_crop_and_uv(self):
        data = bytearray(glyph.MASK_BYTES)
        # Interleaved pixel order. Two nonzero texels sum to three in the first cell.
        data[0] = 0x21
        self.assertEqual(glyph.alpha(data, 0, 0), 1)
        self.assertEqual(glyph.alpha(data, 1, 0), 2)
        self.assertEqual(glyph.measure(data, 0), ((0, 0, 3, 2), (0, 0, 2, 2)))
        data[0] = 0x11
        with self.assertRaisesRegex(ValueError, "Empty"):
            glyph.measure(data, 0)
        with self.assertRaisesRegex(ValueError, "revision"):
            glyph.generate(data)
        mesh = glyph.mesh([(1, 2, 21, 27)] * 50)
        self.assertEqual(len(mesh), 6464)
        x, y, u, v = struct.unpack_from("<4f", mesh, 64)
        self.assertEqual((x, y, u, v), (0, 0, 73 / 1024, 1 - 2 / 1024))
        self.assertEqual(struct.unpack_from("<4f", mesh, 6464 - 16), (1, 1, 1, 0))

    def test_xfs_boundaries(self):
        data = xfs_scalar(37)
        self.assertEqual(commands.xfs(data), {"id": 37})
        for changed in (data[:-1], data + b"x", b"BAD!" + data[4:],
                        data[:-14] + b"\2" + data[-13:]):
            with self.assertRaises(ValueError):
                commands.xfs(changed)
        with self.assertRaisesRegex(ValueError, "Expected"):
            commands.decode(data)

    def test_independent_data_windows(self):
        original = bytearray()
        sites = []
        for i in range(44):
            sites.append(0x100000 + len(original) + 44)
            original.extend(bytes([i]) * 88)
        header = " ".join(hex(p) for p in sites).encode()
        regional = bytearray()
        expected = {}
        for i in reversed(range(44)):
            regional.extend(bytes([200, 201]) * i)
            expected[sites[i]] = 0x100000 + len(regional) + 44
            regional.extend(bytes([i]) * 88)
        self.assertEqual(commands.relocate(header, original, regional), expected)
        for failure in (regional + bytes([8]) * 88, regional[:-1]):
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                commands.relocate(header, original, failure)

    def test_bad_revisions(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            quest_arts.repair(b"not the donor", b"not a group")
        with self.assertRaisesRegex(ValueError, "Slide"):
            quest_arts.checked_stream(b"", bytes(1054))
        for operation in (arts.blocks, arts.samples, arts.requests, arts.dependencies):
            with self.assertRaises(ValueError):
                operation(b"" if operation != arts.dependencies else {})


if __name__ == "__main__":
    unittest.main()
