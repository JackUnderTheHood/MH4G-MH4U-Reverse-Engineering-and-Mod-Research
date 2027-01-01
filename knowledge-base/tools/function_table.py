"""Read and check the public JPN to USA/EUR entry cross-reference."""
from __future__ import annotations

from collections import Counter
import json
import re

import native_index as ni
import regional_evidence as reach
import actor_probes as actors
import entry_checks
import class_directory
import type_methods
import resource_evidence as resources
from native_index import ROOT, STRUCTURE, address, records, require
from entry_match import BASE, CAP, RODATA, TEXT_END

HOME = ROOT / "regional/cross-reference"
SOURCES = HOME / "sources.json"
PART = 3500
HEADER = ("id alias jpn usa eur grade authority basis prefix_usa prefix_eur callers incoming_xref "
          "outgoing_xref jump_xref jpn_slot dc_table dc_mode dc_line dc_eur_line dc_symbol_line role").split()
METHODS = {"prefix", "context", "caller", "slot", "callee", "sequence", "jump", "reach", "windows", "sites", "resource", "actor", "experiment", "reorder", "startup", "initializer", "factory", "constructor"}
HOLDS = {"reversed", "outside-text", "no-pair", "conflict", "collision", "order", "dc-conflict"}
DC_PATHS = {"main": "config/functions.tsv", "extra": "config/extra_entries.txt",
            "eur": "config/shifts/eur_v110.txt", "symbol": "config/symbols.txt"}
REFERENCE = "https://github.com/CompaLarios18/MH4UltimateDC"
REVISION = "68251476c441ef0c716967b8345f1b89988dc3c8"
# Inclusive physical line numbers in the pinned upstream files, including their headers in the count.
DC_LINES = {"main": (3, 31411), "extra": (4, 600), "eur": (6, 80), "symbol": (4, 181)}
DC_STATS = {"main": 31409, "extra": 597, "intervals": 75, "main_in_gap": 43,
            "extra_in_gap": 2, "main_outside_text": 2}


def link(kind, line):
    return f"{REFERENCE}/blob/{REVISION}/{DC_PATHS[kind]}#L{line}"


def sources():
    meta = json.loads(SOURCES.read_text(encoding="utf8"))
    require((meta["repository"], meta["revision"]) == (REFERENCE, REVISION), "Unexpected reference revision")
    require(set(meta["files"]) == set(DC_PATHS.values()) | {"config/versions.json"} and
            all(re.fullmatch("[0-9a-f]{64}", h) for h in meta["files"].values()), "Invalid reference inputs")
    targets = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))
    require(set(meta["profiles"]) == set(targets), "Missing regional build")
    for region, profile in meta["profiles"].items():
        target = targets[region]
        require((profile["program_id"], profile["project_update"], profile["sha256"], BASE) ==
                (target["title_id"], target["update"], target["code_sha256"], int(target["image_base"], 16)),
                f"Profile mismatch for {region}")
    return meta


def shard_names():
    for low in range(1, ni.NATIVE_COUNT + 1, PART):
        yield f"{low:05d}-{min(low + PART - 1, ni.NATIVE_COUNT):05d}.tsv"


def grade(methods, span, callers, verified_reference):
    """The same call can support caller and context. Count that evidence once."""
    if verified_reference and span >= 16:
        if {"prefix", "callee"} & methods and (callers or "slot" in methods):
            return "B"
        if "reach" in methods or callers >= 2 or (callers and "slot" in methods):
            return "B"
    return "C"


def summary(data):
    assigned = [r for r in data if r["usa"]]
    return {
        "jpn": len(data), "paired": len(assigned),
        "grades": dict(Counter(r["grade"] for r in data)),
        "withheld": dict(Counter(r["basis"] for r in data if not r["usa"])),
        "named": dict(Counter(r["grade"] for r in data if r["role"])),
        "methods": dict(Counter(x for r in assigned for x in r["basis"].split("+"))),
        "dc_usa": dict(Counter(r["dc_table"] for r in assigned)),
        "dc_modes": dict(Counter(r["dc_mode"] for r in assigned if r["dc_mode"])),
        "dc_eur_intervals": sum(bool(r["dc_eur_line"]) for r in assigned),
        "dc_symbol_links": sum(bool(r["dc_symbol_line"]) for r in assigned),
    }


