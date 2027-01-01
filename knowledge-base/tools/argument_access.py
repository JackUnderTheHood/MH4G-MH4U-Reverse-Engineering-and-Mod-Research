"""Trace a narrow class of A32 argument-relative field accesses.

Start with four distinct argument registers. Stop at the first branch, call,
conditional instruction, unsupported write or unknown form. A register copy,
an immediate adjustment or one word dereference may extend the path.
The result is an operand relationship. Object type and execution are unknown.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

import native_index as ni
import stock_flow as sf
from native_index import require, address, STRUCTURE, ROOT

ROOTS = ROOT / "fields/arguments"
SCHEMA = "native_id site argument through offset access size type base source"
CHUNK = 12000


def immediate(w):
    count = (w >> 8 & 15)*2
    value = w & 255
    return ((value >> count) | (value << (32-count))) & 0xFFFFFFFF


def memory(w):
    """Only immediate, pre-indexed, no writeback forms with no PC destination."""
    if w & 0xFF200000 == 0xE5000000:
        size = 1 if w & 0x400000 else 4
        kind, disp = "unsigned" if size == 1 else "word", w & 4095
    elif w & 0xFF600090 == 0xE1400090:
        operation = (w >> 5) & 3
        if operation == 1:
            size, kind = 2, "unsigned"
        elif operation in (2, 3) and w & 0x100000:
            size, kind = operation-1, "signed"
        else:
            return None
        disp = ((w >> 4) & 240) | (w & 15)
    elif w & 0xFF200E00 == 0xED000A00:
        size = 8 if w & 0x100 else 4
        kind, disp = "vfp", 4*(w & 255)
    else:
        return None
    return ((w >> 16) & 15, (w >> 12) & 15, disp if w & 0x800000 else -disp,
            "read" if w & 0x100000 else "write", size, kind)


def prefix(code, lo, hi):
    regs = {i: (i, None, 0) for i in range(4)}
    for pc in range(lo, min(hi+1, lo+256, sf.TEXT_END[0]), 4):
        if not regs:
            break
        w = sf.WORD.unpack_from(code, pc-sf.BASE)[0]
        if w >> 28 != 14:
            break
        if sf.frame(w) or w & 0xFFFF0E00 == 0xED2D0A00 or w == 0xE320F000:
            continue
        if sf.arm_exit(w) or w & 0x0E000000 == 0x0A000000:
            break
        field = memory(w)
        if field:
            rn, rd, disp, direction, size, kind = field
            origin = regs.get(rn)
            if origin:
                arg, step, addend = origin
                yield pc, arg, step, addend+disp, direction, size, kind, rn, disp
            if direction == "read" and kind != "vfp":
                regs.pop(rd, None)
                if origin and origin[1] is None and size == 4 and rd < 13:
                    regs[rd] = (origin[0], addend+disp, 0)
            continue
        rd, rn = w >> 12 & 15, w >> 16 & 15
        if w & 0xFFFF0FF0 == 0xE1A00000:
            value = regs.get(w & 15)
            regs.pop(rd, None)
            if value and rd < 13:
                regs[rd] = value
        elif w & 0xFFF00000 in (0xE2800000, 0xE2400000):
            origin = regs.get(rn)
            regs.pop(rd, None)
            if origin and rd < 13:
                shift = immediate(w) * (-1 if w & 0x00400000 else 1)
                if abs(origin[2]+shift) <= 0xFFFFF:
                    regs[rd] = origin[0], origin[1], origin[2]+shift
        elif w & 0xFFFF0000 in (0xE3A00000, 0xE3E00000):
            regs.pop(rd, None)
        elif w & 0xFFF0F000 in (0xE3500000, 0xE3100000) or w & 0xFFF0FFF0 == 0xE1500000:
            continue
        else:
            break


def generate(image, database):
    ni.check_identity("database", database)
    code = sf.read_image(image, "jpn")
    positions = sf.load("jpn")
    starts = {}
    pending = {}
    for row in ni.lines(STRUCTURE, "inventory"):
        key, lo, hi = row[0], int(row[2], 16), int(row[3], 16)
        if lo not in positions or not set(positions[lo]["evidence"].split(";")) & {"table", "linked"}:
            continue
        starts[key] = lo
        for data in prefix(code, lo, hi):
            pending[data[0]] = (key, data)
    # Retain only sites whose owner, addressing form and bytes are also in the historical index.
    db = ni.read_only(database)
    rows = []
    try:
        for key, data in pending.values():
            pc, arg, step, pos, direction, width, kind, reg, disp = data
            match = db.execute("SELECT function_id,bytes,mnemonic,operands FROM instructions WHERE address=?",
                               (pc,)).fetchone()
            if not match or ni.function_key(match[0] or 0) != key or code[pc-sf.BASE:pc-sf.BASE+4] != match[1]:
                continue
            _, _, name, operands = match
            expected = "ldr" if direction == "read" else "str"
            if kind == "vfp":
                expected = "v" + expected + "." + str(width*8)
            elif width != 4:
                expected += ("s" if kind == "signed" else "") + ("b" if width == 1 else "h")
            require(expected == name, "Unexpected width or operation at " + address(pc))
            stem = f"[r{reg}"
            require(stem+"," in operands or stem+"]" in operands, "Register mismatch at " + address(pc))
            rows.append((key, address(pc), f"r{arg}", "" if step is None else hex(step), hex(pos),
                         direction, width, kind, f"r{reg}", hex(disp)))
        asked = {int(r[1], 16): r for r in rows}
        supplied = set()
        repairs = []
        query = "SELECT instruction_address,function_id,base_register,offset FROM memory_accesses"
        for pc, idx, base, old in db.execute(query):
            if pc not in asked:
                continue
            row = asked[pc]
            require(pc not in supplied and ni.function_key(idx) == row[0] and base == row[8],
                    "Inconsistent memory operand")
            supplied.add(pc)
            disp = int(row[9], 16)
            if disp != old:
                operand = db.execute("SELECT operands FROM instructions WHERE address=?", (pc,)).fetchone()[0]
                require(old == 0 and f"#DAT_{disp:08x}]" in operand, "Review a new displacement discrepancy")
                repairs.append((row[0], row[1], old, row[9], "symbolic displacement"))
        require(len(supplied) == len(rows), "Memory operand evidence changed")
    finally:
        db.close()
    yield "repairs.tsv", sf.table("native_id site previous displacement reason", repairs)
    for n in range(0, len(rows), CHUNK):
        yield f"{n//CHUNK+1:02}.tsv", sf.table(SCHEMA, rows[n:n+CHUNK])
    summary = dict(starts=len(starts), accesses=len(rows), functions=len({r[0] for r in rows}),
                   through=sum(bool(r[3]) for r in rows), directions=dict(Counter(r[5] for r in rows)),
                   unconfirmed=len(pending)-len(rows), symbolic_displacements=len(repairs))
    yield "counts.json", (json.dumps(summary, indent=2, sort_keys=True)+"\n").encode()


def check():
    counts = Counter()
    ids, seen = set(), set()
    through = 0
    for row in data():
        idx, pc, arg, step, pos, direction, width, kind, reg, disp = row
        require(pc not in seen and arg in {"r0","r1","r2","r3"} and width in (1, 2, 4, 8)
                and kind in ("word", "vfp", "unsigned", "signed"), "Invalid argument path")
        ids.add(idx)
        seen.add(pc)
        through += int(step is not None)
        counts[direction] += 1
    info = json.loads((ROOTS/"counts.json").read_text(encoding="utf8"))
    require(len(ids) == info["functions"] and len(seen) == info["accesses"] and
            counts == info["directions"] and through == info["through"], "Argument totals changed")
    require(len(list(ni.records(ROOTS / "repairs.tsv"))) == info["symbolic_displacements"], "Check field repairs")
    return info


def data():
    for path in sorted(ROOTS.glob("[0-9][0-9].tsv")):
        for r in ni.records(path):
            require(list(r) == SCHEMA.split(), "Incorrect columns")
            yield (r["native_id"], int(r["site"], 16), r["argument"], int(r["through"], 16) if r["through"] else None,
                   int(r["offset"], 16), r["access"], int(r["size"]), r["type"], r["base"], int(r["source"], 16))


def install(con):
    con.execute("""CREATE TABLE argument_access(native_id TEXT, site INTEGER PRIMARY KEY, argument TEXT,
        through INTEGER, offset INTEGER, access TEXT, size INTEGER, type TEXT, base TEXT, displacement INTEGER)""")
    con.executemany("INSERT INTO argument_access VALUES (?,?,?,?,?,?,?,?,?,?)", data())
    con.execute("CREATE INDEX arg_base ON argument_access(native_id,site)")
    con.execute("CREATE INDEX arg_field ON argument_access(offset,through,argument)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", type=Path)
    p.add_argument("--database", type=Path)
    a = p.parse_args()
    if a.database or a.image:
        if not a.database or not a.image:
            p.error("Provide both native inputs")
        for name, body in generate(a.image, a.database):
            require((ROOTS / name).read_bytes() == body, f"Different argument accesses in {name}")
    print(json.dumps(check(), sort_keys=True))


if __name__ == "__main__":
    main()
