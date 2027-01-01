"""Execute small stock routines with synthetic inputs in an offline ARM11 CPU model.

No game, save, plugin, filesystem service or display is attached to the guest.
All writes must stay in the fixture arena or the synthetic stack.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct

from native_index import ROOT, require, address, records
from stock_flow import BASE, TEXT_END, read_image

ARENA = 0x03000000
STACK = ARENA + 0x1F0000
RETURN = ARENA - 0x1000
PATTERN = bytes(range(86))


def u32(n):
    return struct.pack("<I", n)


def h16(n):
    return struct.pack("<H", n)


class Replay:
    def __init__(self, image, region="jpn"):
        import unicorn as u
        import unicorn.arm_const as a
        self.bindings = {int(r["jpn"],16): int(r[region],16)
                         for r in records(ROOT / "regional/replay.tsv")}
        self.guild = (0xDD00, 0xCA2E4) if region == "jpn" else (0xDD04, 0xCA2E8)
        self.lib = u
        self.a = a
        self.end = TEXT_END[("jpn", "usa", "eur").index(region)]
        uc = self.uc = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_ARM)
        uc.ctl_set_cpu_model(a.UC_CPU_ARM_11MPCORE)
        uc.reg_write(a.UC_ARM_REG_C1_C0_2, uc.reg_read(a.UC_ARM_REG_C1_C0_2) | (15 << 20))
        uc.reg_write(a.UC_ARM_REG_FPEXC, 1 << 30)
        uc.mem_map(BASE, (len(image)+4095) & ~4095, u.UC_PROT_READ | u.UC_PROT_EXEC)
        uc.mem_write(BASE, image)
        uc.mem_map(RETURN, 4096, u.UC_PROT_READ | u.UC_PROT_EXEC)
        uc.mem_map(ARENA, 0x200000, u.UC_PROT_READ | u.UC_PROT_WRITE)
        self.events = []
        self.trace = []
        self.summary = Counter()
        self.stubs = {}
        self.halted = None
        self.regs = tuple(getattr(a, f"UC_ARM_REG_R{i}") for i in range(13))
        uc.hook_add(u.UC_HOOK_CODE, self._visit)

    def at(self, jp):
        return self.bindings[jp]

    def _visit(self, uc, pc, size, _):
        if not BASE <= pc < self.end:
            self.halted = pc
            uc.emu_stop()
            return
        self.trace.append(pc)
        if pc in self.stubs:
            params = tuple(uc.reg_read(r) for r in self.regs[:4])
            self.events.append((pc, *params))
            result = self.stubs[pc](self, *params)
            if result is not None:
                uc.reg_write(self.regs[0], result)
            uc.reg_write(self.a.UC_ARM_REG_PC, uc.reg_read(self.a.UC_ARM_REG_LR))

    def get(self, p, n):
        return bytes(self.uc.mem_read(p, n))

    def word(self, p):
        return int.from_bytes(self.get(p, 4), "little")

    def put(self, pc, raw):
        require(ARENA <= pc <= ARENA + 0x200000-len(raw), "Test data must be synthetic")
        self.uc.mem_write(pc, bytes(raw))

    def bind(self, pc, value):
        require(self.end <= pc < BASE + 0x1100000, "Cannot replace executable text")
        self.uc.mem_write(pc, u32(value))

    def run(self, name, entry, *args, stubs=None, stack=()):
        require(len(args) <= 4 and len(stack) < 20, "Invalid test signature")
        uc, a = self.uc, self.a
        self.events.clear()
        self.trace.clear()
        self.halted = None
        self.stubs = stubs or {}
        uc.reg_write(a.UC_ARM_REG_CPSR, 0x13)
        for i, reg in enumerate(self.regs):
            uc.reg_write(reg, args[i] if i < len(args) else 0)
        uc.reg_write(a.UC_ARM_REG_SP, STACK)
        uc.reg_write(a.UC_ARM_REG_LR, RETURN)
        self.put(STACK - 0x2000, bytes(0x2100))
        for i, v in enumerate(stack):
            self.put(STACK + 4*i, u32(v))
        try:
            uc.emu_start(entry, RETURN, timeout=1500000, count=15000)
        except self.lib.UcError as e:
            raise ValueError(f"{name} at {address(uc.reg_read(a.UC_ARM_REG_PC))} failed with {e}") from e
        require(self.halted is None and uc.reg_read(a.UC_ARM_REG_PC) == RETURN and
                uc.reg_read(a.UC_ARM_REG_SP) == STACK and self.trace and self.trace[0] == entry,
                f"{name} did not return within bounds")
        self.summary[name] += 1
        return uc.reg_read(self.regs[0])


def presets(m, starts):
    occupied, exchange, write, clear, label = starts
    body = ARENA + 0x1000
    base = body + 0x12602
    initial = b"".join(bytes((x+i) & 255 for x in PATTERN) for i in range(40))
    guard = b"\x5A"*16
    m.put(base-16, guard + initial + guard)
    for left, right in ((0,39), (1,1), (39,5), (40,1), (3,40), (255,4), (256,3)):
        m.put(base, initial)
        a, b = left & 255, right & 255
        expect = [initial[k:k+86] for k in range(0,3440,86)]
        if max(a,b) < 40:
            expect[a], expect[b] = expect[b], expect[a]
        m.run("preset exchange", exchange, 0,body,left,right)
        require(m.get(base-16,3472) == guard + b"".join(expect) + guard, "Wrong exchange span")
    for value in (0, 1499, 1500, 65534, 65535):
        m.put(base+39*86, h16(value))
        require(m.run("preset occupied", occupied, 0,body,39) == (value != 65535), "First index check")
    indices = (0, 1499, 1500, 0xFFFF, 2, 1, 42)
    packed = struct.pack("<7H", *indices)
    m.put(body+0x104, packed)
    payload = []
    for i in indices:
        block = bytes([i % 255, 1, 2, 3, 4, 5])
        if i < 1500:
            m.put(body+0x1744+28*i, block)
        payload.append(block if i < 1500 else bytes(6))
    for slot in range(40):
        m.put(base, initial)
        pos = slot*86
        m.run("preset write", write, 0,body,slot)
        wanted = initial[:pos] + packed + initial[pos+14:pos+42] + b"".join(payload) + initial[pos+84:]
        require(m.get(base-16,3472) == guard+wanted+guard, f"Wrong preset write {slot}")

        def synthetic_label(cpu, context, dest, ordinal, length):
            require((dest, ordinal, length) == (base+pos+14, slot+1, 28), "Wrong label arguments")
            cpu.put(dest, bytes([ordinal])*length)
        m.run("preset reset with label stub", clear, 0,body,slot, stubs={label: synthetic_label})
        blank = b"\xff"*14 + bytes([slot+1])*28 + bytes(42) + initial[pos+84:pos+86]
        require(len(m.events) == 1 and m.get(base-16,3472) ==
                guard+initial[:pos]+blank+initial[pos+86:]+guard, "Wrong reset or label extent")


def lists(m, starts):
    resolve, count, room, pointer = starts
    owner, output = ARENA + 0x1000, ARENA + 0x128000
    rows = owner+m.guild[0]
    m.bind(pointer, owner)
    for slots in ((), (0,), (9,), (0, 4, 8), (1, 3, 6, 9), tuple(range(10))):
        m.put(rows, bytes(3040))
        for ix in slots:
            buf = bytearray((ix*5 + j) & 255 for j in range(304))
            buf[0x129] = 1+ix
            m.put(rows+304*ix, buf)
        require(m.run("registered space", count, owner) == 10-len(slots), "Wrong empty count")
        for ordinal in (*range(11), 255):
            for dest in (0,output):
                m.put(output-16, b"\xA9"*336)
                got = m.run("registered ordinal", resolve, 0,ordinal,dest)
                wanted = rows + 304*slots[ordinal] if ordinal < len(slots) else 0
                require(got == wanted, "Physical slot mistaken for ordinal")
                packed = bytearray(b"\xA9"*336)
                if wanted and dest:
                    source = m.get(wanted, 304)
                    packed[16:21] = source[0x129:0x12E]
                    packed[21:45] = source[:24]
                    packed[48:312] = source[32:296]
                require(m.get(output-16,336) == packed, "Unexpected optional output range")
    for gap in (*range(50), None):
        m.put(owner+m.guild[1], bytes([1])*(50*304))
        if gap is not None:
            m.put(owner+m.guild[1]+304*gap+0x129, bytes(1))
        require(m.run("temporary space", room, owner) == (gap is not None), "Wrong temporary capacity")


def candidates(m):
    actor, state, table, members = (ARENA+n for n in (0x1000,0x10000,0x20000,0x21000))
    manager, session = ARENA+0x23000, ARENA+0x27000
    hunter, body, peer = ARENA+0x28000, ARENA+0x2A000, ARENA+0x30000
    other, aux = ARENA+0x40000, ARENA+0x50000
    for pc, dest in ((m.at(0xF98F08),manager), (m.at(0xF98E4C),manager), (m.at(0xF976B8),session), (m.at(0xF12214),session)):
        m.bind(pc, dest)
    m.put(actor+0xE28, u32(state))
    m.put(manager+0xAA8, u32(3))
    m.put(manager+0xA98, u32(0)+u32(hunter)+u32(0))
    m.put(manager+0x24, u32(0)+u32(peer))
    m.put(session+0x5A, bytes(1))
    m.put(hunter+0xE30, u32(body))
    m.put(peer+0xE28, u32(other))
    m.put(peer+0x3C78, u32(aux))
    m.put(aux+0x7CB, bytes(1))
    m.put(aux+0x7D0, bytes(2))
    m.put(body+0x33, b"\x01")
    stubs = {m.at(0xAF13E8): lambda *args: 1, m.at(0x66C874): lambda *args: 0}
    for primary in (True, False):
        for mask, option, enabled, same, index, denied, request in (
                (2, 0, 1, True, 1, False, True), (2, 1, 1, True, 1, False, True),
                (2, 1, 0, True, 1, False, True), (2, 1, 1, False, 1, False, True),
                (1, 1, 1, True, 1, False, True), (255, 1, 1, True, 1, False, True),
                (0, 0, 1, True, 1, False, True), (2, 0, 1, True, 8, False, True),
                (2, 1, 1, True, 1, True, True), (2, 1, 1, True, 1, False, False)):
            m.put(state, bytes(0x8000))
            m.put(state+0x34C, b"\x01")  # The alert helper takes its already-set return.
            m.put(state+0x14C, b"\x03")
            m.put(state+0x1B4, u32(128 if denied else 0))
            m.put(state+0x3E0, b"\x07")
            m.put(state+0xB04, u32(table))
            m.put(state+0xB08, u32(0x4567)+b"\x02\x03")
            m.put(table+20, u32(members if request else 0))
            m.put(members, u32(0x400)+u32(0x404 if enabled else 0))
            m.put(body+0x371, bytes([index]))
            for a in (body+9,other+0x27):
                m.put(a, bytes([3 if same else 2]))
            complete = bool(request and not denied)
            changed = complete and same and mask == 2 and (not primary or index != 8)
            expected = (1 if primary else 255) if changed else 7
            got = m.run("primary with filter stubs" if primary else "secondary", m.at(0x92A6BC) if primary else m.at(0x92A548),
                        actor, mask, option, stubs=stubs if primary else {})
            require(got == complete and m.get(state+0x3E0,1) == bytes([expected]), "Target gate mismatch")
            member = int(option and enabled)
            if complete:
                require(m.word(state+0xB08) == 0x400+4*member and m.get(state+0xB0C,2) == bytes([5,member])
                        and m.get(state+0xB94,2) == bytes([2,3]) and m.word(state+0xB98) == 0x4567 and
                        m.get(state+0x3E2,1) == m.get(state+0x1DC,1) == bytes([1]), "Group state mismatch")
            else:
                require(m.word(state+0xB08) == 0x4567, "Changed a denied request")


def retirement(m):
    owner, record = ARENA + 0x1000, ARENA + 0x4000
    catalog, ref, slot, data = (ARENA+n for n in (0x6000,0x7000,0x8000,0x9000))
    m.bind(m.at(0xF1A230), catalog)
    m.put(catalog+28, u32(ref))
    m.put(ref, u32(slot))
    m.put(slot+0x58, u32(data))
    for old in (0, 1, 2, 3, 4, 5, 255):
        for variant in (0, 91):
            for delay in (-3, 0, 123):
                m.put(record, bytes(64))
                m.put(record+2, bytes([7,variant]))
                m.put(record+8, bytes([old]))
                m.put(record+0x1C, struct.pack("<f", 17.5))
                m.put(data+2, struct.pack("<h",delay))
                expected = bytearray(m.get(record,64))
                if old not in (3,4):
                    expected[8] = 4
                    struct.pack_into("<f", expected, 0x1C, float(delay))
                m.run("spawn retirement",m.at(0x672864),owner,record)
                require(m.get(record,64) == expected and (m.at(0x6784B8) in m.trace) == (old not in (3,4)),
                        "Unverified retirement state")


def selectors(m):
    owner, state = ARENA + 0x1000, ARENA + 0x10000
    m.put(owner+0xE30, u32(state))
    m.put(owner+0xE28, u32(state))
    for ix in range(21):
        m.put(state+0x2FC, bytes(42))
        m.put(state+0x2FC+ix*2, h16(0xD9))
        for key in (0,0xBE,0xD9):
            for pc in (m.at(0xCE782C),m.at(0xCE782C)+4):
                require(m.run("selector membership",pc,owner,key) == (key == 0xD9 and ix<20), "Selector bounds")
    for value in (-1.5, 0, 0.01, 4):
        m.put(state+0x20C, struct.pack("<f", value))
        require(m.run("positive scalar",m.at(0x93EB04),owner) == (value>0), "Wrong stock predicate")
    for index in (0,1,2,30):
        flag = m.get(m.at(0xEE2C04)+20*index+2,1)[0]
        require(m.run("quantity bit",m.at(0x5CEBB0),owner,index) == bool(flag & 64), "Wrong quantity bit")


def flags(m):
    owner, rows, obj = ARENA + 0x1000, ARENA + 0x4000, ARENA + 0x7000
    for control in (0, 1, 2, 255):
        for guarded in (False, True):
            for linked in (0, 1, 2):
                m.put(owner, bytes(0x300))
                m.put(owner+0x1E4, u32(0xABCD0003))
                m.put(owner+0x1F4, u32(rows))
                m.put(owner+0xF0, u32(0x80004020))
                m.put(owner+0x228, u32(4 if guarded else 0))
                if linked:
                    m.put(owner+(0x30 if linked==1 else 0x1D0), u32(obj))
                for i in range(4):
                    m.put(rows+304*i+0x104, u32(obj+16*i))
                    m.put(rows+304*i+0x10C, u32(2 if i==1 else 0))
                    m.put(rows+304*i+0x110, u32(0xA5))
                    m.put(obj+16*i+4, u32(8 if i==2 else 0))
                m.run("effect override", m.at(0xC2CF0C), owner, control)
                expected = 0x80000020 | (0x40000 if control else 0) | (0x4000 if guarded or control!=1 else 0)
                require(m.word(owner+0xF0) == expected, "Group flag mismatch")
                for i in range(4):
                    on = control or i in (1,3) or (i == 2 and linked)
                    require(m.word(rows+304*i+0x110) == (0xA5 if on else 0x25), "Member flag mismatch")


def motion(m):
    owner, row = ARENA + 0x1000, ARENA + 0x4000
    handlers = {a: (lambda *args: 0) for a in (m.at(0xAF55C4),m.at(0xAF1CE0),m.at(0xAF54B4),m.at(0xB53CEC),m.at(0xB1B54C))}
    for first in (0x583,0xFFFF):
        for selector in (0,1,2):
            for high in range(4):
                for ordinal in range(2):
                    ix = int(first == 0xFFFF or selector != 0)
                    chosen = m.at(0xAF55C4) if high & 2 else m.at(0xAF1CE0) if high else m.at(0xAF54B4)
                    m.put(row, struct.pack("<III",first,high << 30,0) + struct.pack("<III",23,high << 30,0)
                          + u32(2) + bytes([ordinal,1-ordinal]) + h16(1))
                    got = m.run("motion dispatch with sink stubs",m.at(0xB0CFD0),owner,row,selector,4,stubs=handlers)
                    require(got == ix+1 and [e[0] for e in m.events] == [chosen, m.at(0xB1B54C) if ordinal==ix else m.at(0xB53CEC)]
                            and m.events[0][2] == (23 if ix else first), "Row, call order or flags changed")


def movement(m):
    obj = ARENA + 0x1000
    for value in (0, 0.5, 1, 2):
        start = (10, 13, -15)
        vector = (2, -6, 10)
        m.put(obj+0x14, struct.pack("<f",value))
        m.put(obj+0x100, struct.pack("<3f",*start))
        m.put(obj+0x140, struct.pack("<3f",*vector))
        m.run("linear movement", m.at(0x99471C), obj)
        require(m.get(obj+0x100,12) == struct.pack("<3f",*[a+value*b for a,b in zip(start, vector)]),
                "Linear position mismatch")
        m.put(obj+0x100, struct.pack("<3f",*start))
        accel = (4, 8, -2)
        m.put(obj+0x150, struct.pack("<3f",*accel))
        m.run("accelerated movement", m.at(0x994760), obj)
        require(m.get(obj+0x140,12) == struct.pack("<3f",*[a+value*b for a,b in zip(vector, accel)]),
                "Second velocity update mismatch")
        expect = [a + value*b + 0.5*value*value*c for a,b,c in zip(start, vector, accel)]
        require(m.get(obj+0x100,12) == struct.pack("<3f", *expect), "Accelerated position mismatch")


def queue(m):
    owner, p, table, desc, nodes = (ARENA+n for n in (0x1000,0x2000,0x3000,0x4000,0x5000))
    m.put(owner, bytes(0x50))
    m.put(owner+0x14, u32(p))
    m.put(p, u32(table))
    m.put(table+8, u32(3)+u32(0)+u32(table+0x50))
    m.put(table+0x50,b"".join(u32(nodes+i*0x20) for i in range(3)))
    m.put(nodes,bytes(0x60))
    for i in range(3):
        source, node = desc+32*i, nodes+32*i
        m.put(source, u32(i)+u32(46)+u32(23)+u32(0)+u32(0x1298))
        m.run("HUD nodes",m.at(0xACFA2C),owner,source)
        require(m.word(table+12) == i+1 and m.get(node,12) == m.get(source,12)
                and m.word(node+12) == source and m.word(source+12) == node
                and m.get(node+16,4) == bytes([0x98,0x12,3,1])
                and m.word(owner+12) == node and m.word(owner+16) == nodes, "Queue append mismatch")
        if i:
            require(m.word(node+20) == node-32 and m.word(node-32+24) == node, "Broken link")
    # No fourth call. The capacity precondition is mandatory.


def appearance(m):
    manager, table, person, body = (ARENA+n for n in (0x1000,0x4000,0x9000,0x10000))
    for row in (0, 2):
        for slot in (0, 6, 7):
            for status, mode, same in ((0,0,False),(1,0,True),(0,5,True),(2,5,False)):
                base = table + 0x20 + row*0x1B8
                m.put(manager+0xA68,u32(table))
                m.put(table+0xC+4*row,u32(person))
                m.put(person+0xE30,u32(body))
                m.put(body+0x30,bytes([mode]))
                m.put(body+0x93D2,bytes(2))
                m.put(body+0x93D8+slot,b"\xCC")
                m.put(base,bytes(0x1B8))
                m.put(base+slot,bytes([status]))
                m.put(base+0x108+4*slot,u32(0x135 if same else 0x130))
                change = status in (0,1) and (mode == 5 or not same)
                got = m.run("appearance request",m.at(0x647A5C),manager,row,slot,0x135)
                require(got == change and m.word(base+0x14+4*slot) == (0x135 if change else 0)
                        and m.get(base+slot,1) == bytes([2 if change else status])
                        and m.get(body+0x93D2,2) == h16(4 if slot>=7 and change else 0),
                        "Request gate mismatch")


def edit_lists(m, starts):
    lookup, remove, register = starts
    owner = ARENA + 0x1000
    saved, temp, picks = owner + m.guild[0], owner + m.guild[1], ARENA+0x130000
    empty = bytes(304)
    guard = b"\xCF"*16

    def row(i):
        data = bytearray((i*5+n)%256 for n in range(304))
        data[0x129] = i+1
        return bytes(data)

    for i in (*range(40),40,255,256):
        got = m.run("preset bounds",lookup,0,owner,i)
        require(got == (owner+0x12602+86*i if i<40 else 0), "Bad preset bound")
    for address_, count, kind in ((saved,10,0),(temp,50,1)):
        for skipped in ((),(0,), (1,5), (2,6,7), (count-1,)):
            for sparse in (False,True):
                initial = [row(i) if not sparse or i%3 else empty for i in range(count)]
                m.put(address_-16,guard+b"".join(initial)+guard)
                m.put(picks,b"".join(map(u32,skipped)))
                m.run("native deletion",remove,owner,len(skipped),picks,kind)
                rows = [data for i,data in enumerate(initial) if i not in skipped and data!=empty]
                target = guard+b"".join(rows)+empty*(count-len(rows))+guard
                require(m.get(address_-16,len(target)) == target, "Unexpected deletion order or extent")
    for filled in (0,7,8,9,10):
        for order in ((0,), (49,1,27), (3,2,1,0)):
            old = [row(i+60) if i<filled else empty for i in range(10)]
            reserve = [row(i) for i in range(50)]
            m.put(saved-16,guard + b"".join(old)+guard)
            m.put(temp-16,guard + b"".join(reserve)+guard)
            m.put(picks,b"".join(map(u32,order)))
            m.run("native registration",register,owner,len(order),picks)
            taken = order[:10-filled]
            expected = old[:filled]+[reserve[i] for i in taken]+[empty]*(10-filled-len(taken))
            left = [data for i,data in enumerate(reserve) if i not in taken] + [empty]*len(taken)
            require(m.get(saved-16,3072) == guard+b"".join(expected)+guard
                    and m.get(temp-16,15232) == guard+b"".join(left)+guard,
                    "Wrong registration order or overflow")


def reference(m):
    manager, resource = ARENA + 0x1000, ARENA + 0x11000
    table, callback = ARENA+0x25000, BASE
    m.put(manager, bytes(0xB000))
    m.bind(m.at(0x1037BA8),0)
    m.bind(m.at(0x1037C0C),0)
    m.put(resource, u32(table))
    m.put(table+4, u32(callback))
    stubs = {pc: (lambda *args: 0) for pc in (m.at(0xBF9A68),m.at(0x109074),callback)}
    for initial in (0, 1, 2, 5):
        m.put(resource+0x48,u32(initial))
        m.run("reference drop with service stubs",m.at(0xBFBED8),manager,resource,stubs=stubs)
        require(m.word(resource+0x48) == (initial-1) % (1<<32), "Wrong reference decrement")
        seq = [m.at(0xBF9A68),m.at(0x109074),callback] if initial == 1 else []
        require([e[0] for e in m.events] == seq, "Unverified zero transition")


def execute(image, region="jpn"):
    m = Replay(image, region)
    presets(m,(m.at(0xC033AC),m.at(0xC033D8),m.at(0xC04A60),m.at(0xC01F08),m.at(0xC00B9C)))
    lists(m,(m.at(0xA31E0C),m.at(0xC0BE9C),m.at(0xC05830),m.at(0xFB02A8)))
    edit_lists(m,(m.at(0xC003FC),m.at(0xC08A9C),m.at(0xC05948)))
    for case in (candidates, retirement, selectors, flags, motion, movement, queue, appearance, reference):
        case(m)
    return {"cases": dict(m.summary), "runs": sum(m.summary.values()), "scope": region.upper()+" synthetic ARM11"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", type=Path, required=True, help="unmodified regional update program")
    p.add_argument("--region", choices=("jpn", "usa", "eur"), default="jpn")
    a = p.parse_args()
    result = execute(read_image(a.image, a.region), a.region)
    recorded = json.loads((ROOT / "validation/native-replay.json").read_text(encoding="utf8"))
    recorded["scope"] = a.region.upper() + " synthetic ARM11"
    require(recorded == result, "Replay coverage changed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
