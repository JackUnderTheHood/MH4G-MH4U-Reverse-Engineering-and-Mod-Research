"""Independent measurements of Heaven's Mount, using only the extracted files."""
from collections import Counter, defaultdict, deque
from struct import unpack_from

import numpy as np

from area_data import (LAYER, MOD, check, items, model, name, read, selected,
                       u, vec, xyz)
from area_archives import copied
from area_geometry import Layer, scene
from mount_sampling import hit, transfer

WALL = {"g00": 39, "w00": 343, "w00-shell": 89}
FRONTS = {20, 27, 35, 67, 77, 92}


def playable(n, sheet):
    return (np.isin(sheet.types, (0, 4)) & (sheet.zones > 0) & (sheet.area > 0)
            & (sheet.zones <= (5 if n == 3 else 6)))


def entries(raw):
    p = 24
    for section, stride in enumerate((28, 28, 20, 24)):
        count = u(raw, p)
        p += 4
        for i in range(count):
            yield section, i, p, np.array(vec(raw, p+4)), tuple(raw[p+16:p+18])
            p += stride
    check(p == len(raw), "SIS block lengths")


def boundaries(n, raw):
    if n == 5:
        # Leave the eastern corridor out of the bank measurement.
        return [(np.array([2850, 0, 0]), np.array([-1, 0, 0]))]
    rows = list(entries(raw))
    cuts = []
    for section, _, _, exit_point, code in rows:
        if section != 1 or code[1] == 4:
            continue
        arrival, = (p for side, _, _, p, addr in rows if side == 2 and addr == code)
        direction = arrival - exit_point
        direction[1] = 0
        cuts.append((arrival, direction / np.linalg.norm(direction)))
    check(len(cuts) == 3, "Mount 03 ground entry lines")
    return cuts


def clip(points, base, direction):
    if len(points) < 3:
        return []
    result = []
    a = points[-1]
    x = np.dot(a-base, direction)
    for b in points:
        y = np.dot(b-base, direction)
        if (x < 0) != (y < 0):
            result.append((x*b-y*a)/(x-y))
        if y >= 0:
            result.append(b)
        x, a = y, b
    return result


def projected(n, sheet, lines):
    parts = np.zeros(2)
    for i in np.flatnonzero(playable(n, sheet) & (sheet.zones <= 5)):
        poly = sheet.v[sheet.f[i]]
        for base, axis in lines:
            poly = clip(poly, base, axis)
        if len(poly) < 3:
            continue
        x, _, z = np.asarray(poly).T
        k = int(sheet.zones[i] >= (5 if n == 3 else 2))
        parts[k] += (z @ np.roll(x, -1) - x @ np.roll(z, -1))*.5
    return parts


def columns(n, old, new):
    start, end = playable(n, old), playable(n, new)
    check(np.array_equal(old.f[start], new.f[end]) and
          np.array_equal(old.slot[start], new.slot[end]) and
          np.all(new.area[end] > 0), "Primary face topology and orientation")
    pairs = defaultdict(list)
    for k in np.unique(old.f[start]):
        pairs[tuple(old.v[k, [0, 2]])].append(k)
    risen = []
    collapsed = 0
    for ids in pairs.values():
        if len(ids) <= 1:
            continue
        points = new.v[ids]
        check(np.ptp(points[:, 0]) == np.ptp(points[:, 2]) == 0, "Separated Mount lip")
        if n == 5:
            check(np.ptp(points[:, 1] - old.v[ids, 1]) < .001, "Local step height drift")
        rise = np.ptp(points[:, 1])
        if rise > 0:
            risen.append((points[0, 0], points[0, 2], rise))
        else:
            collapsed += 1
    check((len(risen), collapsed) == ((18, 32) if n == 3 else (44, 0)), "Unexpected lip count")
    if n == 3:
        check(all(h == 1400 for _, _, h in risen), "Uneven main ridge")
    return np.array(sorted(risen)), collapsed


def edge_set(faces):
    edges = Counter(tuple(sorted((int(t[i]), int(t[(i+1)%3])))) for t in faces for i in range(3))
    check(max(edges.values()) == 2, "Non-manifold shell patch")
    return {e for e, count in edges.items() if count == 1}


