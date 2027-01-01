"""Audit disputed transfers without changing the historical ledger or guessing function boundaries."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import native_index as ni
import review_transfers as rt
from entry_match import BASE, TEXT_END
from native_index import ROOT, STRUCTURE, address, require, records

PATH = STRUCTURE / "flow-review.tsv"
COLS = "xref source site recorded_target relation previous finding mode target alternative entry alternative_entry origin rule".split()
# Hand-reviewed local Thumb streams with a different interpretation in the source listing.
# Adjacent Thumb calls and returns are corroboration, not proof of execution.
THUMB = {1349, 1350, 1354, 1357, 1372, 100581, 100993, 101003, 101073, 101103}
# Literal loaders observed in the Japanese listing, before register calls.
# The first three read through a table once. The record with two choices has two incoming paths.
LITERAL = {
    7933: (0x12E814,), 7938: (0x12E818,), 7942: (0x12E81C,),
    100639: (0x30268C,), 216736: (0x55B860, 0x55B864),
    547348: (0xACEDE0,), 547350: (0xACEDE0,),
}
DEFAULTS = {
    25283: (0xD45C3C, 0xD45C40), 25327: (0xD4F98C, 0xD4F990),
    25520: (0xD66E90, 0xD66E94), 25524: (0xD68B1C, 0xD68B20),
}
RELEASE = {705505, 710434, 710437}
RULES = {
    "prefix": "Initial 32-byte call sequence before the first JPN ID. Its following jump is separate.",
    "exit": "Unconditional transfer at the end of the unnumbered startup prefix.",
    "segment": "Outside initialized code. Preserve the historical decode without treating it as a code edge.",
    "misaligned": "A32 is impossible here and the reviewed Thumb forms do not support the recorded transfer.",
    "suffix": "The operand includes a two-byte addend. The A32 immediate agrees with the full expression.",
    "thumb": "The surrounding Thumb stream changes the interpretation. Use the paired halfwords.",
    "table": "One pointer read through a literal-selected table. A dynamic replacement would change the target.",
    "optional": "The register can contain an override. The shown target is the fallback only.",
    "choice": "Two literal-selected targets reach the same call through distinct paths.",
    "fixed": "The callback comes from a fixed literal via a saved register.",
    "slot": "The shown callback is installed only on the default path. A caller can supply another.",
}


def selected():
    for num, src, loc, target, dst, rel in ni.lines(STRUCTURE, "references"):
        pc, key = int(loc, 16), int(num)
        if key <= 9 or (rel in ni.CALL_TABLE and pc >= TEXT_END[0]):
            yield key, src, pc, int(target, 16), rel


def disputed():
    for row in records(STRUCTURE / "transfer-exceptions.tsv"):
        if row["outcome"] != "match":
            yield (int(row["xref"]), row["source_id"], int(row["site"], 16),
                   int(row["recorded_target"], 16), row["relation"])


def group():
    unique = {}
    for values in (*selected(), *disputed()):
        key = values[0]
        require(unique.setdefault(key, values) == values, f"Different historical identities for {key}")
    return dict(sorted(unique.items()))


def read_word(code, pc):
    require(BASE <= pc <= BASE + len(code) - 4 and pc % 4 == 0, "Invalid literal location")
    return struct.unpack_from("<I", code, pc - BASE)[0]


def register_targets(key, owner, code):
    if key in LITERAL:
        origins = LITERAL[key]
        pointers = [read_word(code, pc) for pc in origins]
        if key in (7933, 7938, 7942):
            return "table", [read_word(code, pointers[0])], [*origins, *pointers]
        if key == 100639:
            require(pointers[0] % 2 == 1, "Thumb fallback lost its mode bit")
            return "optional", [pointers[0] - 1], origins
        return ("choice" if len(origins) == 2 else "fixed"), pointers, origins
    origin = DEFAULTS[owner][int(key in RELEASE)]
    return "slot", [read_word(code, origin)], [origin]


def external_check(executable, image, pc, mode, opcode, destination=None):
    """Only the instruction under review goes to the independent host disassembler."""
    args = [str(executable), "-b", "binary", "-m", "arm", "-D", "--no-show-raw-insn",
            "--adjust-vma=" + hex(BASE), "--start-address=" + hex(pc),
            "--stop-address=" + hex(pc + (2 if mode == "T16" else 4))]
    if mode.startswith("T"):
        args.extend(["-M", "force-thumb"])
    result = subprocess.run(args + [str(image)], check=True, capture_output=True, timeout=30)
    pattern = rf"^\s*0*{pc:x}:\s+([a-z]+)(?:\.\w+)?\s+(\S+)"
    match = re.search(pattern, result.stdout.decode("ascii", "replace"), re.M | re.I)
    require(match and match[1].lower() == opcode, f"Independent opcode mismatch at {address(pc)}")
    if destination is not None:
        require(int(match[2], 16) == destination, f"Independent destination mismatch at {address(pc)}")


def generate(database, image, objdump=None):
    ni.check_identity("database", database)
    identity = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))["jpn"]
    require(ni.file_hash(image) == identity["code_sha256"], "Wrong program for this review")
    code = image.read_bytes()
    entries = {int(r[2], 16): r[0] for r in ni.lines(STRUCTURE, "inventory")}
    previous = {int(r["xref"]): r for r in records(STRUCTURE / "transfer-exceptions.tsv")}
    db = ni.read_only(database)
    output = []
    try:
        for key, src, pc, old, rel in group().values():
            row = db.execute("SELECT function_id,bytes,mnemonic,operands FROM instructions WHERE address=?",
                             (pc,)).fetchone()
            owner = int(src or 0)
            require(row and (row[0] or 0) == owner, f"Source mismatch for {key}")
            _, chunk, op, arg = row
            off = pc - BASE
            require(code[off:off+len(chunk)] == chunk, f"Stock mismatch at {key}")
            prior = previous.get(key, {}).get("outcome", "match" if key != 9 else "jump")
            values, origins = [], []
            operand = arg.split(";")[0].strip()
            if pc >= TEXT_END[0]:
                rule, mode, finding = "segment", "", "outside code"
            elif key <= 9:
                require(not owner and pc == BASE + (key-1)*4, "Unnumbered prefix changed")
                rule, mode, finding = ("exit" if key == 9 else "prefix"), "A32", ("jump" if key == 9 else "call")
                values = [dest for m, typ, dest in rt.destinations(pc, chunk) if m == mode and typ == op]
                require(values == [old], f"Unexpected startup destination {key}")
            elif key in THUMB:
                first, second = struct.unpack("<HH", chunk)
                require(first >> 11 == 30 and second >> 11 in (29, 31), f"Not a Thumb long call at {key}")
                mode, op = "T32", ("bl" if second >> 11 == 31 else "blx")
                rule, finding = "thumb", "call"
                # ARMv6K Thumb long-call encoding. Check against the independent existing decoder too.
                delta = rt.signed(((first & 2047) << 12) | ((second & 2047) << 1), 23)
                target = pc + 4 + delta
                if op == "blx":
                    target &= ~3
                values = [target]
                require((mode, op, target) in rt.destinations(pc, chunk), f"Thumb target mismatch at {key}")
            elif prior == "different target":
                require(pc % 4 == 0 and re.fullmatch(r"(?:LAB|FUN)_[0-9a-fA-F]{8}\+2", operand),
                        f"Unsupported label addend at {key}")
                mode, rule = "A32", "suffix"
                finding = "conditional" if rel == "branch_if" else "call"
                values = [dest for m, typ, dest in rt.destinations(pc, chunk) if m == mode and typ == op]
                require(values == [old+2] and values[0] == int(previous[key]["decoded_target"], 16),
                        f"Addend disagrees at {key}")
            elif key in LITERAL or owner in DEFAULTS:
                require(op == "blx" and re.match(r"r\d+\b", operand), f"Missing register call {key}")
                mode, finding = ("T16" if len(chunk) == 2 else "A32"), "register call"
                word = int.from_bytes(chunk, "little")
                require((word & 0xFF87 == 0x4780) if len(chunk) == 2 else
                        (word & 0x0FFFFFF0 == 0x012FFF30), f"Register form changed {key}")
                rule, values, origins = register_targets(key, owner, code)
                require((old + 2 if rule == "table" else old) in values, f"Callback evidence changed at {key}")
            else:
                require(pc % 4 == 2 and len(chunk) == 4 and not list(rt.destinations(pc, chunk))
                        and not list(rt.destinations(pc, chunk[:2])), f"Unreviewed instruction at {key}")
                rule, mode, finding = "misaligned", "", "unsupported"
            require(all(BASE <= v < TEXT_END[0] for v in values), f"Target outside initialized code {key}")
            if objdump and mode:
                external_check(objdump, image, pc, mode, op, values[0] if finding != "register call" else None)
            output.append([str(key), ni.function_key(owner) if owner else "", address(pc), address(old), rel,
                           prior, finding, mode, *([address(v) for v in values] + ["",""])[:2],
                           *([entries.get(v, "") for v in values] + ["",""])[:2],
                           ";".join(address(v) for v in origins), rule])
    finally:
        db.close()
    return ("\t".join(COLS) + "\n" + "".join("\t".join(r)+"\n" for r in output)).encode()


def check(path=PATH):
    """Reconcile every annotation against the unchanged public graph."""
    expected = group()
    items = list(records(path))
    require(items and list(items[0]) == COLS and [int(r["xref"]) for r in items] == list(expected),
            "Incomplete or unordered flow review")
    entries = {r[2]: r[0] for r in ni.lines(STRUCTURE, "inventory")}
    prior = {int(r["xref"]): r["outcome"] for r in records(STRUCTURE / "transfer-exceptions.tsv")}
    outcomes = Counter()
    stats = Counter()
    for row, (key, src, pc, old, rel) in zip(items, expected.values()):
        source = ni.function_key(int(src)) if src else ""
        rule = row["rule"]
        require([source, address(pc), address(old), rel, prior.get(key, "jump" if key == 9 else "match")] ==
                [row[k] for k in COLS[1:6]] and rule in RULES, f"Inconsistent historical row {key}")
        mode, target = row["mode"], row["target"]
        kind = row["finding"]
        require((rule == "segment") == (pc >= TEXT_END[0]) and
                (key in THUMB) == (rule == "thumb") and (key <= 9) == (rule in {"prefix", "exit"}),
                f"Review scope changed at {key}")
        if rule in {"segment", "misaligned"}:
            require(not mode and not target and (rule == "segment" or pc % 4 == 2) and
                    kind == ("outside code" if rule == "segment" else "unsupported"), f"Invalid rejection {key}")
        elif rule in {"prefix", "exit", "suffix", "thumb"}:
            require(mode == ("T32" if rule == "thumb" else "A32") and target and
                    kind == ("jump" if key == 9 else "conditional" if rel == "branch_if" else "call"),
                    f"Unexpected immediate {key}")
            if rule != "thumb":
                require(target == address(old + 2 * (rule == "suffix")), f"Unexpected target {key}")
        else:
            require(kind == "register call" and mode == ("T16" if key == 100639 else "A32") and row["origin"]
                    and address(old + 2 * (rule == "table")) in (target, row["alternative"]),
                    f"Missing register analysis {key}")
            literal = LITERAL.get(key) or (DEFAULTS[int(src)][int(key in RELEASE)],)
            references = tuple(int(s, 16) for s in row["origin"].split(";"))
            require(references[:len(literal)] == literal and len(references) == len(literal) + (rule == "table"),
                    f"Wrong literal site {key}")
        require(bool(row["origin"]) == (kind == "register call") and bool(row["alternative"]) == (rule == "choice"),
                f"Invalid alternatives at {key}")
        for d, e in ((target, row["entry"]), (row["alternative"], row["alternative_entry"])):
            require(e == entries.get(d, "") and (not d or
                    BASE <= int(d, 16) < TEXT_END[0] and int(d, 16) % 2 == 0), f"Invalid entry {key}")
        family = "call" if rel in ni.LINK else "conditional" if rel == "branch_if" else "jump"
        outcomes[(row["previous"] == "match", family, kind)] += 1
        stats[rule] += 1
    require(stats == Counter(segment=323, misaligned=51, thumb=10, suffix=19, prefix=8, exit=1,
                             table=3, choice=1, slot=15, optional=1, fixed=2), "Unreviewed transfer changes")
    return {"rows": len(items), "rules": dict(sorted(stats.items())), "outcomes": {
        " / ".join(("matched" if m else "unmatched", f, k)): n
        for (m, f, k), n in sorted(outcomes.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, help="read-only Japanese instruction index")
    parser.add_argument("--image", type=Path, help="Japanese update program")
    parser.add_argument("--objdump", type=Path, help="independent ARM GNU objdump executable")
    parser.add_argument("--output", type=Path, help="new private TSV to compare")
    args = parser.parse_args()
    if any((args.database, args.image, args.objdump, args.output)):
        if not all((args.database, args.image)):
            parser.error("Specify both inputs for offline reconstruction")
        data = generate(args.database, args.image, args.objdump)
        if args.output:
            require(not args.output.resolve().is_relative_to(ROOT.parent), "Choose an external output")
            with args.output.open("xb") as output:
                output.write(data)
        require(data == PATH.read_bytes(), "Offline reconstruction differs")
    print(json.dumps(check(), sort_keys=True))


if __name__ == "__main__":
    main()
