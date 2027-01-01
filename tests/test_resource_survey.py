"""Synthetic boundaries for the read-only native resource survey."""
import struct
from pathlib import Path
import sys
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "knowledge-base/tools"))
import resource_survey as rs


def archive(body,at=96,extra=b"",declared=None):
    payload = zlib.compress(body)+extra
    out = struct.pack("<4sHHI",b"ARC\0",19,1,0)
    out += rs.DIRECTORY.pack(b"example-g00",0x51FC779F,len(payload),
                             0x20000000 | (len(body) if declared is None else declared),at)
    return out.ljust(at,b"\0")+payload


def put(buf,offset,*values):
    struct.pack_into(f"<{len(values)}I",buf,offset,*values)


class ResourceTests(unittest.TestCase):
    def test_stream_framing(self):
        data = b"SBC\xff"+bytes(68)
        blob = archive(data)
        label,kind,flag,start,gap,decoded = next(rs.archive(blob))
        self.assertEqual((flag,start,gap,decoded),(32,96,4,data))
        self.assertEqual(rs.mark(data,kind),"SBC-FF")
        self.assertNotEqual(rs.mark(data,None),"SBC-FF")
        for invalid in (blob[:-1],archive(data,at=80),archive(data,extra=b"\0"),
                        archive(data,declared=71),archive(data,declared=73),
                        blob[:4]+b"\x12"+blob[5:]):
            with self.assertRaises(ValueError):
                list(rs.archive(invalid))

    def test_text_count_is_not_key_count(self):
        data = bytearray(76)
        put(data,4,0x1010B,1,0,2,36,44,44,76)
        put(data,44,68,1,1,72,1,1)
        data[68] = 65
        data[72] = 66
        tests,sums = rs.measures("lmd",data)
        self.assertEqual(sums["strings"],2)
        self.assertEqual(sums["index_rows"],1)
        self.assertTrue(tests["strings"])
        for at in (72+2,56):
            other = data.copy()
            other[at] = 97
            self.assertFalse(rs.measures("lmd",other)[0]["strings"])

    def test_equal_font_keys_are_possible(self):
        data = bytearray(80)
        put(data,4,3,2)
        put(data,28,40,80)
        put(data,40,65)
        put(data,60,65)
        tests,totals = rs.measures("lfd",data)
        self.assertFalse(tests["sorted"])
        self.assertTrue(tests["nondecreasing"])
        self.assertEqual(totals["duplicate_keys"],1)

    def test_motion_group_extent_and_duration(self):
        data = bytearray(400)
        struct.pack_into("<HHI",data,4,67,1,16)
        put(data,16,80,0,8)
        put(data,16+52,80)
        for i in range(4):
            put(data,80+72*i+64,1,368+8*i)
            put(data,368+8*i,1,8)
        self.assertTrue(all(rs.measures("LMT",data)[0].values()))
        put(data,396,7)
        self.assertFalse(rs.measures("LMT",data)[0]["ticks"])
        self.assertFalse(rs.measures("LMT",data[:-4])[0]["events"])

    def test_spawn_directory_bounds(self):
        data = bytearray(114)
        put(data,72,76)
        put(data,80,85)
        data[84] = 255
        data[86] = 1
        put(data,89,102)
        data[101] = 255
        self.assertEqual(rs.valid_areas(data),1)
        self.assertFalse(rs.measures("emd",data[:-1])[0]["areas"])
        data[101] = 0
        self.assertFalse(rs.measures("emd",data)[0]["areas"])

    def test_model_empty_and_index_end(self):
        data = bytearray(132)
        put(data,4,0xE6)
        self.assertTrue(rs.measures("MOD",data)[0]["empty"])
        data = bytearray(306)
        put(data,4,0xE6,0x10001,1,2)
        put(data,48,128,256,304,304)
        put(data,256+28,1)
        self.assertTrue(all(rs.measures("MOD",data)[0].values()))
        self.assertFalse(rs.measures("MOD",data+b"\0\0")[0]["index_extent"])



    def test_equal_sound_tokens_preserve_rows(self):
        data = bytearray(1088)
        put(data,4,0x20120123,2)
        data[16:1040] = b"\xff"*1024
        put(data,1040,19,1056,19,1072)
        put(data,1056,19)
        put(data,1072,19)
        tests,counts = rs.measures("MSS",data)
        self.assertTrue(tests["tokens"] and tests["ordered"])
        self.assertFalse(tests["strict"])
        self.assertEqual(counts["repeated_tokens"],1)
        put(data,1072,18)
        self.assertFalse(rs.measures("MSS",data)[0]["tokens"])

    def test_placement_sections_and_sentinel(self):
        data = bytearray(52)
        put(data,4,0x2003,16,0,1,16,16,0,0)
        put(data,36,8,1,7,255)
        self.assertTrue(all(rs.measures("IPL",data)[0].values()))
        put(data,48,0)
        self.assertFalse(rs.measures("IPL",data)[0]["lists"])
        placement = bytearray(140)
        put(placement,4,0x2003,1,88,0,0,8,8,0,52,60,0,28)
        put(placement,52,8,0,8,1,16,1)
        # Leave trailing bytes after the inner section to ensure that a
        # correct whole-file bound cannot hide a wrong nested size.
        put(placement,52+60,8,1)
        self.assertFalse(rs.measures("IPS",placement)[0]["lists"])
        put(placement,12,80,0,0,8,8,0,44,52,0,28)
        put(placement,52+52,8,1)
        self.assertTrue(all(rs.measures("IPS",placement[:132])[0].values()))
        put(placement,68,8)
        self.assertFalse(rs.measures("IPS",placement[:132])[0]["lists"])

    def test_cube_and_single_face(self):
        data = bytearray(124+48+6*48)
        put(data,4,0x600000A5,2+(8<<6)+(8<<19),6)
        for i in range(6):
            put(data,124+8*i,48*i,48*i+32)
        self.assertTrue(all(rs.measures("TEX",data)[0].values()))
        put(data,124+8+4,79)
        tests = rs.measures("TEX",data)[0]
        self.assertTrue(tests["cube_offsets"])
        self.assertFalse(tests["cube_stride"])
        put(data,4,0x200000A5,1+(8<<6)+(8<<19),1,0)
        self.assertTrue(rs.measures("TEX",data)[0]["single_offsets"])

    def test_command_group_outlier_and_tune_field(self):
        data = bytearray(448)
        put(data,4,0x20120804)
        for i in range(23):
            put(data,16+16*i,int(i==22),384)
        put(data,388,432)
        tests,counts = rs.measures("EMC",data)
        self.assertTrue(all(tests.values()))
        self.assertEqual(counts["group_22"],1)
        put(data,388,433)
        self.assertFalse(rs.measures("EMC",data)[0]["pointers"])
        put(data,188,1)
        self.assertFalse(rs.measures("emd",data)[0]["tune_slot"])

    def test_methods_and_tables(self):
        import resource_evidence as evidence
        stats = evidence.check()
        self.assertEqual(stats["class_rows"],275)
        self.assertEqual(stats["triple_proposals"],569)
        self.assertEqual(stats["layouts"],88)
        self.assertEqual(stats["checks"],360)


if __name__ == "__main__":
    unittest.main()
