"""Compare the offline locator tables with original and staged JPN collision data."""
from collections import defaultdict
import argparse
import csv
import json
import math
from pathlib import Path
import struct
import zipfile

from steppe_data import AREAS, area_id, fetch, members, read_archives, sbc_offsets, sbc_geometry
from verify_patch import check, sha


def components(active, neighbors):
    pending = set(active)
    while pending:
        group = [pending.pop()]
        for j in group:
            group.extend(neighbors[j] & pending)
            pending.difference_update(neighbors[j])
        yield set(group)


def triangle(v, t):
    a, b, c = [v[k] for k in t]
    u, w = [x-y for x, y in zip(b, a)], [x-y for x, y in zip(c, a)]
    x, y, z = [u[k]*w[k-2]-u[k-2]*w[k] for k in (1, 2, 0)]
    return max(0, y*.5), math.degrees(math.atan2(math.hypot(x, z), y))


def inspect(original, edited, row, stops, sites):
    old, faces = sbc_geometry(original)
    new, ids = sbc_geometry(edited)
    check(faces == ids and [v[::2] for v in old] == [v[::2] for v in new], "XZ or topology drift")
    edges = defaultdict(list)
    boundary, changed, checked = set(), set(), set()
    offset = sbc_offsets(original)[0]
    for j, t in enumerate(faces):
        if any(old[k]!=new[k] for k in t):
            changed.add(j)
        if any(abs(value)==10000 for k in t for value in old[k][::2]):
            boundary.add(j)
        if sites.intersection(t):
            checked.add(j)
        for k in range(3):
            slot = offset+32*j+24+k
            eligible = original[slot] in (2, 4)
            check(eligible == (edited[slot] in (2, 4)), "edge eligibility")
            if eligible:
                edges[tuple(sorted((t[k], t[(k+1)%3])))].append(j)
    neighbors = defaultdict(set)
    for pair in edges.values():
        if len(pair)==2:
            a, b = pair
            neighbors[a].add(b)
            neighbors[b].add(a)
    full = set(range(len(faces)))
    inside = set().union(*(group for group in components(full, neighbors) if not group & boundary))
    check(changed <= checked <= inside, "edit outside checked interior")
    areas, before = zip(*(triangle(old, t) for t in faces))
    after = [triangle(new, t)[1] for t in faces]
    def size(domain):
        return math.fsum(areas[j] for j in domain)
    def low(domain, angles):
        return {j for j in domain if areas[j]>0 and angles[j]<=10}
    stats = dict(TotalFaces=len(faces), ChangedFaces=len(changed), InteriorFaces=len(inside),
                 CheckedXZ=size(checked), ChangedXZ=size(changed), InteriorXZ=size(inside), AllUpwardXZ=size(full),
                 OriginalInteriorUpTo10XZ=size(low(inside, before)), EditedInteriorUpTo10XZ=size(low(inside, after)),
                 OriginalAllUpTo10XZ=size(low(full, before)), EditedAllUpTo10XZ=size(low(full, after)), Stops=len(stops))
    for k, value in stats.items():
        check(abs(float(row[k])-value)<.001, k+" mismatch")
    largest = []
    for angles in (before, after):
        groups = components(low(inside, angles), neighbors)
        largest.append(max((size(s) for s in groups if s & changed), default=0))
    stats["largest_interior_up_to_10_touching_changed"] = largest
    groups = [sorted(components(low(checked, angles), neighbors), key=size, reverse=True)
              for angles in (before, after)]
    target = groups[1][0]
    contributors = [g for g in groups[0] if g & target]
    original_patch = set().union(*contributors)
    check(original_patch<=target, "lost a previously connected face")
    stats["largest_edited_checked_patch"] = dict(
        faces=sorted(target), original_islands=sorted([size(g) for g in contributors], reverse=True),
        before_xz=size(original_patch), after_xz=size(target),
        previous_largest_xz=size(groups[0][0]), contains_previous_largest=groups[0][0]<=target,
        stops=[int(s["N"]) for s in stops if int(s["Face"]) in target],
        newly_joined_stops=[int(s["N"]) for s in stops if int(s["Face"]) in target-original_patch])
    for n, stop in enumerate(stops, 1):
        j = int(stop["Face"])
        check(j in changed and int(stop["N"])==n, "stop order or unchanged face")
        t = faces[j]
        focus = max(t, key=lambda k: abs(new[k][1]-old[k][1]))
        check(int(stop["Vertex"])==focus, "stop vertex")
        x, y, z = [sum(new[k][d] for k in t)/3 for d in range(3)]
        values = dict(X=x, Z=z, OriginalCenterY=sum(old[k][1] for k in t)/3, EditedCenterY=y,
                      OriginalSlopeDegrees=before[j], EditedSlopeDegrees=after[j])
        for key, value in values.items():
            check(abs(value-float(stop[key]))<.002, "stop "+key)
    check(len({s["Face"] for s in stops})==len(stops)>0, "missing or repeated stop")
    return stats


def verify(pack, atlas):
    screen = json.loads((Path(__file__).resolve().parents[1]/"reports"/"steppe-screen.json").read_bytes())
    with (atlas/"areas.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (atlas/"stops.csv").open() as f:
        stops = list(csv.DictReader(f))
    names = [area_id(i) for i in AREAS]
    check([r["Area"] for r in rows]==names and {s["Area"] for s in stops}==set(names), "area list")
    path = pack/"Steppe-Azahar-all"
    manifest = json.loads((path/"JPN-Steppe-Azahar"/"manifest.json").read_bytes())
    record = manifest["files"][0]
    with zipfile.ZipFile(path/"JPN-Steppe-Azahar.zip") as z:
        data = z.read("load/mods/000400000011D700/romfs/data/m01.arc")
    original = read_archives("JPN")["m01"]
    check(sha(original)==record["sourceSha256"] and sha(data)==record["patchSha256"], "main ARC hash")
    old, new = members({"m01":original}), members({"m01":data})
    results = {}
    for i, row in zip(AREAS, rows):
        name = area_id(i)
        png = (atlas/(name+".png")).read_bytes()
        check(png[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">2I", png[16:24])==(1600, 1080), "locator dimensions")
        results[name] = inspect(fetch(old, i, "g00"), fetch(new, i, "g00"), row,
                                [s for s in stops if s["Area"]==name], set(screen[name]["candidates"]))
    totals = {k: sum(d[k] for d in results.values()) for k in rows[0] if k!="Area"}
    plate = (atlas/"area-07-connected.png").read_bytes()
    check(plate[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">2I", plate[16:24])==(1410, 958), "connection plate")
    band = results["m01a07"]["largest_edited_checked_patch"]
    check(len(band["faces"])==32 and len(band["original_islands"])==4 and
          not band["contains_previous_largest"] and band["newly_joined_stops"][:2]==[2,4] and
          [round(band[k]) for k in ("before_xz","after_xz","previous_largest_xz")]==[673775,1194230,480256],
          "Area 07 reference floor differs")
    print("PASS",len(rows),"areas,",len(stops),"review points,",totals["ChangedFaces"],"changed faces")
    return dict(scope="JPN ZIP and editor projects. Projected geometry only. No runtime observation.",
                original=sha(original), edited=sha(data), totals=totals, areas=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("atlas", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    result = verify(args.pack, args.atlas)
    args.report.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
