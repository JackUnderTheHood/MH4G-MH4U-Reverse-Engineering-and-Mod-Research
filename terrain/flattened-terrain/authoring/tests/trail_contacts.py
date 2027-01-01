"""Verify the rebuilt crossing, five short ledges and rooted vine in regional ZIPs."""
from collections import Counter
import json
import math
from pathlib import Path

from native_floor import Ground, TREE, archive
from placement_space import local
from refined_contacts import caps, cliff, ends, extension, meadow, triangles, wall
from steppe_data import parts, read_archives, sbc_offsets
from steppe_mesh import normal, unit
from terrace_streams import sbc
from verify_overlap import area, common, model_faces, plane
from verify_patch import check, sha, h, u
from verify_vines import package
from vine_geometry import model


CONTROL = Path("exports/Steppe-Fields-v0.7.5")
LAYERS = ("cam", "w00", "w00-shell", "g00", "g00-shell")


def raised_bridge(room):
    return len(room["m01a04d"]) == 427482


def jump_bridge(room):
    return len(room["m01a04d"]) == 420986


def bridge_edges(room):
    """Two straight lips follow the panels. Only the rise follows Area 02."""
    if not jump_bridge(room):
        return {}
    rim = caps(room, 4)
    check(rim == caps(room, 4, "w00-shell") and len(rim) == 36, "Deck backstop coverage")
    split = {p for _, k, t in wall(room["g00"]) if k == 4 for p in t}
    out = {}
    for label, first, last in (("north", (-332.125, -228.8125), (596.5625, -975.09375)), ("south", (1420.6875, -150.8125), (687, 638))):
        row = []
        for j in range(9):
            x, z = (a+(b-a)*j/8 for a, b in zip(first, last))
            levels = sorted(y for u, y, v in split if (u, v) == (x, z))
            check(len(levels) == (1 if j in (0, 8) else 2) and levels[-1] == rim[x, z] == -100,
                  "Discontinuous deck or missing edge")
            row.append((x, z, levels[0], levels[-1]))
        out[label] = row
    return out


def courses(n, room):
    if n == 2:
        # Isolate the long shallow lip between the two trees.
        rim = {}
        for _, kind, face in wall(room["w00"]):
            if kind == 247 and min(p[0] for p in face) > -270 and -75 < min(p[1] for p in face) < 140:
                for x, y, z in face:
                    rim[x, z] = min(rim.get((x, z), math.inf), y)
    else:
        rim = caps(room, n)
    if n == 4:
        if raised_bridge(room):
            # Discard the low abutment caps inside the crossing polygon.
            rim = {p: y for p, y in rim.items() if p[0] < -531 or p[0] > 2638}
        for row in bridge_edges(room).values():
            for x, z, _, _ in row:
                del rim[x, z]
        rows = {"west": sorted(p for p in rim if p[0] < 0),
                "east": sorted((p for p in rim if p[0] > 0), key=lambda p: -p[1])}
    elif n == 7:
        rows = {"west": sorted((p for p in rim if p[1] < 0), reverse=True),
                "east": sorted(p for p in rim if p[1] > 0)}
    else:
        rows = {"reference" if n == 2 else "clearing": sorted(rim)}
    ground = {p for _, k, tri in wall(room["g00"]) if k == 4 for p in tri}
    for label, order in rows.items():
        check(len(order) == 9, "Ledge station count")
        stations = []
        for x, z in order:
            y = sorted(p[1] for p in ground if math.dist((x, z), p[::2]) < .01)
            check(y and abs(y[-1]-rim[x, z]) < .002, "Rim support")
            stations.append((x, z, y[0], y[-1]))
        yield label, stations


def profile(n, stations):
    x0, z0, _, _ = stations[0]
    dx, dz = stations[-1][0]-x0, stations[-1][1]-z0
    path = []
    for x, z, a, b in stations:
        # The two long parallel rows in 07 use an X span with an oblique
        # baseline. The other three ledges use the chord of the landing.
        if n == 7:
            run = (x-x0)/dx
            inset = (z-z0-run*dz)/dx
        else:
            run = ((x-x0)*dx+(z-z0)*dz)/(dx*dx+dz*dz)
            inset = ((z-z0)*dx-(x-x0)*dz)/(dx*dx+dz*dz)
        path.append((run, inset, b-a))
    return path


