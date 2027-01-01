"""Replay the three matrix-to-key paths and adjacent bypasses on stock CPU images.

These are internal paths. No classification of the full parent, list ordering,
compositor result or live input is inferred from these probes.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, f32
from replay_native import ARENA, RETURN, STACK, u32

MASK = 0xffffffff
MAXIMUM = 32767
DRAW, ORIGIN, MODE, CONTROL, RENDER = (ARENA + i * 4096 for i in range(1, 6))
FIRST, SECOND, SIDE = ARENA + 0x6000, ARENA + 0x7000, ARENA + 0x8000


def single(x):
    return struct.unpack("<f", f32(x))[0]


def depth(pos, move, matrix):
    x, y, z = (single(single(a) + single(b)) for a, b in zip(pos, move))
    a, b, c, d = map(single, matrix)
    yz = single(single(b * y) + single(c * z))
    xw = single(single(a * x) + d)
    return -single(yz + xw)


def key(path, distance, old, tag, bias, value, side=0):
    """Compute only the word at draw +0x1B8. Preserve the old low five bits."""
    if path == "reuse":
        part = tag
    elif path == "byte":
        part = ((side >> 8) & 255) << 9
    elif path in ("number", "number8", "constant"):
        kind = old & 31
        kind = 8 if path=="number8" else kind if kind in (5,6) else 4
        if path=="constant":
            part = (kind << 16) | (((side >> 8) & 127) << 9 if kind==6 else 0)
        else:
            part = ((MAXIMUM - min(MAXIMUM, value & MASK)) << 12) | kind
    else:
        inverse = MAXIMUM - min(MAXIMUM, max(0, int(distance)))
        if path == "wide":
            raw = ((inverse << 12) + bias) & MASK
            signed = raw if raw < 1 << 31 else raw - (1 << 32)
            part = min(MAXIMUM << 12, max(0, signed)) | tag
        else:
            require(path in ("short", "short8"), "Unknown sort path")
            part = 0x80000 + (((inverse << 12) | tag) & 0xffff)
    return ((part << 5) & MASK) | (old & 31)


def positions(images):
    rows = recover(images, {12248:(0x598, 0x40), 12250:(0x57c, 0x8c)})
    for index, begin, end in ((12248, 0x6b8, 0x83c), (12250, 0x624, 0x6c8),
                              (12250, 0x6ec, 0x76c), (12250, 0x82c, 0x8a4),
                              (12250, 0x8e0, 0x940), (12250, 0x964, 0xa6c)):
        separate = recover(images, {index:(begin, end - begin)})
        for reg, r in rows.items():
            require(r[index] == separate[reg][index], "Inconsistent internal sort spans")
    for reg, r in rows.items():
        im = images[reg]
        targets(im, r, [(12248,0x6c4,11668), (12250,0x5bc,11668), (12250,0x980,11668)])
        require(load_word(im,r[12248]+0x9bc)==MAXIMUM and
                load_word(im,r[12248]+0x9c0)==MAXIMUM<<12, "Wide depth limits")
        require(load_word(im,load_word(im,r[12250]+0x620))==MAXIMUM, "Numeric sentinel")
    return rows


class SortPath(Fixture):
    budget = 160

    def __init__(self, *args):
        super().__init__(*args)
        self.reads = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_READ, self.watch)

    def watch(self, uc, access, addr, size, value, user):
        if DRAW <= addr < SECOND + 4096:
            self.reads.append((addr, size))

    def _visit(self, uc, pc, size, user):
        if not self.trace:
            for reg, value in ((4, DRAW), (5, ORIGIN), (7, SIDE)):
                uc.reg_write(self.regs[reg], value)
            for offset, value in self.stack_inputs.items():
                self.put(STACK + offset, u32(value))
        if pc == self.convert:
            self.floating = self.bits()
        if pc == self.stop:
            uc.reg_write(self.a.UC_ARM_REG_PC, RETURN)
            uc.emu_stop()
            return
        super()._visit(uc, pc, size, user)

    def probe(self, path, *, pos=(1, 2, 3), move=(4, 5, 6), matrix=(-3, -7, -11, -0.75),
              old=0x91234565, tag=0x335, bias=0, flags=16, nibble=7, base=FIRST,
              value=MAXIMUM, high=0xfe, side=0x7a53cb30):
        first = path in ("wide", "reuse", "byte")
        parent = 12248 if first else 12250
        start = 0x598 if first else 0x57c
        case8 = high == 255 and (old & 31) == 8
        branch = {"byte":0x838,"wide":0x7c8, "reuse":0x5d4, "short":0x674, "short8":0xa18,
                  "number8":0xa68 if case8 else 0x6c4}.get(
                      path, {5:0x93c, 6:0x8a0}.get(old & 31, 0x768))
        self.stop = self.r[parent] + branch + 4
        self.convert = self.r[parent] + (0x71c if first else 0x9d0 if case8 else 0x600)
        self.floating = None
        self.stack_inputs = {0xc if first else 4:tag, 0x5c:RENDER, 0x90:MODE,
                             0x98:CONTROL, 0xa4:value & MASK}
        for q in (DRAW, ORIGIN, MODE, CONTROL, RENDER, FIRST, SECOND):
            self.put(q, b"\x5a" * (0x600 if q == DRAW else 160))
        self.put(SIDE+8,u32(side))
        self.put(MODE, u32((high << 24) | 0x4455))
        self.put(CONTROL+4, u32(flags))
        self.put(RENDER+0x70, u32(bias & MASK))
        self.put(ORIGIN+0x30, f32(*move))
        self.put(DRAW+0xe0, f32(*pos))
        self.put(DRAW+0x1b8, u32(old))
        self.put(DRAW+0x420, u32(base | nibble))
        for bank, coeff in ((DRAW+0x420,(7,11,13,17)), (FIRST,(19,23,29,31)),
                            (SECOND,(-37,41,43,47)), (base,matrix)):
            for i, f in enumerate(coeff):
                self.put(bank+8+16*i, f32(f))
        self.reads.clear()
        self.r["path"] = self.r[parent] + start
        self.call("path", allow=((DRAW+0x1b8,4),))
        require(self.writes == [(DRAW+0x1b8,4)] and self.trace[-1] == self.stop-4,
                "Unexpected key store or exit")
        require(self.get(DRAW+0x1b4,4)==self.get(DRAW+0x1bc,4)==b"\x5a"*4, "Key neighbors")
        matrix_path = path in ("wide", "short", "short8")
        distance = depth(pos, move, matrix) if matrix_path else None
        visits = [q-self.r[parent] for q in self.trace]
        require(self.trace.count(self.r[11668])==int(matrix_path), "View reader count")
        require(self.reads.count((RENDER+0x70,4))==int(path=="wide"), "Bias read count")
        require(self.reads.count((DRAW+0x420,4))==int(matrix_path), "Pointer read count")
        addresses = [(p,n) for p,n in self.reads if p >= FIRST]
        require(sorted(addresses)==([(base+i,4) for i in (8,24,40,56)] if matrix_path else []),
                "Unexpected matrix lanes")
        if matrix_path:
            require(self.floating==f32(distance) and self.bits()==u32(int(distance)&MASK),
                    "View product or signed truncation")
        if path=="wide":
            require((0x80c not in visits)==(flags & 24 == 16), "Control fork")
            require((0x818 in visits)==(flags & 24 in (8,24)), "Alternate selector")
            slot = {0:0x6ac, 8:0x9c8, 16:0x6a8, 24:0x9c4}[flags & 24]
            require(self.uc.reg_read(self.regs[3]) == (self.word(self.r[parent]+slot)&4095),
                    "Selector low bits")
        expected = key(path, distance, old, tag, bias, value, side)
        actual = self.word(DRAW+0x1b8)
        require(actual==expected, f"{path} key {actual:08X}, expected {expected:08X}")
        return actual

def cases():
    """Preselected coefficient, conversion, carry, selector and control contrasts."""
    for path in ("wide","short","short8"):
        fixed = {"old":0xDEADBE08, "high":255} if path=="short8" else {}
        for n in range(16):
            for base in (FIRST, SECOND):
                yield path, dict(fixed, nibble=n, base=base)
        for xyz in ("pos", "move"):
            for lane in range(3):
                vector = tuple((-11.25 if lane == j else 0) for j in range(3))
                yield path, {**fixed, xyz:vector}
        for lane in range(4):
            coeff = tuple(-3.75 if j==lane else 0 for j in range(4))
            yield path, dict(fixed, matrix=coeff)
        for d in (-200.25,-0.75,0,0.25,0.99,1,1.25,1.75,15,16,17,32766.75,32767,32768,70000):
            yield path, dict(fixed, matrix=(0,0,0,-d))
        # The two large terms cancel within a pair. Regrouping the operations loses one unit.
        yield path, dict(fixed, pos=(1,1,1), move=(0,0,0), matrix=(-1,2**25,-2**25,0))
        for tag in (0,1,0xfff,0x1000,0x12345,0x10000000):
            yield path, dict(fixed,tag=tag)
    for flag in (0,8,16,24,0x80000018,MASK,*(1<<k for k in range(32) if k not in (3,4))):
        for bias in (0,150,-100):
            yield "wide", dict(flags=flag,bias=bias)
    for bias in (0,1,150,300,-100,-1,0x7fffffff,0x80000000,0x80000001,0x10000,0xffff):
        for distance in (-1.5,0.75,1.75,17.25,32760.75,32767.75,32769):
            yield "wide", dict(bias=bias,tag=0,matrix=(0,0,0,-distance))
        for path, high in (("short",0xfe), ("short8",0xff)):
            yield path, dict(old=8,high=high,bias=bias)
    for low in range(32):
        old = 0x7acff020 | low
        for path in ("short","wide"):
            yield path, dict(old=old)
        if low==8:
            yield "wide", dict(high=255,old=old)
        elif low!=6:
            yield "reuse", dict(high=255,old=old)
        if low!=8:
            yield "constant", dict(high=255,old=old)
            yield "number", dict(high=255,old=old,value=17)
    for side in (0, 0xff, 0x100, 0x8000, 0xff00, 0x10000, MASK):
        for path in ("byte","constant"):
            yield path, dict(high=255,old=6,side=side)
    for value in (0,1,0x7ffe,0x8000,0xffff,0x80000000,MASK):
        for high in (0xfe,0xff):
            yield "number8", dict(old=8,high=high,value=value)


def replay(data):
    result = {}
    for region, row in positions(data).items():
        runner = SortPath(data[region], region, row)
        totals = Counter()
        for path, args in cases():
            runner.probe(path, **args)
            totals[path] += 1
        require(sum(totals.values()) == runner.summary["path"], "Missing paths")
        result[region] = dict(totals)
    return result


def main():
    from verify_ports import images
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="Private stock-image configuration")
    args = parser.parse_args()
    print(json.dumps(replay(images(args.config)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
