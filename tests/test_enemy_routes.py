"""Test route semantics with synthetic room graphs and retained regional counts."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import enemy_routes as er
finally:
    sys.path.pop(0)


def example():
    d = bytearray(284)
    for cell,value in ((0x38,192),(196,224),(0x3C,208),(212,280)):
        struct.pack_into("<I",d,cell,value)
    d[192] = d[208] = 1
    d[200] = d[216] = 255
    for i,r in enumerate(((0,1,1,2),(1,0,2,1),(1,2,0,1),(2,1,1,0))):
        struct.pack_into("<I",d,224+4*i,256+i*4)
        struct.pack_into("<4b",d,256+i*4,*r)
    d[280:284] = bytes([1,2,3,255])
    return d


class Graphs(unittest.TestCase):
    def test_direct_and_tie(self):
        refs = {}
        g = er.graphs(example(),[0,4],refs)[1]
        self.assertEqual(er.choices(g,0,3),(1,2))
        self.assertEqual(er.choices(g,1,0),(0,))
        self.assertEqual(er.choices(g,1,1),(1,))
        self.assertEqual(refs,{56:192,196:224,224:256,228:260,232:264,236:268})

    def test_signed_neighbor_and_unreachable_goal(self):
        d = example()
        d[267] = 255
        g = er.graphs(d,[0,4],{})[1]
        self.assertEqual(er.choices(g,0,3),(2,))
        self.assertEqual(er.choices(g,2,3),(255,))
        self.assertEqual(er.choices(g,3,2),(2,))

    def test_no_route_and_invalid_graph(self):
        self.assertEqual(er.choices({0:(0,(0,3))},0,1),(255,))
        for address,value in ((192,3),(200,1),(225,0),(224,1),(228,255),(256,1),(257,5),(257,254)):
            d = example()
            d[address] = value
            with self.subTest(address=address),self.assertRaises(ValueError):
                er.graphs(d,[0,4],{})

    def test_list_boundaries(self):
        d = example()
        self.assertEqual(er.destinations(d,[0,4],{}),{1:(1,2,3)})
        for pos,value in ((281,1),(283,2),(282,4)):
            d = example()
            d[pos] = value
            with self.assertRaises(ValueError):
                er.destinations(d,[0,4],{})

    def test_stock_summary(self):
        report = er.check()["jpn"]
        self.assertEqual((report["graphs"],report["rows"],report["runs"]),(276,1444,16409))
        self.assertEqual((report["signed_exceptions"],report["non_decreasing_by_one"]),(13,19))


if __name__=="__main__":
    unittest.main()