def match_rim(source, sample):
    check(len(sample) == len(source) == 9, "Ledge station count")
    deviation = [max(abs(a-b) for a, b in zip(u, v)) for u, v in zip(zip(*source), zip(*sample))]
    check(deviation[0] < 1.e-6 and deviation[1] < 1.e-6 and deviation[2] < .001,
          "Ledge differs from the Area 02 curve")
    return deviation


def segments(stations):
    for i, (a, b) in enumerate(zip(stations, stations[1:])):
        dx, dz = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dz)
        yield i, a, b, -dz/length, dx/length


def wall_actions(blob, stations, original):
    fa, _, data = sbc_offsets(blob)
    actions = {}
    for i, kind, face in wall(blob):
        if kind not in (4, 6, 247):
            continue
        points = {p[::2] for p in face}
        if not any(math.dist(p, s[:2]) < .01 for p in points for s in stations):
            continue
        at = data - 32*(h(blob, 18)-h(blob, fa+32*i+18))
        header = blob[at:at+12].hex()
        check(actions.setdefault(kind, header) == header, "Inconsistent action bytes")
        if original:
            continue
        match = [part for part in segments(stations) if points == {part[1][:2], part[2][:2]}]
        check(len(match) == 1, "Detached wall edge")
        j, a, b, ux, uz = match[0]
        x, y, z = unit(normal(face))
        check(abs(y) < .0001 and (x*ux+z*uz)*(1 if kind == 247 else -1) > .9999, "Reversed wall")
        allowed = set()
        for x, z, low, high in (a, b):
            bottom = low if low == high else low-200
            for height in ((high, high+200) if kind == 247 else (bottom, high)):
                allowed.add((x, height, z))
        check(all(min(math.dist(p, q) for q in allowed) < .002 for p in face), "Wall extent")
    check(set(actions) == {4, 6, 247}, "Missing wall action")
    if not original:
        # One closing triangle at each tip and two on every full span.
        for j, a, b, _, _ in segments(stations):
            group = [k for _, k, t in wall(blob) if set(ends(t)) == {a[:2], b[:2]}]
            kinds = [6] if j in (0, 7) else [4, 4]
            check(sorted(group) == kinds+[247, 247], "Unexpected body or backstop")
    return actions


def probe_lip(g, s, stations, original):
    worst = Counter()
    calls = 0
    for j, a, b, ux, uz in segments(stations):
        for step in range(1, 8):
            t = step/8
            cx, cz, low, high = (v+(w-v)*t for v, w in zip(a, b))
            for side in (-1, 1):
                x, z = cx+side*ux, cz+side*uz
                floor = low if side < 0 else high
                p = (x, high+30, z)
                # The 02 shell takes a shortcut at two bends. The new shells
                # use all nine stations. Compare the two G00 paths on 02.
                ways = [(g, 1, floor, "split"), (g, 4, high, "ramp")]
                if not original:
                    ways.append((s, 0, floor, "shell"))
                hits = {}
                for cpu, mask, target, key in ways:
                    q = p if cpu is g else (x, p[1]-100, z)
                    found, y = cpu.probe(q, mask, False)
                    calls += 1
                    check(found and abs(y-target) < .85, f"Missing {key} on span {j} at {p}")
                    worst[key] = max(worst[key], abs(y-target))
                    hits[key] = y
                if not original:
                    check(abs(hits["shell"]-hits["split"]) < .01, "Shell displaced")
                if side > 0:
                    check(abs(hits["ramp"]-hits["split"]) < .01, "Two landing heights")
                else:
                    check(hits["ramp"]-hits["split"] > 6, "Missing run-up")
    return dict(positions=112, queries=calls, errorOneUnitFromRim=dict(worst))


def canonical(t):
    return min(t, t[1:]+t[:1], t[2:]+t[:2])


def intersects(t, q):
    for k in (0, 2):
        x = [p[k] for p in t]
        y = [p[k] for p in q]
        if max(x) <= min(y) or max(y) <= min(x):
            return False
    return True


def inside(face, x, z):
    return all((d-a)*(z-c)-(e-c)*(x-a) <= .00001
               for (a, _, c), (d, _, e) in zip(face, face[1:]+face[:1]))


