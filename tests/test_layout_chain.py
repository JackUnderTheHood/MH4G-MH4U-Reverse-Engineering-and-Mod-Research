"""LYT capacity, hierarchy and pointer controls. No title files or CPU library needed."""
from collections import Counter
from pathlib import Path
import struct
import sys
import unittest
import zlib

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import layout_chain as lc
finally:
    sys.path.pop(0)


def sample(with_text):
    d = bytearray(384)
    d[:8] = b"lyt\0\x0c\x07\0\0"
    struct.pack_into("<10I",d,8,1,0,1,1,0,1,0,48,48,380)
    for p,kind,level,ref,name in ((48,2,0,328,b"window"),(88,0,1,0,b""),(196,3,1,336,b"title")):
        if name:
            d[ref:ref+len(name)] = name
        crc = 0xFFFFFFFF^zlib.crc32(name) if name else 0
        struct.pack_into("<4I",d,p,kind,level,crc,ref)
    struct.pack_into("<I",d,320,255)
    if with_text:
        struct.pack_into("<3I",d,216,344,2,2)
        struct.pack_into("<3H",d,344,65,66,0)
    return d


class LayoutChain(unittest.TestCase):
    def test_nullable(self):
        for on in (False,True):
            totals = Counter()
            seq,fix,amounts = lc.audit(sample(on),totals)
            self.assertEqual(amounts,(1,3,1,0,1,1,0,0))
            self.assertEqual([x[0] for x in seq],[2,0,3])
            self.assertEqual((totals["unnamed"],totals["empty_text"]),(1,int(not on)))
            self.assertEqual(fix[380],lc.RAW+48)
            self.assertEqual(fix.get(216),lc.RAW+344 if on else None)
            self.assertNotIn(100,fix)

    def test_bad_records(self):
        for pos,value in ((16,0),(16,2),(28,0),(44,384),(52,1),(92,0),(96,1),
                          (200,3),(216,0),(216,345),(216,382),(220,1),(224,0),
                          (224,4),(320,254),(344,0),(348,1),(380,1)):
            with self.subTest(pos=pos,value=value),self.assertRaises(ValueError):
                d = sample(True)
                struct.pack_into("<I",d,pos,value)
                lc.audit(d,Counter())

    def test_public_totals(self):
        rows = lc.check()
        self.assertEqual(sum(r["nodes"] for r in rows.values()),502498)
        self.assertEqual(sum(r["empty_text"] for r in rows.values()),34)


if __name__=="__main__":
    unittest.main()
