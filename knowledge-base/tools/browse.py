"""Queries that keep structural, historical and experimentally supported results distinct."""
import json
from pathlib import Path
import re
import sqlite3

import atlas as at
import database as db
import function_table
import route_report
import route_select
from native_index import address, function_key, require

ALIASES = {
    "gp": "01 02", "guard": "01 02", "fast": "01", "charged": "02",
    "valor": "03", "life": "04", "honing": "04", "qol": "05", "layered": "06",
    "appearance": "06", "terrain": "07 08", "editor": "07", "flattened": "08",
    "damage": "09", "cro": "09", "knowledge": "10", "kb": "10", "ai": "10",
    "adapter": "10", "screen": "10", **at.OWNER,
}


def arguments(p):
    route_select.arguments(p)
    group = p.add_argument_group("integrated research index")
    add = group.add_argument
    add("--build-db", type=Path, help="create a new SQLite file outside this repository")
    add("--db", type=Path, help="read a previously generated local database")
    add("--address", metavar="HEX", help="exact location or interior JPN address")
    add("--region", type=str.lower, choices=at.REGIONS, help="address domain (default jpn)")
    add("--object", dest="owner", help="object name or part of its stable ID")
    add("--offset", help="hex byte offset, for example +0x3E8")
    add("--component", help="component number, name or short form such as qol")
    add("--system", help="subject 01 to 25 or its English title")
    add("--method", help="method tag or English title")
    add("--project", help="source project key from --list projects")
    add("--role", help="location role from --list roles, independent of record type")
    add("--series", help="study folder such as damage, maps or valor")
    add("--search", help="all words, across the integrated records")
    add("--stage", type=str.upper, choices=[f"Q{i}" for i in range(1, 26)], metavar="Q1..Q25",
        help="exact QoL stage, including research milestones and the historical alias")
    add("--mechanic", help="mechanism, including Charge Blade Guard Point")
    add("--type", dest="category", help="one record type, e.g. field, study, fact, port, report")
    add("--native", action="store_true", help="browse the structural JPN inventory")
    add("--cross-reference", action="store_true", help="look up regional function starts and match grades")
    add("--status", choices=("confirmed", "partial", "unknown"), help="semantic coverage in --native")
    add("--tag", help="exact original structural tag, e.g. high_fan_in")
    add("--xref", type=int, help="one original reference number")
    add("--links", choices=("calls", "references", "pending", "reached", "none"), help="native graph to show")
    add("--direction", choices=("in", "out", "both"), help="native graph direction")
    add("--limit", type=int, default=12, help="page length per result list (1 to 1000)")
    add("--skip", type=int, default=0, help="skip rows in each result list")
    add("--related-skip", type=int, default=0, help="page through neighbors of the current result page")
    add("--details", action="store_true", help="include evidence and graph neighbors for a catalog ID")
    add("--list", dest="menu", choices=("systems", "components", "methods", "types", "series", "tags", "projects", "roles", "objects", "stages"))


def integrated(a):
    return route_select.enabled(a) or any(getattr(a, name) is not None for name in (
        "db", "address", "region", "owner", "offset", "component", "system", "method", "series",
        "search", "mechanic", "category", "status", "tag", "xref", "links", "direction", "menu", "project", "role", "stage"
    )) or a.cross_reference or a.native or a.details or a.skip or a.related_skip or (
        a.evidence and not a.evidence.startswith("EV-")
    ) or (a.stable_id and a.stable_id.startswith("mh4.fn.unknown.structural_high_fan_in_")) or (
        a.stable_id and not a.stable_id.startswith(
        ("mh4.fn.", "mh4.obj.", "mh4.move.", "mh4.de.", "mh4.field.", "map.", "kb.topic.", "EV")
    )) or (a.topic and a.topic.isdigit())


def parse_hex(s):
    if s is None:
        return None
    require(re.fullmatch(r"\+?(?:0[xX])?[0-9a-fA-F]{1,8}", s), "Expected a hexadecimal number")
    return int(s, 16)


