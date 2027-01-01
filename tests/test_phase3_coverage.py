"""Recalculate Phase 3 report populations directly from the exported text."""
from collections import Counter
import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / "knowledge-base"


def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader((s for s in stream if not s.startswith("#")), delimiter="\t")


def table(directory):
    for path in sorted((KB / directory).glob("[0-9]*.tsv")):
        yield from rows(path)


def document(name):
    return (ROOT / "docs" / name).read_text(encoding="utf8")


class ReportBoundaries(unittest.TestCase):
    def test_hook_sites_are_distinct_from_entry_claims(self):
        profiles = json.loads((ROOT / "catalog/hooks.json").read_text(encoding="utf8"))["regions"]
        groups = {}
        for region, source in profiles.items():
            sites = [s for s in source["r2v128_add"] if s[2].startswith(("Gq", "Outfit"))]
            self.assertEqual(Counter("guild" if s[2].startswith("Gq") else "outfit" for s in sites),
                             {"guild": 31, "outfit": 4})
            groups[region] = {s[2]: int(s[0], 16) for s in sites}
            self.assertEqual(len(set(groups[region].values())), 35)
        self.assertEqual(groups["jpn"].keys(), groups["usa"].keys())
        self.assertEqual(groups["jpn"].keys(), groups["eur"].keys())
        inventory = [(int(r["start"], 16), int(r["end"], 16), r["id"])
                     for r in table("functions/inventory")]
        self.assertEqual(len(inventory), 26246)
        owners = {}
        for name, site in groups["jpn"].items():
            hits = [key for first, last, key in inventory if first <= site <= last]
            self.assertEqual(len(hits), 1, name)
            owners[name] = hits[0]
        contracts = [r for r in rows(KB / "research/native/contracts.tsv") if r["hook_names"]]
        self.assertEqual({name: r["native_id"] for r in contracts for name in r["hook_names"].split(";")},
                         owners)
        intervals = set(owners.values())
        roles = {r["id"] for r in rows(KB / "functions/names.tsv")}
        grades = {r["id"]: r["grade"] for r in table("regional/cross-reference")}
        blocks = {r["native_id"] for r in contracts if r["scope"] == "local block"}
        self.assertEqual(intervals - roles, blocks)
        self.assertEqual({i for i in blocks if grades[i] == "B"}, {"J12-17191", "J12-17655"})
        self.assertEqual(Counter((i in roles, grades[i]) for i in intervals),
                         {(True, "A"): 16, (False, "A"): 5, (False, "B"): 2})
        report = document("phase3-migration.md")
        self.assertIn(f"{len(intervals & roles)} of the {len(intervals)} intervals have a confirmed entry role",
                      report)
        self.assertIn(f"{sum(grades[i] == 'A' for i in intervals)} have an A mapping", report)
        for key in blocks:
            self.assertIn(key, report)

    def test_field_intersection_and_missing_coordinates(self):
        fields = [r for r in table("fields/registry") if r["grade"] == "A" and r["category"] == "claim"]
        offsets = {r["id"] for r in fields if r["offset"]}
        widths = {r["id"] for r in fields if int(r["bytes"] or 0) > 0}
        self.assertEqual(len(fields), len(offsets | widths))
        self.assertEqual((len(offsets & widths), len(offsets - widths), len(widths - offsets)), (4584, 11, 11))
        self.assertEqual(sum(bool(r["readers"] or r["writers"]) for r in fields), 3685)
        summary = json.loads((KB / "fields/registry/summary.json").read_text(encoding="utf8"))
        self.assertEqual(summary["confirmed_sized"], len(offsets & widths))
        guide = (KB / "objects/README.md").read_text(encoding="utf8")
        structures = list(rows(KB / "objects/registry.tsv"))
        self.assertIn(f"{len(structures):,} named views", guide)
        self.assertIn(f"{sum(int(r['confirmed']) > 0 for r in structures):,} have a confirmed member", guide)
        self.assertIn(f"{len(offsets & widths):,} have both an exact offset and a measured width",
                      document("phase3-migration.md"))
        self.assertIn(f"{len(widths - offsets)} lack an exact offset and a different {len(offsets - widths)} lack a width",
                      document("phase3-gaps.md"))


if __name__ == "__main__":
    unittest.main()
