"""Compare entry locations in the three stock images without executing any guest code.

Inputs to match() are the local images and the Japanese metadata only. No regional
offset list or pre-existing answer is used to find candidates. Positions in this
module are offsets from the common image base.
"""
from __future__ import annotations

from array import array
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import struct
import sys

import native_index as ni
import review_transfers as transfer

REGIONS = ("jpn", "usa", "eur")
BASE = 0x00100000
# Initialized segment limits, excluding page padding. See the regional source record.
TEXT_END = (0x00DCDCD4, 0x00DEC734, 0x00DEC784)
RODATA = ((0x00DCE000, 0x00E9F250), (0x00DED000, 0x00EBFD90), (0x00DED000, 0x00EBFD90))
CAP = 512
KEY = 16
WINDOW = 40
U32 = struct.Struct("<I")


def words(data):
    result = array("I", data)
    ni.require(result.itemsize == 4, "This comparison needs 32-bit array words")
    if sys.byteorder == "big":
        result.byteswap()
    return result


def normalized(data):
    """Mask the displacement in branch-shaped words. Never interpret this as disassembly."""
    result = words(data)
    for i, value in enumerate(result):
        if value & 0x0E000000 == 0x0A000000:
            result[i] = value & 0xFF000000
    if sys.byteorder == "big":
        result.byteswap()
    return result.tobytes()


def call_target(data, site):
    if site < 0 or site % 4 or site + 4 > len(data):
        return None
    for mode, mnemonic, dst in transfer.destinations(site, data[site:site + 4]):
        # A conditional BLS starts with the letters BL, but its link bit is clear.
        if mode == "A32" and (mnemonic == "blx" or U32.unpack_from(data, site)[0] & 0x01000000):
            return dst if dst < len(data) else None
    return None


