"""Cross-component invariants. These tests use no external data or network."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gp
import impact
import kits
import stage
import sync


class Packages(unittest.TestCase):
    def test_overlap_and_exclusivity(self):
        for region in gp.REGIONS:
            self.assertEqual(len(impact.overlap(region)), 3)
            self.assertEqual(impact.select(region, ["fast"])["range_overlap_bytes"], 272)
            for incompatible in (["fast", "combined"], ["life", "combined"], ["life", "fast"],
                                 ["meadow", "qol"], ["p7", "life"], ["p7", "fast"], ["qol", "qol"]):
                with self.assertRaises(ValueError):
                    impact.select(region, incompatible)
            for choice in impact.ROUTES:
                self.assertEqual(impact.select(region, [choice])["package"], choice)

    def test_feedback_and_meadow_hooks(self):
        for region in gp.REGIONS:
            before = impact.hooks(region, "meadow")
            after = impact.hooks(region, "feedback7")
            self.assertEqual(len(before), 235)
            if region == "jpn":
                self.assertEqual(len(after), 237)
                self.assertEqual({row[2] for row in after} - {row[2] for row in before},
                                 {"HunterNameButtonHook", "HunterNameTouchHook"})
            else:
                self.assertEqual(before, after)

    def test_specific_feature_consumers(self):
        graph = impact.graph()
        labels = impact.path_consumers("qol/src/q20_q21.inc")
        self.assertEqual(set(labels), {f"stage/{p}-{r}" for p in ("meadow", "feedback7", "r2v128") for r in gp.REGIONS})
        kits_here = {x for x in impact.affected(graph, labels) if x.startswith("kit/")}
        self.assertEqual(len(kits_here), 20)
        self.assertTrue(all(x.startswith(("kit/meadow-", "kit/feedback7-", "kit/r2v128-")) for x in kits_here))
        self.assertIn("kit/life-usa", impact.affected(graph, ["release/gp-combined"]))
        with self.assertRaises(ValueError):
            impact.affected(graph, ["unregistered"])

    def test_malformed_ips(self):
        record = b"\x00\x00\x01\x00\x01\xee"
        for data in (b"", b"PATCHEOF", b"PATCH" + record + record + b"EOF",
                     b"PATCH" + record + b"EOF!", b"PATCH" + record[:-1],
                     b"PATCH\xff\xff\xff\x00\x02aaEOF", b"PATCH\x00\x00\x00\x00\x00EOF"):
            with self.assertRaises(ValueError):
                gp.records(data)

    def test_kit_rejects_wrong_product(self):
        book = stage.read_json(kits.BOOK)
        row = next(r for r in book["kits"]["p7-jpn"]["members"] if r[3])
        row[3] = "qol/jpn/MH4GMods.3gx"
        with self.assertRaisesRegex(ValueError, "stale executable"):
            kits.check_book(book)


class PinnedSource(unittest.TestCase):
    def test_reject_fuzzy_matching(self):
        patch = b"--- a\n+++ b\n@@ -2,1 +2,1 @@\n-b\n+c\n"
        self.assertEqual(stage.apply_delta(b"a\nb\n", patch), b"a\nc\n")
        for broken in (patch.replace(b"-b", b"-x"), patch.replace(b"+2,1", b"+2,3"),
                       patch.replace(b"-2,1", b"-7,1"), patch[:6]):
            with self.assertRaises(ValueError):
                stage.apply_delta(b"a\nb\n", broken)

    def test_preimage_and_cycles(self):
        sources = stage.Sources()
        key = next(k for k, s in sources.index["sources"].items() if "base" in s)
        sources.index["sources"][key]["base"] = key
        with self.assertRaisesRegex(ValueError, "Cycle"):
            sources.public(key)
        header = (ROOT / "shared/regions/jpn/hook_inventory.hpp").read_bytes()
        with self.assertRaisesRegex(ValueError, "preimage"):
            stage.hook_rows(header, bytes(512))

    def test_path_escape(self):
        for path in ("../foreign", "test//file", "data/./t", "/etc/passwd", "a\\b", "dir:stream"):
            with self.assertRaises(ValueError):
                stage.relative(ROOT, path)
        with self.assertRaises(ValueError):
            stage.outside(ROOT / "build-test")

    def test_missing_config_stops_early(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            for command, hint in ((["tools/stage.py", "--profile", "meadow", "--region", "jpn",
                                    "--build"], "Configure inputs"), (["tools/build_all.py"], "Set sdk"),
                                  (["tools/life.py"], "Set code.jpn")):
                result = subprocess.run([sys.executable, "-B", *command, "--config", "config.example.json",
                                         "--out", str(work)], cwd=ROOT, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(hint, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(work.exists())


class UpdateComparison(unittest.TestCase):
    def test_two_sided_changes_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "upstream", Path(tmp) / "checkout"
            old.mkdir()
            new.mkdir()
            a, b = old / "a.cpp", new / "b.cpp"
            a.write_bytes(b"unmodified\r\n")
            b.write_bytes(b"unmodified\n")
            record = dict(component="qol", project="example", source=str(a), destination=b.name,
                          source_sha256=sync.file_hash(a), destination_sha256=sync.file_hash(b))
            watch = dict(component="qol", project="example", directory=str(old), patterns=["*.cpp"],
                         known_names=["a.cpp"])
            baseline = dict(format=1, records=[record], watches=[watch])

            def statuses():
                report = sync.compare(baseline, new)
                self.assertEqual(report, sync.compare(baseline, new))
                return {row["status"] for row in report["changes"]}

            self.assertEqual(statuses(), set())
            a.write_bytes(b"old edit")
            self.assertEqual(statuses(), {"changed-source"})
            b.write_bytes(b"local edit")
            self.assertEqual(statuses(), {"conflict"})
            self.assertEqual(a.read_bytes(), b"old edit")
            self.assertEqual(b.read_bytes(), b"local edit")
            a.write_bytes(b"unmodified\r\n")
            self.assertEqual(statuses(), {"changed-local"})
            b.unlink()
            self.assertEqual(statuses(), {"deleted-local"})
            b.write_bytes(b"unmodified\n")
            a.unlink()
            self.assertEqual(statuses(), {"deleted-source"})
            (new / "added.cpp").write_bytes(b"new")
            (old / "new.cpp").write_bytes(b"upstream")
            (old / "ignore.bin").write_bytes(b"ignore")
            self.assertEqual(statuses(), {"added-local", "added-source", "deleted-source"})

    def test_convergence(self):
        self.assertEqual(sync.classify("one", "three", "two", "three"), "converged")
        self.assertEqual(sync.classify("one", None, "two", None), "deleted-both")


if __name__ == "__main__":
    unittest.main()
