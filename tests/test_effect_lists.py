"""Synthetic file cases and public aggregate reconciliation for EFL and GP."""
from pathlib import Path
import json
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import effect_lists as ef
    import effect_population as ep
    import generator_probes as gen
    import gp_package as gp
    import dependency_probes as dp
finally:
    sys.path.pop(0)


def fixture(kind=5):
    raw = bytearray(48+1440)
    struct.pack_into("<4sIIII",raw,0,b"EFL",0x30111104,1440,0,0x10001)
    struct.pack_into("<5I",raw,48,64<<8,(320<<8)|kind,0,(960<<8)|3,1216)
    for where,name in ((64+196,b"chain"),(320+80,b"mesh"),(320+432,b"move"),(960+128,b"trail")):
        raw[48+where:48+where+len(name)] = name
    for where,off in ((64+184,196),(320+312,432)):
        struct.pack_into("<H",raw,48+where,off)
    return raw


class EffectLists(unittest.TestCase):
    def test_independent_requests(self):
        data = ef.parse(fixture())
        r = data.rows[0]
        self.assertEqual(data.transforms,(1216,))
        self.assertEqual((r.kind,r.subkind,r.transform),(5,3,0))
        self.assertEqual(r.requests,((28,ef.STRIP,b"chain"),(32,ef.STRIP,b"trail"),
                                     (24,ef.MODEL,b"mesh"),(20,ef.ANIM,b"move")))
        self.assertEqual(ef.expected(data,False)[0],[(0x78,{})])
        _,calls,releases = ef.expected(data,True)
        self.assertEqual(len(calls),4)
        self.assertEqual(releases,[ef.HANDLE+i*128 for i in (4,3,1,2)])

    def test_input_bounds(self):
        data = fixture()
        for n in (0,12,47,48,72,len(data)-1):
            with self.assertRaises(ValueError):
                ef.parse(data[:n])
        for pos,value in ((0,1),(4,1),(8,1441),(16,0),(16,0x100FFFF),(20,1),(32,32),(44,1439),
                          (48,1),(48,0xFFFFFF01),(52,31),(60,15),(64,1),(64,1438)):
            with self.subTest(pos=pos):
                bad = data.copy()
                struct.pack_into("<I",bad,pos,value)
                with self.assertRaises(ValueError):
                    ef.parse(bad)
        with self.assertRaises(ValueError):
            ef.parse(dp.artificial())

    def test_string_limit(self):
        bad = fixture()
        bad[448:512] = b"x"*64
        with self.assertRaises(ValueError):
            ef.parse(bad)

    def test_subclass_and_empty_primary(self):
        raw = fixture(25)
        raw[448:452] = bytes(4)
        raw[48+320+96:48+320+100] = b"anim"
        row = ef.parse(raw).rows[0]
        self.assertEqual(row.requests[-1],(20,ef.ANIM,b"anim"))
        self.assertEqual(row.missing,0x10000)
        raw[48+320+160:48+320+163] = b"ink"
        data = ef.parse(raw)
        self.assertEqual(data.rows[0].missing,0)
        _,requests,held = ef.expected(data,False)
        self.assertEqual(requests[-6:],[(t,b"ink",f) for f in (128,1) for t in ef.TEXTURES])
        self.assertFalse(held)

    def test_switch(self):
        self.assertEqual(len(gen.ALL),23)
        for k in range(256):
            self.assertEqual(gen.factory(k,15),gen.CASES.get(k))
            self.assertEqual(gen.factory(k,16),gen.ALTERNATE.get(k,gen.CASES.get(k)))
        self.assertEqual(len({i for _,a,b in gen.ALL for i in (a,b,b+1)}),69)
        self.assertEqual(304*len(set(gp.COMPACT))+sum(gp.RESERVE),3312)
        self.assertEqual(tuple(dict.fromkeys(gp.SOURCE)),(3,2,0,1))

    def test_population(self):
        totals = json.loads(ef.OUT.read_text(encoding="utf-8"))
        compared = json.loads(ep.OUT.read_text(encoding="utf-8"))
        for reg,stats in compared["regions"].items():
            r = totals[reg]
            self.assertEqual(stats["occurrences"],r["totals"]["lists"])
            self.assertEqual(stats["names"],r["totals"]["distinct_names"])
            self.assertEqual({c:sum(v.values()) for c,v in stats["typed_requests"].items()},r["dependencies"])
            self.assertEqual(r["totals"]["rows"],sum(r["constructors"].values()))
            self.assertEqual(r["totals"]["first_calls"],r["totals"]["first_drops"])
        changed = ep.compare({"jpn":{("a",1)},"usa":{("a",1),("a",2)},"eur":{("b",2)}})
        self.assertEqual(changed["jpn-usa"]["different_body_sets"],1)
        self.assertEqual(changed["jpn-eur"]["common_names"],0)


if __name__=="__main__":
    unittest.main()
