"""Check exact release notes without a title, a private package or a compiler."""
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "terrain/flattened-terrain/author.py"
spec = importlib.util.spec_from_file_location("terrain_author", SOURCE)
author = importlib.util.module_from_spec(spec)
spec.loader.exec_module(author)


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.args = SimpleNamespace(work=root, revision="sample", readme=None)
        (root / author.MARKER).touch()
        self.export = root / "exports/sample"
        self.export.mkdir(parents=True)
        self.source = root / "notes.md"
        self.source.write_bytes(b"Original notes.\r\n")
        self.recipe = root / "recipes/sample"
        self.recipe.mkdir(parents=True)
        self.public = self.recipe / "README.md"
        self.public.write_bytes(b"Public notes.\n")
        pins = self.recipe / "inventory.sha256"
        lines = []
        for name, data in [("README.md", self.source.read_bytes()), ("mapping.json", b"{}")]:
            lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        pins.write_bytes("".join(lines).encode("ascii"))
        self.checksum = author.digest(pins)
        chain = {"sample": {"historical_folder": "sample", "original_inventory_sha256": self.checksum}}
        self.enterContext(patch.object(author, "RECIPES", self.recipe.parent))
        self.enterContext(patch.object(author, "CHAIN", chain))
        (self.export / "mapping.json").write_bytes(b"{}")

    def test_original_private_notes_are_verified_and_can_be_rechecked(self):
        self.args.readme = self.source
        author.seal(self.args)
        self.assertEqual((self.export / "README.md").read_bytes(), self.source.read_bytes())
        self.assertEqual(author.digest(self.export / "SHA256SUMS.txt"), self.checksum)
        self.args.readme = None
        author.seal(self.args)

    def test_embedded_template_still_works(self):
        (self.recipe / "README.historical.md.in").write_bytes(self.source.read_bytes())
        author.seal(self.args)
        self.assertEqual((self.export / "README.md").read_bytes(), self.source.read_bytes())

    def test_missing_or_public_notes_cannot_seal_the_export(self):
        with self.assertRaisesRegex(ValueError, "--readme"):
            author.seal(self.args)
        self.args.readme = self.public
        with self.assertRaisesRegex(ValueError, "original inventory"):
            author.seal(self.args)
        self.assertFalse((self.export / "SHA256SUMS.txt").exists())
        self.assertFalse((self.export / "README.md").exists())

    def test_exact_notes_cannot_hide_changed_files(self):
        self.args.readme = self.source
        (self.export / "mapping.json").write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "mapping.json"):
            author.seal(self.args)
        self.assertFalse((self.export / "SHA256SUMS.txt").exists())
        self.assertFalse((self.export / "README.md").exists())

    def test_existing_different_notes_are_never_replaced(self):
        path = self.export / "README.md"
        path.write_bytes(b"Original notes.\n")
        self.args.readme = self.source
        with self.assertRaisesRegex(ValueError, "README.md"):
            author.seal(self.args)
        self.assertEqual(path.read_bytes(), b"Original notes.\n")
        self.assertFalse((self.export / "SHA256SUMS.txt").exists())
