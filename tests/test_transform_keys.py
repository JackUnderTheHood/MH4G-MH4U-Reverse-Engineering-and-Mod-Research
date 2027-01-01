"""Synthetic vector tracks, corrupt headers and separate fractional paths."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    from transform_keys import tracks,check
    from keyframes_probes import A, at, blend, color_word, interval, vector_rows, SEED
finally:
    sys.path.pop(0)


def track(k=0,n=3,off=112,bits=0x01000200):
    data = bytearray(112)
    struct.pack_into("<H",data,104+2*k,off)
    data += struct.pack("<I",n|bits)
    for j in range(n):
        data += struct.pack("<I6f",j*10,j-2,0,j,0,j*1.5,0)
    return data


class TransformKeys(unittest.TestCase):
    def test_relative_offsets(self):
        for k,n in ((0,3),(1,6),(2,12)):
            for start in (0,80):
                data = track(k,n)
                (lane,times,values,mode,wrap,body), = tracks(bytes(start)+data,start)
                self.assertEqual((lane,mode,wrap,body),(k,0,0,data))
                self.assertEqual(times,list(range(0,n*10,10)))
                self.assertEqual(values[1],(-1,1,1.5))
        self.assertEqual(list(tracks(bytes(112),0)),[])

    def test_refusals(self):
        for bad in (bytes(111),track()[:-1],track()[:113],track(off=32),track(off=116),track(n=1),
                    track(n=5),track(1,7),track(2,6),track(bits=0x01000000),track(bits=0x81000200),
                    track(bits=0x41000200),track(bits=0x11000200),track(bits=0x02000200)):
            with self.assertRaises(ValueError):
                list(tracks(bad,0))
        for offset,value in ((106,112),(116,10),(144,0),(172,131),(120,0x7fc00000),(132,0x3f800000)):
            data = track()
            struct.pack_into("<I",data,offset,value)
            with self.assertRaises(ValueError):
                list(tracks(data,0))

    def test_wrap_and_quantization(self):
        v = vector_rows(SEED)
        self.assertEqual(interval([4,8,12],12,1),(0,2,0.))
        self.assertEqual(interval([4,8,12],12,0),(2,3,0.))
        self.assertEqual(interval([4,8,12],2,1),(1,0,.5))
        self.assertEqual(at(v,[0,4,8,12,16],14,1,1)[0][0],3.375)
        self.assertEqual(at(v,[0,4,8,12,16],14,1,0)[0][0],10.)
        self.assertEqual(blend((20,2),(1,3),128),(10,2))
        self.assertEqual(color_word(A,0,.5,0,0),bytes((22,61,175,188)))
        self.assertEqual(color_word([(118,)]*5,1,.5,2,0),bytes((117,)))

    def test_population(self):
        rows = list(check().values())
        self.assertEqual(sum(r["transforms"] for r in rows),62071)
        self.assertEqual(sum(r["referenced"] for r in rows),321)
        self.assertEqual(sum(r["key_rows"] for r in rows),1085)
        self.assertEqual(sum(r["ticks"] for r in rows),26015)
