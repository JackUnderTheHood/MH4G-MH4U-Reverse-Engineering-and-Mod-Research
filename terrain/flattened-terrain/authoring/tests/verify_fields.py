"""Audit Field layout exports from the staged ZIP bytes and read-only ROM sources.

The checks deliberately avoid the C# solver, writer and editor drawing code.
They cover the release presets. On-device activation is a separate experiment.
"""
import argparse
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
from types import SimpleNamespace
import zipfile

import verify_overlap as overlap
from compare_fields import chart, partition
from field_bank import bank_quality
from field_gates import verify_gates
from field_routes import local_members, plane, section, validate_routes
from steppe_contacts import drift
from steppe_data import (AREAS, area_id, fetch, index, members, model_indices, parts, read_archives,
                         sbc_geometry, sbc_offsets, signature, unpack)
from steppe_mesh import grids, normal, unit
from verify_atlas import components, triangle
from verify_patch import check, dot, h, layout, seams, sha, sub, u, vec
from verify_regions import LAYERS, TITLES, mod_vertices

SBC = 0x51fc779f
MOD = 0x58a15856
EXTRA = {2: [], 3: ["-glass"], 4: [], 6: ["-leaf"],
         7: ["-s00_LODx_", "-s01_LODx_", "-nolight", "-light"],
         8: ["-a01"], 9: ["-s01_LODx_", "-s02_LODx_", "-nolight"]}


def read(p):
    return json.loads(p.read_bytes())


def check_arc(a, b, manifest, allow, can_grow):
    left, right = layout.archive_members(a), layout.archive_members(b)
    check(list(left) == list(right) and a[:12] == b[:12], "ARC identity or order")
    x = y = 12+80*len(left)
    changed, raw = {}, {}
    for (name, kind), desc in left.items():
        off, pos, size, flags = desc
        off2, new, count, flags2 = right[name, kind]
        short = name.split("\\")[-1]
        check(a[x:pos] == b[y:new] and flags >> 24 == flags2 >> 24 and
              a[off:off+68] == b[off2:off2+68], "ARC gap, flags or member ID")
        check(flags == flags2 or short in can_grow, "unapproved length change")
        x, y = pos+size, new+count
        if a[pos:x] == b[new:y]:
            check(flags == flags2, "unchanged member size")
            continue
        check((short, kind) in allow or (name, kind) in allow, "unexpected change "+name)
        before, after = layout.read_member(a, desc), layout.read_member(b, right[name, kind])
        check(before != after and len(after) == flags2 & 0xffffff, "unnecessary recompression or bad size")
        key = name+"."+format(kind, "08x")
        changed[key] = dict(member=key, original=sha(before), edited=sha(after), length=len(after))
        identifier = name if (name, kind) in allow else short
        check(identifier not in raw, "Ambiguous member name "+identifier)
        raw[identifier] = before, after
    check(a[x:] == b[y:] and manifest["unchangedCompressedMembers"] == len(left)-len(changed), "trailer or count")
    check(len(changed) == len(manifest["changed"]) and
          all(row == changed.get(row["member"]) for row in manifest["changed"]), "manifest member list")
    return raw, len(left)-len(changed)


def vertices(points, faces):
    return [tuple(points[k] for k in t) for t in faces]


def attribute(d, i):
    f, _, end = sbc_offsets(d)
    return d[end-32*(h(d, 18)-h(d, f+32*i+18))]


