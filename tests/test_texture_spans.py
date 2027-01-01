"""Synthetic texture directories and label-independent pitch controls."""
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    from texture_spans import check, shape, grid, words
finally:
    sys.path.pop(0)


class TextureSpans(unittest.TestCase):
    def test_partial_blocks(self):
        self.assertEqual(grid(15,13,1,11),(16,2))
        self.assertEqual(grid(64,64,5,12),(16,1))
        self.assertEqual(grid(5,2,0,14),(4,2))
        self.assertEqual(grid(1,2,0,14),(0,2))

    def test_directory_origin_and_final_size(self):
        for faces in (1,6):
            head = words(0x584554,(2 if faces==1 else 6)<<28|0xa5,16<<6|16<<19|2,0x10b00|faces)
            head += bytes(0 if faces==1 else 108)
            body = words(*(160*j+offset for j in range(faces) for offset in (0,128)))+bytes(160*faces)
            row = shape(head+body)
            self.assertEqual(row[:6],(16,16,2,faces,11,len(head)+8*faces))
            for bad in (body[:-1],body+b"x",body[:7],bytes(len(body)),body[:4]+words(129)+body[8:]):
                with self.assertRaises(ValueError):
                    shape(head+bad)
            for k in (0,4,8,12):
                b = bytearray(head+body)
                b[k] ^= 1
                with self.assertRaises(ValueError):
                    shape(b)

    def test_population(self):
        data = list(check().values())
        self.assertEqual(sum(r["files"] for r in data),107018)
        self.assertEqual(sum(r["levels"] for r in data),360497)
        self.assertEqual(sum(r["native_reads"] for r in data),586)