def confirmed(data):
    rows = [r for r in data if r["grade"] == "A"]
    text = ["# Confirmed regional entries", "",
            "Each row identifies a function start. Its Japanese role may describe only part of the function. "
            "The US link opens the corresponding reference row. The European link opens the comparison interval. "
            "For the independent study, look up an authority ID in the [research index](../../tools/README.md).",
            "", "[All rows and confidence levels](README.md) · [Original evidence](../entries.tsv)", "",
            "| ID | JPN v1.2 | USA | EUR | Japanese role | Authority |",
            "| --- | --- | --- | --- | --- | --- |"]
    intervals = {}
    for r in rows:
        us = link(r["dc_table"], r["dc_line"])
        eu = "interval-" + r["dc_eur_line"]
        intervals[eu] = link("eur", r["dc_eur_line"])
        role = r["role"].replace("|", r"\|") or "Open"
        text.append(f'| {r["id"]} | {r["jpn"]} | [{r["usa"]}]({us}) | [{r["eur"]}][{eu}] | '
                    f'{role} | {r["authority"].replace(";", ", ")} |')
    text += ["", *[f"[{k}]: {v}" for k,v in sorted(intervals.items())]]
    return ("\n".join(text) + "\n").encode()


def named(data):
    """Link every documented Japanese role to its original evidence and mapping grade."""
    names = {r["id"]: r["authority"] for r in records(STRUCTURE / "names.tsv")}
    lines = ["# Japanese roles and regional entry candidates", "",
             "Search this page by name, address or ID. The grade applies to the address comparison. "
             "A Japanese role has its own evidence in the [names table](../../functions/names.tsv). "
             "Read the Japanese evidence before applying that interpretation to a Western build.",
             "", "**A** reviewed · **B** strong inference · **C** candidate · **U** open",
             "", "[All entries and methods](README.md) · [Reviewed mappings](confirmed.md)", ""]
    for letter, title in (("A", "Reviewed"), ("B", "Strong inferences"), ("C", "Candidates"), ("U", "Open")):
        selected = [r for r in data if r["role"] and r["grade"] == letter]
        if not selected:
            continue
        lines.extend([f"## {title} ({len(selected)})", "",
                      "| Japanese role | ID | JPN | USA | EUR | Map grade | Role evidence |",
                      "| --- | --- | --- | --- | --- | --- | --- |"])
        for r in selected:
            role = r["role"].replace("|", r"\|")
            lines.append(f'| {role} | {r["id"]} | {r["jpn"]} | {r["usa"] or "—"} | {r["eur"] or "—"} | '
                         f'{letter} | {names[r["id"]].replace(";", ", ")} |')
        lines.append("")
    return "\n".join(lines).encode()


def rows(folder=HOME):
    for name in shard_names():
        yield from records(folder / name)


