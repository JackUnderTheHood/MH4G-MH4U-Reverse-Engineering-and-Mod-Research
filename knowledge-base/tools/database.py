"""Regenerate the searchable SQLite database from reviewed text. Never read game files here."""
import hashlib
import json
from pathlib import Path
import sqlite3

import argument_access
import atlas as at
import case_index
import extra_graph
import journey_sql
import structure_index
import function_table
import native_index as ni
import review_transfers as rt
import verify_listing
from native_index import ROOT, STRUCTURE, require, function_key

# Integer addresses in SQL make range and offset queries independent of formatting.
FORMAT = 16
DDL = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE native(id TEXT PRIMARY KEY, alias TEXT NOT NULL UNIQUE, start INTEGER NOT NULL UNIQUE,
    end INTEGER NOT NULL, status TEXT NOT NULL, name TEXT, marker TEXT, inventory TEXT NOT NULL,
    call_counts TEXT NOT NULL, regional_entry TEXT, name_review TEXT, listing TEXT NOT NULL);
CREATE TABLE record(id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, grade TEXT,
    path TEXT NOT NULL, details TEXT NOT NULL, searchable TEXT NOT NULL);
CREATE TABLE tag(id TEXT NOT NULL, axis TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(id,axis,value));
CREATE TABLE placement(id TEXT NOT NULL, region TEXT NOT NULL, address INTEGER NOT NULL, role TEXT,
    native_id TEXT, position TEXT NOT NULL);
CREATE TABLE layout(id TEXT NOT NULL, owner TEXT, offset INTEGER, expression TEXT, storage TEXT);
CREATE TABLE relation(src TEXT NOT NULL, dst TEXT NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(src,dst,kind));
CREATE TABLE xref(xref INTEGER PRIMARY KEY, src TEXT, site INTEGER NOT NULL, target INTEGER NOT NULL,
    dst TEXT, relation TEXT NOT NULL, outcome TEXT, encoding TEXT, other_target INTEGER);
CREATE TABLE ai_reason(site INTEGER PRIMARY KEY, target INTEGER NOT NULL);
CREATE TABLE ai_review(xref INTEGER PRIMARY KEY, edge_id TEXT UNIQUE, typed_as TEXT, match TEXT,
    branch_review INTEGER, execution_grade TEXT, evidence_id TEXT);
