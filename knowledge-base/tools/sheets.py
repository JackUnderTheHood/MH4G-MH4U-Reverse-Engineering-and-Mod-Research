"""Read table projections, document receipts, named roles and editorial links."""
from collections import Counter, defaultdict
from pathlib import Path
import re

import atlas as at
import table_links
import verify_queue
from atlas import ROOT, many, local, require, strict, hints, HEX, HASH, function_key

SECTIONS = {"ai": ("10", "10"), "combat": ("01 02 03 04 09", "05 06"),
            "identity": ("10", "02 24"), "render": ("09 10", "15 18"), "damage": ("09", "06 18")}
# Each column here has a known address domain. Do not search arbitrary numbers for likely pointers.
SITES = {
    "ai/functions": {"address": "review"},
    "ai/function-contracts": {"entry": "entry"},
    "ai/decisions": {"entry": "entry"},
    "ai/decision-helpers": {"entry": "entry"},
    "ai/decision-exits": {"exit_site": "block"},
    "ai/families": {"vtable": "data", "constructor": "entry"},
    "ai/species": {"vtable": "data", "constructor": "entry", "action_executor_slot_b0": "virtual",
                   "action_notify_slot_bc": "virtual", "update_slot_c0": "virtual",
                   "query_slot_cc": "virtual", "departure_slot_108": "virtual"},
    "ai/hp-paths": {"call_site": "block", "callee": "entry", "local_merge_or_postdominator": "block"},
    "ai/collectors": {"site": "block"}, "ai/r3-hooks": {"site": "hook"},
    "ai/opcodes": {"handler": "block"}, "ai/reactions": {"handler": "block"},
    "ai/lifecycle-transitions": {"site": "block"},
    "identity/function-family-triage": {"address": "review"},
    "identity/phase5a-canonical-identity-mapping": {"address": "review"},
    "identity/phase5a-identity-conflicts": {"queue_address": "review"},
    "render/hud-function-contracts": {"start_address": "entry"},
    "render/engine-function-map": {"start_address": "entry"},
    "render/engine-seed-nodes": {"seed_address": "block"},
}
TEXT_KEYS = ("claim meaning role suggested_role bounded_role known_role former_hypothesis "
             "effect phase disposition semantic_boundary corrected_role confirmed_fact review_note "
             "stable_id title scope stage entry_id source_label family_id document priority "
             "label name research_id").split()


def display(row):
    fields = [row[k] for k in TEXT_KEYS if row.get(k) and row[k] != "U"]
    key = next(v for k, v in row.items() if k != "source_line" and v)
    return key if not fields or fields[0] == key else key + " / " + fields[0][:150]