def lookup(s, table, aliases=None):
    word = s.strip().casefold()
    if aliases and word in aliases:
        return aliases[word].split()
    for key, v in table.items():
        if (word == key.casefold() or word == v.casefold() or
                (word.isdigit() and key.isdigit() and int(word) == int(key))):
            return [key]
    raise ValueError(f"Unknown selection {s!r}. Check --list for the available choices.")


def listings(c, what):
    if what == "stages":
        return dict(c.execute("SELECT id,title FROM record WHERE kind='stage' ORDER BY length(id),id"))
    if what == "systems":
        return dict(db.enumerate_titles())
    if what == "components":
        return at.COMPONENTS
    if what == "methods":
        return at.METHODS
    if what == "objects":
        return dict(c.execute("SELECT id,title FROM record WHERE kind='group' ORDER BY title"))
    if what == "projects":
        return dict(c.execute("SELECT value,count(*) FROM tag WHERE axis='project' GROUP BY value ORDER BY value"))
    if what == "roles":
        return dict(c.execute("SELECT role,count(*) FROM placement GROUP BY role ORDER BY role"))
    if what == "tags":
        return at.ni.TAGS
    if what == "series":
        return sorted({r[0].split(".")[1] for r in c.execute("SELECT id FROM record WHERE kind='study'")})
    return dict(c.execute("SELECT kind,count(*) FROM record GROUP BY kind ORDER BY kind"))


def placeholders(items):
    return ",".join("?" for _ in items)


def resolve(c, a):
    """Find the single anchor for an address, alias, extent, exact claim or xref."""
    region = a.region or "jpn"
    addr = parse_hex(a.address)
    native = None
    clauses, args = [], []
    if a.stable_id:
        val = a.stable_id
        if re.fullmatch(r"J12-\d{1,5}", val, re.I):
            val = function_key(int(val[4:]))
        if re.fullmatch(r"J12-\d{5}|FUN_[A-Fa-f0-9]{8}", val, re.I):
            require(region == "jpn", "Native inventory IDs and aliases use the JPN address domain")
            found = c.execute("SELECT id,start FROM native WHERE id=? OR alias=?", (val.upper(), "FUN_"+val[4:].lower())).fetchone()
            require(found is not None, "Unknown native ID")
            native, addr = tuple(found)
        else:
            clauses.append("r.id=? COLLATE NOCASE")
            args.append(a.stable_id)
            rows = list(c.execute("SELECT DISTINCT address,native_id FROM placement "
                                  "WHERE region=? AND id=? COLLATE NOCASE", (region, a.stable_id)))
            if len(rows) == 1:
                addr, native = tuple(rows[0])
    elif addr is not None:
        if region == "jpn":
            owner = c.execute("SELECT id FROM native WHERE start=? OR ? BETWEEN start AND end LIMIT 1",
                              (addr, addr)).fetchone()
            if owner:
                native = owner[0]
        clauses.append("r.id IN (SELECT id FROM placement WHERE region=? AND address=?)")
        args.extend((region, addr))
    return region, addr, native, clauses, args


def tags(a):
    if a.stage:
        yield "stage", [a.stage]
    if a.component:
        yield "component", lookup(a.component, at.COMPONENTS, ALIASES)
    subject = a.system or (a.topic if a.topic and a.topic.isdigit() else None)
    if subject:
        yield "topic", lookup(subject, dict(db.enumerate_titles()))
    if a.project:
        yield "project", [a.project]
    if a.method:
        yield "method", lookup(a.method, at.METHODS)


def match_words(text, column, clauses, params):
    words = text.strip().casefold().split()
    require(1 <= len(words) <= 30, "Search requires 1 to 30 words")
    for word in words:
        clauses.append("instr(" + column + ",?)>0")
        params.append(word)


def normalized(column):
    """Only fixed SQL expressions enter this helper."""
    return "replace(replace(replace(replace(lower(" + column + "),' ',''),'.',''),'-',''),'_','')"


