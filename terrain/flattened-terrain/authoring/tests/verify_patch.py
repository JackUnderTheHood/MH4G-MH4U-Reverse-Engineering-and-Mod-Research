"""Independent, read-only check of locally staged sample patches. Run with python -B."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zipfile
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "local" / "baseline"
sys.path[:0] = [str(REF / x) for x in ("terrain", "tools", "regional/mh4u")]
import seams
import layout
import light_bytes
import romfs

def check(condition, name):
    if not condition:
        raise ValueError(name)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def u(d, i):
    return struct.unpack_from("<I", d, i)[0]

def h(d, i):
    return struct.unpack_from("<H", d, i)[0]

def vec(d, i):
    return struct.unpack_from("<3f", d, i)

def sub(a, b):
    return [x-y for x, y in zip(a, b)]

def dot(a, b):
    return sum(x*y for x, y in zip(a, b))

def ranges_changed(a, b, allowed):
    check(len(a) == len(b), "member resized")
    changed = {i for i, (x, y) in enumerate(zip(a, b)) if x != y}
    check(changed and changed <= allowed, f"unexpected bytes {sorted(changed - allowed)[:20]}")
    return len(changed)

def model(a, b, options=None, receipt=None):
    check(a[:5] == b"MOD\0\xe6" and h(a, 8) == 64, "static model")
    allowed, changed, points, triangles = set(), [], [], []
    for part in range(h(b, 8)):
        rec = u(b, 52) + part*48
        base, offset = u(b, rec+12), u(b, rec+16)
        stride, size = b[rec+10], h(b, rec+2)
        local = []
        for i in range(size):
            address = u(b, 56) + offset + (base+i)*stride
            p, q = vec(a, address), vec(b, address)
            check(p[0::2] == q[0::2], "horizontal movement")
            if p != q:
                changed.append((part, i))
            local.append(q)
            points.append(q)
            allowed.update(range(address+4, address+8))
            allowed.update(range(address+12, address+15))
            if a[address+12:address+15] != b[address+12:address+15]:
                normal = struct.unpack_from("<3b", b, address+12)
                check(abs(math.hypot(*normal)-127) < 1, "packed normal")
        index = struct.unpack_from("<%dH" % u(b, rec+28), b, u(b, 60)+2*u(b, rec+24))
        for k in range(len(index)-2):
            t = index[k:k+3]
            if len(set(t)) < 3:
                continue
            check(min(t) >= base and max(t) < base+size, "strip index")
            triangles.append([local[j-base] for j in (t if not k%2 else t[::-1])])
        box = u(b, 52) + 48*h(b, 8) + 4 + part*144
        low, high = vec(b, box+32), vec(b, box+48)
        center, origin = vec(b, box+16), vec(b, box+112)
        radius, = struct.unpack_from("<f", b, box+28)
        axes = [vec(b, box+64+j*16) for j in range(3)]
        for q in local:
            check(all(x-0.01 <= y <= z+0.01 for x, y, z in zip(low, q, high)), "part AABB")
            check(math.dist(q, center) <= radius+0.01, "part sphere")
            check(all(abs(dot(sub(q, origin), axis)) <= r+0.01 for axis, r in zip(axes, vec(b, box+128))), "part OBB")
    allowed.update(light_bytes.verify(a, b, options, receipt))
    check(len(points) == u(b, 12) and len(triangles) == 7610, "model coverage")
    check(len(changed)>0, "visual vertex count")
    return dict(vertices=len(changed), parts=sorted(set(i for i, _ in changed)), changed_bytes=ranges_changed(a,b,allowed)), triangles

def sbc(a, b):
    triangles, _ = seams.ground(b)
    n = len(triangles)
    check(n == u(b, 20) and h(b, 16) == 1, "ground link format")
    f = 144+10*n
    v = f+32*n
    g = v+16*u(b,28)+32*h(b,18)
    check(b[g:g+4] == b"grco" and b[g+40:g+46] == bytes.fromhex("420042000101"), "grid format")
    start = g+46
    pool = start+66*66*8+4
    count = u(b,pool-4)
    bounds = pool+2*count
    check(b[bounds+28*n:][:4] == b"BVHC", "BVHC location")
    check(a[g:bounds] == b[g:bounds], "original XZ index")
    allowed, edges, expected = set(), defaultdict(list), defaultdict(set)
    changed = 0
    for i in range(u(b,28)):
        addr = v+16*i
        allowed.update(range(addr+4,addr+8))
        changed += vec(a,addr) != vec(b,addr)
    def cell(x):
        return max(0,min(65,int((x+10000)*66/20000)))
    for j, t in enumerate(triangles):
        rec = f+32*j
        box = bounds+28*j
        allowed.update(range(rec,rec+12))
        for o in (box+4,box+20):
            allowed.update(range(o,o+4))
        check(u(b,box+12)==j, "box id")
        lo, hi = vec(b,box), vec(b,box+16)
        for k in range(3):
            for distance in (min(q[k] for q in t)-lo[k],hi[k]-max(q[k] for q in t)):
                check(min(abs(distance-1),abs(distance-2)) < .002, "padded interval")
        for z in range(cell(lo[2]),cell(hi[2])+1):
            for x in range(cell(lo[0]),cell(hi[0])+1):
                expected[z*66+x].add(j)
        ids = struct.unpack_from("<3H", b, rec+12)
        for k in range(3):
            edges[tuple(sorted((ids[k],ids[(k+1)%3])))].append((j,k))
    edge_count = edge_edits = 0
    for sides in edges.values():
        for j,k in sides:
            tag = f+32*j+24+k
            if not a[tag]:
                check(not b[tag], "protected edge")
                continue
            check(len(sides)==2, "edge domain")
            allowed.add(tag)
            other,slot = next(s for s in sides if s!=(j,k))
            side = dot(vec(b,f+32*j),sub(triangles[other][(slot+2)%3],triangles[j][k]))
            check(b[tag] == (4 if side>5 else 2), "edge marker")
            edge_count += 1
            edge_edits += a[tag]!=b[tag]
    table = {}
    for j in range(66*66):
        size, offset = struct.unpack_from("<II", b, start+8*j)
        ids = struct.unpack_from("<%dH"%size,b,pool+2*offset)
        check(len(ids)==len(expected[j]) and set(ids)==expected[j], "index coverage")
        table[j] = [triangles[k] for k in ids]
    # Compare vertical samples obtained by cell lookup and a full mesh search.
    for x in range(179,980,40):
        for z in range(-1395,-594,40):
            projected = seams.y_hits(table[cell(z)*66+cell(x)],x,z)
            check(projected == seams.y_hits(triangles,x,z),"grid query")
    return dict(vertices=changed, faces=n, grid_cells=len(table), pool=count, vertical_queries=441,
                directed_edges=edge_count, edge_edits=edge_edits, changed_bytes=ranges_changed(a,b,allowed)),triangles

def run(folder, sample=True):
    manifest = json.loads((folder/"manifest.json").read_text("utf8"))
    region = manifest["game"].split()[-1].lower()
    project = json.loads((folder/"edit.terrain").read_bytes())
    check((project.get("Lighting") is not None) == (project["Schema"] == 3), "project lighting version")
    romfs.TARGETS["jpn"] = ("0011d700","00000004","")
    source = romfs.Game(romfs.DEFAULT,region)
    stats = {}
    anchor = (579.2003173828125,-994.5006103515625)
    with zipfile.ZipFile(str(folder)+".zip") as z:
        check(z.namelist() == [e["path"] for e in manifest["files"]] and len(z.namelist()) == 2,"ZIP paths")
        for file in manifest["files"]:
            key = file["path"].split("/romfs/")[-1]
            check(key not in source.update.entries,"update stage override")
            a,b = source.base.get(key),z.read(file["path"])
            check(sha(a)==file["sourceSha256"] and sha(b)==file["patchSha256"] and b==(folder/file["path"]).read_bytes(),"ARC source and output")
            old, new = layout.archive_members(a),layout.archive_members(b)
            check(list(old)==list(new) and a[:12]==b[:12], "ARC order")
            check(layout.replace_members(a,{})==a,"baseline writer")
            different = []
            x = y = 12+80*len(old)
            for (name,kind),entry in old.items():
                desc = new[name,kind]
                ia,start,size,flags = entry
                ib,at,length,now = desc
                check(a[x:start]==b[y:at] and flags==now and a[ia:ia+68]==b[ib:ib+68],"gap, identity, flags")
                x,y=start+size,at+length
                raw = layout.read_member(a,entry)
                out = layout.read_member(b,desc)
                if raw == out:
                    check(a[start:x]==b[at:y],"untouched payload")
                    continue
                short = name.split("\\")[-1]
                check(short in {"m01a01d","m01a01d-a-g00","m01a01d-a-g00-shell"},"unexpected replacement")
                if kind == 0x58a15856:
                    measurement, tri = model(raw, out, project.get("Lighting"), manifest.get("lighting"))
                else:
                    measurement, tri = sbc(raw, out)
                hits = seams.y_hits(tri,*anchor)
                if sample:
                    check(any(abs(y+175.7701)<.01 for y in hits),"anchor lift")
                stats[short] = dict(measurement,anchor_y=hits)
                different.append(short)
            check(a[x:]==b[y:] and len(old)-len(different)==file["unchangedCompressedMembers"],"ARC trailer and count")
    check(len(stats)==2+(manifest["checks"]["ModifiedShell"]>0),"expected member count")
    if sample:
        check(len(stats)==3 and stats["m01a01d"]["vertices"]==23,"sample member count")
    return dict(title=manifest["titleId"],target=manifest["target"],members=stats)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="Local test directory containing candidate folders")
    args=parser.parse_args()
    results=[run(f.parent) for f in sorted(args.root.glob("*/manifest.json"))]
    check(results,"no patches found")
    print(json.dumps(results,indent=2))
