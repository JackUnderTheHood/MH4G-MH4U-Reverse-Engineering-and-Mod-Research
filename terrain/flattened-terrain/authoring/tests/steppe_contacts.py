"""Verify native floor heights, visibility contacts and fixed wall intersections."""
from collections import defaultdict, deque
import math
import struct

from steppe_data import fetch, grade, index, markers, sbc_geometry, sbc_offsets, regions
from verify_patch import check, seams
import verify_overlap as ov


def camera_and_walls(layer, new, cam, walls):
    polygons = corners = contacts = intersections = 0
    min_camera = min_wall = float("inf")
    largest_shift = 0
    near_wall = index([t for t, _, _, _ in walls])
    near_cam = index(cam)
    for i, (a, b) in enumerate(zip(layer.faces, new)):
        if a==b:
            continue
        before, after = ov.plane(a), ov.plane(b)
        low, high = min(p[1] for p in a), max(p[1] for p in a)
        for j in near_wall(a, 160):
            wall, _, lower, upper = walls[j]
            if lower>high+300 or upper<low-300:
                check(lower>max(p[1] for p in b)+179.9 or upper<min(p[1] for p in b)-179.9, "remote wall clearance")
                continue
            for p, q in zip(a, b):
                if p==q:
                    continue
                gap = min(ov.distance(p, wall[k-1], wall[k]) for k in range(3))
                check(gap>160, "moved point close to a wall")
                min_wall = min(gap, min_wall)
            # Clip even when a vertical wall projects to just a line.
            for x, z in ov.common(wall, a):
                contacts += 1
                largest_shift = max(largest_shift, abs(after(x, z)-before(x, z)))
                check(largest_shift<1e-6, f"wall intersection shifted at {i} / {j}")
        coverage = 0
        for j in near_cam(a):
            poly = ov.common(cam[j], a)
            size = ov.area(poly)
            if size<1e-7:
                continue
            coverage += size
            camera = ov.plane(cam[j])
            polygons += 1
            corners += len(poly)
            signed = []
            for x, z in poly:
                a0 = before(x, z)-camera(x, z)
                a1 = after(x, z)-camera(x, z)
                signed.append(a0)
                min_camera = min(min_camera, abs(a1))
                check(abs(a0-a1)<1e-8 or a0*a1>0 and abs(a1)>=min(.0005, abs(a0))-1e-7,
                      f"camera corner contact at {i} / {j}")
            intersections += min(signed)<0<max(signed)
        check(abs(coverage-ov.area([p[::2] for p in a]))<.001, "camera coverage")
    return dict(cam_polygons=polygons, cam_corners=corners, cam_sign_changes=0,
                existing_straddling_pairs=intersections, min_abs_gap=min_camera if corners else None,
                wall_contact_samples=contacts, max_wall_shift=largest_shift,
                nearest_tested_wall_edge=min_wall if math.isfinite(min_wall) else None)


def drift(g, m, other, cutoff, limit):
    # Cross-check all positive-area overlaps where either mesh moved. Measure
    # contact error also at intersections with the original vertical cutoff.
    nearby = index(other.faces)
    count = 0
    largest = clipped = 0
    unchanged = [a==b for a, b in zip(other.faces, m)]
    for old, new in zip(g[0].faces, g[1]):
        moving = old!=new
        for j in nearby(old):
            if not moving and unchanged[j]:
                continue
            visual = other.faces[j]
            poly = ov.common(visual, old)
            if ov.area(poly)<1e-7:
                continue
            try:
                g0, g1 = ov.plane(old), ov.plane(new)
                m0, m1 = ov.plane(visual), ov.plane(m[j])
            except ValueError:
                continue
            gap = lambda x,z: g0(x,z)-m0(x,z)
            change = lambda p: abs(g1(*p)-m1(*p)-gap(*p))
            for pt in poly:
                if abs(gap(*pt))<=cutoff:
                    largest = max(largest, change(pt))
                    count += 1
            for pt in ov.clip(ov.clip(poly, lambda x,z: cutoff+gap(x,z)), lambda x,z: cutoff-gap(x,z)):
                clipped = max(clipped, change(pt))
    check(largest<=limit+.001, f"contact displacement {largest} above {limit}")
    return dict(corners=count, max_drift=largest, clipped_max_drift=clipped)