def contains_slug(column):
    return "instr(" + normalized(column) + ",?)>0"


def restrictions(a, clauses, args, *, within=None):
    for axis, values in tags(a):
        clauses.append(f"r.id IN (SELECT id FROM tag WHERE axis=? AND value IN ({placeholders(values)}))")
        args.extend([axis, *values])
    if a.topic and not a.topic.isdigit():
        require(a.topic in at.CLASSIC, "Unknown historical topic")
        clauses.append("instr(r.searchable,?)>0")
        args.append(a.topic)
    if a.grade:
        clauses.append("r.grade=?")
        args.append(a.grade)
    select_kind = a.category or a.kind
    if select_kind:
        kinds = [select_kind]
        if a.category in {"field", "object", "function"}:
            kinds.append(a.category + "s")
        clauses.append(f"r.kind IN ({placeholders(kinds)})")
        args.extend(kinds)
    if a.role or (a.region and not (a.address or a.stable_id)):
        where = []
        if a.role:
            where.append("role=?")
            args.append(a.role)
        if a.region or a.address:
            where.append("region=?")
            args.append(a.region or "jpn")
        if within is not None:
            where.append("native_id=?")
            args.append(within)
        elif a.address:
            where.append("address=?")
            args.append(parse_hex(a.address))
        match = "r.id IN (SELECT id FROM placement WHERE " + " AND ".join(where) + ")"
        if a.region and not a.role:
            match = "(" + match + " OR r.id IN (SELECT id FROM tag WHERE axis='offset_region' AND value=?))"
            args.append(a.region)
        clauses.append(match)
    if a.evidence:
        clauses.append("(r.id=? OR r.id IN (SELECT src FROM relation WHERE dst=?) "
                       "OR r.id IN (SELECT dst FROM relation WHERE src=?))")
        args.extend([a.evidence] * 3)
    if a.series:
        require(a.series in at.SERIES, "Unknown study series")
        clauses.append("instr(r.path,?)=1")
        args.append("research/" + a.series + "/")
    if a.category == "offset_map" and (a.offset is not None or a.owner):
        tests = []
        if a.region:
            tests.append("region=?")
            args.append(a.region)
        if a.offset is not None:
            tests.append("offset=?")
            args.append(parse_hex(a.offset))
        if a.owner:
            slug = re.sub(r"[ ._-]", "", a.owner.casefold())
            require(slug, "Provide a specific object name")
            tests.append("(" + contains_slug("owner") + " OR " +
                         contains_slug("json_extract(r.details,'$.base')") + ")")
            args.extend([slug] * 2)
        clauses.append("r.id IN (SELECT map FROM field_port WHERE " + " AND ".join(tests) + ")")
    elif a.offset is not None or a.owner:
        tests = []
        if a.offset is not None:
            tests.append("offset=?")
            args.append(parse_hex(a.offset))
        if a.owner:
            slug = re.sub(r"[ ._-]", "", a.owner.casefold())
            require(slug, "Provide a specific object name")
            # Groups cross project names, not bases. The original base and the
            # field expression are returned alongside every exact offset.
            match_group = ("SELECT id FROM record WHERE kind='group' AND " +
                           contains_slug("id || ' ' || title || ' ' || json_extract(details,'$.aliases')"))
            # A named owner takes priority over a suffix such as the end of SoundRequestRow.
            # Keep partial searches when the directory contains no exact spelling.
            owner = normalized("owner")
            direct = (owner + "=? OR (" + contains_slug("owner") + " AND NOT EXISTS "
                      "(SELECT 1 FROM layout WHERE " + owner + "=?))")
            tests.append("(" + direct + " OR id IN (SELECT src FROM relation "
                         "WHERE kind='layout group' AND dst IN (" + match_group + ")))")
            args.extend([slug] * 4)
        match = "r.id IN (SELECT id FROM layout WHERE " + " AND ".join(tests) + ")"
        if a.owner and a.offset is None:
            match = ("(" + match + " OR (r.kind IN ('object','objects') AND " +
                     contains_slug("r.id || ' ' || r.title") + ") OR r.id IN (" + match_group + ") OR "
                     "r.id IN (SELECT src FROM relation WHERE kind='layout group' AND dst IN (" +
                     match_group + ")))")
            args.extend([slug] * 3)
        clauses.append(match)
    for value in (a.search, a.text):
        if value is not None:
            match_words(value, "r.searchable", clauses, args)
    if a.mechanic:
        word = a.mechanic.strip().lower()
        if re.fullmatch(r"q[0-9]+", word):
            require(re.fullmatch(r"q(?:[1-9]|1[0-9]|2[0-5])", word), "QoL stages run from Q1 to Q25")
            clauses.append("r.id IN (SELECT id FROM tag WHERE axis='stage' AND value=?)")
            args.append(word.upper())
        elif word in ("gp", "guard point", "charge blade guard point", "charge blade gp", "cb gp"):
            clauses.append("(instr(r.path,'research/ring/')=1 OR instr(r.path,'research/guard/')=1 OR "
                           "r.id IN (SELECT id FROM tag WHERE axis='topic' AND value='07') AND "
                           "(r.id IN (SELECT id FROM tag WHERE axis='component' AND value IN ('01','02','03')) "
                           "OR instr(r.searchable,'guard point')>0 OR instr(r.searchable,' gp ')>0))")
        else:
            match_words(word, "r.searchable", clauses, args)


