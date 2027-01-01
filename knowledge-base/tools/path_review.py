"""Compare stock paths to the historical graph. Preserve both readings at a disagreement."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess

import flow_review
import native_index as ni
import review_transfers as rt
import stock_flow as sf
from native_index import STRUCTURE, address, records, require, function_key
from stock_flow import BASE, mode, site, table

FOLDER = STRUCTURE / "paths"
DELTA = "xref source site recorded_target prior relation result mode target target_mode entry"
VIA = "source site mode register loader base displacement source_load pointer_base"
JUMP = "source site mode target target_mode entry previous"
SWITCH = "source site index form cases distinct destinations"
CALLS = {"extra", "recovered", "changed target", "changed mode"}
LIMITS = {
    "table pattern": "Repeated values in three parallel tables. No route through this slot as instructions.",
    "other mode": "A conflicting instruction occupies this position in a walked stream.",
    "other half": "The site is in the second half of a longer instruction.",
    "target overlap": "The immediate decodes but the target has conflicting path evidence.",
    "outside": "At least the source position is beyond initialized text.",
    "no path": "No route in this bounded walk. Check computed branches and alternate entries.",
    "indirect": "A register supplies the destination. A default pointer can be replaced.",
    "changed target": "The reached mode gives a different immediate destination.",
    "changed mode": "The immediate destination agrees but the encoding label changes.",
    "recovered": "An earlier disputed immediate now has a supporting path.",
    "extra": "The reached call is absent from the historical transfer set.",
    "condition": "Conditional branch target in a reached instruction stream.",
}


def owner(bounds, pc):
    idx = bounds.owner(pc & ~1)
    return function_key(idx) if idx else ""


def exact(bounds, pc):
    idx = bounds.exact.get(pc & ~1)
    return function_key(idx) if idx else ""


def compare(scan, bounds):
    scanned = {k & ~1: (k, t) for k, t in scan.edges()}
    changes = rt.lookup()
    visited = set()
    counts = Counter()
    verified = []
    for raw, src, loc, old, dst, rel in ni.lines(STRUCTURE, "references"):
        if rel not in ni.CALL_TABLE:
            continue
        pc = int(loc, 16)
        detail = changes.get(raw, {})
        prior = detail.get("outcome", "match")
        typ = detail.get("encoding", "A32")
        key = pc | int(str(typ).startswith("T"))
        here = scan.flag(pc) if BASE <= pc < scan.end else 0
        current = "Thumb" if here == sf.T else "A32" if here == sf.A else ""
        result = None
        target = None
        if pc >= scan.end:
            result = "outside"
        elif pc in scanned and rel in ni.LINK:
            require(pc not in visited, "Multiple transfers at one site")
            visited.add(pc)
            branch, dest = scanned[pc]
            if prior != "match":
                result = "recovered"
            elif int(old, 16) != dest & ~1:
                result = "changed target"
            elif key != branch:
                result = "changed mode"
            else:
                counts["unchanged call"] += 1
                continue
            target = dest
        elif rel == "branch_if" and scan.supported(key):
            raw_data = scan.data[pc-BASE:pc-BASE+scan.size(key)]
            possibilities = [t for m, op, t in rt.destinations(pc, raw_data) if m == typ]
            if prior == "match" and int(old, 16) in possibilities:
                counts["unchanged condition"] += 1
                continue
            if prior == "different target" and possibilities == [int(detail["decoded_target"], 16)]:
                target = possibilities[0] | (key & 1)
                result = "condition"
        if result is None:
            if key in scan.calls:
                result = "target overlap"
            elif pc in scan.via or (pc | 1) in scan.via:
                result = "indirect"
            elif here == sf.REST:
                result = "other half"
            elif here in (sf.A, sf.T):
                result = "other mode"
            elif any(a + 0x180 <= pc < a + 0x260 for a in (0x116664, 0x11CC64, 0x123264)):
                result = "table pattern"
            else:
                result = "no path"
        counts[result] += 1
        verified.append((raw, function_key(int(src)) if src else "", loc, old, prior, rel, result, current,
                         site(target) if target else "", mode(target) if target else "",
                         exact(bounds, target) if target else ""))
    for pc, (key, dest) in sorted(scanned.items()):
        if pc not in visited:
            require(not any(r[2] == address(pc) and r[5] == "branch_if" for r in verified),
                    "A new call replaces a conditional. Review separately.")
            counts["extra"] += 1
            verified.append(("", owner(bounds, key), site(key), "", "", "", "extra", mode(key),
                             site(dest), mode(dest), exact(bounds, dest)))
    return verified, counts


def loader(w, register):
    """Recognize only an unconditional pre-indexed word load with no writeback."""
    if w & 0xFF70F000 == 0xE5100000 | (register << 12):
        return (w >> 16) & 15, (w & 4095)*(1 if w & (1 << 23) else -1)
    return None


def pointers(scan, bounds):
    for key, reg in sorted(scan.via.items()):
        if not scan.safe(key):
            continue
        found = None
        source = None
        if not key & 1 and scan.safe(key-4):
            found = loader(scan.word(key-4), reg)
            if found and found[0] < 13 and scan.safe(key-8):
                source = loader(scan.word(key-8), found[0])
        yield (owner(bounds, key), site(key), mode(key), f"r{reg}",
               site(key-4) if found else "", f"r{found[0]}" if found else "", hex(found[1]) if found else "",
               site(key-8) if source and source[1] == 0 else "",
               f"r{source[0]}" if source and source[1] == 0 else "")


def tails(scan, bounds):
    for key, dst in sorted(scan.tail.items()):
        target, src = exact(bounds, dst), owner(bounds, key)
        if target and src and src != target and scan.safe(key) and scan.safe(dst):
            prior = ""
            if not key & 1 and scan.safe(key-4) and scan.word(key-4) & 0xFFFFC000 == 0xE8BD4000:
                prior = "restores lr"
            yield src, site(key), mode(key), site(dst), mode(dst), target, prior


def switches(scan, bounds):
    for key, labels in sorted(scan.switches.items()):
        w = scan.word(key)
        form = "pointers" if w & (1 << 26) else "instructions"
        if form == "instructions":
            labels = [scan.tail.get(p, p) for p in labels]
        yield (owner(bounds, key), site(key), f"r{w & 15}", form, len(labels), len(set(labels)),
               ";".join(map(site, labels)))


def produce(scan):
    require(scan.region == "jpn", "Use the Japanese program for this graph")
    bounds = ni.Boundaries(ni.basic(r) for r in ni.lines(STRUCTURE, "inventory"))
    delta, stats = compare(scan, bounds)
    yield "changes.tsv", table(DELTA, delta)
    summary = {"transfers": dict(stats)}
    for filename, fields, fn in (("register", VIA, pointers), ("jumps", JUMP, tails), ("dispatch", SWITCH, switches)):
        rows = list(fn(scan, bounds))
        summary[filename] = len(rows)
        buf, size, seq = [], 0, 1
        for row in rows:
            length = sum(len(str(x))+1 for x in row)
            if size + length >= 840000:
                yield f"{filename}-{seq:02}.tsv", table(fields, buf)
                buf, size, seq = [], 0, seq+1
            size += length
            buf.append(row)
        if buf:
            yield f"{filename}-{seq:02}.tsv", table(fields, buf)
    yield "counts.json", (json.dumps(summary, sort_keys=True, indent=2) + "\n").encode()


def verify_immediates(image, objdump):
    """Verify every additional or changed direct call with a second disassembler."""
    groups = []
    for r in records(FOLDER / "changes.tsv"):
        if r["result"] in CALLS:
            groups.append((int(r["site"], 16), r["mode"], int(r["target"], 16)))
    groups.sort()
    cases = []
    for pc, isa, dest in groups:
        if isa == "A32" and cases and cases[-1][0][1] == isa and pc - cases[-1][-1][0] < 4096:
            cases[-1].append((pc, isa, dest))
        else:
            cases.append([(pc, isa, dest)])
    done = 0
    pattern = re.compile(r"^\s*([a-f0-9]+):\s+(blx|bl(?:eq|ne|hs|cs|lo|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?)"
                         r"(?:\.\w+)?\s+(0x[0-9a-f]+)\b", re.MULTILINE | re.I)
    for group in cases:
        args = [str(objdump), "-b", "binary", "-m", "arm", "-D", "--no-show-raw-insn",
                "--adjust-vma=" + hex(BASE), "--start-address=" + hex(group[0][0]),
                "--stop-address=" + hex(group[-1][0]+4)]
        if group[0][1] == "Thumb":
            args.extend(["-M", "force-thumb"])
        output = subprocess.run(args + [str(image)], check=True, capture_output=True, timeout=30)
        found = {int(m[1], 16): int(m[3], 16) for m in pattern.finditer(output.stdout.decode("ascii", "replace"))}
        for pc, _, dest in group:
            require(found.get(pc) == dest, f"Different direct call at {address(pc)}")
            done += 1
    return done


def shards(name):
    for path in sorted(FOLDER.glob(name + "-*.tsv")):
        yield from records(path)


def check():
    totals = json.loads((FOLDER / "counts.json").read_text(encoding="utf8"))
    expected = {}
    for name in ("register", "dispatch", "jumps"):
        keys = []
        for r in shards(name):
            pc = int(r["site"], 16)
            require(BASE <= pc < sf.TEXT_END[0] and (not r["source"] or ni.parse_id(r["source"])),
                    "Invalid source")
            if name == "dispatch":
                targets = r["destinations"].split(";")
                require(len(targets) == int(r["cases"]) and len(set(targets)) == int(r["distinct"]) and
                        all(BASE <= int(t, 16) < sf.TEXT_END[0] for t in targets), "Dispatch mismatch")
            keys.append(pc)
        require(sorted(set(keys)) == keys and len(keys) == totals[name], f"Check {name} sites")
    scanned = set()
    counts = Counter()
    for r in records(FOLDER / "changes.tsv"):
        result = r["result"]
        require(list(r) == DELTA.split() and result in LIMITS, "Unknown path outcome")
        if r["xref"]:
            key = int(r["xref"])
            require(key not in expected and result != "extra", "Duplicate correction")
            expected[key] = r
        else:
            require(result == "extra" and not r["prior"] and not r["recorded_target"], "Invalid extra call")
        require((result in CALLS | {"condition"}) == bool(r["target"]), "Wrong immediate")
        if r["target"]:
            require(r["site"] not in scanned and r["mode"] in ("A32", "Thumb") and
                    r["target_mode"] in ("A32", "Thumb") and BASE <= int(r["target"], 16) < sf.TEXT_END[0],
                    "Bad direct site")
            scanned.add(r["site"])
        counts[result] += 1
    prior = rt.lookup()
    for raw, src, loc, old, dst, rel in ni.lines(STRUCTURE, "references"):
        if rel not in ni.CALL_TABLE:
            continue
        r = expected.pop(int(raw), None)
        previous = prior.get(raw, {}).get("outcome", "match")
        if r:
            require((loc, old, rel, previous, function_key(int(src)) if src else "") ==
                    (r["site"], r["recorded_target"], r["relation"], r["prior"], r["source"]),
                    f"Different historical row {raw}")
        else:
            require(previous == "match" and loc not in scanned and int(loc, 16) < sf.TEXT_END[0],
                    f"Unaccounted site {raw}")
            counts["unchanged call" if rel in ni.LINK else "unchanged condition"] += 1
    require(not expected and counts == totals["transfers"], "Unbalanced path totals")
    return totals


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", type=Path, help="Japanese update program")
    p.add_argument("--objdump", type=Path, help="verify new immediate calls with ARM GNU objdump")
    a = p.parse_args()
    if a.objdump and not a.image:
        p.error("Provide the local Japanese program")
    if a.image:
        scan = sf.Walk("jpn", sf.read_image(a.image, "jpn")).survey()
        for name, data in produce(scan):
            require((FOLDER / name).read_bytes() == data, f"Different path survey {name}")
        if a.objdump:
            print("Independently decoded call sites", verify_immediates(a.image, a.objdump))
    print(json.dumps(check(), sort_keys=True))


if __name__ == "__main__":
    main()