def collision(n, before, after):
    counts = {}
    for key in LAYER:
        a, b = Layer(before[key]), Layer(after[key])
        cut = WALL.get(key, 0) if n == 3 else 0
        extra = (6 if n==5 else 12) if key=="g00-shell" else 0
        assignments = Counter()
        check(np.array_equal(a.prop, b.prop) and len(b.v) == len(a.v)+extra and
              len(b.f) == len(a.f)-cut+2*extra, "Collision layer size or surface flag")
        check(np.array_equal(a.v[:, 0], b.v[:len(a.v), 0]) and
              np.max(abs(a.v[:, 2]-b.v[:len(a.v), 2])) < 1650, "Collision motion")
        original = {tuple(t): (i, int(a.slot[i])) for i, t in enumerate(a.f)}
        removed = set(range(len(a.f)))
        grown = []
        previous = -1
        for i, t in enumerate(b.f):
            if int(t.max()) >= len(a.v):
                grown.append(i)
                continue
            j, slot = original[tuple(t)]
            if n==3 and key.startswith("w00"):
                base = slot
                if key=="w00":
                    slot = {23:19, 15:14, 24:14, 25:14}.get(slot, slot)
                    if slot==3 and max(a.v[t,1])<6000:
                        slot = 2
                else:
                    if slot==4:
                        slot = 3
                    elif slot==0 and max(a.v[t,1])<6000:
                        slot = 1
                if slot!=base:
                    assignments[base,slot] += 1
                    q,p = a.prop[base], b.prop[slot]
                    check(q[0]==p[0] and ((p[0]==81 and q[7]==p[7] and p[8]==8)
                          or (p[0]==241 and p[10]==1)), "Wall or crown changed sector")
            check(j > previous and slot == b.slot[i], "Unexpected face or surface change")
            previous = j
            removed.remove(j)
        if n==3 and key.startswith("w00"):
            expected = {(4,3):20, (0,1):10} if key.endswith("shell") else {
                (23,19):40, (15,14):3, (24,14):8, (25,14):3, (3,2):24}
            check(assignments==expected,"Unexpected climb profile")
        if extra:
            check(removed == (FRONTS if n==5 else {86,90,92,98,114,118,120}) and len(grown) == len(removed)+2*extra and
                  edge_set(a.f[sorted(removed)]) == edge_set(b.f[grown]) and
                  np.max(b.angle[grown]) < 40, "Moved or inverted shell border")
        else:
            check(len(removed) == cut and not grown, "Unexpected contact growth")
            if key == "g00" and removed:
                check(np.all(a.types[list(removed)] == 126), "Removed a non-helper ground face")
        counts[key] = dict(original=len(a.f), edited=len(b.f), removed=cut, samples=extra, remapped=sum(assignments.values()),
                           moved=int(np.any(a.v != b.v[:len(a.v)], axis=1).sum()))
    return counts


def check_gates(n, old, new, report):
    routes = {(t["arrival"], t["peer"], t["tag"]): t for t in report["routes"]}
    offsets = [(8, 12)]
    check(xyz(report["center"]) == new["info"][8:20], "Room centre")
    for section, i, at, p, (tag, peer) in entries(old["info"]):
        if section in (1, 2):
            t = routes.pop((section == 2, peer, tag))
            check(xyz(t["previous"]) == xyz(p) and xyz(t["result"]) == new["info"][at+4:at+16] and
                  abs(t["result"][0]-p[0]) < .001 and (section == 2 or abs(t["result"][2]-p[2]) < .001),
                  "Gate identity or position")
            offsets.append((at+8, 8))
        if section == 3:
            check(n == 5 and i < 4, "Unknown overhang marker")
            x, y, z = vec(new["info"], at+4)
            a, b = Layer(old["g00"]), Layer(new["g00"])
            top, face = hit(a, p[None, :], a.slot == 17)
            moved = transfer(a.v, b.v, a.f[face], top)
            delta = moved[0]-top[0]
            check(110 < top[0, 1]-p[1] < 165 and x == p[0] and
                  np.max(abs(p + delta - [x, y, z])) < .004, "Detached overhang marker")
            offsets.append((at+8, 8))
    check(not routes, "Missing SIS gate")
    copied(old["info"], new["info"], offsets, "Unexpected SIS edit")
    a, b = old["camera"], new["camera"]
    edits = []
    for i, key in enumerate(((8, 1), (4, 0)) if n == 3 else ((4, 0),)):
        t, = (t for t in report["routes"] if t["arrival"] and (t["peer"], t["tag"]) == key)
        delta = np.subtract(t["result"], t["previous"])
        for k in (4, 12, 20, 28, 32, 36):
            j = 40+40*i+k
            shift = unpack_from("<f", b, j)[0]-unpack_from("<f", a, j)[0]
            check(abs(shift-delta[2 if k < 32 else 1]) < .003, "Camera range drift")
            edits.append((j, 4))
    copied(a, b, edits, "Unexpected camera edit")
    return len(report["routes"])