def mesh_check(a, b, key, bank, lip, *, level=False):
    v0, t0 = sbc_geometry(a)
    v1, t1 = sbc_geometry(b)
    f0, p0, g0 = sbc_offsets(a)
    f1, p1, g1 = sbc_offsets(b)
    added = bank and key in ("g00", "g00-shell", "cam")
    nv, nf = (165, 280) if added else (0, 0)
    check(a[:20] == b[:20] and a[32:72] == b[32:72] and u(b, 20) == u(a, 20)+nf and
          len(t1) == len(t0)+nf and len(v1) == len(v0)+nv, "SBC revision, bounds or counts")
    check(a[p0+16*len(v0):g0] == b[p1+16*len(v1):g1], "changed regional attribute table")
    tri1 = vertices(v1, t1)
    counts = grids(b, b, tri1, set(), set())
    side = defaultdict(list)
    for i, t in enumerate(t1):
        offset = f1+32*i
        check(dot(unit(normal(tri1[i])), vec(b, offset)) > .9999, "SBC normal")
        for k in range(3):
            side[tuple(sorted((t[k], t[(k+1)%3])))].append((i, k))
    markers = 0
    for refs in side.values():
        if len(refs) != 2:
            continue
        for (i, k), (j, m) in (refs, refs[::-1]):
            t = f1+32*i
            value = b[t+24+k]
            if value < 2:
                continue
            delta = dot(vec(b, t), sub(tri1[j][(m+2)%3], tri1[i][k]))
            check(value == (4 if delta > 5 else 2) or abs(delta-5) < .001, "edge side marker")
            markers += 1
    first = 72+72*h(a, 16)
    old, new = list(parts(a)), list(parts(b))
    cap, nlinks = [], 0
    for n, (one, two) in enumerate(zip(old, new)):
        addr, link, links, face, faces, start, count, role = one
        check(a[addr:addr+44] == b[addr:addr+44] and role == two[7], "part metadata")
        for pos, growth in ((1, nf), (3, nf), (5, nv)):
            check(two[pos] == one[pos]+(growth if n else 0) and two[pos+1] == one[pos+1]+(0 if n else growth),
                  "unexpected part layout")
        check(a[first+10*link:first+10*(link+links)] == b[first+10*two[1]:first+10*(two[1]+links)],
              "native link order or indices")
        for j in range(count):
            i, k = start+j, two[5]+j
            check(v0[i][::2] == v1[k][::2] and a[p0+16*i+12:p0+16*i+16] == b[p1+16*k+12:p1+16*k+16],
                  "SBC XZ or padding")
            if lip and key in ("w00", "w00-shell"):
                x, y, z = v0[i]
                if 2390 <= x <= 2800 and -890 <= z <= 360 and 5350 <= y <= 5450:
                    faces_here = [ii for ii, t in enumerate(t0) if i in t]
                    if all(h(a, f0+32*ii+18) == (22 if key == "w00" else 1) for ii in faces_here):
                        check(v1[k][1] == y-155, "east wall top")
                        cap.append(i)
            if role and i not in cap:
                check(v0[i] == v1[k], "changed supplementary part")
        lo, hi = vec(b, addr), vec(b, addr+16)
        for q in v1[two[5]:two[5]+two[6]]:
            check(all(x-.002 <= y <= z+.002 for x, y, z in zip(lo, q, hi)), "SBC part bounds")
        for j in range(faces):
            i, k = face+j, two[3]+j
            r, s = f0+32*i, f1+32*k
            check(a[r+12:r+24] == b[s+12:s+24] and a[r+27:r+32] == b[s+27:s+32], "native face metadata")
            for q in range(24, 27):
                check(a[r+q] == b[s+q] or {a[r+q], b[s+q]} == {2, 4}, "unexpected edge change")
            if key == "w00" and attribute(a, i) == 1:
                check(all(v0[before] == v1[after] for before, after in zip(t0[i], t1[k])), "moved climbing candidate")
            before, after = vec(a, r), vec(b, s)
            cosine = dot(before, after)
            if level:
                check(cosine > 0, "reversed level face")
            else:
                check(cosine > .64, "turned SBC face")
        for data, grid, total in ((a, g0, links), (b, g1, two[2])):
            nx, nz = unpack(data, grid+40, "HH")
            count_at = grid+46+nx*nz*8
            start_at = count_at+4+2*u(data, count_at)
            if data is a:
                old_box, end0 = start_at, start_at+28*total
            else:
                new_box, end1 = start_at, start_at+28*total
        check(a[g0:g0+46] == b[g1:g1+46] and old_box % 4 == new_box % 4, "grid header or alignment")
        if n or not added:
            check(a[g0:old_box] == b[g1:new_box], "unrelated cell table")
        for j in range(links):
            r, s = old_box+j*28, new_box+j*28
            check(a[r:r+4] == b[s:s+4] and a[r+8:r+20] == b[s+8:s+20] and a[r+24:r+28] == b[s+24:s+28],
                  "box XZ or ID")
            nlinks += 1
        g0, g1 = end0, end1
    check(a[g0:] == b[g1:], "BVHC identity")
    if lip and key in ("w00", "w00-shell"):
        check(len(cap) == (9 if key == "w00" else 7), "east lip count")
    extension = tri1[old[0][4]:old[0][4]+nf]
    if added:
        for j, tri in enumerate(extension):
            at = first+10*(old[0][2]+j)
            slot = h(b, f1+(old[0][4]+j)*32+18)
            check(unpack(b, at, "5H") == (old[0][4]+j, 65535, 65535, 65535, slot) and
                  slot in ((10, 11) if key == "g00" else (0,)), "new collision link")
            check(normal(tri)[1] > 0, "inverted bank")
    after = v1[:old[0][6]]+v1[old[0][6]+nv:]
    return dict(counts, tagged=markers, retainedLinks=nlinks, cap=len(cap), addedFaces=nf,
                changedVertices=sum(p != q for p, q in zip(v0, after))), v0, after, t0, extension



def apron_topology(a,b,t0,t1,v1):
    """Verify the two parent triangles by orientation, area and boundary."""
    check(len(t0)==10544 and len(v1)==13845,"Meadow input")
    first=6386
    seam,pivot=first,first+1
    parents=(4497,4501)
    check([t0[i] for i in parents]==[(6297,6296,6295),(6297,6295,6301)],"Soil parents")
    # Verify the unchanged strips without imposing an ordering on the splits.
    retained=[tuple(i+2*(i>=first) for i in t) for k,t in enumerate(t0) if k not in parents]
    check([t for t in t1 if not {seam,pivot}.intersection(t)]==retained,"Retained triangle order")
    patch=[t for t in t1 if {seam,pivot}.intersection(t)]
    check(len(patch)==6,"Meadow triangle count")
    def oriented(f):
        return min(f,f[1:]+f[:1],f[2:]+f[:2])
    x,y,z,w=6297,6296,6295,6301
    desired=[(x,y,pivot),(y,z,pivot),(z,seam,pivot),(seam,x,pivot),(x,seam,w),(seam,z,w)]
    check(sorted(map(oriented,patch))==sorted(map(oriented,desired)),"Meadow connectivity")
    def cross(t):
        return normal([v1[k] for k in t])
    check(abs(sum(cross(t)[1] for t in patch)-sum(cross(t0[k])[1] for k in parents))<.5,
          "Meadow projection coverage")
    check(all(unit(cross(t))[1]>.85 for t in patch),"Reversed soil triangle")
    start=u(b,56)
    def uv(k):
        return unpack(b,start+k*28+16,"ff")
    def weights(k):
        u0,v0,w0=[v1[i] for i in t0[4497]]
        p=v1[k]
        a0=cross(t0[4497])[1]
        return [normal(f)[1]/a0 for f in ((p,v0,w0),(u0,p,w0),(u0,v0,p))]
    for k in (seam,pivot):
        bary=weights(k)
        check(min(bary)>-.00001 and (k==pivot or abs(bary[1])<.00001),"Meadow diagonal")
        interpolated=[sum(f*uv(j)[axis] for f,j in zip(bary,t0[4497])) for axis in (0,1)]
        check(math.dist(interpolated,uv(k))<.00001,"UV interpolation")
        check(b[start+28*k+24:start+28*k+28]==bytes([127]*3+[255]),"Vertex colour")
        normalSum=tuple(sum(vals) for vals in zip(*(cross(t) for t in patch if k in t)))
        check(dot(unit(normalSum),unit(unpack(b,start+28*k+12,"bbb")))>.9999,"Apron normals")
    return patch


