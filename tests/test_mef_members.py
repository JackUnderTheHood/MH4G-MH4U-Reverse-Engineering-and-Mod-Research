"""Synthetic rows and aggregate checks for the two motion effect banks."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import effect_probes as ep
    import mef_members as mm
    import mef_links as ml
finally:
    sys.path.pop(0)


class MotionEffects(unittest.TestCase):
    def test_header_and_rows(self):
        self.assertEqual(mm.parse(ep.synthetic([])),{})
        body = ep.synthetic([1002,0,32767])
        self.assertEqual(mm.parse(body),{1002:(12,1,8,0,3),0:(84,1,8,0,3),32767:(156,1,8,0,3)})
        self.assertEqual(struct.unpack_from("<3f",ml.describe(body)[0],24),(1,2,3))

    def test_reject_unsafe_index_or_extent(self):
        x = ep.synthetic([1])
        for body in (x[:10],x[:-1],x+b" ",b"mef\0"+x[4:],x[:4]+b"\x08"+x[5:],
                     x[:8]+b"\xff"*4+x[12:],ep.synthetic([1002,1002]),ep.synthetic([32768])):
            with self.subTest(length=len(body)),self.assertRaises(ValueError):
                mm.parse(body)

    def test_name_in_the_right_bank(self):
        key = rb"effect\mef\em\em041_1"
        self.assertEqual(ml.identify(key,1),41)
        for bad in (key+b"\0",key+b".mef",key[1:],key.replace(b"_1",b"_0")):
            with self.assertRaises(ValueError):
                ml.identify(bad,1)

    def test_ambiguous_or_missing_copy(self):
        x,y = ep.synthetic([1]),ep.synthetic([2])
        self.assertEqual(set(ml.resolve({"file":{"a":x,"b":x}},"b","file")),{1})
        for files in ({"file":{"a":x,"b":y}},{"file":{"a":x}},{}):
            with self.assertRaises(ValueError):
                ml.resolve(files,"b","file")

    def test_key_bounds(self):
        x = b"key\0"+bytes(80)
        self.assertEqual(ml.resource(x,ml.BASE),b"key")
        for data,p in ((x,ml.BASE-1),(x,ml.BASE+3),(b"q"*84,ml.BASE),(x,ml.BASE+80)):
            with self.assertRaises(ValueError):
                ml.resource(data,p)

    def test_verified_aggregate(self):
        n = ml.check()
        self.assertEqual(n["primary_rows"]+n["secondary_rows"],6216)
        self.assertEqual(sum(r["totals"]["rows"] for r in mm.check().values()),23742)


if __name__=="__main__":
    unittest.main()