def items_check(old, new, rooms):
    offsets = items.table(old, "m05d")
    check(len(offsets) == 65 and offsets == items.table(new, "m05d"), "Mount IPS table")
    allowed = []
    for report in rooms:
        n = report["room"]
        for site in report["sites"]:
            pos = offsets[n, site["label"]]
            check(pos+4 == site["offset"] and old[pos:pos+12] == xyz(site["previous"]) and
                  new[pos:pos+12] == xyz(site["result"]), "IPS centre")
            change = np.subtract(site["witness"], site["result"])
            check(np.hypot(change[0], change[2]) <= site["radius"]+.001 and
                  abs(change[1]) <= site["halfHeight"]+.001, "IPS reach")
            if site["basis"] == "Upper shelf":
                check(site["result"] == site["previous"], "Isolated mine moved")
            allowed.append((pos+4, 8))
    check(len(set(allowed)) == 21, "Special and group site coverage")
    copied(old, new, allowed, "Unselected IPS site or parameter")


def walk(sheet, wall, level, start, ends, spacing=40, emit=None, clearance=2):
    """Grid accessibility without jumping. Cross only the indicated floor.
    Block wall intersections at ankle, hip and head level. The default leaves
    two grid cells of clearance to the perimeter and blocked cells.
    """
    mask = playable(5 if level == -340 else 3, sheet) & np.all(sheet.v[sheet.f, 1] == level, axis=1)
    if level==3900:
        mask = playable(3,sheet) & (sheet.zones==5)
    v = sheet.v[sheet.f[mask]]
    lo = v.min((0, 1)) - 5*spacing
    hi = v.max((0, 1)) + 5*spacing
    x = np.arange(lo[0], hi[0], spacing)
    z = np.arange(lo[2], hi[2], spacing)
    surface = sheet.heights(np.flatnonzero(mask), x, z)
    grid = np.isfinite(surface)
    grade = grid & (abs(surface-level)>.001)
    if grade.any():
        ir, ic = np.where(grade)
        # The restored pass has a changing grade. Clip each wall at the
        # local height for each non-flat cell and measure its distance.
        for tri in wall.v[wall.f]:
            lo3, hi3 = tri.min(0),tri.max(0)
            take = ((x[ic]>=lo3[0]-spacing) & (x[ic]<=hi3[0]+spacing) &
                    (z[ir]>=lo3[2]-spacing) & (z[ir]<=hi3[2]+spacing))
            for i,j in zip(ir[take],ic[take]):
                for d in (20,90,155):
                    y = surface[i,j]+d
                    if not lo3[1]<y<=hi3[1]:
                        continue
                    hits = [a+(b-a)*((y-a[1])/(b[1]-a[1]))
                            for a,b in zip(tri,tri[[1,2,0]]) if (a[1]<y)!=(b[1]<y)]
                    if len(hits)==2:
                        a,b = hits
                        ab = b-a
                        h = np.array([x[j],y,z[i]])-a
                        dx = h-ab*np.clip((ab@h)/(ab@ab+1e-12),0,1)
                        if np.max(abs(dx))<=spacing*.5:
                            grid[i,j] = False
                            break
    for d in (20, 90, 155):
        y = level+d
        for tri in wall.v[wall.f]:
            if tri[:, 1].min() >= y or tri[:, 1].max() < y:
                continue
            hits = []
            for i in range(3):
                a, b = tri[i], tri[i-1]
                if (a[1] < y) != (b[1] < y):
                    hits.append(a+(b-a)*((y-a[1])/(b[1]-a[1])))
            if len(hits) != 2:
                continue
            count = int(np.linalg.norm(hits[0]-hits[1])*3/spacing)+2
            pts = np.linspace(*hits, count)
            ix = np.rint((pts[:, 0]-x[0])/spacing).astype(int)
            iz = np.rint((pts[:, 2]-z[0])/spacing).astype(int)
            valid = (ix >= 0) & (iz >= 0) & (ix < len(x)) & (iz < len(z))
            iz,ix = iz[valid],ix[valid]
            grid[iz,ix] &= grade[iz,ix]
    for _ in range(clearance):
        grid = np.logical_and.reduce([np.roll(grid, (i, j), (0, 1))
                                     for i in (-1, 0, 1) for j in (-1, 0, 1)])
    def cell(pos):
        return int(np.argmin(abs(z-pos[1]))), int(np.argmin(abs(x-pos[0])))
    home = cell(start)
    check(grid[home], "No clear grid cell at entry "+str(start))
    queue = deque([home])
    dist = {home: 0}
    prev = {}
    while queue:
        i, j = queue.popleft()
        for pt in ((i-1, j), (i+1, j), (i, j-1), (i, j+1)):
            if grid[pt] and pt not in dist:
                queue.append(pt)
                dist[pt] = dist[i, j]+1
                prev[pt] = (i, j)
    traces = []
    for end in ends:
        pt = cell(end)
        check(pt in dist, "Disconnected entry and wall "+str((start, end)))
        line = []
        while True:
            line.append([round(x[pt[1]], 2), round(surface[pt],4), round(z[pt[0]], 2)])
            if pt == home:
                break
            pt = prev[pt]
        traces.append(line[::-1])
    if emit is not None:
        emit.append(np.array([[x[j], surface[i,j], z[i]] for i, j in dist]))
    return dict(grid=spacing, clearanceCells=clearance, heights=[20, 90, 155], reachable=len(dist),
                available=int(grid.sum()), paths=traces)