def validate_row(r, identity, reviewed, role, seen):
    key, alias, jp, end = identity[:4]
    require((r["id"], r["alias"], r["jpn"], r["role"]) == (key, alias, jp, role),
            f"Entry order, alias or role mismatch at {key}")
    start = int(jp, 16)
    require((r["grade"] == "A") == bool(reviewed), f"Unsupported confirmation at {key}")
    if reviewed:
        require(all(r[k] == reviewed[k] for k in ("jpn", "usa", "eur", "authority")),
                f"Changed reviewed entry at {key}")
    else:
        require(not r["authority"], f"Unexpected authority at {key}")
    if r["grade"] == "U":
        reason = ("reversed" if start > int(end, 16) else "outside-text" if start >= TEXT_END[0] else None)
        require(r["basis"] in HOLDS and (reason == r["basis"] if reason else
                r["basis"] not in ("reversed", "outside-text")) and
                not any(r[field] for field in ("usa", "eur", *HEADER[8:-1])),
                f"Unknown entry has evidence cells or wrong hold at {key}")
        return
    require(BASE <= start < TEXT_END[0] and start <= int(end, 16), f"Non-code JPN entry at {key}")
    methods = set(r["basis"].split("+"))
    require(methods <= METHODS and r["basis"] == "+".join(sorted(methods)), f"Bad methods at {key}")
    for side, region in enumerate(("usa", "eur"), 1):
        value = int(r[region], 16)
        require(BASE <= value < TEXT_END[side] and value % 2 == 0 and r[region] == address(value)
                and value not in seen[region], f"Invalid or repeated {region} start at {key}")
        seen[region].add(value)
        size = int(r["prefix_" + region])
        require(0 <= size <= min(CAP, int(end, 16) + 4 - start, TEXT_END[0] - start,
                                  TEXT_END[side] - value) and size % 4 == 0, f"Bad prefix at {key}")
    span = min(int(r["prefix_usa"]), int(r["prefix_eur"]))
    if "prefix" in methods:
        require(span >= 24, f"Short prefix at {key}")
    incoming = bool(methods & {"caller", "context"})
    callers = int(r["callers"])
    require((callers > 0) == incoming == bool(r["incoming_xref"]) and callers >= 0 and
            bool(r["outgoing_xref"]) == bool(methods & {"callee", "sequence"}) and
            bool(r["jump_xref"]) == ("jump" in methods) and bool(r["jpn_slot"]) == ("slot" in methods),
            f"Inconsistent witness at {key}")
    if r["jpn_slot"]:
        slot = int(r["jpn_slot"], 16)
        require(RODATA[0][0] <= slot < RODATA[0][1] and slot % 4 == 0, f"Bad pointer slot at {key}")
    listed = r["dc_table"] in ("main", "extra")
    require((listed or r["dc_table"] == "absent") and listed == bool(r["dc_line"]),
            f"Reference row mismatch at {key}")
    for name, group in (("dc_line", r["dc_table"]), ("dc_eur_line", "eur"), ("dc_symbol_line", "symbol")):
        if r[name]:
            lo, hi = DC_LINES[group]
            require(r[name].isdigit() and lo <= int(r[name]) <= hi, f"Bad source link at {key}")
    if listed:
        place = r["dc_table"], r["dc_line"]
        require(place not in seen["dc"], f"Repeated reference row at {key}")
        seen["dc"].add(place)
    require((r["dc_mode"] in ("arm", "thumb")) if listed else not r["dc_mode"], f"Bad code mode at {key}")
    mode = "thumb" if "startup" in methods else "arm"
    reference = r["dc_table"] == "main" and r["dc_mode"] == mode and bool(r["dc_eur_line"])
    if "startup" in methods:
        require(reviewed and reference and "prefix" in methods and span >= 24,
                "Startup requires a separate Thumb execution and reference")
    expected = "A" if reviewed else grade(methods, span, callers, reference)
    require(expected == r["grade"] and (not reviewed or reference), f"Incorrect match grade at {key}")


def reorder_sites(data, moves):
    """Bind every extra witness to distinct original calls and independently anchored owners."""
    expected = {r["id"] for r in data if "reorder" in r["basis"].split("+")}
    require(isinstance(moves,dict) and set(moves)==expected,"Missing or extra reordering proof")
    if not moves:
        return {}
    ends = {v[0]:int(v[3],16)+4 for v in ni.lines(STRUCTURE,"inventory")}
    lookup = {row["id"]:row for row in data}
    wanted = {}
    for key,meta in moves.items():
        target = lookup[key]
        require(meta["previous"]=="order" and meta["shape"] in ("prefix","dispatch") and
                target["dc_table"]=="main" and target["dc_mode"]=="arm" and target["dc_eur_line"]
                and "context" in target["basis"].split("+"),"Bad reordering context at "+key)
        span = meta["span"]
        require(type(span) is int and 48<=span<=min(CAP,ends[key]-int(target["jpn"],16)) and span%4==0
                and all(BASE<=int(target[reg],16)<=n-span and int(target[reg],16)%4==0
                        for reg,n in zip(("jpn","usa","eur"),TEXT_END))
                and ((meta["shape"]=="prefix" and "prefix" in target["basis"].split("+")
                      and span==min(int(target["prefix_usa"]),int(target["prefix_eur"])))
                     or (meta["shape"]=="dispatch" and span>=120)),"Invalid reordering span at "+key)
        sites = meta["sites"]
        require(len(sites)>=2 and sites==sorted(sites)
                and all(len({row[i] for row in sites})==len(sites) for i in (0,2,3,4))
                and (len({row[1] for row in sites})>=2 or (span>=96 and meta["shape"]=="prefix")),
                "Missing distinct call sites at "+key)
        for number,owner,jp,us,eu in sites:
            anchor = lookup[owner]
            offset = int(jp,16)-int(anchor["jpn"],16)
            require(type(number) is int and number>0 and number not in wanted and owner not in expected and
                    "prefix" in anchor["basis"].split("+") and anchor["dc_table"]=="main" and
                    anchor["dc_mode"]=="arm" and anchor["dc_eur_line"] and
                    min(int(anchor["prefix_usa"]),int(anchor["prefix_eur"]))>=48 and
                    12<=offset and int(jp,16)+12<=ends[owner] and
                    all(BASE+12<=int(a,16)<=n-12 and int(a,16)%4==0 and
                        a==address(int(anchor[reg],16)+offset)
                        for reg,a,n in zip(("jpn","usa","eur"),(jp,us,eu),TEXT_END)),
                    "Invalid reordering caller at "+key)
            wanted[number] = (str(ni.parse_id(owner)),jp,target["jpn"],str(ni.parse_id(key)))
    return wanted