def paging(con, sql, terms, ordering, a, skip=None):
    n = con.execute("SELECT COUNT(*) " + sql, terms).fetchone()[0]
    rows = con.execute("SELECT * " + sql + " ORDER BY " + ordering + " LIMIT ? OFFSET ?",
                       [*terms, a.limit, a.skip if skip is None else skip]).fetchall()
    return n, rows


def show_native(row):
    data = dict(row)
    for k in ("inventory", "call_counts", "regional_entry", "name_review", "listing"):
        if data[k]:
            data[k] = json.loads(data[k])
    for col in ("start", "end"):
        data[col] = address(data[col])
    return data


def inventory(c, a, anchor):
    region, addr, native, clauses, args = anchor
    require(region == "jpn", "Full inventories are available only for JPN")
    require(not (a.xref is not None or a.evidence or a.offset or a.owner or a.mechanic or a.category
                 or a.kind or a.grade or a.topic or a.series or a.details), "Unsupported native filter")
    require(not (a.stable_id and not native), "Supply a native ID or alias with --native")
    clauses, args = [], []
    if addr is not None or a.stable_id:
        clauses.append("id=?")
        args.append(native)
    if a.role:
        clauses.append("id IN (SELECT native_id FROM placement WHERE role=?)")
        args.append(a.role)
    if a.status:
        clauses.append("status=?")
        args.append(a.status)
    if a.tag:
        require(a.tag in at.ni.TAGS, "Unknown structural tag")
        clauses.append("instr(';'||json_extract(inventory,'$.structural_tags')||';',?)>0")
        args.append(";" + a.tag + ";")
    for axis, values in tags(a):
        clauses.append("id IN (SELECT p.native_id FROM placement p JOIN tag t USING(id) "
                       f"WHERE p.role!='review' AND t.axis=? AND t.value IN ({placeholders(values)}))")
        args.extend([axis, *values])
    for text in (a.search, a.text):
        if text:
            match_words(text, "lower(inventory||' '||coalesce(name,''))", clauses, args)
    sql = "FROM native" + (" WHERE " + " AND ".join(clauses) if clauses else "")
    n, rows = paging(c, sql, args, "id", a)
    return {"total": n, "native": [show_native(r) for r in rows], "skip": a.skip}


