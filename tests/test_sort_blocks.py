"""Check the expected CPU key model independently of the private replay."""
from collections import Counter
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0, str(TOOLS))
try:
    import sort_blocks as sort
finally:
    sys.path.pop(0)


class SortFields(unittest.TestCase):
    def test_lanes_and_rounding(self):
        self.assertEqual(sort.depth((1,2,3),(4,5,6),(-3,-7,-11,-0.75)),163.75)
        self.assertEqual(sort.depth((1,1,1),(0,0,0),(-1,2**25,-2**25,0)),1)
        for start in (0, 10, 15, 16, 65535):
            for shift in (-0.75, 0.75):
                d = start + shift
                inv = 32767 - max(0, min(32767, int(d)))
                actual = sort.key("wide", d, 0xffef, 0, 0, 0)
                self.assertEqual(actual, (inv << 17) + 15)

    def test_clamp_after_word_addition(self):
        key = sort.key
        self.assertEqual(key("wide",1.75,0,0,150,0), (32766 << 17) + 4800)
        self.assertEqual(key("wide",0.75,0,0,150,0), 32767 << 17)
        self.assertEqual(key("wide",0.75,0,0,-100,0), (32767 << 17) - 3200)
        self.assertEqual(key("wide",0.75,0,0,0x7fffffff,0), 0)
        self.assertEqual(key("wide",32768,0,0,0xffffffff,0), 0)
        self.assertEqual(key("wide",32768,0,0x30,16,0), 0x600)

    def test_narrow_lane_and_bypass(self):
        key = sort.key
        for kind in ("short","short8"):
            self.assertEqual(key(kind,0,8,0,100,0),key(kind,16,8,0,-100,0))
            self.assertEqual(key(kind,15,8,0,0,0),0x1000008)
        self.assertEqual(key("byte",None,6,0,0,0,0x8000),0x200006)
        self.assertEqual(key("constant",None,6,0,0,0,0x8000),0xc00006)
        self.assertEqual(key("constant",None,6,0,0,0,0x7f00),0xdfc006)
        self.assertEqual(key("constant",None,6,0,0,0,0xff00),0xdfc006)
        self.assertEqual(key("number",None,13,0,0,-1),0x8d)
        with self.assertRaises(ValueError):
            key("unknown",0,8,0,0,0)

    def test_path_coverage(self):
        self.assertEqual(Counter(p for p,_ in sort.cases()),dict(wide=282,short=107,short8=75,
                         reuse=30,constant=38,number=31,byte=7,number8=14))
