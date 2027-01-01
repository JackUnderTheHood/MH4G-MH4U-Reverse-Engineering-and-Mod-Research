"""Read the pinned Steppe inputs and index their native topology independently."""
from collections import defaultdict
import hashlib
import math
import struct

import verify_overlap as overlap
import verify_regions as regions
from verify_patch import check, h, layout, romfs, seams, sha, u, vec
from verify_sites import Layer, model_indices

AREAS = (2, 3, 4, 6, 7, 8, 9)
# Floor material slots reviewed in each pinned base MOD and its MRL.
# Skip water, vines, unclassified streams and vertical scenery.
MATERIALS = {
    2: (4, 6, 7, 9, 10, 11, 12, 14, 15, 16, 17, 18, 21),
    3: (0, 1, 2, 3, 4, 7, 8, 9, 12, 13, 14),
    4: (0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25),
    6: (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 16, 17, 19, 20, 22, 23, 24, 25),
    7: (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    8: (0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 17, 18, 22, 26, 29),
    9: (0, 1, 2, 3, 4, 8, 9, 10, 11, 12, 14, 15),
}


def area_id(i):
    return "m01a%02d" % i


def read_archives(region):
    game = romfs.Game(romfs.DEFAULT, region.lower())
    prefix = "data/" if region.upper()=="JPN" else "loc/data/"
    archives = {}
    for name in ["m01"]+[area_id(i) for i in AREAS]:
        key = prefix+name+".arc"
        check(key not in game.update.entries, "overlay precedence differs")
        archives[name] = game.base.get(key)
    return archives


def members(archives):
    data = {}
    wanted = {area_id(i)+"d"+tail for i in AREAS
              for tail in ["", "-info"]+["-a-"+key for key in regions.LAYERS]}
    for archive in archives.values():
        for (path, kind), entry in layout.archive_members(archive).items():
            name = path.split("\\")[-1]
            if name in wanted and kind in (0x58a15856, 0x51fc779f, 0x065375d5):
                check(name not in data, "duplicate stage member "+name)
                data[name] = layout.read_member(archive, entry)
    return data


def fetch(data, i, key=""):
    return data[area_id(i)+"d"+("-a-"+key if key else "")]


def unpack(d, offset, fmt):
    return struct.unpack_from("<"+fmt, d, offset)


def sbc_offsets(d):
    parts, records, links, faces, vertices = unpack(d, 16, "HHIII")
    fa = 72+parts*72+links*10
    va = fa+faces*32
    ga = va+vertices*16+records*32
    return fa, va, ga


def signature(data, i):
    digest = hashlib.sha256(("MH4T/"+area_id(i)+"/geometry/1\0").encode("ascii"))

    def span(value):
        digest.update(struct.pack("<I", len(value)))
        digest.update(value)

    span(data[area_id(i)+"d-info"])
    d = fetch(data, i)
    span(d[:128])
    span(d[u(d, 48):u(d, 52)])
    for j in range(h(d, 8)):
        rec = u(d, 52)+48*j
        box = u(d, 52)+48*h(d, 8)+4+144*j
        span(d[rec:rec+40])
        span(d[box+16:box+144])
    span(d[u(d, 56):])
    for key in regions.LAYERS:
        d = fetch(data, i, key)
        parts = h(d, 16)
        span(d[:72])
        for part in range(parts):
            rec = 72+72*part
            span(d[rec:rec+36])
            span(d[rec+44:rec+72])
        span(d[72+72*parts:sbc_offsets(d)[1]+16*u(d, 28)])
    return digest.hexdigest()


def markers(data, i):
    d = data[area_id(i)+"d-info"]
    result = []
    pos = 24
    for stride in (28, 28, 20, 24):
        count = u(d, pos)
        pos += 4
        for j in range(count):
            result.append(vec(d, pos+4))
            pos += stride
    check(pos==len(d), "unexpected SIS layout")
    return result


def parts(d):
    for i in range(h(d, 16)):
        p = 72+72*i
        yield (p, *unpack(d, p+44, "7I"))


def sbc_geometry(d):
    fa, va, _ = sbc_offsets(d)
    vs = [vec(d, va+16*k) for k in range(u(d, 28))]
    triangles = []
    for _, _, _, face, count, base, _, _ in parts(d):
        for j in range(face, face+count):
            triangles.append(tuple(base+k for k in unpack(d, fa+32*j+12, "3H")))
    return vs, triangles


def protected(d):
    fa, _, _ = sbc_offsets(d)
    points, triangles = sbc_geometry(d)
    blocked = set()
    sides = defaultdict(list)
    for a, first, links, f, _, base, size, role in parts(d):
        low, high = vec(d, a), vec(d, a+16)
        for j in range(base, base+size):
            if role or not low[1]<points[j][1]<high[1]:
                blocked.add(j)
        if role:
            for j, p in enumerate(points):
                if all(lo-gap<=v<=hi+gap for v, lo, hi, gap in zip(p, low, high, (200, 600, 200))):
                    blocked.add(j)
        for j in range(first, first+links):
            left, right = unpack(d, 72+72*h(d, 16)+10*j, "2H")
            if right != 65535:
                blocked.update(triangles[f+left])
                blocked.update(triangles[f+right])
    for j, tri in enumerate(triangles):
        rec = fa+32*j
        if vec(d, rec)[1]<.65:
            blocked.update(tri)
        for k in range(3):
            tag = d[rec+24+k]
            pair = tuple(sorted((tri[k], tri[(k+1)%3])))
            sides[pair].append((j, tag))
            if tag==0:
                blocked.update(pair)
            elif tag==1:
                blocked.update(tri)
    for group in sides.values():
        if len(group)!=2 and any(code for j, code in group):
            for j, _ in group:
                blocked.update(triangles[j])
    return blocked


def layer_materials(d):
    result = []
    for k in range(h(d, 8)):
        part = u(d, 52)+k*48
        slot = (u(d, part+4)>>12)&4095
        result.extend([slot if d[part+10] in (28, 32) else -1]*h(d, part+2))
    return result


def index(triangles, cell=460):
    lookup = defaultdict(list)
    boxes = []
    for i, face in enumerate(triangles):
        x, z, u, v = overlap.bounds(face)
        boxes.append((x, z, u, v))
        for j in range(math.floor(x/cell), math.floor(u/cell)+1):
            for k in range(math.floor(z/cell), math.floor(v/cell)+1):
                lookup[j, k].append(i)

    def nearby(face, margin=0):
        x, z, u, v = overlap.bounds(face)
        seen = set()
        for j in range(math.floor((x-margin)/cell), math.floor((u+margin)/cell)+1):
            for k in range(math.floor((z-margin)/cell), math.floor((v+margin)/cell)+1):
                for i in lookup.get((j, k), ()):
                    if i in seen:
                        continue
                    seen.add(i)
                    a, b, c, d = boxes[i]
                    if max(x-c, z-d, a-u, b-v)<=margin:
                        yield i
    return nearby


def lock_contacts(layer, fixed, walls, floor_locks):
    # Moving part of a hard edge can open a visible crack. Keep every copy
    # of a position that belongs to an unsupported or wall-adjacent face.
    nearby = index([t for t, _, _, _ in walls])
    fixed = set(fixed)
    weights = layer.weights
    reachable = {k for k, w in enumerate(weights) if any(j not in floor_locks and abs(a)>1e-10 for j, a in w.items())}
    for n, triangle in enumerate(layer.faces):
        ids = layer.indices[n]
        if not any(k in reachable and k not in fixed for k in ids):
            continue
        try:
            # Very thin triangles can fold under sub-unit changes. Also
            # pin steep visual sides even when a smooth vertex normal points up.
            if overlap.area([p[::2] for p in triangle])<.01 or grade(triangle)>1.16:
                fixed.update(ids)
                continue
        except ValueError:
            fixed.update(ids)
            continue
        low, high = min(v[1] for v in triangle), max(v[1] for v in triangle)
        for j in nearby(triangle, 160):
            wall, _, lower, upper = walls[j]
            if lower>high+300 or upper<low-300:
                continue
            common = overlap.common(wall, triangle)
            for k, p in enumerate(triangle):
                if ids[k] in fixed or ids[k] not in reachable:
                    continue
                if any(overlap.distance(p, wall[m-1], wall[m])<=160 for m in range(3)):
                    fixed.add(ids[k])
                elif common:
                    value = overlap.plane([(x, int(k==r), z) for r, (x, _, z) in enumerate(triangle)])
                    if any(abs(value(*q))>1e-10 for q in common):
                        fixed.add(ids[k])
    positions = {layer.xyz[j] for j in fixed}
    frozen = {j for j, p in enumerate(layer.xyz) if p in positions and weights[j]}
    result = Layer(layer.xyz, layer.indices, layer.faces, [{} if j in frozen else w for j, w in enumerate(weights)])
    result.frozen = {k: weights[k] for k in frozen}
    return result


def load_area(data, i):
    d, s, m = (fetch(data, i, k) for k in ("g00", "g00-shell", ""))
    g, gi = sbc_geometry(d)
    sh, si = sbc_geometry(s)
    model = list(regions.mod_vertices(m))
    pinned = {p for p, ny in model if ny<.42}
    gi_lookup = regions.ground_index(d)

    def binding(p, limit):
        selected = gi_lookup(p, limit)
        if selected is None:
            return {}
        index, weights = selected
        return dict(zip(gi[index], weights))

    layers = dict(
        g=Layer(g, gi, seams.ground(d)[0], [{k: 1} for k in range(len(g))]),
        shell=Layer(sh, si, seams.ground(s)[0], [binding(p, 85) for p in sh]),
        model=Layer([p for p, ny in model], list(model_indices(m)), list(overlap.model_faces(m)),
                    [binding(p, 40) if p not in pinned else {} for p, ny in model]))
    cam = seams.ground(fetch(data, i, "cam"))[0]
    walls = [(face, overlap.bounds(face), min(p[1] for p in face), max(p[1] for p in face))
             for key in ("w00", "w00-shell") for face in seams.ground(fetch(data, i, key))[0]]
    fixed = protected(d)
    slots = layer_materials(m)
    layers["shell"] = lock_contacts(layers["shell"], protected(s), walls, fixed)
    layers["model"] = lock_contacts(layers["model"], [j for j, slot in enumerate(slots) if slot not in MATERIALS[i]], walls, fixed)
    return layers, cam, walls


def grade(triangle):
    plane = overlap.plane(triangle)
    x, y, z = triangle[0]
    return math.hypot(plane(x+1, z)-y, plane(x, z+1)-y)
