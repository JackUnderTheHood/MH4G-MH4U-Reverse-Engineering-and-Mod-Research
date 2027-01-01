"""Independent checks of the lower clearing, native nest and upper room."""
from collections import Counter, defaultdict
from itertools import product
from math import atan2, degrees, dist, floor, hypot, isfinite, log2
from struct import unpack_from

from level_items import nearest, surface
from steppe_data import sbc_geometry, sbc_offsets
from steppe_mesh import normal
from terrace_streams import sbc
from verify_fields import LAYERS, check, h, model_check, sha, u, vec, vertices

BASE = "m01a09d"
NEST = {11, 12, 14, 16, 20, 21, 22, 23}
OUTER = {13, 15, 17, 18, 19}
MODELS = (BASE, BASE+"-nolight", BASE+"-s01_LODx_", BASE+"-s02_LODx_", "k00m00")
COLORS = {7, 12, 13, 18, 30, 31}
REPEAT = {BASE: {2, 9, 10, 23, 24}, BASE+"-nolight": {5, 7, 8, 10, 15, 16, 20, 26, 36, 37},
          "k00m00": {0}}
LOCKED = {BASE: {25, 26, 27, 28, *range(32, 46)}, BASE+"-nolight": {9, 11, 12, 17, 32, 35, 38, 39}}
HEIGHT = -344.0


def slot(d, i):
    return h(d, sbc_offsets(d)[0] + 32*i + 18)


def section(d, i):
    start = sbc_offsets(d)[0] + 32*i
    return d[start:start+32]


def zones(d):
    for i, t in enumerate(surface(d)):
        kind = slot(d, i)
        if kind in NEST:
            yield i, t, "nest"
        elif kind in OUTER:
            yield i, t, "plane" if all(p[1] == HEIGHT for p in t) else "rim"
        elif 1 <= kind <= 10:
            yield i, t, "web"
        elif kind != 34:
            yield i, t, "upper"


def clearance(pair):
    old, new = pair
    original = surface(old)
    counts, areas, inclines = Counter(), Counter(), []
    for i, t, name in zones(new):
        counts[name] += 1
        x, y, z = normal(t)
        areas[name] += abs(y)/2
        if name in ("web", "nest", "upper"):
            check(t == original[i] and section(old, i) == section(new, i), "Protected face "+str(i))
        elif name == "rim":
            inclines.append(degrees(atan2(hypot(x, z), y)))
    check({s: counts[s] for s in ("nest", "plane", "rim", "web")} ==
          dict(nest=296, plane=461, rim=43, web=530), "Clearing coverage")
    check(max(inclines) < 10.25, "Unexpected rim pitch")
    rim = {i for i, t, name in zones(new) if name == "rim"}
    # Material continuity and edge incidence are checked against the
    # original stream. A sloped triangle must connect to the original rim.
    _, faces = sbc_geometry(new)
    ring = {k for i, t, name in zones(new) if name == "nest" for k in faces[i]}
    reached = set()
    while True:
        more = {i for i in rim-reached if set(faces[i]) & ring}
        if not more:
            break
        for i in more:
            ring.update(faces[i])
        reached.update(more)
    check(reached == rim, "Slope outside the rim")
    return dict(faces=dict(counts), height=HEIGHT, maxRimDegrees=max(inclines),
                flatShareOutsideNest=areas["plane"]/(areas["plane"]+areas["rim"]))