def stacked(before, after):
    # Compute affine height differences directly in XZ, independently of
    # the editor's barycentric projection and sparse motion constraints.
    nearby = index(before)
    polygons = corners = unchanged_crossings = 0
    minimum_ratio = 1.0
    for i, (a, b) in enumerate(zip(before, after)):
        if a==b:
            continue
        old, new = ov.plane(a), ov.plane(b)
        for j in nearby(a):
            if i==j or (j<i and before[j]!=after[j]):
                continue
            poly = ov.common(before[j], a)
            if ov.area(poly)<1e-6:
                continue
            try:
                lo, hi = ov.plane(before[j]), ov.plane(after[j])
            except ValueError:
                continue
            polygons += 1
            gaps = [(old(*p)-lo(*p), new(*p)-hi(*p)) for p in poly]
            crossing = min(x for x, _ in gaps)<-1e-5 and max(x for x, _ in gaps)>1e-5
            unchanged_crossings += int(crossing)
            for first, last in gaps:
                corners += 1
                if crossing or abs(first)<1e-5:
                    check(abs(first-last)<1e-5, f"existing layer contact moved at {i} / {j}")
                else:
                    check(first*last>0 and abs(last)>=min(abs(first)*.5, 120)-1e-6,
                          f"stacked layer clearance at {i} / {j}")
                    minimum_ratio = min(minimum_ratio, last/first)
    return dict(polygons=polygons, corners=corners, fixed_crossings=unchanged_crossings,
                minimum_clearance_ratio=minimum_ratio)


def verify(data, edited, area, project, layers, cam, walls):
    ground = layers["g"]
    before = ground.xyz
    actual, _ = sbc_geometry(fetch(edited, area, "g00"))
    shifts = {j: q[1]-p[1] for j, (p, q) in enumerate(zip(before, actual)) if p!=q}
    check({e["Vertex"]: struct.pack("<f", e["Y"]) for e in project["Edits"]}==
          {j: struct.pack("<f", actual[j][1]) for j in shifts}, "height mismatch against the project")
    marks = markers(data, area)
    clearance = min(math.dist(before[j][::2], q[::2]) for j in shifts for q in marks)
    check(clearance>800, "SIS clearance")
    metrics = dict(max_height=max(map(abs, shifts.values())), nearest_marker_xz=clearance)
    triangles = {}
    for name, layer in layers.items():
        if name=="model":
            vs = [v for v, _ in regions.mod_vertices(fetch(edited, area))]
            faces = list(ov.model_faces(fetch(edited, area)))
        else:
            d = fetch(edited, area, "g00" if name=="g" else "g00-shell")
            vs, _ = sbc_geometry(d)
            faces, _ = seams.ground(d)
        check(len(vs)==len(layer.xyz) and len(faces)==len(layer.faces), "mesh sizes differ")
        error = max(abs(q[1]-p[1]-sum(shifts.get(k, 0)*a for k, a in weights.items()))
                    for p, q, weights in zip(layer.xyz, vs, layer.weights))
        check(error<.001, "independent support transfer")
        drift_at_fixed = max([0]+[abs(sum(shifts.get(k, 0)*w for k, w in coeff.items()))
                                  for coeff in getattr(layer, "frozen", {}).values()])
        check(drift_at_fixed<4, "protected layer drift")
        metrics[name] = dict(projection_error=error, **camera_and_walls(layer, faces, cam, walls))
        metrics[name]["max_fixed_drift"] = drift_at_fixed
        if name in ("g", "shell"):
            metrics[name]["stacked"] = stacked(layer.faces, faces)
        triangles[name] = faces
    for name, cutoff, limit in [("model", 45, 6), ("shell", 150, 30)]:
        metrics[name].update(drift((ground, triangles["g"]), triangles[name], layers[name], cutoff, limit))
    check(metrics["model"]["corners"]>0, "no visible overlap")
    return metrics


