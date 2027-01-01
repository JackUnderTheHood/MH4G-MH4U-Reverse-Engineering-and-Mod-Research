"""Offline examples for the contribution path and the separate contact predicates."""
from pathlib import Path
import math
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import contact_rules as ct
    import damage_math as dm
    import enemy_damage as ed
    from hitzone_probes import adjust,select
    from setup_probes import scaled
    from status_probes import threshold,POISON
finally:
    sys.path.pop(0)


def pair():
    d = bytearray(320)
    struct.pack_into("<4sI",d,0,b"emd\0",1)
    struct.pack_into("<II",d,32,192,0)
    struct.pack_into("<I",d,52,280)
    ed.BODY.pack_into(d,192,255,0,0,1,2,0,0,0,1,0,0,0,0,0,0)
    struct.pack_into("<h",d,236,-1)
    t = bytearray(512)
    struct.pack_into("<4sI",t,0,b"etd\0",1)
    struct.pack_into("<5I",t,16,130,160,0,240,0)
    struct.pack_into("<I",t,68,320)
    ed.STATUS.pack_into(t,320,*POISON)
    return d,t


class Damage(unittest.TestCase):
    def test_f32_round_before_narrow(self):
        def amount(power,value):
            return dm.merge(power,1,dm.fold(value,0.01),1,1,1,0)[2]
        self.assertEqual([amount(100,k) for k in (44,45,46,80)],[44,45,45,79])
        self.assertEqual([amount(k,1) for k in (0,1,50)],[0,1,1])
        self.assertEqual(dm.merge(10,1,0.25,1,1,1,1.5)[2],4)
        self.assertEqual(dm.contribution(16384,2),1)
        self.assertEqual(dm.contribution(51,0.7,2),10000)
        self.assertEqual(dm.contribution(-5,1,2),-5)
        with self.assertRaises(ValueError):
            dm.f(math.nan)

    def test_unmodified_roll(self):
        for n in (0,1,20,99,100):
            for roll in range(201):
                self.assertEqual(dm.ordinary_critical(n,roll),(2,1.25) if roll%100<n else (0,1))
                self.assertEqual(dm.ordinary_critical(-n,roll),(1,0.75) if roll%100<n else (0,1))
        with self.assertRaises(ValueError):
            dm.ordinary_critical(42,-1)

    def test_application_order(self):
        values = (39,28,0,0,0,0,0,0)
        self.assertEqual(dm.total(values),67)
        self.assertEqual(dm.hp_writes(18,-62,1000,1000,0),(-44,0,0))
        self.assertEqual(dm.hp_writes(100,-62,1000,1000,0.05),(38,38,50))
        self.assertEqual(dm.hp_writes(1000,-8,1000,1000,0)[2],992)
        self.assertEqual(dm.hp_writes(992,-155,1000,1000,0)[2],837)
        with self.assertRaises(ValueError):
            dm.total(values[:-1])

    def test_independent_decisions(self):
        self.assertEqual(ct.TABLE.read_text(encoding="utf8"),ct.render())
        self.assertEqual(ct.routes(53,46),(True,True,False))
        self.assertFalse(ct.routes(53,1)[1])
        self.assertTrue(ct.body_gate(8,3))
        self.assertFalse(ct.body_gate(0,0x8000,1))
        self.assertTrue(ct.body_gate(0,0x8000,1,4))
        self.assertEqual(select(50,50,45,45,0,0,0)[1],0)
        self.assertEqual(select(50,50,45,45,0,1,0)[1],1)
        self.assertEqual(adjust(0,16,1),0)
        self.assertEqual(adjust(240,16,1),4)
        with self.assertRaises(ValueError):
            ct.body_gate(256,0)

    def test_regional_scale(self):
        for reg in ("usa","eur"):
            self.assertEqual([scaled(reg,510,1.25,9999,k) for k in (0,1,6,7,11,12)],
                             [637,509,509,573,573,637])
            self.assertEqual(scaled(reg,510,1.25,10000,2),637)
        self.assertEqual(scaled("jpn",510,1.25,9999,1),637)

    def test_status_counter_and_cap(self):
        self.assertEqual(threshold(POISON,0,1),(1,144))
        self.assertEqual(threshold(POISON,2,1),(3,189))
        self.assertEqual(threshold(POISON,31,1),(30,189))
        self.assertEqual(threshold(POISON,255,1),(0,113))

    def test_small_input(self):
        q = ed.parse(*pair())
        self.assertEqual(q.sections,((192,),))
        self.assertEqual(q.poison,POISON)
        self.assertEqual((q.hp,len(q.columns),len(q.pieces)),(130,1,8))

    def test_bad_ranges_and_sentinels(self):
        for block,pos,value in ((0,32,193),(0,236,1),(0,198,8),(1,16,0),(1,28,508),(1,334,0)):
            data = pair()
            struct.pack_into("<I",data[block],pos,value)
            with self.subTest(block=block,pos=pos),self.assertRaises(ValueError):
                ed.parse(*data)

    def test_published_counts(self):
        r = ed.check()
        n = r["jpn"]["parameters"]
        self.assertEqual((n["primary_different_slots"],n["alias_rows"]),(2049,117))
        self.assertEqual(n["shot_exact_45"],279)
        self.assertEqual(r["eur"]["quests"]["eligible_low"],113)


if __name__=="__main__":
    unittest.main()
