"""Check recorded branch destinations against the exact, privately supplied JPN image."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from native_index import (STRUCTURE, ROOT, CALL_TABLE, LINK, address, check_identity, encode,
                          file_hash, lines, read_only, records, require)

LABELS = "eq ne cs cc mi pl vs vc hi ls ge lt gt le al nv".split()
SUMMARY = "transfer-check.json"
EXCEPTIONS = "transfer-exceptions.tsv"
HEADER = "xref site source_id recorded_target relation outcome encoding decoded_target".split()


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value


def destinations(site, blob):
    """Yield only immediate branch forms. Retain duplicates as ambiguous."""
    word = int.from_bytes(blob, "little")
    first, second = word & 65535, word >> 16
    if len(blob) == 4 and site % 4 == 0 and word >> 25 & 7 == 5:
        cond = LABELS[word >> 28]
        displacement = signed(word & 0xFFFFFF, 24) * 4
        if cond == "nv":
            yield "A32", "blx", (site + 8 + displacement + (word >> 23 & 2)) & 0xFFFFFFFF
        else:
            opcode = "bl" if word >> 24 & 1 else "b"
            yield "A32", opcode + ("" if cond == "al" else cond), (site + 8 + displacement) & 0xFFFFFFFF
    if len(blob) == 4 and first & 0xF800 == 0xF000:
        sign = first >> 10 & 1
        if second & 0xD000 == 0xD000 or second & 0xD001 == 0xC000:
            i1 = (sign ^ (second >> 13) ^ 1) & 1
            i2 = (sign ^ (second >> 11) ^ 1) & 1
            delta = signed((sign << 24) | (i1 << 23) | (i2 << 22) |
                           ((first & 1023) << 12) | ((second & 2047) << 1), 25)
            if second & 4096:
                yield "T32", "bl", (site + 4 + delta) & 0xFFFFFFFF
            else:
                yield "T32", "blx", (((site + 4) & ~3) + delta) & 0xFFFFFFFF
        if second & 0xD000 == 0x8000 and (first >> 6 & 15) < 14:
            cond = LABELS[first >> 6 & 15]
            delta = signed((sign << 20) | ((second >> 11 & 1) << 19) |
                           ((second >> 13 & 1) << 18) | ((first & 63) << 12) |
                           ((second & 2047) << 1), 21)
            yield "T32", "b" + cond, (site + 4 + delta) & 0xFFFFFFFF
    if len(blob) == 2 and first & 0xF000 == 0xD000 and (first >> 8 & 15) < 14:
        cond = LABELS[first >> 8 & 15]
        yield "T16", "b" + cond, (site + 4 + 2 * signed(first & 255, 8)) & 0xFFFFFFFF


def classify(site, blob, label, target):
    options = [(mode, dst) for mode, opcode, dst in destinations(site, blob) if opcode == label]
    matches = [(mode, dst) for mode, dst in options if dst == target]
    if len(matches) == 1:
        return "match", matches[0][0], ""
    if len(options) == 1:
        return "different target", options[0][0], address(options[0][1])
    return "unknown", "", ""


def evaluate(rows, read):
    stats = Counter()
    distinct = set()
    changes = []
    for xref, src, site, target, dst, rel in rows:
        if rel not in CALL_TABLE:
            continue
        state, encoding, decoded = read(xref, src, site, target, rel)
        family = "call" if rel in LINK else "branch"
        stats["original_rows"] += 1
        if state == "match":
            require(encoding in ("A32", "T32", "T16") and not decoded, "Bad encoding record")
            stats[f"{encoding}_{family}"] += 1
            stats[f"matched_{family}"] += 1
            if family == "call":
                if src and dst:
                    distinct.add((src, dst))
                    stats["owned_calls"] += 1
                else:
                    stats["unpaired_calls"] += 1
        else:
            require(state in ("unknown", "different target"), "Bad exception")
            if state == "unknown":
                require(not encoding and not decoded, "Ambiguous target must stay blank")
            else:
                require(encoding and decoded and decoded != target, "Missing target difference")
            stats[f"unresolved_{family}"] += 1
            stats[state.replace(" ", "_")] += 1
        if encoding != "A32" or state != "match":
            changes.append([xref, site, src, target, rel, state, encoding, decoded])
    stats["matched_function_pairs"] = len(distinct)
    require(stats["original_rows"] == 215176 and stats["matched_call"] == 197424 and
            stats["matched_branch"] == 17457 and len(changes) == 726, "Unexpected transfer totals")
    return dict(stats), changes


def compare(database, image):
    check_identity("database", database)
    expected = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))["jpn"]
    require(file_hash(image) == expected["code_sha256"], "Wrong JPN code image")
    base = int(expected["image_base"], 16)
    data = image.read_bytes()
    db = read_only(database)
    query = ("SELECT c.source_address,c.source_function_id,c.target_address,c.kind,i.bytes "
             "FROM calls c JOIN instructions i ON c.source_address=i.address ORDER BY c.id")
    cur = iter(db.execute(query))

    def decode(xref, src, site, target, rel):
        origin, owner, dest, mnemonic, raw = next(cur, (None,) * 5)
        require((origin, str(owner or ""), dest) == (int(site, 0), src, int(target, 0)),
                f"Call index differs at {xref}")
        start = origin - base
        require(start >= 0 and data[start:start+len(raw)] == raw, f"Code differs at {site}")
        return classify(origin, raw, mnemonic, dest)

    try:
        result = evaluate(lines(STRUCTURE, "references"), decode)
        require(next(cur, None) is None, "Trailing records")
        return result
    finally:
        db.close()


def lookup(folder=STRUCTURE):
    items = list(records(folder / EXCEPTIONS))
    exceptions = {r["xref"]: r for r in items}
    require(len(exceptions) == len(items), "Duplicate review")
    return exceptions


def check(folder=STRUCTURE):
    exceptions = lookup(folder)

    def read(xref, src, site, target, rel):
        if xref not in exceptions:
            return "match", "A32", ""
        r = exceptions.pop(xref)
        require([r["site"], r["source_id"], r["recorded_target"], r["relation"]] ==
                [site, src, target, rel], f"Wrong transfer review for {xref}")
        return r["outcome"], r["encoding"], r["decoded_target"]

    stats, changes = evaluate(lines(folder, "references"), read)
    require(not exceptions, "Transfer review without a reference")
    verify(folder, stats, changes)
    return stats


def payload(stats, changes):
    return {SUMMARY: (json.dumps(stats, sort_keys=True, indent=2) + "\n").encode(),
            EXCEPTIONS: encode(HEADER) + b"".join(map(encode, changes))}


def verify(folder, stats, changes):
    for name, content in payload(stats, changes).items():
        require((folder / name).read_bytes() == content, f"Mismatch in {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if bool(args.database) != bool(args.image) or args.out and not args.image:
        parser.error("supply --database and --image together for an independent comparison")
    try:
        if not args.database:
            stats = check()
        else:
            stats, changes = compare(args.database, args.image)
            if args.out:
                require(not args.out.resolve().is_relative_to(ROOT.parent) and not args.out.exists(),
                        "Choose a new directory outside the checkout")
                args.out.mkdir(parents=True)
                for name, content in payload(stats, changes).items():
                    with (args.out / name).open("xb") as f:
                        f.write(content)
            else:
                verify(STRUCTURE, stats, changes)
        print(json.dumps(stats, sort_keys=True, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(f"transfer check: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