def tables(w):
    reg = "data-tables/registry.tsv"
    fact_paths, originals, ids = set(), set(), set()
    all_rows, grades = Counter(), Counter()
    data = defaultdict(list)
    ai = defaultdict(set)
    for key, obj, offset, *_ in w.fields:
        if obj == "mh4.obj.monster_ai_state" and key.startswith("mh4.field.") and offset is not None:
            ai[offset].add(key)
    references = []
    for r in strict(ROOT / reg, "id source_table section source_rows public_rows form files source_sha256 scope"):
        key = r["id"]
        section = r["section"]
        comps, topics = SECTIONS[section]
        require(r["source_table"] not in originals and HASH.fullmatch(r["source_sha256"]),
                f"Bad or duplicate table: {key}")
        originals.add(r["source_table"])
        label = r["source_table"].replace("_", " ")
        item = w.add(r, "dataset", label, reg, comps, topics + " 24")
        item.topics.update(hints(label))
        kind = r["form"]
        require(kind in {"facts", "source only", "aggregate", "review"}, f"Unknown table type: {kind}")
        require((kind == "source only") == (not r["files"]), f"Bad withheld file list {key}")
        total = 0
        for name in many(r["files"]):
            path = local("data-tables/" + name)
            require(name.startswith(section + "/") and name not in fact_paths, f"Bad projection {name}")
            fact_paths.add(name)
            stem = name[:-4]
            for row in strict(ROOT / path):
                total += 1
                cols = (k for k in row if k.endswith(("evidence_id", "evidence_ids")))
                cites = {x for col in cols for x in many(row[col])}
                for ref in cites:
                    require(ref in w.items and w.items[ref].kind == "evidence", f"Missing {name} evidence {ref}")
                if kind == "review":
                    require(row["edge_id"] not in ids and row["typed_as"] in
                            {"call", "conditional_branch", "unknown"}, "Duplicate or invalid transfer")
                    ids.add(row["edge_id"])
                    references.append(row)
                    continue
                serial = int(row["source_line"]) if kind == "facts" else total
                require(kind != "facts" or serial == total + 1, f"Broken source order {name}:{serial}")
                rowkey = f"{key}.{serial}"
                data[stem].append((rowkey, row))
                source_grade = row.get("semantic_confidence", row.get("confidence", ""))
                # Composite grades (such as B/U) remain in the original columns.
                grade = source_grade if source_grade in {"A", "B", "C", "U", "X"} else ""
                # Retain the historical confidence in the row. The active grade describes
                # whether the original premise survived a later feasibility check.
                if row.get("review_id") == "XF073":
                    grade = "X"
                rowitem = w.add(row, "fact", display(row), path, comps, topics, grade, rowkey)
                if row.get("review_id"):
                    w.link(rowkey, row["review_id"], "later review")
                rowitem.topics.update(hints(rowitem.title))
                if stem in {"ai/disproved", "ai/work-orders", "identity/phase5a-identity-conflicts"}:
                    rowitem.topics.add("25")
                w.link(rowkey, key, "from table")
                for ref in cites:
                    w.link(rowkey, ref, "evidence")
                for col in ("stable_id", "function_id", "object_root", "stable_function_id", "field_id", "object_id", "semantic_card",
                            "damage_event_id", "move_id", "field_id_or_region", "candidate_id",
                            "input_object", "output_object", "producer_move_ids"):
                    for ref in many(row.get(col, "")):
                        if ref in w.items:
                            w.link(rowkey, ref, col.replace("_", " "))
                for col, role in SITES.get(stem, {}).items():
                    split = r"/| then " if stem == "ai/lifecycle-transitions" else "/"
                    for literal in re.split(split, row[col]):
                        if not HEX.fullmatch(literal) or not int(literal, 16):
                            continue
                        index = table_links.table_site(w, stem, rowkey, row, literal, role)
                        if stem == "ai/functions":
                            require(index == int(row["source_function_id"]) and
                                    w.bounds.low[index-1] == int(literal, 16), f"Bad AI extent {literal}")
                if stem in ("ai/lifecycle-writers", "ai/target-writers"):
                    proven = row["base_status"] == "proven_S"
                    role = "write" if proven else "review"
                    w.site(rowkey, "jpn", row["site"], role)
                    if proven:
                        w.layout(rowkey, "mh4.obj.monster_ai_state", row["offset"], "")
                        for target in ai[int(row["offset"], 16)]:
                            w.link(target, rowkey, "write")
                    else:
                        w.layout(rowkey, "", row["offset"], "")
                if stem == "ai/field-contracts":
                    w.layout(rowkey, row["object_id"], row["offset"], row["bytes"] + " bytes")
                grades[grade] += 1
        require(int(r["public_rows"]) == total, f"Wrong table count {key}")
        if kind in ("facts", "review"):
            require(r["source_rows"] == r["public_rows"], f"Truncated source {key}")
        all_rows[kind] += total
    table_links.cross_tables(w, data)
    table_links.render_sites(w, data)
    expected = {p.relative_to(ROOT / "data-tables").as_posix() for p in (ROOT / "data-tables").glob("*/*.tsv")}
    require(fact_paths == expected and len(originals) == 118, "Incomplete table catalog")
    require(len(references) == 15863 and len({r["xref"] for r in references}) == 15863, "AI review coverage")
    require(Counter(r["typed_as"] for r in references) ==
            {"call": 15328, "conditional_branch": 530, "unknown": 5}, "Incorrect AI relation types")
    require(sum(int(r["branch_review"]) for r in references) == 533, "Branch review count")
    w.reviews = {int(row["xref"]): row for row in references}
    w.table_counts = dict(all_rows)
    withheld = {k:r for k,r in w.items.items() if r.kind=="dataset" and r.values["form"]=="source only"}
    header = "table record columns rows full_width short_rows blank_lines treatment takeaway limit"
    reviews = list(strict(ROOT/"data-tables/review.tsv",header))
    require(len(reviews)==len(withheld)==len({r["record"] for r in reviews})==27,"Table review coverage")
    for r in reviews:
        key = r["table"]
        item = withheld.pop(key)
        finding = w.items[r["record"]]
        short = [int(n) for n in many(r["short_rows"])]
        qty = int(r["rows"])
        require(item.values["source_rows"]==r["rows"] and int(r["columns"])>0 and
                int(r["full_width"])+len(short)==qty and short==sorted(set(short)) and
                all(1<=n<=qty for n in short) and int(r["blank_lines"])>=0 and
                finding.kind=="table" and finding.values["claim"]==r["takeaway"] and
                finding.values["limits"]==r["limit"] and
                any(w.items[k].values["sha256"]==item.values["source_sha256"]
                    for k in many(finding.values["sources"])),"Bad table review "+key)
        item.values["review"] = r
        finding.components = set(item.components)
        finding.topics.update(item.topics)
        w.link(key,finding.key,"table review")


