"""Exercise the layout animation reference without a game image."""
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import layout_sampling as sampling
    from layout_sampling import f32,midpoint,sample_cases
finally:
    sys.path.pop(0)


class Samples(unittest.TestCase):
    def test_signed_zero_lower_bound(self):
        pair = [(0,f32(-0.0),0.0,2.0),(8,f32(2),4.0,0.0)]
        for mode,zero,half in ((0,-0.0,-0.0),(1,0,1),(2,0,.75),(3,0,1)):
            self.assertEqual(list(sample_cases(pair,6,mode)),[
                (0,0,f32(zero),False),(0,4,f32(half),False),(1,8,f32(2),True)])

    def test_step_and_color(self):
        low = (2,bytes([1,220,161,59]),3,32)
        high = (4,bytes([9,187,161,29]),0,5)
        self.assertEqual(midpoint(13,2,low,high),low[1])
        self.assertEqual(midpoint(14,2,low,high),bytes([9,207,161,48]))
        self.assertEqual(midpoint(14,1,low,high),bytes([5,203,161,44]))

    def test_destination_and_mask(self):
        self.assertEqual(sampling.expected(1,26,f32(2))[1:],(None,bytes(136)))
        self.assertEqual(sampling.expected(5,14,b"abcd")[2][64:80],b"abcd"*4)
        self.assertEqual(sampling.expected(0,13,b"abcd")[2][88],128)
        self.assertEqual(sampling.expected(3,12,f32(40))[2][32:36],f32(2))
        self.assertEqual(list(sample_cases([(0,f32(-0.0),1,2)],0,2)),[(0,0,f32(-0.0),True)])

    def test_all_counts(self):
        data = sampling.check()
        self.assertEqual([sum(row[k] for row in data.values()) for k in
                          ("tracks","keys","samples","inactive_samples")],[90385,317032,543679,243])
