"""Exercise the desktop fixture boundary without any game resources."""
from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("desktop_regression", ROOT / "terrain/editor/tools/regression.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class DesktopFixtures(unittest.TestCase):
    def test_fixture_receipts_match_imports(self):
        pins = runner.inventory()
        rows = json.loads((ROOT / "catalog/imports.json").read_text(encoding="utf-8"))
        imports = rows["files"]["terrain/editor/tests/exports.json"]
        self.assertEqual(sorted(pins.values()), sorted(row[3] for row in imports))
        self.assertEqual([51, 2, 1], [sum(name.endswith(ext) for name in pins)
                                     for ext in (".zip", ".mhset", ".terrain")])

    def test_separate_fresh_output_and_verified_copy(self):
        with TemporaryDirectory() as path:
            root = Path(path).resolve()
            source = root / "source"
            source.mkdir()
            original = source / "one.mhset"
            original.write_bytes(b"example")
            work = root / "test"
            with patch.object(runner, "inventory", return_value={original.name: runner.sha(original)}):
                with self.assertRaises(ValueError):
                    runner.stage(source, source / "test")
                with redirect_stdout(io.StringIO()):
                    runner.stage(source, work)
                with self.assertRaises(ValueError):
                    runner.stage(source, work)
                copied = work / "exports" / original.name
                self.assertEqual(copied.read_bytes(), b"example")
                copied.write_bytes(b"edited copy")
                self.assertEqual(original.read_bytes(), b"example")

    def test_changed_or_missing_file_stops_before_copy(self):
        with TemporaryDirectory() as path:
            root = Path(path).resolve()
            source = root / "source"
            source.mkdir()
            work = root / "test"
            with patch.object(runner, "inventory", return_value={"old.terrain": sha256(b"previous").hexdigest()}):
                for present in (False, True):
                    if present:
                        (source / "old.terrain").write_bytes(b"new")
                    with self.assertRaisesRegex(ValueError, "Missing or changed"):
                        runner.stage(source, work)
                    self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
