"""Test the measured enemy program profile on invented files without a title or an emulator."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import enemy_scripts as scripts
finally:
    sys.path.pop(0)


def example(groups):
    d = bytearray(384)
    struct.pack_into("<4sII",d,0,b"EMC\0",0x20120804,23)
    for i in range(23):
        entries = groups.get(i,())
        base = len(d)
        struct.pack_into("<II",d,16+i*16,len(entries),base)
        d.extend(bytes(16*len(entries)))
        for j,code in enumerate(entries):
            struct.pack_into("<II",d,base+j*16,len(code),len(d))
            d.extend(code)
            d.extend(bytes(-len(d)%16))
    return d


class EnemyScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sizes = scripts.probes.lengths()

    def test_every_directory_slot(self):
        d = example({i:[b"\xff",b"\0\x07\x12\xff"] for i in range(23)})
        groups,ops,raw,pairs,edges = scripts.count_file(bytes(d),self.sizes)
        self.assertEqual((len(groups),ops[255],len(raw),pairs,edges),(23,46,2,{(7,18)},set()))
        self.assertEqual(sum(r["empty"] for r in groups.values()),23)

    def test_directory_rejects_bounds_alignment_and_aliasing(self):
        d = example({0:[b"\xff",b"\xff"]})
        for offset,value in ((8,22),(16,2**32-1),(20,0),(24,1),(384,0),(388,417),
                             (400,1000),(404,416),(408,1)):
            with self.subTest(offset=offset):
                bad = d.copy()
                struct.pack_into("<I",bad,offset,value)
                with self.assertRaises(ValueError):
                    scripts.directory(bad)
        for bad in (d[:383],d[:-1],d+bytes(16),d[:-1]+b"!"):
            with self.assertRaises(ValueError):
                scripts.directory(bad)

    def test_mode_ff_is_an_operand_and_a_partial_window_stays_partial(self):
        for code in (b"\x02\xff\xff",b"\x02\x00\xff",b"\x02\x01\x06\xff"):
            self.assertEqual(scripts.decode(code,self.sizes)[0],{2:1,255:1})
        counts,_,_,used = scripts.decode(b"\0\x01\x02\x02",self.sizes,partial=True)
        self.assertEqual((counts,used),({0:1},3))
        for bad in (b"",b"\xff\xff",b"\x92\xff",b"\x02\x01\xff",b"\x02",b"\x00\x03\x00"):
            with self.assertRaises(ValueError):
                scripts.decode(bad,self.sizes)

    def test_direct_operand_needs_a_real_destination(self):
        for op in (0x14,0x20):
            ok = example({0:[bytes([op,0,255])],1:[b"\xff"]})
            self.assertEqual(scripts.count_file(bytes(ok),self.sizes)[4],{(0,0,int(op==0x14),0)})
            with self.assertRaises(ValueError):
                scripts.count_file(bytes(example({0:[bytes([op,1,255])],1:[b"\xff"]})),self.sizes)

    def test_summary_preserves_alias_and_extra_member_counts(self):
        summary = scripts.check()
        self.assertEqual((summary["members"],summary["archives"],summary["distinct_members"]),(124,123,69))
        self.assertGreater(summary["commands"],summary["entries"])
        self.assertEqual(summary["reference"]["full_entry_records"],757)


if __name__=="__main__":
    unittest.main()
