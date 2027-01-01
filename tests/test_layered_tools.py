"""Synthetic tests for the portable layered equipment data tools."""

import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib


TOOLS = Path(__file__).resolve().parents[1] / "equipment/layered-equipment/tools"
sys.path.insert(0, str(TOOLS))

import build_assets
import catalog
import inventory
import layout
import mtg1
import palette
import romfs
import romfs_names
import typography
import western


def make_arc(entries):
    archive = bytearray(12 + 80 * len(entries))
    archive[:6] = b"ARC\0\x13\0"
    struct.pack_into("<H", archive, 6, len(entries))
    for i, (name, kind, raw) in enumerate(entries):
        archive.extend(b"\xa7\x00")
        packed = zlib.compress(raw, 9)
        struct.pack_into("<64sIIII", archive, 12 + 80*i, name.encode("ascii"), kind,
                         len(packed), len(raw) | 0x20000000, len(archive))
        archive.extend(packed)
    return bytes(archive)


def make_layout():
    data = bytearray(0x30 + layout.RECORD_SIZES[2] + layout.RECORD_SIZES[3] + 4)
    data[:4] = b"lyt\0"
    struct.pack_into("<I", data, 4, 0x70c)
    struct.pack_into("<I", data, 0x28, 0x30)
    for name, kind, at in (("sample_group", 2, 0x30), ("sample_title", 3, 0x58)):
        struct.pack_into("<IIII", data, at, kind, 0, layout.name_key(name), len(data))
        data.extend(name.encode("ascii") + b"\0")
    struct.pack_into("<I", data, 0x58 + layout.RECORD_SIZES[3], 0xff)
    return bytes(data)


def make_messages(strings):
    start = 36 + 12 * len(strings)
    data = bytearray(start)
    for i, word in enumerate(strings):
        encoded = word.encode("utf-16le")
        size = len(encoded) // 2
        struct.pack_into("<III", data, 36 + 12*i, len(data), size, size)
        data.extend(encoded)
    struct.pack_into("<9I", data, 0, 0x00646d6c, 0x1010b, len(strings), 0, 0, 0, 0, 36, len(data))
    return bytes(data)


def make_bank(revision, slot=0, marker=False):
    data = bytearray(mtg1.BANK_SIZE)
    struct.pack_into("<4sIII", data, 0, b"MTG1", 1, slot, revision)
    struct.pack_into("<I", data, 40, 1)
    struct.pack_into("<H", data, mtg1.HEADER_SIZE + 28, 34)
    if marker:
        offset = mtg1.HEADER_SIZE + mtg1.ITEM_SIZE
        data[offset:offset+4] = b"\xffMT2"
        data[offset+8:offset+9] = b"\xfe"
    struct.pack_into("<I", data, len(data)-4, mtg1.checksum(data[:-4]))
    return bytes(data)


class ArchiveTests(unittest.TestCase):
    def test_preservation_and_bounded_read(self):
        original = make_arc([("sample", 3, b"old"), ("unrelated", 7, b"unchanged")])
        members = layout.archive_members(original)
        result = layout.replace_members(original, {("sample", 3): b"a replacement"})
        after = layout.archive_members(result)
        self.assertEqual(layout.read_member(result, after["sample", 3]), b"a replacement")
        _, old_start, old_size, _ = members["unrelated", 7]
        _, new_start, new_size, _ = after["unrelated", 7]
        self.assertEqual(original[old_start:old_start+old_size], result[new_start:new_start+new_size])
        damaged = bytearray(original)
        struct.pack_into("<I", damaged, 12 + 72, 1)
        with self.assertRaises(ValueError):
            layout.read_member(damaged, layout.archive_members(damaged)["sample", 3])
        with self.assertRaises(ValueError):
            layout.archive_members(original[:20])
        invalid = bytearray(original)
        struct.pack_into("<I", invalid, 92 + 76, old_start - 100)
        with self.assertRaises(ValueError):
            layout.archive_members(invalid)

    def test_clone_and_validate_native_layout(self):
        original = make_layout()
        updated = layout.clone_layout(original, (("custom", "sample_title", "sample_title", "sample_group", 12.0),), "Example")
        rows, _ = layout.layout_rows(updated)
        self.assertEqual([row[0] for row in rows], ["sample_group", "sample_title", "custom"])
        offset = rows[-1][2]
        pointer, length = struct.unpack_from("<II", updated, offset + 0x14)
        self.assertEqual(updated[pointer:pointer+2*length].decode("utf-16le"), "Example")
        self.assertEqual(struct.unpack_from("<f", updated, offset+0x34)[0], 12.0)
        bad = bytearray(original)
        struct.pack_into("<I", bad, 0x30+0xc, len(bad))
        with self.assertRaises(ValueError):
            layout.layout_rows(bad)
        with self.assertRaises(ValueError):
            layout.layout_rows(original[:0x40])

    def test_hall_palette_generation(self):
        count = 10
        size = layout.RECORD_SIZES[2]
        data = bytearray(0x30 + count*size + 4)
        data[:4] = b"lyt\0"
        struct.pack_into("<II", data, 4, 0x70c, 0)
        struct.pack_into("<I", data, 0x28, 0x30)
        code_start = palette.TABLE[False] - 0x100000
        code = bytearray(code_start + 12*count)
        for i in range(count):
            name = f"ui415_sample{i}"
            struct.pack_into("<IIII", data, 0x30+i*size, 2, 0, layout.name_key(name), len(data))
            struct.pack_into("<3I", code, code_start+12*i, layout.name_key(name), 0, 4)
            data.extend(name.encode("ascii") + b"\0")
        struct.pack_into("<I", data, 0x30 + count*size, 0xff)
        textures = [(f"lyt\\texture\\lby_color{i}", 2, bytes([i + 1])) for i in range(2)]
        for name, _, _ in textures:
            data.extend(name.encode("ascii") + b"\0")
        home = make_arc([("lyt\\lobby\\ui415", layout.LAYOUT_TYPE, bytes(data)), *textures])
        before = make_arc([("original", 7, b"safe")])
        output, rows, note = palette.build(before, home, code, False)
        self.assertEqual(len(rows), count)
        self.assertEqual(note["groups"], count)
        members = layout.archive_members(output)
        self.assertEqual(layout.read_member(output, members["original", 7]), b"safe")
        alias = layout.read_member(output, members["lyt\\lobby\\tm415", layout.LAYOUT_TYPE])
        self.assertEqual(layout.layout_rows(alias)[0][0][0], "tm415_sample0")


