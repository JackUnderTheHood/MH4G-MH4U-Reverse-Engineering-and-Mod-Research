"""Read back the 0.8.1 crossing. No running game or graphics API is used."""

from collections import Counter, defaultdict
from math import acos, degrees, hypot
from struct import unpack_from

from native_floor import TREE
from refined_contacts import wall
from steppe_data import model_indices, parts, vec
from steppe_mesh import normal, unit
from verify_fields import mod_vertices
from verify_overlap import area, common, plane
from verify_patch import check, sha, h, u


def streams(data):
    groups = defaultdict(list)
    rows = list(wall(data))
    for p in parts(data):
        for _, kind, tri in rows[p[3]:p[3]+p[4]]:
            groups[p[-1]].append((kind, tri))
    return groups


def strip(data, start=(0, 0, 0)):
    pos = [tuple(a+b for a, b in zip(p, start)) for p, _ in mod_vertices(data)]
    material = [j for j in range(h(data, 8)) for _ in range(h(data, u(data, 52)+48*j+2))]
    for ids in model_indices(data):
        check(len({material[i] for i in ids}) == 1, "Mixed bridge strip")
        yield material[ids[0]], tuple(pos[i] for i in ids)


def fixed_skin(src, dst):
    old, new = src["m01a04d"], dst["m01a04d"]
    origins = [h(old, u(old, 52)+48*i+2) for i in range(h(old, 8))]
    growth = [h(new, u(new, 52)+48*i+2)-v for i, v in enumerate(origins)]
    check({i: v for i, v in enumerate(growth) if v} == {32: 212, 35: 62, 68: 156}, "New vertices by material")
    prior = Counter(i for i, _ in strip(old))
    current = defaultdict(list)
    for group, t in strip(new):
        current[group].append(t)
    additions = {g: seq[prior[g]:] for g, seq in current.items() if len(seq) != prior[g]}
    check({g: len(t) for g, t in additions.items()} == {32: 302, 35: 72, 68: 120}, "New faces by material")
    fill = additions[32][:270]
    banks = additions[35][:24]
    cliff = additions[68]
    check(all(abs(p[1]+201.8) < .001 for t in fill for p in t), "Uneven channel skin")
    check(min(unit(normal(t))[1] for t in banks) > .84, "Abutment pitch")
    check(all(abs(normal(t)[1]) < .001 for t in cliff), "Bridge wall facing")
    index = {tuple(v[::2] for v in t): t for t in fill+banks}
    check(len(index) == 294, "Repeated static bridge faces")
    geometry = {}
    for key in ("g00", "g00-shell", "cam"):
        fixed = [t for kind, t in streams(dst[key])[0] if kind != 123 and normal(t)[1] > 0]
        support = []
        for t in fixed:
            skin = index.get(tuple(v[::2] for v in t))
            if skin is not None:
                offset = 1.8 if skin in fill else 0.
                check(max(abs(p[1]-q[1]-offset) for p, q in zip(t, skin)) < .001, "Fixed height drift")
                support.append(t)
        check(len(support) == len(index) == len(set(support)), "Bed or abutment coverage")
        if geometry:
            check(set(support) == set(geometry["g00"]), "Divergent fixed bridge support")
        geometry[key] = support
        # Check all overlaps including borders of the cut in the native mesh.
        def bounds(t):
            return tuple(min(p[j] for p in t) for j in (0, 2))+tuple(max(p[j] for p in t) for j in (0, 2))
        overlap = []
        for tri in support:
            x, z, X, Z = bounds(tri)
            for q in fixed:
                if tri is q or all(v[0] <= x for v in q) or all(v[0] >= X for v in q):
                    continue
                if all(v[2] <= z for v in q) or all(v[2] >= Z for v in q):
                    continue
                overlap.append(area(common(tri, q)))
        check(max(overlap) < .18 and sum(overlap) < 2., f"{key} extra surface {max(overlap)} {sum(overlap)}")
    fixed = geometry["g00"]
    secondary = [t for k, t in streams(dst["g00"])[3] if k == 123]
    check(len(secondary) == 12 and set(secondary) <= set(fixed), "West ramp copy mismatch")
    bed = [t for t in fixed if all(p[1] == -200 for p in t)]
    ends = [t for t in fixed if t not in bed]
    check(len(bed) == 270 and len(ends) == 24, "Channel or end count")
    # The sides end exactly on the same edges as the support and wall groups.
    tips = {p for t in ends for p in t}
    check(len(tips) == 24 and len(tips & {p for t in cliff for p in t}) == 19, "Side vertex set")
    walls = {}
    for key in ("w00", "w00-shell"):
        groups = streams(dst[key])
        check(len(groups[4]) == 8 and [k for k, _ in groups[4]] == [247]*4+[4]*4,
              "West wall must follow the exposed bridge group")
        extra = groups[0][-56:]+groups[4][-4:]
        check(Counter(k for k, t in extra) == {1: 12, 241: 12, 4: 20, 247: 16}, "Abutment walls")
        bodies = [t for k, t in extra if k in (4, 1)]
        rims = {p for t in bodies for p in t if p[1] > -400}
        check(len(rims) == 18 and rims <= tips and rims <= {p for t in cliff for p in t}, "Wall or rock seam")
        walls[key] = bodies
    check(walls["w00"] == walls["w00-shell"], "Secondary walls")
    return bed, ends, secondary


