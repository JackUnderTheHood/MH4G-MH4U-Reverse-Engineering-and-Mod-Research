"""Build the shared evasion and readiness bank for one non-W14 stock archive.

Only the three common Art clips are relocated. Supply the matching private
Valor W14 and game archive. The caller checks the complete release digests.
"""
from __future__ import annotations

from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys
import zlib

from motion_clips import copy_clips, u32

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "equipment/layered-equipment/tools"))
from layout import archive_members, read_member

BANK, REQUEST = 0x14B5C8E6, 0x2618DE3F
MOTION, CALL, EFFECT = 0x76820D81, 0x6E171A6E, 0x6D5AE854
CUES = (*range(258, 265), 302, 303)
CLIPS = (180, 181, 182)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def one(items, kind, prefix=""):
    matches = [k for k in items if k[1] == kind and k[0].startswith(prefix)]
    need(len(matches) == 1, f"Expected a single {kind:08X} member")
    return matches[0]


def blocks(blob):
    need(len(blob) >= 0x410 and blob[:4] == b"MSS\0" and u32(blob, 4) == 0x20120123,
         "Unexpected motion cue version")
    count, capacity, spare = unpack_from("<HHI", blob, 8)
    need(0 < count <= capacity == 512 and not spare, "Invalid cue count")
    need(unpack_from("<512H", blob, 16) == tuple(range(count)) + (65535,) * (512 - count),
         "Unrecognized motion cue index")
    cursor = 0x410 + 8 * count
    need(cursor <= len(blob), "Truncated motion cue table")
    result = {}
    for i in range(count):
        token, start = unpack_from("<II", blob, 0x410 + i * 8)
        stop = u32(blob, 0x41C + i * 8) if i + 1 < count else len(blob)
        need(start == cursor and start + 16 <= stop <= len(blob) and u32(blob, start) == token
             and token not in result, "Invalid motion cue extent")
        result[token] = blob[start:stop]
        cursor = stop
    need(list(result) == sorted(result), "Unsorted motion cue table")
    return result


def add_blocks(original, extra):
    entries = blocks(original)
    need(not (entries.keys() & extra.keys()), "Occupied motion cue")
    entries.update(extra)
    count = len(entries)
    need(count <= 512, "Motion cue table full")
    out = bytearray(original[:0x410])
    pack_into("<H", out, 8, count)
    pack_into("<512H", out, 16, *range(count), *([65535] * (512 - count)))
    cursor = len(out) + 8 * count
    for token in sorted(entries):
        out += pack("<II", token, cursor)
        cursor += len(entries[token])
    out += b"".join(entries[t] for t in sorted(entries))
    need(blocks(out) == entries, "Cue relocation failed")
    return bytes(out)


def samples(bank):
    need(len(bank) >= 20 and bank[:4] == b"SNDB" and u32(bank, 4) == 11, "Unexpected sample bank")
    n, count, tail = unpack_from("<III", bank, 8)
    cursor = 20 + 12 * n
    need(0 < n <= 64 and 0 < count <= 4096 and cursor <= len(bank), "Bank counts")
    waves = []
    for _ in range(count):
        start = cursor
        end = bank.find(b"\0", start)
        cursor = end + 81
        need(start < end and cursor <= len(bank), "Truncated sample")
        ident = (bank[start:end].decode("ascii"), u32(bank, end + 1))
        waves.append((ident, bank[start:cursor]))
    need(cursor + tail * 8 == len(bank), "Unknown bank suffix")
    groups = {}
    for i in range(n):
        word, first, state = unpack_from("<III", bank, 20 + 12 * i)
        key, size = word & 0xFFFF, (word >> 17) & 1023
        need(key not in groups and size and first + size <= count, "Invalid sample group")
        groups[key] = (state, waves[first:first + size])
    return groups


def requests(blob):
    need(len(blob) >= 20 and blob[:4] == b"SREQ" and u32(blob, 4) == 8, "Unexpected request table")
    count, names = unpack_from("<II", blob, 8)
    need(0 < count <= 4096 and 16 + 92 * count == names and names + 4 <= len(blob), "Request counts")
    rows = {}
    first = u32(blob, names)
    need(names < first < len(blob) and (first - names) % 4 == 0, "Request name table")
    for offset in range(16, names, 92):
        row = blob[offset:offset + 92]
        number, = unpack_from("<H", row)
        need(number not in rows, "Duplicate request")
        rows[number] = row
        index = u32(row, 84)
        if index != 0xFFFFFFFF:
            at = names + 4 * index
            need(at < first and first <= u32(blob, at) < len(blob)
                 and blob.find(b"\0", u32(blob, at)) >= 0, "Invalid bank name")
    return rows


def sample_for(row, groups):
    group, = unpack_from("<H", row, 30)
    state, waves = groups[group]
    need(u32(row, 8) == 1 and not state, "Expected a direct Art request")
    found = []
    for key, body in waves:
        meta = body[-80:]
        if row[2] != 255 and not meta[17] <= row[2] <= meta[18]:
            continue
        if meta[6] & 1 or not meta[28] <= min(row[3], 127) <= meta[29]:
            continue
        need(not meta[8] and not meta[15], "Unexpected linked or weighted Art cue")
        found.append((key, body))
    need(len(found) == 1, "Ambiguous Art cue")
    return found[0]


