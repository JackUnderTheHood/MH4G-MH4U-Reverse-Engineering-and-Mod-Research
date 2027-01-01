"""Compute comparative floor statistics. MHXX inputs are read-only design references."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import math
import re
import struct
import zlib

from steppe_data import AREAS, area_id, sbc_geometry, sbc_offsets, fetch, members, read_archives
from verify_atlas import components, triangle
from verify_patch import check, h, sha, u, vec

STAGES = {1: "Jurassic Frontier", 2: "Verdant Hills", 4: "Misty Peaks",
          6: "Deserted Island", 11: "Ancestral Steppe", 22: "Desert",
          23: "Jungle", 24: "Ruined Pinnacle"}


def floors(arc):
    check(arc[:6] == b"ARC\0\x11\0", "Expected ARC revision 17")
    previous = 12 + 80*h(arc, 6)
    for pos in range(12, previous, 80):
        name, kind, size, raw, at = struct.unpack_from("<64sIIII", arc, pos)
        check(at >= previous and at+size <= len(arc), "ARC member range")
        previous = at+size
        if kind != 0x51fc779f:
            continue
        match = re.fullmatch(rb"m\d\da(\d\d)d-a-g00", name.split(b"\0")[0].split(b"\\")[-1])
        if match:
            data = zlib.decompress(arc[at:at+size])
            check(len(data) == raw & 0xffffff, "SBC length")
            yield int(match[1]), data


def geometry(d):
    check(d[:4] == b"SBC\xff" and u(d, 4) == 2015021600, "SBC revision")
    parts, _, links, nf, nv = struct.unpack_from("<HHIII", d, 16)
    tree = 76 + 72*parts + 28*links
    check(d[tree:tree+4] == b"BVHC", "BVHC")
    first = tree + 64 + 112*u(d, tree+48)
    vertices = [vec(d, first+32*nf+16*j) for j in range(nv)]
    check(all(math.isfinite(x) for p in vertices for x in p), "nonfinite vertex")
    faces = []
    for part in range(parts):
        start, count, base, n = struct.unpack_from("<4I", d, 76+72*part+52)
        check(start == len(faces) and base+n <= nv and start+count <= nf, "part range")
        for j in range(start, start+count):
            rec = first+32*j
            ids = struct.unpack_from("<3H", d, rec+12)
            check(max(ids) < n, "index bounds")
            t = tuple(base+k for k in ids)
            faces.append(t)
            a, b, c = [vertices[k] for k in t]
            x, y, z = [a1-a0 for a0, a1 in zip(a, b)]
            r, s, w = [a1-a0 for a0, a1 in zip(a, c)]
            normal = (y*w-z*s, z*r-x*w, x*s-y*r)
            dot = sum(x*y for x, y in zip(normal, vec(d, rec)))
            length = math.hypot(*normal)
            check(length > 0 and abs(dot/length-1) < .0001, "face normal")
    check(len(faces) == nf, "face count")
    return vertices, faces, first


def partition(d, v, triangles, offset):
    # Use measured common extents, not the enormous background planes. Several
    # older fields use 9996 instead of 10000. No interpretation of playability.
    sides = defaultdict(list)
    rim = set()
    for j, t in enumerate(triangles):
        for i, a in enumerate(t):
            if max(map(abs, v[a][::2])) >= 9990:
                rim.add(j)
            if d[offset+32*j+24+i] in (2, 4):
                sides[tuple(sorted((a, t[(i+1)%3])))].append(j)
    near = defaultdict(set)
    for pair in sides.values():
        if len(pair) == 2:
            a, b = pair
            near[a].add(b)
            near[b].add(a)
    active = set()
    for part in components(range(len(triangles)), near):
        if part.isdisjoint(rim):
            active.update(part)
    return active, near


def chart(d, v, triangles, offset):
    active, near = partition(d, v, triangles, offset)
    areas, slopes = zip(*(triangle(v, t) for t in triangles))

    def size(ids):
        return sum(areas[j] for j in sorted(ids))

    total = size(active)
    stats = dict(vertices=len(v), faces=len(triangles), interior=total, interiorFaces=len(active))
    if total > 0:
        stats["meanDegrees"] = sum(slopes[j]*areas[j] for j in sorted(active))/total
        for limit in (5, 10, 15):
            take = {j for j in active if slopes[j] <= limit and areas[j] > 0}
            stats["pct%d" % limit] = size(take)*100/total
            stats["largest%d" % limit] = max(map(size, components(take, near)), default=0.)
    return stats


def main(folder):
    original = members(read_archives("JPN"))
    result = dict(scope="Aggregate offline floor statistics. Separate overlapping layers counted separately. No reference geometry transferred.", reference={}, steppe={})
    for i in AREAS:
        d = fetch(original, i, "g00")
        result["steppe"][area_id(i)] = chart(d, *sbc_geometry(d), sbc_offsets(d)[0])
    for mid, label in STAGES.items():
        arc = (folder/("m%02d.arc" % mid)).read_bytes()
        rooms = {}
        for aid, data in floors(arc):
            v, t, off = geometry(data)
            row = chart(data, v, t, off)
            if mid == 11 and aid in AREAS:
                old = fetch(original, aid, "g00")
                p, f = sbc_geometry(old)
                key = lambda a, b: Counter(tuple(sorted(a[k] for k in tri)) for tri in b)
                row.update(sameTriangleMultiset=key(v, t) == key(p, f), sameIndices=t == f,
                           sameXYZByIndex=sum(a == b for a, b in zip(v, p)))
            rooms["%02d" % aid] = row
        result["reference"][label] = dict(file="m%02d.arc" % mid, sha256=sha(arc), rooms=rooms)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    table = main(args.folder)
    for label, context in table["reference"].items():
        rows = context["rooms"]
        print(label, "   ".join(f'{key} {r["pct10"]:.1f}% {r["largest10"]/1e6:.1f}M' for key, r in rows.items()
                                if key != "00" and r["interior"] > 5e6))
    args.out.write_text(json.dumps(table, indent=2)+"\n", encoding="utf-8")
