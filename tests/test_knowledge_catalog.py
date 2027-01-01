"""Synthetic and public-snapshot tests for the standalone knowledge catalog."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
QUERY_PATH = ROOT / "knowledge-base" / "query.py"
SPEC = importlib.util.spec_from_file_location("knowledge_query", QUERY_PATH)
query_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(query_module)


def sample_row(kind, **values):
    row = dict.fromkeys(query_module.SCHEMAS[kind].split(), "")
    row.update(topic="fixture", grade="U")
    if "label" in row:
        row["label"] = "Synthetic catalog item"
    if "evidence_ids" in row:
        row["evidence_ids"] = "EV-TEST-A"
    row.update(values)
    return row


def sample_tables():
    """Create an intentionally artificial catalog with complete references."""
    return {
        "topics": [
            sample_row("topics", id="kb.topic.fixture", page="topics/fixture.md"),
        ],
        "functions": [
            sample_row("functions", id="mh4.fn.fixture.test", grade="B", grade_scope="Synthetic bounded claim",
                       source_card="functions/test.md"),
        ],
        "objects": [
            sample_row("objects", id="mh4.obj.fixture.test", grade_scope="Unknown",
                       source_card="objects/test.md"),
        ],
        "moves": [
            sample_row("moves", id="mh4.move.fixture.test", mv_grade="U"),
        ],
        "events": [
            sample_row("events", id="mh4.de.fixture.test",
                       producer_move_ids="mh4.move.fixture.test"),
        ],
        "fields": [
            sample_row("fields", id="mh4.field.fixture.test", object_id="mh4.obj.fixture.test"),
        ],
        "regional": [
            sample_row("regional", id="map.fixture.test", target_id="mh4.field.fixture.test",
                       jpn_v12_alias="0x00000001", usa_v11_alias="0x00000002",
                       eur_v11_alias="0x00000003", grade="A"),
        ],
        "evidence": [
            sample_row("evidence", id="EV-TEST-A", grade="A", date="2026-01-01",
                       region="JPN", index_origin="legacy", build_scope="Synthetic",
                       evidence_class="offline/static", source_project="src.fixture",
                       source_locator="sample.md", related_ids="mh4.fn.fixture.test"),
            sample_row("evidence", id="EV123-TEST-USER", grade="U", date="2026-01-02",
                       region="JPN", index_origin="legacy", build_scope="Synthetic",
                       evidence_class="runtime/observation", source_project="src.fixture",
                       source_locator="sample2.md", related_ids="mh4.obj.fixture.test"),
        ],
    }


class KnowledgeCatalogTests(unittest.TestCase):
    def test_synthetic_catalog(self):
        tables = sample_tables()
        self.assertEqual(query_module.validate(tables), [])
        self.assertEqual(
            [row["id"] for row in query_module.query(tables, kind="functions", grade="B")],
            ["mh4.fn.fixture.test"],
        )
        self.assertEqual(
            [row["id"] for row in query_module.query(tables, kind="evidence", text="sYnThEtIc offline")],
            ["EV-TEST-A"],
        )
        self.assertEqual(len(query_module.query(tables, evidence="EV-TEST-A")), 8)
        self.assertEqual(query_module.query(tables, evidence="EV-TEST"), [])

    def test_synthetic_rejects_broken_references(self):
        tables = sample_tables()
        tables["fields"][0]["object_id"] = "mh4.obj.fixture.missing"
        tables["regional"][0]["target_id"] = "mh4.fn.fixture.missing"
        tables["moves"][0]["mv_grade"] = "wrong"
        tables["events"][0]["producer_move_ids"] = "mh4.move.fixture.missing"
        tables["functions"][0]["evidence_ids"] = "EV-TEST-MISSING"
        tables["evidence"][1]["related_ids"] = "mh4.fn.fixture.missing"
        errors = query_module.validate(tables)
        for expected in ("unknown object", "unknown mapping target", "invalid motion-value grade",
                         "unknown move", "unknown evidence", "unknown related ID"):
            self.assertTrue(any(expected in error for error in errors), errors)

    def test_synthetic_rejects_collisions_and_bad_locators(self):
        tables = sample_tables()
        tables["functions"].append(deepcopy(tables["functions"][0]))
        tables["functions"][0]["source_card"] = Path(__file__).resolve().as_posix()
        tables["functions"][1]["evidence_ids"] = "EV-TEST-A;EV-TEST-A"
        tables["objects"][0]["grade"] = "Z"
        tables["evidence"][0]["source_locator"] = "../outside.md"
        tables["evidence"][1]["topic"] = "unregistered"
        errors = query_module.validate(tables)
        for expected in ("duplicate ID", "invalid archive locator", "duplicate evidence references",
                         "invalid grade", "unknown topic"):
            self.assertTrue(any(expected in error for error in errors), errors)

    def test_public_snapshot(self):
        tables = query_module.load_catalog()
        self.assertEqual(query_module.validate(tables, query_module.ROOT, snapshot=True), [])
        self.assertEqual(
            {row["id"] for row in query_module.query(tables, kind="evidence", text="preservation")
             if row["index_origin"] == "supplemental"},
            {"EV-KB-MAI-SELECTOR-CALLEE-PRESERVATION-938DC4-20261024"},
        )

    def test_cli_from_a_different_working_directory(self):
        with tempfile.TemporaryDirectory() as outside:
            result = subprocess.run(
                [sys.executable, "-B", str(QUERY_PATH), "--check", "--json"],
                cwd=outside, capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(result.stdout)["status"], "PASS")
            result = subprocess.run(
                [sys.executable, "-B", str(QUERY_PATH), "--kind", "regional",
                 "--id", "map.presentation.timer_storage", "--json"],
                cwd=outside, capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(result.stdout)[0]["target_id"], "mh4.field.presentation.timer")


if __name__ == "__main__":
    unittest.main()
