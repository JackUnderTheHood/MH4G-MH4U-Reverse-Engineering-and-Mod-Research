"""Recheck the m01a01 patch list against pinned geometry and assisted brush captures."""
import argparse
import csv
import json
import math
import struct
from collections import Counter, defaultdict
from pathlib import Path

import verify_overlap as ov
import verify_regions as regions
from verify_patch import check, h, seams, u


def sbc_indices(data):
    start = 144+10*u(data, 20)
    return [struct.unpack_from("<3H", data, start+32*i+12) for i in range(u(data, 24))]


def model_indices(data):
    offset = 0
    for i in range(h(data, 8)):
        rec = u(data, 52)+48*i
        base = u(data, rec+12)
        indices = struct.unpack_from("<%dH" % u(data, rec+28), data, u(data, 60)+2*u(data, rec+24))
        for k in range(len(indices)-2):
            ids = indices[k:k+3]
            if len(set(ids)) == 3:
                yield tuple(j-base+offset for j in (ids if k%2 == 0 else ids[::-1]))
        offset += h(data, rec+2)


def f32(value):
    return struct.unpack("<f", struct.pack("<f", float(value)))[0]


class Layer:
    def __init__(self, vertices, indices, faces, weights):
        self.xyz = vertices
        self.indices = indices
        self.faces = faces
        self.weights = weights
        self.support = defaultdict(set)
        check(len(indices)==len(faces), "face count")
        for n, tri in enumerate(indices):
            check(tuple(vertices[i] for i in tri)==faces[n], "original face mismatch")
            for i in tri:
                for k, amount in weights[i].items():
                    if abs(amount)>1e-7:
                        self.support[k].add(n)

    def altered(self, heights):
        before, after = [], []
        for n, tri in enumerate(self.indices):
            if any(i in heights for i in tri):
                before.append(self.faces[n])
                after.append(tuple((x, heights.get(i, y), z) for i, (x, y, z) in zip(tri, self.faces[n])))
        return before, after


def read_layers():
    source = regions.romfs.Game(regions.romfs.DEFAULT, "jpn")
    members = regions.members([source.base.get("data/"+name+".arc") for name in ("m01", "m01a01")])
    check(regions.signature(members)==regions.GEOMETRY, "unexpected source signature")

    def sbc(suffix):
        return members["m01a01d-a-"+suffix]

    def faces(suffix):
        return seams.ground(sbc(suffix))[0]

    ids = sbc_indices(sbc("g00"))
    ground = regions.sbc_vertices(sbc("g00"))
    shell = regions.sbc_vertices(sbc("g00-shell"))
    model = members["m01a01d"]
    md = list(regions.mod_vertices(model))
    choose = regions.ground_index(sbc("g00"))

    def project(p, limit):
        result = choose(p, limit)
        if result is None:
            return {}
        index, weights = result
        return dict(zip(ids[index], weights))

    layers = {
        "g": Layer(ground, ids, faces("g00"), [{i: 1} for i in range(len(ground))]),
        "shell": Layer(shell, sbc_indices(sbc("g00-shell")), faces("g00-shell"), [project(p, 85) for p in shell]),
        "model": Layer([p for p, ny in md], list(model_indices(model)), list(ov.model_faces(model)),
                       [project(p, 40) if ny >= .42 else {} for p, ny in md]),
    }
    walls = {key: [(t, ov.bounds(t)) for t in faces(key)] for key in ("w00", "w00-shell")}
    return layers, faces("cam"), walls


def survey(i, layers, cam, walls):
    triangles = [layer.faces[n] for layer in layers.values() for n in layer.support[i]]
    if not layers["model"].support[i]:
        return "no_model", 0
    for t in triangles:
        ov.plane(t)
        covered = sum(ov.area(ov.common(f, t)) for f in cam)
        if abs(covered-ov.area([a[::2] for a in t]))>.001:
            return "cam_coverage", 0
    try:
        nearest = min(ov.wall_range(triangles, wall) for wall in walls.values())
    except ValueError:
        return "wall_contact", 0
    return ("eligible" if nearest>160 else "wall_margin"), nearest


def verify(root):
    layers, cam, walls = read_layers()

    def table(name):
        with (root/name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    screen = table("site-screen.csv")
    enabled = {int(row["vertex"]) for row in screen if row["enabled"]=="1"}
    reference = {int(row["vertex"]) for row in screen if row["reference"]=="1"}
    check(len(screen)==len(layers["g"].xyz) and reference <= enabled, "screen coverage")
    overview, second = Counter(), Counter()
    clearances = {}
    for i, row in enumerate(screen):
        check(int(row["vertex"])==i and tuple(f32(row[k]) for k in "xyz")==layers["g"].xyz[i], "site identity")
        overview[row["screen"]] += 1
        if row["screen"]!="candidate":
            continue
        status, distance = survey(i, layers, cam, walls)
        second[status] += 1
        if status=="eligible":
            clearances[i] = distance
    check(set(clearances)==enabled, "unexpected site list "+repr(sorted(set(clearances)^enabled)))
    rows = table("patch-sites.csv")
    direct = {}
    for delta in (1, -1, 5, -5, 15, -15):
        group = [row for row in rows if int(row["delta"])==delta]
        check(len(group)==len(enabled) and {int(row["vertex"]) for row in group}==enabled, "probe coverage")
        direct[delta] = sum(int(row["pass"]) for row in group)
    check({int(r["vertex"]) for r in rows if r["pass"]=="1"}==enabled, "no successful direct probe")
    motions = [json.loads(line) for line in (root/"site-motion.jsonl").read_text(encoding="utf-8-sig").splitlines()]
    moved = set()
    worst, closest = 0, math.inf
    witnesses = Counter()
    for motion in motions:
        site = motion["site"]
        targets = {v["vertex"]: f32(v["y"]) for v in motion["g"]}
        delta = {i: y-layers["g"].xyz[i][1] for i, y in targets.items()}
        check(site in delta and set(delta)<=enabled and 0<max(map(abs, delta.values()))<=55, "ground motion")
        check(delta[site]*(-1 if motion["lower"] else 1)>0, "direction")
        moved.add(site)
        for key, layer in layers.items():
            captured = {v["vertex"]: f32(v["y"]) for v in motion[key]}
            if key!="g":
                for j, weights in enumerate(layer.weights):
                    y = layer.xyz[j][1]
                    estimate = y+sum(weight*delta.get(i, 0) for i, weight in weights.items())
                    error = abs(estimate-captured.get(j, y))
                    check(error<.001, f"site {site}, {key} vertex {j} projection error {error}")
                    worst = max(worst, error)
            original, edited = layer.altered(captured)
            result = ov.compare(original, edited, cam, walls, f"site {site} {key}")
            if original:
                check(min(result["nearest_wall_xz"].values())>160, "face near wall")
                closest = min(closest, result["min_abs_corner_gap"])
                witnesses[key] += result["corner_occurrences"]
    check(moved==enabled, "missing brush capture")
    return dict(scope="Offline JPN m01a01. Original inputs, face coverage, full-pressure brush and projection replay.",
                geometry=regions.GEOMETRY, vertices=len(screen), free=len(screen)-overview["border"],
                original_reference=len(reference), eligible=len(enabled), screen=overview, face_screen=second,
                minimum_wall_clearance=min(clearances.values()), successful_direct_probes=direct, direct_attempts=len(rows),
                assisted_nonzero_captures=len(motions), assisted_sites=len(moved), overlap_corners=witnesses,
                minimum_cam_corner_gap=closest, maximum_projection_error=worst, corner_sign_changes=0)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(verify(parser.parse_args().run), indent=2))
