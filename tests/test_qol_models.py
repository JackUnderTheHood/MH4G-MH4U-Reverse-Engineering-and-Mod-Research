"""Host-only regression tests for the preserved QoL semantic reference models."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qol" / "research"))
from gathering_cycle_tracker import CycleTracker, Sample
from gathering_repeat_model import Event, FAMILIES, RepeatPolicy, revalidate
from whetstone_loader_lifecycle import Identity, Lifecycle
from whetstone_policy_model import Snapshot, recovery_delta


class GatheringTests(unittest.TestCase):
    def ready(self, base):
        policy = RepeatPolicy()
        self.assertIsNone(policy.update(base, 1))
        self.assertIsNone(policy.update(replace(base, sequence=2, kind="completed"), 1))
        return policy

    def test_one_offer_per_native_cycle_and_revalidation(self):
        for family in sorted(FAMILIES):
            with self.subTest(family=family):
                base = Event(1, 1, 1, 1, 1, 1, family, 1, "started", True)
                offer = replace(base, sequence=3, kind="offer")
                policy = self.ready(base)
                request = policy.update(offer, 1)
                self.assertIsNotNone(request)
                self.assertTrue(revalidate(request, offer, 1))
                self.assertIsNone(policy.update(offer, 1))
                self.assertIsNone(policy.update(replace(offer, sequence=4), 1))
                self.assertIsNone(policy.update(replace(base, sequence=5, cycle=2), 1))
                self.assertIsNone(policy.update(replace(base, sequence=6, cycle=2, kind="completed"), 1))
                self.assertIsNotNone(policy.update(replace(offer, sequence=7, cycle=2), 1))

    def test_invalid_context_does_not_repeat(self):
        for family in FAMILIES:
            base = Event(1, 1, 1, 1, 1, 1, family, 1, "started", True)
            offer = replace(base, sequence=3, kind="offer")
            request = self.ready(base).update(offer, 1)
            for changes in ({"abi": 2}, {"epoch": 2}, {"held_a": False}, {"validated": False},
                            {"healthy": False}, {"reentrant": True}, {"transition": True},
                            {"active": False}, {"available": False}, {"native_eligible": False},
                            {"player": 2}, {"area": 2}, {"target": 2}, {"family": "other"},
                            {"cycle": 2}, {"kind": "interrupted"}):
                with self.subTest(family=family, changes=changes):
                    self.assertIsNone(self.ready(base).update(replace(offer, **changes), 1))
                    self.assertFalse(revalidate(request, replace(offer, **changes), 1))
            policy = self.ready(base)
            self.assertIsNone(policy.update(replace(offer, held_a=False), 1))
            self.assertIsNone(policy.update(replace(offer, sequence=4), 1))
            self.assertIsNone(RepeatPolicy().update(offer, 1))

    def test_diagnostic_cycle_requires_matching_context(self):
        tracker = CycleTracker()
        start = Sample(1, 1, 10, 1, 0, 9, 0, 0, 0x20, 0)
        completion = replace(start, sequence=2, event=2, phase_bytes=2 << 8, completion=1)
        self.assertIsNone(tracker.ingest(start, 1))
        pair = tracker.ingest(completion, 1)
        self.assertEqual((pair.family, pair.start_sequence, pair.completion_sequence), ("gather", 1, 2))
        self.assertIsNone(tracker.ingest(completion, 1))
        self.assertIsNone(tracker.ingest(replace(start, sequence=3), 1))
        self.assertIsNone(tracker.ingest(replace(completion, sequence=5), 1))
        self.assertEqual(tracker.gaps, 1)


class WhetstoneTests(unittest.TestCase):
    def test_guarded_full_sharpness(self):
        base = Snapshot(1, 1, 91, 300, 150, "whetstone", True, True, True, False)
        self.assertEqual(recovery_delta(base, 1), 209)
        self.assertEqual(recovery_delta(replace(base, current=231, limit=450, native_delta=100,
                                               item_kind="supply_whetstone"), 1), 219)
        for changes in ({"version": 2}, {"epoch": 0}, {"epoch": 2},
                        {"successful_recovery": False}, {"adapter_validated": False},
                        {"module_healthy": False}, {"reentrant": True}, {"item_kind": "other"},
                        {"current": -1}, {"current": 301}, {"limit": 32768}, {"native_delta": 0}):
            with self.subTest(changes=changes):
                self.assertIsNone(recovery_delta(replace(base, **changes), 1))

        for limit in (300, 450, 32767):
            for current in range(limit + 1):
                for item, delta in (("whetstone", 150), ("supply_whetstone", 100)):
                    value = recovery_delta(replace(base, current=current, limit=limit,
                                                   native_delta=delta, item_kind=item), 1)
                    if value is None:
                        self.assertLessEqual(limit - current, delta)
                    else:
                        self.assertGreater(value, delta)
                        self.assertEqual(current + value, limit)


class Backend:
    """Synthetic backend exposing the historical serialized loader contract."""

    def __init__(self, failure=None):
        self.failure = failure
        self.calls = []
        self.valid = True

    def identity_valid(self, identity):
        return self.valid and identity.epoch > 0 and bool(identity.player and identity.state)

    def step(self, name):
        self.calls.append(name)
        return self.failure != name

    def allocate(self):
        return self.step("allocate")

    def map(self):
        return self.step("map")

    def validate(self):
        return self.step("validate")

    def init(self, identity):
        self.step("init")

    def init_confirmed(self, identity):
        result = self.step("init_postcondition")
        if self.failure == "identity_changed":
            self.valid = False
        return result

    def shutdown(self):
        return self.step("shutdown")

    def unmap(self):
        return self.step("unmap")

    def free(self):
        return self.step("free")


class HistoricalLifecycleTests(unittest.TestCase):
    def test_revoke_before_cleanup_and_retry(self):
        identity = Identity(1, 0x800000, 0x820000)
        backend = Backend()
        lifecycle = Lifecycle(backend)
        self.assertTrue(lifecycle.start(identity))
        self.assertTrue(lifecycle.acquire(identity))
        self.assertFalse(lifecycle.acquire(identity))
        self.assertFalse(lifecycle.cleanup())
        self.assertFalse(lifecycle.ready)
        self.assertNotIn("shutdown", backend.calls)
        lifecycle.release()
        self.assertTrue(lifecycle.cleanup())
        self.assertEqual(backend.calls[-3:], ["shutdown", "unmap", "free"])

        for fault in ("shutdown", "unmap", "free"):
            with self.subTest(fault=fault):
                backend = Backend()
                lifecycle = Lifecycle(backend)
                self.assertTrue(lifecycle.start(identity))
                backend.failure = fault
                self.assertFalse(lifecycle.cleanup())
                self.assertFalse(lifecycle.ready)
                self.assertTrue(lifecycle.allocated)
                self.assertFalse(lifecycle.clear_fault())
                backend.failure = None
                self.assertTrue(lifecycle.cleanup())
                self.assertTrue(lifecycle.clear_fault())

    def test_start_faults_rollback_and_block_stale_identity(self):
        identity = Identity(1, 0x800000, 0x820000)
        for fault in ("allocate", "map", "validate", "init_postcondition", "identity_changed"):
            with self.subTest(fault=fault):
                lifecycle = Lifecycle(Backend(fault))
                self.assertFalse(lifecycle.start(identity))
                self.assertFalse(lifecycle.ready)
                self.assertFalse(lifecycle.mapped)
                self.assertFalse(lifecycle.allocated)
                self.assertTrue(lifecycle.clear_fault())
        backend = Backend()
        lifecycle = Lifecycle(backend)
        self.assertTrue(lifecycle.start(identity))
        self.assertFalse(lifecycle.acquire(Identity(2, identity.player, identity.state)))
        backend.valid = False
        self.assertFalse(lifecycle.acquire(identity))
        self.assertTrue(lifecycle.cleanup())


if __name__ == "__main__":
    unittest.main()