def names(w):
    """Permit an editorial role only for a reviewed claim at that exact start."""
    placed = defaultdict(set)
    for key, region, site, role, owner, pos in w.sites:
        if region == "jpn" and pos == "start" and role in {"function", "entry", "virtual"}:
            placed[site].add(key)
    prior = 0
    for row in strict(ROOT / "functions/names.tsv", "id address preferred_name authority"):
        idx = at.ni.parse_id(row["id"])
        pc = int(row["address"], 16)
        refs = many(row["authority"])
        require(idx > prior and w.bounds.exact.get(pc) == idx and refs and len(refs) == len(set(refs))
                and row["preferred_name"].strip(), f"Invalid named entry {row['id']}")
        for k in refs:
            require(k in placed[pc] and w.items[k].grade == "A" and
                    w.items[k].kind in {"functions", "function", "entry", "virtual"},
                    f"The authority does not support this entry: {k}")
        w.names[idx] = (row["preferred_name"], row["authority"])
        prior = idx
    pending = {}
    for pc, group in placed.items():
        index = w.bounds.exact[pc]
        if index in w.names:
            continue
        refs = {key for key in group if w.items[key].grade == "A" and
                w.items[key].kind in {"functions", "function", "entry", "virtual"}}
        if refs:
            pending[index] = sorted(refs)
    for row in strict(ROOT / "functions/name-review.tsv", "id address records limit"):
        idx = at.ni.parse_id(row["id"])
        require(idx in pending and int(row["address"], 16) == w.bounds.low[idx - 1]
                and many(row["records"]) == pending.pop(idx) and row["limit"].strip(),
                f"Review the entry-level evidence for {row['id']}")
        w.name_review[idx] = row
    require(not pending, f"Review the purpose of entries {sorted(pending)}")


def reports(w):
    hashes = set()
    for file in sorted((ROOT / "research/records").glob("*.tsv")):
        path = file.relative_to(ROOT).as_posix()
        for row in strict(file, "id projects form label marker components topics sha256"):
            h, k = row["sha256"], row["id"]
            require(HASH.fullmatch(h) and h not in hashes and k == "RP-" + h[:16], f"Document ID {k}")
            hashes.add(h)
            require(row["projects"] and row["form"] in {
                "report", "reference", "note", "chronicle", "procedure", "work order", "receipt", "guide"
            }, f"Unclassified document {k}")
            w.add(row, "report", row["label"], path, row["components"].replace(";", " "),
                  row["topics"].replace(";", " "))
            for ref in sorted(w.sources.get(h, ())):
                w.link(ref, k, "same document")
    w.archive_hashes = hashes



def reconcile(w):
    historical = {r["requested_slot"]: r for r in strict(
        ROOT / "data-tables/identity/phase5a-canonical-identity-mapping.tsv")}
    for r in verify_queue.check():
        packet = r["packet"]
        key = r["queue_id"]
        if packet in historical:
            t = historical[packet]
            require(key == t["queue_candidate_id_by_address"] == t["canonical_stable_id"]
                    and t["archived_column"] == t["phase4_candidate_id"]
                    and t["address"] == r["address"], f"Queue association mismatch {packet}")
        item = w.add(r, "queue", packet + " / " + key, "functions/queue.tsv", "10", "02 24",
                     key=key)
        item.methods.add("SA")
        i = w.site(key, "jpn", r["address"], "review")
        require(function_key(i) == r["native_id"], f"Queue placement {key}")
        w.link(key, r["evidence_id"], "evidence")
        w.link(key, r["review"], "identity check")
        w.link(key, "XS006", "source")
        n = int(packet[-3:])
        source = "TB-f739117cea39." + str(n + 1)
        require(w.items[source].values["address"] == r["address"], f"Packet address changed {source}")
        w.link(key, source, "original packet")
    require(len(historical) == 4, "Wrong number of selected queue identities")