def expand(c, row):
    key = row["id"]
    values = {"id": key, "kind": row["kind"], "title": row["title"], "grade": row["grade"],
              "path": row["path"], "details": json.loads(row["details"])}
    for name, v in c.execute("SELECT axis,value FROM tag WHERE id=? ORDER BY axis,value", (key,)):
        values.setdefault(name + "s", []).append(v)
    where = list(c.execute("SELECT * FROM placement WHERE id=? ORDER BY region,address,role", (key,)))
    if where:
        values["locations"] = [{**dict(r), "address": address(r["address"])} for r in where]
    layout = list(c.execute("SELECT owner,offset,expression,storage FROM layout WHERE id=?", (key,)))
    if layout:
        values["layout"] = [dict(r) for r in layout]
    return values


def neighbors(c, keys, a):
    """One explicit step only. Returning a neighbor does not confirm its claim."""
    if not keys:
        return {"total": 0, "items": []}
    # Use a single array parameter even on SQLite builds with low variable limits.
    sql = """FROM (
        SELECT 'out' AS direction,src AS anchor,kind AS link,dst AS other
        FROM relation WHERE src IN (SELECT value FROM json_each(?))
        UNION ALL
        SELECT 'in',dst,kind,src FROM relation WHERE dst IN (SELECT value FROM json_each(?))
        ) links JOIN (SELECT id,kind,title,grade,path FROM record) records ON other=id"""
    order = """CASE WHEN link IN ('corrects','replaces','clarifies','rejects','write','read','member','write site')
                THEN 0 WHEN link IN ('source','evidence','discusses','cites') THEN 2 ELSE 1 END,
               other,link,direction,anchor"""
    n, rows = paging(c, sql, [json.dumps(sorted(keys))] * 2, order, a, a.related_skip)
    items = [dict(v) for v in rows]
    if items:
        positions = {}
        for item in c.execute("SELECT * FROM placement WHERE id IN (SELECT value FROM json_each(?)) "
                              "ORDER BY id,region,address,role", (json.dumps([r["other"] for r in items]),)):
            positions.setdefault(item["id"], []).append({**dict(item), "address": address(item["address"])})
        for item in items:
            if item["other"] in positions:
                item["locations"] = positions[item["other"]]
    return {"total": n, "skip": a.related_skip, "items": items}


def records(c, a, anchor):
    region, addr, native, clauses, args = anchor
    out = {"skip": a.skip}
    if addr is not None:
        out.update(region=region, address=address(addr))
    if native:
        out["native"] = [show_native(c.execute("SELECT * FROM native WHERE id=?", (native,)).fetchone())]
        if a.stable_id and re.fullmatch(r"J12-\d+|FUN_[0-9a-f]{8}", a.stable_id, re.I):
            clauses.append("r.id IN (SELECT id FROM placement WHERE native_id=?)")
            args.append(native)
    if a.xref is not None:
        require(not any((a.stage, a.component, a.system, a.method, a.project, a.series, a.role,
                         a.owner, a.mechanic, a.category, a.kind, a.topic, a.evidence, a.search,
                         a.text, a.grade, a.offset is not None, a.related_skip)),
                "Use --xref on its own. Evidence and record filters apply to catalog searches.")
        return out
    restrictions(a, clauses, args)
    sql = "FROM record r" + (" WHERE " + " AND ".join(clauses) if clauses else "")
    order = """CASE WHEN r.kind='group' THEN -1 WHEN r.kind='study' THEN 0 WHEN r.kind='guide' THEN 1
               WHEN r.kind='regional' THEN 2 WHEN r.kind='port' THEN 3
               WHEN r.kind IN ('source','alias','evidence') THEN 6 WHEN r.kind='fact' THEN 7
               WHEN r.kind='report' THEN 8 ELSE 4 END,r.id"""
    n, page = paging(c, sql, args, order, a)
    out.update(total=n, results=[expand(c, r) for r in page])
    keys = {r["id"] for r in page}
    if native and a.address:
        # A role must belong to this function. The exact address belongs only to the first list.
        near_clauses = ["r.id IN (SELECT id FROM placement WHERE native_id=?)",
                        "r.id NOT IN (SELECT id FROM placement WHERE region=? AND address=?)"]
        near_args = [native, region, addr]
        restrictions(a, near_clauses, near_args, within=native)
        stmt = "FROM record r WHERE " + " AND ".join(near_clauses)
        other, nearby = paging(c, stmt, near_args, order, a)
        out["same_extent"] = {"total": other, "items": [expand(c, r) for r in nearby]}
        keys.update(r["id"] for r in nearby)
    if a.stable_id or a.address or a.offset is not None or a.owner or a.details or a.related_skip:
        out["related"] = neighbors(c, keys, a)
    return out