# Added strips stay inside specific existing material groups.
# Each row gives vertex, strip-index and non-degenerate triangle growth.
REFIT_GROUPS = {
    4: {32:(16,72,12),35:(20,132,22)},
    7: {35:(657,6720,1120)},
    8: {10:(2,14,4),12:(8,36,6),13:(10,66,11)}
}


def refit_topology(a,b,t0,t1,v1,n):
    groups=REFIT_GROUPS[n]
    native=[]
    kept={}
    added={}
    for group in range(h(a,8)):
        rec=u(a,52)+48*group
        size=h(a,rec+2)
        first=len(native)+len(added)
        end=first+size
        native.extend(v1[first:end])
        for k in range(first,end):
            kept[k]=len(kept)
        if group in groups:
            for k in range(end,end+groups[group][0]):
                added[k]=group
    check(len(v1)==len(kept)+len(added),"MOD native and extended ranges")
    # The contact split precedes both complete strips in 08.
    rebuilt=[]
    extras=[]
    counts={i:0 for i in groups}
    for t in t1:
        owners={added[k] for k in t if k in added}
        if owners:
            check(len(owners)==1,"Triangle joins distinct new groups")
            host,=owners
            counts[host]+=1
            extras.append(t)
            if n==8 and host==10:
                rebuilt.append(t)
            else:
                check(all(k in added for k in t),"New strip crosses a group boundary")
                check(math.hypot(*normal([v1[k] for k in t]))>.01,"Empty strip triangle")
                continue
        else:
            rebuilt.append(tuple(kept[k]+(2 if n==8 and kept[k]>=6386 else 0) for k in t))
    check(set(added)<={k for t in extras for k in t},"Orphan strip vertices")
    if n==8:
        apron_topology(a,b,t0,rebuilt,v1[:13845])
    else:
        check(rebuilt==t0,"Source MOD triangle order or winding changed")
    for group,(_,_,faces) in groups.items():
        check(counts[group]==faces+(2 if n==8 and group==10 else 0),"Material strip length")
    return native,extras


def moss_uv(a,b,r,s):
    """The feet and crown must meet original tiles at periodic seams."""
    x,y,z=vec(a,r)
    check(y>2140 and z<=-820,"Unexpected wall UV change")
    du,dv=(j-i for i,j in zip(unpack(a,r+16,"2f"),unpack(b,s+16,"2f")))
    if y>=2540:
        check(du==0 and abs(dv-2)<.00001,"Rock crown periodic boundary")
    else:
        check(abs(du)<.041 and -.14<dv<2.14,"Rock texture distortion")
    return a[r+15]==b[s+15] and a[r+24:r+28]==b[s+24:s+28]