def provenance(w):
    """Join original evidence to exact source identities and scoped platform observations."""
    seen = set()
    for r in strict(ROOT / "evidence/origins.tsv", "evidence project form sha256 related"):
        key, ref, h = r["evidence"], r["related"], r["sha256"]
        require(key not in seen and w.items[key].kind == "evidence" and HASH.fullmatch(h)
                and r["project"] and r["form"], f"Invalid origin for {key}")
        seen.add(key)
        w.items[key].values["origin"] = r
        if ref:
            dest = w.items[ref]
            require(dest.kind in {"report", "dataset"} and
                    h == dest.values.get("sha256", dest.values.get("source_sha256")), f"Wrong source for {key}")
            w.link(key, ref, "source identity")
        for s in w.sources.get(h, ()):
            w.link(key, s, "same source")
    require(seen == {i.key for i in w.items.values() if i.kind == "evidence"}, "Missing evidence origins")
    marked = set()
    for r in strict(ROOT / "validation/platforms.tsv", "record methods scope"):
        key = r["record"]
        item = w.items[key]
        tags = set(many(r["methods"]))
        require(key not in marked and tags <= at.METHODS.keys() and tags & {"AZ", "HW"}
                and r["scope"] and item.grade, f"Invalid observation {key}")
        item.values["platform_scope"] = r["scope"]
        item.methods.update(tags)
        marked.add(key)
    for a, b, typ in w.edges:
        if typ == "study":
            w.items[b].methods.update(w.items[a].methods)


def regional_offsets(w):
    path = "regional/offsets.tsv"
    seen = set()
    for row in strict(ROOT / path, "id label base domain jpn usa eur records scope"):
        refs = many(row["records"])
        require(len(refs) in {1, 2} and not seen.intersection(refs) and len(refs) == len(set(refs))
                and row["id"] == "offset." + refs[0] and row["base"] and row["scope"]
                and row["domain"] in {"native", "profile", "plugin"}, f"Bad offset map {row['id']}")
        seen.update(refs)
        support = [w.items[k] for k in refs]
        require(all(v.kind == "field" and v.values["offset"] and v.grade == support[0].grade for v in support)
                and row["jpn"] != "U", f"Missing field proof for {row['id']}")
        item = w.add(row, "offset_map", row["label"], path, "", "03 21")
        for v in support:
            w.link(v.key, item.key, "regional offset")
            v.values["regional_offsets"] = row
            v.topics.add("21")
            item.components.update(v.components)
            item.methods.update(v.methods)
            item.topics.update(v.topics)
        for region in at.REGIONS:
            value = row[region]
            if value == "U":
                continue
            owner = support[0] if region == "jpn" else support[-1]
            require(re.fullmatch(r"\+0x[0-9A-F]+", value) and
                    int(value, 16) == int(owner.values["offset"], 16), f"Wrong {region} field {row['id']}")
            owner.values.setdefault("offset_regions", []).append(region)
            item.values.setdefault("offset_regions", []).append(region)
        require(all("offset_regions" in v.values for v in support), f"Unused field citation {row['id']}")