def edges(c, a, anchor, w):
    region, addr, native, _, _ = anchor
    if a.links == "none":
        return None
    if region != "jpn":
        require(not (a.links or a.direction or a.xref is not None), "The reference graph is JPN only")
        return None
    if addr is None and a.xref is None:
        require(not a.links and not a.direction, "Graph lookup needs one address, native ID or xref")
        return None
    mode = a.links or ("calls" if native else "references")
    if w:
        c.executemany("INSERT INTO xref VALUES (?,?,?,?,?,?,?,?,?)",
                      db.graph_subset(w, native, addr, a.xref))
    if a.xref is not None:
        tests, params = ["x.xref=?"], [a.xref]
    else:
        cols = []
        if a.direction != "out":
            cols.append(("dst", "target"))
        if a.direction != "in":
            cols.append(("src", "site"))
        tests, params = [], []
        if native and mode == "calls":
            tests.append("(" + " OR ".join(f"x.{p}=?" for p, _ in cols) + ")")
            params.extend([native] * len(cols))
        elif native and not a.address:
            tests.append("(" + " OR ".join(f"x.{p}=?" for p, _ in cols) + ")")
            params.extend([native] * len(cols))
        else:
            tests.append("(" + " OR ".join(f"x.{p}=?" for _, p in cols) + ")")
            params.extend([addr] * len(cols))
        if mode == "calls":
            tests.append("x.relation IN ('link','link_if','exchange') AND x.outcome='match'")
        elif mode == "pending":
            tests.append("x.outcome IN ('unknown','different target')")
    base = "path_call" if mode == "reached" else "xref"
    sql = f"FROM {base} x LEFT JOIN ai_review ar USING(xref) WHERE " + " AND ".join(tests)
    n, page = paging(c, sql, params, "x.site" if mode == "reached" else "x.xref", a)
    result = []
    for row in page:
        item = {k: v for k, v in dict(row).items() if v is not None}
        for name in ("site", "target", "other_target"):
            if name in item:
                item[name] = address(item[name])
        if item.get("xref") and mode != "reached":
            import extra_graph
            extra_graph.review(c, item)
        result.append(item)
    return {"selection": "xref" if a.xref is not None else mode, "total": n, "items": result}