def skin_support(n, room, g, s):
    stage = room[f"m01a{n:02d}d"]
    stations = {p[:2]: p[2:] for label, row in courses(n, room) for p in row[1:-1]}
    # Independent triangle strip decoding. Only the front nine-point
    # ribbons in 07 touch the new steps in the existing full-room mesh.
    skin, sides = [], []
    for t in model_faces(stage):
        if any(p[::2] in stations for p in t):
            (skin if normal(t)[1] > 0 else sides).append(t)
    check(len(skin) == {4:32, 7:60, 8:18}[n] and len(sides) == {4:32, 7:28, 8:16}[n],
          "Wrong landing footprint")
    check(all(normal(t)[1] == 0 for t in sides), "Unexpected visible wall direction")
    # Verify exactly one independent ramp copy per touched primary triangle,
    # including those coincident with the high side of the split.
    lift = {p: y for p, (low, y) in stations.items()}
    split = [t for _, kind, t in wall(room["g00"]) if kind == 4 and
             any(p[::2] in stations for p in t)]
    check(len(split) == {4:50, 7:60, 8:27}[n], "Primary ledge support")
    both = split
    if n == 4 and jump_bridge(room):
        lift.update({(x, z): high for row in bridge_edges(room).values() for x, z, _, high in row[1:-1]})
        both = [t for _, k, t in wall(room["g00"]) if k == 4 and any(p[::2] in lift for p in t)]
        check(len(both) == 108, "Missing bridge ramp contacts")
    ramps = [tuple((x, lift.get((x, z), y), z) for x, y, z in tri) for tri in both]
    slab = next(r for r in parts(room["g00"]) if r[-1] == 0)
    stop = slab[3]+slab[4]
    start = stop-len(ramps)
    extra = list(wall(room["g00"]))[start:stop]
    check(all(k == 123 for _, k, _ in extra) and
          Counter(canonical(t) for _, _, t in extra) == Counter(map(canonical, ramps)), "Approach faces")
    lower = []
    if n != 7:
        group, count = (35, 38) if n == 4 else (23, 20)
        whole = extension(stage, group, count)
        check(len(whole) == (48 if n == 4 else 26) and set(skin) <= set(whole), "Partial landing")
        lower = [t for t in split if canonical(t) not in set(map(canonical, whole))]
        check(len(lower) == (18 if n == 4 else 9), "Low side fan")
        skin = whole
    tops = len(skin)
    check(max(math.degrees(math.acos(unit(normal(t))[1])) for t in skin) < 39, "Steep landing")
    lowError = 0.
    if lower:
        visible = [t for t in model_faces(stage) if normal(t)[1] > .001 and
                   min(p[1] for p in t) <= (0 if n == 4 else 1100)]
        for tri in lower:
            nearby = [(q, plane(q)) for q in visible if intersects(q, tri)]
            for i in range(10):
                for j in range(10-i):
                    x, y, z = [(a*(i+.25)+b*(j+.25)+c*(9.5-i-j))/10 for a, b, c in zip(*tri)]
                    values = [fn(x, z) for q, fn in nearby if inside(q, x, z) and abs(fn(x, z)-y) < 100]
                    check(values and abs(max(values)-y) < (2.6 if n == 4 else .06), f"Missing low soil {x} {y} {z}")
                    lowError = max(lowError, abs(max(values)-y))
        skin += lower
    projected = sum(area([p[::2] for p in t]) for t in skin)
    residual = {}
    for name in ("g00", "g00-shell", "cam"):
        floor = [t for i, k, t in wall(room[name]) if normal(t)[1] > 0 and
                 not (name == "g00" and start <= i < stop) and
                 (n != 7 or min(p[1] for p in t) < 9000)]
        counts = Counter(map(canonical, floor))
        excess = 0.
        for t in skin:
            check(counts[canonical(t)] == 1, f"Missing or repeated {name} face")
            for q in floor:
                if not intersects(t, q) or canonical(t) == canonical(q):
                    continue
                delta = area(common(q, t))
                check(delta < .04, f"Competing landing {name} area {delta}")
                excess += delta
        check(excess/projected < 1.e-6, "Extra static floor")
        residual[name] = excess/projected
    calls, error = 0, 0
    for t in skin:
        for w in ((1, 1, 1), (6, 1, 1), (1, 6, 1), (1, 1, 6)):
            x, y, z = [sum(a*b for a, b in zip(axis, w))/sum(w) for axis in zip(*t)]
            for cpu, offset, mask in ((g, 0, 1), (s, 100, 0)):
                ok, height = cpu.probe((x, y+50-offset, z), mask, False)
                check(ok and abs(y-height) < .013, f"Unsupported cap {n}, {x}, {y}, {z}, {height}")
                found, under = cpu.probe((x, y-15-offset, z), mask, False)
                check(not found, f"Hidden ground {n}, {x}, {y}, {z}, {under}")
                error = max(error, abs(y-height))
                calls += 2
    return dict(visibleTops=tops, lowFan=len(lower), maxSoilGap=lowError, verticals=len(sides), approachFaces=len(ramps),
                competingAreaFraction=residual, queries=calls, worstHeightError=error)


