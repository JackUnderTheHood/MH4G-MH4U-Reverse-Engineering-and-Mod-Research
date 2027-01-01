"""Check independent extension readers against existing public tools."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for directory in ("knowledge-base/tools","equipment/layered-equipment/tools","terrain/shared"):
    sys.path.insert(0,str(ROOT / directory))
import character_journal as cj
import mod_formats as fm
import mtg1
import importlib.util

spec = importlib.util.spec_from_file_location("flat_transfer", ROOT / "terrain/shared/transfer.py")
terrain = importlib.util.module_from_spec(spec)
spec.loader.exec_module(terrain)

OWNER = cj.Identity(0,bytes(range(1,25)))


def profile(version=1,rev=7,token=OWNER.name):
    out = bytearray(fm.SIZES[version-1]-4)
    fm.MT_HEADER.pack_into(out,0,f"MTG{version}".encode(),version,0,rev,token,1)
    out[44:48] = b"\xffMT2"
    struct.pack_into("<H",out,44+30*1499+28,89)
    if version == 2:
        struct.pack_into("<I",out,45044+4*1499,0x20003)
    return bytes(out)+struct.pack("<I",mtg1.checksum(out))


class ExtensionTests(unittest.TestCase):
    def test_binding_conversion(self):
        old = profile()
        legacy = mtg1.parse_bank(old,0)
        bank = fm.transmog(None,OWNER,old)
        self.assertEqual((legacy.bound,legacy.marked,legacy.revision),(1,1,bank.revision))
        self.assertEqual(bank.binding(1499).donor,89)
        self.assertTrue(bank.binding(0).marker)
        self.assertEqual(bank.binding(1499).tone,0)
        new = fm.transmog(bank.migrated(),OWNER)
        self.assertEqual(new.binding(1499),bank.binding(1499))
        p = fm.transmog(profile(2,1)+profile(2,4),OWNER)
        self.assertEqual((p.bank,p.revision,p.binding(1499).color_for_preset),(1,4,0x20003))
        with self.assertRaises(cj.Invalid):
            p.binding(1500)
        self.assertIsNone(fm.transmog(None,OWNER))

    def test_fail_closed_on_v2_or_name_mismatch(self):
        for bad in [b"",bytes(51048),profile(2)[:-1],profile(2)+profile(2,10,bytes(24))]:
            with self.assertRaises(cj.Invalid):
                fm.transmog(bad,OWNER,profile())

    def test_binding_identity_and_growth(self):
        saved = bytearray(profile(2))
        profile_bytes = bytes(range(2,26))+b"\x01"+bytes(range(18))
        items = bytearray(1500*28)
        items[-28:-24] = bytes((3,5,11,0))
        saved[48:52] = struct.pack("<I",cj.fnv(profile_bytes[24:43]))
        at = 44+30*1499
        saved[at:at+28] = items[-28:]
        saved[-4:] = struct.pack("<I",cj.fnv(saved[:-4]))
        chosen = fm.transmog(bytes(saved),OWNER)
        self.assertTrue(fm.rename_compatible(chosen,profile_bytes,bytes(items)))
        items[-1] ^= 1
        self.assertFalse(fm.rename_compatible(chosen,profile_bytes,bytes(items)))
        self.assertFalse(fm.rename_compatible(chosen,profile_bytes[:-1]+b"\x00",bytes(1500*28-28)+chosen.binding(1499).witness))
        self.assertTrue(fm.kinsect_reachable(0,28,0,10))
        self.assertTrue(fm.kinsect_reachable(12,32,1,11))
        self.assertTrue(fm.kinsect_reachable(33,33,1,11))
        for sample in ((0,29,0,10),(0,28,0,9),(2,3,6,7),(5,3,3,6),(24,25,4,10),
                       (2,2,4,3),(35,35,8,9),(11,28,6,12)):
            self.assertFalse(fm.kinsect_reachable(*sample))
        admitted = sum(fm.kinsect_reachable(a,b,i,j) for a in range(35) for b in range(35)
                       for i in range(12) for j in range(12))
        self.assertEqual(admitted,3790)

    def test_terrain_reader(self):
        member = bytearray(0xD0)
        member[:8] = b"\xa0\0\0\0v005"
        member[0xC0] = 8
        member[0xC4] = 17
        data = struct.pack("<4s8I6I",b"VFT1",1,8,17,len(member),0,0,0,2,0xC8,0,7,0xCC,0,18)
        row = fm.vft(data)[8]
        edited = terrain.apply_quest_record(bytes(member),row,True)
        self.assertEqual(struct.unpack_from("<II",edited,0xC8),(7,18))
        self.assertEqual(terrain.apply_quest_record(edited,row,False),member)
        with self.assertRaises(ValueError):
            terrain.apply_quest_record(edited[:0xCC]+bytes(4),row,False)
        for bad in [data[:-1],data+b"\0",data[:48]+data[36:48],data[:36]+bytes(12)+data[48:],
                    b"VFT0"+data[4:],data[:4]+bytes(4)+data[8:]]:
            with self.assertRaises(cj.Invalid):
                fm.vft(bad)


if __name__ == "__main__":
    unittest.main()
