"""Find shared stretches of local A32 paths, including differently built bodies.

A window follows visited instruction addresses in local sorted order. It can
span a basic block boundary or a hole, so it cannot be used as a byte pattern
for patching. The algorithm does not know the Japanese index, DC or any hook.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from hashlib import blake2b
from struct import Struct

import stock_flow as sf

WIDTH = 8
STEP = 7
WORD = Struct("<I")


def token(w):
    if w & 0x0E000000 == 0x0A000000:
        return w & (0xFE000000 if w >> 28 == 15 else 0xFF000000)
    if w & 0x0F7F0000 == 0x051F0000:
        return w & ~0x00800FFF
    return w


def serial(scan):
    """Return compact local traces with their per-position PCs. Keep them in memory."""
    for row in sf.summary(scan):
        if row[1] != "A32":
            continue
        key = int(row[0], 16)
        positions, _, _ = scan.body(key)
        if not positions or any(k & 1 for k in positions):
            continue
        addresses = sorted(positions)
        values = b"".join(WORD.pack(token(scan.word(pc))) for pc in addresses)
        yield key, addresses, values


def sample(blob):
    """Deterministic window minima. Select every window in very short traces."""
    total = len(blob)//4 - WIDTH + 1
    if total <= 0:
        return
    queue = deque()
    last = -1
    for pos in range(total):
        word = blob[pos*4:(pos+WIDTH)*4]
        val = blake2b(word, digest_size=16).digest()
        while queue and queue[0][1] <= pos - STEP:
            queue.popleft()
        while queue and queue[-1][0] >= val:
            queue.pop()
        queue.append((val, pos))
        if total < STEP:
            yield val, pos
        elif pos >= STEP-1 and queue[0][1] != last:
            yield queue[0]
            last = queue[0][1]


def exclusive(traces, subset=None):
    found = {}
    for key, blob in traces.items():
        for token_id, position in sample(blob):
            if subset is not None and token_id not in subset:
                continue
            found[token_id] = None if token_id in found else (key, position)
    return {k: v for k, v in found.items() if v is not None}


def landmarks(traces):
    """Require a window to occur exactly once per program in the sampled populations."""
    groups = defaultdict(list)
    japan = exclusive(traces[0])
    america = exclusive(traces[1], japan)
    europe = exclusive(traces[2], america)
    for k, eu in europe.items():
        keys, positions = tuple(zip(japan[k], america[k], eu))
        # Never rely on digest equality alone.
        if len({data[pc][off*4:(off+WIDTH)*4] for data, pc, off in zip(traces, keys, positions)}) == 1:
            groups[keys].append(positions)
    return groups


def summarize(rows, sizes):
    """Coverage includes overlapping windows only once. Record changes in relative placement."""
    ordered = sorted(rows)
    continuous = 0
    low = high = None
    starts = []
    covered = [0]*3
    for i in range(3):
        end = 0
        for x in sorted(r[i] for r in ordered):
            covered[i] += x + WIDTH - max(x, end)
            end = x + WIDTH
    chunks = 0
    for triple in ordered:
        if high is None or any(b - a != triple[0] - high[0] for a, b in zip(high, triple)) or triple[0] > high[0]+WIDTH:
            low = triple
            chunks += 1
        high = triple
        continuous = max(continuous, high[0] - low[0] + WIDTH)
        starts.append(triple)
    return dict(windows=len(ordered), runs=chunks, longest=continuous,
                min_coverage=min(c*1000//n for c, n in zip(covered, sizes)),
                ordered=int(all(a < b and x < y for (_,a,x), (_,b,y) in zip(ordered, ordered[1:]))),
                **{region+"_size": n for region, n in zip(sf.REGIONS, sizes)},
                **{region+"_covered": c for region, c in zip(sf.REGIONS, covered)},
                **{region+"_first": p for region, p in zip(sf.REGIONS, starts[0])})


def compare(traces):
    evidence = {}
    votes = [Counter() for _ in traces]
    for keys, rows in landmarks(traces).items():
        sizes = [len(ds[pc])//4 for ds, pc in zip(traces, keys)]
        evidence[keys] = summarize(rows, sizes)
        for counter, k in zip(votes, keys):
            counter[k] += 1
    for keys, proof in evidence.items():
        proof["alternatives"] = max(c[k] for c, k in zip(votes, keys)) - 1
    return evidence


def consistent(proof):
    return bool(proof and int(proof["ordered"]) and not int(proof["alternatives"]) and
                int(proof["windows"]) >= 3 and int(proof["longest"]) >= 12 and
                int(proof["min_coverage"]) >= 450)