def extents(w):
    """Check reviewed storage spans separately from the meaning of each member."""
    path = "objects/extents.tsv"
    rows = list(strict(ROOT / path, "id domain owner bytes authority fields scope"))
    spans = {r["id"]: int(r["bytes"]) for r in rows}
    sizes = {"u8": 1, "u16": 2, "UTF-16": 2, "u32": 4, "i32": 4, "s32": 4, "pointer": 4, "f32": 4,
             "float": 4, "float32": 4, "u64 bytes": 8, "4 u32 masks": 16, "bytes": 1, "string64": 64,
             "i32 pair": 8, "u16 pair": 4, "WardrobeItem": spans["size.witness"], "Look": spans["size.look"],
             "OutfitExtra": spans["size.outfit"], "record": spans["size.gq-row"]}
    for row in rows:
        key, owner, n = row["id"], row["owner"], spans[row["id"]]
        refs, members = many(row["authority"]), many(row["fields"])
        require(row["domain"] in {"native", "mod", "interface", "resource", "reference"}
                and key.startswith("size.") and row["scope"] and owner and n > 0 and refs and members
                and refs == sorted(set(refs)) and members == sorted(set(members)), f"Invalid storage span {key}")
        item = w.add(row, "extent", f"{owner} ({n} bytes)", path, "", "03")
        w.layout(key, owner, "", f"{n} bytes")
        for ref in refs:
            proof = w.items[ref]
            require(proof.grade == "A" and proof.kind in at.ROLES, f"Unconfirmed size {ref}")
            item.topics.update(proof.topics)
            item.components.update(proof.components)
            item.methods.update(proof.methods)
            w.link(key, ref, "size evidence")
        for k in members:
            field = w.items[k]
            data = field.values
            require(field.kind == "field" and data["object"] == owner and data["offset"]
                    and field.grade in {"A", "U"}, f"Bad member {key} {k}")
            offset, kind = int(data["offset"][1:], 16), data["type"]
            base = kind.split("[")[0]
            width = sizes.get(base)
            if width:
                for count in re.findall(r"\[(\d+)\]", kind):
                    width *= int(count)
            elif match := re.fullmatch(r"(\d+)(?: bytes|B)", kind):
                width = int(match[1])
            # Unknown widths only constrain the starting offset.
            require(0 <= offset < n and (width is None or offset + width <= n), f"Field overrun {key} {k}")
            w.link(k, key, "within span")


def stages(w):
    """Keep original phase numbers separate from switch bits and public version numbers."""
    from json import loads

    history = loads((ROOT.parent / "qol/features/stages.json").read_text(encoding="utf8"))["research_stages"]
    require(len(history) == 21, "Review new QoL stages before updating the research index")
    history.append(dict(id="Q22", title="Expanded Guild Quests", scope="fixed_status_in_v1.2.8", settings_bits=[]))
    updates = loads((ROOT.parent / "qol/storage/features.json").read_text(encoding="utf8"))
    require([(x["id"], x["display_id"]) for x in updates] == [("Q23", 57), ("Q24", 58), ("Q25", 59)]
            and all(x["settings_bits"] == [] and x["scope"] == "fixed_status_in_v1.3.0"
                    for x in updates), "Check fixed storage rows")
    history.extend(updates)
    stage_sources = {"Q22": "QS003", "Q23": "QS098", "Q24": "QS100", "Q25": "QS103"}
    path = "research/qol/stages.tsv"
    seen = set()
    for number, (row, old) in enumerate(zip(strict(ROOT / path, "id title scope settings_bits findings"),
                                            history, strict=True), 1):
        key = row["id"]
        members = many(row["findings"])
        require(key == f"Q{number}" and all(row[k] == old[k] for k in ("id", "title", "scope"))
                and many(row["settings_bits"]) == list(map(str, old["settings_bits"]))
                and members and members == sorted(set(members)), f"Invalid QoL stage {key}")
        item = w.add(row, "stage", row["title"], path, "05")
        w.link(key, stage_sources.get(key, "QS002"), "source")
        for ref in members:
            require(ref in w.items and ref.startswith("QF") and w.items[ref].path.startswith("research/qol/"),
                    f"Invalid {key} finding {ref}")
            study = "research/qol/" + w.items[ref].values["page"]
            w.link(ref, key, "stage")
            w.link(w.pages[study].key, key, "stage")
            item.topics.update(w.items[ref].topics)
            seen.add(ref)
    shared = {f"QF{n:03}" for n in (24, 28, 29, 30, 31, 32, 33, 34, 35, 37)}
    require({k for k in w.items if k.startswith("QF")} - seen == shared, "Check shared QoL records")