def validate_witnesses(data, moves=None):
    additional = reorder_sites(data, {} if moves is None else moves)
    wanted, jumps = {}, {}
    for i, r in enumerate(data, 1):
        if r["jump_xref"]:
            key = int(r["jump_xref"])
            require(key not in jumps, "Repeated jump witness")
            jumps[key] = str(i)
        for field, position in (("incoming_xref", 4), ("outgoing_xref", 1)):
            if r[field]:
                number = int(r[field])
                slots = wanted.setdefault(number, {})
                require(position not in slots, f"Duplicate {field} witness {number}")
                slots[position] = str(i)
    excluded = {int(r["xref"]) for r in records(STRUCTURE / "transfer-exceptions.tsv")}
    for row in ni.lines(STRUCTURE, "references"):
        number = int(row[0])
        if number in additional:
            require(number not in excluded and row[5] in ni.LINK and
                    tuple(row[1:5])==additional.pop(number),f"Invalid reordering witness {number}")
        if number in jumps:
            require(row[5] == "jump" and row[1] and row[1] != row[4] == jumps.pop(number) and
                    data[int(row[4]) - 1]["jpn"] == row[3], f"Invalid jump witness {number}")
        if number in wanted:
            require(row[5] in ni.LINK and row[1] and row[4] and row[1] != row[4] and number not in excluded
                    and data[int(row[4]) - 1]["jpn"] == row[3] and
                    all(row[col] == key for col, key in wanted.pop(number).items()),
                    f"Invalid Japanese direct-call witness {number}")
    require(not wanted and not jumps and not additional, "Missing Japanese cross-reference witness")


def check_types(data, offers):
    """A table slot alone is not an execution witness. Validate the whole recovered class route."""
    for row in data:
        selected = set(row["basis"].split("+")) & {"startup","initializer","factory"}
        route = offers.get(int(row["jpn"],16))
        require(selected == ({route[1]} if route else set()), "Missing or extra type witness at " + row["id"])
        if route:
            require(all(row[reg] == address(loc) for reg,loc in zip(("jpn","usa","eur"),route[0],strict=True)),
                    "Type witness displaced a regional entry")
            mode = "thumb" if route[1]=="startup" else "arm"
            eligible = row["dc_mode"]==mode and row["dc_table"]=="main" and bool(row["dc_eur_line"])
            require(row["grade"]==("A" if eligible else "C"), "Class grade contradicts reference coverage")


def check_constructors(data, offers):
    expected = set(offers)
    for row in data:
        pc = int(row["jpn"],16)
        observed = "constructor" in row["basis"].split("+")
        if pc not in offers:
            require(not observed, "Unexpected constructor witness")
            continue
        expected.remove(pc)
        if row["id"]=="J12-03654":
            # The US start has no European reference interval. Keep all three observations separately.
            require(not observed and not row["usa"] and not row["eur"] and row["grade"]=="U",
                    "A missing interval cannot certify a map")
            continue
        require(observed and row["grade"]=="A" and row["dc_table"]=="main" and row["dc_mode"]=="arm" and
                row["dc_eur_line"] and tuple(int(row[g],16) for g in ("jpn","usa","eur"))==offers[pc][0], "Constructor coverage changed")
    require(not expected, "A constructor is missing from the Japanese index")


