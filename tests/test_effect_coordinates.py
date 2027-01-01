"""Distinguish a wrapping endpoint, a held key and a correction to a pair of buffers."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    from effect_coordinates import adjust, channel, check, sample, update
finally:
    sys.path.pop(0)


class Coordinates(unittest.TestCase):
    def test_loop_target(self):
        points = [(0,1),(8,5),(12,8),(16,9)]
        for style,output in ((0,8.25),(24,8),(64,6.25)):
            self.assertEqual(sample(13,(style,points)),output)
        self.assertEqual(sample(16,(64,points)),1)
        self.assertEqual(sample(24,(64,points)),5)

    def test_rebase(self):
        for pair,wanted in (([2.,2.25],[2.,2.25]),([3.,4.],[1.,2.]),([-3.,-4.],[-1.,-2.]),
                            ([-2.,-3.],[-2.,-3.]),([8.,8.],[6.,6.]),([4.,-3.],[4.,-3.])):
            self.assertEqual(adjust(pair),wanted)
        changes = [1.,0.]
        result = update([[2.5,1.],[3.,3.]],changes,.5,[None,None],1,1)
        self.assertEqual(result,[[.5,1.5],[3.,3.]])
        self.assertEqual(changes,[.5,0.])

    def test_points(self):
        for x,control,add,ok in ((4,64,1,True),(0,64,1,False),(4,64,0,False),(4,24,0,True)):
            data = bytes(320)+struct.pack("<IIffIff",(control<<24)|2,0,2,0,x,3,0)
            if ok:
                self.assertEqual(channel(data,0,320,add),(control,[(0,2),(4,3)]))
            else:
                with self.assertRaises(ValueError):
                    channel(data,0,320,add)

    def test_effect_totals(self):
        self.assertEqual(check()["jpn"]["updates"],12143)
