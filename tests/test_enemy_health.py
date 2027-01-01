"""Use small invented tune data and the retained aggregate observations."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import enemy_health as health
    import vitality_probes as probe
finally:
    sys.path.pop(0)


def fixture():
    d = bytearray(240)
    struct.pack_into("<4sI",d,0,b"etd\0",1)
    struct.pack_into("<I",d,0x60,208)
    struct.pack_into("<I",d,0x48,192)
    struct.pack_into("<3h",d,192,140,457,9)
    struct.pack_into("<h10b",d,208,-1,15,18,12,14,9,-1,9,-1,5,-1)
    return d


class Health(unittest.TestCase):
    def test_slot_identity_and_sentinel(self):
        p = health.profile(fixture())
        self.assertEqual(p.status,(None,(140,457,9),None,None,None))
        self.assertEqual(p.window[0],-1)
        self.assertEqual(p.window[1][2],(9,-1))
        self.assertEqual(len(p.pointers),6)

    def test_missing_pointer(self):
        d = fixture()
        struct.pack_into("<I",d,0x60,0)
        self.assertIsNone(health.profile(d).window)

    def test_invalid_offsets_rates_and_header(self):
        for off,value in ((4,2),(72,1),(72,237),(96,232),(195,255),(196,0),(211,102),(213,252)):
            d = fixture()
            d[off] = value
            with self.subTest(offset=off),self.assertRaises(ValueError):
                health.profile(d)
        with self.assertRaises(ValueError):
            health.profile(fixture()[:219])

    def test_percentage_rounding(self):
        self.assertTrue(probe.accepted(19,100,20))
        self.assertFalse(probe.accepted(20,100,20))
        self.assertTrue(probe.accepted(25,100,25))
        self.assertFalse(probe.accepted(26,100,25))

    def test_totals(self):
        c = health.check()["jpn"]
        self.assertEqual((c["absent"],c["disabled_byte"],c["initial_-1"]),(34,42,9))
        self.assertEqual((c["first_equal_rejected"],c["second_equal_rejected"]),(159,177))
        self.assertEqual(c["gate_calls"],2154)


if __name__=="__main__":
    unittest.main()
