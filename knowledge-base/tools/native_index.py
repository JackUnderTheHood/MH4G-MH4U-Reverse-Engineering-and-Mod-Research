"""Rebuild or check the Japanese v1.2 structural index. Use only offline metadata."""
from __future__ import annotations

import argparse
import bisect
import collections
import csv
import hashlib
import itertools
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
STRUCTURE = ROOT / "functions"
INPUTS = {
    "database": (828284928, "8fffefbef078e94e7a8d916c193602ab5e762ccb1321c9f6c53cc826ec15126a"),
    "listing": (362548233, "bcc563bc15632a88991ac1b8d6864835a3b942c7ce9b3100f8874ed99c6d3ee8"),
    "historical": (12496896, "6b93065da7f10fc73ce6a2c240b0b9c352a97f12ee90a3a3bd75b125c248db1e"),
    "tsv": (3119864, "5f078bbd7e0b5d1f0c34d6dd170a37316b88d6abcc72d59962cbe73a753be8c9"),
}
NATIVE_COUNT = 26246
XREF_COUNT = 726237
RAW_CALLS = 215176
PER_FILE = {"inventory": 3500, "references": 16000}
METRICS = (
    "instruction_count direct_call_count distinct_callee_count direct_caller_count xref_count "
    "constant_ref_count memory_access_count owned_symbol_count known_symbol_reference_count "
    "known_string_reference_count branch_instruction_count return_like_instruction_count "
    "indirect_call_count function_pointer_hint_count"
).split()
BASIC = "id alias start end start_line end_line legacy_bytes semantic_status preferred_name legacy_links".split()
EXTRA = "structural_tags range_status call_sites callees callers".split()
FHEAD = BASIC + METRICS + EXTRA
EHEAD = "xref source_id site target target_id relation".split()
LINK = {"link", "link_if", "exchange"}
CALL_TABLE = LINK | {"branch_if"}
ALL_REFS = CALL_TABLE | {"jump", "reference"}
TAGS = (
    "leaf no_known_callers single_tail_branch_candidate small_wrapper_candidate "
    "indirect_call_present vtable_or_function_pointer_hint high_fan_in high_fan_out "
    "large_function memory_access_dense constant_dense"
).split()


def require(value, message):
    if not value:
        raise ValueError(message)


def address(x):
    return f"0x{x:08X}"


def number(x):
    return int(x, 0) if isinstance(x, str) else int(x)


def function_key(i):
    return f"J12-{i:05d}"