CREATE TABLE topic(id TEXT PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE component(id TEXT PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE method(id TEXT PRIMARY KEY, title TEXT NOT NULL);
"""
INDEX = """
CREATE INDEX tag_value ON tag(axis,value,id);
CREATE INDEX placement_number ON placement(region,address);
CREATE INDEX placement_id ON placement(id);
CREATE INDEX placement_owner ON placement(native_id);
CREATE INDEX relation_back ON relation(dst,src);
CREATE INDEX layout_member ON layout(owner,offset);
CREATE INDEX layout_offset ON layout(offset);
CREATE INDEX layout_id ON layout(id);
CREATE INDEX record_kind ON record(kind,grade);
CREATE INDEX xref_from ON xref(src,relation);
CREATE INDEX xref_to ON xref(dst,relation);
CREATE INDEX xref_site ON xref(site);
CREATE INDEX xref_target ON xref(target);
CREATE VIEW listing_profile AS
    SELECT id,CAST(json_extract(inventory,'$.instruction_count') AS INTEGER) AS indexed_rows,
           json_extract(listing,'$.data_markers') AS data_markers,
           json_extract(listing,'$.listing_only') AS listing_only,
           json_extract(listing,'$.after_end') AS after_end,
           json_extract(listing,'$.first_db_delta') AS first_db_delta
    FROM native;
CREATE VIEW regions AS
    SELECT id,name,status,json_extract(regional_entry,'$.jpn') AS jpn,json_extract(regional_entry,'$.usa') AS usa,
           json_extract(regional_entry,'$.eur') AS eur,json_extract(regional_entry,'$.authority') AS authority
    FROM native WHERE regional_entry IS NOT NULL;
CREATE VIEW role_evidence AS
    SELECT n.id,n.alias,n.name,n.status,p.id AS record_id,p.role,p.address,p.position,
           r.grade,r.kind,r.path
    FROM native n JOIN placement p ON n.id=p.native_id JOIN record r ON p.id=r.id;
CREATE VIEW field_relation AS
    SELECT l.id,l.owner,l.offset,l.expression,l.storage,e.kind AS relation,e.dst AS target,
           p.region,p.address,p.native_id,p.position
    FROM layout l JOIN relation e ON e.src=l.id LEFT JOIN placement p ON p.id=e.dst
    WHERE e.kind IN ('read','write','access','write site','related layout','member','owned by',
                     'valid while','invalidated by','within span');
CREATE VIEW call_site AS
    SELECT * FROM xref WHERE relation IN ('link','link_if','exchange') AND outcome='match';
CREATE VIEW ai_reason_call AS
    SELECT x.* FROM ai_reason a JOIN call_site x USING(site,target);
CREATE VIEW caller_pair AS
    SELECT src,dst,count(*) AS sites FROM call_site
    WHERE src IS NOT NULL AND dst IS NOT NULL GROUP BY src,dst;
CREATE VIEW scoped_fields AS
    SELECT layout.*,record.kind,record.title,record.grade,record.path
    FROM layout JOIN record USING(id);
CREATE VIEW native_research AS
    SELECT placement.*,record.kind,record.title,record.grade,record.path
    FROM placement JOIN record USING(id) WHERE native_id IS NOT NULL;
CREATE VIEW field_port AS
    SELECT r.id AS field, r.title, r.grade, t.value AS region, l.owner, l.offset,
           e.dst AS map, json_extract(o.details, '$.domain') AS domain
    FROM record r JOIN layout l USING(id) JOIN tag t USING(id)
    JOIN relation e ON e.src=r.id AND e.kind='regional offset' JOIN record o ON e.dst=o.id
    WHERE t.axis='offset_region';
CREATE VIEW regional_locations AS
    SELECT id,role,max(CASE WHEN region='jpn' THEN address END) AS jpn,
           max(CASE WHEN region='usa' THEN address END) AS usa,
           max(CASE WHEN region='eur' THEN address END) AS eur
    FROM placement GROUP BY id,role
    HAVING count(*)=count(DISTINCT region) AND count(*)>1;
"""


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint():
    result = hashlib.sha256()
    for path in sorted(ROOT.rglob("*")):
        if path.suffix.lower() in {".tsv", ".json", ".md", ".py"} and path.is_file():
            result.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
            result.update(bytes.fromhex(ni.file_hash(path)))
    for name in ("hooks","targets"):
        result.update(bytes.fromhex(ni.file_hash(ROOT.parent/"catalog"/(name+".json"))))
    return result.hexdigest()


def outcome(xref, rel, changes):
    if rel not in ni.CALL_TABLE:
        return None, None, None
    exc = changes.get(xref)
    if not exc:
        return "match", "A32", None
    return (exc["outcome"], exc["encoding"] or None, int(exc["decoded_target"], 16)
            if exc["decoded_target"] else None)


def graph(w):
    changes = rt.lookup()
    keys = [None] + [v[0] for v in w.native]
    n = 0
    for n, row in enumerate(ni.lines(STRUCTURE, "references"), 1):
        key, src, site, target, dst, rel = row
        require(int(key) == n and rel in ni.ALL_REFS, f"Invalid reference {key}")
        state, instr, other = outcome(key, rel, changes)
        if n in w.reviews:
            t = w.reviews[n]["typed_as"]
            flag = w.reviews[n]["match"]
            require((t == "call" and rel in ni.LINK and state == "match" and flag == "True") or
                    (t == "conditional_branch" and rel == "branch_if" and state == "match" and flag == "True") or
                    (t == "unknown" and state == "unknown" and flag == "unknown") or
                    (t == "call" and rel == "link" and state == "different target" and flag == "False"
                     and site in {"0x00866C38", "0x00866CE4"} and int(target, 16) == 0x0086678A
                     and other == 0x0086678C), f"AI transfer {key}")
        yield (n, keys[int(src or 0)], int(site, 16), int(target, 16), keys[int(dst or 0)], rel,
               state, instr, other)
    require(n == ni.XREF_COUNT, "Missing references")


def native_rows(w):
    import derive

    mapping = derive.entry_map(w)
    rows = zip(w.native, derive.degree_records(), verify_listing.profiles(), strict=True)
    for i, (vals, (label, counts), (entry, profile)) in enumerate(rows, 1):
        require(label == vals[0] == entry, f"Counts out of order for {label}")
        key, alias, lo, hi = vals[:4]
        name, support = w.names.get(i, (None, None))
        status = w.status(i)
        regional = None
        if i in mapping:
            jp, us, eu, refs = mapping[i]
            regional = encode(dict(jpn=jp, usa=us, eur=eu, authority=refs))
        yield (key, alias, int(lo, 16), int(hi, 16), status, name, support,
               encode(dict(zip(ni.FHEAD, vals))), encode(counts), regional,
               encode(w.name_review[i]) if i in w.name_review else None, encode(profile))


def records(w):
    for r in w.items.values():
        s = encode(r.values)
        search = " ".join([r.key, r.title, r.kind, r.path, s])
        if r.kind in {"study", "guide", "topics"} and r.path.endswith(".md"):
            search += " " + (ROOT / r.path).read_text(encoding="utf8")
        yield r.key, r.kind, r.title, r.grade or None, r.path, s, search.casefold()


def tags(w):
    for src, dst, kind in sorted(w.edges):
        if kind == "stage":
            yield src, "stage", dst
    projects = {}
    for item in w.items.values():
        fields = item.values
        if item.kind == "stage":
            yield item.key, "stage", item.key
        group = set(at.many(fields.get("projects", "")))
        if item.kind == "source":
            group.add(fields["project"])
        if item.kind == "evidence" and fields.get("origin"):
            group.add(fields["origin"]["project"])
        projects[item.key] = group
    for src, dst, kind in sorted(w.edges):
        if kind in ("source", "cites", "same source", "source identity"):
            projects[src].update(projects[dst])
    for src, dst, kind in sorted(w.edges):
        if kind in ("study", "evidence"):
            if kind == "study":
                projects[dst].update(projects[src])
            else:
                projects[src].update(projects[dst])
    for src, dst, kind in sorted(w.edges):
        if kind in ("source record", "target record", "relationship evidence", "size evidence"):
            projects[src].update(projects[dst])
        elif kind in ("regional offset", "layout group", "corrects", "replaces", "clarifies", "rejects"):
            projects[dst].update(projects[src])
    for item in w.items.values():
        for name, values in (("offset_region", item.values.get("offset_regions", [])),
                             ("project", projects[item.key]), ("topic", item.topics), ("component", item.components), ("method", item.methods)):
            for value in sorted(values):
                yield item.key, name, value


def graph_subset(w, native=None, addr=None, xref=None):
    ids = [native] if isinstance(native,str) else native or ()
    selected = {str(ni.parse_id(k)) for k in ids}
    hex_addr = ni.address(addr) if addr is not None else None
    changes = rt.lookup()
    # Do one pass over the sharded files for a one-off lookup. Index only the requested edges.
    for fn in ni.parts(STRUCTURE, "references"):
        if xref is not None:
            lo, hi = (int(v) for v in fn.stem.split("-"))
            if not lo <= xref <= hi:
                continue
        with fn.open(encoding="utf8") as f:
            require(next(f).split() == ni.EHEAD, "Bad reference header")
            for line in f:
                num, src, site, target, dst, rel = line.rstrip("\r\n").split("\t")
                if ((src in selected or dst in selected) or
                    (hex_addr is not None and hex_addr in (site, target)) or
                    (xref is not None and int(num) == xref)):
                    yield (int(num), function_key(int(src)) if src else None, int(site, 16), int(target, 16),
                           function_key(int(dst)) if dst else None, rel, *outcome(num, rel, changes))


def fill(con, w, *, full=False):
    con.execute("PRAGMA temp_store=MEMORY")
    con.executescript(DDL)
    con.executemany("INSERT INTO topic VALUES (?,?)", enumerate_titles())
    con.executemany("INSERT INTO component VALUES (?,?)", at.COMPONENTS.items())
    con.executemany("INSERT INTO method VALUES (?,?)", at.METHODS.items())
    con.executemany("INSERT INTO native VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", native_rows(w))
    function_table.install(con)
    extra_graph.install(con)
    argument_access.install(con)
    con.executemany("INSERT INTO record VALUES (?,?,?,?,?,?,?)", records(w))
    structure_index.add_sql(con)
    con.executemany("INSERT INTO tag VALUES (?,?,?)", tags(w))
    con.executemany("INSERT INTO relation VALUES (?,?,?)", sorted(w.edges))
    con.executemany("INSERT INTO layout VALUES (?,?,?,?,?)", sorted(w.fields, key=lambda t: t[0]))
    con.executemany("INSERT INTO placement VALUES (?,?,?,?,?,?)", (
        (k, reg, loc, role, function_key(i) if i else None, pos) for k, reg, loc, role, i, pos in sorted(w.sites)))
    con.executemany("INSERT INTO ai_reason VALUES (?,?)", (
        (int(site, 16), int(dst, 16)) for site, dst in sorted(w.decision_calls.items())))
    con.executemany("INSERT INTO ai_review VALUES (?,?,?,?,?,?,?)", (
        (n, r["edge_id"], r["typed_as"], r["match"], int(r["branch_review"]),
         r["execution_grade"], r["evidence_id"]) for n, r in sorted(w.reviews.items())))
    if full:
        con.executemany("INSERT INTO xref VALUES (?,?,?,?,?,?,?,?,?)", graph(w))
    con.executescript(INDEX)
    journey_sql.install(con)
    case_index.install(con)
    con.row_factory = sqlite3.Row
    return con


def enumerate_titles():
    return [(f"{i:02d}", t) for i, t in enumerate(at.TOPICS, 1)]


def totals(c):
    return {t: c.execute("SELECT count(*) FROM " + t).fetchone()[0] for t in
            ("native", "record", "layout", "placement", "relation", "xref", "call_site", "caller_pair",
             "ai_review", "ai_reason_call", "function_cross_reference", "path_call", "register_call",
             "regional_structure", "dispatch", "inter_range_jump", "symbol_mention", "arm_case", "argument_access",
             "structure_card", "field_card", "field_use", "field_region", "field_comparison",
             "class_slot", "registered_type", "type_binding", "type_location", "system_creation",
             "system_write", "type_accessor", "type_peer", "additional_start", "extra_type",
             "regional_structure_enriched", "shape_count", "release_hook", "released_site", "release_location",
             "release_path", "startup_test", "startup_effect", "startup_loss", "resource_dispatch", "resource_reader",
             "extension_field", "native_contract", "role_contract", "role_binding", "enemy_family", "enemy_method",
             "enemy_method_family", "development_case", "case_link", "case_native", "case_record", "case_hook",
             "case_field", "issue_revision")}


def verify(c):
    extra_graph.verify(c)
    structure_index.verify(c)
    journey_sql.verify(c)
    case_index.verify(c)
    counts = totals(c)
    require(counts["native"] == ni.NATIVE_COUNT and counts["xref"] == ni.XREF_COUNT
            and counts["call_site"] == 197424 and counts["caller_pair"] == 99658
            and counts["ai_review"] == 15863 and counts["ai_reason_call"] == 148, "Unexpected graph totals")
    require(c.execute("PRAGMA quick_check").fetchone()[0] == "ok", "SQLite integrity check failed")
    for statement in (
        "SELECT 1 FROM native n LEFT JOIN function_cross_reference f USING(id) "
        "WHERE f.id IS NULL OR n.start!=f.jpn OR n.alias!=f.alias OR n.name IS NOT f.role "
        "OR (n.regional_entry IS NOT NULL)!=(f.grade='A') LIMIT 1",
        "SELECT 1 FROM regions r JOIN function_cross_reference f USING(id) "
        "WHERE r.usa!=printf('0x%08X',f.usa) OR r.eur!=printf('0x%08X',f.eur) "
        "OR r.authority!=f.authority LIMIT 1",
        "SELECT 1 FROM relation r LEFT JOIN record a ON a.id=r.src LEFT JOIN record b ON b.id=r.dst "
        "WHERE a.id IS NULL OR b.id IS NULL LIMIT 1",
        "SELECT 1 FROM placement p LEFT JOIN native n ON n.id=p.native_id WHERE p.native_id IS NOT NULL "
        "AND (p.region!='jpn' OR n.id IS NULL OR (p.address NOT BETWEEN n.start AND n.end "
        "AND NOT (p.role='review' AND p.position='identity_only' AND n.start>n.end AND p.address=n.start))) LIMIT 1",
        "SELECT 1 FROM ai_review a LEFT JOIN xref x USING(xref) WHERE x.xref IS NULL LIMIT 1",
        "SELECT 1 FROM native WHERE (status='confirmed') != (name IS NOT NULL) LIMIT 1",
    ):
        require(c.execute(statement).fetchone() is None, "Broken database relationship")
    # Independently count the matched transfers from SQL and check every row.
    for side, count, distinct, opposite, pending in (("src", "matched_out", "callees", "dst", "pending_out"),
                                                     ("dst", "matched_in", "callers", "src", "pending_in")):
        sql = f"""WITH matches AS (
                     SELECT {side} id,count(*) n,count(DISTINCT {opposite}) d
                     FROM call_site GROUP BY {side}
                 ), disputed AS (
                     SELECT {side} id,count(*) p FROM xref
                     WHERE relation IN ('link','link_if','exchange') AND outcome!='match' GROUP BY {side}
                 )
                 SELECT native.id FROM native
                 LEFT JOIN matches USING(id) LEFT JOIN disputed USING(id)
                 WHERE json_extract(call_counts,'$.{count}') IS NOT coalesce(n,0)
                    OR json_extract(call_counts,'$.{distinct}') IS NOT coalesce(d,0)
                    OR json_extract(call_counts,'$.{pending}') IS NOT coalesce(p,0)
                 LIMIT 1"""
        require(c.execute(sql).fetchone() is None, f"Call count mismatch for {side}")
    return counts


def build(db, w):
    """Create a new external file exclusively. A failed build cannot pass the ready check."""
    db = Path(db).expanduser().resolve()
    require(db.suffix.lower() in {".sqlite", ".sqlite3", ".db"} and db.parent.is_dir()
            and not db.is_relative_to(ROOT.parent), "Use a new SQLite file outside the repository")
    before = fingerprint()
    with db.open("xb"):
        pass
    con = sqlite3.connect(db)
    try:
        fill(con, w, full=True)
        counts = verify(con)
        require(fingerprint() == before, "Catalog changed while building the database")
        con.executemany("INSERT INTO meta VALUES (?,?)",
                        [("format", str(FORMAT)), ("catalog", before), ("counts", encode(counts))])
        con.commit()
    finally:
        con.close()
    check = open_cache(db)
    try:
        require(totals(check) == counts, "Database readback mismatch")
    finally:
        check.close()
    return counts


def open_cache(db):
    """Open a trusted locally generated database without modifying it."""
    c = ni.read_only(db)
    try:
        c.execute("PRAGMA trusted_schema=OFF")
        c.execute("PRAGMA temp_store=MEMORY")
        meta = dict(c.execute("SELECT key,value FROM meta"))
        require(meta.get("format") == str(FORMAT) and meta.get("catalog") == fingerprint(),
                "This cache is stale or incomplete. Build a new database from this checkout.")
        c.row_factory = sqlite3.Row
        return c
    except Exception:
        c.close()
        raise