def bridge_y(x, z, jump):
    return -100 if jump else -173+.0215*(x-z)


def bridge_models(prior, current):
    from verify_patch import layout
    from verify_fields import MOD
    result = {}
    jump = jump_bridge(local(current, 4))
    for key, offset in (("k00m00", (2000, -600, -1500)), ("k01m00", (600, -800, -200))):
        ident = ("stage\\m01d\\m01a04d\\"+key, MOD)
        def read(files, arc):
            blob = files[arc]
            return layout.read_member(blob, layout.archive_members(blob)[ident])
        def placed(data):
            return [tuple(tuple(p+shift for p, shift in zip(v, offset)) for v in t) for t in model_faces(data)]
        early, late = (read(prior, group) for group in ("m01", "m01a04"))
        blob = read(current, "m01")
        check(early != late and blob == read(current, "m01a04"), "Both MOD copies must agree")
        points = {p for t in placed(blob) for p in t}
        error = [y-bridge_y(x, z, jump) for x, y, z in points]
        check(-3.7 < min(error) <= max(error) < .51, "Visible bridge outside the bed")
        check({p[::2] for p in points} == {p[::2] for t in placed(early) for p in t}, "Bridge footprint")
        top = {}
        if key == "k00m00":
            for label, raw in (("previousShared", early), ("previousLocal", late), ("current", blob)):
                top[label] = max(plane(t)(2000, -1550) for t in placed(raw) if normal(t)[1] > .01
                                 and inside(t, 2000, -1550))
        result[key] = dict(uniquePoints=len(points), minOffset=min(error), maxOffset=max(error),
                           vertexAndIndexSha256=sha(blob[u(blob, 56):]), yAtEastSample=top)
    return result


