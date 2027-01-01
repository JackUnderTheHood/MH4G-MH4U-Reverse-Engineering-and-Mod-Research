"""Join reviewed uses to evidence. Keep a hook's operation separate from its containing function."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct

import native_index as ni
from atlas import ROOT, strict, many, require
from entry_match import BASE, TEXT_END
from review_transfers import destinations

HOME = ROOT / "research/native"
CONTRACT = "finding native_id mode scope arguments result hook_sites hook_names related"
WITNESS = "finding native_id start last_listed instructions instructions_checked gaps immediate_calls distinct_targets hook_sites"
DISPATCH = {
    "OutfitClearHook": (0xA5D70C, 0xC01F08),
    "OutfitWriteHook": (0xA5D6D4, 0xC04A60),
    "OutfitMoveHook": (0xA5D6F0, 0xC033D8),
}


def attach(w):
    evidence = defaultdict(set)
    for table in sorted((ROOT / "research").glob("*/related.tsv")):
        series = table.parent.name
        for row in strict(table, "record reference"):
            a, b = row["record"], row["reference"]
            require(a in w.items and b in w.items and a != b and b not in evidence[a] and
                    w.items[a].path.startswith(f"research/{series}/"), f"Bad study link {a} {b}")
            evidence[a].add(b)
            w.link(a, b, "related evidence")
    hooks = {r["id"]: r for r in strict(ROOT / "regional/hook-map.tsv") if r["unit"] in ("Outfits", "Q22")}
    claimed = set()
    ids = set()
    for row in strict(HOME / "contracts.tsv", CONTRACT):
        key = row["finding"]
        native = ni.parse_id(row["native_id"])
        item = w.items[key]
        site = int(item.values["jpn"], 16)
        require(key in w.owners[native] and native not in ids and
                ((item.kind == "entry" and w.bounds.exact.get(site) == native) or item.kind == "block")
                and row["scope"] and row["arguments"] and row["result"] and row["mode"] == "A32"
                and set(many(row["related"])) == evidence[key], f"Bad case contract {key}")
        ids.add(native)
        pairs = set(zip(many(row["hook_names"]), many(row["hook_sites"]), strict=True))
        for hook in evidence[key] & hooks.keys():
            alias, loc = hooks[hook]["owner"], hooks[hook]["jpn"]
            require(hook not in claimed and hook in w.owners[native] and (alias, loc) in pairs,
                    f"Wrong hook attribution {key} {hook}")
            claimed.add(hook)
            pairs.remove((alias, loc))
        require(not pairs, f"Unlinked hooks for {key}")
        item.values["contract"] = row
    require(claimed == hooks.keys() and len(hooks) == 35 and len(ids) == 34,
            "Review all v1.2.8 additions and operations")
    for path, component in (("presets.md", "06"), ("guild-lists.md", "05")):
        for item in w.items.values():
            if item.path == "research/native/" + path:
                item.components.add(component)
    for row in strict(HOME / "witnesses.tsv", WITNESS):
        key, idx = row["finding"], ni.parse_id(row["native_id"])
        require(idx in ids and w.items[key].values["contract"]["native_id"] == row["native_id"] and
                w.bounds.exact.get(int(row["start"], 16)) == idx and
                int(row["instructions_checked"]) == int(row["instructions"]) == int(w.native[idx-1][10]) > 0 and
                int(row["hook_sites"]) == len(many(w.items[key].values["contract"]["hook_names"])),
                f"Invalid native witness {key}")
        ids.remove(idx)
        w.items[key].values["witness"] = row
    require(not ids, "Missing case witnesses")


def build(database, image):
    ni.check_identity("database", database)
    title = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))["jpn"]
    require(ni.file_hash(image) == title["code_sha256"], "Wrong program")
    data = image.read_bytes()
    entries = {r[0]: (int(r[2], 16), int(r[3], 16)) for r in ni.lines(ni.STRUCTURE, "inventory")}
    rows = ["\t".join(WITNESS.split())]
    db = ni.read_only(database)
    calls = {}
    hooks = {}
    try:
        for case in strict(HOME / "contracts.tsv", CONTRACT):
            native = case["native_id"]
            lo, hi = entries[native]
            counts = Counter()
            starts = set()
            prev = lo
            gaps = 0
            for pc, raw, op in db.execute("SELECT address,bytes,mnemonic FROM instructions "
                                          "WHERE function_id=? ORDER BY address", (ni.parse_id(native),)):
                require(lo <= pc <= hi and pc < TEXT_END[0] and
                        data[pc - BASE:pc - BASE + len(raw)] == raw, f"Mismatch at {ni.address(pc)}")
                starts.add(pc)
                gaps += int(pc != prev)
                prev = pc + len(raw)
                for mode, name, dest in destinations(pc, raw):
                    if name == op and mode == "A32" and name in ("bl", "blx"):
                        counts[dest] += 1
                        calls[pc] = dest
            require(min(starts) == lo, f"Missing start {native}")
            sites = many(case["hook_sites"])
            for alias, addr in zip(many(case["hook_names"]), sites, strict=True):
                pc = int(addr, 16)
                require(pc in starts and pc % 4 == 0 and alias not in hooks, f"Wrong hook {alias}")
                hooks[alias] = lo, pc
            fields = [case["finding"], native, ni.address(lo), ni.address(max(starts)), len(starts),
                      len(starts), gaps, sum(counts.values()), len(counts), len(sites)]
            rows.append("\t".join(map(str, fields)))
    finally:
        db.close()
    for alias, (origin, operation) in DISPATCH.items():
        handler, site = hooks[alias]
        require(calls.get(origin) == handler and calls.get(site-4) == operation, f"Changed path {alias}")
    require(len(hooks) == 35, "Check the native menu sites")
    return ("\n".join(rows) + "\n").encode()



def operations(w):
    """Check the original review queue independently of the new preferred-name list."""
    import stock_audit
    folder = ROOT / "research/operations"
    covered = {}
    fields = "finding native_id components mode arguments result sites listing_rows coverage"
    import itertools
    for row in itertools.chain(strict(folder / "operations.tsv", fields),
                               strict(ROOT / "research/history/operations.tsv", fields)):
        key = row["finding"]
        idx = ni.parse_id(row["native_id"])
        item = w.items[key]
        locations = many(row["sites"])
        require(key in w.owners[idx] and row["mode"] == "A32" and
                int(row["listing_rows"]) == int(w.native[idx-1][10]) and row["arguments"] and row["result"] and
                locations and all(w.bounds.owner(int(pc, 16)) == idx for pc in locations), f"Scope change {key}")
        if row["coverage"] == "entry":
            require(w.names[idx][1] == key and item.kind == "entry", "Entry authority mismatch")
        else:
            require(row["coverage"] == "limited" and item.kind == "block", "Bad operation class")
        item.values["contract"] = row
        item.components.update(many(row["components"]))
        w.pages[item.path].components.update(item.components)
        covered[row["native_id"]] = key
    prior = list(strict(folder / "prior-review.tsv", "id address records limit resolution"))
    require(len(prior) == len({r["id"] for r in prior}) == 21, "Check historical review list")
    for row in prior:
        idx = ni.parse_id(row["id"])
        key = row["resolution"]
        require(covered[row["id"]] == key and int(row["address"], 16) == w.bounds.low[idx-1] and
                all(k in w.owners[idx] for k in many(row["records"])), f"Check old scope {key}")
        w.items[key].values["earlier_limit"] = row["limit"]
    stock_audit.attach(w)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path, required=True)
    p.add_argument("--image", type=Path, required=True)
    a = p.parse_args()
    require(build(a.database, a.image) == (HOME / "witnesses.tsv").read_bytes(), "Different witnesses")
    print("Verified the listing against stock for 34 owners, 35 hook sites and three preset paths.")


if __name__ == "__main__":
    main()
