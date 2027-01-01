"""Hash-guarded Feedback patch contract and optional full source reconstruction."""

import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qol" / "tools"))
import q19_feedback


class FeedbackTests(unittest.TestCase):
    def test_hash_gate_and_idempotence(self):
        source = b"a\nb\nc\n"
        target = b"a\nchanged\nc\n"
        row = {"parent": q19_feedback.digest(source), "result": q19_feedback.digest(target),
               "hunks": [[1, 2, "changed\n"]]}
        with patch.object(q19_feedback, "variants", return_value=[row]):
            self.assertEqual(q19_feedback.apply_feedback(source, "jpn"), target)
            self.assertEqual(q19_feedback.apply_feedback(target, "jpn"), target)
            with self.assertRaises(ValueError):
                q19_feedback.apply_feedback(b"unknown", "jpn")
        row["result"] = "0" * 64
        with patch.object(q19_feedback, "variants", return_value=[row]):
            with self.assertRaises(ValueError):
                q19_feedback.apply_feedback(source, "jpn")

    def test_authored_patch_identity(self):
        raw = q19_feedback.CHANGES.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "57c04ef53849e01c09d17317070dad4ffe2943aeb266b3d18a3521349e6adf9d")
        table = json.loads(raw)
        self.assertEqual(set(table), {"jpn", "usa", "eur"})
        for region in table:
            rows = q19_feedback.variants(region)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["result"], rows[1]["result"])
            self.assertNotEqual(rows[0]["parent"], rows[1]["parent"])


@unittest.skipUnless(os.environ.get("MH4_Q19_PRIVATE_INPUTS_JSON"), "Provide explicit paths to historical regional source files for exact patch verification")
class PrivateFeedbackTests(unittest.TestCase):
    def test_exact_region_sources(self):
        inputs = json.loads(Path(os.environ["MH4_Q19_PRIVATE_INPUTS_JSON"]).read_text(encoding="utf-8"))
        for region, source in inputs.items():
            with self.subTest(region=region):
                original = Path(source).read_bytes()
                result = q19_feedback.apply_feedback(original, region)
                self.assertEqual(q19_feedback.digest(result), q19_feedback.variants(region)[0]["result"])
                self.assertEqual(q19_feedback.apply_feedback(result, region), result)


if __name__ == "__main__":
    unittest.main()
