"""Read-only stage and seam survey. No game code runs and no assets are exported."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "regional/mh4u")]
import layout
from romfs import DEFAULT, Game

HERE = Path(__file__).resolve().parent
import os
DEFAULT_JP = Path(os.environ.get("MH4T_ROMFS_ROOT", "__missing_private_romfs_root__"))
SIS = 0x065375D5
SBC = 0x51FC779F


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_info(data):
    """SIS v6. Preserve multiple routes and unusual link bytes without remapping."""
    require(data[:8] == b"SIS\0\x06\0\0\0", "SIS signature")
    pos = 24
    blocks = []
    for stride in (28, 28, 20, 24):
        count, = struct.unpack_from("<I", data, pos)
        pos += 4
        end = pos + count * stride
        require(end <= len(data), "SIS block size")
        rows = []
        for start in range(pos, end, stride):
            x, y, z, tag, peer = struct.unpack_from("<3fBB", data, start+4)
            require(all(map(math.isfinite, [x, y, z])), "SIS coordinates")
            rows.append((peer, tag, (x, y, z)))
        blocks.append(rows)
        pos = end
    require(pos == len(data), "unaccounted SIS tail")
    return blocks[1], blocks[2]


def ground(data):
    """Decode the base g00 triangle stream. Exclude dynamic layers and the spatial index."""
    require(data[:4] == b"SBC\xff" and len(data) >= 144, "SBC signature")
    parts, _, nlinks, nfaces, nverts = struct.unpack_from("<HHIII", data, 16)
    faces_at = 72 + parts * 72 + nlinks * 10
    verts_at = faces_at + nfaces * 32
    require(parts and nfaces and nverts and verts_at + 16*nverts <= len(data), "SBC bounds")
    verts = [struct.unpack_from("<3f", data, verts_at+16*i) for i in range(nverts)]
    require(all(math.isfinite(x) for v in verts for x in v), "SBC position")
    triangles = []
    digest = hashlib.sha256()
    digest.update(data[verts_at:verts_at+16*nverts])
    for part in range(parts):
        start, count, base, nv = struct.unpack_from("<IIII", data, 72+part*72+52)
        require(start == len(triangles) and start+count <= nfaces and base+nv <= nverts,
                "SBC part layout")
        for face in range(start, start+count):
            nx, ny, nz, ai, bi, ci = struct.unpack_from("<3f3H", data, faces_at+face*32)
            require(max(ai, bi, ci) < nv, "SBC part-local index")
            indices = (ai+base, bi+base, ci+base)
            a, b, c = (verts[i] for i in indices)
            ux, uy, uz = (b[i]-a[i] for i in range(3))
            vx, vy, vz = (c[i]-a[i] for i in range(3))
            normal = (uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx)
            length = math.hypot(*normal)
            product = sum(m*n for m, n in zip(normal, (nx, ny, nz)))
            require(length > 0 and abs(product/length - 1) < 0.0001, "SBC face normal")
            digest.update(struct.pack("<3I", *indices))
            triangles.append((a, b, c))
    require(len(triangles) == nfaces, "SBC incomplete faces")
    return triangles, digest.hexdigest()


def y_hits(mesh, x, z):
    """Intersect an upright line with upward-facing base triangles only."""
    result = set()
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in mesh:
        det = (bx-ax)*(cz-az) - (cx-ax)*(bz-az)
        if det >= -1e-7:
            continue
        u = ((x-ax)*(cz-az)-(z-az)*(cx-ax))/det
        v = ((bx-ax)*(z-az)-(x-ax)*(bz-az))/det
        if min(u, v, 1-u-v) >= -1e-6:
            result.add(round(ay + u*(by-ay) + v*(cy-ay), 3))
    return sorted(result)


def read_archive(region, name, args, game):
    if region == "jpn":
        for title in ("0004000E0011D700", "000400000011D700"):
            path = args.jpn / title / "data" / name
            if path.is_file():
                return path.read_bytes()
    else:
        for layer in (game.update, game.base):
            for key in ("loc/data/"+name, "data/"+name):
                if key in layer.entries:
                    return layer.get(key)
    raise FileNotFoundError(name)


def inspect_stage(region, stage, args, game):
    info, meshes, fingerprints, files = {}, {}, {}, {}
    for suffix in [""] + ([f"a{n:02}qr" for n in range(1, 13)] if stage == "m13" else []):
        filename = stage + suffix + ".arc"
        data = read_archive(region, filename, args, game)
        files[filename] = hashlib.sha256(data).hexdigest()
        for (path, kind), desc in layout.archive_members(data).items():
            match = re.fullmatch(r"(m\d\da(\d\d)d)(-info|-a-g00)", path.split("\\")[-1])
            if not match or kind not in (SIS, SBC):
                continue
            area = int(match[2])
            raw = layout.read_member(data, desc)
            if kind == SIS:
                require(area not in info, "duplicate area info")
                info[area] = read_info(raw)
                fingerprints[path] = hashlib.sha256(raw).hexdigest()
            else:
                require(area not in meshes, "duplicate base mesh")
                meshes[area], fingerprints[path] = ground(raw)
    require(info and info.keys() == meshes.keys(), f"{stage} area IDs")
    arrivals = Counter((src, dst, tag) for dst, (_, rows) in info.items()
                       for src, tag, _ in rows if src != 255)
    routes = []
    for src, (exits, _) in sorted(info.items()):
        for dst, tag, pos in exits:
            key = src, dst, tag
            paired = arrivals[key] > 0
            if paired:
                arrivals[key] -= 1
            routes.append(dict(src=src, dst=dst, tag=tag, paired=paired, ref_y=round(pos[1], 3),
                               floor=y_hits(meshes[src], pos[0], pos[2])))
    return dict(areas=len(info), triangles=sum(map(len, meshes.values())), routes=routes,
                paired=sum(r["paired"] for r in routes), files=files, fingerprints=fingerprints)


def loop_test(stage, ring):
    """Falsify simple Y translations. Do not assume trigger centers are walkable lips."""
    links = defaultdict(list)
    for r in stage["routes"]:
        if r["paired"]:
            links[r["src"], r["dst"]].append(r)
    steps = []
    for i, j in zip(ring, ring[1:]):
        forward, reverse = links[i, j], links[j, i]
        require(len(forward) == len(reverse) == 1, "ambiguous or missing return")
        f, r = forward[0], reverse[0]
        require(len(f["floor"]) == len(r["floor"]) == 1, "ambiguous ground sample")
        steps.append(dict(src=i, dst=j, reference=round(f["ref_y"]-r["ref_y"], 3),
                          ground=round(f["floor"][0]-r["floor"][0], 3)))
    require(len(steps) >= 3 and ring[0] == ring[-1], "not a cycle")
    return dict(steps=steps, residual={k: round(sum(e[k] for e in steps), 3)
                                     for k in ("reference", "ground")})


def plan_seams(stage):
    """Find complementary directions without guessing which duplicate exit to use."""
    links = defaultdict(list)
    for row in stage["routes"]:
        links[row["src"], row["dst"]].append(row)
    plan = []
    for a, b in sorted({tuple(sorted(key)) for key in links}):
        ab, ba = links[a, b], links[b, a]
        if not ab or not ba:
            issue = "No reverse candidate"
        elif len(ab) != 1 or len(ba) != 1:
            issue = "Multiple routes"
        elif not all(r["paired"] for r in ab+ba):
            issue = "Unresolved arrival"
        elif any(not r["floor"] for r in ab+ba):
            issue = "Missing base ground"
        elif any(len(r["floor"]) != 1 for r in ab+ba):
            issue = "Multiple surfaces"
        else:
            issue = None
        row = dict(a=a, b=b, issue=issue)
        if issue is None:
            row["dy"] = round(ab[0]["floor"][0] - ba[0]["floor"][0], 3)
        plan.append(row)
    return plan


def connector(ring, length=1800, segments=32):
    """An illustrative one-dimensional profile, not a game collision asset."""
    require(length > 0 and segments >= 2, "invalid blend sampling")
    dy = -ring["residual"]["ground"] / len(ring["steps"])
    result, offset = [], 0.0
    for row in ring["steps"]:
        samples = []
        for i in range(segments+1):
            t = i / segments
            samples.append([round(t*length, 3), round(dy*t*t*(3-2*t), 5)])
        offset += row["ground"] + dy
        result.append(dict(src=row["src"], dst=row["dst"], next_y=round(offset, 5),
                           connector_profile=samples))
    require(abs(offset) < 1e-6, "height fit did not close")
    return dict(example_length=length, equal_adjustment=round(dy, 5), solution=result)


def run(args):
    result = {"scope": "Static SIS matching and base g00 geometry. No runtime or AI proof.",
              "regions": {}}
    for region in ("jpn", "usa", "eur"):
        game = None if region == "jpn" else Game(args.west, region)
        stages = {f"m{i:02}": inspect_stage(region, f"m{i:02}", args, game) for i in range(1, 22)}
        totals = {k: sum(m[k] for m in stages.values()) for k in ("areas", "paired", "triangles")}
        totals["routes"] = sum(len(m["routes"]) for m in stages.values())
        ring = loop_test(stages["m01"], (1, 2, 3, 1))
        result["regions"][region] = dict(stages=stages, totals=totals, ring=ring,
                                         m01_pairs=plan_seams(stages["m01"]), example=connector(ring))
        print(region, totals, ring["residual"])
    jp = result["regions"]["jpn"]["stages"]
    for region in ("usa", "eur"):
        w = result["regions"][region]["stages"]
        changed = [key for k in jp for key in jp[k]["fingerprints"].keys() | w[k]["fingerprints"].keys()
                   if jp[k]["fingerprints"].get(key) != w[k]["fingerprints"].get(key)]
        result["regions"][region]["differences_from_jpn"] = sorted(changed)
        print("Different SIS or base geometry records", region, len(changed))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jpn", type=Path, default=DEFAULT_JP)
    parser.add_argument("--west", type=Path, default=DEFAULT)
    args = parser.parse_args()
    out = ROOT / "outputs" / "terrain_seams"
    result = run(args)
    out.mkdir(parents=True, exist_ok=True)
    (out / "survey.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", "utf8")
    jp = result["regions"]["jpn"]
    display = dict(ring=jp["ring"], pairs=jp["m01_pairs"], totals=jp["totals"],
                   stages=[[k, v["areas"], v["triangles"], len(v["routes"]), v["paired"]]
                           for k, v in jp["stages"].items()])
    template = (HERE / "seams.html").read_text("utf8")
    (out / "seams.html").write_text(template.replace("__SURVEY__", json.dumps(display)), "utf8")