def records(p):
    with Path(p).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def file_hash(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_only(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    return db


def check_identity(key, path):
    size, digest = INPUTS[key]
    require(path.is_file() and path.stat().st_size == size and file_hash(path) == digest,
            f"Unexpected size or SHA-256 for {key}")
    if key in ("database", "historical"):
        require(not any(Path(str(path) + ext).exists() for ext in ("-wal", "-journal")),
                "Use a clean, offline SQLite snapshot")


def tags(m):
    n, calls, out, fan_in = m[:4]
    checks = (calls == 0, fan_in == 0, n <= 8 and not calls and m[10] >= 1,
              2 <= n <= 24 and 1 <= calls <= 2 and not m[12], m[12] > 0, m[13] > 0,
              fan_in >= 32, out >= 16, n >= 256, m[6] >= 32, m[5] >= 64)
    return ";".join(t for t, yes in zip(TAGS, checks, strict=True) if yes)


class Boundaries:
    """Address ownership follows the original inclusive start and last listed address."""
    def __init__(self, identities):
        self.raw = dict(enumerate(identities, start=1))
        self.low = []
        self.high = []
        self.exact = {}
        for seq, (i, alias, lo, hi, line, last) in self.raw.items():
            require(seq == i and alias == f"FUN_{lo:08x}", f"Bad ID or alias at {seq}")
            require(0 < line <= last and (seq == 1 or line == self.raw[seq-1][5] + 1),
                    f"Listing boundary at {i}")
            require(not self.low or self.low[-1] < lo, f"Start order at {i}")
            require(not self.high or self.high[-1] < lo, f"Overlapping starts at {i}")
            self.low.append(lo)
            self.high.append(hi)
            self.exact[lo] = i
        require(len(self.raw) == NATIVE_COUNT, "Incomplete function table")
        require([(i, lo, hi) for i, _, lo, hi, _, _ in self.raw.values() if lo > hi] ==
                [(26246, 0x0106C11E, 0x00DFFFFA)], "Unexpected range anomaly")

    def owner(self, addr):
        pos = bisect.bisect_right(self.low, addr)
        return pos if pos and addr <= self.high[pos-1] else None

    def lookup(self, addr):
        return self.exact.get(addr) or self.owner(addr)


class Graph:
    def __init__(self, boundaries):
        self.b = boundaries
        self.counts = collections.Counter()
        self.metrics = {i: [0] * len(METRICS) for i in self.b.raw}
        self.incoming, self.outgoing = collections.defaultdict(set), collections.defaultdict(set)
        self.targets, self.sources = collections.defaultdict(set), collections.defaultdict(set)
        self.sites = collections.Counter()
        self.last = -1
        self.total = 0

    def add(self, num, src, site, target, dst, rel):
        self.total += 1
        require(num == self.total and site > self.last, f"Out-of-order xref {num}")
        self.last = site
        require(rel in ALL_REFS and src == self.b.owner(site) and dst == self.b.owner(target),
                f"Wrong site or target for xref {num}")
        self.counts[rel] += 1
        if not src:
            self.counts["no_source"] += 1
            return
        m = self.metrics[src]
        m[4] += 1
        m[8] += 1  # Every xref in the checked source has a non-null target name.
        if rel not in CALL_TABLE:
            return
        m[1] += 1
        m[12] += int(rel != "link")
        if dst:
            self.outgoing[src].add(dst)
            self.incoming[dst].add(src)
        if rel in LINK:
            self.sites[src] += 1
            if dst:
                self.targets[src].add(dst)
                self.sources[dst].add(src)
                self.counts["entry_targets" if target == self.b.low[dst-1] else "interior_targets"] += 1
            else:
                self.counts["outside_targets"] += 1

    def finish(self):
        for i, m in self.metrics.items():
            m[2] = len(self.outgoing[i])
            m[3] = len(self.incoming[i])
        self.counts.update(xrefs=self.total, raw_calls=sum(self.counts[t] for t in CALL_TABLE),
                           link_rows=sum(self.counts[t] for t in LINK),
                           resolved_pairs=sum(map(len, self.targets.values())),
                           source_pairs=sum(map(len, self.outgoing.values())))
        require(self.total == XREF_COUNT and self.counts["raw_calls"] == RAW_CALLS,
                "Wrong reference count")
        require(self.counts["branch_if"] == 17549 and self.counts["no_source"] == 9,
                "Unexpected reference classes")

    def extras(self, i, m):
        return [tags(m), "reversed" if self.b.low[i-1] > self.b.high[i-1] else "listed",
                self.sites[i], len(self.targets[i]), len(self.sources[i])]


def load_totals(db, graph):
    metrics = graph.metrics
    for name, col, pos in (("constants", "function_id", 5), ("memory_accesses", "function_id", 6),
                           ("symbols", "function_id", 7)):
        for i, n in db.execute(f"SELECT {col},COUNT(*) FROM {name} WHERE {col} IS NOT NULL GROUP BY {col}"):
            metrics[i][pos] = n
    # These reproduce the historical syntactic counters, including their limitations.
    for i, n, branches, returns in db.execute("""
        SELECT function_id, count(*),
          sum(lower(trim(mnemonic)) LIKE 'b%' AND lower(trim(mnemonic)) NOT IN ('bic','bfi','bfc','bfx')),
          sum(lower(mnemonic)='bx' AND lower(coalesce(operands,'')) LIKE '%lr%')
        FROM instructions WHERE function_id IS NOT NULL GROUP BY function_id"""):
        m = metrics[i]
        m[0], m[10], m[11] = n, branches, returns


def reference_rows(db, graph):
    calls = iter(db.execute("SELECT id,source_function_id,source_address,target_address,kind FROM calls ORDER BY id"))
    raw_no = 0
    for num, src, site, target, kind, name in db.execute(
            "SELECT id,source_function_id,source_address,target_address,kind,target_name FROM xrefs ORDER BY id"):
        require(name is not None, f"Unnamed target {num}")
        if src and any(t in name.upper() for t in ("VTABLE", "FUNCTION", "PTR")):
            graph.metrics[src][13] += 1
        if kind == "call":
            raw_no += 1
            row = next(calls, None)
            require(row and row[:4] == (raw_no, src, site, target), f"Call table mismatch at {num}")
            token = row[4]
            if token in ("ble", "bls", "blt"):
                kind = "branch_if"
            elif token == "bl":
                kind = "link"
            elif token == "blx":
                kind = "exchange"
            else:
                require(re.fullmatch(r"bl(?:cc|cs|eq|ge|gt|hi|le|ls|lt|mi|ne|pl|vc|vs)", token),
                        f"Unclassified transfer at {num}")
                kind = "link_if"
        dst = graph.b.owner(target)
        graph.add(num, src, site, target, dst, kind)
        yield num, src or "", address(site), address(target), dst or "", kind
    require(next(calls, None) is None, "Unmatched source calls")
    graph.finish()


def old_links(folder):
    ids = collections.defaultdict(set)
    rows = list(records(folder / "legacy-links.tsv"))
    for r in rows:
        for item in filter(None, r["ghidra_function_ids"].split(";")):
            ids[int(item)].add(r["stable_id"])
    require(len(rows) == 37 and len(ids) == 19, "Legacy links changed")
    return {i: ";".join(sorted(v)) for i, v in ids.items()}


def function_rows(graph, links):
    for i, alias, lo, hi, line, last in graph.b.raw.values():
        m = graph.metrics[i]
        yield [function_key(i), alias, address(lo), address(hi), line, last, hi-lo+4, "U", "",
               links.get(i, ""), *m, *graph.extras(i, m)]


def encode(fields):
    return ("\t".join(map(str, fields)) + "\n").encode("utf8")


def partitions(section, fields, rows):
    it = iter(rows)
    first = 1
    while True:
        batch = list(itertools.islice(it, PER_FILE[section]))
        if not batch:
            break
        last = first + len(batch) - 1
        name = f"{section}/{first:06d}-{last:06d}.tsv"
        data = encode(fields) + b"".join(map(encode, batch))
        require(len(data) <= 1048576, f"Partition too large at {name}")
        yield name, data
        first = last + 1


def parts(folder, section):
    return sorted((folder / section).glob("*.tsv"))


def lines(folder, section):
    header = FHEAD if section == "inventory" else EHEAD
    for path in parts(folder, section):
        with path.open(encoding="utf8", newline="") as f:
            require(f.readline() == encode(header).decode(), f"Header in {path.name}")
            for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                require(len(row) == len(header), f"Column count in {path.name}")
                yield row


def parse_id(token):
    require(re.fullmatch(r"J12-[0-9]{5}", token), "Bad stable ID")
    return int(token[4:])


def basic(row):
    return (parse_id(row[0]), row[1], int(row[2], 16), int(row[3], 16), int(row[4]), int(row[5]))


def summarize(graph):
    return {"title": "MH4G", "region": "JPN", "version": "1.2", "functions": len(graph.b.raw),
            "counts": dict(graph.counts), "tag_rows": sum(len(list(filter(None, tags(m).split(";"))))
                                                        for m in graph.metrics.values()),
            "sources": {k: {"bytes": n, "sha256": h} for k, (n, h) in INPUTS.items()}}


def same(left, right, label):
    for i, (a, b) in enumerate(itertools.zip_longest(left, right), 1):
        if a != b:
            raise ValueError(f"{label} differs at row {i}")


def audit_history(graph, links, historical, tsv):
    def original():
        for r in function_rows(graph, links):
            yield [parse_id(r[0]), r[1], int(r[2], 16), int(r[3], 16), *r[4:25]]

    if historical:
        db = read_only(historical)
        try:
            query = ("SELECT r.source_function_id,ghidra_name,start_address,end_address,start_line,end_line,"
                     "length_bytes,semantic_status,preferred_name,curated_stable_ids," + ",".join(METRICS) +
                     ",structural_tags FROM raw_functions r JOIN raw_function_metrics m "
                     "USING(source_function_id) ORDER BY r.source_function_id")
            same(original(), (list(r) for r in db.execute(query)), "Historical SQLite")
            same(((i, t) for i in graph.b.raw for t in sorted(filter(None, tags(graph.metrics[i]).split(";")))),
                 db.execute("SELECT source_function_id,tag FROM structural_tags ORDER BY 1,2"), "Tag rows")
            old = list(records(STRUCTURE / "legacy-links.tsv"))
            cols = ("link_id stable_id ghidra_function_ids jpn_start_address jpn_end_address "
                    "association_kind link_status is_full_ghidra_function is_basic_block "
                    "is_private_overlay is_data_address evidence_ids").split()
            same(sorted(tuple(r[k] for k in cols) for r in old),
                 (tuple("" if x is None else str(x) for x in r) for r in db.execute(
                     "SELECT " + ",".join(cols) + " FROM curated_function_links ORDER BY link_id")),
                 "Historical associations")
        finally:
            db.close()
    if tsv:
        def normalized():
            for r in records(tsv):
                require(r["semantic_status"] == "", "Unexpected historical TSV status")
                r["semantic_status"] = "U"
                yield list(r.values())
        same(([str(v) for v in r] for r in original()), normalized(), "Historical TSV")


def build(args):
    for name in INPUTS:
        path = getattr(args, name)
        if path is not None:
            check_identity(name, path)
    db = read_only(args.database)
    try:
        b = Boundaries(db.execute("SELECT id,name,start_address,end_address,start_line,end_line "
                                  "FROM functions ORDER BY id"))
        graph = Graph(b)
        load_totals(db, graph)
        links = old_links(STRUCTURE)

        def output():
            yield from partitions("references", EHEAD, reference_rows(db, graph))
            audit_history(graph, links, args.historical, args.tsv)
            yield from partitions("inventory", FHEAD, function_rows(graph, links))
            metadata = summarize(graph)
            require(metadata["tag_rows"] == 42190, "Tag row count")
            yield "structure.json", (json.dumps(metadata, sort_keys=True, indent=2) + "\n").encode()

        generated = list(output())
        if args.out:
            folder = args.out.resolve()
            require(not folder.exists() and not folder.is_relative_to(ROOT.parent),
                    "Choose a new directory outside the checkout")
            folder.mkdir(parents=True)
            generated.append(("legacy-links.tsv", (STRUCTURE / "legacy-links.tsv").read_bytes()))
            for name, data in generated:
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as f:
                    f.write(data)
        else:
            for name, data in generated:
                require((STRUCTURE / name).read_bytes() == data, f"Rebuild differs in {name}")
        return summarize(graph)
    finally:
        db.close()


def check(folder=STRUCTURE):
    fn = list(lines(folder, "inventory"))
    graph = Graph(Boundaries(map(basic, fn)))
    for num, src, site, target, dst, rel in lines(folder, "references"):
        graph.add(int(num), int(src) if src else None, int(site, 16), int(target, 16),
                  int(dst) if dst else None, rel)
    graph.finish()
    links = old_links(folder)
    for r in fn:
        i = parse_id(r[0])
        m = list(map(int, r[10:24]))
        require(min(m) >= 0 and m[9] == m[13] == 0 and m[11] <= m[0] and m[10] <= m[0],
                f"Invalid historical metric at {i}")
        for pos in (0, 5, 6, 7, 10, 11):
            graph.metrics[i][pos] = m[pos]
    same(fn, ([str(v) for v in row] for row in function_rows(graph, links)), "Public inventory")
    for group, total in (("inventory", NATIVE_COUNT), ("references", XREF_COUNT)):
        step = PER_FILE[group]
        expected = [f"{i:06d}-{min(i+step-1,total):06d}.tsv" for i in range(1, total+1, step)]
        paths = parts(folder, group)
        require([p.name for p in paths] == expected, f"Unexpected {group} partitions")
        for p in paths:
            first, last = map(int, p.stem.split("-"))
            with p.open(encoding="utf8") as f:
                next(f)
                key = next(f).split("\t", 1)[0]
            require(key == (function_key(first) if group == "inventory" else str(first)),
                    f"Wrong first ID at {p.name}")
    stats = summarize(graph)
    require(stats["tag_rows"] == 42190, "Public tag total")
    require(stats == json.loads((folder / "structure.json").read_text(encoding="utf8")),
            "Structural summary mismatch")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, help="private native SQLite for full reconstruction")
    parser.add_argument("--listing", type=Path, help="verify the listing's size and SHA-256")
    parser.add_argument("--historical", type=Path, help="compare the previous structural SQLite")
    parser.add_argument("--tsv", type=Path, help="compare the previous tab-separated export")
    parser.add_argument("--out", type=Path, help="write to a new directory outside the checkout")
    parser.add_argument("--folder", type=Path, help="check a regenerated index")
    args = parser.parse_args()
    if not args.database and any((args.listing, args.historical, args.tsv, args.out)):
        parser.error("the private comparison requires --database")
    if args.database and args.folder:
        parser.error("choose the source comparison or a public folder")
    try:
        stats = build(args) if args.database else check(args.folder or STRUCTURE)
        print(json.dumps(stats, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"native index: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
