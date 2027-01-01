"""Rebuild human-readable research links, graph counts and coverage from the text sources."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys

import atlas as at
import database
import native_index as ni
import sheets
from native_index import ROOT, STRUCTURE, address, function_key, require

DEGREES = "id matched_out matched_in callees callers pending_out pending_in"
MAP = "native_id jpn usa eur authority"
HEADER = "id status preferred_name authority components systems records layouts evidence studies regional_entries review_only"
GRADES = "ABCUX"


def tsv(schema, data):
    rows = [schema.split()]
    for record in data:
        fields = [str(value) for value in record]
        require(len(fields) == len(rows[0]) and all(not (set(s) & set("\t\r\n")) for s in fields),
                f"Invalid derived row {fields[0]}")
        rows.append(fields)
    return "".join("\t".join(row) + "\n" for row in rows)


def join(values):
    return ";".join(sorted(set(values)))


def graph_totals(w):
    counts = {key: [0, 0, set(), set(), 0, 0] for key, *_ in w.native}
    totals = Counter()
    pending = {int(k, 16): int(v, 16) for k, v in w.decision_calls.items()}
    for _, source, pc, target_pc, target, relation, result, *_ in database.graph(w):
        totals["references"] += 1
        if relation not in ni.LINK:
            if relation == "branch_if":
                totals["conditional_" + result.replace(" ", "_")] += 1
            continue
        if result == "match":
            totals["matched_calls"] += 1
            if pc in pending:
                require(pending.pop(pc) == target_pc, f"Wrong AI reason helper at {address(pc)}")
                totals["ai_decision_calls"] += 1
            if source:
                counts[source][0] += 1
            if target:
                counts[target][1] += 1
            if source and target:
                counts[source][2].add(target)
                counts[target][3].add(source)
                totals["paired_calls"] += 1
        else:
            totals["pending_calls"] += 1
            if source:
                counts[source][4] += 1
            if target:
                counts[target][5] += 1
    output = [(key, n, m, len(out), len(incoming), p, q)
              for key, (n, m, out, incoming, p, q) in counts.items()]
    require(not pending, "AI reason site missing from verified calls")
    totals["pairs"] = sum(row[3] for row in output)
    require(totals["pairs"] == sum(row[4] for row in output)
            and totals["matched_calls"] == 197424 and totals["pending_calls"] == 203
            and totals["pairs"] == 99658, "Transfer review totals have changed")
    return output, dict(totals)


def entry_map(w):
    """A mapping requires an explicit, graded three-way identity at a Japanese start."""
    sites = defaultdict(dict)
    for k, region, pc, role, idx, position in sorted(w.sites):
        if w.items[k].kind not in {"function", "regional", "entry", "virtual"}:
            continue
        if w.items[k].grade != "A" or role not in {"function", "entry", "virtual"}:
            continue
        if region == "jpn" and position != "start":
            continue
        require(region not in sites[k] or sites[k][region] == pc, f"Ambiguous regional address {k}")
        sites[k][region] = pc
    identities, seen = defaultdict(set), {}
    for k, positions in sites.items():
        if set(positions) != set(at.REGIONS):
            continue
        locs = tuple(positions[region] for region in at.REGIONS)
        for region, pc in zip(at.REGIONS, locs):
            old = seen.setdefault((region, pc), locs)
            require(old == locs, f"Conflicting entry at {region} {address(pc)}")
        identities[locs].add(k)
    return {w.bounds.exact[places[0]]: [*(address(pc) for pc in places), join(keys)]
            for places, keys in sorted(identities.items())}


def reading_routes(w, mapping):
    """Keep direct links to scoped records. A neighbor is no guarantee of common ownership."""
    adjacent = defaultdict(set)
    for a, b, kind in w.edges:
        if kind in {"read", "write", "access", "member", "related layout", "field id", "object id",
                    "object root", "write site", "source", "evidence", "study", "field id or region",
                    "owned by", "valid while", "invalidated by"}:
            adjacent[a].add(b)
            adjacent[b].add(a)
    for idx, all_records in sorted(w.owners.items()):
        keys = w.samples.get(idx, set())
        related = keys | {n for key in keys for n in adjacent[key]}
        layout = {r for r in related if w.items[r].kind in {"fields", "field", "objects", "object"}}
        proof = {r for r in related if w.items[r].kind in {"source", "evidence"}}
        studies = {r for r in related if w.items[r].kind == "study"}
        components = join(v for k in keys for v in w.items[k].components)
        systems = join(v for k in keys for v in w.items[k].topics)
        yield (function_key(idx), w.status(idx), *w.names.get(idx, ("", "")), components,
               systems, join(keys), join(layout), join(proof), join(studies),
               mapping[idx][3] if idx in mapping else "", join(all_records - keys))


def grades(items):
    by_grade = Counter(v.grade for v in items)
    return {g: by_grade[g] for g in GRADES}


def subsets(w, findings):
    series = {}
    for key in at.SERIES:
        path = "research/" + key + "/"
        group = [v for v in findings if v.path.startswith(path)]
        sources = [v for v in w.items.values() if v.kind == "source" and v.path.startswith(path)]
        series[key] = dict(studies=sum(p.startswith(path) for p in w.pages),
                           sources=len(sources), findings=len(group), grades=grades(group),
                           fields=sum(v.kind == "field" for v in group),
                           objects=sum(v.kind == "object" for v in group))
    topics = {}
    for num, label in database.enumerate_titles():
        group = [v for v in findings if num in v.topics]
        topics[num] = dict(title=label, studies=sum(num in v.topics for v in w.pages.values()),
                           findings=len(group), grades=grades(group))
    return series, topics


def project_counts(w, connections):
    """Source projects overlap. A repository snapshot is not a separate upstream project."""
    keys = defaultdict(set)
    counts = defaultdict(Counter)
    for k, axis, val in database.tags(w):
        if axis == "project":
            keys[k].add(val)
            item = w.items[k]
            if item.kind in {"study", "report", "source"}:
                counts[val][item.kind] += 1
            if item.kind in at.ROLES:
                counts[val]["finding"] += 1
            if item.kind == "report" and item.values["form"] == "report":
                counts[val]["report_candidate"] += 1
    cross = Counter()
    for row in connections:
        a = keys[row["source"]] - {"checkout"}
        b = keys[row["target"]] - {"checkout"}
        if not a or not b:
            cross["insufficient"] += 1
        elif a.isdisjoint(b):
            cross["separate"] += 1
        elif len(a | b) > 1:
            cross["overlapping"] += 1
        else:
            cross["same"] += 1
    return dict(counts), dict(cross)


def card_comparison(w):
    """Apply the same identity checks to historical cards alone. This is a retrospective count."""
    owners, qualified, entries = set(), set(), set()
    for k, region, pc, role, idx, pos in w.sites:
        v = w.items[k]
        if v.kind != "functions" or region != "jpn" or idx is None or role == "review":
            continue
        owners.add(idx)
        if v.grade in {"A", "B"}:
            qualified.add(idx)
        if v.grade == "A" and role in {"entry", "function", "virtual"} and pos == "start":
            entries.add(idx)
    named = entries & w.names.keys()
    return {"card_owners": len(owners), "entry_level_a": len(entries),
            "named_with_current_review": len(named), "partial": len(qualified - named),
            "without_a_or_b": len(w.native) - len(qualified),
            "fields": grades(v for v in w.items.values() if v.kind == "fields"),
            "function_cards": grades(v for v in w.items.values() if v.kind == "functions"),
            "objects": grades(v for v in w.items.values() if v.kind == "objects")}


def coverage(w, mapping, totals):
    items = list(w.items.values())
    counts = Counter(v.kind for v in items)
    # Regional index records can share a kind with a study finding. Count each study row once.
    claims = [r for r in items if r.kind in at.ROLES and r.path in w.pages]
    series, topics = subsets(w, claims)
    fields = {v.key: v for v in items if v.kind in {"field", "fields"}}
    confirmed = {k for k, v in fields.items() if v.grade == "A"}
    with_offset = {k for k, obj, off, *_ in w.fields if k in confirmed and off is not None}
    by_role = Counter((role, placement) for _, reg, _, role, _, placement in w.sites if reg == "jpn")
    access = Counter(rel for src, _, rel in w.edges if src in fields)
    regions = [v for v in items if v.kind == "offset_map"]
    sources = {v.key for v in items if v.kind == "source"}
    reports = {v.key for v in items if v.kind == "report"}
    dependencies = Counter((a, b) for a, b, t in w.edges if t == "same document")
    touched = {b for a, b in dependencies if a in sources and b in reports}
    connections = [v.values for v in items if v.kind == "connection"]
    projects, cross = project_counts(w, connections)
    statuses = Counter(w.status(i) for i in range(1, len(w.native)+1))
    return {
        "native": {"total": len(w.native), "status": dict(statuses), "with_placements": len(w.owners),
                   "with_nonreview_placements": len(w.samples),
                   "structural_tags": sum(len(at.many(v[ni.FHEAD.index("structural_tags")])) for v in w.native),
                   "jpn_placements": {role + "/" + pos: n for (role, pos), n in by_role.items()}},
        "graph": totals,
        "registry": {"records": len(items), "links": len(w.edges), "kinds": dict(counts),
                     "placements": len(w.sites), "layout_expressions": len(w.fields),
                     "connections": len(connections), "project_evidence": cross,
                     "connections_across_series": sum(w.items[x["source"]].path.split("/")[:2] !=
                                                      w.items[x["target"]].path.split("/")[:2] for x in connections),
                     "object_links": sum(w.items[a].kind == w.items[b].kind == "group" for a, b, _ in w.edges),
                     "correction_links": counts["former"]},
        "regional": {"entries": len(mapping), "entry_sources": sum(len(at.many(m[3])) for m in mapping.values()),
                     "offset_rows": len(regions), "three_offset_values": sum(v.values["usa"] != "U" and
                                        v.values["eur"] != "U" for v in regions)},
        "sources": {"cataloged_documents": len(reports), "cited_documents": len(touched),
                    "catalog_types": dict(Counter(w.items[k].values["form"] for k in reports)),
                    "source_ids": len(sources), "source_hashes": len(w.sources)},
        "findings": {"studies": len(w.pages), "total": len(claims), "grades": grades(claims),
                     "methods": dict(Counter(m for v in claims for m in v.methods))},
        "card_comparison": card_comparison(w),
        "prior_evidence": grades(r for r in items if r.kind == "evidence"),
        "layouts": {"extents": dict(Counter(r.values["domain"] for r in items if r.kind == "extent")),
                    "field_claims": len(fields), "field_grades": grades(fields.values()),
                    "grade_a_with_exact_offset": len(with_offset),
                    "object_grades": grades(r for r in items if r.kind in {"objects", "object"}),
                    "field_associations": {t: access[t] for t in ("read", "write", "access", "member")}},
        "tables": {"presentation": dict(Counter(v.values["form"] for v in items if v.kind == "dataset")),
                   "rows": w.table_counts, "fact_grades": grades(v for v in items if v.kind == "fact")},
        "series": series, "systems": topics, "projects": projects,
    }


def generate(w):
    calls, counts = graph_totals(w)
    mapping = entry_map(w)
    for start in range(0, len(calls), 13500):
        section = calls[start:start+13500]
        yield f"functions/calls/{start+1:05d}-{start+len(section):05d}.tsv", tsv(DEGREES, section)
    yield "regional/entries.tsv", tsv(MAP, ((function_key(i), *rest) for i, rest in mapping.items()))
    yield "functions/research.tsv", tsv(HEADER, reading_routes(w, mapping))
    yield "validation/coverage.json", json.dumps(coverage(w, mapping, counts), indent=2, sort_keys=True) + "\n"


def check(w):
    wanted = set()
    for path, text in generate(w):
        file = ROOT / path
        if file.parent == STRUCTURE / "calls":
            wanted.add(file)
        require(file.read_text(encoding="utf8") == text, f"Rebuild {path} from the current catalog")
    require(wanted == set((STRUCTURE / "calls").glob("*.tsv")), "Unexpected call-count shards")


def degree_records():
    for file in sorted((STRUCTURE / "calls").glob("*.tsv")):
        for row in at.strict(file, DEGREES):
            key = row.pop("id")
            yield key, {k: int(v) for k, v in row.items()}


def main():
    sys.path.insert(0, str(ROOT))
    import query

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write to a new directory outside this checkout")
    args = parser.parse_args()
    w = sheets.load(query.load_catalog())
    if args.output is None:
        check(w)
        print("PASS. Research, mappings, coverage and call totals agree with the catalog.")
        return
    destination = args.output.resolve()
    require(not destination.is_relative_to(ROOT.parent), "Choose a new directory outside the checkout")
    destination.mkdir(exist_ok=False)
    for rel, data in generate(w):
        path = destination / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        require(len(data.encode()) < 1024 * 1024, f"Split {rel} before committing")
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
        print(rel)


if __name__ == "__main__":
    main()
