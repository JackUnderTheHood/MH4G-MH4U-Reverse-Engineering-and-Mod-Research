"""Query and validate the public catalog or build a separate SQLite cache."""

import argparse
from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sqlite3
import sys


ROOT = Path(__file__).resolve().parent
GRADES = frozenset("ABCUX")
SCHEMAS = {
    "topics": "id topic grade label page evidence_ids",
    "functions": "id topic grade label grade_scope source_card evidence_ids",
    "objects": "id topic grade label grade_scope source_card evidence_ids",
    "moves": "id topic grade label mode mv_grade mapping_scope evidence_ids",
    "events": "id topic grade label producer_move_ids mapping_scope evidence_ids",
    "fields": "id topic grade label object_id location width storage scope evidence_ids",
    "regional": "id topic grade target_id jpn_v12_alias usa_v11_alias eur_v11_alias evidence_ids",
    "evidence": "id topic grade label date region build_scope evidence_class source_project source_locator related_ids index_origin",
}
PREFIXES = {
    "topics": "kb.topic.",
    "functions": "mh4.fn.",
    "objects": "mh4.obj.",
    "moves": "mh4.move.",
    "events": "mh4.de.",
    "fields": "mh4.field.",
    "regional": "map.",
    "evidence": "EV",
}
SNAPSHOT_COUNTS = {
    "topics": 8,
    "functions": 159,
    "objects": 27,
    "moves": 14,
    "events": 9,
    "fields": 159,
    "regional": 13,
    "evidence": 311,
}
LEGACY_EVIDENCE_GRADES = {"A": 99, "B": 186, "C": 5, "U": 18, "X": 1}
SUPPLEMENTAL_EVIDENCE_IDS = {
    "EV-KB-MAI-SELECTOR-CALLER-938DC4-20261024",
    "EV-KB-MAI-SELECTOR-CALLEE-PRESERVATION-938DC4-20261024",
}
IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]+")
EVIDENCE_ID = re.compile(r"\bEV(?:[0-9]+)?-[A-Z0-9][A-Z0-9-]+\b")
REGIONAL_ALIAS = re.compile(r"0x[0-9A-Fa-f]{8}")


def load_catalog(root=ROOT):
    """Load only the named public TSV tables, failing on malformed rows."""
    tables = {}
    for kind, schema in SCHEMAS.items():
        path = root / "indexes" / (kind + ".tsv")
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if reader.fieldnames != schema.split():
                raise ValueError(f"{path.name}: invalid header")
            rows = []
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"{path.name}:{reader.line_num}: invalid column count")
                rows.append(row)
            tables[kind] = rows
    return tables


def split_refs(value):
    return value.split(";") if value else []