def model_check(a, b, bank, *, level=False, shelf=False, stone=False, apron=False, refit=0):
    nv, ni, nf = ((482, 5160, 860) if level else (165, 1680, 280)) if bank else (0, 0, 0)
    if shelf:
        check(bank and level and not stone, 'Shelf check selection')
        nv, ni, nf = 696, 6912, 1152
    if apron:
        check(not bank and level and not stone and not shelf,"Apron selection")
        nv,ni,nf=2,14,4
    host=10 if apron else 4
    if refit:
        check(level and not bank and not shelf and (refit==8)==apron and (refit==4)==stone,"Refit selection")
        growth_map=REFIT_GROUPS[refit]
        nv,ni,nf=map(sum,zip(*growth_map.values()))
    else:
        growth_map={host:(nv,ni,nf)}
    tint_count = uv_count = 0
    v0 = [v for v, _ in mod_vertices(a)]
    v1 = [v for v, _ in mod_vertices(b)]
    t0, t1 = list(model_indices(a)), list(model_indices(b))
    check(a[:12] == b[:12] and a[28:60] == b[28:60] and len(v1) == len(v0)+nv == u(b, 12) and
          len(t1) == len(t0)+nf and u(b, 20) == u(a, 20)+nf and u(b, 16) == u(a, 16)+ni and u(b, 24) == u(a, 24)+28*nv and
          u(b, 60) == u(a, 60)+28*nv and len(b) == len(a)+28*nv+2*ni, "MOD header")
    check(a[u(a, 48):u(a, 52)] == b[u(b, 48):u(b, 52)], "MOD material table")
    first = sum(h(a, u(a, 52)+48*i+2) for i in range(host+1)) if bank or apron else len(v0)
    before = sum(t[0] < first for t in t0)
    if refit:
        after,extension=refit_topology(a,b,t0,t1,v1,refit)
    elif apron:
        extension=apron_topology(a,b,t0,t1,v1)
    else:
        extension = t1[before:before+nf]
        check(t1[:before] == t0[:before] and t1[before+nf:] == [tuple(i+nv for i in t) for t in t0[before:]],
              "MOD strip re-indexing")
        check({i for t in extension for i in t} == set(range(first, first+nv)), "MOD new vertex references")
    if not refit:after = v1[:first]+v1[first+nv:]
    total = changed_normals = 0
    for i in range(h(a, 8)):
        rec = u(a, 52)+48*i
        box = u(a, 52)+48*h(a, 8)+4+144*i
        growth,indices,_ = growth_map.get(i,(0,0,0))
        shift_total=sum(m[0] for k,m in growth_map.items() if k<i)
        shift_v=sum(m[0] for k,m in growth_map.items()
                    if k<i and u(a,u(a,52)+48*k+16)==u(a,rec+16))
        check(u(b,rec+16)==u(a,rec+16)+28*(shift_total-shift_v),"MOD buffer base")
        shift_i=sum(m[1] for k,m in growth_map.items() if k<i)
        count, stride = h(a, rec+2), a[rec+10]
        check(h(b, rec+2) == count+growth and u(b, rec+12) == u(a, rec+12)+shift_v and
              u(b, rec+24) == u(a, rec+24)+shift_i and
              u(b, rec+28) == u(a, rec+28)+indices, "MOD group counts")
        for start, end in ((0, 2), (4, 12), (20, 24), (32, 48)):
            check(a[rec+start:rec+end] == b[rec+start:rec+end], "MOD material, stride or stream")
        check(a[box:box+28] == b[box:box+28] and a[box+64:box+128] == b[box+64:box+128], "MOD box basis")
        for j in range(count+growth):
            r = u(a, 56)+u(a, rec+16)+(u(a, rec+12)+j)*stride
            s = u(b, 56)+u(b, rec+16)+(u(b, rec+12)+j)*stride
            q = vec(b, s)
            if j < count:
                attrs = a[r+15:r+stride] == b[s+15:s+stride]
                if not attrs and refit==8 and i in (12,28,57) and stride==28:
                    attrs=moss_uv(a,b,r,s)
                    uv_count+=1
                if not attrs and stone and stride in (28,32):
                    attrs = a[r+15:r+24]==b[s+15:s+24] and a[r+27:r+stride]==b[s+27:s+stride]
                    check(all(4<=x<=126 for x in b[s+24:s+27]), 'Rock colour range')
                    tint_count += 1
                check(a[r:r+4] == b[s:s+4] and a[r+8:r+12] == b[s+8:s+12] and attrs,
                      "MOD original XZ, normal W, UV or vertex attributes")
            if j >= count or a[r+12:r+15] != b[s+12:s+15]:
                check(abs(math.hypot(*unpack(b, s+12, "bbb"))-127) <= .9, "packed MOD normal")
                changed_normals += 1
            if j >= count:
                check(b[s+15] == 127 and b[s+27] == 255 and all(math.isfinite(n) for n in unpack(b, s+16, "2f")),
                      "new soil attributes")
            if j < count and vec(a, r) == q:
                continue
            total += 1
            for at in (80, box+32):
                check(all(lo-.01 <= x <= hi+.01 for lo, x, hi in zip(vec(b, at), q, vec(b, at+16))), "MOD AABB")
            for at in (64, 144, box+16):
                check(math.dist(q, vec(b, at)) <= unpack(b, at+12, "f")[0]+.01, "MOD sphere")
            for k in range(3):
                reach = abs(dot(sub(q, vec(b, box+112)), vec(b, box+64+16*k)))
                check(reach <= vec(b, box+128)[k]+.01, "MOD oriented bounds")
    worst = 1
    for tri, updated in zip(vertices(v0, t0), vertices(after, t0)):
        if tri == updated or math.hypot(*normal(tri)) <= .001:
            continue
        worst = min(worst, dot(unit(normal(tri)), unit(normal(updated))))
        if level:
            a0, a1 = normal(tri), normal(updated)
            check(math.hypot(*a1) > 1e-6 and dot(a0, a1) > 0,
                  "collapsed or reversed level MOD")
    if not level:
        check(worst > .6399, "folded MOD")
    if stone:
        check(tint_count>0,'No rock colour adjustment')
    if refit==8:check(uv_count==710,"Wall pass coverage")
    return (dict(changedVertices=total-nv, writtenNormals=changed_normals, minimumNormalDot=worst, addedFaces=nf, tinted=tint_count,
                 **({"retiled":uv_count} if refit else {})),
            v0, after, t0, vertices(v1, extension))


def weld(layers):
    grid = defaultdict(list)
    pairs = 0
    worst = 0
    for key, (_, before, after, _, _) in layers.items():
        for p, q in zip(before, after):
            x, y, z = (math.floor(v/4) for v in p)
            dy = q[1]-p[1]
            for i, j, k in itertools.product((x-1, x, x+1), (y-1, y, y+1), (z-1, z, z+1)):
                for v, dist in grid.get((i, j, k), ()):
                    if math.dist(v, p) <= 4:
                        worst = max(worst, abs(dy-dist))
                        pairs += 1
            grid[x, y, z].append((p, dy))
    check(worst <= .002, f"weld error {worst}")
    return dict(pairs=pairs, worstDelta=worst)


def contact(g, layers, key, band, limit):
    def choose(layer, fn):
        _, a, b, triangles, _ = layers[layer]
        ids = [t for j, t in enumerate(triangles) if triangle(a, t)[0] > .00001 and fn(j, [a[k] for k in t])]
        return SimpleNamespace(faces=vertices(a, ids)), vertices(b, ids)

    f, _, end = sbc_offsets(g)
    def interior(j, points):
        slot = h(g, f+32*j+18)
        return g[end-32*(h(g, 18)-slot)+9] != 32

    def near(j, points):
        return all(min(p[k] for p in points) < 10500 and max(p[k] for p in points) > -10500 for k in (0, 2))

    orig, edited = choose(key, near)
    result = drift(choose("g00", interior), edited, orig, band, limit)
    check(result["clipped_max_drift"] <= limit+.002, f"clipped drift {key} {result}")
    return result


