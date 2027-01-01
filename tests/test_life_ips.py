"""Verify the historical Life instruction source and optional private rebuilds."""

import json
import os
from pathlib import Path
import struct
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "equipment" / "honing-life" / "standalone"))
sys.path.insert(0, str(ROOT / "equipment" / "honing-life" / "research"))
import arm_program as arm
import build_ips
from policy_model import COOLDOWN_UNITS, GREEN_UNITS, exact_special_source, honing_selector, recovery


class LifePolicyTests(unittest.TestCase):
    def test_healing_and_cooldown_scope(self):
        expected = {1: 1, 15: 1, 23: 1, 33: 2, 38: 2, 115: 8, 100: 7}
        for damage, amount in expected.items():
            self.assertEqual(recovery(damage, life_selected=True, cooldown=0, eligible=True), amount)
            self.assertEqual(recovery(damage, life_selected=True, cooldown=0.1, eligible=True), 0)
            self.assertEqual(recovery(damage, life_selected=False, cooldown=0, eligible=True), 0)
            self.assertEqual(recovery(damage, life_selected=True, cooldown=0, eligible=False), 0)
        self.assertEqual(recovery(0, life_selected=True, cooldown=0, eligible=True), 0)
        self.assertEqual(recovery(-1, life_selected=True, cooldown=0, eligible=True), 0)
        self.assertEqual((COOLDOWN_UNITS, GREEN_UNITS), (12, 120))

    def test_two_high_bits_and_special_source_scope(self):
        for selector in range(4):
            for low in (0, 0x02090E, 0x3FFFFFFF):
                self.assertEqual(honing_selector((selector << 30) | low), selector)
        for region, type3, type1c, shell in (
            ("jpn", 0x00E4CDD8, 0x00E4D8C8, 0x00E4D158),
            ("usa", 0x00E6D3DC, 0x00E6DECC, 0x00E6D75C),
            ("eur", 0x00E6D3DC, 0x00E6DECC, 0x00E6D75C),
        ):
            for subtype in (0xED, 0xEE):
                self.assertTrue(exact_special_source(region, 1, type3, 3, subtype))
                self.assertFalse(exact_special_source(region, 0, type3, 3, subtype))
            for subtype in (0xDE, 0xDF, 0xE0):
                self.assertFalse(exact_special_source(region, 1, type3, 3, subtype))
            for subtype in range(4):
                self.assertTrue(exact_special_source(region, 1, type1c, 0x1C, subtype))
            self.assertFalse(exact_special_source(region, 1, type1c, 0x1C, 4))
            for subtype in range(5):
                self.assertTrue(exact_special_source(region, 1, shell, 0x0B, subtype))
            self.assertFalse(exact_special_source(region, 1, shell, 0x0B, 5))


class LifeSourceTests(unittest.TestCase):
    def test_corrected_timer_and_selector_word(self):
        base = arm.life_words(0x0106CFFC)
        v61 = arm.life_words(0x0106CFFC, selector_fix=True)
        self.assertEqual(base[arm.TIMER_POINTER], 0x0106CFFC)
        self.assertEqual(base[arm.TIMER], 0)
        self.assertEqual(base[arm.DURATION], 0x42F00000)
        self.assertEqual(base[0x00DCDFF4], 0xE3500D0E)
        self.assertEqual(base[0x00DCDF94], 0xE5802000)
        self.assertEqual(arm.literal_target(0x00DCDF90, base[0x00DCDF90]), arm.TIMER_POINTER)
        self.assertEqual([addr for addr in sorted(base) if base[addr] != v61[addr]], [0x00DCDF40, 0x00DCDFD0])

    def test_native_entry_arithmetic_and_branches(self):
        region = build_ips.load_profile("jpn")
        patch = arm.native_patches(cave_base=region["cave_base"], update_hook=region["native_update_hook"],
            life_entry=region["life_entry"], life_rng=region["life_rng"], formula=region["life_formula"],
            apply_call=region["life_apply_call"], recovery_literal=region["recovery_literal"],
            cooldown_literal=region["cooldown_literal"])
        self.assertEqual(patch[0x00BD1BC8], 0xE35000ED)
        self.assertEqual(patch[0x00BD1BCC], 0x135000EE)
        self.assertEqual(arm.branch_target(0x00BD1BB8, patch[0x00BD1BB8]), 0x00BD1C50)
        self.assertEqual(patch[0x00BD1E50], 0x3D99999A)
        self.assertEqual(patch[0x00BD1E54], 0x41400000)
        self.assertNotIn(build_ips.PROTECTED_BOUNDARY, patch)

    def test_ips_round_trip_and_input_validation(self):
        memory = build_ips.to_memory([(0x100000, b"abc"), (0x100007, b"defg")])
        self.assertEqual(build_ips.parse_ips(build_ips.make_ips(memory)), memory)
        with self.assertRaises(ValueError):
            build_ips.to_memory([(0x100000, b"aa"), (0x100001, b"bb")])
        with self.assertRaises(ValueError):
            build_ips.parse_ips(b"PATCH\x00\x00\x01\x00\x05xEOF")
        with self.assertRaises(ValueError):
            build_ips.make_ips({0: 0})
        with self.assertRaises(ValueError):
            build_ips.build_payload("jpn", b"wrong", b"wrong")


@unittest.skipUnless(os.environ.get("MH4_LIFE_PRIVATE_INPUTS_JSON"), "Provide explicit local GP/native input configuration for historical payload reassembly")
class PrivateLifeRebuildTests(unittest.TestCase):
    def test_three_region_v6_and_jpn_v61(self):
        paths = json.loads(Path(os.environ["MH4_LIFE_PRIVATE_INPUTS_JSON"]).read_text(encoding="utf-8"))
        for region in ("jpn", "usa", "eur"):
            data = paths[region]
            native = Path(data["native_image"]).read_bytes()
            gp = Path(data["gp_base"]).read_bytes()
            for fix in ((False, True) if region == "jpn" else (False,)):
                with self.subTest(region=region, selector_fix=fix):
                    ips = build_ips.build_payload(region, native, gp, selector_fix=fix)
                    self.assertEqual(len(ips), 959)
                    expected = build_ips.load_profile(region)["selector_fix_ips_sha256" if fix else "release_ips_sha256"]
                    self.assertEqual(build_ips.digest(ips), expected)
                    self.assertEqual(len(build_ips.parse_ips(ips)), 896)


if __name__ == "__main__":
    unittest.main()