def portable_locator(value):
    """Recognize relative archive locators and reject local or upward paths."""
    if not value or "\\" in value or PureWindowsPath(value).drive:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def validate(tables, root=None, *, snapshot=False):
    """Return all consistency errors without mutating the loaded records."""
    errors = []
    ids_by_kind = {}
    global_ids = set()
    for kind, schema in SCHEMAS.items():
        if kind not in tables:
            errors.append(f"missing table: {kind}")
            continue
        rows = tables[kind]
        if snapshot and len(rows) != SNAPSHOT_COUNTS[kind]:
            errors.append(f"{kind}: expected {SNAPSHOT_COUNTS[kind]} rows, found {len(rows)}")
        ids_by_kind[kind] = set()
        for row in rows:
            expected = set(schema.split())
            if set(row) != expected:
                errors.append(f"{kind}: invalid row schema")
                continue
            stable_id = row["id"]
            if not IDENTIFIER.fullmatch(stable_id) or not stable_id.startswith(PREFIXES[kind]):
                errors.append(f"{kind}: invalid ID {stable_id!r}")
            if kind == "evidence" and not EVIDENCE_ID.fullmatch(stable_id):
                errors.append(f"{kind}: invalid evidence ID {stable_id!r}")
            if stable_id in global_ids:
                errors.append(f"duplicate ID: {stable_id}")
            global_ids.add(stable_id)
            ids_by_kind[kind].add(stable_id)
            if row["grade"] not in GRADES:
                errors.append(f"{stable_id}: invalid grade {row['grade']!r}")
            if kind != "regional" and not row["label"]:
                errors.append(f"{stable_id}: missing descriptive label")
            for locator_key in ("page", "source_locator", "source_card"):
                if locator_key in row and not portable_locator(row[locator_key]):
                    errors.append(f"{stable_id}: invalid archive locator")
        for row in rows:
            if set(row) != set(schema.split()):
                continue
            refs = split_refs(row.get("evidence_ids", ""))
            if kind != "evidence" and not refs:
                errors.append(f"{row['id']}: no evidence references")
            if len(refs) != len(set(refs)):
                errors.append(f"{row['id']}: duplicate evidence references")

    if ids_by_kind.keys() != SCHEMAS.keys():
        return errors

    topic_ids = ids_by_kind["topics"]
    evidence_ids = ids_by_kind["evidence"]
    canonical_ids = set().union(
        *(ids_by_kind[kind] for kind in ("functions", "objects", "fields", "moves", "events"))
    )
    for kind, rows in tables.items():
        if kind not in SCHEMAS:
            errors.append(f"unknown table: {kind}")
            continue
        for row in rows:
            if set(row) != set(SCHEMAS[kind].split()):
                continue
            stable_id = row["id"]
            topics = split_refs(row["topic"])
            if not topics or any("kb.topic." + topic not in topic_ids for topic in topics):
                errors.append(f"{stable_id}: unknown topic")
            if kind == "topics" and stable_id != "kb.topic." + row["topic"]:
                errors.append(f"{stable_id}: topic ID and slug differ")
            for reference in split_refs(row.get("evidence_ids", "")):
                if reference not in evidence_ids:
                    errors.append(f"{stable_id}: unknown evidence {reference}")
            if kind == "fields" and row["object_id"] not in ids_by_kind["objects"]:
                errors.append(f"{stable_id}: unknown object {row['object_id']}")
            if kind == "moves" and row["mv_grade"] not in GRADES:
                errors.append(f"{stable_id}: invalid motion-value grade")
            if kind == "events":
                for move_id in split_refs(row["producer_move_ids"]):
                    if move_id not in ids_by_kind["moves"]:
                        errors.append(f"{stable_id}: unknown move {move_id}")
            if kind == "regional":
                target_ids = ids_by_kind["functions"] | ids_by_kind["fields"]
                if row["target_id"] not in target_ids:
                    errors.append(f"{stable_id}: unknown mapping target {row['target_id']}")
                for name in ("jpn_v12_alias", "usa_v11_alias", "eur_v11_alias"):
                    if not REGIONAL_ALIAS.fullmatch(row[name]):
                        errors.append(f"{stable_id}: invalid regional alias")
            if kind == "evidence":
                if row["index_origin"] not in ("legacy", "supplemental"):
                    errors.append(f"{stable_id}: invalid evidence origin")
                try:
                    date.fromisoformat(row["date"])
                except ValueError:
                    errors.append(f"{stable_id}: invalid evidence date")
                for reference in split_refs(row["related_ids"]):
                    if reference not in canonical_ids:
                        errors.append(f"{stable_id}: unknown related ID {reference}")
            if kind == "topics" and root is not None and portable_locator(row["page"]):
                page = root / row["page"]
                if not page.is_file():
                    errors.append(f"{stable_id}: missing topic page {row['page']}")
                else:
                    for evidence_id in set(EVIDENCE_ID.findall(page.read_text(encoding="utf-8"))):
                        if evidence_id not in evidence_ids:
                            errors.append(f"{stable_id}: page references unknown evidence {evidence_id}")

    if snapshot:
        legacy_grades = Counter(
            row.get("grade")
            for row in tables["evidence"]
            if row.get("index_origin") == "legacy"
        )
        if legacy_grades != LEGACY_EVIDENCE_GRADES:
            errors.append("legacy evidence grading totals differ from the documented snapshot")
        supplemental = {
            row.get("id")
            for row in tables["evidence"]
            if row.get("index_origin") == "supplemental" and row.get("grade") == "A"
        }
        if supplemental != SUPPLEMENTAL_EVIDENCE_IDS:
            errors.append("supplemental evidence identities differ from the documented snapshot")
        if any(row.get("grade") != "A" for row in tables["regional"]):
            errors.append("regional snapshot contains an unexpected mapping grade")
    return errors