def order_check(left, right, same=False):
    """Check upward-facing overlaps after writing native float positions.

    For two originally separate planes, the worst separation is at a vertex
    of their intersection polygon. Preserve contacts and existing crossings
    within a single floor layer. For camera comparisons check corner ordering.
    """
    def pair(layer):
        _, a, b, t, _ = layer
        return vertices(a, t), vertices(b, t)

    old, new = pair(left)
    rhs0, rhs1 = pair(right)
    near = index(rhs0)
    polygons = corners = crossings = fixed = 0
    worst = 0.
    for i, (p, q) in enumerate(zip(old, new)):
        moving = p != q
        if triangle(p, (0, 1, 2))[0] <= .0000005:
            continue
        da, db = overlap.plane(p), overlap.plane(q)
        for j in near(p):
            if same and j <= i:
                continue
            a, b = rhs0[j], rhs1[j]
            if (not moving and a == b) or triangle(a, (0, 1, 2))[0] <= .0000005:
                continue
            poly = overlap.common(a, p)
            if overlap.area(poly) < 1e-6:
                continue
            polygons += 1
            ma, mb = overlap.plane(a), overlap.plane(b)
            gaps = [(da(*pt)-ma(*pt), db(*pt)-mb(*pt)) for pt in poly]
            crossed = min(v for v, w in gaps) < -.001 and max(v for v, w in gaps) > .001
            crossings += int(crossed)
            for v, w in gaps:
                corners += 1
                if (same and crossed) or abs(v) < .002:
                    fixed += 1
                    worst = max(worst, abs(v-w))
                    check(abs(v-w) < .002, f"native contact drift at {i}/{j} from {v} to {w}")
                else:
                    check(v*w >= 0 and abs(w) >= min(abs(v)*.33, 120)-.002,
                          f"separation regressed at {i}/{j} from {v} to {w}")
    return dict(polygons=polygons, corners=corners, crossings=crossings,
                protectedCorners=fixed, maximumProtectedDrift=worst)


def bend_stats(g, a, b, faces, number, south_ids=None):
    f = sbc_offsets(g)[0]
    pairs = defaultdict(list)
    for j, tri in enumerate(faces):
        for k in range(3):
            if g[f+32*j+24+k] in (2, 4):
                pairs[tuple(sorted((tri[k], tri[(k+1)%3])))].append(j)

    def norms(points):
        return [unit(normal(t)) for t in vertices(points, faces)]

    def angle(normals, i, j):
        return math.degrees(math.acos(min(1, max(-1, dot(normals[i], normals[j])))))

    def summary(rows):
        length = sum(w for w, z in rows)
        return dict(mean=sum(w*z for w, z in rows)/length, rms=math.sqrt(sum(w*z*z for w, z in rows)/length),
                    sharpLength=sum(w for w, z in rows if z > 22))

    n0, n1 = norms(a), norms(b)
    groups = defaultdict(list)
    for (i, j), members in pairs.items():
        if len(members) != 2:
            continue
        p, q = members
        extent = math.dist(a[i][::2], a[j][::2])
        if extent == 0 or min(n0[p][1], n0[q][1]) <= 0:
            continue
        first, last = angle(n0, p, q), angle(n1, p, q)
        check(last-first <= (7.5 if number == 4 else 5)+.0001, "excessive hinge growth")
        check(first > 22 or last <= 22.0001, "new sharp hinge")
        groups["all"].append((extent, first, last))
        if number == 4 and p in south_ids and q in south_ids:
            groups["south"].append((extent, first, last))
    out = {}
    for name, rows in groups.items():
        old, new = (summary([(w, pair[k]) for w, *pair in rows]) for k in range(2))
        check(new["mean"] < old["mean"] and new["rms"] < old["rms"], "mean or RMS grade break")
        out[name] = dict(before=old, after=new, edges=len(rows), maximumIncrease=max(y-x for _, x, y in rows))
    return out


def south(g, a, b, faces):
    f = sbc_offsets(g)[0]
    sides = defaultdict(list)
    for j, t in enumerate(faces):
        for k in range(3):
            if g[f+32*j+24+k] in (2, 4):
                sides[tuple(sorted((t[k], t[(k+1)%3])))].append(j)
    near = defaultdict(set)
    for pair in sides.values():
        if len(pair) == 2:
            left, right = pair
            near[left].add(right)
            near[right].add(left)
    section = next(s for s in components(range(len(faces)), near) if 367 in s)
    check(len(section) == 241, "south floor identity")

    def stats(v):
        rows = [(i, *triangle(v, faces[i])) for i in sorted(section)]
        low = {i: size for i, size, angle in rows if angle <= 10 and size > 0}
        area = sum(size for _, size, _ in rows)
        largest = max(sum(low[k] for k in group) for group in components(low, near))
        return dict(area=area, faces=len(rows), meanDegrees=sum(s*a for _, s, a in rows)/area,
                    pct10=sum(low.values())*100/area, largest10=largest)

    old, new = stats(a), stats(b)
    check(new["pct10"] > 47 and new["largest10"] > old["largest10"]*5, "south grading regressed")
    return dict(before=old, after=new), section


def entrance_rings(before, after, x, y, z):
    # Sample the top of each original landing neighbourhood. Two Area 09
    # markers are far above the floor. Use the original support as the
    # vertical reference, so these records are sampled as well.
    def local(tris):
        return [t for t in tris if min(p[0] for p in t) < x+221 and max(p[0] for p in t) > x-221
                and min(p[2] for p in t) < z+221 and max(p[2] for p in t) > z-221]

    def support(tris, px, pz):
        return max((q for tri in tris for q in [plane(tri, px, pz)] if q is not None and abs(q-y) <= 850),
                   default=None)

    meshes = [local(before), local(after)]
    rings = []
    for radius in (35, 74, 145, 220):
        moves = []
        for j in range(32):
            a = j*math.pi/16
            xx, zz = x+radius*math.cos(a), z+radius*math.sin(a)
            b, c = [support(mesh, xx, zz) for mesh in meshes]
            if b is None:
                continue
            check(c is not None, "lost support near an arrival")
            moves.append(abs(c-b))
        check(moves and max(moves) < radius*.55, "excess local shift near an arrival")
        rings.append(dict(radius=radius, retainedSamples=len(moves), largestTopShift=max(moves)))
    return rings


