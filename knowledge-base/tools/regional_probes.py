"""Independent discriminating fixtures for regional CPU behavior.

Supply a private unmodified program. No file from a player or a running
emulator is needed. Helpers reached through stubs are outside the claim.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

from native_index import ROOT, records, require
from replay_native import ARENA, Replay, h16, u32
from stock_flow import BASE, REGIONS, decode_arm, read_image


def bits(v):
    return struct.unpack("<I", struct.pack("<f", v))[0]


class Machine(Replay):
    def __init__(self, image, region):
        super().__init__(image, region)
        self.start = {int(r["native_id"][4:]):int(r[region],16)
                      for r in records(ROOT / "regional/replay.tsv") if r["kind"] == "entry"}

    def branch(self, index, offset):
        pc = self.start[index]+offset
        b = decode_arm(pc, self.word(pc))
        require(b and BASE <= b[0] < self.end and b[0] % 4 == 0, "Unexpected helper transfer")
        return b[0]

    def floating(self, register=0):
        return self.uc.reg_read(self.a.UC_ARM_REG_S0 + register)

    def seed(self, f, g):
        self.uc.reg_write(self.a.UC_ARM_REG_S0, bits(f))
        self.uc.reg_write(self.a.UC_ARM_REG_S1, bits(g))


def integers(m):
    obj = ARENA + 0x20000
    sentinel = b"\xDA"*256
    for value in (0,1,2,3,0xFFFFFFFF,0x80000001):
        before = bytearray(sentinel)
        before[0xB0:0xB4] = u32(value)
        m.put(obj,before)
        m.run("toggle",m.start[19049],obj)
        before[0xB0:0xB4] = u32(value ^ 1)
        require(m.get(obj,256) == before, "Index toggle changed a neighbor")
        m.run("copy",m.start[19050],obj)
        before[0xD8:0xDC] = u32(value ^ 1)
        require(m.get(obj,256) == before, "Index snapshot changed a neighbor")
        before[8:12] = u32(value)
        m.put(obj,before)
        require(m.branch(12431,4) == m.start[471], "Different increment helper")
        result = m.run("retain",m.start[12431],obj)
        before[8:12] = u32((value+1) & 0xFFFFFFFF)
        require(m.start[471] in m.trace and m.get(obj,256) == before and
                result == (value+1) & 0xFFFFFFFF, "Unexpected retain counter")
    require(m.branch(19221,4) == m.start[24258], "Different completion helper")
    for flags in (0,1,2,3,4,5,8,0xFFFB,0xFFFF):
        m.put(obj+0x244,h16(4 ^ flags)+h16(flags)+h16(4 ^ flags))
        got = m.run("action flags",m.start[19221],obj)
        require(got == bool(flags & 4) and m.start[24258] in m.trace,"Wrong completion flag")
    for n in (0,1,2,127,128,254,255):
        for noise in (0,0xFFFFFF):
            m.put(obj+4,u32((n << 24) | noise))
            m.seed(-123.0,0.0)
            m.run("duration byte",m.start[26136],obj)
            require(m.floating() == bits(n), "Duration is not the high byte as a float")


def dispatch(m):
    obj, state = ARENA+0x30000, ARENA+0x50000
    m.put(obj+0xA29C,u32(state))
    for slot in (0,1):
        for kind, duration in enumerate((0,6600,4800,4200,3900,4800,0,0)):
            m.put(state+0x2C0,b"\xff"*4)
            m.put(state+0x2C0+slot*2,h16(kind))
            m.seed(-1.0,-2.0)
            m.run("duration by slot",m.start[19750],obj,slot)
            require(m.floating() == bits(duration), "Unexpected HUD duration")
    seen = set()
    for n in (*range(39),39,40,255,0xFFFFFFFF):
        v = m.run("ammunition categories",m.start[19634],obj,n)
        if n < 39:
            require(v not in seen, "Unexpected duplicate classification")
            seen.add(v)
        if n < 20:
            require(v == n, "Expected a direct category")
        elif n == 38:
            require(v == 41 and m.word(m.start[19634]+12+4*n) in m.trace, "Unexpected last category")
        elif n >= 39:
            require(v == 0 and m.word(m.start[19634]+12) in m.trace, "Unexpected default category")
        else:
            target = m.word(m.start[19634]+12+4*n)
            require(target in m.trace and 20 <= v <= 40 and v not in (30,36),
                    "Unexpected remapped category")


def harmless(*args):
    return 0


def camera(m):
    obj, buf = ARENA+0x62000, ARENA+0x63380
    helper = m.branch(21356,0x30)
    for active in (0,1,0xFF):
        before = bytearray(range(176))
        before[0x9A] = active
        m.put(buf,before)
        m.run("camera restore with transition stub",m.start[21356],obj,stubs={helper: harmless})
        if active:
            before[:12] = before[0x60:0x6C]
            before[12:16] = bytes(4)
            before[16:28] = before[0x70:0x7C]
            before[28:32] = bytes(4)
            before[0x34:0x38] = before[0x8C:0x90]
            before[0x98] = before[0x9A] = 0
        require(m.get(buf,176) == before and len(m.events) == bool(active), "Camera field restore")


def vertex(m):
    owner, row = ARENA+0x69000, ARENA+0x70000
    release, submit = m.branch(18855,0x1C), m.branch(18855,0x3C)
    for active in (0,1):
        for count in (0,1,5,103):
            m.put(row+0x24,u32(3))
            m.put(row+0x1C,u32(count))
            m.put(owner+12,u32(row if active else 0))
            m.put(owner+24,u32(owner+64))
            m.run("vertex close with service stubs",m.start[18855],owner,0,row,
                  stubs={release:harmless,submit:harmless})
            wanted = ([(release,row,0xFFFFFFFF)] if active else []) + (
                [(submit,owner+64,80*count)] if count else [])
            require([event[:3] for event in m.events] == wanted, "Vertex service arguments")


def parent(m):
    obj, service, table = ARENA+0x74000, ARENA+0x75000, ARENA+0x76000
    clear, find = m.branch(12291,4), m.branch(12291,16)
    for selected in (obj, obj+0x300):
        m.put(service,u32(table))
        m.put(table+0x38,u32(BASE))
        result = m.run("release routing with stubs",m.start[12291],obj,
                       stubs={clear:lambda *a:selected, find:lambda *a:service, BASE:lambda *a:33})
        require([r[0] for r in m.events] == [clear, find, BASE] and m.events[0][1] == obj
                and m.events[-1][1:3] == (service,selected) and result == 33, "Wrong release receiver")


def equipment(m):
    owner, record = ARENA + 0x84000, ARENA + 0x88000
    visits = [m.branch(17690, offset) for offset in (0x38,0x44,0x4C,0x58,0x5C,0x80)]
    for prior in (0,1,12,255):
        data = bytearray(b"\xAC"*8192)
        data[0x41] = prior
        m.put(record,data)
        m.run("equipment first use with stubs",m.start[17690],owner,record,
              stubs={p:harmless for p in visits})
        if not prior:
            data[0x41] = 12
            data[0x1D64] = 1
            data[0x1D6C:0x1D70] = u32(0)
            data[0x1D8C:0x1D90] = u32(1)
            data[0x1164] = 0
            data[0x2D] = 4
            data[0x1194:0x1196] = h16(0)
            data[0x119E:0x11A0] = h16(2)
        require([r[0] for r in m.events] == (visits if not prior else []) and m.get(record,8192) == data,
                "Unexpected first-use writes")


def guard(m):
    obj, table, state = ARENA+0x90000, ARENA+0x94000, ARENA+0x95000
    m.put(obj,u32(table))
    m.put(table+0x84,u32(BASE))
    m.put(obj+0xE30,u32(state))
    crossed = m.branch(22935,0x80)
    require(crossed == m.start[19309] == m.branch(22935,0xD0), "Crossing wrapper changed")
    threshold = m.branch(19309,8)
    ready, enable, clear = [m.branch(22935,off) for off in (0x5C,0xA8,0xF8)]
    for stage in (0,1,2):
        for matches in (False,True):
            for end in (-1.0,0.0,4.0):
                for permit in (0,1):
                    m.put(state,bytes(7)+bytes([stage])+bytes(8))
                    m.seed(2.0,end)
                    observed = []

                    def predicate(cpu, owner, mode, a, b):
                        observed.append((owner,mode,a,b,cpu.floating()))
                        return permit
                    m.run("guard intervals with service stubs",m.start[22935],obj,68,stubs={
                        BASE:lambda *args: 68 if matches else 1, threshold:predicate,
                        ready:lambda *args:permit, enable:harmless, clear:harmless})
                    consult = matches and (stage == 0 or (stage == 1 and end >= 0.0))
                    expected = [(obj,1 if stage else 6,0,0,bits(end if stage else 2.0))] if consult else []
                    predicate_site = threshold if consult else ready
                    events = [BASE]
                    if matches and stage <= 1:
                        events.append(predicate_site)
                        if permit:
                            events += [clear if stage else enable]*2
                    require(observed == expected and [r[0] for r in m.events] == events,
                            "Wrong guard service routing")
                    if len(events) == 4:
                        require([v[1:3] for v in m.events[-2:]] == [(obj,16),(obj,8192)], "Wrong mask requests")
                    require(m.get(state+7,1)[0] == stage + int(len(events) == 4), "Unexpected stage")


def negative_layout(m):
    """Plant live bytes only at the two offsets for the other region family."""
    owner = ARENA+0x1000
    saved, temp = m.guild
    shift = 4 if saved == 0xDD00 else -4
    for offset, count, key, label, empty, full in (
        (saved,10,22001,"registered offset control",10,0),
        (temp,50,21866,"temporary offset control",1,0),
    ):
        m.put(owner+offset-8,bytes(304*count+16))
        for i in range(count):
            m.put(owner+offset+304*i+0x129+shift,b"\1")
        require(m.run(label,m.start[key],owner) == empty, "Wrong prefix recognized")
        for i in range(count):
            m.put(owner+offset+304*i+0x129,b"\1")
        require(m.run(label,m.start[key],owner) == full, "Expected prefix ignored")


def incoming(m):
    """The hooked return is in a separate leaf inside a larger indexed interval."""
    owner, receiver = ARENA + 0x1000, ARENA + 0x120000
    entry = m.at(0xA0518C)
    slot = m.at(0xFB02A8)
    require(m.word(entry+0x50) == slot, "Different owner pointer")
    m.bind(slot,owner)
    for occupied in ((), (0,), (49,), (1,2,8,21,42), tuple(range(50))):
        m.put(owner+m.guild[1],bytes(50*304))
        for i in occupied:
            m.put(owner+m.guild[1]+304*i+0x129,b"\x90")
        m.put(receiver,b"\xA5"*64)
        actual = m.run("receive free count",entry,receiver)
        expected = 50-len(occupied)
        require(actual == expected and entry+72 in m.trace and
                m.get(receiver,64) == b"\xA5"*16 + u32(expected) + b"\xA5"*44, "Receive count extent")


def glyph(m):
    obj, ref, rows = ARENA+0x65000, ARENA+0x66000, ARENA+0x67000
    m.put(obj+0x64,u32(ref))
    m.put(ref+0x1C,u32(rows))
    for size in (1,2,5,10):
        m.put(ref+8,u32(size))
        data = {17+3*i:u32(17+3*i)+bytes([11+i])*16 for i in range(size)}
        m.put(rows,b"".join(data.values()))
        for key in (*data,0,16,18,21,255):
            m.put(obj+0x68,b"\xa9"*24)
            ptr = m.run("glyph search",m.start[2481],obj,key)
            require(ptr == obj+0x68 and m.get(ptr,24) == data.get(key,b"\xa9"*20)+b"\xa9"*4,
                    "Glyph selection or missing-character fallback")


def appraisal(m):
    obj, row = ARENA+0x22000, ARENA+0x50000
    base = 0xDC1C if m.guild[0] == 0xDD00 else 0xE424
    count = base+0x12C
    helper = m.start[18670]
    require(m.word(helper+0x98) == m.at(0xEE2C04), "Different item table")
    m.bind(m.word(helper+0x94),obj)
    for item in (1,36):
        allowed = bool(m.get(m.at(0xEE2C04)+item*20+2,1)[0] & 16)
        require(allowed == (item == 36), "Unexpected item flags")
        for units in (-1,0,1,3):
            before = h16(item)+h16(units & 65535)
            m.put(row,before+b"\xB0"*4)
            m.put(obj+base-4,b"\xa6"*0x140)
            m.put(obj+count,h16(2))
            expected = bytearray(m.get(obj+base-4,0x140))
            if allowed:
                add = max(0,units)
                expected[8:8+2*add] = h16(item)*add
                expected[0x130:0x132] = h16(2+add)
            m.run("appraisal stage",helper,0,row)
            require(m.get(obj+base-4,0x140) == expected and
                    m.get(row,8) == (bytes(4) if allowed else before)+b"\xB0"*4,
                    "Item count, stage or consumption differs")


def collision(m):
    """Grant one isolated guest data page for the singleton, check every changed byte."""
    obj = ARENA+0xA0000
    ctor = m.start[21232]
    helper, published = m.branch(21232,4), m.word(ctor+0x70)
    page = published & ~4095
    require(page > m.end and published % 4 == 0 and m.word(ctor+0x74) == 0x2834, "Bad manager slot")
    uc, u = m.uc, m.lib
    initial = m.get(page,4096)
    uc.mem_protect(page,4096,u.UC_PROT_READ | u.UC_PROT_WRITE)
    try:
        for value in (0x5A,0xC7):
            wanted = bytearray([value])*0x2840
            m.put(obj,wanted)
            wanted[:4] = u32(m.word(ctor+0x6C))
            wanted[0x2028:0x2032] = bytes(10)
            wanted[0x2834:0x2838] = bytes(4)
            for i in range(64):
                wanted[0x2034+i*32] = 0
            m.run("collision manager with allocation stub",ctor,stubs={helper:lambda *a:obj})
            published_page = bytearray(initial)
            off = published-page
            published_page[off:off+4] = u32(obj)
            require(m.get(obj,len(wanted)) == wanted and m.get(page,4096) == published_page,
                    "Initialization changed other bytes")
    finally:
        uc.mem_write(page,initial)
        uc.mem_protect(page,4096,u.UC_PROT_READ | u.UC_PROT_EXEC)


def duplicate(m):
    owner, candidate = ARENA+0x1000, ARENA+0x108000
    registered, temp = m.guild
    helper = m.branch(21850,0x30)
    for base, count in ((registered,10),(temp,50)):
        for slot in (0, count-1, count):
            for occupied in (False,True):
                for difference in (-1,0,7):
                    m.put(owner+registered,bytes(11*304))
                    m.put(owner+temp,bytes(51*304))
                    row = bytearray(304)
                    row[0x18:0x20] = bytes(range(11,19))
                    row[0x129] = int(occupied)
                    m.put(base+owner+slot*304,row)
                    if difference >= 0:
                        row[0x18+difference] ^= 1
                    row[0x128:0x12B] = bytes((75,11,1))
                    m.put(candidate,row)
                    allow = not (occupied and slot < count and difference < 0)
                    result = m.run("guild identity with preparation stub",m.start[21850],owner,candidate,
                                   stubs={helper:harmless})
                    row[0x129:0x12B] = bytes((75,0))
                    require(result == allow and m.get(candidate,304) == row and len(m.events) == 1 and
                            m.events[0][1:4] == (owner,candidate+0x20,candidate+0x12B),
                            "Identity compare or preparation differs")
    require(m.run("guild null input",m.start[21850],owner,0,stubs={helper:harmless}) == 0
            and not m.events, "Missing candidate was accepted")


def execute(image, region):
    m = Machine(image,region)
    for case in (integers, dispatch, camera, vertex, parent, equipment, guard, negative_layout, incoming,
                 glyph, appraisal, collision, duplicate):
        case(m)
    return {"cases":dict(m.summary), "runs":sum(m.summary.values())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image",type=Path,required=True)
    p.add_argument("--region",choices=REGIONS,required=True)
    a = p.parse_args()
    actual = execute(read_image(a.image,a.region),a.region)
    expected = json.loads((ROOT / "validation/regional-probes.json").read_text(encoding="utf8"))
    require(actual == expected[a.region], "Unexpected regional cases")
    print(a.region, json.dumps(actual,sort_keys=True))


if __name__ == "__main__":
    main()
