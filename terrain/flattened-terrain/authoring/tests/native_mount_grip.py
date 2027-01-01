"""Replay the Mount 03 approach in the three isolated update images.

The synthetic actor drives the original wall routine to its return. The 0x80
flag is evidence at the wall contact stage only. There is no input loop, quest,
rendering, animation or emulator session. Keep the end returns closed.
"""
from collections import Counter
from math import atan2, ceil, pi
from pathlib import Path
from struct import pack
import argparse
import json
import numpy as np

from area_archives import folder
from area_data import TITLE, check, packet, read, sha, stock
from area_geometry import Layer
from mount_geometry import columns
from native_floor import G, Ground, MGR, OUT, POINT, REG, STACK, STAGE, TREE
from native_profiles import INPUTS, QUERY_SPANS

OLD = Path("exports/Areas-v0.12.1")
NEW = Path("exports/Areas-v0.12.2")
ACT, STATE, CTX, WORLD, IDENTITY = [G+i for i in (0x70000, 0x80000, 0x84000, 0x88000, 0x89000)]
# Wall handler, player vtable, type getter, type cell, world pointer, query column
PROFILES = {
    "JPN": (0xb04568, 0xe4b780, 0xce8ab8, 0x10992b8, 0xfaff1c, 0),
    "USA": (0xb1b780, 0xe6bcd4, 0xd06194, 0x10ba228, 0xfcf45c, 2),
    "EUR": (0xb1b7d0, 0xe6bcd4, 0xd061e4, 0x10ba228, 0xfcf45c, 3),
}
ANGLES = (-25, 0, 25)
MODES = (0, 0x4000)
BASE_Y, RISE, RADIUS = 2500, 1400, 48


def install(region, raw, mask):
    cpu = Ground(region)
    cpu.w(STAGE+0xc8c, 5)
    cpu.load(raw, 3, mask in (16, 32))
    cpu.w(REG+16, mask)
    return cpu


class Contact:
    def __init__(self, region, raw):
        self.cpu = cpu = install(region, raw, 2)
        self.handler, vt, getter, cell, world, _ = PROFILES[region]
        delta = self.handler - PROFILES["JPN"][0]

        def literal(pc):
            pc += delta
            ins = cpu.word(pc)
            check(ins & 0xffff0000 == 0xe59f0000, "Wall routine literal")
            return cpu.word(pc+8+(ins & 4095))

        for pc, word in ((0xb04568, 0xe92d4ff0), (0xb0476c, 0xe3100008), (0xb0477c, 0xe3811080),
                         (0xb04d20, 0xe3110008), (0xb04df4, 0x13811080)):
            check(cpu.word(pc+delta) == word, "Wall routine opcode")
        check((literal(0xb045f4), literal(0xb045f8), literal(0xb04984)) ==
              (cpu.addr["manager"], world, cpu.addr["stage"]), "Wall singletons")
        check(cpu.word(vt+20) == getter and cpu.word(getter) == 0xe59f0000 and
              cpu.word(getter+4) == 0xe12fff1e and cpu.word(getter+8) == cell, "Player type getter")
        # Synthetic static transform and class registration in isolated memory.
        cpu.w(world, WORLD)
        cpu.w(IDENTITY, pack("<16f", *np.eye(4).ravel()))
        for i in range(6):
            cpu.w(TREE+0x24+i*4, IDENTITY)
        cpu.w(ACT, vt)
        cpu.w(cell+4, 1)
        cpu.w(ACT+0xe30, STATE)
        cpu.w(ACT+0xa29c, CTX)

    def run(self, mid, normal, angle=0, mode=0, depth=45, stride=None):
        cpu = self.cpu
        cpu.w(STATE, bytes(0x2000))
        cpu.w(CTX, bytes(0x1800))
        cpu.w(STATE+9, 3, "B")
        cpu.w(CTX+0xf0, mode)
        yaw = round((atan2(-normal[0], -normal[2])+angle*pi/180)*65536/(2*pi)) & 65535
        cpu.w(STATE+0x24, yaw)
        position = mid+depth*normal
        previous = mid+90*normal
        if stride is not None:
            previous = position-stride*np.array([np.sin(yaw*pi/32768), 0., np.cos(yaw*pi/32768)])
        cpu.w(STATE+0x10, pack("<3f", *position))
        cpu.w(STATE+0x6e8, pack("<3f", *previous))
        cpu.run(self.handler, [ACT])
        return bool(cpu.word(CTX+0xe8) & 128), cpu.get(CTX+0x690, 1)[0], cpu.word(STATE+0x4a8)


def segment(cpu, region, mid, normal, y, mask):
    # Short, directed segment through the face. The narrow top faces inward.
    pos = mid + [0, y, 0]
    offset = normal * (3 if y < RISE else -3)
    cpu.w(POINT, pack("<4f3f", *(pos+offset), 0, *(pos-offset)))
    cpu.w(STACK, pack("<6I", OUT+64, OUT+80, OUT, mask, 0, 0))
    cpu.w(OUT, bytes(128))
    hit = cpu.run(QUERY_SPANS["segment_b"][PROFILES[region][-1]], [MGR, POINT, POINT+16, 3])
    kind, flags = cpu.get(OUT+16, 1)[0], cpu.word(OUT+8)
    return hit, kind, flags


def spans(rim):
    for i in range(1, 16):
        a, b = rim[i:i+2]
        left = np.array([a[0], BASE_Y, a[1]])
        axis = np.array([b[0]-a[0], 0, b[1]-a[1]])
        length = np.linalg.norm(axis)
        axis /= length
        yield i, length, left, axis, np.cross(axis, [0, 1, 0])


