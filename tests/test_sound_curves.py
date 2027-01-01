"""Independent layout, selector and interpolation controls for sound curves."""
import json
from pathlib import Path
import struct
import sys
import unittest

KB = Path(__file__).resolve().parents[1]/"knowledge-base"
sys.path.insert(0,str(KB/"tools"))
try:
    import sound_curves as sc
finally:
    sys.path.pop(0)


class SoundCurveTests(unittest.TestCase):
    def test_replay_report_and_negative_controls(self):
        saved = json.loads((KB/"formats/sound-curves.json").read_text(encoding="utf8"))
        self.assertEqual(sc.controls(),saved["synthetic"])
        self.assertEqual(saved["synthetic"]["rejected"],18)
        for key,n in [("jpn",1),("usa",5),("eur",5)]:
            self.assertEqual(saved[key]["copies"],n)
            self.assertEqual(saved[key]["curves"],saved[key]["used"])
            self.assertEqual(saved[key]["repeated_end"],2)

    def test_variable_lengths_and_selectors(self):
        # Two unequal views with different numbers of keys. One selector is disabled.
        src = struct.pack("<4s3I4hI",b"SCST",17,1,1,0,-1,0,-1,28)
        src += struct.pack("<II5f",2,1,100,0.5,1,0.375,0.125)
        src += struct.pack("<6f",0.25,0.25,0.75,0.75,0.5,0.25)
        decoded = sc.decode(src)
        self.assertIsNone(decoded.select(0,0))
        curve = decoded.select(0,1)
        self.assertEqual(curve.at(25,2047),0.25)
        self.assertEqual(curve.at(25,2048),0.625)
        self.assertEqual(curve.at(50,0),0.5)
        self.assertEqual(curve.at(75,4095),0.1875)
        self.assertEqual(curve.at(101,4095),0.125)
        for distance,orientation in ((-1,0),(float("inf"),1),(0,-1),(0,4096)):
            with self.assertRaises(ValueError):
                curve.at(distance,orientation)
        for index,mode in ((-1,0),(1,2)):
            with self.assertRaises(ValueError):
                decoded.select(index,mode)
        for n in range(len(src)):
            with self.assertRaises(ValueError):
                sc.decode(src[:n])

    def test_terminal_repeats_have_a_separate_endpoint(self):
        curve = sc.decode(sc.synthetic()).select(0,0)
        self.assertGreater(curve.at(7.999,2048),0.49)
        self.assertEqual(curve.at(8,2048),0.125)
        self.assertEqual(curve.at(12,2048),0.125)
        bad = bytearray(sc.synthetic())
        struct.pack_into("<f",bad,76,0.25)
        struct.pack_into("<f",bad,84,0.25)
        with self.assertRaises(ValueError):
            sc.decode(bad)
