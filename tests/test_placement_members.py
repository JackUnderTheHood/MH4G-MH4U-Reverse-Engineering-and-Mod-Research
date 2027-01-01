"""Small file fixtures for placement topology, default lookup and retained coverage."""
from pathlib import Path
import struct
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]/"knowledge-base/tools"
sys.path.insert(0,str(TOOLS))
try:
    import placement_members as pm
finally:
    sys.path.pop(0)


def word(d,p,n):
    struct.pack_into("<I",d,p,n)


def quest():
    d = bytearray(560)
    d[:8] = b"\xa0\0\0\0v005"
    for p,v in ((40,440),(44,332),(48,456),(192,7),(196,1),
                (220,51),(260,0xFFFFFFFF),(300,220),(332,300),(336,300),(340,300),
                (360,1),(400,0xFFFFFFFF),(440,360),(460,4),(504,0xFFFFFFFF)):
        word(d,p,v)
    return d


def emd():
    d = bytearray(336)
    d[:8] = b"emd\0\1\0\0\0"
    for p,v in ((72,192),(76,272),(196,208),(212,244),(280,288),(292,304)):
        word(d,p,v)
    d[192],d[200],d[208],d[209],d[224] = 1,255,4,2,255
    d[288],d[296] = 1,255
    d[304:310] = bytes([1,4,0,7,0,255])
    return d


class Placements(unittest.TestCase):
    def test_repeated_phase(self):
        q = pm.read_quest(quest())
        self.assertEqual((q.quest,q.stage),(7,1))
        self.assertEqual(q.waves,((360,),))
        self.assertEqual(q.invasion,(460,))
        self.assertEqual(q.phases,((220,),)*3)

    def test_directories(self):
        for p,v in ((332,0),(336,335),(340,4000),(344,300),(300,332),(304,220),
                    (220,124),(260,0),(504,0),(236,0x7F800000)):
            with self.subTest(p=p):
                d = quest()
                word(d,p,v)
                with self.assertRaises(ValueError):
                    pm.read_quest(d)

    def test_missing_default_room(self):
        links,rows,index = pm.coordinates(emd())
        self.assertEqual(len(links),6)
        self.assertEqual(rows,{(1,4):(244,256)})
        self.assertEqual(index,{(1,4):1,(1,7):0})

    def test_bad_emd(self):
        for p,v in ((72,199),(76,444),(196,999),(212,324),(212,0),(244,0x7FC00000)):
            with self.subTest(p=p):
                d = emd()
                word(d,p,v)
                with self.assertRaises(ValueError):
                    pm.coordinates(d)

    def test_invalid_default(self):
        for p,v in ((304,2),(306,1),(307,4)):
            d = emd()
            d[p] = v
            with self.assertRaises(ValueError):
                pm.coordinates(d)

    def test_counts(self):
        result = pm.check()
        self.assertEqual(result["quests"]["small_unique"],10423)
        self.assertEqual(result["coordinates"]["no_room"],26)
        self.assertEqual(result["quests"]["ids"],500)


if __name__=="__main__":
    unittest.main()
