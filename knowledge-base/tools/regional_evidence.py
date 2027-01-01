"""Generate or verify regional path observations without historical entry pairs."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import regional_blocks as rb
import regional_paths as rp
import stock_flow as sf
from native_index import ROOT, address, records, require
from entry_match import REGIONS

HOME = rp.FOLDER
SCHEMAS = {
    "groups": "region start mode family instructions blocks low high issues",
    "signals": rp.HEADER,
    "windows": ("jpn usa eur windows runs longest min_coverage ordered jpn_size usa_size eur_size "
                "jpn_covered usa_covered eur_covered jpn_first usa_first eur_first alternatives"),
    "sites": "hook region pc start count ordinal displacement paths compare",
}
SIZES = {"groups": 11000, "signals": 7000, "windows": 7000, "sites": 3000}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def sample_paths(region, stream, hooks):
    desired = {int(r[region], 16) for r in hooks if r[region]}
    bodies = {}
    result = defaultdict(list)
    for key, seq, code in stream:
        bodies[key] = code
        for pc in desired.intersection(seq):
            loc = seq.index(pc)
            result[pc].append(dict(start=key, count=len(seq), ordinal=loc, offset=pc-key,
                                   token=digest(code[loc*4:loc*4+4])))
    return bodies, result


def groups(datasets):
    ids = {}
    for reg, ds in zip(REGIONS, datasets, strict=True):
        for key in sorted(ds):
            d = ds[key]
            tag = ids.setdefault(d["strict"], len(ids)+1)
            yield (reg, sf.site(key), d["mode"], f"G{tag:05d}", d["count"], d["blocks"],
                   sf.site(d["lo"]), sf.site(d["hi"]), d["issues"])


def triples(keys, row, schema):
    return (*map(sf.site, keys), *(row[name] for name in SCHEMAS[schema].split()[3:]))


def site_rows(hooks, tracers):
    for h in hooks:
        groups = {r: tracers[r].get(int(h[r],16), []) for r in REGIONS if h[r]}
        test = "missing" if len(groups) < 3 else "multiple"
        if len(groups) == 3 and all(len(v) == 1 for v in groups.values()):
            test = "same" if len({v[0]["token"] for v in groups.values()}) == 1 else "different"
        for r, group in groups.items():
            require(group, "No local trace to " + h["id"])
            for d in group:
                yield (h["id"], r, h[r], address(d["start"]), d["count"], d["ordinal"],
                       d["offset"], len(group), test)


def build(datasets, windows, hooks, tracers):
    facts = rp.acquire(datasets)
    keys = {k for v in facts[1].values() for k in v} | set(windows)
    signals = {}
    for k in sorted(keys):
        row = rp.assess(datasets, facts, k)
        # Entry comparison is A32. Thumb candidates remain visible through groups.
        if row["mode"] == "A32":
            signals[k] = row
    return {
        "groups": list(groups(datasets)),
        "signals": [triples(k, v, "signals") for k, v in signals.items()],
        "windows": [triples(k, windows[k], "windows") for k in sorted(windows)],
        "sites": list(site_rows(hooks, tracers)),
    }


def compare(images):
    datasets, blobs, tracers = [], [], {}
    hooks = list(records(ROOT / "regional/hook-map.tsv"))
    for region in REGIONS:
        scan = sf.Walk(region, images[region]).survey()
        for filename, data in sf.outputs(scan):
            require((sf.FOLDER / filename).read_bytes() == data, "Regenerate survey " + filename)
        datasets.append(rp.inspect(scan))
        stream, tracers[region] = sample_paths(region, rb.serial(scan), hooks)
        blobs.append(stream)
        del scan
    return build(datasets, rb.compare(blobs), hooks, tracers)


def encode(all_rows):
    files = {}
    for name, values in all_rows.items():
        size = SIZES[name]
        for i in range(0, len(values), size):
            files[f"{name}-{i//size+1:02}.tsv"] = sf.table(SCHEMAS[name], values[i:i+size])
    members = defaultdict(Counter)
    for r, _, _, group, *_ in all_rows["groups"]:
        members[group][r] += 1
    stats = dict(rows={name: len(rows) for name, rows in all_rows.items()}, families=len(members),
                 strict_unique=sum(all(m[r] == 1 for r in REGIONS) for m in members.values()),
                 repeated=sum(max(m.values()) > 1 for m in members.values()),
                 missing_jpn=sum(m["jpn"] == 0 for m in members.values()),
                 sha256={k: digest(data) for k, data in files.items()})
    files["totals.json"] = (json.dumps(stats, sort_keys=True, indent=2)+"\n").encode()
    return files


def load(name):
    for path in sorted(HOME.glob(name+"-*.tsv")):
        for row in records(path):
            require(list(row) == SCHEMAS[name].split() and None not in row.values(), "Bad path row")
            yield row


def keys(row):
    return tuple(int(row[r], 16) for r in REGIONS)


def agreement(s, b):
    """Strict independent evidence or a changed body with an external anchor and extensive overlap."""
    if not s or int(s["issues"]) or int(s["opposed"]) or int(s["choices"]) > 1:
        return False
    return rp.strong(s) or (int(s["choices"]) == 1 and rb.consistent(b) and
                            min(int(b[r+"_covered"]) for r in REGIONS) >= 32 and
                            (int(s["callers"]) + int(s["jumps_in"]) + int(s["table"]) > 0))


def site_support(sites):
    groups = defaultdict(list)
    for r in sites:
        if r["compare"] == "same":
            groups[r["hook"]].append(r)
    result = defaultdict(list)
    for hook, group in groups.items():
        require(tuple(r["region"] for r in group) == REGIONS and all(int(r["paths"]) == 1 for r in group),
                "Ambiguous hook witness")
        key = tuple(int(r["start"],16) for r in group)
        result[key].append(hook)
    return result


class Evidence:
    def __init__(self):
        self.signals = {keys(r): r for r in load("signals")}
        self.windows = {keys(r): r for r in load("windows")}
        self.ports = site_support(load("sites"))

    def stage(self, key):
        s, b = self.signals.get(key), self.windows.get(key)
        if not s:
            return ""
        if agreement(s, b):
            return "reach"
        if (len(self.ports.get(key, ())) >= 2 and b and not int(s["issues"]) and not int(s["opposed"])
                and not int(b["alternatives"]) and int(b["ordered"]) and int(b["windows"]) >= 10
                and int(b["longest"]) >= 12 and int(b["min_coverage"]) >= 200):
            return "sites"
        if rb.consistent(b) and int(b["longest"]) >= 24 and int(b["min_coverage"]) >= 650:
            return "windows"
        return ""

    def proposals(self):
        offers = defaultdict(list)
        for key in self.signals:
            kind = self.stage(key)
            if kind:
                offers[key[0]].append((key, kind))
        return {jp: values[0] for jp, values in offers.items() if len(values) == 1}


def check(images=None):
    stats = json.loads((HOME / "totals.json").read_text(encoding="utf8"))
    files = {p.name: p for p in HOME.glob("*.tsv")}
    require(stats["sha256"].keys() == files.keys(), "Wrong regional observations")
    for name, p in files.items():
        require(digest(p.read_bytes()) == stats["sha256"][name], "Changed " + name)
    heads = {r: sf.load(r) for r in REGIONS}
    for r in load("groups"):
        reg = r["region"]
        k = int(r["start"],16) | int(r["mode"] == "Thumb")
        require(k in heads[reg] and r["mode"] == heads[reg].pop(k)["mode"]
                and int(r["low"],16) <= (k & ~1) <= int(r["high"],16)
                and int(r["instructions"]) >= int(r["blocks"]) > 0,
                "Invalid structural member")
    require(not any(heads.values()), "Missing structural members")
    hooks = {h["id"]: h for h in records(ROOT / "regional/hook-map.tsv")}
    actual = Counter()
    for r in load("sites"):
        group = r["hook"], r["region"]
        require(r["pc"] == hooks[r["hook"]][r["region"]] and
                int(r["pc"],16) - int(r["start"],16) == int(r["displacement"])
                and 0 <= int(r["ordinal"]) < int(r["count"]), "Invalid hook path")
        actual[group] += 1
    require(set(actual) == {(k, reg) for k, v in hooks.items() for reg in REGIONS if v[reg]} and
            all(int(r["paths"]) == actual[r["hook"],r["region"]] for r in load("sites")),
            "Incomplete hook coverage")
    if images is not None:
        data = encode(compare(images))
        require(set(data) == set(files) | {"totals.json"} and
                all((HOME / name).read_bytes() == v for name, v in data.items()),
                "Changed path measurements")
    return stats


TABLES = {"groups": "regional_family", "signals": "regional_signal",
          "windows": "regional_window", "sites": "regional_hook_path"}
TEXT = {"region", "mode", "family", "shape", "hook", "compare"}


def install(db):
    for name, tbl in TABLES.items():
        header = SCHEMAS[name].split()
        columns = [f'"{field}"' + (" TEXT" if field in TEXT else " INTEGER") for field in header]
        primary = {"groups": "region,start,mode", "sites": "hook,region,start"}.get(name, "jpn,usa,eur")
        db.execute(f"CREATE TABLE {tbl}(" + ",".join(columns) + f",PRIMARY KEY({primary})) WITHOUT ROWID")
        def convert(r):
            return tuple(r[k] if k in TEXT else int(r[k],0) if r[k] else None for k in header)
        db.executemany(f"INSERT INTO {tbl} VALUES (" + ",".join("?"*len(header)) + ")",
                       (convert(r) for r in load(name)))
        for col in ("usa","eur","family","start","pc"):
            if col in header:
                db.execute(f"CREATE INDEX {tbl}_{col} ON {tbl}({col})")


def verify(db):
    totals = json.loads((HOME / "totals.json").read_text(encoding="utf8"))
    for name, tbl in TABLES.items():
        require(db.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0] == totals["rows"][name],
                f"Missing {tbl} observations")
    require(not db.execute("""SELECT 1 FROM regional_structure s LEFT JOIN regional_family f
        USING(region,start,mode) WHERE f.family IS NULL LIMIT 1""").fetchone(), "Missing path family")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, help="recreate from three local stock programs")
    a = p.parse_args()
    from verify_ports import images
    stats = check(images(a.config) if a.config else None)
    print(json.dumps({k:v for k,v in stats.items() if k != "sha256"}, sort_keys=True))


if __name__ == "__main__":
    main()
