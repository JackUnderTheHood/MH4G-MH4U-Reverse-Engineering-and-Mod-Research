"""Format, migration, localized menu and research-map reference checks."""

import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qol" / "settings"))
from codec import ALIASES, Record, decode, latest, migrate, preview_style


class SettingsTests(unittest.TestCase):
    def test_record_and_torn_write(self):
        first = Record(7, 0x7FFF, 0x7FFF)
        second = Record(8, 0x7FFF, 0x7FFE)
        self.assertEqual(decode(first.encode()), first)
        self.assertEqual(latest(first.encode() + second.encode()), (1, second))
        self.assertEqual(latest(first.encode() + second.encode()[:16]), (0, first))
        broken = bytearray(second.encode())
        broken[12] ^= 0x40
        self.assertIsNone(decode(bytes(broken)))
        self.assertEqual(latest(first.encode() + bytes(broken)), (0, first))
        wrap = Record(0, 0x7FFF, 0x7FFF)
        old = Record(0xFFFFFFFF, 0x7FFF, 0x7FFF)
        self.assertEqual(latest(old.encode() + wrap.encode()), (1, wrap))

    def test_new_bits_default_on_alias_off_respected(self):
        self.assertEqual(migrate(None, "qol-1.1.13").enabled, (1 << 21) - 1)
        for pair in ALIASES:
            for bit in range(15):
                if pair & (1 << bit):
                    prior = Record(3, 0x7FFF, 0x7FFF & ~(1 << bit))
                    migrated = migrate(prior, "qol-1.1.13")
                    self.assertEqual(migrated.enabled & pair, 0)
                    self.assertEqual(migrated.known, (1 << 21) - 1)
                    self.assertTrue(migrated.enabled & (1 << 20))

    def test_p7_damage_migration_and_legacy_sources(self):
        p7_known = (1 << 19) - 1
        p7_off = Record(2, p7_known, p7_known & ~(1 << 18))
        modern = migrate(p7_off, "modernized-1.3")
        self.assertFalse(modern.enabled & (1 << 22))
        self.assertTrue(modern.enabled & (1 << 18))
        self.assertTrue(modern.enabled & (1 << 15))

        legacy = Record(2, 0xFFFF, 0xFFFF & ~(1 << 15) & ~(1 << 8))
        modern = migrate(None, "modernized-1.3", legacy)
        self.assertFalse(modern.enabled & (1 << 22))
        self.assertFalse(modern.enabled & (1 << 8))
        self.assertTrue(modern.enabled & (1 << 15))

    def test_p7_as_an_intermediate_host(self):
        for region in ("jpn", "usa", "eur"):
            legacy = Record(1, 0xffff, 0x7fff & ~(1 << 9))
            p7 = migrate(None, "p7-" + region, legacy)
            self.assertEqual(p7.known, (1 << 19) - 1)
            self.assertFalse(p7.enabled & (1 << 18))
            self.assertFalse(p7.enabled & (1 << 9))
            self.assertTrue(p7.enabled & (1 << 15))
            already_set = Record(2, 1 << 18, 1 << 18)
            self.assertTrue(migrate(already_set, "p7-" + region, legacy).enabled & (1 << 18))
            for stage in ("modernized", "meadow", "feedback7", "r2v128"):
                next_record = migrate(p7, stage + "-" + region)
                self.assertFalse(next_record.enabled & (1 << 22))
                self.assertTrue(next_record.enabled & (1 << 18))
                self.assertFalse(next_record.enabled & (1 << 9))
        with self.assertRaises(ValueError):
            migrate(None, "p7-unknown")

    def test_q20_q21_pair_first_use_and_explicit_off(self):
        old = Record(9, 0x00FFFFFF, 0x007FFFFF)
        upgraded = migrate(old, "valor-q20-q21-test.3")
        self.assertTrue(upgraded.enabled & (1 << 23))
        self.assertTrue(upgraded.enabled & (1 << 24))
        explicit = Record(10, upgraded.known, upgraded.enabled & ~(1 << 23))
        self.assertFalse(migrate(explicit, "valor-1.2.6-regionalfix-test.2").enabled & (1 << 23))

    def test_release_style_is_separate_from_shared_options(self):
        low = (1 << 26) - 1
        for stage in ("r2v128-jpn", "r2v128-usa", "r2v128-eur", "valor-1.2.8"):
            for known, enabled, name in ((0, 0, "ordinary"), (1, 1, "ordinary"), (2, 2, "ordinary"),
                                         (3, 0, "ordinary"), (3, 1, "valor"), (3, 2, "hybrid"),
                                         (3, 3, "ordinary")):
                src = Record(7, low | known << 30, (low ^ (1 << 23)) | enabled << 30)
                self.assertEqual(preview_style(src, stage), name)
                self.assertEqual(migrate(src, stage), src)
                self.assertIsNone(preview_style(src, "p7-usa"))
            self.assertEqual(migrate(None, stage), Record(0, low, low))
        with self.assertRaises(ValueError):
            preview_style(Record(0, 0, 0), "r2v128-unknown")

    def test_stage_and_menu_data_crosscheck(self):
        features = ROOT / "qol" / "features" / "stages.json"
        switches = ROOT / "qol" / "settings" / "switches.json"
        labels = ROOT / "qol" / "settings" / "labels.json"
        stages = json.loads(features.read_text(encoding="utf-8"))["research_stages"]
        schema = json.loads(switches.read_text(encoding="utf-8"))
        captions = json.loads(labels.read_text(encoding="utf-8"))["labels"]
        self.assertEqual([stage["id"] for stage in stages], [f"Q{i}" for i in range(1, 22)])
        self.assertEqual([row["bit"] for row in schema["switches"]], list(range(26)))
        self.assertEqual(len(schema["modernized_qol_menu"]), 15)
        self.assertEqual(len(schema["valor_qol_menu"]), 17)
        self.assertEqual(schema["valor_qol_menu"][-2:], [23, 24])
        for stage in stages:
            for bit in stage["settings_bits"]:
                self.assertIn(bit, range(26))
        self.assertEqual(captions["23"]["jpn"]["ja"], "R3でターゲット切替")
        self.assertEqual(captions["24"]["usa"]["en"], "Send All to Item Box")
        for row in captions.values():
            self.assertEqual(set(row), {"jpn", "usa", "eur"})
            self.assertEqual(set(row["jpn"]), {"ja", "zh"})
            self.assertEqual(set(row["usa"]), {"en", "fr", "es", "de", "it"})
            self.assertEqual(set(row["eur"]), {"en", "fr", "es", "de", "it"})


if __name__ == "__main__":
    unittest.main()