def bridge_layers(b):
    # The two independent ramp copies on the low side occupy the final
    # section of static G00. Validate them in skin_support before removing.
    jump = jump_bridge(b)
    expected = 259 if jump else 182
    rock = extension(b["m01a04d"], 32, 235 if jump else 141)
    visual = [t for t in rock if normal(t)[1] > .001]
    check(len(visual) == expected, "Missing earth under bridge")
    edges = bridge_edges(b)
    for row in edges.values():
        for _, a, c, nx, nz in segments(row):
            panels = [t for t in rock if set(ends(t)) == {a[:2], c[:2]}]
            check(len(panels) == 2, "Missing visible riser")
            ref = [(x, y-1.8, z) for x, z, low, high in (a, c) for y in (low-10, high)]
            check(all(min(math.dist(p, v) for v in ref) < .0001 for t in panels for p in t) and
                  len({v for t in panels for v in t}) == 4, "Riser heights")
            check(all(unit(normal(t))[0]*nx+unit(normal(t))[2]*nz < -.9999 for t in panels), "Riser normal")
    outline = {tuple(p[::2] for p in t): t for t in visual}
    stats = {}
    for key in ("g00", "g00-shell", "cam"):
        data = b[key]
        rows = list(parts(data))
        surfaces = triangles(data)
        static = next(v for v in rows if not v[-1])
        floor = surfaces[static[3]:static[3]+static[4]]
        if jump and key == "g00":
            floor = floor[:-108]
        dynamic = [t for p in rows if p[-1] for t in surfaces[p[3]:p[3]+p[4]]]
        bed, rest = [], []
        for t in floor:
            skin = outline.get(tuple(p[::2] for p in t))
            if skin is not None:
                check(all(abs(p[1]-q[1]-1.8) < .0001 for p, q in zip(t, skin)), "Visible fill drift")
                bed.append(t)
            elif normal(t)[1] > 0:
                rest.append(t)
        check(len(bed) == len(outline) == expected and len(set(bed)) == expected, "Incomplete bridge support")
        overlaps = [area(common(t, q)) for t in bed for q in rest if intersects(t, q)]
        check(max(overlaps) < .02 and sum(overlaps) < .21, "Retained floor below bridge")
        differences, errors = [], []
        for t in dynamic:
            fn = plane(t)
            covered = 0.
            for q in bed:
                if not intersects(t, q):
                    continue
                overlap = common(q, t)
                size = area(overlap)
                if size < 1.e-6:
                    continue
                covered += size
                base = plane(q)
                differences.extend(abs(fn(x, z)-base(x, z)) for x, z in overlap)
            errors.append(abs(covered-area([p[::2] for p in t])))
        check(max(differences) < .0001 and max(errors) < .0001, "Part or bed gap")
        stats[key] = dict(static=len(bed), moving=len(dynamic), worstVerticalError=max(differences),
                          maxUncoveredArea=max(errors), otherStaticOverlapArea=sum(overlaps))
    for key in ("w00", "w00-shell"):
        lips = {tuple(sorted((a[:2], c[:2]))) for row in edges.values() for _, a, c, _, _ in segments(row)}
        candidates = [t for t in triangles(b[key]) if max(p[1] for p in t) > -185 and ends(t) not in lips]
        check(not any(common(t, q) for t in candidates for q in bed if intersects(t, q)), "Wall over crossing")
    # Bound any old ground projecting above the outer ramp. Test extrema
    # of intersecting pairs in XZ, excluding the distant canopy.
    ground = [t for t in model_faces(b["m01a04d"]) if normal(t)[1] > .01 and
              -600 < max(p[1] for p in t) < 500 and max(p[0] for p in t) > -600 and
              min(p[0] for p in t) < 2700 and max(p[2] for p in t) > -2300 and min(p[2] for p in t) < 900]
    worst = 0
    for q in bed:
        fn = plane(q)
        for t in ground:
            if not intersects(t, q):
                continue
            polygon = common(t, q)
            if area(polygon) > .0001:
                roof = plane(t)
                worst = max(worst, max(roof(x, z)-fn(x, z) for x, z in polygon))
    check(worst < .51, "Old bridge protrudes above support")
    stats["highestOldGround"] = worst
    return bed, stats


def bridge_probes(previous, current, g, s, bed):
    report = {}
    focus = [(2000, -1550), (2210, -1540), (560, -460), (1200, -660)]
    for cpu, key, correction in ((g, "g00", 0), (s, "g00-shell", 100)):
        cpu.load(previous[key], 4, bool(correction))
        control = [cpu.probe((2000, y-correction, -1550), 0, False) for y in (0, -170)]
        check(all(ok for ok, y in control) and control[0][1] > control[1][1]+20, "Crossing control")
        cpu.load(current[key], 4, bool(correction))
        roles = [p[-1] for p in parts(current[key])]
        moving = sorted(set(roles)-{0})
        sets = 1 << len(moving)
        check(sets == (4 if cpu is g else 16), "Unexpected switch parts")
        # Use a point from every moving face, including the ends of each
        # bridge piece. Exercise each flag independently in the host tree.
        faces = triangles(current[key])
        samples = [(x, bridge_y(x, z, jump_bridge(current)), z) for x, z in focus]
        for p in parts(current[key]):
            if p[-1] != 0:
                for tri in faces[p[3]:p[3]+p[4]]:
                    samples.append(tuple(sum(axis)/3 for axis in zip(*tri)))
        worst, calls = 0, 0
        for state in range(sets):
            for index, role in enumerate(roles):
                on = role == 0 or bool(state & (1 << moving.index(role)))
                cpu.w(TREE+64*index+12, int(on), "B")
            cpu.cache.clear()
            points = list(samples)
            if state == 0 or state == sets-1:
                for t in bed:
                    for w in ((1, 1, 1), (6, 1, 1), (1, 6, 1), (1, 1, 6)):
                        points.append(tuple(sum(a*b for a, b in zip(w, q))/sum(w) for q in zip(*t)))
            for j, (x, y, z) in enumerate(points):
                # On the new low landings mask 0 can choose the alternate
                # approach above the split. Mask 1 isolates the split.
                for mask in ((0, 1, 4) if j < len(samples) else (1,) if cpu is g and jump_bridge(current) else (0,)):
                    ok, value = cpu.probe((x, y+40-correction, z), mask, False)
                    check(ok and abs(value-y) < .012,
                          f"Bridge {key} {state} {mask} at {(x,y,z)} returned {value}")
                    worst = max(worst, abs(value-y))
                    found, lower = cpu.probe((x, y-15-correction, z), mask, False)
                    check(not found, f"Second support {key} {state} at {x} {z} returned {lower}")
                    calls += 2
        report[key] = dict(priorAtEast=[y for _, y in control], activeCombinations=sets,
                           focusAndPartSamples=len(samples), testedBedTriangles=len(bed),
                           queries=calls, maxVerticalError=worst,
                           currentAtEast=cpu.probe((2000, -correction, -1550), 0, False)[1])
    return report