class NativeCatalogTests(unittest.TestCase):
    def test_font_aliases_and_duplicate_guard(self):
        data = bytearray(36 + 392 * 20)
        struct.pack_into("<4I", data, 0, 6579820, 3, 392, 1)
        struct.pack_into("<2I", data, 28, 36, len(data))
        rows = [(42, 8), (126, 8), (42, 7), (126, 8)] + [(i, 5) for i in range(512, 900)]
        for i, (point, width) in enumerate(rows):
            struct.pack_into("<I8xB", data, 36 + i * 20, point, width)

        def read_metrics():
            return western.font_metrics(make_arc([(r"loc\lyt\font\font_loc", 1, data)]))[0]

        widths = read_metrics()
        self.assertEqual((len(widths), widths["*"], widths["~"]), (390, 7, 8))
        struct.pack_into("<I", data, 36 + 100 * 20, 512)
        with self.assertRaisesRegex(ValueError, "aliases"):
            read_metrics()

    def test_messages_and_localized_label_tables(self):
        sample = make_messages(["", "Example A", "Example B"])
        self.assertEqual(catalog.names(sample, 3), ["", "Example A", "Example B"])
        bad = bytearray(sample)
        struct.pack_into("<I", bad, 36 + 12, len(bad)+2)
        with self.assertRaises(ValueError):
            catalog.names(bad, 3)
        with self.assertRaises(ValueError):
            catalog.names(sample, 2)
        messages = western.load(TOOLS / "messages.tsv")
        self.assertEqual(tuple(messages), western.LANG)
        self.assertTrue(all("weaponTitle" in labels for labels in messages.values()))
        self.assertEqual(catalog.initials("长剑X"), "CJ")

    def test_grouping_and_inequivalent_types(self):
        records = {part: [] for part in inventory.PARTS}
        keys = {loc: {"bladeLabel": "Blade", "gunnerLabel": "Gunner", "bothLabel": "Both"}
                for loc in western.LANG}
        widths = {chr(i): 6 for i in range(32, 127)}
        for index, part in enumerate(inventory.PARTS):
            records[part].append(dict(id=index+1, models=[3, 3], flags=15, rarity=8,
                                      relic=False, names=["Example"]*5, show=True))
        rows = inventory.group(records, keys, widths)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ids"], [1, 2, 3, 4, 5])
        self.assertEqual(rows[0]["sex"], 3)
        self.assertEqual(rows[0]["rank"], 0)
        records[inventory.PARTS[-1]][0]["rarity"] = 7
        self.assertEqual(len(inventory.group(records, keys, widths)), 2)

    def test_type_and_alignment_text_checks(self):
        widths = {chr(i): 10 for i in range(32, 127)}
        phrase = "An example of a longer localized help row"
        result = western.pages(phrase, widths)
        self.assertEqual(" ".join(result).replace("\n", " "), phrase)
        self.assertTrue(all(len(line) <= 21 for page in result for line in page.splitlines()))
        self.assertEqual(typography.shorten("Example (Gunner)", "eng", ("Blade", "Gunner", "Both")), "Example (Gnr.)")
        self.assertAlmostEqual(typography.extent("ABC", widths, 10), 30*10*1.08/14+2)


