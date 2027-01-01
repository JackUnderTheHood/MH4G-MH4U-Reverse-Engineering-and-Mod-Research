"""Compare outward lane geometry on the two focus rooms against original data.

The tall panels are reproducible geometric endpoints. Their runtime role and
the engine's transition timing remain unknown.
"""
from collections import defaultdict
import math

from field_routes import Geometry, obstruction, sample
from steppe_data import sbc_offsets
from verify_overlap import area, common
from verify_patch import check, h, seams


def grid(meshes, edited):
    g, w, model = (Geometry(42) for _ in range(3))
    for name, (_, p, q, faces, extra) in meshes.items():
        if name in ("cam", "g00-shell") or "_LODx_" in name:
            continue
        target = g if name == "g00" else w if name in ("w00", "w00-shell") else model
        v = q if edited else p
        for j, face in enumerate(faces):
            target.insert(name, j, [v[i] for i in face])
        if edited:
            for j, tri in enumerate(extra):
                target.insert(name, -1-j, list(tri))
    return g, w, model


def panels(number, meshes, wall):
    slot = 13 if number == 7 else 16
    _, original, patched, faces, _ = meshes["w00"]
    off = sbc_offsets(wall)[0]
    pairs = defaultdict(list)
    for j, tri in enumerate(faces):
        if h(wall, off+32*j+18) != slot:
            continue
        points = [original[k] for k in tri]
        line = tuple(sorted({p[::2] for p in points}))
        if len(line) != 2:
            continue
        check(all(original[k] == patched[k] for k in tri), "gate wall moved")
        pairs[line].append(j)
    return pairs


def endpoint(x, z, u, v, limit, pairs):
    hits = []
    for ((x1, z1), (x2, z2)), ids in pairs.items():
        dx, dz = x2-x1, z2-z1
        det = u*dz-v*dx
        if abs(det) < 1e-8:
            continue
        d = ((x1-x)*dz-(z1-z)*dx)/det
        f = ((x1-x)*v-(z1-z)*u)/det
        if 0 <= f <= 1 and 0 < d < limit:
            hits.append((d, ids))
    check(hits, "missing gate panel")
    return min(hits)


def strip_faces(meshes, corners):
    cuts = [[corners[j] for j in triple] for triple in ((0, 1, 2), (1, 2, 3))]
    counts = {}
    for name, (_, a, b, faces, _) in meshes.items():
        if name != "g00" and not name.startswith("m01a"):
            continue
        count = 0
        for f in faces:
            points = [a[k] for k in f]
            if any(area(common(points, cut)) > .00001 for cut in cuts):
                check(all(a[k] == b[k] for k in f), "moved native entrance triangle in "+name)
                count += 1
        counts[name] = count
    check(counts["g00"] > 0, "empty arrival strip")
    return counts


def trace(geometry, start, end, reference):
    g, w, m = geometry
    last = None
    for x, z in sample([start, end], 10):
        heights = [(v, j) for v, _, j in g.heights(x, z) if abs(v-reference) < 900]
        native = [(v, j) for v, j in heights if j >= 0]
        check(native, "missing native surface near a gate")
        y, j = max(heights)
        blocked = {(name, k) for name, k, tri in w.nearby(x, z) if obstruction(tri, x, y, z, 74, 220)}
        visual = min((abs(v-y) for v, _, _ in m.heights(x, z, True)), default=1e6)
        incline = 0
        if last is not None:
            px, py, pz = last
            incline = math.degrees(math.atan2(abs(y-py), math.hypot(x-px, z-pz)))
        last = x, y, z
        yield dict(y=y, floor=max(native)[0], wall=blocked, error=visual, grade=incline, added=j < 0)


def verify_gates(number, meshes, sis, wall):
    rooms = seams.read_info(sis)
    exits, arrivals = rooms
    pairs = panels(number, meshes, wall)
    original = grid(meshes, False)
    patched = grid(meshes, True)
    results = {}
    length = 1150 if number == 4 else 1370
    for dest, tag, (x, y, z) in arrivals:
        a, _, b = next(q for peer, kind, q in exits if (peer, kind) == (dest, tag))
        rho = math.hypot(a-x, b-z)
        u, v = (a-x)/rho, (b-z)/rho

        def point(d, shift):
            return x+u*d-v*shift, 0, z+v*d+u*shift

        corners = [point(d, shift) for d in (-220, length) for shift in (-180, 180)]
        fixed = strip_faces(meshes, corners)
        lanes = []
        for shift in (-160, -80, 0, 80, 160):
            cx, _, cz = point(0, shift)
            distance, ids = endpoint(cx, cz, u, v, rho, pairs)
            check(distance+80 <= length, "straight gate test left the protected strip")
            p, q = point(-220, shift)[::2], point(distance+80, shift)[::2]
            before = list(trace(original, p, q, y))
            after = list(trace(patched, p, q, y))
            check(len(before) == len(after), "gate sample correspondence")
            for old, new in zip(before, after):
                check(old["floor"] == new["floor"], "moved gate approach")
                check(old["wall"] == new["wall"], "different wall contacts on exit")
                check(new["error"] < 1e5 and new["error"] <= old["error"]+.001, "new model contact error")
            peak = max(row["grade"] for row in after)
            baseline = max(row["grade"] for row in before)
            check(peak < 30 if number == 7 else peak == baseline, "higher slope at gate")
            lanes.append(dict(lateralOffset=shift, distanceToPanel=distance, panelFaces=ids,
                              samples=len(after), insertedSamples=sum(row["added"] for row in after),
                              originalPeak=baseline, patchPeak=peak,
                              maxNearestModelOffset=max(row["error"] for row in after),
                              retainedPanelContacts=sum(bool(row["wall"]) for row in after)))
        results[dest] = dict(fixedNativeFaces=fixed, lanes=lanes)
    check(len(results) == (4 if number == 4 else 3), "incomplete gate checks")
    return dict(start=-220, end=length, halfWidth=180, step=10, gauge=[74, 220], gates=results)
