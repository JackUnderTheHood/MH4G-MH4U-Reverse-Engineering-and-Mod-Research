"""Check local stock decisions near sharpening hooks and a separate HUD field registration."""
import argparse
import json
from pathlib import Path

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, const
from replay_native import ARENA, RETURN, STACK, h16, u32

ACTOR, VTABLE, STATE, WORK, SIDE, DEST = (ARENA + i * 0x10000 for i in range(1, 7))
KEYS = frozenset([*range(0x4d5, 0x4d9), 0x6bd, *range(0x715, 0x719)])
ROUTES = [(19106, 0x1dc, 24319), (19106, 0x1f0, 19577), (19106, 0x204, 19374),
          (19106, 0x210, 19409), (19851, 0x1340, 19451), (19851, 0x134c, 19906),
          (19851, 0x1360, 19338), (19851, 0x1380, 24315), (19851, 0x13c8, 24318),
          (19851, 0x1308, 24318), (19536, 0x1948, 858), (19536, 0x1954, 4980)]


def positions(images):
    rows = recover(images, {19106:(0x1d4, 0x4c), 19851:(0x12c0, 0x134),
                            20151:(0x62c, 0x90), 19536:(0x1928, 48)})
    for region, r in rows.items():
        im = images[region]
        targets(im, r, ROUTES)
        require(load_word(im, r[20151]+0xd1c)==0x6bd, "Stock central key")
        require(load_word(im, r[19851]+0x1680)==0x20d, "Stock motion argument")
        require(load_word(im, r[19536]+0x200)==0xe2875a0a, "Work base adjustment")
        require(len(set(r.values()))==len(r), "Aliased call target")
    return rows


def setup_byte(first, flags, last):
    if not first:
        return 0
    bits = flags & 7
    return (1 if not bits else 2 if bits<=2 else 3) + int(bool(last))


class Local(Fixture):
    budget = 128
    inject = ()
    stops = ()

    def _visit(self, uc, pc, size, user):
        if not self.trace:
            for reg, value in self.inject:
                uc.reg_write(self.regs[reg], value)
        if pc in self.stops:
            self.finish = pc
            uc.reg_write(self.a.UC_ARM_REG_PC, RETURN)
            uc.emu_stop()
            return
        super()._visit(uc, pc, size, user)

    def hud(self, item):
        start = self.r[20151]
        self.r["quantity"] = start+0x62c
        self.inject = ((4, DEST), (5, SIDE))
        self.stops = tuple(start+n for n in (0x660, 0x27c, 0x6bc))
        self.finish = None
        self.put(SIDE, h16(item)+h16(0x6bd))
        self.put(DEST+0x18, b"\xaa\x55\xbb")
        self.call("quantity", allow=((DEST+0x19, 1),))
        yes = item in KEYS
        require(self.finish==start+(0x6bc if yes else 0x660 if item<0x6bd else 0x27c),
                f"Unexpected selector exit for {item}")
        require(self.writes==([(DEST+0x19, 1)] if yes else []) and
                self.get(DEST+0x18, 3)==(b"\xaa\xff\xbb" if yes else b"\xaa\x55\xbb"),
                f"Quantity byte or width for {item}")

    def bar(self, first, second):
        base = self.r[19106]
        self.r["bar"] = base+0x1d4
        self.inject = ((5, ACTOR),)
        self.stops = (base+0x238,)
        self.finish = None
        calls = self.stubs_for(19374, 19409)
        calls.update({self.r[24319]:const(first), self.r[19577]:const(second)})
        self.call("bar", stubs=calls)
        order = [24319] + ([19577] if first else [])
        take = bool(first and not second)
        if take:
            order += [19374, 19409]
        require(self.finish==self.stops[0] and (base+0x200 in self.trace)==take and
                [e[:2] for e in self.events]==[(self.r[i], ACTOR) for i in order],
                "Item bar tests or actor mismatch")

    def begin(self, first, flags, last, phase=0):
        base = self.r[19851]
        self.r["sharpen"] = base+0x12c0
        self.inject = self.stops = ()
        self.put(ACTOR, u32(VTABLE))
        self.put(VTABLE+0xc8, u32(0x100000))
        self.put(ACTOR+0xe30, u32(STATE))
        self.put(ACTOR+0xa29c, u32(WORK if first else 0))
        self.put(WORK+0xbc, h16(flags))
        self.put(STATE+4, bytes((0xaa, phase, 0x42, 0x53, 0xbb)))
        calls = self.stubs_for(19451, 19906, 19338)
        calls.update({0x100000:const(0), self.r[24315]:const(first), self.r[24318]:const(last)})
        self.call("sharpen", ACTOR, allow=((STATE+5, 3),), stubs=calls)
        require(self.trace[-1]==base+0x13f0, "Missed return")
        if phase:
            require(not self.events and not self.writes and
                    self.get(STATE+4, 5)==bytes((0xaa, phase, 0x42, 0x53, 0xbb)),
                    "Unexpected setup on later phase")
            return
        order = [(self.r[19451], 0), (self.r[19906], 0x200000), (self.r[19338], 0x20d),
                 (0x100000, 0), (self.r[24315], 0x32)]
        if first:
            order.append((self.r[24318], 0x67))
        require([e[:3] for e in self.events]==[(p, ACTOR, arg) for p,arg in order],
                "Sharpening call inputs")
        writes = [5, 6, 7]+([7] if first else [])+([7] if first and last else [])
        require(self.writes==[(STATE+n, 1) for n in writes] and
                self.get(STATE+4, 5)==bytes((0xaa, 1, 0, setup_byte(first, flags, last), 0xbb)),
                "Sharpening setup state")

    def registration(self, work, word):
        base = self.r[19536]
        self.r["register"] = base+0x1928
        self.inject = ((5, ACTOR+0xa000), (7, ACTOR), (8, DEST), (9, 0), (10, STACK+8))
        self.stops = (base+0x1958,)
        self.finish = None
        self.put(ACTOR+0xa29c, u32(work))
        self.put(work+0x51e, h16(word))
        self.call("register", stubs=self.stubs_for(4980))
        require(self.finish==self.stops[0] and self.trace.count(self.r[858])==1 and
                [e[:3] for e in self.events]==[(self.r[4980], DEST, STACK+8)],
                "Missing property handoff")
        label = self.word(STACK+8)
        require(label==base+0x1c74 and self.get(label, 14)==b"pw->shell_num\0" and
                self.word(STACK+12)==9 and self.word(STACK+16)==ACTOR and
                self.word(STACK+20)==work+0x51e, "Field tag, owner or pointer")


def replay(data):
    result = {}
    for region, r in positions(data).items():
        m = Local(data[region], region, r)
        for item in range(65536):
            m.hud(item)
        for first in (0, 1, 0x80000000):
            for second in (0, 1, 0xffffffff):
                m.bar(first, second)
                for high in (0, 0xfff8):
                    for low in range(8):
                        m.begin(first, high|low, second)
        for phase in (2, 3, 255):
            m.begin(1, 7, 1, phase)
        for work in (WORK, SIDE):
            for value in (0, 1, 0x8000, 0xffff):
                m.registration(work, value)
        result[region] = dict(m.summary)
    return result


if __name__ == "__main__":
    from verify_ports import images
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    print(json.dumps(replay(images(parser.parse_args().config)), indent=2, sort_keys=True))
