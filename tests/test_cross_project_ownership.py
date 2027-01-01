"""Check that feedback fixes return to the owner without changing old releases."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "qol/tools")]
from stage import Sources, digest, read_json
from q19_feedback import apply_feedback


class OwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Sources()
        cls.notes = read_json(ROOT / "qol/research/owner-checks.json")
        cls.labels = read_json(ROOT / "qol/settings/labels.json")

    def get(self, profile, region, name):
        key = self.source.index["stages"][profile + "-" + region]["sources"]["source/" + name]
        return self.source.public(key)

    def test_all_persistent_ids_follow_the_installed_host(self):
        schema = read_json(ROOT / "qol/settings/switches.json")
        profiles = {host + "-" + region: rule for host, entries in schema["stage_profiles"].items()
                    for region, rule in entries.items()}
        self.assertEqual(profiles.keys(), self.source.index["stages"].keys())
        for label, rule in profiles.items():
            host, region = label.rsplit("-", 1)
            with self.subTest(stage=label):
                selection = schema["profiles"][rule]
                self.assertIn(region, selection["regions"])
                hpp = self.get(host, region, "feature_settings.hpp").decode()
                definition = re.search(r"enum class Id\s*:\s*u32\s*\{([^}]+)\}", hpp).group(1)
                actual = [(int(bit), name) for name, bit in re.findall(r"(\w+)\s*=\s*(\d+)", definition)]
                overrides = selection.get("overrides", {})
                expected = [(r["bit"], overrides.get(str(r["bit"]), r["name"]))
                            for r in schema["switches"][:selection["known_count"]]]
                self.assertEqual(actual, expected)
                logic = self.get(host, region, "feature_settings.inc")
                self.assertEqual(b"legacyDamage" in logic, host != "qol")
                self.assertEqual(b"preference.knownBits == ((1u << 19) - 1)" in logic,
                                 selection.get("p7_migration", False))

    def test_feedback_owners_and_revision_boundaries(self):
        owners = {"charge_blade_gp.cpp": "cb-gp-shared", "shared_gp_window.cpp": "shared-adapter",
                  "life_honing.cpp": "honing-life", "hunter_barrels.inc": "damage-display",
                  "palico_damage.inc": "damage-display", "wardrobe.hpp": "layered-equipment",
                  "valor_steps.inc": "cb-valor"}
        for label, spec in self.source.index["stages"].items():
            host, region = label.rsplit("-", 1)
            valor = host in ("meadow", "feedback7", "r2v128")
            modern = host == "modernized"
            with self.subTest(stage=label):
                for path, key in spec["sources"].items():
                    name = Path(path).name
                    if name in owners or re.match(r"q\d+_", name) or name in (
                            "qol.cpp", "feature_settings.hpp", "feature_settings.inc",
                            "climate.cpp", "gathering_input.cpp", "gathering_timing.cpp", "map_info.cpp"):
                        row = self.source.index["sources"].get(key) or self.source.local[key]
                        self.assertEqual(row["owner"], owners.get(name, "qol"), path)
                item = host != "qol" or region == "jpn"
                feedback = valor or modern or (host == "qol" and region == "jpn")
                for name in ("q14_advanced_quests.inc", "q15_moving_items.inc", "q16_quest_intro_skip.inc"):
                    self.assertEqual("source/" + name in spec["sources"], item)
                for name in ("q17_sharpness_feedback.inc", "q18_directional_control.inc",
                             "q19_small_monster_retreat.inc"):
                    self.assertEqual("source/" + name in spec["sources"], feedback)
                if item:
                    motion = self.get(host, region, "q15_moving_items.inc")
                    self.assertEqual(b"RecoveryLayers(" in motion, valor)
                    self.assertEqual(b"IsRecoverySparks(" in motion, not valor)
                timing = self.get(host, region, "q12_whetstone.inc")
                self.assertEqual(b"Gauge::FlashCue(" in timing, modern)
                self.assertEqual(b"Gauge::HoldBlade(" in timing, valor)
                self.assertEqual(b"MapBoundKey(" in self.get(host, region, "map_info.cpp"), valor)

    def test_original_q19_delta_exact_and_idempotent_in_checkout(self):
        for region in ("jpn", "usa", "eur"):
            before = self.get("meadow", region, "q19_small_monster_retreat.inc")
            after = self.get("feedback7", region, "q19_small_monster_retreat.inc")
            self.assertEqual(after, self.get("r2v128", region, "q19_small_monster_retreat.inc"))
            self.assertNotEqual(before, after)
            self.assertEqual(apply_feedback(before, region), after)
            self.assertEqual(apply_feedback(after, region), after)

    def test_actor_display_separation(self):
        for region in ("jpn", "usa", "eur"):
            for name, pattern in self.notes["western_roles"].items():
                before = self.notes["regions"][region]["regionalfix_to_meadow"][name]
                code = self.get("meadow", region, name)
                self.assertEqual(digest(code), before["checkout_sha256"], (region, name))
                if region != "jpn":
                    for variant in ("meadow", "feedback7", "r2v128"):
                        words = re.findall(rb"0x0?108(bb8c|260c)", self.get(variant, region, name), re.I)
                        self.assertEqual("".join("A" if w.lower() == b"bb8c" else "H" for w in words),
                                         pattern, (region, variant, name))

    def test_pair_is_profile_specific(self):
        for region in ("jpn", "usa", "eur"):
            for profile in ("qol", "p7", "modernized", "meadow", "feedback7", "r2v128"):
                bank = self.source.index["stages"][profile + "-" + region]["sources"]
                pair = profile in ("meadow", "feedback7", "r2v128")
                self.assertEqual("source/q20_q21.inc" in bank, pair)
                settings = self.get(profile, region, "feature_settings.hpp")
                self.assertEqual(b"TargetCycle = 23" in settings, pair)
                self.assertEqual(b"AllRewards = 24" in settings, pair)

    def test_menu_and_reward_locales_agree(self):
        self.assertEqual(self.labels["early_valor_test3_bit24"]["usa"]["en"], "Send All to Box")
        for region in ("jpn", "usa", "eur"):
            for profile in ("meadow", "feedback7", "r2v128"):
                row = self.labels["labels"]["24"][region]
                menu = self.get(profile, region, "start_menu.hpp" if region == "jpn" else "start.inc")
                for caption in self.labels["labels"]["23"][region].values():
                    self.assertIn(caption.encode("utf-8"), menu)
                function = self.get(profile, region, "q20_q21.inc")
                self.assertEqual(len(row), 2 if region == "jpn" else 5)
                for caption in row.values():
                    self.assertIn(caption.encode("utf-8"), menu)
                    self.assertIn(caption.encode("utf-8"), function)
