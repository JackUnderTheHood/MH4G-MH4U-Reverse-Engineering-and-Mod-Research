"""Independent data-level checks on rebuilt multi-part SBCs and static MODs."""
from collections import defaultdict
import math
import struct
import light_bytes

from steppe_data import (MATERIALS, layer_materials, model_indices, parts, protected, sbc_geometry,
                         sbc_offsets, unpack)
from verify_patch import check, dot, h, ranges_changed, seams, sub, u, vec


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(a):
    length = math.hypot(*a)
    check(length>1e-7, "collapsed face")
    return tuple(x/length for x in a)


def normal(tri):
    return cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))


def allowed_bytes(a, b, allowed):
    return ranges_changed(a, b, allowed) if a!=b else 0


def welded(before, after):
    points = {}
    for p, q in zip(before, after):
        check(points.setdefault(p, q)==q, "coincident positions separated")


def cell(x, low, high, count):
    return max(0, min(count-1, int((x-low)*count/(high-low))))


def grids(a, b, triangles, dirty, allowed):
    start = sbc_offsets(a)[2]
    visited = set()
    cells = links = size = queries = 0
    for part, first, count, face, total, base, vertices, role in parts(a):
        check(b[start:start+4]==b"grco", "missing grco")
        nx, nz, flags = unpack(b, start+40, "3H")
        left, _, top = vec(b, start+8)
        right, _, bottom = vec(b, start+24)
        check(flags==257 and nx==max(1, int((right-left)/300)) and nz==max(1, int((bottom-top)/300)), "grid shape")
        table = start+46
        pool = table+8*nx*nz+4
        length = u(b, pool-4)
        boxes = pool+2*length
        check(a[start:boxes]==b[start:boxes], "XZ cells or original lookup changed")
        expected = defaultdict(set)
        group = {}
        cells += nx*nz
        size += length
        links += count
        for j in range(count):
            first_face, second_face = unpack(b, 72+72*h(b, 16)+10*(first+j), "2H")
            local = [first_face]+([second_face] if second_face!=65535 else [])
            check(all(k<total for k in local), "part-local face index")
            indices = [face+k for k in local]
            check(not visited.intersection(indices), "duplicate link")
            visited.update(indices)
            group[j] = indices
            points = [p for k in indices for p in triangles[k]]
            addr = boxes+28*j
            low, high = vec(b, addr), vec(b, addr+16)
            check(u(b, addr+12)==j, "local box ID")
            if dirty.intersection(indices):
                check(len(indices)==1 and role==0, "paired or secondary link moved")
                for off in (4, 20):
                    allowed.update(range(addr+off, addr+off+4))
                source = seams_vertices(a, indices[0])
                for offset, extreme, sign in ((4, min, -1), (20, max, 1)):
                    pad = round(sign*(unpack(a, addr+offset, "f")[0]-extreme(p[1] for p in source)))
                    check(abs(unpack(b, addr+offset, "f")[0]-extreme(p[1] for p in points)-sign*pad)<.002, "changed pad")
            for axis in range(3):
                for pad in (min(p[axis] for p in points)-low[axis], high[axis]-max(p[axis] for p in points)):
                    check(min(abs(pad-1), abs(pad-2))<.002, "padded box interval")
            for z in range(cell(low[2], top, bottom, nz), cell(high[2], top, bottom, nz)+1):
                for x in range(cell(low[0], left, right, nx), cell(high[0], left, right, nx)+1):
                    expected[z*nx+x].add(j)
        actual = []
        for j in range(nx*nz):
            n, off = unpack(b, table+8*j, "2I")
            check(off+n<=length, "out of bounds cell")
            ids = unpack(b, pool+2*off, str(n)+"H")
            check(len(ids)==len(expected[j]) and set(ids)==expected[j], "grid occupancy")
            actual.append(ids)
        check(sum(map(len, actual))==length, "pool length")
        for k in sorted(dirty.intersection(range(face, face+total))):
            x, _, z = [sum(p[i] for p in triangles[k])/3 for i in range(3)]
            row = cell(z, top, bottom, nz)*nx+cell(x, left, right, nx)
            subset = [triangles[t] for j in actual[row] for t in group[j]]
            hits = seams.y_hits(subset, x, z)
            check(hits and hits==seams.y_hits(triangles[face:face+total], x, z), "grid lookup at edited centroid")
            queries += 1
        start = boxes+count*28
    check(len(visited)==len(triangles) and links==u(b, 20), "missing grid coverage")
    check(a[start:]==b[start:] and b[start:start+4]==b"BVHC" and u(b, start+4)==2008120100 and
          len(b)==start+64+112*u(b, start+48), "BVHC tail")
    return dict(grid_cells=cells, grid_links=links, pool_ids=size, centroid_queries=queries)