class Tm5nTests(unittest.TestCase):
    def test_compact_table_and_readback(self):
        entries = ["Example", "Example", "Écho"]
        data = romfs_names.pack(entries, 2, expected_count=3)
        digest = romfs_names.hash_words(data)
        self.assertEqual(romfs_names.unpack(data, 2, expected_count=3, expected_hash=digest), entries)
        offsets = struct.unpack_from("<3I", data, 16)
        self.assertEqual(offsets[0], offsets[1])
        with self.assertRaises(ValueError):
            romfs_names.unpack(data, 3, expected_count=3)
        with self.assertRaises(ValueError):
            romfs_names.unpack(data[:-1], 2, expected_count=3)
        with self.assertRaises(ValueError):
            romfs_names.unpack(data, 2, expected_count=3, expected_hash=digest ^ 1)
        altered = bytearray(data)
        struct.pack_into("<I", altered, 16, 1)
        with self.assertRaises(ValueError):
            romfs_names.unpack(altered, 2, expected_count=3)
        struct.pack_into("<I", altered, 16, 999)
        with self.assertRaises(ValueError):
            romfs_names.unpack(altered, 2, expected_count=3)
        with self.assertRaises(ValueError):
            romfs_names.pack(["A\0B"], 1, expected_count=1)

    def test_localized_inventory_export(self):
        source = 'struct Names { const char16_t* text[5]; };\n{{u"A",u"B",u"C",u"D",u"E"}}\n'
        reduced, files = romfs_names.export(source, expected_count=1)
        self.assertIn("{{1}}", reduced)
        self.assertNotIn('u"', reduced)
        self.assertEqual(tuple(files), tuple(romfs_names.paths()))
        self.assertEqual(romfs_names.unpack(files["ger/data/tm5_names.dat"], 4, expected_count=1), ["D"])


class Mtg1Tests(unittest.TestCase):
    def test_native_bank_compatibility_and_recovery(self):
        old = make_bank(0xffffffff)
        new = make_bank(1, marker=True)
        info = mtg1.inspect_file(old + new, 0)
        self.assertEqual(info["active"], 1)
        self.assertEqual(info["state"], "both-valid")
        self.assertEqual(info["banks"][0]["markers"], 0)
        self.assertEqual(info["banks"][1]["markers"], 1)
        self.assertEqual(info["banks"][1]["hints"], 1)
        self.assertEqual(info["banks"][1]["bindings"], 1)
        self.assertEqual(mtg1.inspect_file(old + new[:100], 0)["active"], 0)
        damaged = bytearray(new)
        damaged[100] ^= 1
        self.assertEqual(mtg1.inspect_file(old + damaged, 0)["state"], "single-valid")
        self.assertEqual(mtg1.inspect_file(old, 1)["state"], "invalid")
        self.assertEqual(mtg1.inspect_file(b"", 0)["state"], "invalid")
        self.assertEqual(mtg1.inspect_file(None, 0)["state"], "absent")

    def test_unknown_format_and_revision(self):
        bad = bytearray(make_bank(5))
        struct.pack_into("<I", bad, 4, 2)
        struct.pack_into("<I", bad, len(bad)-4, mtg1.checksum(bad[:-4]))
        with self.assertRaises(ValueError):
            mtg1.parse_bank(bad, 0)
        with self.assertRaises(ValueError):
            mtg1.parse_bank(make_bank(0), 0)
        self.assertFalse(mtg1.newer_revision(5, 5))
        self.assertFalse(mtg1.newer_revision(0x80000000, 0))


class RomfsTests(unittest.TestCase):
    def test_private_unencrypted_romfs_and_bounds(self):
        name = "sample.dat".encode("utf-16le")
        table_size = 32 + (len(name)+3)//4*4
        start = 512 + 4096
        data_offset = 64 + table_size
        image = bytearray(10 * 512)
        image[256:260] = b"NCCH"
        image[0x18f] = 4
        struct.pack_into("<Q", image, 0x118, int("0004000000126300", 16))
        struct.pack_into("<II", image, 0x1b0, 1, 9)
        image[512:516] = b"IVFC"
        struct.pack_into("<10I", image, start, 40, 0, 0, 40, 24, 0, 0, 64, table_size, data_offset)
        struct.pack_into("<IIQQII", image, start+64, 0, 0, 0, 4, 0, len(name))
        image[start+64+32:start+64+32+len(name)] = name
        image[start+data_offset:start+data_offset+4] = b"demo"
        with tempfile.TemporaryDirectory(dir=os.environ.get("LAYERED_TEST_TEMP")) as temp:
            root = Path(temp)
            dest = root / "00040000/00126300/content/00000000.app"
            dest.parent.mkdir(parents=True)
            dest.write_bytes(image)
            parsed = romfs.RomFS(root, "usa", False)
            self.assertEqual(parsed.get("sample.dat"), b"demo")
            image[start+64+24:start+64+32] = struct.pack("<II", 0, 0xffffffff)
            dest.write_bytes(image)
            with self.assertRaises(ValueError):
                romfs.RomFS(root, "usa", False)

    def test_private_output_guard(self):
        with self.assertRaises(ValueError):
            build_assets.private_output(TOOLS / "private-output")


if __name__ == "__main__":
    unittest.main()