def extend(bank, req, groups, additions):
    """Rekey two groups into free slots and move the request name pointers."""
    old = samples(bank)
    rows = requests(req)
    need(not (rows.keys() & additions.keys()), "Occupied request")
    size = u32(bank, 12)
    split = 20 + len(old) * 12
    end = len(bank) - u32(bank, 16) * 8
    head, body = bytearray(bank[:split]), bytearray(bank[split:end])
    remap = {}
    free = [i for i in range(1, 64) if i not in old]
    need(len(free) >= len(groups), "Sample bank full")
    for new, (key, (state, waves)) in zip(free, groups.items()):
        need(not state, "Weighted bank")
        remap[key] = new
        head += pack("<III", 0x80000000 | len(waves) << 17 | new, size, 0)
        body += b"".join(wave for _, wave in waves)
        size += len(waves)
    pack_into("<II", head, 8, len(old) + len(groups), size)
    result = bytes(head + body) + bank[end:]
    after = samples(result)
    need(all(after[k] == v for k, v in old.items()), "Stock sample drift")
    for number, row in additions.items():
        group, = unpack_from("<H", row, 30)
        rows[number] = row[:30] + pack("<H", remap[group]) + row[32:]
    start = u32(req, 12)
    stop = u32(req, start)
    shift = len(additions) * 92
    out = req[:8] + pack("<II", len(rows), start + shift) + b"".join(rows[i] for i in sorted(rows))
    out += b"".join(pack("<I", u32(req, i) + shift) for i in range(start, stop, 4)) + req[stop:]
    need(requests(out) == rows, "Request data drift")
    for number, row in additions.items():
        need(sample_for(row, groups) == sample_for(rows[number], after), "Cue selection drift")
    return result, out


def dependencies(data):
    """Follow only the donor's four shared effect roots."""
    roots = {"va_start", "va_land", "va_finish", "va_wind"}
    used = {k for k in data if k[1] == EFFECT and k[0].split("\\")[-1] in roots}
    need(len(used) == 4, "Common Art effect roots")
    pending = list(used)
    refs = {k: k[0].encode("ascii") + b"\0" for k in data
            if k[0].startswith("effect\\base\\val46\\")}
    while pending:
        body = data[pending.pop()]
        for key, needle in refs.items():
            if key not in used and needle in body:
                pending.append(key)
                used.add(key)
    need(len(used) == 48, "Different private effect revision")
    return {k: v for k, v in data.items() if k in used}


class Donor:
    def __init__(self, archive):
        data = {k: read_member(archive, v) for k, v in archive_members(archive).items()}
        self.motion = data[one(data, MOTION, "player\\mot\\")]
        calls = blocks(data[one(data, CALL)])
        self.calls = {5000 + k: calls[5000 + k] for k in CLIPS}
        name, _ = one(data, REQUEST)
        bank = samples(data[name, BANK])
        self.groups = {k: bank[k] for k in (1, 4)}
        rows = requests(data[name, REQUEST])
        self.requests = {k: rows[k] for k in CUES}
        self.waves = {k: data[k] for _, waves in self.groups.values() for k, _ in waves}
        need(len(self.waves) == 6, "Different Art sample set")
        self.effects = dependencies(data)


def rewrite(archive, members, changes, insertions):
    """Preserve all unedited streams and the original relative alignment."""
    fresh = {k for additions in insertions.values() for k in additions}
    need(not fresh & members.keys() and changes.keys() <= members.keys()
         and insertions.keys() <= members.keys(), "ARC key collision")
    count = len(members) + len(fresh)
    table = bytearray(archive[:12])
    pack_into("<H", table, 6, count)
    end = 12 + 80 * count
    cursor = 12 + 80 * len(members)
    body = bytearray()

    def add(key, data, original=0):
        packed = zlib.compress(data, 9)
        name, kind = key
        need(len(name) < 64 and len(data) < (1 << 24), "ARC member limit")
        table.extend(pack("<64s4I", name.encode("ascii"), kind, len(packed),
                          len(data) | 0x20000000, end + len(body)))
        body.extend(packed)
        body.extend(bytes((original - len(packed)) % 16))

    for key, (row, pos, size, flags) in members.items():
        body.extend(archive[cursor:pos])
        cursor = pos + size
        for new, data in insertions.get(key, {}).items():
            add(new, data)
        if key in changes:
            need(flags >> 24 == 32, "Unsupported ARC flags")
            add(key, changes[key], size)
        else:
            table.extend(archive[row:row + 76] + pack("<I", end + len(body)))
            body.extend(archive[pos:cursor])
    body.extend(archive[cursor:])
    need(len(table) == end, "Unexpected ARC table size")
    result = bytes(table + body)
    checked = archive_members(result)
    edits = {k: raw for items in insertions.values() for k, raw in items.items()}
    edits.update(changes)
    need(checked.keys() == members.keys() | fresh, "Different ARC directory")
    for key, (_, pos, size, _) in checked.items():
        if key in edits:
            need(read_member(result, checked[key]) == edits[key], "ARC write mismatch")
        else:
            _, start, old_size, _ = members[key]
            need(result[pos:pos + size] == archive[start:start + old_size], "Changed stock stream")
    return result


def build(archive, donor):
    need(__debug__, "Enable assertions in the motion relocation checks")
    entries = archive_members(archive)
    motion = one(entries, MOTION, "player\\mot\\")
    call = one(entries, CALL)
    clip, audit = copy_clips(donor.motion, read_member(archive, entries[motion]), {i: i for i in CLIPS})
    need([row["positions"] for row in audit] == [79, 43, 37], "Different common Art clips")
    changes = {motion: clip, call: add_blocks(read_member(archive, entries[call]), donor.calls)}
    names = [n for n, kind in entries if kind == REQUEST]
    need(names, "Missing weapon requests")
    for name in names:
        bank = read_member(archive, entries[name, BANK])
        req = read_member(archive, entries[name, REQUEST])
        changes[name, BANK], changes[name, REQUEST] = extend(bank, req, donor.groups, donor.requests)
    return rewrite(archive, entries, changes, {(names[0], BANK): donor.waves, call: donor.effects})
