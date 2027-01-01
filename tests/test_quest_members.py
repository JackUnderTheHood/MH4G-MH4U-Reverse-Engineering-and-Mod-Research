"""Keep the quest group reader conservative using only invented data."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"knowledge-base"/"tools"))
from quest_members import groups, zone
from terrain_policy import expected


def member():
    blob = bytearray(0x300)
    struct.pack_into("<I4s",blob,0,0xA0,b"v005")
    struct.pack_into("<III",blob,0x28,0x240,0x100,0x250)
    struct.pack_into("<II",blob,0xC0,0x10066,0x5842)
    struct.pack_into("<IIII",blob,0x240,0x140,0x168,0,0xFFFF)
    struct.pack_into("<I",blob,0x140,0xFFFFFFFF)
    for address,key in ((0x168,13),(0x190,17),(0x1B8,0xFFFFFFFF)):
        struct.pack_into("<I",blob,address,key)
    return blob


class Members(unittest.TestCase):
    def test_internal_and_directory_bases(self):
        blob = member()
        blob[0x8C] = 255
        g = groups(blob)
        self.assertEqual((g.gate,g.quest,g.stage),(-1,102,0x42))
        self.assertEqual(g.lanes,((),(0x168,0x190)))
        self.assertEqual([zone(g,i) for i in (0xFC,0x17C,0x1A8,0x1B8,0x240,0x250)],
                         ["early","lane_14","lane_18","other","other","late"])

    def test_missing_terminator_and_overlaps(self):
        for cell,value in ((4,0),(0x28,1),(0x28,0x241),(0x30,0x248),(0x2C,0x150),
                           (0x244,0x140),(0x244,0x144),(0x140,15),(0x1B8,33)):
            with self.subTest(cell=cell,value=value):
                b = member()
                struct.pack_into("<I",b,cell,value)
                with self.assertRaises(ValueError):
                    groups(b)
        for end in (0,0xC7,0x243,0x24F):
            with self.assertRaises(ValueError):
                groups(member()[:end])

    def test_policy_decision_and_changes_are_separate(self):
        listed = {102,201}
        def check(key,member,issue="valid",enable=True,flat=False):
            return expected(listed,key,member,issue,enable,flat)
        self.assertEqual(check(99,0),(1,0))
        self.assertEqual(check(102,0),(0,0))
        self.assertEqual(check(99,102),(1,1))
        self.assertEqual(check(201,102),(0,0))
        self.assertEqual(check(0x10066,102),(1,1))
        self.assertEqual(check(102,102,"mixed"),(0,0))
        self.assertEqual(check(102,102,flat=True),(1,0))
        self.assertEqual(check(102,102,enable=False,flat=True),(0,1))
        self.assertEqual(check(201,102,enable=False,flat=True),(0,0))


if __name__=="__main__":
    unittest.main()
