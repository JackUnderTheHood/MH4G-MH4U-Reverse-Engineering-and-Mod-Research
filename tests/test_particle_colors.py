"""Compare stock aggregate accounting to synthetic particle and color controls."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    from particle_colors import check, track
    from particles_probes import scale_word, key_weight, sample
finally:
    sys.path.pop(0)


def model(header=0x202):
    data = bytearray(320)
    struct.pack_into("<H",data,66,320)
    return data+struct.pack("<7I",header,2,40,40,5,12,12)


class ParticleColors(unittest.TestCase):
    def test_relative_origin(self):
        style,a,b,(off,raw,times,left,right,mode,loop,clock) = track(bytes(96)+model(),96)
        self.assertEqual((style,a,b,off,raw),(0,bytes(4),bytes(4),320,model()[320:]))
        self.assertEqual((times,right,mode,loop,clock),([2,5],None,0,0,0))
        self.assertEqual(sample(times,left,right,3,127,mode,loop),bytes([30,0,0,0]))
        self.assertIsNone(track(bytes(316),0)[3])
        data = model(2)
        data[-4] = 85
        self.assertEqual(track(data,0)[3][4][1],bytes([85,0,0,0]))

    def test_strict_profile(self):
        for data in (bytes(315),model()[:-1],model(0x201),model(0x203),model(0x802),model(0x10000202),
                     model(0x80000202),model(2)):
            with self.assertRaises(ValueError):
                track(data,0)
        for offset,x in ((64,0x10),(66,4),(336,1),(344,99)):
            data = model()
            data[offset] = x
            with self.assertRaises(ValueError):
                track(data,0)

    def test_zero_weight_and_counterexample(self):
        self.assertEqual([key_weight(k) for k in (0,256,512,768,1025,0xffff)],[0,256,0,256,1,255])
        levels = bytes([255,229,0,60])
        first = scale_word(levels,2,255/256)
        second = scale_word(first,2,255/256)
        self.assertEqual(first,bytes([254,228,0,60]))
        self.assertEqual(second,bytes([253,227,0,60]))
        self.assertEqual(scale_word(levels,1,255/256),bytes([255,229,0,59]))
        self.assertEqual(scale_word(levels,9,255/256),levels)

    def test_population(self):
        data = list(check().values())
        for key,expected in (("models",24330),("tracks",1245),("keys",3731),("updates",62385)):
            self.assertEqual(sum(r[key] for r in data),expected)
