"""Regression tests for the candidate audit and the gated local map collector."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "qol/tools")]
import check
import route_maps


class CandidateAudit(unittest.TestCase):
    def test_viewer_sources_are_exact_paths(self):
        for ext in ("js", "css"):
            path = "knowledge-base/tools/explorer." + ext
            self.assertEqual(check.canonical(path), path)
            for invalid in ("docs/explorer." + ext, path.upper(), "knowledge-base/tools/extra." + ext):
                with self.assertRaises(ValueError):
                    check.canonical(invalid)

    def test_rejecting_hidden_data(self):
        for bad in ("folder/extra.bin", ".env", "docs/../../secrets.md", "secret\\test.md",
                    ".git/config", "/external/file.py", "data/picture.jpg"):
            with self.assertRaises(ValueError):
                check.canonical(bad)
        for data in (bytes([0]), b"3GX$" + bytes(26), b"PK" + bytes([3, 4]),
                     (Path(__file__).resolve().as_posix() if sys.platform == "win32" else
                      "/" + "home/fixture/test").encode(),
                     ("https" + "://example.invalid/archive").encode(),
                     b"ghp_" + b"x" * 30, b"A" * 220):
            with self.assertRaises(ValueError):
                check.review("guide.md", data)

    def test_duplicate_metadata_and_internal_links(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            check.review("data.json", b'{"version": 1, "version": 2}')
        paths = {"guide.md", "docs/index.md"}
        self.assertEqual(check.links("docs/index.md", "[go](../guide.md)", paths, set()), 1)
        for url in ("../missing.md", "../../guide.md", "../../outside", "../Guide.md", "%2Fmissing"):
            with self.assertRaises(ValueError):
                check.links("docs/index.md", "[go](" + url + ")", paths, set())

    def test_map_backgrounds_across_profiles(self):
        book = check.read_json(ROOT / "catalog/kits.json")["kits"]
        west = [route_maps.expected(r, book) for r in route_maps.REGIONS]
        self.assertEqual(len(west[0]), 30)
        self.assertEqual(west[0], west[1])
        bad = copy.deepcopy(book)
        row = next(v for v in bad["feedback7-usa-luma"]["members"] if v[0].endswith("_map.arc"))
        row[1] = "0" * 64
        with self.assertRaisesRegex(ValueError, "diverged"):
            route_maps.expected("usa", bad)


if __name__ == "__main__":
    unittest.main()