def common(left, right, a, b, ceiling):
    limit = min(ceiling, len(left) - a, len(right) - b)
    for step in range(0, limit - 3, 4):
        if left[a + step:a + step + 4] != right[b + step:b + step + 4]:
            return step
    return max(0, limit // 4 * 4)


def hits(data, keys):
    positions = {key: [] for key in keys}
    for pos in range(0, len(data) - KEY + 1, 4):
        found = positions.get(data[pos:pos + KEY])
        if found is not None:
            found.append(pos)
    return positions


def prefix(buffers, indexes, pos, size, side):
    """Require one identical normalized run in each whole initialized text segment."""
    jp, other = buffers[0], buffers[side]
    key = jp[pos:pos + KEY]
    peers = indexes[side].get(key, ())
    if not peers or len(peers) > 1500:
        return None
    scored = [(common(jp, other, pos, peer, size), peer) for peer in peers]
    length, winner = max(scored)
    if length < 24 or sum(n == length for n, _ in scored) != 1:
        return None
    sample = jp[pos:pos + length]
    if any(k != pos and jp[k:k + length] == sample for k in indexes[0][key]):
        return None
    # At least four ordinary words must survive the branch mask.
    if sum(v not in (0, 0xFFFFFFFF) and v & 0x0E000000 != 0x0A000000
           for v in words(sample)) < 4:
        return None
    return winner


@dataclass(frozen=True)
class Call:
    owner: int
    end: int
    site: int
    dest: int
    xref: int

    @property
    def start(self):
        return min(max(self.site - 16, self.owner), self.end - WINDOW)


def calls(entries, text):
    """Restrict witnesses to previously matched A32 calls to exact Japanese starts."""
    exceptional = {int(r["xref"]) for r in ni.records(ni.STRUCTURE / transfer.EXCEPTIONS)}
    bounds = [(int(row[2], 16) - BASE, min(int(row[3], 16) - BASE + 4, len(text)))
              for row in entries]
    for number, src, site, dest, dst, kind in ni.lines(ni.STRUCTURE, "references"):
        if kind not in ni.LINK or not src or not dst or src == dst or int(number) in exceptional:
            continue
        a, b = int(site, 16) - BASE, int(dest, 16) - BASE
        low, end = bounds[int(src) - 1]
        if b != bounds[int(dst) - 1][0] or low % 4 or not low <= a < end - 3 or b >= len(text):
            continue
        if call_target(text, a) == b:
            yield Call(low, end // 4 * 4, a, b, int(number))


def unique_windows(buffers, keys):
    """Keep positions only if a whole key occurs exactly once per image."""
    active = {key: [] for key in keys}
    for i, buf in enumerate(buffers):
        for pos in range(0, len(buf) - WINDOW + 1, 4):
            row = active.get(buf[pos:pos + WINDOW])
            if row is not None:
                row.append(pos)
        active = {key: row for key, row in active.items() if len(row) == i + 1}
    return active


@dataclass
class Proof:
    methods: set = field(default_factory=set)
    owners: set = field(default_factory=set)
    # Keep one traceable witness of each kind in the public table.
    incoming: int = 0
    outgoing: int = 0
    slot: int = 0
    jump: int = 0

    def add(self, kind, call=None, slot=None):
        self.methods.add(kind)
        if call and kind in {"callee", "sequence"}:
            self.outgoing = min(self.outgoing or call.xref, call.xref)
        elif call:
            self.owners.add(call.owner)
            self.incoming = min(self.incoming or call.xref, call.xref)
        if slot:
            self.slot = min(self.slot or slot, slot)


def location_order(pairs):
    """Flag isolated reversals. Relative order can never supply a missing address."""
    ordered = sorted(pairs)
    for prev, key, nxt in zip(ordered, ordered[1:], ordered[2:]):
        if any(pairs[prev][i] < pairs[nxt][i] and
               not pairs[prev][i] < pairs[key][i] < pairs[nxt][i] for i in (0, 1)):
            yield key


def collisions(pairs):
    repeated = set()
    for side in (0, 1):
        counts = Counter(pair[side] for pair in pairs.values())
        repeated.update(j for j, pair in pairs.items() if counts[pair[side]] != 1)
    return repeated


def flank_index(table, labels, side):
    """Require two distinct anchors plus the same sequence of slot types."""
    marked = [labels.get(value) for value in table]
    shape = bytes(0 if v == -BASE else 1 if 0 <= v < TEXT_END[side] - BASE else
                  2 if RODATA[side][0] <= v + BASE < RODATA[side][1] else 3 for v in table)
    result = {}
    for low, left in enumerate(marked):
        if left is None:
            continue
        for high in range(low + 2, min(low + 49, len(marked))):
            right = marked[high]
            if right is None or right == left:
                continue
            key = left, right, shape[low:high + 1]
            result[key] = low if key not in result else None
    return result


def table_slots(images, seeds, sizes):
    tables, indexes = [], []
    for side, (img, (low, end)) in enumerate(zip(images, RODATA, strict=True)):
        table = [v - BASE for v in words(img[low - BASE:end - BASE])]
        anchors = {(jp, *pair)[side]: jp for jp, pair in seeds.items()}
        indexes.append(flank_index(table, anchors, side))
        tables.append(table)
    for key in indexes[0]:
        slots = [m.get(key) for m in indexes]
        if None in slots:
            continue
        for i in range(1, len(key[2]) - 1):
            if key[2][i] != 1:
                continue
            jp, us, eu = (t[slot + i] for t, slot in zip(tables, slots))
            if sizes.get(jp, 0) > 0 and all(0 <= x < end - BASE and x % 2 == 0
                                            for x, end in zip((us, eu), TEXT_END[1:])):
                yield jp, (us, eu), RODATA[0][0] + (slots[0] + i) * 4


def by_callee(buffers, text, indexes, seeds, pos, size, sites):
    """Disambiguate repeated openings by their already paired direct destinations."""
    key = buffers[0][pos:pos + KEY]
    pair, witnesses = [], []
    for side in (1, 2):
        options = []
        peers = indexes[side].get(key, ())
        if not peers or len(peers) > 1000:
            return None
        for peer in peers:
            length = common(buffers[0], buffers[side], pos, peer, size)
            used = [c for c in sites if c.site - pos + 4 <= length]
            if not used or any(call_target(text[side], peer + c.site - pos) != seeds[c.dest][side - 1]
                               for c in used):
                continue
            sig = buffers[0][pos:pos + length]
            if any(x != pos and buffers[0][x:x + length] == sig
                   and all(call_target(text[0], x + c.site - pos) == c.dest for c in used)
                   for x in indexes[0][key]):
                continue
            options.append((peer, used[0]))
        if len(options) != 1:
            return None
        pair.append(options[0][0])
        witnesses.append(options[0][1])
    return tuple(pair), min(witnesses, key=lambda c: c.site)


def sequences(outgoing, seeds, sizes, text, buffers, skip):
    """Allow changed words only with multiple distinct callees at unchanged call offsets."""
    groups = {k: sorted(sites, key=lambda c: c.site) for k, sites in outgoing.items()
              if k not in skip and len({c.dest for c in sites}) >= 2}
    if not groups:
        return
    winners = {jp: [] for jp in groups}
    for side, image in enumerate(text):
        targets = {k: (k, *v)[side] for k, v in seeds.items()}
        refs = {targets[c.dest]: [] for g in groups.values() for c in g}
        for site in range(0, len(image) - 3, 4):
            if image[site + 3] & 0x0E == 0x0A:
                hits = refs.get(call_target(image, site))
                if hits is not None:
                    hits.append(site)
        for jp, sites in groups.items():
            span = sizes[jp] // 4 * 4
            first = min(sites, key=lambda c: len(refs[targets[c.dest]]))
            options = []
            for site in refs[targets[first.dest]]:
                loc = site - (first.site - jp)
                if loc < 0 or loc + span > len(image) or buffers[side][loc:loc + 4] != buffers[0][jp:jp + 4]:
                    continue
                if any(call_target(image, loc + c.site - jp) != targets[c.dest] for c in sites):
                    continue
                same = sum(buffers[side][loc+i:loc+i+4] == buffers[0][jp+i:jp+i+4]
                           for i in range(0, span, 4))
                if same * 16 >= span * 3:
                    options.append(loc)
            if len(options) == 1:
                winners[jp].append(options[0])
    for jp, options in winners.items():
        if len(options) == 3 and options[0] == jp:
            yield jp, tuple(options[1:]), groups[jp]


def jump_targets(entries, text, buffers, support, sizes):
    """Keep an unconditional inter-entry jump separate from the direct-call graph."""
    starts = [None] + [int(row[2], 16) - BASE for row in entries]
    for number, src, site, dest, dst, kind in ni.lines(ni.STRUCTURE, "references"):
        if kind != "jump" or not src or not dst or src == dst:
            continue
        owner = starts[int(src)]
        if owner not in support:
            continue
        offset = int(site, 16) - BASE - owner
        jp = int(dest, 16) - BASE
        if offset < 24 or offset + 4 > sizes[owner] or jp != starts[int(dst)] or sizes[jp] < 64:
            continue
        targets = []
        sample = buffers[0][owner + offset - 24:owner + offset + 4]
        for i, start in enumerate((owner, *support[owner])):
            pc = start + offset
            if pc % 4 or buffers[i][pc - 24:pc + 4] != sample or text[i][pc + 3] != 0xEA:
                break
            addr = next(v for mode, op, v in transfer.destinations(pc, text[i][pc:pc + 4])
                        if mode == "A32" and op == "b")
            if addr + 64 > len(text[i]) or buffers[i][addr:addr+4] != buffers[0][jp:jp+4]:
                break
            same = sum(buffers[i][addr+j:addr+j+4] == buffers[0][jp+j:jp+j+4] for j in range(0, 64, 4))
            if same < 12:
                break
            targets.append(addr)
        if len(targets) == 3 and targets[0] == jp:
            yield jp, tuple(targets[1:]), int(number)


def match(entries, images):
    """Find independent triples. Freeze the first pass before consulting its results."""
    text = [buf[:end - BASE] for buf, end in zip(images, TEXT_END, strict=True)]
    buffers = [normalized(b) for b in text]
    sizes = {}
    for row in entries:
        jp = int(row[2], 16) - BASE
        sizes[jp] = max(0, min(CAP, int(row[3], 16) + 4 - BASE - jp, len(text[0]) - jp))
    keys = {buffers[0][jp:jp + KEY] for jp, length in sizes.items() if jp % 4 == 0 and length >= KEY}
    indexes = [hits(buf, keys) for buf in buffers]
    found = defaultdict(lambda: defaultdict(Proof))
    for jp, size in sizes.items():
        if jp % 4 or size < 24:
            continue
        pair = tuple(prefix(buffers, indexes, jp, size, side) for side in (1, 2))
        if None not in pair:
            found[jp][pair].add("prefix")

    transfers = list(calls(entries, text[0]))
    windows = unique_windows(buffers, (buffers[0][c.start:c.start + WINDOW] for c in transfers
                                      if c.start >= c.owner))
    for c in transfers:
        if c.start < c.owner:
            continue
        where = windows.get(buffers[0][c.start:c.start + WINDOW])
        if where:
            pair = tuple(call_target(text[i], where[i] + c.site - c.start) for i in (1, 2))
            if None not in pair:
                found[c.dest][pair].add("context", call=c)
    del windows

    def spans(jp, pair):
        return tuple(common(buffers[0], buffers[i], jp, addr, sizes[jp])
                     for i, addr in enumerate(pair, 1))

    first = {k: next(iter(opts)) for k, opts in found.items() if len(opts) == 1}
    excluded = collisions(first) | set(location_order(first))
    seeds = {k: pair for k, pair in first.items() if k not in excluded and
             "prefix" in found[k][pair].methods and
             ("context" in found[k][pair].methods or min(spans(k, pair)) >= 64)}
    measured = {k: min(spans(k, pair)) for k, pair in seeds.items()}
    outgoing = defaultdict(list)
    for c in transfers:
        if c.dest in seeds and c.site + 4 <= c.owner + sizes[c.owner]:
            outgoing[c.owner].append(c)
        if c.owner in seeds and c.site - c.owner + 4 <= measured[c.owner]:
            pair = tuple(call_target(text[i], addr + c.site - c.owner)
                         for i, addr in enumerate(seeds[c.owner], 1))
            if None not in pair:
                found[c.dest][pair].add("caller", call=c)
    for jp, pair, slot in table_slots(images, seeds, sizes):
        found[jp][pair].add("slot", slot=slot)
    for jp, sites in outgoing.items():
        if sizes[jp] < KEY or any("prefix" in p.methods for p in found.get(jp, {}).values()):
            continue
        result = by_callee(buffers, text, indexes, seeds, jp, sizes[jp], sites)
        if result:
            pair, witness = result
            found[jp][pair].add("callee", call=witness)
    # Second pass uses only non-conflicting results. A wider table witness can
    # disambiguate families that call the same two helpers in the same order.
    clean = {k: next(iter(v)) for k, v in found.items() if len(v) == 1}
    removed = collisions(clean) | set(location_order(clean))
    anchors = {k: pair for k, pair in clean.items() if k not in removed and
               (k in seeds or {"prefix", "slot"} <= found[k][pair].methods)}
    for jp, pair, slot in table_slots(images, anchors, sizes):
        found[jp][pair].add("slot", slot=slot)
    # Rebuild the callee set after removing disputed anchors.
    sequence_calls = defaultdict(list)
    for c in transfers:
        if c.dest in anchors and c.site + 4 <= c.owner + sizes[c.owner]:
            sequence_calls[c.owner].append(c)
    for jp, pair, legs in sequences(sequence_calls, anchors, sizes, text, buffers, found):
        found[jp][pair].add("sequence", call=legs[0])
    support = {k: next(iter(v)) for k, v in found.items() if len(v) == 1 and
               ("slot" in next(iter(v.values())).methods or k in anchors)}
    unsafe = collisions(support) | set(location_order(support))
    support = {k: v for k, v in support.items() if k not in unsafe}
    for jp, pair, ref in jump_targets(entries, text, buffers, support, sizes):
        proof = found[jp][pair]
        proof.add("jump")
        proof.jump = min(proof.jump or ref, ref)
    return {jp: {pair: (proof, spans(jp, pair)) for pair, proof in options.items()}
            for jp, options in found.items()}