def query(tables, *, kind=None, topic=None, grade=None, stable_id=None, evidence=None, text=None):
    """Filter by exact structured attributes and case-insensitive words."""
    matches = []
    terms = text.casefold().split() if text else []
    for row_kind, rows in tables.items():
        if kind and kind != row_kind:
            continue
        for row in rows:
            if topic and topic not in split_refs(row["topic"]):
                continue
            if grade and row["grade"] != grade:
                continue
            if stable_id and row["id"] != stable_id:
                continue
            if evidence and evidence != row["id"] and evidence not in split_refs(row.get("evidence_ids", "")):
                continue
            searchable = " ".join(row.values()).casefold()
            if terms and not all(term in searchable for term in terms):
                continue
            matches.append({"kind": row_kind, **row})
    return matches


def validate_integrated(catalog):
    """Validate the public sources and build the full graph in memory."""
    from contextlib import closing
    import database
    import derive
    import function_table
    import native_index
    import review_transfers
    import research_origins
    import sheets
    import verify_ports

    native_index.check()
    review_transfers.check()
    verify_ports.check()
    world = sheets.load(catalog)
    derive.check(world)
    import structure_index
    import resource_evidence
    structure_index.check(world)
    resource_evidence.check()
    research_origins.check(world)
    comparison = function_table.check()
    with closing(sqlite3.connect(":memory:")) as db:
        database.fill(db, world, full=True)
        totals = database.verify(db)
        totals["semantic"] = dict(db.execute("SELECT status,count(*) FROM native GROUP BY status"))
        totals["studies"] = len(world.pages)
        totals["documents"] = len(world.archive_hashes)
        totals["regional_grades"] = comparison["grades"]
    return totals


def main(argv=None):
    from contextlib import closing

    sys.path.insert(0, str(ROOT / "tools"))
    import browse
    import database
    import function_table
    import sheets
    import route_select

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the original tables and integrated catalog")
    parser.add_argument("--kind", choices=SCHEMAS, help="one original table")
    parser.add_argument("--topic", help="original topic slug or integrated system number")
    parser.add_argument("--grade", choices=sorted(GRADES))
    parser.add_argument("--id", dest="stable_id", help="exact record ID, J12 number or original function alias")
    parser.add_argument("--evidence", help="evidence ID or ID reference")
    parser.add_argument("--text", help="case-insensitive original catalog search")
    parser.add_argument("--json", action="store_true", help="emit structured JSON")
    browse.arguments(parser)
    args = parser.parse_args(argv)
    try:
        if route_select.enabled(args) and (args.cross_reference or args.check or args.build_db):
            parser.error('Use development routes separately from --check, --build-db and --cross-reference')
        if args.cross_reference and (args.check or args.build_db):
            parser.error("Use --cross-reference separately from --check and --build-db")
        tables = load_catalog()
        if args.check or args.build_db:
            if args.check and args.build_db or args.db:
                parser.error("Use --check, --build-db or --db separately")
            errors = validate(tables, ROOT, snapshot=True)
            if errors:
                for error in errors:
                    print(error, file=sys.stderr)
                return 1
            summary = {kind: len(rows) for kind, rows in tables.items()}
            if args.check:
                info = validate_integrated(tables)
            else:
                info = database.build(args.build_db, sheets.load(tables))
            if args.json:
                print(json.dumps({"status": "PASS", "counts": summary, "integrated": info}, indent=2))
            else:
                print("PASS " + " ".join(f"{k}={n}" for k, n in summary.items()))
                print("  ".join(f"{k}={n}" for k, n in info.items()))
            return 0
        if browse.integrated(args):
            world = None if args.db or args.cross_reference else sheets.load(tables)
            with closing(database.open_cache(args.db) if args.db else sqlite3.connect(":memory:")) as db:
                if args.cross_reference and not args.db:
                    db.row_factory = sqlite3.Row
                    function_table.install(db)
                elif world is not None:
                    database.fill(db, world)
                result = browse.run(db, args, world)
                if args.json:
                    print(json.dumps(result, ensure_ascii=True, indent=2))
                else:
                    browse.display(result)
            return 0
        results = query(tables, kind=args.kind, topic=args.topic, grade=args.grade,
                        stable_id=args.stable_id, evidence=args.evidence, text=args.text)
        if args.json:
            print(json.dumps(results, ensure_ascii=True, indent=2))
        else:
            for row in results:
                print(f"{row['kind']} [{row['grade']}] {row['id']} — {row.get('label', row.get('target_id', ''))}")
                refs = row.get("evidence_ids")
                if refs:
                    print(f"  Evidence  {refs}")
            print(f"{len(results)} result(s)")
        return 0
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        print(f"Catalog read failed. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
