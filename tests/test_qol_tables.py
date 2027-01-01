"""Synthetic fixtures for the private Q14 and Q17 input generators."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qol/tools"))
import private_tables as tables


class PrivateTables(unittest.TestCase):
    def test_q14_roster_and_corruption(self):
        code = bytearray(4096)
        table = tables.BASE + 512
        region = "synthetic"
        tables.SITES[region] = tables.BASE, table
        self.addCleanup(tables.SITES.pop, region)
        struct.pack_into("<II", code, 0, 0xE3570000, 0x0A000033)
        struct.pack_into("<I", code, 0x128, table)
        first = 10000
        for n, length in enumerate([8, 4, 13, 19, 7, 5, 28]):
            offset = 1024 + 80 * n
            struct.pack_into("<I", code, 512 + (6 + n) * 4, offset + tables.BASE)
            struct.pack_into(f"<{length + 1}H", code, offset, *range(first, first + length), 65535)
            first += length
        groups = tables.rotation_groups(code, region)
        text = tables.render_quests(groups)
        self.assertEqual(text.count(b","), 84)
        self.assertEqual(len(text.splitlines()), 7)
        with self.assertRaisesRegex(ValueError, "unique"):
            tables.render_quests([*groups, groups[0]])
        code[0] ^= 1
        with self.assertRaisesRegex(ValueError, "rotation gate"):
            tables.rotation_groups(code, region)

    def test_opaque_span_repeat_and_fallback(self):
        atlas = bytearray(20 + 64)
        struct.pack_into("<I", atlas, 8, 8 << 6 | 8 << 19)
        atlas[13] = 0x10
        uv = (0, 0, 1, 1)
        self.assertEqual(tables.opaque_span(atlas, uv), (0, 0, 256, 256))
        index = 20 + (tables.ia8_texel(8, 4, 4) - 20) // 2
        atlas[index] = 15
        self.assertEqual(tables.opaque_span(atlas, uv), (112, 112, 176, 176))
        self.assertEqual(tables.opaque_span(atlas, uv, repeat_u=True), (0, 112, 256, 176))
        with self.assertRaisesRegex(ValueError, "LYT"):
            tables.span_table(b"bad", {})


if __name__ == "__main__":
    unittest.main()