def bends(original, edited, sites):
    """Measure normal changes across shared ground edges, including fixed neighbors."""
    old, ids = sbc_geometry(original)
    new, same = sbc_geometry(edited)
    check(ids==same, "adjacent topology changed")
    offset, _, _ = sbc_offsets(original)
    pairs = defaultdict(list)
    for j, t in enumerate(ids):
        for k in range(3):
            slot = offset+32*j+24+k
            check((original[slot] in (2, 4))==(edited[slot] in (2, 4)), "changed adjacency")
            if original[slot] in (2, 4):
                pairs[tuple(sorted((t[k], t[(k+1)%3])))].append(j)

    def normal(points, t):
        a, b, c = (points[i] for i in t)
        u = [x-y for x, y in zip(b, a)]
        v = [x-y for x, y in zip(c, a)]
        n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        return [x/math.hypot(*n) for x in n]

    def angle(points, i, j):
        a, b = (normal(points, ids[k]) for k in (i, j))
        dot = math.fsum(x*y for x, y in zip(a, b))
        return math.degrees(math.acos(max(-1, min(1, dot))))

    rows = []
    for (a, b), edge in pairs.items():
        if len(edge)!=2:
            continue
        i, j = edge
        if not sites.intersection(ids[i]+ids[j]):
            continue
        length = math.dist(old[a][::2], old[b][::2])
        rows.append((angle(old, i, j), angle(new, i, j), length))
    total = math.fsum(w for _, _, w in rows)
    def mean(index, power):
        return (math.fsum(r[index]**power*r[2] for r in rows)/total)**(1/power)

    return dict(Edges=len(rows), MeanBefore=mean(0, 1), MeanAfter=mean(1, 1),
                RmsBefore=mean(0, 2), RmsAfter=mean(1, 2),
                MaxIncrease=max(0, max(b-a for a, b, _ in rows)),
                Excess=sum(1 for a, b, _ in rows if b>max(a, 22)+.00001 or b>a+5))


def floor(data, edited, area, sites):
    original = fetch(data, area, "g00")
    tri, _ = seams.ground(original)
    after, _ = seams.ground(fetch(edited, area, "g00"))
    _, ids = sbc_geometry(original)
    fa, _, _ = sbc_offsets(original)
    included = [j for j, t in enumerate(ids) if sites.intersection(t)]
    check(set(included).issuperset(j for j, (a, b) in enumerate(zip(tri, after)) if a!=b), "unapproved footprint")
    edge = defaultdict(list)
    for j in included:
        for k in range(3):
            if original[fa+32*j+24+k] in (2, 4):
                edge[tuple(sorted((ids[j][k], ids[j][(k+1)%3])))].append(j)
    neighbors = defaultdict(set)
    for pair in edge.values():
        if len(pair)==2:
            x, y = pair
            neighbors[x].add(y)
            neighbors[y].add(x)
    areas = {j: ov.area([p[::2] for p in tri[j]]) for j in included}
    total = sum(areas.values())
    moved = sum(areas[j] for j in included if tri[j]!=after[j])

    def profile(mesh):
        angles = {j: math.degrees(math.atan(grade(mesh[j]))) for j in included}
        result = {"Under"+str(a): sum(areas[i] for i, v in angles.items() if v<=a) for a in (3, 6, 10, 15)}
        result["Over22"] = sum(areas[j] for j in angles if angles[j]>22)
        result["MeanDegrees"] = sum(areas[j]*d for j, d in angles.items())/total
        pending = {j for j, d in angles.items() if d<=10}
        best = 0
        while pending:
            queue = deque([pending.pop()])
            subtotal = 0
            while queue:
                i = queue.popleft()
                subtotal += areas[i]
                queue.extend(neighbors[i] & pending)
                pending.difference_update(neighbors[i])
            best = max(subtotal, best)
        result["Largest10"] = best
        return result, angles
    first, old = profile(tri)
    last, new = profile(after)
    cross = {str(t): sum(1 for j in included if old[j]<=t<new[j]) for t in (3, 6, 10, 15, 22)}
    return dict(Before=first, After=last, SurveyArea=total, ChangedArea=moved, SurveyFaces=len(included),
                ChangedFaces=sum(tri[j]!=after[j] for j in included),
                  SteepestIncrease=max(new[j]-old[j] for j in included), NewSteepFaces=cross["22"], bands_lost=cross,
                  Folds=bends(original, fetch(edited, area, "g00"), sites))