def vectors(data):
    table = u(data, 20)
    for i in range(h(data, 6)):
        kind, count, _, offset, _, clock, first = unpack_from("<HH5I", data, 24+24*i)
        name = data[table+offset:].split(bytes(1))[0].decode("ascii")
        if first:
            yield name, kind, [(u(data, clock+4*k) & 0xFFFFFF, first+k*16) for k in range(count)]


def scene(before, after, role):
    key = "m01a04d-k00" if role == 1 else "m01a04d-k01"
    a, b = before[key], after[key]
    check(sha(a) == ("b36d427cdb120396564adf0d5648474ac99466004c86a82752c128ac1e238a7c" if role == 1 else
                     "0fb5600236bcfa26223c63f287a4b71b1910f267a6ca6129da94702e3d95a3aa"), "Stock scene identity")
    copy = bytearray(b)
    edits = []
    base = None
    camera = {}
    for name, kind, samples in vectors(a):
        if name in ("mBasePos", "mCameraCheckPos", "mKowareSeReqPos", "KowareEftPos"):
            check(kind == 0x1407, "Position record kind")
            for frame, offset in samples:
                old, new = vec(a, offset), vec(b, offset)
                dy = new[1]-old[1]
                check(515 < dy < 1060, f"Unexpected {name} change")
                copy[offset+4:offset+8] = a[offset+4:offset+8]
                edits.append(dict(name=name, frame=frame, at=offset, fromY=old[1], toY=new[1], shift=dy))
                if name == "mBasePos":
                    base = new
                if name == "mCameraCheckPos":
                    camera["before"] = old
                    camera["after"] = new
        if name in ("mCameraCheck", "mCameraCheckPosUse", "mCameraClipping"):
            camera[name] = u(b, samples[0][1])
        if name == "mCameraDistance":
            camera[name] = unpack_from("<f", b, samples[0][1])[0]
        if name in ("mAtPos0", "mAtPos1"):
            check(vec(b, samples[0][1]) == (0., 0., 0.), "Changed strike offset")
        if name == "mAtType":
            check(u(b, samples[0][1]) == 1, "Controller field mAtType")
        if name == "mAtRadius":
            check(unpack_from("<f", b, samples[0][1])[0] == 650., "Controller field mAtRadius")
        if name == "mOffset" and len(samples) == 3:
            curve = [(f, vec(b, off)) for f, off in samples]
    end, drop = (300, -3000.) if role == 1 else (400, -3500.)
    check(curve == [(0, (0, 0, 0)), (200, (0, 0, 0)), (end, (0, drop, 0))], "Local offset curve")
    check(copy == a and len(edits) == 7 and base, "Non-position controller edits")
    check(camera["mCameraCheck"] == camera["mCameraCheckPosUse"] == 1 and
          camera["mCameraClipping"] == 0 and camera["mCameraDistance"] == (650 if role == 1 else 515),
          "Camera flags or range")
    return base, dict(absoluteKeys=edits, offsetKeys=curve, attackType=1, radius=650, camera=camera)


def covers(t, x, z):
    return all((d-a)*(z-c)-(e-c)*(x-a) <= .0001
               for (a, _, c), (d, _, e) in zip(t, t[1:]+t[:1]))


def project(tris, x, z):
    return [plane(t)(x, z) for t in tris if covers(t, x, z)]


