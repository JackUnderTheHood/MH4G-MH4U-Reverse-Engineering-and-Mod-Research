"""Synthetic tests for selected Valor state and command boundaries."""
import sys
from pathlib import Path
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "weapons/charge-blade/valor/tools"
sys.path.insert(0, str(TOOLS))

from behavior import Discharge, Stage, SwordStep, ValorGauge, blue_impact_stun
from behavior import hybrid_load_followup, q18_uses_screen_sector, transfer_buffer


class DischargeTests(unittest.TestCase):
    def test_two_buffer_windows_and_single_phial(self):
        for loaded in range(6):
            d = Discharge(loaded)
            self.assertEqual(d.sample(95, True, True), "none")
            self.assertFalse(d.buffered)
            self.assertEqual(d.sample(96, True, True), "none")
            self.assertTrue(d.buffered)
            self.assertEqual(d.sample(116, False, True), "start_iii")
            self.assertEqual(d.phials, max(0, loaded - 1))
            self.assertEqual(d.motion_end(), "start_swing")
            self.assertEqual(d.second_burst(), loaded > 0)
            self.assertFalse(d.second_burst())
            self.assertEqual(d.sample(94, True), "none")
            self.assertEqual(d.sample(114, False), "request_ii")
            self.assertIs(d.stage, Stage.NATIVE)

    def test_late_and_cancel(self):
        for clock, expected in ((115.99, "none"), (116, "start_iii"),
                                (140, "start_iii"), (140.01, "none")):
            self.assertEqual(Discharge(1).sample(clock, True, True), expected)
        d = Discharge(1)
        d.sample(96, True, True)
        self.assertEqual(d.sample(141, False, True), "none")
        self.assertFalse(d.buffered)
        self.assertEqual(d.sample(120, True, True), "start_iii")
        self.assertEqual(d.sample(120, False, eligible=False), "release")
        self.assertEqual(d.phials, 0)

    def test_natural_recovery(self):
        d = Discharge(0)
        self.assertEqual(d.sample(116, True, True), "start_iii")
        self.assertEqual(d.motion_end(), "start_swing")
        self.assertEqual(d.motion_end(), "start_recovery")
        self.assertEqual(d.motion_end(), "release")
        self.assertIs(d.stage, Stage.NATIVE)


class GuardTests(unittest.TestCase):
    def test_confirmed_block_cancels_old_roundslash(self):
        step = SwordStep(lateral=True, hybrid_red=True)
        self.assertEqual(step.sample_x(10, True), "none")
        self.assertTrue(step.roundslash_buffered)
        self.assertFalse(step.sample_guard(12, 3, actual_result=False))
        self.assertTrue(step.roundslash_buffered)
        self.assertFalse(step.sample_guard(12, 3, evasion_timer=1))
        self.assertTrue(step.sample_guard(18, 3))
        self.assertTrue(step.alive)
        self.assertFalse(step.roundslash_buffered)
        self.assertEqual(step.sample_x(20, False), "none")
        self.assertEqual(step.sample_x(26, True), "rising_slash")
        fresh = SwordStep(lateral=True, hybrid_red=True)
        self.assertEqual(fresh.sample_x(20, True), "roundslash")

    def test_heavy_and_expired_guard(self):
        for recoil in (3, 4):
            step = SwordStep(True, True)
            self.assertTrue(step.sample_guard(19.99, recoil))
            self.assertTrue(step.alive)
        step = SwordStep(True, True)
        self.assertFalse(step.sample_guard(20, 5))
        self.assertTrue(step.sample_guard(12, 5))
        self.assertFalse(step.alive)
        self.assertEqual(step.sample_x(26, True), "none")

    def test_clocks_and_chord_priority(self):
        for clock, expected in ((9.99, "none"), (19.99, "none"),
                                (20, "roundslash"), (44, "roundslash"),
                                (44.01, "none")):
            self.assertEqual(SwordStep(True, True).sample_x(clock, True), expected)
        self.assertEqual(SwordStep(True, True).sample_x(20, True, True), "none")
        self.assertEqual(SwordStep(True, False).sample_x(26, True), "rising_slash")
        self.assertEqual(SwordStep(False, True).sample_x(26, True), "rising_slash")

    def test_table_cache_only_identical_rows(self):
        a, b, c, d = (tuple([n] * 11) for n in range(4))
        end = (0xff,) + (0,) * 10
        result = transfer_buffer([a, b, c, end, d], [c, d, b, end, a], [1, 2, 3, 4, 5])
        self.assertEqual(result[:5], [3, 0, 2, 0, 0])


class GaugeAndPolicyTests(unittest.TestCase):
    def test_charge_decay_and_active_gain(self):
        gauge = ValorGauge(980)
        gauge.gain(20)
        self.assertTrue(gauge.blue)
        self.assertEqual(gauge.points, 1000)
        gauge.tick(60)
        self.assertEqual(gauge.points, 1000)
        gauge.tick(30)
        self.assertEqual(gauge.points, 985)
        gauge.gain(20)
        self.assertEqual(gauge.points, 989)
        gauge.gain(1)
        self.assertEqual(gauge.points, 990)
        gauge.points = 10
        gauge.tick(100)
        self.assertFalse(gauge.blue)
        self.assertEqual(gauge.points, 0)

    def test_hybrid_load_and_stun(self):
        self.assertEqual(hybrid_load_followup(True), "ed_ii")
        self.assertEqual(hybrid_load_followup(False), "ed_i")
        self.assertEqual(blue_impact_stun(local_blue=True, subtype=1, tier=0, old=30), 40)
        self.assertEqual(blue_impact_stun(local_blue=True, subtype=3, tier=0, old=30), 40)
        self.assertEqual(blue_impact_stun(local_blue=True, subtype=2, tier=0, old=30), 30)
        self.assertEqual(blue_impact_stun(local_blue=False, subtype=1, tier=0, old=30), 30)
        self.assertEqual(blue_impact_stun(local_blue=True, subtype=1, tier=3, old=30), 30)

    def test_q18_requires_every_gate(self):
        self.assertTrue(q18_uses_screen_sector(True, True, True, True, True))
        for i in range(5):
            flags = [True] * 5
            flags[i] = False
            self.assertFalse(q18_uses_screen_sector(*flags))


if __name__ == "__main__":
    unittest.main()