def landing_report(sis, layer, records):
    _, a, b, t, bank = layer
    initial, final = vertices(a, t), vertices(b, t)+bank
    exits, entry = seams.read_info(sis)
    check(len(entry) == len(records), "entrance count")
    rows = []
    for peer, tag, (x, y, z) in entry:
        def levels(tris):
            return sorted(r for face in tris for r in [plane(face, x, z)] if r is not None)
        before, after = levels(initial), levels(final)
        # An additional surface underneath a native arrival is harmless only if
        # the original landing remains the closest support at the original Y.
        old = min(before, key=lambda n: abs(n-y))
        new = min(after, key=lambda n: abs(n-y))
        row = next(k for k in records if (k["from"], k["tag"]) == (peer, tag))
        check(old == new and all(val in after for val in before) and
              abs(old-row["oldY"]) < .005 and abs(new-row["newY"]) < .005, "landing support")
        rows.append(dict(peer=peer, xyz=[x, y, z], original=before, output=after,
                         rings=entrance_rings(initial, final, x, old, z)))
    return dict(arrivals=rows, exitRecords=len(exits))


def displacement(g, a, b, faces, stats):
    # The difference in height is linear on each native face. Clip both
    # signs in the triangle's own plane. Distinct stacked sheets remain distinct.
    active, _ = partition(g, a, faces, sbc_offsets(g)[0])
    points = {i for j in active for i in faces[j]}
    delta = [q[1]-p[1] for p, q in zip(a, b)]
    peak = max(abs(delta[i]) for i in points)
    counts = {k: sum(abs(delta[i]) >= k for i in points) for k in (10, 100)}
    check(counts[10] == stats["OverTen"] and counts[100] == stats["OverHundred"]
          and abs(peak-stats["Peak"]) < .005, "height readout")
    coverage = {k: 0.0 for k in (1, 5, 10, 20, 50, 100, 200)}
    volume, total, changed = 0., 0., 0.
    for j in sorted(active):
        tri = [(a[k][0], delta[k], a[k][2]) for k in faces[j]]
        # Two Area 09 faces point down. Keep them for geometry checks,
        # but use the upward support footprint for both area and integral.
        size = triangle(a, faces[j])[0]
        total += size
        if not any(p[1] for p in tri) or not size:
            continue
        changed += size
        for sign in (-1, 1):
            for k in coverage:
                if max(p[1]*sign for p in tri) > k:
                    coverage[k] += overlap.area([p[::2] for p in section(tri, k*sign, sign)])
            region = section(tri, 0, sign)
            for i in range(1, len(region)-1):
                cell = [region[0], region[i], region[i+1]]
                volume += overlap.area([p[::2] for p in cell])*sum(sign*p[1] for p in cell)/3
    check(abs(total-stats["Area"]) < .01 and abs(changed-stats["ChangedArea"]) < .01,
          "native interior footprint")
    return dict(pctAbove={k: 100*v/total for k, v in coverage.items()}, peakAbsoluteShift=peak,
                verticesAtLeast=counts, averageAbsoluteShift=volume/total, meanOnTouchedFaces=volume/changed,
                touchedFacePercent=100*changed/total)


def inspect_area(i, route, raw, original, anchor, info, current):
    base = area_id(i)+"d"
    meshes, data = {}, {}
    for key in LAYERS:
        a, b = raw[base+"-a-"+key]
        meshes[key] = mesh_check(a, b, key, route, route)
        data[key] = b
    for suffix in [""]+EXTRA[i]:
        name = base+suffix
        a, b = raw[name]
        meshes[name] = model_check(a, b, route and not suffix)
        data[name] = b
    g = fetch(original, i, "g00")
    _, a, b, t, extra = meshes["g00"]
    before = chart(g, a, t, sbc_offsets(g)[0])
    after = chart(g, b, t, sbc_offsets(g)[0])
    stats = info["nativeFloorBeforeExtension"]
    check(after["pct10"] > before["pct10"] and abs(after["pct10"]-stats["After"]) < .001 and
          abs(before["pct10"]-stats["Before"]) < .001, "low slope footprint")
    result = dict(before=before, after=after, layers={k: m[0] for k, m in meshes.items()},
                  nativeDisplacement=displacement(g, a, b, t, stats),
                  contacts=dict(visual=contact(g, meshes, base, 45, 9.5), shell=contact(g, meshes, "g00-shell", 150, 59)),
                  seams=weld(meshes), gates=landing_report(original[base+"-info"], meshes["g00"], info["landings"]))
    result["overlaps"] = {layer: order_check(meshes[layer], meshes[layer], True)
                          for layer in ("g00", "g00-shell")}
    result["cameraOrder"] = {layer: order_check(meshes[layer], meshes["cam"])
                             for layer in ("g00", "g00-shell", base)}
    south_ids = None
    if i == 4:
        result["south"], south_ids = south(g, a, b, t)
        section = stats["South"]
        for time in ("before", "after"):
            independent = result["south"][time]
            check(abs(independent["pct10"]-section[time.capitalize()]) < .001 and
                  abs(independent["largest10"]-section["Connected"+time.capitalize()]) < 1, "south floor readout")
    result["bends"] = bend_stats(g, a, b, t, i, south_ids)
    if i in (4, 7):
        result["entranceStrips"] = verify_gates(i, meshes, original[base+"-info"], fetch(original, i, "w00"))
    if route:
        check(len(extra) == 280 and extra == meshes[base][4] == meshes["g00-shell"][4] == meshes["cam"][4],
              "different surfaces on approach")
        result["approach"] = validate_routes(data, local_members(anchor), extra)
        result["bank"] = bank_quality(data, local_members(anchor), extra, current)
    return result


