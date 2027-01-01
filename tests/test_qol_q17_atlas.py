"""Exercise the retained procedural Q17 atlas generator on synthetic data."""

import hashlib
from pathlib import Path
import struct
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qol" / "tools"))
from q17_feedback_atlas import CELLS, FRAME_ATLAS, atlas_alpha, feedback_keys, paint


def synthetic_atlas():
    atlas = bytearray(20 + 512 * 512)
    struct.pack_into("<I", atlas, 8, (512 << 6) | (512 << 19))
    atlas[13] = 0x0C
    # One synthetic opaque blade block lets the rim generator see input alpha.
    x, y = 400, 448
    offset = 20 + 64 * (y // 8 * 64 + x // 8)
    struct.pack_into("<Q", atlas, offset, 0xFFFFFFFFFFFFFFFF)
    return bytes(atlas)


def synthetic_layout(uv=(0.0, 0.0, 0.1, 0.1)):
    layout = bytearray(0x100)
    layout[:4] = b"lyt\0"
    struct.pack_into("<I", layout, 0x0C, 1)
    struct.pack_into("<II", layout, 0x24, 0x30, 0x40)
    struct.pack_into("<I", layout, 0x34, 0xC0)
    struct.pack_into("<4f", layout, 0x40 + 0x30, *uv)
    struct.pack_into("<I", layout, 0x40 + 0x6C, 0xFF)
    layout[0xC0:0xC0 + len(FRAME_ATLAS)] = FRAME_ATLAS
    return bytes(layout)


class Q17AtlasTests(unittest.TestCase):
    def test_paint_cells_gutters_and_exact_keys(self):
        atlas = synthetic_atlas()
        layout = synthetic_layout()
        result = paint(atlas, [layout] * 10)
        self.assertEqual(len(atlas), len(result))
        self.assertEqual(atlas_alpha(result, 364, 400), 255)
        self.assertEqual(atlas_alpha(result, 400, 448), 255)
        self.assertEqual(atlas_alpha(result, 272, 400), 221)
        for x, y, width, height in CELLS:
            for a in range(x - 1, x + width + 1):
                for b in (y - 1, y + height):
                    self.assertEqual(atlas_alpha(result, a, b), 0)
        self.assertEqual(hashlib.sha256(feedback_keys().encode("ascii")).hexdigest(),
                         "5032d0ea036fd72370bd3c19516e07986c4186280b2c48edfdd962b7e19e4ac3")

    def test_native_overlap_and_occupied_feedback_are_rejected(self):
        atlas = synthetic_atlas()
        touching = synthetic_layout((272 / 512, 400 / 512, 84 / 512, 16 / 512))
        with self.assertRaises(ValueError):
            paint(atlas, [touching] * 10)
        with self.assertRaises(ValueError):
            paint(atlas, [synthetic_layout()] * 9)
        first = paint(atlas, [synthetic_layout()] * 10)
        with self.assertRaises(ValueError):
            paint(first, [synthetic_layout()] * 10)


if __name__ == "__main__":
    unittest.main()