def editorial(w):
    # A paper can mention several unrelated subsystems as controls. Use its
    # reviewed subject list for page navigation, and keep individual tags on findings.
    studies = set()
    for row in strict(ROOT / "research/subjects.tsv", "study systems"):
        name, topics = row["study"], many(row["systems"])
        require(name not in studies and name in w.pages_by_id and topics and topics == sorted(set(topics)),
                f"Bad study topics {name}")
        studies.add(name)
        page = w.items[name]
        page.topics = set(topics) | (page.topics & {"25"})
    require(studies == w.pages_by_id.keys(), "Missing study topics")
    stages(w)
    relationships = set()
    for row in strict(ROOT / "research/connections.tsv", "id source target relation scope"):
        src, dst = row["source"], row["target"]
        require(src != dst and src in w.items and dst in w.items and row["scope"], f"Connection {row['id']}")
        edge = src, dst, row["relation"]
        require(row["relation"] and edge not in relationships, f"Duplicate connection {edge}")
        relationships.add(edge)
        a, b = w.items[src], w.items[dst]
        w.add(row, "connection", row["scope"], "research/connections.tsv",
              " ".join(a.components | b.components), " ".join(a.topics | b.topics))
        w.link(row["id"], src, "source record")
        w.link(row["id"], dst, "target record")
        w.link(src, dst, row["relation"])
    revised = set()
    for row in strict(ROOT / "research/corrections.tsv", "id earlier revision relation"):
        later = w.items[row["revision"]]
        require(row["relation"] in {"corrects", "replaces", "clarifies", "rejects"} and row["earlier"]
                and row["id"] == "prior." + later.key and later.grade
                and later.kind in at.ROLES | {"evidence", "fact"}, f"Correction {row['id']}")
        require(later.key not in revised, f"Combine repeated revisions for {later.key}")
        revised.add(later.key)
        w.add(row, "former", row["earlier"], "research/corrections.tsv", " ".join(later.components),
              " ".join(later.topics | {"25"}))
        w.link(later.key, row["id"], row["relation"])
    needed = {key for key, item in w.items.items() if item.kind == "correction" or item.grade == "X"}
    require(needed <= revised, f"Missing earlier claim for {sorted(needed - revised)}")
    group_layouts(w)
    extents(w)
    accesses(w)
    regional_offsets(w)
    import structure_index
    structure_index.attach(w)


def group_layouts(w):
    """A reading group can include more than one base, e.g. a table and its record."""
    path = "objects/groups.tsv"
    active = set()
    for row in strict(ROOT / path, "id label aliases members scope"):
        members = many(row["members"])
        key = row["id"]
        require(key.startswith("group.") and row["scope"] and row["aliases"] and len(members) >= 2
                and members == sorted(set(members)) and not active.intersection(members),
                f"Inconsistent layout navigation {key}")
        active.update(members)
        topics = {"03"}
        components = set()
        for k in members:
            member = w.items[k]
            require(member.kind in {"field", "fields", "object", "objects"}
                    or member.kind == "format" and member.values.get("offset"), f"Not a layout claim {k}")
            components.update(member.components)
            topics.update(member.topics)
            member.values["group"] = key
            w.link(k, key, "layout group")
        w.add(row, "group", row["label"], path, " ".join(sorted(components)), " ".join(sorted(topics)))
    for row in strict(ROOT / "objects/relationships.tsv", "source target relation basis scope"):
        a, b = row["source"], row["target"]
        require(w.items[a].kind == w.items[b].kind == "group" and a != b and row["scope"]
                and row["relation"] and row["basis"], f"Invalid object relationship {a} {b}")
        w.items[a].values.setdefault("relationships", []).append(row)
        w.link(a, b, row["relation"])
        for k in many(row["basis"]):
            w.link(a, k, "relationship evidence")


def accesses(w):
    links = set()
    for filename in ("relationships.tsv", "study-access.tsv"):
        for row in strict(ROOT / "fields" / filename, "field record relation scope"):
            src, dst, kind = row["field"], row["record"], row["relation"]
            require(w.items[src].kind in {"field", "fields", "object", "objects"} and row["scope"]
                    and dst in w.items and dst != src and kind in {"read", "write", "member", "related layout",
                                                               "access", "valid while", "owned by", "invalidated by"},
                    f"Field association {src} {dst}")
            require((src, dst, kind) not in links, f"Duplicate field association {src} {dst}")
            links.add((src, dst, kind))
            w.link(src, dst, kind)
            w.items[src].values.setdefault("access_links", []).append(row)


def load(catalog):
    """Build from canonical sources. No derived statistics or SQLite cache is required."""
    world = at.read_native()
    at.legacy(world, catalog)
    for folder in sorted((ROOT / "research").glob("*/findings.tsv")):
        at.findings(world, folder.parent)
    tables(world)
    names(world)
    reconcile(world)
    reports(world)
    provenance(world)
    editorial(world)
    import case_review
    case_review.attach(world)
    case_review.operations(world)
    world.finish()
    return world