def vine_test(ground, wall, report, emit=None, spacing=40):
    check(np.all(np.isin(wall.types[np.isin(wall.zones, [5, 6])], [81])), "Vine type")
    footprint = set(map(tuple, ground.v[np.unique(ground.f[playable(3, ground)])]))
    locations = []
    segments = []
    for slot in (19, 14):
        v = wall.v[np.unique(wall.f[wall.slot == slot])]
        lower = np.array(sorted(v[v[:,1]==2500].tolist()))
        upper = v[v[:,1]==3900]
        check(len(lower)==len(upper)==(12 if slot==19 else 5) and all(tuple(p) in footprint
              for p in np.vstack([lower, upper])), "Broken ground to vine seam")
        check(all(list(p+[0,1400,0]) in upper.tolist() for p in lower),"Vine top")
        for a,b in zip(lower,lower[1:]):
            segments.append((a,b,slot))
    check(len(segments)==15 and all(np.array_equal(a[1],b[0]) for a,b in zip(segments,segments[1:])),
          "Unjoined climb wall")
    for i,(a,b,slot) in enumerate(segments):
        delta = np.cross(b-a, [0, 1, 0])[[0, 2]]
        centre = ((a+b)*.5)[[0, 2]]
        sites = []
        for distance in (260, -260):
            # The final 32-unit seam ends on the perimeter. Approach it
            # diagonally from the accessible side of that wall. The dense
            # cliff test also checks its full width on both sides.
            inset = 152*(b-a)[::2]/np.linalg.norm(delta) if i==14 else 0
            sites.append((centre+delta*distance/np.linalg.norm(delta)-inset).tolist())
        locations.append(dict(span=i+1, slot=slot, width=round(np.linalg.norm(delta), 2),
                              middle=centre.tolist(), foot=sites[0], head=sites[1]))
    arrivals = {r["peer"]: r["result"][::2] for r in report["routes"] if r["arrival"] and not r["tag"]}
    lower = walk(ground, wall, 2500, arrivals[1], [q["foot"] for q in locations]+[arrivals[5]], spacing, emit)
    upper = walk(ground, wall, 3900, arrivals[8], [q["head"] for q in locations], spacing, emit)
    return dict(walls=locations, lower=lower, upper=upper)

def exit_gap(wall, point, direction):
    """Find the first vertical curtain behind a SIS exit, along its axis."""
    found = []
    for i, tri in enumerate(wall.v[wall.f]):
        ab = np.unique(tri[:, [0, 2]], axis=0)
        if len(ab) != 2 or not tri[:, 1].min() < point[1] < tri[:, 1].max():
            continue
        a, b = ab
        d = b-a
        det = direction[0]*d[1]-direction[1]*d[0]
        if abs(det) < .0001:
            continue
        distance, t = np.linalg.solve(np.array([direction, -d]).T, a-point[::2])
        if -.01 <= distance <= 550 and 0 <= t <= 1:
            found.append((distance, distance*abs(det)/np.linalg.norm(d), int(wall.slot[i])))
    check(len(found) == 2 and np.allclose(found[0], found[1]), "Unpaired gate wall")
    return found[0]


