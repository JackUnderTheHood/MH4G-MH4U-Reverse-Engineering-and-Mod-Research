"""Synthetic checks for the v1 source map and its optional supplementary volumes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import import_book
from trace import query


class SourceCatalogTests(unittest.TestCase):
    def setUp(self):
        result = TemporaryDirectory()
        self.addCleanup(result.cleanup)
        self.directory = Path(result.name)
        self.index = self.directory / "imports.json"
        self.part = self.directory / "imports-example.json"
        self.row = [["knowledge-base", "stock", "study/AB001", "a" * 64, "kb-studies"]]
        self.main = dict(format=1, reference_columns=import_book.COLUMNS, files={"old.md": self.row})
        self.update()

    def update(self):
        self.index.write_text(json.dumps(self.main), encoding="utf8")

    def extend(self, path="new.md"):
        data = json.dumps(dict(format=1, files={path:self.row})).encode()
        self.part.write_bytes(data)
        self.main["parts"] = [dict(file=self.part.name, sha256=sha256(data).hexdigest(),
                                   destinations=1, references=1)]
        self.update()

    def test_legacy_and_trace(self):
        self.assertEqual(import_book.read_book(self.directory), self.main)
        self.extend()
        merged = import_book.read_book(self.directory)
        for key in ["old.md", "new.md"]:
            report = query(key, merged, {"kb-studies":{"records":["research.md"]}}, {key:"b" * 64})
            self.assertEqual(report["origins"][0]["source_sha256"], "a" * 64)

    def test_reject_overlapping_or_unknown_parts(self):
        self.extend("old.md")
        with self.assertRaisesRegex(ValueError, "Repeated"):
            import_book.read_book(self.directory)
        self.extend()
        self.main["parts"].clear()
        self.update()
        with self.assertRaisesRegex(ValueError, "Unregistered"):
            import_book.read_book(self.directory)
        self.extend()
        self.main["parts"] *= 2
        self.update()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            import_book.read_book(self.directory)

    def test_reject_malformed_part(self):
        for key, value in (("file", "../elsewhere.json"), ("file", "imports-WRONG.json"),
                           ("destinations", 2), ("references", 0), ("sha256", "0" * 64)):
            self.extend()
            self.main["parts"][0][key] = value
            self.update()
            with self.assertRaises(ValueError):
                import_book.read_book(self.directory)
        self.extend()
        self.part.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            import_book.read_book(self.directory)

    def test_reject_duplicate_keys(self):
        self.index.write_text('{"files": {}, "files": {}}', encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            import_book.read_book(self.directory)
