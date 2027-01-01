"""Independent Area 07 top-surface and clearance probes in map coordinates.

These are geometric tests. No claim is made about hunter dimensions, collision
mask activation, action selection or the game's runtime streaming state.
"""
from collections import defaultdict
import math
from steppe_data import sbc_geometry, sbc_offsets
from verify_overlap import area, common, model_faces
from verify_atlas import triangle
from verify_patch import h, check, layout

LINES = {
    "south": [(-1637, 6610), (-1260, 6260), (-570, 5740), (-225, 5110), (0, 4330),
              (0, 3640), (0, 2060), (0, 840), (0, -260)],
    "east": [(0, -260), (1740, -260), (2350, -260), (2989, -286)],
    "foot": [(0, -260), (0, -1760)],
    "high": [(0, -2250), (0, -3980), (-329, -7099)]
}


def sample(points, step):
    yield points[0]
    for a, b in zip(points, points[1:]):
        count = math.ceil(math.dist(a, b)/step)
        for n in range(1, count+1):
            yield tuple(x+(y-x)*n/count for x, y in zip(a, b))


def plane(tri, x, z, both=False):
    (a, b, c), (d, e, f), (g, i, j) = tri
    det = (d-a)*(j-c)-(g-a)*(f-c)
    if abs(det) < 1e-6 or (not both and det > 0):
        return
    u = ((x-a)*(j-c)-(z-c)*(g-a))/det
    v = ((d-a)*(z-c)-(f-c)*(x-a))/det
    if min(u, v, 1-u-v) >= -1e-6:
        return b+u*(e-b)+v*(i-b)


def move(tri, shift):
    return [tuple(x+y for x, y in zip(p, shift)) for p in tri]


def section(poly, y, sign):
    cut = []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        s, t = sign*(a[1]-y), sign*(b[1]-y)
        if s >= 0:
            cut.append(a)
        if s*t < 0:
            cut.append(tuple(x+(z-x)*s/(s-t) for x, z in zip(a, b)))
    return cut


