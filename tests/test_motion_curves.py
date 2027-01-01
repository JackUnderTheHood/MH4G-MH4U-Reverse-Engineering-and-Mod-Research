"""Test motion interval and value checks without private inputs."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    from motion_curves import check, entries, durations
    from curves_probes import decode, interpolate, close
finally:
    sys.path.pop(0)


class Intervals(unittest.TestCase):
    def test_terminator_and_stride(self):
        for code,fmt,span in ((3,"<12xI",13),(4,"<6xH",13),(5,"<3xB",13),(6,"<7xB",13),
                              (7,"<3xB",208),(11,"<3xB",208),(12,"<3xB",208),(13,"<3xB",208)):
            sample = struct.pack(fmt,span)
            terminal = bytes(len(sample))
            self.assertEqual(list(durations(code,sample+terminal)),[13,0])
            for invalid in (terminal+sample+terminal,sample,sample+terminal[1:],b""):
                with self.assertRaises(ValueError):
                    durations(code,invalid)

    def test_seek_bounds(self):
        data = bytearray(396)
        struct.pack_into("<4sHHI",data,0,b"LMT\0",67,1,16)
        struct.pack_into("<3I",data,16,72,1,31)
        struct.pack_into("<I",data,68,108)
        self.assertEqual(list(entries(data)),[(0,31,108,108,range(72,108,36))])
        for index in (4,8,16,68):
            changed = data.copy()
            changed[index] ^= 8
            with self.assertRaises(ValueError):
                list(entries(changed))

    def test_per_operation_rounding(self):
        sample = struct.pack("<3H",32768,16388,32781)
        basis = (8,.5,1536,0,-2,0,-768,0)
        got = decode(4,sample,basis)
        self.assertEqual(got[0],2.0)
        self.assertEqual(got[2],.3048095703125)
        self.assertNotEqual(got[2],1536*32773/65520-768)

    def test_sign_and_axis(self):
        a = (.6,.8,0,0)
        close(interpolate(7,a,tuple(-v for v in a),.5),a)
        for code in (11,12,13):
            sample = struct.pack("<I",16376+(8<<14)+(12<<28))
            axis = tuple(float(k==code-11) for k in range(4))
            close(decode(code,sample,(1,)*4+(0,)*4),axis)
        with self.assertRaises(ValueError):
            decode(7,bytes(4),(1,)*4+(0,)*4)

    def test_census(self):
        r = check()
        self.assertEqual(sum(v["tracks"] for v in r.values()),2178168)
        self.assertEqual(sum(v["keys"] for v in r.values()),121319662)
