"""Sound metadata tests built from invented labels, rows and selection ranges."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import sound_members as sm
    from native_index import records
finally:
    sys.path.pop(0)


def request():
    data = bytearray(b"SREQ"+struct.pack("<3I",8,2,200)+bytes(184)+struct.pack("<I",204)+b"test\0")
    for i,key in enumerate((11,7)):
        p = 16+i*92
        struct.pack_into("<HBB",data,p,key,2+i,127)
        struct.pack_into("<I",data,p+8,1)
        struct.pack_into("<HH",data,p+28,7 if i==0 else 65535,3)
        struct.pack_into("<II",data,p+84,0 if i==0 else 0xffffffff,29 if i==0 else 0)
    return data


def bank():
    d = bytearray(b"SNDB"+struct.pack("<4I",11,1,2,1)+struct.pack("<3I",0x80040003,0,5))
    for i,label in enumerate((b"one",b"two-long")):
        part = bytearray(80)
        part[8] = 2+i
        part[17:19] = bytes((2+i,3+i))
        part[28:30] = bytes((5,127))
        struct.pack_into("<2H",part,66,2*i,1+3*i)
        d.extend(label+b"\0"+part)
    return d+bytes(8)


class SoundMetadata(unittest.TestCase):
    def test_id_and_slot(self):
        self.assertEqual(list(sm.request_rows(request())),[
            (11,1,7,b"test",3,2,127,29),(7,1,65535,None,3,3,127,0)])
        cyc = [(x,1,(x+1)%3) for x in range(3)]+[(10,1,10),(11,0,0)]
        self.assertEqual(sm.cyclic(cyc),3)

    def test_reject_short_or_misdirected_request(self):
        d = request()
        for value in (d[:-1],d[:106],b"FAKE"+d[4:],d[:12]+bytes(4)+d[16:],
                      d[:200]+bytes(4)+d[204:],d[:100]+bytes([3])*4+d[104:]):
            with self.subTest(size=len(value)),self.assertRaises(ValueError):
                list(sm.request_rows(value))

    def test_bounds_and_weight(self):
        groups = tuple(sm.bank_rows(bank()))
        self.assertEqual(groups[0][:5],(3,0,2,5,1))
        self.assertEqual([t[0] for t in groups[0][-1]],[3,8])
        self.assertEqual([t[2] for t in groups[0][-1]],[2,3])
        for selector,v,want in [(2,5,(0,)),(3,127,(0,1)),(4,200,(1,)),(255,6,(0,1)),(2,4,()),(5,6,())]:
            self.assertEqual(sm.selection(groups,3,selector,v),want)
        self.assertEqual(sm.selection(groups,4,2,5),())
        d = bank()
        for bad in (d[:10],d[:-1],d+b"\0",d[:24]+struct.pack("<I",1)+d[28:],
                    d[:4]+struct.pack("<I",10)+d[8:],d[:32]+b"A"*180):
            with self.subTest(size=len(bad)),self.assertRaises(ValueError):
                list(sm.bank_rows(bad))

    def test_report_denominators(self):
        def counts(file):
            out = {reg:{} for reg in sm.REGIONS}
            for r in records(file):
                region = out[r["region"]]
                self.assertNotIn(r["metric"],region)
                region[r["metric"]] = int(r["value"])
            self.assertEqual(sm.render(out),file.read_text(encoding="utf8"))
            return out
        data = counts(sm.TABLE)
        trials = counts(sm.TABLE.with_name("sound-selection.tsv"))
        for reg,r in data.items():
            proof = trials[reg]
            self.assertEqual(r["groups"],r["weight_matches"])
            self.assertEqual(r["nonzero"],r["contiguous"])
            self.assertEqual(r["samples"],r["all_rows"])
            self.assertEqual(r["request_rows"],proof["mapped"])
            self.assertEqual(r["tables"],proof["out_of_range"])
            self.assertEqual(r["mode_1"],proof["same_conditions"]+proof["unique_conditions"])
            self.assertEqual(r["mode_1"],r["single"]+r["multiple"]+r["empty_set"])
            self.assertEqual(r["mode_1"],r["same"]+r["external"])
            self.assertEqual((r["empty_set"],r["next_missing"],r["repeated_keys"]),(12,24,1))
            self.assertGreater(proof["selector_calls"],proof["unique_conditions"])
        self.assertEqual(sum(x["mapped"] for x in trials.values()),193781)
        self.assertEqual(sum(x["selector_calls"] for x in trials.values()),35545)


if __name__=="__main__":
    unittest.main()
