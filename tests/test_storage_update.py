"""Component-only guards for the storage and layered appearance addition."""

import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "qol/storage"
sys.path.insert(0, str(SRC))
import prepare as p


class StorageUpdate(unittest.TestCase):
    def test_assembly_and_dispatch(self):
        source = p.storage()
        self.assertFalse(re.search(r"@[\w ]+@", source))
        self.assertIn("sizeof(Record)==18216", source)
        self.assertIn("sizeof(Bank)==59248", source)
        self.assertEqual(len(set(re.findall("case 0x([a-f0-9]{6}):", source))), 111)
        self.assertEqual(len(list(p.records(SRC / "calls.tsv"))), 24)
        with self.assertRaises(ValueError):
            p.once("AA", "A", "B")

    def test_three_images_and_conflicts(self):
        layouts = {r:p.locations(r) for r in p.REGIONS}
        for r, rows in layouts.items():
            self.assertEqual(len(rows), 115)
            self.assertEqual(len(p.impact.hooks(r, "r2v128")), 276 if r == "jpn" else 273)
            self.assertEqual(set(rows), set(layouts["jpn"]))
            canonical = "".join(f"{k}\t{v:08X}\n" for k, v in sorted(rows.items()))
            self.assertEqual(hashlib.sha256(canonical.encode()).hexdigest(), SITE_DIGESTS[r])
            with self.assertRaises(ValueError):
                p.scoped_source(r, bytes(4096), rows)
            for bad in (rows["StoreC01698Hook"], int(p.impact.hooks(r,"r2v128")[0][0],16)):
                with self.assertRaises(ValueError):
                    p.verify_sites(r, dict(rows, StoreC01E20Hook=bad))
        with self.assertRaises(ValueError):
            p.verify_sites("eur", layouts["usa"])

    def test_fixed_rows_and_q21(self):
        source = p.Sources()
        for r in p.REGIONS:
            files, _ = source.resolve("r2v128-"+r)
            start = "source/start_menu.hpp" if r=="jpn" else "source/start.inc"
            before = files[start].decode().replace("\r\n","\n")
            result = p.menu(before, r)
            self.assertIn("item>=56 && item<=59", result)
            self.assertEqual(result.count("id>=57 && id<=59"), 2)
            for number in range(56,60):
                self.assertEqual(result.count("static_cast<Id>(%d)"%number), 1)
            self.assertEqual(result.count("static_cast<Id>(55)"), before.count("static_cast<Id>(55)"))
            for width in ("names","more"):
                self.assertIn(width+"[3]["+("2" if r=="jpn" else "5")+"]", result)
            with self.assertRaises(AssertionError):
                p.menu(result, r)
            reward = p.rewards(files["source/q20_q21.inc"].decode().replace("\r\n","\n"))
            self.assertIn("i<48;++i) any |= send",reward)
            self.assertLess(reward.index("const bool extended=BoxRewardBegin"), reward.index("if(extended)BoxRewardEnd"))
            with self.assertRaises(ValueError):
                p.rewards(reward)

    def test_preset_owners(self):
        rows = json.loads((SRC/"features.json").read_text(encoding="utf8"))
        self.assertEqual([(r["id"],r["display_id"],r["settings_bits"]) for r in rows],
                         [("Q23",57,[]),("Q24",58,[]),("Q25",59,[])])
        source = p.storage()
        self.assertIn("i<120 && Storage::linked(c)?Storage::data.rows[i-40]:nullptr",source)
        self.assertIn("data.dyes[i]",source)
        self.assertIn("r[0]>=99 && r[0]<120",source)
        self.assertIn("Gear::protect(c,nullptr)>=16",source)
        self.assertIn("if(blocked && !entering)return false",source)
        self.assertIn("check.h.revision!=data.h.revision",source)

    def test_owner_cases(self):
        path = ROOT/"knowledge-base/development/links.tsv"
        with path.open(encoding="utf8") as f:
            pairs = [(r["target"],r["case_id"]) for r in csv.DictReader(f,delimiter="\t") if r["relation"]=="stage"]
        self.assertEqual(sorted(x for x,_ in pairs),sorted(f"Q{i}" for i in range(1,26)))
        self.assertEqual([dict(pairs)[f"Q{i}"] for i in range(23,26)],
                         ["case.item-storage","case.gear-storage","case.equipment-sets"])
        self.assertNotIn("Q26",dict(pairs))


SITE_DIGESTS = {
    "eur": "bd055c657197fa6ab7acc273217beb1a43d746732b45505abbe7212520073d9a",
    "jpn": "8b83936bf5847fc16b8d8ed939ab8abdc9521b11b9a977d1b94a61ca214b6f80",
    "usa": "e5c262f72f3fc8b9f7c00f5421fcc8a38086ca32fcd8692f888c8814dd4ddf0d"
}


if __name__ == "__main__":
    unittest.main()