def obstruction(tri, x, y, z, radius, height):
    pts = section(section(tri, y+3, 1), y+height, -1)
    if not pts:
        return False
    hit = plane(tri, x, z, True)
    if hit and y+3 <= hit <= y+height:
        return True
    for (a, _, b), (c, _, d) in zip(pts, pts[1:]+pts[:1]):
        dx, dz = c-a, d-b
        k = min(1, max(0, ((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz+1e-15)))
        if (x-a-k*dx)**2+(z-b-k*dz)**2 < radius**2:
            return True
    return False


class Geometry:
    def __init__(self, limit=36):
        self.limit = limit
        self.cells = defaultdict(list)

    def insert(self, tag, n, tri):
        xs, _, zs = zip(*tri)
        for i in range(max(-self.limit, math.floor(min(xs)/240)-1), min(self.limit+1, math.floor(max(xs)/240)+2)):
            for j in range(max(-self.limit, math.floor(min(zs)/240)-1), min(self.limit+1, math.floor(max(zs)/240)+2)):
                self.cells[i,j].append((tag, n, tri))

    def add(self, name, data, shift=(0, 0, 0), model=False):
        if model:
            for n, t in enumerate(model_faces(data)):
                self.insert(name, n, move(t, shift))
            return
        v, faces = sbc_geometry(data)
        off = sbc_offsets(data)[0]
        for n, t in enumerate(faces):
            tag = h(data, off+32*n+18)
            self.insert(name, (n, tag), move([v[j] for j in t], shift))

    def nearby(self, x, z):
        return self.cells[math.floor(x/240), math.floor(z/240)]

    def heights(self, x, z, both=False):
        for tag, n, t in self.nearby(x, z):
            y = plane(t, x, z, both)
            if y is not None:
                yield y, tag, n


def support(mesh, x, z):
    return max(((y, tag, n) for y, tag, n in mesh.heights(x, z)
                if tag != "g00" or n[1] not in (0, 17)), default=(-99999, "", (-1, -1)))


def local_members(arc):
    return {name.split("\\")[-1]: layout.read_member(arc, entry)
            for (name, kind), entry in layout.archive_members(arc).items()
            if kind in (0x58a15856, 0x51fc779f) and "k00" in name}


def build(data, local, shift):
    g, w, m, shell, cam = (Geometry() for _ in range(5))
    g.add("g00", data["g00"])
    w.add("w00", data["w00"])
    w.add("w00-shell", data["w00-shell"])
    m.add("base", data["m01a07d"], model=True)
    for key in ["m01a07d-light", "m01a07d-nolight"]:
        if key in data:
            m.add(key, data[key], model=True)
    shell.add("shell", data["g00-shell"])
    cam.add("cam", data["cam"])
    if shift is not None:
        offset = (-26, 4046.01+shift, -610)
        g.add("kg", local["m01a07d-k00-a-g00"], offset)
        w.add("kw", local["m01a07d-k00-a-w00"], offset)
        m.add("km", local["m01a07d-k00-off"], offset, model=True)
    return g, w, m, shell, cam


def scan(geometry, line, step=12, radius=74, height=220):
    g, w, m, shell, cam = geometry
    previous = None
    for x, z in sample(line, step):
        y, tag, face = support(g, x, z)
        grade = 0.
        if previous is not None:
            u, v, s = previous
            grade = math.degrees(math.atan2(abs(y-v), math.hypot(x-u, z-s)))
        previous = x, y, z
        blocked = [(k, i) for k, i, tri in w.nearby(x, z)
                   if obstruction(tri, x, y, z, radius, height)]
        visible = sorted((h-y, k, j) for h, k, j in m.heights(x, z, True) if -1000 < h-y < 300)
        error = min((abs(value) for value, k, j in visible), default=9999)
        shell_error, cam_error = [min((abs(h-y) for h, _, _ in mesh.heights(x, z)), default=9999)
                                  for mesh in (shell, cam)]
        yield dict(x=x, y=y, z=z, grade=grade, layer=tag, face=face, blocked=blocked,
                   visual=error, high=visible[-1] if visible else (-9999, "", 0),
                   shell=shell_error, camera=cam_error)


def under_bank(bank, wall):
    # Clip a 3D wall triangle against each XZ triangle of the approach.
    # This also handles a vertical wall which projects to a line. On the
    # resulting polygon the height gap is affine, so its extrema are at vertices.
    worst = -math.inf
    for tri in bank:
        if max(p[0] for p in wall) < min(p[0] for p in tri) or min(p[0] for p in wall) > max(p[0] for p in tri):
            continue
        if max(p[2] for p in wall) < min(p[2] for p in tri) or min(p[2] for p in wall) > max(p[2] for p in tri):
            continue
        poly = list(wall)
        for a, b in zip(tri, tri[1:]+tri[:1]):
            dx, dz = b[0]-a[0], b[2]-a[2]

            def inside(p):
                return dz*(p[0]-a[0])-dx*(p[2]-a[2])

            output = []
            for p, q in zip(poly, poly[1:]+poly[:1]):
                s, t = inside(p), inside(q)
                if s >= 0:
                    output.append(p)
                if s*t < 0:
                    output.append(tuple(x+(y-x)*s/(s-t) for x, y in zip(p, q)))
            poly = output
            if not poly:
                break
        for x, y, z in poly:
            worst = max(worst, y-plane(tri, x, z))
    check(math.isfinite(worst), "wall outside projected approach")
    return -worst


def buried_walls(data, local):
    result = {}
    for name, shift in (("w00", False), ("w00-shell", False), ("platform", True)):
        d = local["m01a07d-k00-a-w00"] if shift else data[name]
        vertices, faces = sbc_geometry(d)
        fa = sbc_offsets(d)[0]
        selected = defaultdict(list)
        for j, tri in enumerate(faces):
            tag = h(d, fa+32*j+18)
            p = tuple(vertices[k] for k in tri)
            if shift:
                selected["platform"].append(move(p, (-26, 4046.01, -610)))
            elif tag in ((2, 3, 12, 14) if name == "w00" else (1, 2)) and min(x[2] for x in p) > 3000 and max(x[1] for x in p) < 3300:
                selected["south"].append(p)
            elif tag in ((18, 19, 20, 21, 22) if name == "w00" else (1, 2)) and min(x[0] for x in p) > 1900 and max(x[1] for x in p) < 5500:
                selected["east"].append(p)
        for key, faces in selected.items():
            result[name+"_"+key] = faces
    check(len(result) == 5, "incomplete wall checks")
    return result


def wall_cover(data, local, bank):
    result = {}
    for key, faces in buried_walls(data, local).items():
        margin = min(under_bank(bank, p) for p in faces)
        result[key] = dict(faces=len(faces), minCover=margin)
        check(margin > 1, f"uncovered ledge on {key}, margin {margin}")
    return result


def check_grade_band(bank, indices=None):
    # Intersect every inserted face with a belt wider than the sampled paths.
    # Bound the true gradient in any local travel direction, including lateral
    # movement. The original climb and the outer shoulders are not in the belt.
    result = {}
    for key in ("south", "east", "foot"):
        half = (160 if key == "east" else 480)+110
        path = LINES[key]
        mask = []
        for (x, z), (xx, zz) in zip(path, path[1:]):
            a, b = (0, half) if key == "east" else (half, 0)
            points = [(x+a, 0, z+b), (x-a, 0, z-b), (xx+a, 0, zz+b), (xx-a, 0, zz-b)]
            mask.extend([[points[i] for i in ids] for ids in [(0, 1, 2), (1, 2, 3)]])
        included = [face for face in bank if any(area(common(face, cut)) > .00001 for cut in mask)]
        if indices is not None:
            indices.update(j for j, face in enumerate(bank) if face in included)
        peak = max(triangle(face, (0, 1, 2))[1] for face in included)
        check(peak < 30, "steep inserted face on "+key)
        result[key] = dict(halfWidth=half, shiftAxis="Z" if key == "east" else "X",
                           insertedFaces=len(included), maxFaceDegrees=peak)
    return result


def validate_routes(data, local, bank):
    states = {}
    base_points, base_triangles = sbc_geometry(data["g00"])
    band = check_grade_band(bank)
    for name, shift in (("placed", 0), ("lowered_hypothesis", -1000), ("omitted", None)):
        geometry = build(data, local, shift)
        network = {}
        for key, path in LINES.items():
            lanes = (-160, -80, 0, 80, 160) if key == "east" else (-480, -240, 0, 240, 480)
            all_samples = []
            for offset in lanes:
                side = [(x, z+offset) if key == "east" else (x+offset, z) for x, z in path]
                sampled = list(scan(geometry, side, step=10))
                if offset == 0:
                    rise = sampled[-1]["y"]-sampled[0]["y"]
                all_samples.extend(sampled)
            samples = all_samples
            check(all(p["layer"] == "g00" for p in samples), "route lacks permanent support")
            faces = {p["face"][0] for p in samples}
            face_grade = max(triangle(base_points, base_triangles[k])[1] for k in faces)
            check(face_grade < 30, "support face is too steep on "+key)
            peak = max(p["grade"] for p in samples)
            obstruction_count = sum(bool(p["blocked"]) for p in samples)
            deviation = max(p["visual"] for p in samples)
            top = max(p["high"][0] for p in samples)
            check(peak < 30 and obstruction_count == 0 and deviation <= 12 and top <= 12,
                  f"failed section {name} {key} slope {peak} blocked {obstruction_count} model {deviation} top {top}")
            network[key] = dict(samples=len(samples), offsets=lanes, rise=rise, maxLineDegrees=peak, maxFaceDegrees=face_grade,
                                obstructionSamples=obstruction_count, worstNearestVisual=deviation,
                                maxVisualAbove=top, worstShell=min(9999, max(p["shell"] for p in samples)),
                                worstCamera=min(9999, max(p["camera"] for p in samples)))
        jump = support(geometry[0], 0, -1990)[0]-support(geometry[0], 0, -1970)[0]
        check(1400 < jump < 1800, "upper ledge missing")
        states[name] = dict(paths=network, sectionRise=jump)
    return dict(sampleStep=10, gaugeRadius=74, gaugeHeight=220, gradeBands=band,
                wallClearance=wall_cover(data, local, bank), states=states)
