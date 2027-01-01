"""Trace candidate code paths inside one stock image without using another region's answers.

Keys carry the ARM interworking bit. Returned PCs always name the first byte.
Heads and edges are structural observations. No symbol, execution, inferred tail
call or exclusive function end follows from reachability alone.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from pathlib import Path
import argparse
import json
import struct

from entry_match import BASE, REGIONS, RODATA, TEXT_END, words
from native_index import ROOT, address, file_hash, require
from review_transfers import signed

START, FRAME, LINK, SLOT = 1, 2, 4, 8
FLAGS = {START: "program", FRAME: "frame", LINK: "linked", SLOT: "table"}
A, T, REST = 1, 2, 4
HALF = struct.Struct("<H")
WORD = struct.Struct("<I")


def decode_arm(pc, w):
    """Return an encoded target and link flag, or None for a non-immediate branch."""
    if w & 0x0E000000 != 0x0A000000:
        return None
    dest = pc + 8 + signed(w & 0xFFFFFF, 24) * 4
    if w >> 28 == 15:
        return (dest + ((w >> 23) & 2)) | 1, True
    return dest, bool(w & (1 << 24))


def decode_thumb(pc, h, second=0):
    if h >> 11 == 30 and (second >> 11 == 31 or second & 0xF801 == 0xE800):
        delta = signed(((h & 2047) << 12) | ((second & 2047) << 1), 23)
        dest = pc + 4 + delta
        return ((dest | 1) if second >> 11 == 31 else (dest & ~3)), True
    if h >> 11 == 28:
        return (pc + 4 + signed(h & 2047, 11) * 2) | 1, False
    if h >> 12 == 13 and ((h >> 8) & 15) < 14:
        return (pc + 4 + signed(h & 255, 8) * 2) | 1, False
    return None


def arm_exit(w):
    # Stop fall-through on unconditional writes to PC. A register call falls through.
    if w >> 28 != 14:
        return False
    op = w & 0x0FFFFFFF
    if op & 0x0FFFFFF0 in (0x012FFF10, 0x012FFF20):
        return True
    if w & 0x0E108000 == 0x08108000:  # LDM including pc
        return True
    if w & 0x0C10F000 == 0x0410F000:  # LDR pc
        return True
    if w & 0x0C00F000 == 0x0000F000:
        # Test / compare opcodes do not write the encoded destination register.
        return (w >> 21) & 15 not in (8, 9, 10, 11) and (w & 0x0FFFFFF0 != 0x012FFF30)
    return False


def thumb_exit(h):
    return (h >> 8 == 0xBD or h & 0xFF87 == 0x4700 or
            h & 0xFF87 in (0x4487, 0x4687))


def frame(w):
    return w & 0xFFFFE000 == 0xE92D4000 or w == 0xE52DE004


def read_image(path, region):
    profile = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))[region]
    require(path.is_file() and file_hash(path) == profile["code_sha256"], "Wrong program for " + region)
    return path.read_bytes()


class Walk:
    def __init__(self, region, image):
        self.region = region
        self.end = TEXT_END[REGIONS.index(region)]
        self.ro = RODATA[REGIONS.index(region)]
        self.data = image
        self.w = words(image)
        self.flags = bytearray((self.end-BASE)//2)
        self.heads = defaultdict(int)
        self.calls = {}
        self.via = {}
        self.tail = {}
        self.bad = Counter()
        self.conflicts = set()
        self.switches = {}
        self.forward = {}
        self.pool = set()
        self.table = defaultdict(list)

    def valid(self, key):
        return BASE <= key < self.end and key & 3 != 2

    def word(self, pc):
        return self.w[(pc - BASE) >> 2]

    def half(self, pc):
        return HALF.unpack_from(self.data, pc - BASE)[0]

    def flag(self, key):
        return self.flags[(key-BASE) >> 1]

    def supported(self, key):
        return self.valid(key) and self.flag(key) == (T if key & 1 else A)

    def size(self, key):
        return 4 if not key & 1 or self.half(key-1) >> 11 == 30 else 2

    def switch(self, pc, w):
        # Unsigned bound / indexed PC load or add / default branch / array of pointers or branches.
        op = w & 0xFFFFFFF0
        if op not in (0x379FF100, 0x308FF100, 0x979FF100, 0x908FF100):
            return ()
        reg = w & 15
        cursor = pc
        for _ in range(64):
            pos = self.forward.get(cursor, cursor) - 4
            if pos < BASE:
                return ()
            cursor = pos
            before = self.word(pos)
            if before & 0xFFF0FF00 == 0xE3500000 and (before >> 16) & 15 == reg:
                break
            typ = (before >> 25) & 7
            if before >> 28 != 14 or typ == 5 or arm_exit(before):
                return ()
            load = bool(before & (1 << 20))
            if typ == 4:
                if load and before & (1 << reg):
                    return ()
                if before & (1 << 21) and (before >> 16) & 15 == reg:
                    return ()
                continue
            half = typ == 0 and before & 0x90 == 0x90 and bool(before & 0x60)
            if typ <= 1 and load and not half:
                return ()
            if (typ <= 1 or typ in (2, 3) and load) and (before >> 12) & 15 == reg:
                return ()
        else:
            return ()
        n = (before & 255) + int(w >> 28 == 9)
        if n < 1 or pc + 8 + n*4 > self.end:
            return ()
        if self.word(pc+4) >> 24 != 0xEA and not arm_exit(self.word(pc+4)):
            return ()
        entries = tuple(range(pc+8, pc+8+n*4, 4))
        if op in (0x379FF100, 0x979FF100):
            targets = tuple(map(self.word, entries))
            if not all(self.valid(t) and not t % 4 and abs(t-pc) < 0x20000 for t in targets):
                return ()
            return targets
        return entries if all(self.word(t) >> 24 == 0xEA or arm_exit(self.word(t)) for t in entries) else ()

    def scan(self, roots):
        queue = deque(roots)
        while queue:
            key = queue.popleft()
            while self.valid(key):
                pc = key & ~1
                off = (pc-BASE) >> 1
                thumb = key & 1
                if self.flags[off]:
                    if self.flags[off] != (T if thumb else A):
                        self.conflicts.add(key)
                    break
                if thumb:
                    h = self.half(pc)
                    second = self.half(pc+2) if pc+4 <= self.end else 0
                    branch = decode_thumb(pc, h, second)
                    if (h >> 11 >= 29 and not branch) or h >> 8 == 0xDE:
                        self.bad["unknown_thumb"] += 1
                        break
                    step = 4 if h >> 11 == 30 else 2
                    stop = thumb_exit(h)
                    if h & 0xFF87 == 0x4780:
                        self.via[key] = (h >> 3) & 15
                    if h & 0xF800 == 0x4800:
                        self.pool.add(((pc+4) & ~3) + (h & 255)*4)
                else:
                    w = self.word(pc)
                    if w in (0xFFFFFFFF, 0xE7F000F0) or (w == 0 and pc + 8 <= self.end and self.word(pc+4) == 0):
                        self.bad["padding_or_stop"] += 1
                        break
                    branch = decode_arm(pc, w)
                    if w == 0xE12FFF1C and pc >= BASE+4:
                        adr = self.word(pc-4)
                        if adr & 0xFFFFFF01 == 0xE28FC001:
                            dst = pc+4+(adr & 255)
                            if self.valid(dst):
                                self.tail[key] = dst
                                queue.append(dst)
                    step, stop = 4, arm_exit(w)
                    if w & 0x0FFFFFF0 == 0x012FFF30:
                        self.via[key] = w & 15
                    if w & 0x0F7F0000 == 0x051F0000:
                        self.pool.add(pc+8 + (1 if w & 0x00800000 else -1)*(w & 4095))
                    if w & 0xFFFFFFF0 in (0x379FF100, 0x308FF100, 0x979FF100, 0x908FF100):
                        cases = self.switch(pc, w)
                        if cases:
                            queue.extend(cases)
                            self.switches[pc] = cases
                if step == 4:
                    if pc+4 > self.end or self.flags[off+1]:
                        self.conflicts.add(key)
                        break
                    self.flags[off+1] = REST
                self.flags[off] = T if thumb else A
                if branch:
                    target, link = branch
                    if self.valid(target):
                        if link:
                            self.heads[target] |= LINK
                            self.calls[key] = target
                        elif (h >> 11 == 28 if thumb else w >> 28 == 14):
                            self.tail[key] = target
                            if not thumb and 4 < target-key <= 96:
                                self.forward[target] = key
                        if not self.flag(target) or not self.supported(target):
                            queue.append(target)
                    else:
                        self.bad["out_of_text"] += 1
                    if not link and (h >> 11 == 28 if thumb else w >> 28 == 14):
                        break
                if stop:
                    break
                key += step

    def tables(self):
        # Admit a read-only pointer run only if at least three independently visited heads
        # and at least two distinct destinations support it. This need not be a vtable.
        run = []
        for pc in range(*self.ro, 4):
            raw = self.word(pc)
            if self.valid(raw):
                run.append((pc, raw))
                continue
            known = [k for _, k in run if self.heads.get(k, 0) & (FRAME | LINK) and self.supported(k)]
            if len(known) >= 3 and len(set(known)) >= 2:
                for slot, key in run:
                    self.table[key].append(slot)
            run.clear()
        for k in self.table:
            self.heads[k] |= SLOT
        self.scan(k for k in self.table if not self.flag(k))

    def survey(self):
        self.heads[BASE] |= START
        for i, w in enumerate(self.w[:(self.end - BASE)//4]):
            if frame(w):
                self.heads[BASE+i*4] |= FRAME
        self.scan(sorted(self.heads))
        # Discover additional Thumb frames only within a small, interworking-confirmed
        # island. Do not start on a known second halfword or tagged literal slot.
        nearby = set()
        for k in self.heads:
            if k & 1 and self.supported(k):
                nearby.update(range(max(BASE, k-1-1536), min(self.end, k-1+1538), 2))
        more = []
        for pc in sorted(nearby):
            if self.half(pc) >> 8 == 0xB5 and self.flag(pc) in (0, T) and (pc & ~3) not in self.pool:
                self.heads[pc|1] |= FRAME
                more.append(pc|1)
        self.scan(more)
        self.tables()
        return self

    def safe(self, key):
        return (self.supported(key) and key not in self.conflicts and (key & ~3) not in self.pool
                and (key ^ 1) not in self.conflicts)

    def edges(self):
        for key, target in sorted(self.calls.items()):
            if self.safe(key) and self.safe(target):
                yield key, target

    def stats(self):
        return {"region": self.region, "heads": len(self.heads),
                "accepted_heads": sum(self.safe(k) for k in self.heads),
                "mode": {"A32": self.flags.count(A), "Thumb": self.flags.count(T)},
                "tables": len(self.table), "switches": len(self.switches),
                "direct": len(self.calls), "register": len(self.via),
                "clean_links": sum(1 for _ in self.edges()),
                "pool_overlap": sum(self.valid(k) and bool(self.flag(k)) for k in self.pool),
                "conflicts": len(self.conflicts), "stops": dict(self.bad)}


    def body(self, start, limit=32768):
        """Return a local reach set, stopping at outside entries on jumps.

        Never stop at an ordinary frame signature. It may follow argument setup.
        Call instructions fall through. Unresolved PC writes terminate a path.
        """
        todo, seen, blocks = [start], set(), {start}
        transfers = set()
        while todo:
            key = todo.pop()
            while self.supported(key) and key not in seen:
                if len(seen) >= limit:
                    return set(), set(), set()
                seen.add(key)
                pc, thumb = key & ~1, key & 1
                if thumb:
                    h = self.half(pc)
                    step = 4 if h >> 11 == 30 else 2
                    branch = decode_thumb(pc, h, self.half(pc+2) if step == 4 else 0)
                    stop = thumb_exit(h)
                else:
                    w = self.word(pc)
                    step = 4
                    branch = decode_arm(pc, w)
                    stop = arm_exit(w)
                if key in self.switches:
                    for dst in self.switches[key]:
                        todo.append(dst)
                        blocks.add(dst)
                    blocks.add(key+step)
                if (branch and not branch[1]) or key in self.tail:
                    dst = self.tail.get(key) or branch[0]
                    if dst != start and self.heads.get(dst, 0) & (LINK | SLOT):
                        transfers.add((key, dst))
                    else:
                        todo.append(dst)
                        blocks.add(dst)
                    if key in self.tail:
                        break
                    blocks.add(key+step)
                if stop:
                    break
                key += step
        return seen, blocks & seen, transfers


def mode(k):
    return "Thumb" if k & 1 else "A32"


def site(k):
    return address(k & ~1)


def table(header, rows):
    def line(row):
        parts = [str(s) for s in row]
        require(len(parts) == len(header.split()) and not any("\t" in s or "\n" in s for s in parts),
                "Invalid structural record")
        return "\t".join(parts) + "\n"
    return (line(header.split()) + "".join(map(line, rows))).encode("utf8")


HEAD = "start mode evidence linked_sites first_link table_slots first_slot"
FOLDER = ROOT / "regional/structure"
CHUNK = 11000


def summary(scan):
    incoming = defaultdict(list)
    for src, dest in scan.edges():
        incoming[dest].append(src)
    rows = []
    for key, flags in sorted(scan.heads.items()):
        if not scan.safe(key):
            continue
        entries = incoming[key]
        slots = scan.table.get(key, ())
        cues = ";".join(label for flag, label in FLAGS.items() if flags & flag and (flag != LINK or entries))
        if cues:
            rows.append((site(key), mode(key), cues, len(entries), site(entries[0]) if entries else "",
                         len(slots), address(slots[0]) if slots else ""))
    return rows


def outputs(scan):
    rows = summary(scan)
    for i in range(0, len(rows), CHUNK):
        yield f"{scan.region}-{1+i//CHUNK:02}.tsv", table(HEAD, rows[i:i+CHUNK])
    totals = scan.stats()
    totals.update(rows=len(rows), forms=dict(Counter(x[2] for x in rows)), modes=dict(Counter(x[1] for x in rows)))
    yield scan.region + ".json", (json.dumps(totals, sort_keys=True, indent=2) + "\n").encode()


def load(region):
    from native_index import records
    keys = {}
    for path in sorted(FOLDER.glob(region + "-*.tsv")):
        for row in records(path):
            pc = int(row["start"], 16)
            key = pc | int(row["mode"] == "Thumb")
            require(BASE <= pc < TEXT_END[REGIONS.index(region)] and not pc % (2 if key & 1 else 4)
                    and mode(key) == row["mode"] and key not in keys and list(row) == HEAD.split(),
                    f"Invalid {region} position")
            labels = row["evidence"].split(";")
            require(set(labels) <= set(FLAGS.values()) and ("linked" in labels) == bool(int(row["linked_sites"]))
                    == bool(row["first_link"]) and ("table" in labels) == bool(int(row["table_slots"]))
                    == bool(row["first_slot"]), f"Inconsistent evidence at {site(key)}")
            keys[key] = row
    info = json.loads((FOLDER / (region+".json")).read_text(encoding="utf8"))
    require(keys and sorted(keys) == list(keys) and info["rows"] == len(keys) and
            info["clean_links"] == sum(int(r["linked_sites"]) for r in keys.values()) and
            info["forms"] == Counter(r["evidence"] for r in keys.values()) and
            info["modes"] == Counter(r["mode"] for r in keys.values()), f"Check {region} structural totals")
    return keys


def install(db):
    db.execute("""CREATE TABLE regional_structure(
        region TEXT, start INTEGER, mode TEXT, evidence TEXT, linked_sites INTEGER,
        first_link INTEGER, table_slots INTEGER, first_slot INTEGER,
        PRIMARY KEY(region,start,mode)) WITHOUT ROWID""")
    def loc(r, field):
        return int(r[field], 16) if r[field] else None
    for region in REGIONS:
        db.executemany("INSERT INTO regional_structure VALUES (?,?,?,?,?,?,?,?)",
                       ((region, k & ~1, r["mode"], r["evidence"], int(r["linked_sites"]), loc(r, "first_link"),
                         int(r["table_slots"]), loc(r, "first_slot")) for k, r in load(region).items()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region", choices=REGIONS)
    p.add_argument("--image", type=Path, help="verify by reconstructing one regional survey")
    a = p.parse_args()
    if a.image and not a.region:
        p.error("--image needs --region")
    for reg in ([a.region] if a.region else REGIONS):
        rows = load(reg)
        if a.image:
            scan = Walk(reg, read_image(a.image, reg)).survey()
            for name, data in outputs(scan):
                require((FOLDER / name).read_bytes() == data, "Different regional survey " + name)
        print(reg, len(rows), "structural candidates")


if __name__ == "__main__":
    main()
