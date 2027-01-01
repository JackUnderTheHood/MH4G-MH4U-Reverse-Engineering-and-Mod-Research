"""Compare reachable instruction paths in three verified programs.

Discovery runs once per image. Its only inputs are that image and its segment
limits. The second pass uses those observations, never a prior match or a list
of ported hooks, to select structural witnesses. No image or digest of a
function body is exported.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import argparse
import hashlib
import json
import struct

import stock_flow as sf
from entry_match import BASE, REGIONS
from native_index import ROOT, address, records, require

FOLDER = ROOT / "regional/reach"
TEXT, DATA, GLOBAL, SCALAR, LABEL, INVALID = range(1, 7)


def value(scan, pc):
    if pc < BASE or pc & 3 or pc + 4 > BASE + len(scan.data):
        return (INVALID, 0)
    v = scan.word(pc)
    if BASE <= v < scan.end:
        return (TEXT, v)
    if scan.ro[0] <= v < scan.ro[1]:
        off = v - BASE
        i = scan.data.find(b"\0", off, off + 128)
        if 5 <= i - off and all(32 <= b < 127 for b in scan.data[off:i]):
            return (LABEL, hashlib.sha256(scan.data[off:i]).hexdigest())
        return (DATA, v)
    if (scan.ro[1] + 4095) & ~4095 <= v < 0x02000000:
        return (GLOBAL, v)  # possible RAM address only
    return (SCALAR, v)


def describe(scan, start):
    visited, blocks, transfers = scan.body(start)
    if not visited:
        return None
    edges = {k: v for k, v in transfers}
    ops, links, literals, tables = [], [], [], []
    unsafe = 0
    for key in sorted(visited):
        pc, thumb = key & ~1, key & 1
        off = key - start
        if not scan.safe(key):
            unsafe += 1
        literal = None
        if thumb:
            op = scan.half(pc)
            step = 4 if op >> 11 == 30 else 2
            second = scan.half(pc + 2) if step == 4 else 0
            branch = sf.decode_thumb(pc, op, second)
            stop = sf.thumb_exit(op)
            if op & 0xF800 == 0x4800:
                literal = ((pc + 4) & ~3) + (op & 255) * 4
                op &= ~255
            if branch and (branch[1] or key in edges):
                op = ((op & 0xF800) << 16 | (second & 0xF800) if step == 4
                      else op & (0xF800 if op >> 11 == 28 else 0xFF00))
        else:
            op = scan.word(pc)
            step = 4
            branch = sf.decode_arm(pc, op)
            stop = sf.arm_exit(op)
            if op & 0x0F7F0000 == 0x051F0000:
                literal = pc + 8 + (1 if op & 0x00800000 else -1) * (op & 4095)
                op &= ~0x00800FFF
            if branch and (branch[1] or key in edges):
                op &= 0xFE000000 if op >> 28 == 15 else 0xFF000000
        ops.append((off, op))
        if literal is not None:
            kind, v = value(scan, literal)
            if kind == INVALID:
                unsafe += 1
            literals.append((off, kind, v))
        if key in scan.switches:
            jump = tuple(d - start for d in scan.switches[key])
            tables.append((off, jump))
            if any(d not in visited for d in scan.switches[key]):
                unsafe += 1
        if key in scan.calls:
            links.append((off, scan.calls[key], "link"))
        elif key in edges:
            links.append((off, edges[key], "exit"))
        elif branch and (branch[1] or branch[0] not in visited):
            unsafe += 1
        if not stop and key not in scan.tail and key + step not in visited:
            unsafe += 1
    layout = (start & 1, ops, sorted(k-start for k in blocks), tables,
              [(off, dest & 1, kind) for off, dest, kind in links])
    shape = hashlib.sha256(repr(layout).encode())
    loose = shape.hexdigest()
    values = [(off, kind, v if kind in (SCALAR, LABEL) else None) for off, kind, v in literals]
    shape.update(repr(values).encode())
    return dict(key=start, mode=sf.mode(start), count=len(ops), blocks=len(blocks), lo=min(visited),
                hi=max(visited), issues=unsafe, strict=shape.hexdigest(), loose=loose,
                links=links, literals=literals, slots=scan.table.get(start, []))


def inspect(scan):
    info = {}
    for row in sf.summary(scan):
        key = int(row[0], 16) | int(row[1] == "Thumb")
        d = describe(scan, key)
        if d:
            info[key] = d
    return info


def index(data, field):
    groups = defaultdict(list)
    for k, d in data.items():
        groups[d[field]].append(k)
    return groups


def unique(datasets, field="strict"):
    pools = [index(ds, field) for ds in datasets]
    for token, keys in pools[0].items():
        if len(keys) == 1 and all(len(p.get(token, ())) == 1 for p in pools[1:]):
            yield tuple(p[token][0] for p in pools)


def rows_for(datasets, keys):
    return tuple(ds[key] for ds, key in zip(datasets, keys, strict=True))


def usable(rows, threshold=6):
    return all(d["count"] >= threshold and not d["issues"] for d in rows)


def anchors(datasets):
    """Only other unique strict local traces can vote. No propagated votes."""
    fixed = {}
    for keys in unique(datasets):
        if usable(rows_for(datasets, keys), 10):
            fixed[keys[0]] = keys
    return fixed


def acquire(datasets):
    fixed = anchors(datasets)
    owners = defaultdict(list)
    pointers = defaultdict(set)
    alternatives = defaultdict(set)
    for keys in fixed.values():
        rows = rows_for(datasets, keys)
        for edge in zip(*(d["links"] for d in rows), strict=True):
            targets = tuple(v[1] for v in edge)
            if (all(t in ds for t, ds in zip(targets, datasets)) and
                    all(t < d["lo"] or t > d["hi"] for t, d in zip(targets, rows))):
                owners[targets].append((keys[0], edge[0][0], edge[0][2]))
                alternatives[targets[0]].add(targets)
        for ref in zip(*(d["literals"] for d in rows), strict=True):
            if ref[0][1] in (DATA, GLOBAL, TEXT):
                pointers[tuple(v[2] for v in ref)].add(keys[0])
    ordered = [sorted(ds) for ds in datasets]
    neighbors = [{k: tuple(arr[i-1:i]) + tuple(arr[i+1:i+2]) if 0 < i < len(arr)-1 else ()
                  for i, k in enumerate(arr)} for arr in ordered]
    slots = [{slot: k for k, d in ds.items() for slot in d["slots"]} for ds in datasets]
    slot_bands = []
    for region, ds in enumerate(datasets):
        inverse = {triple[region]: jp for jp, triple in fixed.items()}
        votes = defaultdict(list)
        for pc, dest in slots[region].items():
            before, after = inverse.get(slots[region].get(pc-4)), inverse.get(slots[region].get(pc+4))
            if before and after and before != after and dest not in (slots[region][pc-4], slots[region][pc+4]):
                votes[before, after].append(dest)
        slot_bands.append(votes)
    side = defaultdict(int)
    for band, values in slot_bands[0].items():
        if len(values) == 1 and all(len(d.get(band, ())) == 1 for d in slot_bands[1:]):
            trio = tuple(d[band][0] for d in slot_bands)
            side[trio] += 1
            alternatives[trio[0]].add(trio)
    for strength in ("strict", "loose"):
        for keys in unique(datasets, strength):
            alternatives[keys[0]].add(keys)
    return fixed, alternatives, owners, side, pointers, neighbors


def assess(datasets, facts, keys):
    fixed, alternatives, owners, side, pointers, neighbors = facts
    rows = rows_for(datasets, keys)
    jp = keys[0]
    strict = len({d["strict"] for d in rows}) == 1
    matched = len({d["loose"] for d in rows}) == 1
    result = dict(shape="strict" if strict else "body" if matched else "diff",
                  mode=rows[0]["mode"] if len({d["mode"] for d in rows}) == 1 else "mixed",
                  instructions=min(d["count"] for d in rows), blocks=min(d["blocks"] for d in rows),
                  issues=sum(d["issues"] for d in rows), independent=int(fixed.get(jp) == keys),
                  choices=len(alternatives.get(jp, ())), neighbors=0, table=side.get(keys, 0))
    support = owners.get(keys, ())
    result.update(callers=len({k for k, off, kind in support if kind == "link"}),
                  jumps_in=len({k for k, off, kind in support if kind == "exit"}),
                  one_caller=address(min(k & ~1 for k, off, kind in support)) if support else "")
    refs = Counter()
    for adj in zip(*(d[k] for d, k in zip(neighbors, keys))):
        if adj == fixed.get(adj[0]):
            result["neighbors"] += 1
    if matched:
        targets = set()
        for edge in zip(*(d["links"] for d in rows), strict=True):
            triple = tuple(v[1] for v in edge)
            if triple[0] in fixed and all(t < d["lo"] or t > d["hi"] for t, d in zip(triple, rows)):
                if fixed[triple[0]] != triple:
                    refs["opposed"] += 1
                else:
                    targets.add((triple[0], edge[0][2]))
        for _, kind in targets:
            refs["callees" if kind == "link" else "jumps_out"] += 1
        for ref in zip(*(d["literals"] for d in rows), strict=True):
            if len({t[1] for t in ref}) > 1:
                continue
            kind, refs_at = ref[0][1], tuple(v[2] for v in ref)
            if kind in (SCALAR, LABEL) and len(set(refs_at)) == 1:
                refs["scalars" if kind == SCALAR else "strings"] += 1
            elif pointers.get(refs_at, set()) - {jp}:
                refs["globals" if kind == GLOBAL else "pointers"] += 1
    for label in ("callees", "jumps_out", "opposed", "scalars", "strings", "globals", "pointers"):
        result[label] = refs[label]
    return result


def strong(row):
    """A complete strict unique trace plus external evidence and no detected competing vote."""
    if (row["mode"] != "A32" or row["shape"] != "strict" or int(row["issues"]) or
            int(row["opposed"]) or int(row["choices"]) != 1 or not int(row["independent"])):
        return False
    incoming = int(row["callers"]) + int(row["jumps_in"]) + int(row["table"])
    outgoing = int(row["callees"]) + int(row["jumps_out"])
    return (int(row["instructions"]) >= 10 and
            (incoming > 0 or (outgoing >= 2 and int(row["blocks"]) >= 2)))


FIELDS = ("shape mode instructions blocks issues independent choices neighbors table callers jumps_in "
          "one_caller callees jumps_out opposed scalars strings globals pointers")
HEADER = "jpn usa eur " + FIELDS
