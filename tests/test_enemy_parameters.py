"""Exercise synthetic enemy records and the regional parameter summary."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import enemy_parameters as ep
finally:
    sys.path.pop(0)


def make_data():
    b = bytearray(288)
    struct.pack_into("<4sI",b,0,b"emd\0",1)
    b[17] = 3
    for off,target in ((0x44,192),(0x58,256),(0x64,264)):
        struct.pack_into("<I",b,off,target)
    struct.pack_into("<B3xI",b,192,5,208)
    b[200] = 255
    struct.pack_into("<Bx3hBx3h",b,208,2,11,12,13,255,-1,-2,-3)
    struct.pack_into("<h",b,256,-4)
    struct.pack_into("<3h",b,264,3,9,0)
    return b


def make_tune():
    b = bytearray(320)
    struct.pack_into("<4sI",b,0,b"etd\0",1)
    struct.pack_into("<2I",b,48,160,168)
    struct.pack_into("<2I",b,160,192,208)
    struct.pack_into("<3I",b,168,240,0,0)
    struct.pack_into("<4f",b,192,15,30,45,0)
    struct.pack_into("<7i",b,208,55,43,32,21,-2,-3,15)
    struct.pack_into("<3I",b,240,192,256,288)
    struct.pack_into("<8i",b,256,7,6,5,4,0,2,-3,-4)
    return b


class Parameters(unittest.TestCase):
    def test_signed_values_and_room_fallback(self):
        p = ep.parameters(make_data())
        self.assertEqual((p.seed,p.rank,p.excluded),(-4,3,(3,9)))
        self.assertEqual(p.scenes,{5:{2:(11,12,13),255:(-1,-2,-3)}})

    def test_invalid_scene_table_and_unterminated_list(self):
        for at,target in ((0x44,0),(0x58,0),(0x58,265),(0x64,284),(196,280),(188,268)):
            b = make_data()
            struct.pack_into("<I",b,at,target)
            if at==0x44:
                self.assertFalse(ep.parameters(b).scenes)
                continue
            if at==0x64:
                struct.pack_into("<2h",b,284,1,2)
            with self.subTest(at=at),self.assertRaises(ValueError):
                ep.parameters(b)

    def test_duplicate_key_or_missing_stop(self):
        for at,val in ((200,5),(216,2),(216,3)):
            b = make_data()
            b[at] = val
            with self.subTest(at=at),self.assertRaises(ValueError):
                ep.parameters(b)

    def test_ordered_comparisons_even_with_unsorted_cutoffs(self):
        q = ep.tune(make_tune())
        self.assertEqual(q.profiles[0][1][-1],-4)
        self.assertEqual(q.profiles[1:], [None,None])
        self.assertEqual([ep.band(x,q.cuts) for x in (-1,0,15,16,45,46)],[5,0,0,1,2,4])
        self.assertEqual(q.rates[ep.band(10,q.cuts)],55)

    def test_bad_weights_and_header(self):
        for at,val in ((4,2),(160,0),(164,304),(168,100),(192,0x7FC00000),(244,300),(248,316)):
            b = make_tune()
            struct.pack_into("<I",b,at,val)
            with self.subTest(at=at),self.assertRaises(ValueError):
                ep.tune(b)

    def test_stock_parameter_summary(self):
        self.assertEqual(ep.check()["unique_cutoff_sets"],32)


if __name__=="__main__":
    unittest.main()