def cross_reference(c, a):
    """Only exact entry addresses participate. Never transfer a whole Japanese range."""
    permitted = {"cross_reference", "region", "address", "stable_id", "grade", "search",
                 "limit", "skip", "details", "db", "json"}
    unsupported = [k for k, v in vars(a).items() if k not in permitted and v not in (None, False, 0)]
    require(not unsupported, "Unsupported cross-reference filter: " + ", ".join(unsupported))
    region = a.region or "jpn"
    require(region in ("jpn", "usa", "eur"), "Unexpected address region")
    where, params = [], []
    if a.address is not None:
        where.append(region + "=?")
        params.append(parse_hex(a.address))
    elif region != "jpn":
        where.append(region + " IS NOT NULL")
    if a.stable_id is not None:
        token = a.stable_id
        if re.fullmatch(r"J12-\d{1,5}", token, re.I):
            where.append("id=?")
            params.append(function_key(int(token[4:])))
        elif re.fullmatch(r"FUN_[0-9A-Fa-f]{8}", token, re.I):
            where.append("alias=?")
            params.append("FUN_" + token[4:].lower())
        else:
            raise ValueError("Use a Japanese J12 ID or FUN_ alias in the cross-reference")
    if a.grade:
        require(a.grade in ("A", "B", "C", "U"), "Entry comparisons use A, B, C or U")
        where.append("grade=?")
        params.append(a.grade)
    if a.search is not None:
        match_words(a.search, "lower(id||' '||alias||' '||coalesce(role,'')||' '||"
                    "coalesce(authority,'')||' '||basis)", where, params)
    source = " FROM function_cross_reference" + (" WHERE " + " AND ".join(where) if where else "")
    total = c.execute("SELECT count(*)" + source, params).fetchone()[0]
    output = []
    for row in c.execute("SELECT *" + source + " ORDER BY id LIMIT ? OFFSET ?", [*params, a.limit, a.skip]):
        item = dict(row)
        for name in ("jpn", "usa", "eur", "jpn_slot"):
            if item[name] is not None:
                item[name] = address(item[name])
        if a.details:
            item["reference_links"] = [
                function_table.link(kind, item[field])
                for kind, field in ((item["dc_table"], "dc_line"), ("eur", "dc_eur_line"),
                                    ("symbol", "dc_symbol_line")) if item[field]]
        output.append(item)
    return {"total": total, "skip": a.skip, "region": region, "cross_reference": output}


def show_entries(result):
    print(f'{counted(result["total"], "match")}. Skipped {result["skip"]}. '
          'A reviewed, B strong inference, C candidate, U open.')
    for x in result["cross_reference"]:
        print(x["id"], "[" + x["grade"] + "]", "JPN", x["jpn"], "USA", x["usa"] or "-",
              "EUR", x["eur"] or "-", x["role"] or x["alias"])
        print("  ", x["basis"], x["authority"] or "")
        if "reference_links" in x:
            for name in ("prefix_usa", "prefix_eur", "callers", "incoming_xref", "outgoing_xref",
                         "jump_xref", "jpn_slot", "dc_table", "dc_mode"):
                if x[name] is not None:
                    print("  ", name, x[name])
            for link in x["reference_links"]:
                print("  ", link)


def run(c, a, w=None):
    require(0 < a.limit <= 1000 and min(a.skip, a.related_skip) >= 0, "Use a positive limit up to 1000 and a nonnegative skip")
    require(sum(v is not None for v in (a.address, a.xref, a.stable_id)) <= 1,
            "Choose only one of --address, --id and --xref")
    if route_select.enabled(a):
        return route_report.run(c,a,w)
    if a.cross_reference:
        return cross_reference(c, a)
    require(not (a.xref is not None and (a.links or a.direction or a.region not in (None, "jpn"))),
            "An xref already identifies one JPN reference")
    require(not (a.category and a.kind), "Use either --kind or --type")
    require(not (a.topic and a.system), "Use either --topic or --system")
    for value, choices in ((a.role, "roles"), (a.project, "projects"), (a.category, "types")):
        if value:
            require(value in listings(c, choices), f"Unknown {value}. See --list {choices}.")
    if a.xref is not None:
        require(1 <= a.xref <= at.ni.XREF_COUNT, "No such cross-reference")
    if a.menu:
        return {a.menu: listings(c, a.menu)}
    anchor = resolve(c, a)
    if a.native or a.status or a.tag:
        result = inventory(c, a, anchor)
    else:
        result = records(c, a, anchor)
    graph = edges(c, a, anchor, w)
    if graph is not None:
        result["graph"] = graph
    return result


def counted(n, word):
    return f"{n} {word}" + ("" if int(n) == 1 else "es" if word == "match" else "s")


