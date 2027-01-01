"""Public regressions for the v1.2.8 stage, isolated native sites and archive dependencies."""
from copy import deepcopy
from pathlib import Path
import re
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import impact
import kits
import stage
import release128
import struct

TOOLS = ROOT / "equipment/layered-equipment/tools"
PINYIN = runpy.run_path(str(TOOLS / "full_pinyin.py"))
REGIONS = ("jpn", "usa", "eur")


class Release128(unittest.TestCase):
    def test_exact_inventory(self):
        for r in REGIONS:
            base = impact.hooks(r, "feedback7")
            newer = impact.hooks(r, "r2v128")
            self.assertEqual(len(newer), 276 if r == "jpn" else 273)
            self.assertTrue(all(row in newer for row in base))
            added = [row for row in newer if row not in base]
            self.assertTrue(all(row[3] == "menu" and row[5] == "hooks.o" for row in added))
            self.assertTrue(all(re.fullmatch("sha256:[0-9a-f]{64}", row[1]) for row in added))
            callbacks = {row[2] for row in added}
            self.assertEqual(sum(name.startswith("Gq") for name in callbacks), 31)
            self.assertEqual(sum(name.startswith("Outfit") for name in callbacks), 4)
            keyboard = {"EditPollHook5", "KeyPadHook6", "FittingHook"}
            if r == "jpn":
                keyboard.add("HanPanelHook6")
            self.assertEqual({n for n in callbacks if not n.startswith(("Gq", "Outfit"))}, keyboard)

    def test_declared_inputs(self):
        plan = release128.plan()
        self.assertEqual(len(plan["inputs"]), 22)
        self.assertEqual(len(plan["kit_inputs"]), 168)
        self.assertEqual(len(plan["generated_lobbies"]), 7)
        self.assertTrue(set(plan["generated_lobbies"].values()) <= set(plan["kit_inputs"]))
        self.assertFalse(set(plan["generated_lobbies"]) & set(plan["kit_inputs"]))
        self.assertEqual(len(plan["archives"]), 7)
        self.assertTrue((ROOT / plan["sdk_manifest"]).is_file())
        self.assertTrue((ROOT / plan["sdk_headers"]).is_file())

    def test_header_budget_and_identity(self):
        targets = release128.plan()["targets"]
        for r in REGIONS:
            image = 2439768 if r == "jpn" else (2429520 if r == "usa" else 2429776)
            title = targets[r]["title_id"]
            data = bytearray(320)
            data[:8] = b"3GX$0002"
            struct.pack_into("<I", data, 100, image - 256)
            struct.pack_into("<I", data, 0x30, 0x23)
            struct.pack_into("<II", data, 0x80, 1, 256)
            struct.pack_into("<I", data, 256, int(title[-8:], 16))
            self.assertEqual(release128.header(data, [title], image)["margin"],
                             4096 if r == "jpn" else 12288)
            for site in (0, 0x30, 100, 0x80, 0x84, 0x88, 256):
                other = data.copy()
                other[site] ^= 1
                with self.assertRaises(ValueError):
                    release128.header(other, [title], image)
            struct.pack_into("<I", data, 100, image - 256 + 16384)
            with self.assertRaisesRegex(ValueError, "reservation"):
                release128.header(data, [title], image + 16384)

    def test_region_specific_inputs(self):
        source = stage.Sources()
        for region in REGIONS:
            label = "r2v128-" + region
            files, missing = source.resolve(label)
            self.assertTrue(missing)
            self.assertFalse(any(b"@Q22:" in value for value in files.values()))
            self.assertEqual(sum(b"@JP:" in value for value in files.values()), 2 if region == "jpn" else 0)
            paths = {p for row in source.source_map(label).values() for p in row}
            self.assertIn("qol/src/q22/common/activate.inc", paths)
            self.assertIn(f"qol/src/q22/{region}/entry.S", paths)
            self.assertEqual("equipment/layered-equipment/tools/full_pinyin.py" in paths, region == "jpn")
            self.assertEqual(impact.path_consumers(f"qol/src/q22/{region}/guild.inc"), ["stage/" + label])
        self.assertEqual(impact.path_consumers("qol/src/q22/western/counter.inc"),
                         ["stage/r2v128-eur", "stage/r2v128-usa"])

    def test_splice_checks(self):
        for mode in ("missing", "misrouted", "duplicate"):
            source = stage.Sources()
            spec = source.index["stages"]["r2v128-jpn"]
            pieces = source.index["sources"][spec["sources"]["source/hooks.S"]]["parts"]
            if mode == "missing":
                pieces.clear()
            elif mode == "duplicate":
                pieces["other.S"] = pieces["entry.S"]
            else:
                other = source.index["stages"]["r2v128-usa"]["sources"]["source/hooks.S"]
                pieces["entry.S"] = source.index["sources"][other]["parts"]["entry.S"]
            with self.assertRaises(ValueError):
                source.resolve("r2v128-jpn")

    def test_phonetic_controls(self):
        self.assertEqual(PINYIN["key"]("BA"), 55)
        with self.assertRaises(ValueError):
            PINYIN["key"]("bA")
        with self.assertRaises(ValueError):
            PINYIN["generate"](b"not a catalog")
        with self.assertRaises(ValueError):
            PINYIN["verify"]({"pinyin-search.inc": b"bad", "pinyin-compose.inc": b"bad"})
        rows = {"Armor": [("AA", "ab"), ("AA", "ab")], "Weapon": [("C", "c")]}
        pool, offsets = PINYIN["index"](rows, {"a":"AN", "b":"AI", "c":"CHU"}, {"readings":{}})
        self.assertEqual(pool, b"AnAi\0Chu\0")
        self.assertEqual(offsets, {"Armor":[0, 0], "Weapon":[5]})

    def test_archive_recipe(self):
        book = stage.read_json(kits.BOOK)
        selected = {k:v for k,v in book["kits"].items() if v["family"] == "r2v128"}
        self.assertEqual(len(selected), 7)
        self.assertEqual(sum(len(r["members"]) for r in selected.values()), 692)
        self.assertEqual(len({h for spec in selected.values() for h in spec["layouts"]}), 7)
        needed = kits.inputs_for(selected)
        self.assertEqual(len(needed), 168)
        self.assertFalse(needed.intersection(h for spec in selected.values() for h in spec["layouts"]))
        for change in ("delete", "swap", "extra"):
            bad = deepcopy(book)
            mapping = bad["kits"]["r2v128-usa-azahar"]["layouts"]
            key = next(iter(mapping))
            if change == "delete":
                del mapping[key]
            elif change == "swap":
                mapping[key] = key
            else:
                mapping["0"*64] = mapping[key]
            with self.assertRaises(ValueError):
                kits.check_book(bad)


if __name__ == "__main__":
    unittest.main()