def approaches(n, old, new, report):
    doors = report["routes"]
    routes = []
    for door in doors:
        peer = door["peer"]
        if door["arrival"] or (n == 3 and peer == 4):
            continue
        entry, = (r for r in doors if r["arrival"] and r["peer"] == peer and not r["tag"])
        rec = dict(peer=peer)
        for data, key, field in ((old, "previous", "check"), (new, "result", "expected")):
            entry_point = np.array(entry[key],dtype=float)
            centre = np.array(door[key])
            end = np.array(door[field])
            axis = centre[::2]-entry_point[::2]
            axis /= np.linalg.norm(axis)
            check(np.max(abs(centre[::2] - door["radius"]*axis - end[::2])) < .003, "SIS approach axis")
            sheet, wall = Layer(data["g00"]), Layer(data["w00"])
            path, _ = hit(sheet, np.linspace(entry_point, end, 125), playable(n, sheet))
            check(abs(centre[1]-path[-1, 1]) < door["halfHeight"], "Missed vertical gate")
            run, gap, slot = exit_gap(wall, end, axis)
            check(slot == (0 if n == 3 else 10), "Wrong end wall")
            rec[key] = dict(axialGap=round(run, 3), perpendicularGap=round(gap, 3),
                            endOffset=round(centre[1]-path[-1, 1], 3))
            if key == "result":
                check(np.max(abs(np.diff(path[:, 1]))) < 5, "Abrupt height change in entrance")
                rec["path"] = np.round(path, 4).tolist()
        for kind in ("axialGap", "perpendicularGap"):
            check(rec["result"][kind]+.01 >= rec["previous"][kind] > 100, "Reduced gate clearance")
        check(abs(rec["result"]["endOffset"]-rec["previous"]["endOffset"]) < .01,
              "Modified exit clearance")
        routes.append(rec)
    check(len(routes) == 3, "Ground approach count")
    return routes


def pathways(n, old, new, report, spacing=30):
    grid = []
    g, w = Layer(new["g00"]), Layer(new["w00"])
    if n == 3:
        out = vine_test(g, w, report, grid, spacing)
        clipped = []
        for pts in grid:
            for base, axis in boundaries(3, old["info"]):
                pts = pts[(pts-base) @ axis >= 0]
            clipped.append(len(pts))
        out["inside"] = clipped
        check(abs(clipped[0]/sum(clipped)-.5) < .016, "Unbalanced after wall clearance")
    else:
        starts = [r["expected"][::2] for r in report["routes"] if r["arrival"] and r["peer"] in (1, 6)]
        ends = [r["expected"][::2] for r in report["routes"] if not r["arrival"] and r["peer"] in (1, 6)]
        out = dict(lower=walk(g, w, -340, starts[0], starts[1:]+ends, spacing, grid))
    out["lanes"] = approaches(n, old, new, report)
    return out, np.vstack(grid)


def floor_check(n, old, new, report):
    a, b = Layer(old["g00"]), Layer(new["g00"])
    lips, retired = columns(n, a, b)
    lines = boundaries(n, old["info"])
    stock = projected(n, a, lines)
    edited = projected(n, b, lines)
    keys = ("originalLower", "originalUpper", "lower", "upper")
    check(np.max(abs(np.r_[stock, edited]-[report["footprint"][k] for k in keys])) < 1,
          "Editor area readout differs from extracted geometry")
    ratio = edited[0]/edited.sum() if n == 3 else edited[1]/stock[1]
    check(abs(ratio-.5) < .0001, "Projected area criterion")
    mask = playable(n, b)
    if n == 3:
        target = np.where(b.zones[mask] == 5, 3900, 2500)
        p,q = a.v[a.f[playable(n,a)]],b.v[b.f[mask]]
        x,z = p[:,:,0],p[:,:,2]
        grade = (np.clip((-6320-z)/190,0,1)*np.clip((z+15500)/4700,0,1)*
                 np.clip((960-x)/570,0,1)*np.clip((x+3870)/1820,0,1))
        expected = target[:,None] + grade*(p[:,:,1]-1775-target[:,None])
        check(np.max(abs(q[:,:,1]-expected))<.002 and np.count_nonzero(
              (np.abs(q[:,:,1]-target[:,None])>.001).any(axis=1))>0, "Unexpected Mount level or pass")
        check(np.array_equal(a.v[np.unique(a.f[a.zones == 7])], b.v[np.unique(a.f[a.zones == 7])]),
              "Isolated mining surface moved")
    else:
        low = mask & (b.zones == 1)
        check(np.all(b.v[b.f[low], 1] == -340) and np.max(b.angle[mask]) < 36, "Lower floor or terrace grade")
        check(edited[0]/stock[0] > 1.42, "No gain on the low side")
    levels = {}
    for zone in np.unique(b.zones[mask]):
        take = mask & (b.zones == zone)
        values = b.angle[take]
        levels[int(zone)] = dict(faces=int(take.sum()), slopeMedian=round(float(np.median(values)), 4),
                                 slopeMax=round(float(max(values)), 4),
                                 y=np.round(np.percentile(b.v[b.f[take], 1], [0, 100]), 3).tolist())
    return dict(projectedOriginal=stock.tolist(), projectedEdited=edited.tolist(), ratio=float(ratio),
                lips=lips.tolist(), retired=retired, levels=levels)
