"""Synthetic named layout records and region pairing. No title data required."""
from pathlib import Path
import struct
import sys
import unittest
import zlib

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import layout_members as lm
finally:
    sys.path.pop(0)


def fixture():
    d = bytearray(384)
    d[:8] = b"lyt\0\x0c\x07\0\0"
    struct.pack_into("<I",d,8,1)
    struct.pack_into("<I",d,40,48)
    for offset,kind,pos,label in ((48,2,300,b"guide"),(88,1,310,b"page"),(144,3,320,b"example")):
        d[pos:pos+len(label)] = label
        struct.pack_into("<4I",d,offset,kind,0,0xFFFFFFFF^zlib.crc32(label),pos)
    struct.pack_into("<I",d,268,255)
    return d


class Layouts(unittest.TestCase):
    def test_named_records(self):
        groups,kinds = lm.decode(fixture())
        self.assertEqual(kinds,{2:1,1:1,3:1})
        self.assertEqual(list(groups[0][1].values()),[[1],[3]])

    def test_bad_names(self):
        for k in (56,60,96,100,300,311,320):
            d = fixture()
            d[k] ^= 1
            with self.subTest(k=k), self.assertRaises(ValueError):
                lm.decode(d)

    def test_truncation(self):
        d = fixture()
        for n in (0,8,47,48,87,143,222,268,271,304,327):
            with self.subTest(n=n), self.assertRaises(ValueError):
                lm.decode(d[:n])

    def test_bad_layout(self):
        for offset,value in ((4,0),(8,2),(40,49),(40,4),(40,0xFFFFFFFF),(88,6),(268,42)):
            d = fixture()
            struct.pack_into("<I",d,offset,value)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                lm.decode(d)

    def test_keyboard_scope(self):
        def body(r):
            return {("system/swkbd/archive_"+r+"/Full.arc",b"ChangeDictionary"+r.upper().encode()):1,
                    ("test.arc",b"other"):3}
        us,eu = body("us"),body("eu")
        self.assertEqual(lm.compare(us,eu)["localized_dictionary"],1)
        eu["test.arc",b"other"] = 1
        with self.assertRaises(ValueError):
            lm.compare(us,eu)

    def test_retained_counts(self):
        doc = lm.check()
        self.assertEqual(sum(doc[r]["layout_members"] for r in lm.REGIONS),5013)


if __name__=="__main__":
    unittest.main()
