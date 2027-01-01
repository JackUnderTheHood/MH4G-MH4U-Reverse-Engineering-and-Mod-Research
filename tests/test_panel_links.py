"""Validate synthetic LANL sections and aggregate Arena evidence without a title."""
from collections import Counter
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import panel_links
    import arena_layouts
finally:
    sys.path.pop(0)


def sample(remap=False):
    data = bytearray(112)
    struct.pack_into("<4sIIII",data,0,b"lanl",5,2,20,0)
    struct.pack_into("<6I2i",data,20,52,0,100,1,1,8,-1,-1)
    struct.pack_into("<4I",data,52,0x20010,68,1001,2002)
    struct.pack_into("<8f",data,68,0,16,0,0,7,48,0,0)
    struct.pack_into("<IIHH",data,100,1001,2003 if remap else 2002,0,0)
    return data


class PanelLists(unittest.TestCase):
    def test_nullable_and_ranges(self):
        for remap in (True,False):
            stats = Counter()
            slots,patch = panel_links.parse(sample(remap),stats)
            self.assertEqual(slots,[(20,52,1,100,1,8),None])
            self.assertEqual(patch,{12:20,20:52,28:100,56:68})
            self.assertEqual(stats["early_tail"],1)
            self.assertEqual(stats["alternate"],int(remap))
            self.assertEqual(stats["identical"],int(not remap))

    def test_negative(self):
        for offset,n in ((0,0),(4,4),(8,127),(12,24),(16,20),(20,56),(24,4),(28,96),(32,2),
                         (36,2),(40,4),(44,8),(52,16),(56,72),(60,0),(68,1),(84,0),(108,65536)):
            with self.subTest(offset=offset,value=n),self.assertRaises(ValueError):
                d = sample()
                struct.pack_into("<I",d,offset,n)
                panel_links.parse(d,Counter())
        for n in (0,11,19,20,52,68,84,100,111,113):
            with self.assertRaises(ValueError):
                panel_links.parse((sample()+bytes(4))[:n],Counter())

    def test_pair_rules(self):
        a = panel_links.western_name("system/swkbd/archive_us/Full.arc",b"ChangeDictionaryUS","usa")
        b = panel_links.western_name("system/swkbd/archive_eu/Full.arc",b"ChangeDictionaryEU","eur")
        self.assertEqual(a,b)
        self.assertEqual(panel_links.western_name("other.arc",b"ChangeDictionaryEU","eur")[1],
                         b"ChangeDictionaryEU")
        left = {(str(k),b"default"):(1,2,3,4) for k in range(726)}
        left[a] = (6,162,330,78)
        right = dict(left)
        right[b] = (6,282,574,78)
        panel_links.contrast(left,right)
        right["0",b"default"] = (1,1,3,4)
        with self.assertRaises(ValueError):
            panel_links.contrast(left,right)

    def test_aggregates(self):
        t = panel_links.check()
        self.assertEqual(sum(v["tracks"] for v in t.values()),90385)
        self.assertEqual(sum(v["keys"] for v in t.values()),317032)
        a = arena_layouts.check()
        self.assertEqual(sum(v["owners"] for v in a.values()),726)


if __name__=="__main__":
    unittest.main()