def compare_skin(src, dst, role):
    layer = streams(src["g00"])
    before = [t for kind, t in layer[role] if kind == 0]
    floor = [t for kind, t in layer[0] if kind != 123 and normal(t)[1] > 0
             and min(p[1] for p in t) < -565 and max(p[0] for p in t) > -40 and min(p[0] for p in t) < 2350]
    primary = [t for kind, t in streams(dst["g00"])[role] if kind == 0]
    shell = [t for kind, t in streams(dst["g00-shell"])[role] if kind == 0]
    high = {p[::2]: p[1] for t in primary for p in t}
    clearance = []
    for x, y, z in sorted({p for t in before for p in t}):
        lower = min(v for v in project(floor, x, z) if -1600 < v < -565)
        clearance.append((x, z, y-lower, high[x, z]+200))
    check(len(clearance) == len(high) == (20 if role == 1 else 29), "Contact identity")
    errors = [abs(p[2]-p[3]) for p in clearance]
    check(max(errors) < 31 and sum(errors)/len(errors) < 5, "Lost stock clearance")
    grade = max(degrees(acos(unit(normal(t))[1])) for t in primary+shell)
    check(grade < 40.7, "Bridge grade")
    origin, control = scene(src, dst, role)
    # Recover all positional changes from the two *exported* height
    # functions. Off-footprint effects use the closest outline point.
    def expected_lift(x, z):
        test = project(before, x, z)
        if not test:
            def closest(p, q):
                a, _, b = p
                dx, dz = q[0]-a, q[2]-b
                t = min(1., max(0., ((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)))
                u, v = a+t*dx, b+t*dz
                return hypot(x-u, z-v), u, v
            _, x, z = min(closest(p, q) for t in before for p, q in zip(t, t[1:]+t[:1]))
            test = project(before, x, z)
        check(bool(test and project(primary, x, z)), "Reference position off bridge")
        return max(project(primary, x, z))-max(test)
    key = "m01a04d-k00" if role == 1 else "m01a04d-k01"
    for edit in control["absoluteKeys"]:
        x, y, z = vec(src[key], edit["at"])
        error = abs(expected_lift(x, z)-edit["shift"])
        check(error < .005, "Controller offset from surface "+edit["name"]+" "+str(error))
        edit["offsetError"] = error
    camera = control["camera"]
    x, y, z = camera["before"]
    level = min(h for h in project(floor, x, z) if -1600 < h < -565)
    camera.update(originalHeightAboveBed=y-level, editedHeightAboveBed=camera["after"][1]+200,
                  originalGapToDeck=max(project(before, x, z))-y,
                  editedGapToDeck=max(project(primary, x, z))-camera["after"][1])
    check(abs(camera["originalHeightAboveBed"]-camera["editedHeightAboveBed"]) < 3
          and abs(camera["originalGapToDeck"]-camera["editedGapToDeck"]) < .005,
          "Camera sample drift")
    tag = "k00m00" if role == 1 else "k01m00"
    placed = list(strip(dst[tag], origin))
    materials = (3, 4) if role == 1 else (2, 4)
    visible = [t for group, t in placed if group in materials and unit(normal(t))[1] > .001]
    under = max(v[1] for _, t in placed for v in t)+control["offsetKeys"][-1][1][1]
    check(under < -2000, "End of motion would leave an exposed panel")
    def footprint(test, limit, minimum):
        # The difference between two planes is affine. Evaluating every
        # vertex of each clipped overlap bounds their entire intersection.
        total = covered = 0.
        delta = []
        for q in test:
            total += area([p[::2] for p in q])
            surface = plane(q)
            for t in primary:
                polygon = common(q, t)
                size = area(polygon)
                if size < .05:
                    continue
                covered += size
                base = plane(t)
                delta.extend(surface(x, z)-base(x, z) for x, z in polygon)
        check(covered/total >= minimum and max(map(abs, delta)) < limit,
              f"Bridge {role} overlap {covered/total} Y {min(delta)}..{max(delta)}")
        return dict(faces=len(test), comparisons=len(delta), covered=covered/total,
                    minDelta=min(delta), maxDelta=max(delta))
    # Compare at a reference point in the stock bridge and at its moved
    # equivalent. The lower ground must remain independently selectable.
    x, _, z = origin
    native = max(project(before, x, z))-min(y for y in project(floor, x, z) if -1600 < y < -565)
    now = max(project(primary, x, z))+200
    check(abs(native-now) < 18, "Bridge anchor clearance")
    details = dict(vertices=len(clearance), withinTolerance=sum(v < .01 for v in errors), maxError=max(errors),
                   meanError=sum(errors)/len(errors), contactsXZStockNew=clearance,
                   anchorXZ=(x, z), originalRise=native, newRise=now, steepest=grade,
                   walkingFaces=len(primary), visual=footprint(visible, 31., .981),
                   alternate=footprint(shell, 32.5, .997), scene=control, translatedEndTop=under)
    return primary, shell, details


def samples(tri, dense=True):
    for weight in ((1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8)):
        yield tuple(sum(a*b for a, b in zip(weight, axis))/sum(weight) for axis in zip(*tri))
        if not dense:
            break


def change(cpu, blob, enabled):
    # Synthetic switch bits in a private Unicorn instance. The game may
    # select and time these bits differently when the attack connects.
    for i, part in enumerate(parts(blob)):
        cpu.w(TREE+64*i+12, int(part[-1] == 0 or part[-1] in enabled), "B")
    cpu.cache.clear()


def probe_states(blob, cpu, shell, bed, ends, secondary, upper):
    correction = 100 if shell else 0
    roles = [1, 2, 3, 4] if shell else [1, 3]
    check(sorted(p[-1] for p in parts(blob)) == [0]+roles, "Switch role order")
    cases = {}
    worst = calls = 0
    groups = streams(blob)
    exposed = [t for k in (2, 4) for _, t in groups[k]]
    check(len(exposed) == (16 if shell else 0) and all(p[1] == -200 for t in exposed for p in t),
          "Channel exposed state")
    def test(x, y, z, mask, expected):
        nonlocal worst, calls
        ok, value = cpu.probe((x, y-correction, z), mask, False)
        calls += 1
        if expected is None:
            check(not ok, f"Unexpected floor {shell} {active} {mask} at {(x, y, z)} returned {value}")
        else:
            check(ok and abs(value-expected) < .012,
                  f"Floor {shell} {active} {mask} at {(x, y, z)} expected {expected} found {ok} {value}")
            worst = max(worst, abs(value-expected))
    for state in range(1 << len(roles)):
        active = [role for i, role in enumerate(roles) if state & (1 << i)]
        start = calls
        change(cpu, blob, active)
        standard = not shell or ((1 in active) != (2 in active) and (3 in active) != (4 in active))
        for role in (1, 3):
            for tri in upper[role]:
                for x, y, z in samples(tri, standard):
                    for mask in ((0, 1, 4) if standard else (0,)):
                        test(x, y+40, z, mask, y if role in active else -200.)
                        test(x, -160., z, mask, -200.)
                        test(x, -215., z, mask, None)
        for t in secondary+exposed:
            for x, y, z in samples(t, standard):
                for mask in ((0, 1, 4) if standard else (0,)):
                    test(x, y+40, z, mask, y)
                    test(x, y-15, z, mask, None)
        if standard:
            for t in bed+ends:
                for x, y, z in samples(t, not active or set(active) in ({1, 3}, {2, 4})):
                    test(x, y+40, z, 0, y)
                    test(x, y-15, z, 0, None)
        label = "+".join(map(str, active)) or "fixed"
        cases[label] = calls-start
    change(cpu, blob, [1, 3])
    return dict(syntheticCases=cases, queries=calls, maxError=worst)


def road(primary, alternate):
    x0, z0 = -4457.8134765625, 1304.75146484375
    length = hypot(-9050-x0, 2680-z0)
    u0, v0 = (-9050-x0)/length, (2680-z0)/length
    rows = []
    # W00 faces 528 and 529 span the mouth at distances 876..910.
    # Also measure the continuation behind both wall pairs separately.
    for drift in range(-240, 241, 80):
        delta = []
        for d in range(-2120, 1161, 40):
            x = x0+u0*d-v0*drift
            z = z0+v0*d+u0*drift
            for cpu, correction in ((primary, 0), (alternate, 100)):
                ok, height = cpu.probe((x, -160-correction, z), 0, False)
                check(ok and abs(height+200) < .02, f"Area 02 approach {drift} {d} at {x}, {z} found {ok} {height}")
                delta.append(abs(height+200))
        rows.append(dict(offset=drift, queries=len(delta), maxError=max(delta)))
    remote = []
    for drift in (-240, -160, -80, 0, 80, 160, 240):
        peak = [0., 0.]
        for d in range(1200, 4801, 40):
            x = x0+u0*d-v0*drift
            z = z0+v0*d+u0*drift
            for index, cpu in enumerate((primary, alternate)):
                ok, y = cpu.probe((x, -160-100*index, z), 0, False)
                check(ok, "Missing continuation behind west walls")
                peak[index] = max(peak[index], abs(y+200))
        check(peak[0] < .02 and peak[1] < (39 if drift < -80 else .02), "Remote road changed")
        remote.append(dict(offset=drift, primary=peak[0], shell=peak[1]))
    return dict(approach=rows, behindWalls=remote, behindWallQueries=7*91*2)


def crossing(src, dst, g, s):
    bed, ends, ramps = fixed_skin(src, dst)
    primary, alternate, results = {}, {}, {}
    for role, key in ((1, "east"), (3, "west")):
        primary[role], alternate[role], results[key] = compare_skin(src, dst, role)
    check(not any(area(common(t, q)) > .001 for t in primary[1] for q in primary[3]), "Filled original gap")
    primary_report = probe_states(dst["g00"], g, False, bed, ends, ramps, primary)
    alternate_report = probe_states(dst["g00-shell"], s, True, bed, ends, ramps, alternate)
    return dict(panels=results, bedTriangles=len(bed), ends=len(ends), alternateRampCopies=len(ramps),
                primary=primary_report, alternate=alternate_report, roadTo02=road(g, s))