def check(folder=HOME):
    sources()
    seen = {k: set() for k in ("usa", "eur", "dc")}
    reviewed = {r["native_id"]: r for r in records(ROOT / "regional/entries.tsv")}
    roles = {r["id"]: r["preferred_name"] for r in records(STRUCTURE / "names.tsv")}
    require(sorted(p.name for p in folder.glob("*.tsv")) == list(shard_names()), "Unexpected entry shards")
    data = []
    for path in shard_names():
        part = list(records(folder / path))
        require(len(part) == min(PART, ni.NATIVE_COUNT - len(data)) and
                all(list(r) == HEADER and None not in r.values() for r in part), f"Broken shard {path}")
        data.extend(part)
    reach.check()
    offers = reach.Evidence().proposals()
    resource_entries = resources.proposals()
    actor_entries = actors.proposals()
    checks = entry_checks.proposals()
    for row, ident in zip(data, ni.lines(STRUCTURE, "inventory"), strict=True):
        extra = set(row["basis"].split("+")) & {"reach", "windows", "sites"}
        for method,entries in (("actor",actor_entries),("experiment",checks)):
            experiment = entries.get(int(row["jpn"],16))
            require((method in row["basis"].split("+")) == bool(experiment) and
                    (not experiment or (row["grade"] == "A" and experiment[0] == reach.keys(row))),
                    "Independent replay changed at " + row["id"])
        if row["usa"]:
            offer = offers.get(int(row["jpn"],16))
            expect = {offer[1]} if offer and offer[0] == reach.keys(row) else set()
            require(extra == expect, "Path witness changed at " + row["id"])
            resource = resource_entries.get(int(row["jpn"],16))
            require(("resource" in row["basis"].split("+")) ==
                    bool(resource and resource[0] == reach.keys(row)), "Resource witness changed at " + row["id"])
        validate_row(row, ident, reviewed.get(ident[0]), roles.get(ident[0], ""), seen)
    info = json.loads((folder / "summary.json").read_text(encoding="utf8"))
    validate_witnesses(data,info.get("reordered",{}))
    check_types(data,class_directory.proposals())
    check_constructors(data,type_methods.validate(data))
    result = summary(data)
    require(info["reference"] == DC_STATS, "Unexpected upstream reference counts")
    require(info["rows"] == result and len(reviewed) == result["grades"]["A"]
            and len(roles) == sum(result["named"].values()), "Cross-reference counts have changed")
    require(info["sha256"] == {p: ni.file_hash(folder / p) for p in (*shard_names(), "confirmed.md", "named.md")}
            and info["sources_sha256"] == ni.file_hash(SOURCES), "Regional table receipts changed")
    require((folder / "confirmed.md").read_bytes() == confirmed(data), "Regenerate the reviewed list")
    require((folder / "named.md").read_bytes() == named(data), "Regenerate the named list")
    return result


def install(db):
    """Keep inferred locations outside the reviewed regions view and placement table."""
    db.execute("""CREATE TABLE function_cross_reference(
        id TEXT PRIMARY KEY, alias TEXT NOT NULL UNIQUE, jpn INTEGER NOT NULL UNIQUE,
        usa INTEGER UNIQUE, eur INTEGER UNIQUE, grade TEXT NOT NULL,
        authority TEXT, basis TEXT NOT NULL, prefix_usa INTEGER, prefix_eur INTEGER,
        callers INTEGER, incoming_xref INTEGER, outgoing_xref INTEGER, jump_xref INTEGER, jpn_slot INTEGER,
        dc_table TEXT, dc_mode TEXT, dc_line INTEGER, dc_eur_line INTEGER, dc_symbol_line INTEGER, role TEXT,
        CHECK(grade IN ('A','B','C','U')), CHECK((usa IS NULL)=(eur IS NULL)),
        CHECK((grade='U')=(usa IS NULL)), CHECK((grade='A')=(authority IS NOT NULL)))""")
    fields = tuple(r[1] for r in db.execute("PRAGMA table_info(function_cross_reference)"))
    require(list(fields) == HEADER, "Entry table schema mismatch")

    def values():
        for row in rows():
            for name in ("jpn", "usa", "eur", "jpn_slot"):
                if row[name]:
                    row[name] = int(row[name], 16)
            yield tuple(row[k] if row[k] != "" else None for k in fields)

    db.executemany("INSERT INTO function_cross_reference VALUES (" + ",".join("?" for _ in fields) + ")",
                   values())
    require(db.execute("SELECT count(*) FROM function_cross_reference").fetchone()[0] == ni.NATIVE_COUNT,
            "Incomplete entry table")