def verify(root, editor=None):
    release = read(root/"packs.json")
    levels = release["version"]=="0.6.0.0"
    check(levels or release["version"] in ("0.5.0.0", "0.5.1.0"), "assembly version")
    if levels:
        import level_release
        from level_items import read_items, byte_check, IPS
    revision = release["version"].rsplit(".", 1)[0]
    if editor is not None:
        check(sha(editor.read_bytes()) == release["editorSha256"], "editor hash")
    release_packs = {rec["pack"]: rec["sha256"] for rec in release["packs"]}
    check(len(release_packs) == len(release["packs"]) == (8 if levels else 10), "release pack count")
    inputs = {reg: read_archives(reg) for reg in TITLES}
    source = {reg: members(files) for reg, files in inputs.items()}
    anchor = {area_id(i): signature(source["JPN"], i) for i in AREAS}
    for reg in TITLES:
        check(anchor == {area_id(i): signature(source[reg], i) for i in AREAS}, "stock profile mismatch")
    same = {}
    shared = {}
    seen = {}
    outputs = []
    report = dict(evidence="Offline only. ARC, MOD and SBC checks start from exported ZIP bytes.",
                  stages=seen, packages=outputs, editorSha256=release["editorSha256"],
                  editorChecked=editor is not None, packsSha256=sha((root/"packs.json").read_bytes()))
    sets = [("All-Approach", AREAS), ("04-07-Approach", (4, 7)), ("04-Grade", (4,)),
            ("07-Approach", (7,)), ("07-Grade", (7,))]
    if levels:
        sets = [("All-Level", AREAS), ("04-07-Level",(4,7)), ("04-Level",(4,)), ("07-Level",(7,))]
        item_data = {reg:read_items(archives["m01"]) for reg,archives in inputs.items()}
        check(all(items==item_data["JPN"] for items in item_data.values()), "Regional item tables")
        report["itemLists"]=item_data["JPN"][1]
        report["itemSets"]={k:sha(d) for k,d in item_data["JPN"][0].items()}
        report["gauge"]="Offline clearance radius 74, height 220. Item stand distance at most 200 horizontally and 125 vertically. IPS limits are checked separately. Actor dimensions are unknown."
    sites, references = {}, {}
    for label, numbers in sets:
        ids = [area_id(i) for i in numbers]
        route = label.endswith("Approach")
        allow = {(key+"d-a-"+layer, SBC) for key in ids for layer in LAYERS}
        grow = {"m01a07d"+suffix for suffix in ("", "-a-g00", "-a-cam", "-a-g00-shell")} if route or levels and 7 in numbers else set()
        if levels:
            mask = int(4 in numbers)+2*int(7 in numbers)
            allow.update((area_id(n)+"d-info",0x065375d5) for n in numbers if n in (4,7))
            allow.add(("m01d",IPS))
            if numbers==AREAS:
                allow.add(("m01d_tuto",IPS))
        for platform in ("Azahar", "Luma3DS"):
            stem = "Fields-"+label+"-"+platform
            path = root/(stem+"-all")
            print("Reading", path.name, flush=True)
            check(release_packs.pop(path.name, None) == sha((path/"fields.json").read_bytes()), "release manifest")
            check(len(list(path.glob("*.zip"))) == len(TITLES), "unexpected sibling ZIP")
            batch = read(path/"fields.json")
            proj = (path/"Steppe.mhfield").read_bytes()
            plan = json.loads(proj)
            payload = json.dumps(plan["Areas"], separators=(",", ":"))
            if levels:
                check(plan["LevelMask"]==batch["levelMask"]==mask and batch["revision"]==revision, "Recipe mask")
                payload=str(mask)+"\n"+payload
            check(plan["Format"] == "MH4T/field/1" and plan["Revision"] == revision and
                  sha(("MH4T/field/1\n"+revision+"\n"+payload).encode()) == plan["Checksum"] and
                  batch["projectSha256"] == sha(proj) and batch["stage"] == "m01" and batch["target"] == platform,
                  "portable plan")
            selection = sorted([p for p in plan["Areas"] if p["Include"]], key=lambda v: v["Area"])
            check(selection == batch["selection"] and [p["Area"] for p in selection] == ids and
                  len(plan["Areas"]) == 7 and all(p["Geometry"] == anchor[p["Area"]] and p["Strength"] == 100 and
                  not p["Marks"] and p["Route"] == ((route or levels) and p["Area"] == "m01a07") for p in selection), "selection")
            check(sorted(r["region"] for r in batch["regions"]) == sorted(TITLES), "missing region")
            for row in batch["regions"]:
                region = row["region"]
                title, version, code = TITLES[region]
                base = region+"-"+stem
                folder = path/base
                document = (folder/"manifest.json").read_bytes()
                info = json.loads(document)
                arcfile = path/(base+".zip")
                check(row["archive"] == arcfile.name and row["manifest"] == base+"/manifest.json" and
                      row["title"] == title and row["version"] == version and sha(arcfile.read_bytes()) == row["sha256"]
                      and sha(document) == row["manifestSha256"], "regional package hash")
                check(info["stage"] == "m01" and info["target"] == platform and info["titleId"] == title and
                      info["update"] == version and info["updateCodeSha256"] == code, "regional fingerprint")
                check([rec["area"] for rec in info["areas"]] == ids, "areas")
                prefix = ("load/mods/" if platform == "Azahar" else "luma/titles/")+title+"/romfs/"
                prefix += "data/" if region == "JPN" else "loc/data/"
                keys = ["m01"]+ids
                expected = [prefix+k+".arc" for k in keys]
                check([rec["path"] for rec in info["files"]] == expected, "stage paths")
                raw, untouched = {}, 0
                with zipfile.ZipFile(arcfile) as z:
                    check(z.namelist() == expected, "ZIP contents")
                    for key, record in zip(keys, info["files"]):
                        data = z.read(record["path"])
                        original = inputs[region][key]
                        check(data == (folder/record["path"]).read_bytes() and record["sourceSha256"] == sha(original)
                              and record["patchSha256"] == sha(data), "source or payload")
                        permitted = allow if key == "m01" else {(key+"d"+k, MOD) for k in [""]+EXTRA[int(key[-2:])]}
                        if levels and key=="m01a07":
                            permitted = {(key+"d"+suffix, MOD) for suffix in ("","-light","-nolight")}
                        result, num = check_arc(original, data, record, permitted, grow)
                        check(len(result) == len(permitted), "missing coordinated layer")
                        raw.update(result)
                        untouched += num
                        if key == "m01":
                            if levels:
                                positions=byte_check(item_data[region],data,info["areas"])
                                for site,coords in positions.items():
                                    check(sites.setdefault(site,coords)==coords, "Item coordinate drift")
                            check(sha(data) == row["mainSha256"], "common package")
                            check(shared.setdefault((label, region), sha(data)) == sha(data), "target platform drift")
                output = source[region].copy()
                output.update({k: b for k, (a, b) in raw.items()})
                for i, rec in zip(numbers, info["areas"]):
                    name = area_id(i)
                    bank = route and i == 7
                    tag = name+("-Level" if levels and i in (4,7) else "-Approach" if bank else "-Grade")
                    check(rec["geometrySha256"] == anchor[name] and rec["strength"] == 100 and rec["marks"] == 0 and
                          bool(rec["approach"]) == bank and rec["residual"] < .001, "manifest area")
                    identity = {k: sha(v[1]) for k, v in raw.items() if k.startswith(name)}
                    check(same.setdefault((region, tag), identity) == identity, "selection-dependent area drift")
                    geom = signature(output, i)
                    streams = ["","-nolight","-light"] if levels and i==7 else [""]+EXTRA[i]
                    companions = {k: sha(d[u(d, 56):]) for k in streams for d in [output[name+"d"+k]]}
                    if levels:
                        check(references.setdefault(name,rec)==rec, "Different regional manifest data")
                        if tag not in seen or platform=="Azahar" and label=="All-Level":
                            status=level_release.inspect(i,raw,source[region],output,inputs[region][name],rec,positions,tag not in seen)
                            if tag not in seen:
                                check(region=="JPN","Lead region")
                                status.update(geometry=geom,vertexIndexStreams=companions)
                                seen[tag]=status
                                print(tag, "PASS", flush=True)
                        check(geom==seen[tag]["geometry"] and companions==seen[tag]["vertexIndexStreams"],
                              "Region geometry drift")
                        continue
                    if tag not in seen:
                        check(region == "JPN", "test the lead profile first")
                        seen[tag] = inspect_area(i, bank, raw, source[region], inputs[region][name], rec,
                                                 revision == "0.5.1")
                        seen[tag].update(geometry=geom, vertexIndexStreams=companions)
                        print(tag, "PASS", flush=True)
                    else:
                        check(geom == seen[tag]["geometry"] and companions == seen[tag]["vertexIndexStreams"], "region geometry drift")
                        if region == "USA" and platform == "Azahar" and label in ("All-Approach", "07-Grade"):
                            for suffix in [""]+EXTRA[i]:
                                model_check(*raw[name+"d"+suffix], bank and not suffix)
                            for layer in LAYERS:
                                mesh_check(*raw[name+"d-a-"+layer], layer, bank, bank)
                        check(landing_report_brief(rec, seen[tag]), "manifest landing claim")
                outputs.append(dict(name=arcfile.name, sha256=row["sha256"], stockUnchangedMembers=untouched,
                                    arcCount=len(expected), shared=row["mainSha256"]))
        check(shared[label, "USA"] == shared[label, "EUR"] != shared[label, "JPN"], "regional shared bytes")
    check(not release_packs and len(outputs)==len(sets)*2*len(TITLES) and len(seen)==(7 if levels else 8),
          "Coverage")
    if levels:
        report["sitesChecked"]=len(sites)
        report["heightsAdjusted"]=sum(p!=q for p,q,_ in sites.values())
        check(report["sitesChecked"]==113 and report["heightsAdjusted"]==105,"Selection item counts")
    return report


def landing_report_brief(rec, stage):
    rows = rec["landings"]
    arrivals = stage["gates"]["arrivals"]
    return len(rows) == len(arrivals) and all(
        row["from"] == pt["peer"] and row["oldY"] == row["newY"] and
        min(abs(v-row["oldY"]) for v in pt["original"]) < .005 for row, pt in zip(rows, arrivals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--editor", type=Path, help="Match the staging assembly against packs.json")
    args = parser.parse_args()
    audit = verify(args.root, args.editor)
    args.report.write_text(json.dumps(audit, indent=2, sort_keys=True, allow_nan=False)+"\n", encoding="utf-8")
    print("PASS", len(audit["packages"]), "ZIP files,", len(audit["stages"]), "layouts")
