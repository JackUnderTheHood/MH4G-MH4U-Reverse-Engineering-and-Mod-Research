"""Check SCST sound curves, their native reader and both direction-dependent lookups.

Without options, run only the synthetic layout checks. Game inputs stay local.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct

from native_index import file_hash, require

HEADER = struct.Struct("<4sIII")
ROW = struct.Struct("<4h")
CURVE = struct.Struct("<2I5f")
POINT = struct.Struct("<2f")
F = struct.Struct("<f")
U = struct.Struct("<I")


def f32(value):
    return F.unpack(F.pack(value))[0]


@dataclass(frozen=True)
class Track:
    start: float
    end: float
    points: tuple

    def at(self, u):
        """First key strictly beyond u. Coincident terminal keys are legal in stock data."""
        if u >= 1:
            return self.end
        lo, left = 0.0, self.start
        for hi, right in (*self.points, (1.0, self.end)):
            if u < hi:
                return left + (right-left)*(u-lo)/(hi-lo)
            lo, left = hi, right
        raise ValueError("No interval for the input")


@dataclass(frozen=True)
class Response:
    extent: float
    halves: tuple

    def at(self, distance, direction):
        require(math.isfinite(distance) and distance >= 0 and 0 <= direction < 4096,
                "Use a finite nonnegative distance and a 12-bit direction")
        side = self.halves[int(direction >= 2048)]
        return side.end if distance >= self.extent else side.at(f32(distance/self.extent))


@dataclass(frozen=True)
class Directory:
    rows: tuple
    offsets: tuple
    curves: tuple

    def select(self, ordinal, mode):
        require(mode in (0, 1) and ordinal >= 0, "Expected an unsigned index and mode zero or one")
        if ordinal < len(self.rows):
            target = self.rows[ordinal][mode+1]
            if target >= 0:
                return self.curves[target]
        return None


def decode(data):
    """Read the observed version 17 layout. The constraints below describe this corpus."""
    require(HEADER.size <= len(data) <= 0x40000, "SCST size")
    magic, version, count, size = HEADER.unpack_from(data)
    start = HEADER.size + ROW.size*count
    end = start + 4*size
    require(magic == b"SCST" and version == 17 and size and count and end <= len(data), "SCST directory")
    rows = tuple(ROW.iter_unpack(data[16:start]))
    require(all(-1 <= index < size for row in rows for index in row[1:3]), "Curve index out of bounds")
    offsets = tuple(v for v, in struct.iter_unpack("<I",data[start:end]))
    require(offsets[0] == end, "Gap after the pointer directory")
    curves = []
    for begin, stop in zip(offsets, offsets[1:]+(len(data),)):
        require(begin+CURVE.size <= stop <= len(data), "Incomplete curve")
        low, high, extent, a, b, c, d = CURVE.unpack_from(data, begin)
        pos = begin + CURVE.size
        require(pos+POINT.size*(low+high) == stop and extent > 0 and
                all(math.isfinite(v) for v in (extent,a,b,c,d)), "Curve extent or endpoints")
        halves = []
        for steps, initial, final in ((low,a,c), (high,b,d)):
            points = tuple(POINT.iter_unpack(data[pos:pos+steps*POINT.size]))
            prev = 0.0
            for x,y in points:
                require(0 < x <= 1 and math.isfinite(y) and (prev < x or prev == x == 1),
                        "Nonfinite or unordered key")
                prev = x
            halves.append(Track(initial, final, points))
            pos += steps*POINT.size
        curves.append(Response(extent, tuple(halves)))
    return Directory(rows,offsets,tuple(curves))


def describe(directory):
    rows = directory.rows
    used = Counter(i for r in rows for i in r[1:3] if i >= 0)
    tracks = [s for r in directory.curves for s in r.halves]
    return dict(rows=len(rows), curves=len(directory.curves), used=len(used),
                empty=sum(r[0] == -1 for r in rows),
                enabled=sum(r[1] >= 0 and r[2] >= 0 for r in rows),
                keys=sum(len(t.points) for t in tracks),
                at_end=sum(x == 1 for t in tracks for x,_ in t.points),
                repeated_end=sum(sum(x == 1 for x,_ in t.points)>1 for t in tracks))


def synthetic():
    first = CURVE.pack(1,2,8,1,0.75,0.25,0.125)+POINT.pack(0.5,0.5)+POINT.pack(1,0.5)+POINT.pack(1,0.375)
    second = CURVE.pack(0,0,16,0.25,0.125,0.75,1)
    return (HEADER.pack(b"SCST",17,2,2) + ROW.pack(0,0,1,-1) + ROW.pack(1,-1,-1,-1)
            + U.pack(40)+U.pack(40+len(first))+first+second)


def controls():
    raw = synthetic()
    table = decode(raw)
    a, b = table.select(0,0), table.select(0,1)
    require(a.at(4,2047) == 0.5 and a.at(4,2048) == 0.625 and a.at(8,2048) == 0.125
            and b.at(8,0) == 0.5 and b.at(8,4095) == 0.5625, "Synthetic interpolation")
    require(table.select(1,1) is None and table.select(2,0) is None, "Missing selector")
    require(all(table.select(i,0) is None for i in (1,2,65535)), "Out-of-range row")
    bad = [b"",raw[:-1],raw+b"x",raw[:25]]
    for pos, replacement in ((0,b"NOPE"),(4,U.pack(16)),(8,U.pack(0xffffffff)),(12,U.pack(0)),
                             (18,b"\x02\x00"),(20,b"\xfe\xff"),(32,U.pack(44)),(36,U.pack(40)),
                             (40,U.pack(4)),(48,F.pack(0)),(52,F.pack(float("nan"))),
                             (68,F.pack(-1)),(84,F.pack(0.75)),(88,F.pack(float("inf")))):
        bad.append(raw[:pos]+replacement+raw[pos+len(replacement):])
    for i,case in enumerate(bad):
        try:
            decode(case)
        except ValueError:
            continue
        raise ValueError(f"Unexpected acceptance of control {i}")
    return dict(**describe(table),rejected=len(bad))

def members(titles,reg):
    """Use the same title pins and ARC verification as the complete resource survey."""
    import resource_survey as arc
    game = arc.title_reader().Game(titles,reg)
    pins = [line.split("\t") for line in (arc.HERE/"inputs.tsv").read_text(encoding="utf8").splitlines()[1:]]
    found = []
    for layer,fs in (("base",game.base),("update",game.update)):
        size = fs.path.stat().st_size
        require([reg,layer,str(size),file_hash(fs.path)] in pins, "Unexpected title")
        with fs.path.open("rb") as f:
            for name,(offset,n) in sorted(fs.entries.items(),key=lambda pair:pair[1][0]):
                if not name.lower().endswith(".arc") or (layer=="base" and name in game.update.entries):
                    continue
                require(0 <= offset and 12 <= n <= arc.MAX and offset+n <= size,"Archive extent")
                f.seek(offset)
                head = f.read(12)
                stop = 12+arc.DIRECTORY.size*arc.half(head,6)
                require(stop<=n and head[:4]==b"ARC\0","Archive header")
                directory = f.read(stop-12)
                if any(row[1]==0x0ECD7DF4 for row in arc.DIRECTORY.iter_unpack(directory)):
                    raw = head+directory+f.read(n-stop)
                    found.extend(row[5] for row in arc.archive(raw) if row[1]==0x0ECD7DF4)
    require(len(found)==(1 if reg=="jpn" else 5) and len(set(found))==1, "Curve member population")
    return found[0],len(found)


def verify(image, reg, entries, raw):
    """Compare the original stream reader and native curve code with the independent layout calculation."""
    from bounded_cpu import Batch
    from resource_streams import Stream, INSTANCE

    class Sample(Stream, Batch):
        pass

    directory = decode(raw)
    m = Sample(image,reg)
    m.create("rSoundCurveSet")
    require(m.read(raw)==1 and m.pos==len(raw),"Stream acceptance")
    base = m.word(INSTANCE+0x78)
    index = base+16+len(directory.rows)*8
    require(base in m.live and m.live[base]==len(raw) and
            [m.word(INSTANCE+off) for off in range(100,124,4)] ==
            [len(directory.rows),len(directory.offsets),base+16,index+4*len(directory.offsets),index,base],
            "Loaded row and response tables")
    require(all(m.word(index+4*i)==base+offset for i,offset in enumerate(directory.offsets)),
            "The reader relocates every directory word from the file base")
    for ordinal in range(len(directory.rows)+1):
        for mode,entry in enumerate((23389,23387)):
            curve = directory.select(ordinal,mode)
            for side,direction in enumerate((2047,2048)):
                scale = curve.extent if curve else 1
                values = {0, scale, scale*2, scale*0.5}
                if curve:
                    for key,_ in curve.halves[side].points:
                        d = f32(scale*key)
                        values.add(d)
                        if key == 1:
                            values.add(F.unpack(U.pack(U.unpack(F.pack(d))[0]-1))[0])
                for distance in sorted(values):
                    m.uc.reg_write(m.a.UC_ARM_REG_S0,U.unpack(F.pack(distance))[0])
                    m.run("sample",entries[entry],INSTANCE,ordinal,direction)
                    actual = F.unpack(U.pack(m.uc.reg_read(m.a.UC_ARM_REG_S0)))[0]
                    target = curve.at(f32(distance),direction) if curve else 1
                    require(abs(actual-target)<=0.000002 and (entries["response"] in m.trace)==bool(curve),
                            f"Curve comparison at row {ordinal}, mode {mode}, half {side}")
    m.close()
    return m.summary["sample"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--titles", type=Path, help="Use your verified unencrypted title directory")
    ap.add_argument("--config", type=Path, help="Also test three verified ARM programs with the local dependencies")
    args = ap.parse_args()
    result = {"synthetic":controls()}
    samples = {"synthetic":synthetic()}
    if args.titles:
        for region in ("jpn","usa","eur"):
            raw, count = members(args.titles,region)
            require(samples.setdefault("stock",raw)==raw, "Review regional differences")
            result[region] = dict(**describe(decode(raw)),copies=count)
    if args.config:
        from cue_events_probes import lookup
        from verify_ports import images
        all_images = images(args.config)
        addresses = lookup(all_images)
        result["native_calls"] = {label:{reg:verify(image,reg,addresses[reg],raw)
                                           for reg,image in all_images.items()} for label,raw in samples.items()}
    if args.titles and args.config:
        report = Path(__file__).resolve().parents[1]/"formats/sound-curves.json"
        require(result == json.loads(report.read_text(encoding="utf8")), "Sound curve coverage changed")
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