def seams_vertices(d, j):
    fa, va, _ = sbc_offsets(d)
    base = next(base for _, _, _, f, n, base, _, _ in parts(d) if f<=j<f+n)
    return tuple(vec(d, va+16*(base+k)) for k in unpack(d, fa+32*j+12, "3H"))


def collision(a, b):
    fa, va, _ = sbc_offsets(a)
    before, indices = sbc_geometry(a)
    after, actual = sbc_geometry(b)
    welded(before, after)
    triangles, _ = seams.ground(b)
    check(indices==actual and len(before)==len(after), "SBC topology")
    changed = {j for j, (p, q) in enumerate(zip(before, after)) if p!=q}
    locks = protected(a)
    check(not changed.intersection(locks), "protected collision vertex moved")
    allowed = set()
    for j in changed:
        check(before[j][::2]==after[j][::2] and abs(before[j][1]-after[j][1])<=120.01, "unexpected SBC shift")
        allowed.update(range(va+16*j+4, va+16*j+8))
    for p, _, _, _, _, offset, size, role in parts(a):
        for k in range(offset, offset+size):
            if k in changed:
                check(role==0 and vec(a, p)[1]<after[k][1]<vec(a, p+16)[1], "part envelope")
    sides = defaultdict(list)
    dirty = set()
    for j, tri in enumerate(indices):
        if changed.intersection(tri):
            dirty.add(j)
            allowed.update(range(fa+32*j, fa+32*j+12))
            n = unit(normal(triangles[j]))
            check(n[1]>=.62 and dot(n, vec(a, fa+32*j))>.88 and math.dist(n, vec(b, fa+32*j))<2e-4, "SBC normal")
        for k in range(3):
            sides[tuple(sorted((tri[k], tri[(k+1)%3])))].append((j, k, tri[(k+2)%3]))
    edits = edges = 0
    boundaries, special, steep = set(), set(), set()
    for j in range(len(indices)):
        if vec(a, fa+32*j)[1]<.65:
            steep.add(j)
    check(steep.isdisjoint(dirty), "steep face changed")
    for pair, group in sides.items():
        for j, k, _ in group:
            pos = fa+32*j+24+k
            if len(group)!=2 or a[pos] not in (2, 4):
                check(a[pos]==b[pos], "unqualified edge tag")
                if a[pos]==0:
                    check(changed.isdisjoint(pair), "perimeter or ledge moved")
                    boundaries.add(pair)
                if a[pos]==1:
                    check(j not in dirty, "special face moved")
                    special.add(j)
                continue
            other = group[0] if group[1][0]==j else group[1]
            if j in dirty or other[2] in changed:
                allowed.add(pos)
            side = dot(vec(b, fa+32*j), sub(after[other[2]], triangles[j][k]))
            check(b[pos]==(4 if side>5 else 2), "edge orientation")
            edges += 1
            edits += a[pos]!=b[pos]
    grid = grids(a, b, triangles, dirty, allowed)
    return dict(vertices=len(changed), changed_faces=len(dirty), protected_vertices=len(locks), edge_edits=edits,
                fixed_type0_segments=len(boundaries), fixed_type1_faces=len(special), fixed_steep_faces=len(steep),
                checked_edges=edges, changed_bytes=allowed_bytes(a, b, allowed), **grid)