def tex_area(uv, t):
    a, b, c = (uv[i] for i in t)
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def model(name, old, new):
    check(len(old) == len(new) and old[u(old, 60):] == new[u(new, 60):], "Index bytes "+name)
    clean = bytearray(new)
    changed, tinted, locked = set(), set(), 0
    uv0, uv1, groups = [], [], []
    for j in range(h(old, 8)):
        rec = u(old, 52)+48*j
        count, stride = h(old, rec+2), old[rec+10]
        base = u(old, 56)+u(old, rec+16)+stride*u(old, rec+12)
        if j in LOCKED.get(name, ()):
            end = base+stride*count
            check(old[base:end] == new[base:end], "Protected nest or canopy vertex stream "+name+" "+str(j))
            locked += count
        for k in range(count):
            at = base+k*stride
            p = unpack_from("<ff", old, at+16)
            q = unpack_from("<ff", new, at+16)
            if p != q:
                check(j in REPEAT[name] and all(map(isfinite, q)) and dist(p, q) < 4 and
                      vec(old, at) != vec(new, at), "UV chart scope")
                clean[at+16:at+24] = old[at+16:at+24]
                changed.add(len(groups))
            if stride == 28 and old[at+24:at+27] != new[at+24:at+27]:
                check(name == BASE and j in COLORS and vec(old, at) != vec(new, at)
                      and all(4 <= b <= 126 for b in new[at+24:at+27]), "Color mask")
                clean[at+24:at+27] = old[at+24:at+27]
                tinted.add(len(groups))
            uv0.append(p)
            uv1.append(q)
            groups.append(j)
    # The generic verifier now sees only the original allowed fields.
    # Any changed normal W, blend byte, XZ, index or texture ID still fails.
    report, v0, v1, faces, _ = model_check(old, bytes(clean), False, level=True)
    density = [0., 0., 0.]
    for t in faces:
        if not changed.intersection(t):
            continue
        a, b = tex_area(uv0, t), tex_area(uv1, t)
        if abs(a) < 1.e-7:
            continue
        check(a*b > 0, "UV orientation "+name)
        n = normal([v0[i] for i in t])
        area0 = hypot(*n)
        area1 = hypot(*normal([v1[i] for i in t]))
        if min(area0, area1) < 500 or abs(n[1]) > .72*area0 or abs(a) < .004:
            continue
        density[0] += area1
        density[1] += area1*abs(log2(area1/area0))
        density[2] += area1*abs(log2(area1/area0*abs(a/b)))
    if density[0]:
        report.update(weightedWallStretchBefore=density[1]/density[0], weightedWallStretchAfter=density[2]/density[0])
        check(density[2] < density[1], "Wall texture density "+name)
    report.update(tinted=len(tinted), retiled=len(changed), protectedVertexRecords=locked)
    if name == "k00m00":
        check(min(p[1] for p in v1)+443 < HEIGHT-100 and all(x == y for x, y in zip(v0, v1)
              if x[1] > 300), "Pillar base or socket")
    return report, list(zip(v0, v1))


def joints(pairs):
    # Independently use adjacent spatial cells instead of sorting the X axis.
    nearby = defaultdict(list)
    exact = {}
    hits = Counter()
    largest = 0.
    for p, q in pairs:
        if p in exact:
            check(exact[p] == q, "Separated joint")
            hits["exact"] += 1
            continue
        exact[p] = q
        cell = tuple(floor(x*1000) for x in p)
        for d in product((-1, 0, 1), repeat=3):
            for other, result in nearby.get(tuple(i+j for i, j in zip(cell, d)), ()):
                if dist(other, p) <= .001:
                    hits["near"] += 1
                    largest = max(largest, dist(q, result))
        nearby[cell].append((p, q))
    check(hits["near"] > 50 and largest < .002, "Separated wall, root or bone seam")
    return dict(hits, maximumSeparation=largest)


def visible_support(ground, models):
    """Check nearby upward faces in the main MOD. Excludes movable and companion models."""
    from field_routes import plane
    from verify_overlap import model_faces

    def index(data):
        grid = defaultdict(list)
        for t in model_faces(data):
            if normal(t)[1] <= 1e-6:
                continue
            xs, _, zs = zip(*t)
            for x in range(floor(min(xs)/300), floor(max(xs)/300)+1):
                for z in range(floor(min(zs)/300), floor(max(zs)/300)+1):
                    grid[x, z].append(t)
        return grid

    def diff(tri, grid):
        x, y, z = (sum(c)/3 for c in zip(*tri))
        heights = (plane(t, x, z) for t in grid[floor(x/300), floor(z/300)])
        return min((abs(h-y) for h in heights if h is not None), default=float("inf"))

    a, b = map(index, models)
    original = surface(ground[0])
    fits = defaultdict(list)
    absent = 0
    for i, t, zone in zones(ground[1]):
        if zone not in ("plane", "rim"):
            continue
        old, new = diff(original[i], a), diff(t, b)
        if new > 120:
            check(old > 120, "Lost a main model support under "+str(i))
            absent += 1
        else:
            fits[zone].append(new)
    check(len(fits["plane"]) >= 350 and len(fits["rim"]) >= 35 and
          max(fits["plane"]) < 4 and max(fits["rim"]) < 8, "Visible contact gap")
    return dict(matchedCentres={k: len(v) for k, v in fits.items()},
                maxVerticalGap={k: max(v) for k, v in fits.items()},
                outsideMainModelRangeInBoth=absent, searchDistance=120)