def wall_scan(region, before, after, rim):
    counts, exceptions, knots = Counter(), Counter(), Counter()
    for key, mask in (("w00", 2), ("w00-shell", 32)):
        old, new = (install(region, data[key], mask) for data in (before, after))
        for i, length, left, axis, normal in spans(rim):
            # The strict interior has unambiguous face ownership. Record
            # zero-width ray results exactly at both knots separately.
            for z in [0., length, *np.linspace(.1, length-.1, ceil(length/7)+1)]:
                point = left+axis*z
                for y in (60, 700, 1350, 1470):
                    expect = (1, 81, 0x408) if y < RISE else (1, 241, 0x10001)
                    prev, now = (segment(cpu, region, point, normal, y, mask) for cpu in (old, new))
                    label = key+"@"+str(y)
                    if z in (0., length):
                        knots["total"] += 1
                        if now != expect:
                            check(prev[:2] == now[:2], "Changed knot geometry")
                            knots[label+" other or miss"] += 1
                        continue
                    counts[label] += 1
                    if now != expect:
                        # The secondary rock crosses the high 8/9 joint.
                        check((key, y, now) == ("w00-shell", 1350, (1, 63, 1)) and prev == now
                              and (i == 8 or (i == 9 and z == .1)),
                              f"Unexpected wall sample {label} {i} {z} {prev} {now}")
                        exceptions[label] += 1
                    elif prev != now:
                        counts[label+" corrected"] += 1
    check(sum(v for k, v in counts.items() if " " not in k) == 5328 and
          exceptions == {"w00-shell@1350": 23}, "Vertical scan coverage")
    return dict(rays=dict(counts), retainedRock=dict(exceptions), exactKnots=dict(knots))

def approach(region, before, after, rim):
    old, new = (Contact(region, data["w00"]) for data in (before, after))
    ground = [install(region, after[k], m) for k, m in (("g00", 1), ("g00-shell", 16))]
    width = sum(line[1] for line in spans(rim))
    rows, ends = [], []
    start = 0.
    totals = Counter()
    for i, length, left, axis, normal in spans(rim):
        center = left+axis*length/2
        midpoints = []
        for mode in MODES:
            a, b = (actor.run(center, normal, mode=mode) for actor in (old, new))
            check(a[0] == (i in (4, 12, 13, 14, 15)) and b[0], "Center controls")
            if not mode:
                check(a[1] == b[1] == 1 and bool(a[2] & 8) == a[0] and b[2] == 0x408,
                      "Midpoint contact and property")
            midpoints.append(dict(mode=hex(mode), old=list(a), new=list(b)))
        for actor in (old, new):
            check(not actor.run(center, normal, angle=180)[0] and
                  not actor.run(center, normal, depth=90)[0], "Facing and distance controls")
            totals["negativeControls"] += 2
        rec = Counter()
        for z in sorted(set([0., .1, length/2, length-.1, length, *np.linspace(0, length, ceil(length/6)+1)])):
            edge = min(start+z, width-start-z)
            mid = left+axis*z
            for cpu in ground:
                for offset, rise in ((90, 0), (45, 0), (-50, RISE)):
                    q = mid+offset*normal+[0, rise+50, 0]
                    ok, floor = cpu.probe(q, mask=0, actor=False)
                    check(ok and abs(floor-BASE_Y-rise)<.005, f"Approach support {i} {z} {offset}")
                    rec["floorQueries"] += 1
            rec["centers"] += 1
            for mode in MODES:
                for angle in ANGLES:
                    a, b = (act.run(mid, normal, angle=angle, mode=mode)[0] for act in (old, new))
                    key = "cap" if edge < RADIUS else "interior"
                    rec[key] += 1
                    rec[key+"Before"] += a
                    rec[key+"After"] += b
                    check(not a or b, f"Lost contact at {i} {z} {mode} {angle}")
                    if not b:
                        check(0 <= edge < RADIUS and i in (1, 15), f"Grip gap {i} {z} {mode} {angle}")
                        ends.append(dict(span=i, fromEnd=round(float(edge), 4), angle=angle, mode=hex(mode)))
        rows.append(dict(span=i, width=round(float(length), 4), midpoints=midpoints, sample=dict(rec)))
        totals.update(rec)
        start += length
    check(totals["interior"] == totals["interiorAfter"] > totals["interiorBefore"] and
          totals["negativeControls"] == 60 and totals["centers"]*6 == totals["floorQueries"] and
          len(ends) == totals["cap"]-totals["capAfter"], "Coverage")
    return dict(samples=dict(totals), closedReturnMisses=ends, spans=rows)


def replay():
    result = {}
    for region in TITLE:
        before, after = (read(packet(folder(root, "Combined"), region)[0], 5, 3) for root in (OLD, NEW))
        check(all(after[k] == before[k] for k in before if k not in ("w00", "w00-shell")), "Changed context")
        rim = columns(3, Layer(read(stock(region), 5, 3)["g00"]), Layer(after["g00"]))[0][:, :2]
        data = approach(region, before, after, rim)
        scan = wall_scan(region, before, after, rim)
        print("PASS", region, data["samples"], scan["exactKnots"], flush=True)
        result[region] = dict(update=INPUTS[region][1], entry=hex(PROFILES[region][0]),
                              walls={k:[sha(d[k]) for d in (before, after)] for k in ("w00", "w00-shell")},
                              approach=data, scan=scan)
        check(data == result["JPN"]["approach"] and scan == result["JPN"]["scan"], "Regional divergence")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = replay()
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    else:
        check(json.loads(args.check.read_bytes()) == result, "Replay mismatch")