def root_contact(before, after, g, s, lighting=None):
    tag = "m01a09d-c00"
    changed = {tag}
    if lighting is not None:
        from light_bytes import RECEIVERS, require_colour_only
        require_colour_only(before["m01a09d"], after["m01a09d"], lighting, RECEIVERS[9])
        changed.add("m01a09d")
    check(set(before) == set(after) and {k for k in before if before[k] != after[k]} == changed,
          "Root change leaked to the web, nest or floor")
    info, pairs = model(tag, before[tag], after[tag])
    upper = [a == b for a, b in pairs if a[1] >= 590]
    check(all(upper) and len(upper) > 0 and info["tinted"] == info["retiled"] == 0, "Canopy or UV drift")
    foot = sorted(set((a, b) for a, b in pairs if a[1] < -195))
    check(len(foot) == 3 and all(abs(p[1]-q[1]-184) < .001 for p, q in foot), "Foot contour")
    old_gap = [a[1]+344 for a, b in foot]
    buried = [-344-b[1] for a, b in foot]
    check(min(buried) > 43 and min(old_gap) > 111, "Unseated lower root")
    wall_points = [v for _, t, tri in wall(after["w00"]) if t == 205 for v in tri]
    check(any(math.dist(q[::2], foot[1][0][::2]) < .02 and -344 < q[1] < -342 for q in wall_points),
          "Contact at vine wall")
    seen = set()
    for (_, a), (_, b) in zip(foot, foot[1:]):
        for j in range(21):
            x, _, z = (v+(w-v)*j/20 for v, w in zip(a, b))
            for d in (-12, 0, 12):
                point = (x+.5*d, -250, z+.86*d)
                for cpu in (g, s):
                    ok, height = cpu.probe(point, 0, False)
                    check(ok and abs(height+344) < .001, "Missing support under vine")
                seen.add(point)
    return dict(model=info, unchangedUpper=len(upper), foot=foot, oldGap=old_gap, newEmbed=buried,
                probesPerLayer=len(seen))