def display(result):
    if 'route' in result:
        route_report.display(result)
        return
    if "cross_reference" in result:
        show_entries(result)
        return
    if "total" not in result and "graph" not in result:
        for key, values in result.items():
            if isinstance(values, dict):
                for k, v in values.items():
                    print(k, v)
            else:
                print("\n".join(values))
        return
    if "address" in result:
        print(result["region"].upper(), result["address"])
    for v in result.get("native", []):
        print(v["id"], v["alias"], v["start"], v["end"], v["status"], v["name"] or "")
        if v["name_review"]:
            print("   Naming limit", v["name_review"]["limit"])
        profile = v["listing"]
        print(f'   Indexed rows  {v["inventory"]["instruction_count"]} including '
              f'{counted(profile["data_markers"], "data label")}. '
              f'Only in the listing  {profile["listing_only"]}.')
        if profile["after_end"]:
            print("   Listing rows beyond the recorded end", profile["after_end"])
        if profile["first_db_delta"]:
            print("   First indexed row starts after the entry by", profile["first_db_delta"], "bytes.")
        deg = v["call_counts"]
        print(f'   Matched calls  {deg["matched_out"]} outgoing, {deg["matched_in"]} incoming')
        print(f'   Distinct functions  {counted(deg["callees"], "callee")}, {counted(deg["callers"], "caller")}')
        if v["regional_entry"]:
            mapping = v["regional_entry"]
            print("   Entry USA", mapping["usa"], "EUR", mapping["eur"], "via", mapping["authority"])
        elif len(result.get("native", [])) == 1:
            print("   No reviewed entry pair. Use --cross-reference --id", v["id"], "for candidates.")
        if v["inventory"]["range_status"] != "listed":
            print("  Preserve the historical endpoints. The interval is invalid.")
    if "total" in result:
        print(f'{counted(result["total"], "match")}. Skipped {result["skip"]}.')
    for label, rows in (("Records", result.get("results")),
                        ("Other locations in the same original extent", result.get("same_extent", {}).get("items"))):
        if not rows:
            continue
        if label == "Records":
            print(label)
        else:
            print(label, f'({counted(result["same_extent"]["total"], "match")})')
        for r in rows:
            print(f'  {r["id"]} [{r["grade"] or "-"}] {r["title"]}  ({r["path"]})')
            d = r["details"]
            for k in ("claim", "correction", "review_note", "meaning", "method", "scope", "platform_scope", "limits",
                      "readers", "writers", "sources", "revision", "aliases", "group"):
                if d.get(k):
                    print(f"    {k}  {d[k]}")
            offsets = d if r["kind"] == "offset_map" else d.get("regional_offsets")
            if offsets:
                print("   ", offsets["base"], offsets["domain"],
                      *(reg.upper() + " " + offsets[reg] for reg in at.REGIONS))
            for slot in r.get("layout", []):
                print("   ", slot["owner"], slot["expression"], slot["storage"])
            for loc in r.get("locations", []):
                print("   ", loc["region"].upper(), loc["address"], loc["role"],
                      loc["native_id"] or "", loc["position"])
    related = result.get("related", {})
    if related.get("total"):
        print(f'Related records  {related["total"]}. Skipped {related.get("skip", 0)}.')
    for row in related.get("items", []):
        print("  ", row["anchor"], row["direction"], row["link"], row["other"], row["title"])
        if row["link"] in ("read", "write", "access", "write site"):
            for loc in row.get("locations", []):
                print("    ", loc["region"].upper(), loc["address"], loc["native_id"] or "")
    if "graph" in result:
        g = result["graph"]
        print(f'{g["selection"]}  {counted(g["total"], "reference")}')
        for row in g["items"]:
            print("  ", row.get("xref", "+"), row.get("src", "-"), row["site"], row["relation"],
                  row["target"], row.get("dst", "-"), row.get("outcome", ""), row.get("other_target", ""))
            for tag in ("review", "path"):
                if tag in row:
                    item = row[tag]
                    print("    ", tag, item.get("finding", item.get("result")), item.get("mode", ""),
                          item.get("target", ""), item.get("alternative", ""), item["note"])