def visual(a, b, area, options=None, receipt=None):
    check(a[:5]==b"MOD\0\xe6" and len(a)==len(b), "static MOD header")
    sources, targets, addresses, groups = [], [], [], []
    changed, dirty, allowed = set(), set(), set()
    slots = layer_materials(a)
    for j in range(h(a, 8)):
        record = u(a, 52)+48*j
        data = u(a, 56)+u(a, record+16)+u(a, record+12)*a[record+10]
        first = len(targets)
        for k in range(h(a, record+2)):
            pos = data+k*a[record+10]
            addresses.append(pos)
            p, q = vec(a, pos), vec(b, pos)
            if p!=q:
                check(p[::2]==q[::2] and slots[first+k] in MATERIALS[area] and abs(p[1]-q[1])<120.01, "model movement")
                changed.add(first+k)
                allowed.update(range(pos+4, pos+8))
            sources.append(p)
            targets.append(q)
        groups.append(range(first, len(targets)))
    check(len(sources)==u(a, 12) and changed, "missing visual vertices")
    allowed.update(light_bytes.verify(a, b, options, receipt))
    welded(sources, targets)
    original_normals = defaultdict(list)
    edited_normals = defaultdict(list)
    tris = list(model_indices(a))
    moved = 0
    for tri in tris:
        n0, n1 = (normal([points[k] for k in tri]) for points in (sources, targets))
        if changed.intersection(tri):
            check(n1[1]>0 and dot(unit(n0), unit(n1))>.82, "visual fold")
            moved += 1
            dirty.update(tri)
        for k in tri:
            original_normals[k].append(n0)
            edited_normals[k].append(n1)
    for k in dirty:
        p = addresses[k]+12
        allowed.update(range(p, p+3))
        old, new = (unit([sum(col) for col in zip(*values[k])]) for values in (original_normals, edited_normals))
        n = [v/127 for v in unpack(a, p, "3b")]
        axis = cross(old, new)
        delta = cross(axis, n)
        correction = cross(axis, delta)
        expected = unit([v+t+u/(1+dot(old, new)) for v, t, u in zip(n, delta, correction)])
        packed = unpack(b, p, "3b")
        check(abs(math.hypot(*packed)-127)<1 and math.dist([s*127 for s in expected], packed)<1, "shading normal")
    updated = 0
    for part, ids in enumerate(groups):
        if dirty.isdisjoint(ids):
            continue
        box = u(a, 52)+48*h(a, 8)+4+144*part
        low, high = vec(b, box+32), vec(b, box+48)
        center, origin = vec(b, box+16), vec(b, box+112)
        axes = [vec(b, box+64+16*j) for j in range(3)]
        radius = unpack(b, box+28, "f")[0]
        check(a[u(a, 52)+part*48+10] in (28, 32), "unqualified vertex stride")
        for pos in (28, 36, 52, 128, 132, 136):
            old, new = (unpack(d, box+pos, "f")[0] for d in (a, b))
            allowed.update(range(box+pos, box+pos+4))
            check(new<=old if pos==36 else new>=old, "shrunk part bounds")
            updated += old!=new
        for j in ids:
            q = targets[j]
            check(all(x-.02<=y<=z+.02 for x, y, z in zip(low, q, high)), "part AABB")
            check(math.dist(q, center)<=radius+.02, "part sphere")
            check(all(abs(dot(sub(q, origin), axis))<=r+.02 for axis, r in zip(axes, vec(b, box+128))), "part OBB")
            check(vec(b, 80)[1]<=q[1]<=vec(b, 96)[1] and math.dist(q, vec(b, 64))<=unpack(b, 76, "f")[0]+.02, "MOD bounds")
    return dict(vertices=len(changed), changed_faces=moved, updated_bounds=updated, normals=len(dirty),
                changed_bytes=allowed_bytes(a, b, allowed))