def projection(ground, alternate):
    """Compare the complete projected bed including crossing shell and apron faces."""
    from verify_overlap import area, common, plane

    nest = [t for i, t, name in zones(ground[0]) if name == "nest" and normal(t)[1] > 1e-6]
    projections = []
    for t in nest:
        x, _, z = zip(*t)
        projections.append((min(x), max(x), min(z), max(z), t))
    apron = patches = 0
    worst = 0.0
    for kind, pair in (("primary", ground), ("alternate", alternate)):
        original, result = map(surface, pair)
        parents = {}
        if kind == "alternate":
            # Map each fragment back by projected coverage. Independent of the cut fractions.
            before, after = (sbc_geometry(d)[1] for d in pair)
            changed = {i for i in range(713) if before[i] != after[i]}
            fragments = sorted(changed | set(range(713, 742)))
            check(len(changed) == 17 and len(fragments) == 46, "Unexpected nest cut set")
            sums = Counter()
            edges = Counter()
            for i in fragments:
                t = result[i]
                size = normal(t)[1]/2
                check(slot(pair[1], i) == 2 and size > 1.0, "Nest fragment tag or direction")
                matches = [j for j in changed if abs(area(common(t, original[j]))-size) < max(.15, .00004*size)]
                check(len(matches) == 1 and slot(pair[0], matches[0]) == 2, "Split has no unique parent")
                parents[i] = j = matches[0]
                sums[j] += size
                for a, b in zip(after[i], after[i][1:]+after[i][:1]):
                    if max(a, b) >= 492:
                        edges[tuple(sorted((a, b)))] += 1
            check(set(sums) == changed and all(abs(sums[i]-normal(original[i])[1]/2) < .25 for i in changed),
                  "Incomplete projected support")
            single = [e for e, n in edges.items() if n == 1]
            check(max(edges.values()) == 2 and len(single) == 2 and set(sum(single, ())) == {263, 331, 499},
                  "Unpaired shell subdivision")
        for i, t in enumerate(result[:742] if parents else result):
            j = parents.get(i, i)
            if (kind == "primary" and slot(pair[1], i) != 34) or (parents and slot(pair[1], i) != 2):
                continue
            if normal(t)[1] <= 1e-6 or min(p[1] for p in t) > 1000:
                continue
            xs, _, zs = zip(*t)
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            for a, b, c, d, bed in projections:
                if b < x0 or x1 < a or d < z0 or z1 < c:
                    continue
                polygon = common(t, bed)
                if area(polygon) <= .01:
                    continue
                f, g = plane(original[j]), plane(t)
                worst = max(worst, max(abs(f(x, z)-g(x, z)) for x, z in polygon))
                apron += kind == "primary"
                patches += kind == "alternate"
    check(apron > 0 and patches > 0 and worst < .005, "Collision changed above or below the nest")
    return dict(apronIntersections=apron, shellIntersections=patches, maxVerticalDifference=worst,
                splitFaces=17, insertedVertices=15, insertedFaces=29)


def inspect(changes):
    out = {"geometry": clearance(changes[BASE+"-a-g00"])}
    old_info, info = changes[BASE+"-info"]
    check(len(info) == 156 and old_info[:12] == info[:12] and old_info[16:] == info[16:], "SIS portals")
    stock, floor = map(surface, changes[BASE+"-a-g00"])
    a, b = vec(old_info, 8), vec(info, 8)
    check(abs((a[1]-nearest(stock, a)[2])-(b[1]-nearest(floor, b)[2])) < .002, "Room header clearance")
    gates = []
    for offset in (96, 116, 136):
        p = vec(info, offset)
        before, after = (nearest(t, p)[2] for t in (stock, floor))
        if offset == 96:
            check(before == after and p[1] == 2200, "Upper arrival")
        else:
            check(p[1] == 6000 and abs(after-HEIGHT) < .001, "Drop landing")
        gates.append(dict(peer=info[offset+13], tag=info[offset+12], position=p,
                          oldGround=before, newGround=after))
    out["arrivals"] = gates
    for key in LAYERS:
        old, new = changes[BASE+"-a-"+key]
        out[key] = sbc(old, new, 9, key, refit=True)
        t0, t1 = surface(old), surface(new)
        protected = {"w00": {4, 5, 6, 7, 11, 12}, "w00-shell": {1, 6, 7, 9, 12},
                     "g00-shell": {0, 1, 3, 4}}.get(key, ())
        for i, t in enumerate(t0):
            if slot(old, i) in protected:
                j = i + (29 if key == "g00-shell" and i >= 713 else 0)
                check(t == t1[j] and section(old, i) == section(new, j), "Protected layer "+key)
    out["soil"] = visible_support(changes[BASE+"-a-g00"], changes[BASE])
    out["overlaps"] = projection(changes[BASE+"-a-g00"], changes[BASE+"-a-g00-shell"])
    batch = []
    for name in MODELS:
        out[name], pairs = model(name, *changes[name])
        if name != "k00m00":
            batch.extend(pairs)
    out["joints"] = joints(batch)
    return out