def evaluate(root, verified):
    report = json.loads(verified.read_bytes())
    prior = json.loads(Path("reports/v075/verified.json").read_bytes())
    check(sha((root/"packs.json").read_bytes()) == report["packsSha256"], "Wrong manifest")
    version = json.loads((root/"packs.json").read_bytes())["version"]
    check(version in ("0.7.6.0", "0.7.7.0", "0.7.8.0", "0.8.0.0", "0.8.1.0"), "Unexpected trial")
    receipts = {}
    reference = None
    originals = {}
    revised = {}
    for region in ("JPN", "USA", "EUR"):
        paths = [package(p, region).with_suffix(".zip") for p in (CONTROL, root)]
        for path, record in zip(paths, (prior, report)):
            expected, = [p["sha256"] for p in record["packages"] if p["name"] == path.name]
            check(sha(path.read_bytes()) == expected, "Unexpected archive")
        receipts[region] = dict(previous=sha(paths[0].read_bytes()), current=sha(paths[1].read_bytes()))
        stock, old, current = read_archives(region), archive(paths[0]), archive(paths[1])
        g, s = Ground(region), Ground(region)
        rooms = {}
        for n in (2, 4, 7, 8, 9):
            b = local(stock if n == 2 else current, n)
            for key in LAYERS[:3]:
                g.load(b[key], n, False)
            g.load(b["g00"], n, False)
            s.load(b["g00-shell"], n, True)
            if n == 9:
                lighting = report["areas"]["m01a09"]["lighting"] if version in ("0.8.0.0", "0.8.1.0") else None
                rooms[n] = root_contact(local(old, n), b, g, s, lighting)
                print(region, n, "PASS", flush=True)
                continue
            info = rooms[n] = dict(ledges={})
            if n != 2:
                a = local(stock, n)
                info["streams"] = {k: sbc(a[k], b[k], n, k, True, True, True, version != "0.7.6.0", version in ("0.7.8.0", "0.8.0.0"),
                                            raised=n == 4 and version == "0.8.1.0") for k in LAYERS}
                info["skin"] = skin_support(n, b, g, s)
            for label, row in courses(n, b):
                sample = profile(n, row)
                codes = {k: wall_actions(b[k], row, n == 2) for k in ("w00", "w00-shell")}
                if n == 2:
                    source = sample
                    actions = codes
                    check(actions["w00"] == actions["w00-shell"], "Native action signatures")
                    check(abs(max(p[2] for p in sample)-100) < .001, "Native relative rise")
                deviation = match_rim(source, sample)
                check(codes == actions, "Action headers differ from Area 02")
                info["ledges"][label] = dict(stations=row, normalized=sample, deviation=deviation, headers=codes,
                                             chord=math.dist(row[0][:2], row[-1][:2]),
                                             contacts=probe_lip(g, s, row, n == 2))
            if n == 4:
                check(jump_bridge(b) == (version in ("0.7.8.0", "0.8.0.0")), "Unexpected bridge profile")
                if jump_bridge(b):
                    info["edges"] = {}
                    for label, row in bridge_edges(b).items():
                        codes = {k: wall_actions(b[k], row, False) for k in ("w00", "w00-shell")}
                        check(codes == actions, "Bridge headers differ from Area 02")
                        curve = profile(n, row)
                        check(all(abs(h-a[2]) < .001 for (_, _, h), a in zip(curve, source)), "Bridge height profile")
                        info["edges"][label] = dict(stations=row, headers=codes, contacts=probe_lip(g, s, row, False))
                check(raised_bridge(b) == (version == "0.8.1.0"), "Unexpected bridge clearance")
                if not raised_bridge(b):
                    bed, layers = bridge_layers(b)
                receipts[region]["sharedAndLocal"] = {}
                for key in ("k00m00", "k01m00"):
                    before, after = a[key], b[key]
                    originals.setdefault(key, before)
                    revised.setdefault(key, after)
                    check(len(before) == len(after) == len(originals[key]), "Bridge sizes")
                    def changes(data, origin):
                        return [(i, v, w) for i, (v, w) in enumerate(zip(data, origin)) if v != w]
                    delta = changes(after, revised[key])
                    check(delta == changes(before, originals[key]) and all(i < u(after, 56) for i, _, _ in delta),
                          "Regional bridge differences changed")
                    receipts[region]["sharedAndLocal"][key] = dict(sha256=sha(after), originalOffsets=[i for i, _, _ in delta])
                if raised_bridge(b):
                    from crossing_contacts import crossing
                    info["bridge"] = crossing(a, b, g, s)
                else:
                    info["bridge"] = dict(layers=layers, models=bridge_models(old, current),
                                          readings=bridge_probes(local(old, n), b, g, s, bed))
            if n == 7:
                info["panels"] = cliff(b, report["stages"]["m01a07"]["items"])
            if n == 8:
                # Query the split sheet across the field. The alternate
                # ramp at the toe is covered explicitly by probe_lip.
                info["field"] = meadow(b, skip={i for i, k, _ in wall(b["g00"]) if k == 123 and i >= 956})
                check(all(v["maxRelief"] < 4 and v["maxVisualGap"] < 3 for v in info["field"].values()),
                      "Former tier has returned")
            print(region, n, "PASS", flush=True)
        if reference is None:
            reference = rooms
        check(rooms == reference, "Different regional contact data")
    return dict(scope="Reopened combined packages against stock Area 02 and 0.7.5. "
                "Static projections and isolated ARM queries with synthetic activation. "
                "No installed files, movement, attack, jump or draw calls were tested.",
                packages=receipts, regionalAgreement=reference)
