"""Recover the startup reader, type registrations and factory requests in one stock image.

No Japanese names table, regional matches or saved test answers enter this walk.
Addresses always identify physical bytes. The low bit is carried separately at dispatch.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import bisect
import re
import zlib

from native_index import require, address
import entry_match as engine
from entry_match import BASE, REGIONS, RODATA, TEXT_END
import resource_types as rt
from stock_flow import decode_arm

BLOCK = 0x04001000
CAPACITY = 0x100000


def word(b, pc):
    return engine.U32.unpack_from(b, pc - BASE)[0]


def table_locations(image, region):
    """Find the upper-limit literal by its own PC-relative relationship to the read-only end."""
    r = REGIONS.index(region)
    ro, top = RODATA[r]
    end = TEXT_END[r]
    hits = [BASE + i*4 for i, v in enumerate(engine.words(image[:end-BASE]))
            if v + BASE + i*4 - 20 == top]
    require(len(hits) == 1, "Missing or repeated reference to the end of the startup table")
    cell = hits[0]
    reader = cell - 32
    first = cell - 24 + word(image, cell - 4)
    require(BASE <= reader and ro <= first < top and not first % 4 and top-first <= 4096,
            "Invalid startup table range")
    slots = [(pc, (pc + word(image, pc)) & 0xffffffff) for pc in range(first, top, 4)]
    require(all(BASE <= tag < end and tag % 4 != 2 for _, tag in slots) and
            len({tag & ~1 for _, tag in slots}) == len(slots), "Invalid or repeated startup entry")
    return reader, slots


def begin(m, addr, r0=0, limit=15000):
    """Start with a fixed synthetic stack. A controlled first write may stop a grant test."""
    uc, a = m.uc, m.a
    m.trace.clear()
    m.events.clear()
    m.halted = None
    uc.reg_write(a.UC_ARM_REG_CPSR, 0x13)
    for i, reg in enumerate(m.regs):
        uc.reg_write(reg, 0 if i else r0)
    uc.reg_write(a.UC_ARM_REG_SP, rt.STACK)
    uc.reg_write(a.UC_ARM_REG_LR, rt.RETURN)
    m.put(rt.STACK - 0x4000, bytes(0x4100))
    uc.emu_start(addr, rt.RETURN, timeout=5000000, count=limit)
    require(m.halted is None and m.trace and m.trace[0] == addr & ~1, "Unexpected startup transfer")
    if getattr(m, "touch", None) is None:
        require(uc.reg_read(a.UC_ARM_REG_PC) == rt.RETURN and uc.reg_read(a.UC_ARM_REG_SP) == rt.STACK,
                f"Startup or factory call did not return within bounds at {address(addr)}")
    return uc.reg_read(m.regs[0])


class Walk(rt.Replay):
    """Let the Thumb code calculate every address and enter its target. Intercept before the body."""

    def _visit(self, uc, pc, size, _):
        self.trace.append(pc)
        a = self.a
        thumb = int(bool(uc.reg_read(a.UC_ARM_REG_CPSR) & 32))
        if self.start <= pc < self.start + 26:
            require(thumb and size == 2, "Startup reader changed mode")
            return
        link = uc.reg_read(a.UC_ARM_REG_LR)
        tag = pc | thumb
        require(link == self.start + 19 and uc.reg_read(self.regs[0]) == tag,
                "Mismatch at indirect startup call")
        self.targets.append((uc.reg_read(self.regs[4]), tag))
        uc.reg_write(a.UC_ARM_REG_PC, link)

    def run_slots(self, start):
        self.start = start
        self.targets = []
        begin(self, start | 1)
        require(len(self.trace) == 9 + 7*len(self.targets), "Startup loop shape")
        return self.targets


def walk(image, region):
    reader, slots = table_locations(image, region)
    m = Walk(image, region)
    require(m.run_slots(reader) == slots, "Relative startup addresses or tags changed")
    # Replay the original reader against short synthetic lists in guest memory.
    a = rt.ARENA + 0x400
    arm = next(v for _,v in slots if not v & 1)
    thumb = next(v for _,v in slots if v & 1)
    cases = ((), (arm,), (thumb,), (thumb, arm, thumb), (arm, thumb, arm))
    for tags in cases:
        m.uc.mem_write(reader+28, rt.u32(a-reader-8) + rt.u32(a+4*len(tags)-reader-12))
        m.put(a, b"".join(rt.u32((p-a-i*4) & 0xffffffff) for i,p in enumerate(tags)))
        expected = [(a+i*4, p) for i,p in enumerate(tags)]
        require(m.run_slots(reader) == expected, "Synthetic startup walk changed")
    return reader, slots


def registrar(image, region):
    """Use the archive tag identities to find a common target without an address table."""
    tools = rt.class_labels(image, rt.kinds(region))
    targets = {rt.initializer(lambda p: word(image,p), pc)[2] for _,pc in tools.values()}
    require(len(targets) == 1, "Resource initialization calls disagree")
    return targets.pop()


def call_groups(image, region, slots, target):
    addresses = sorted(v for _,v in slots if not v & 1)
    by_start = defaultdict(list)
    for i in range(0, TEXT_END[REGIONS.index(region)] - BASE, 4):
        if image[i+3] & 15 != 11:
            continue
        pc = BASE+i
        if decode_arm(pc, word(image,pc)) != (target,True):
            continue
        loc = bisect.bisect_right(addresses, pc) - 1
        require(loc >= 0 and image[i+3] == 0xeb, "Unexpected registration call")
        by_start[addresses[loc]].append(pc)
    return by_start


class Registration(rt.Types):
    """Read registers, stack parameters and the descriptor at the actual registrar return."""

    def __init__(self, image, region):
        super().__init__(image, region)
        self.low = (RODATA[REGIONS.index(region)][1] + 4095) & ~4095
        self.uc.mem_protect(self.low, self.hi-self.low, self.lib.UC_PROT_READ | self.lib.UC_PROT_WRITE)
        self.registrar = registrar(image, region)
        self.leave = None
        self.log = []
        self.returned = []
        self.touch = None

    def _visit(self, uc, pc, size, data):
        if pc == self.registrar:
            require(self.leave is None, "Nested registration")
            sp = uc.reg_read(self.a.UC_ARM_REG_SP)
            self.leave = uc.reg_read(self.a.UC_ARM_REG_LR)
            args = [uc.reg_read(r) for r in self.regs[:4]]
            self.log.append((self.leave-4, *args, *(self.word(sp+i*4) for i in range(3))))
        if pc == self.leave:
            ptr = uc.reg_read(self.regs[0])
            require(ptr == self.log[-1][1] and self.low <= ptr <= 0x01400000-32 and not ptr%4,
                    "Registrar did not return the descriptor")
            self.returned.append([self.word(ptr+4*i) for i in range(8)])
            self.leave = None
        super()._visit(uc, pc, size, data)


def registrations(image, region, slots):
    m = Registration(image, region)
    groups = call_groups(image, region, slots, m.registrar)
    lo, hi = RODATA[REGIONS.index(region)]
    rows = []
    counts = []
    for index, (slot, start) in enumerate(slots):
        if start not in groups:
            counts.append(0)
            continue
        sites = groups.pop(start)
        counts.append(len(sites))
        m.log.clear()
        m.returned.clear()
        # One initializer builds an array of 2,048 elements after registering its type.
        begin(m, start, limit=100000)
        require([e[0] for e in m.log] == sites and len(m.returned) == len(sites) and m.leave is None,
                "An initialization group omitted, repeated or changed a registration")
        for k, (args, state) in enumerate(zip(m.log, m.returned, strict=True)):
            pc, desc, name, parent, size, preset, flags, selector = args
            title = m.get(name,128).partition(b"\0")[0]
            require(BASE <= name < m.end and re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_:]{0,126}",title),
                    "Expected an inline type identifier")
            code = (~zlib.crc32(title)) & 0x7fffffff
            require(not preset and not selector and 0 <= flags < 8 and 0 < size < CAPACITY and
                    state[1] == name and state[2] == state[5] == 0 and (not parent or state[4] == parent)
                    and state[6] == (size | selector << 23 | flags << 29) and state[7] == code,
                    "Unexpected registration inputs or descriptor")
            table = m.word(desc)
            require(lo <= table <= hi-12 and not table%4 and lo <= state[0] < hi and state[0] != table,
                    "The type table must change after the registration helper returns")
            unused, gap, target = (m.word(table+d) for d in (0,4,8))
            require(all(BASE <= x < m.end-4 and not x%4 for x in (target,unused)) and not gap and
                    m.word(unused) == 0xe12fff1e, "Unexpected descriptor dispatch")
            rows.append(dict(index=index, ordinal=k, initializer=start, instructions=len(m.trace), call=pc,
                             descriptor=desc, class_name=title.decode("ascii"), name_address=name,
                             type_id=f"{code:08X}", parent_descriptor=state[4], parent_input=parent,
                             size=size, selector=selector, flags=flags, return_table=state[0], type_table=table,
                             factory=target, early_child=state[3]))
    require(not groups and len(m.seen) == len(rows), "Incomplete call census")
    verify_chains(m, rows)
    return m, rows, counts


def verify_chains(m, rows):
    """Check the actual two linked lists against independently grouped registration events."""
    by_desc = {r["descriptor"]:r for r in rows}
    require(len(by_desc) == len(rows), "Repeated descriptor")
    parent_heads = defaultdict(list)
    by_bucket = defaultdict(list)
    for r in rows:
        p = r["descriptor"]
        d = r["parent_descriptor"]
        r["parent"] = by_desc[d]["class_name"] if d in by_desc else ""
        require(bool(r["parent"]) == bool(r["parent_input"]) and
                m.word(p) == r["type_table"] and m.word(p+4) == r["name_address"] and
                m.word(p+16) == d and m.word(p+24) == (r["size"] | r["selector"]<<23 | r["flags"]<<29) and
                m.word(p+28) == int(r["type_id"],16), "A type identity changed after initialization")
        require(r["early_child"] == (parent_heads[p][0] if parent_heads[p] else 0),
                "Pre-existing child link differs")
        parent_heads[d].append(p)
        by_bucket[int(r["type_id"],16) & 255].append(p)
    for d, children in parent_heads.items():
        if children:
            require(m.word(d+12) == children[0], "Wrong first child")
        for child, peer in zip(children, children[1:]+[0]):
            require(m.word(child+8) == peer, "Wrong next sibling")
    require(all(parent_heads[d] or not m.word(d+12) for d in by_desc), "Unexpected child")
    for items in by_bucket.values():
        for p, other in zip(items, items[1:]+[0]):
            require(m.word(p+20) == other, "Wrong next type in bucket")
    # Discover the lookup array from the registrar and test all heads, including empty buckets.
    array = m.literal(m.registrar+0xbc)
    for k in range(256):
        require(m.word(array+4*k) == (by_bucket[k] or [0])[0], "Type bucket head changed")


def bind_pool(m, image, rows):
    """Locate the common selector and give each index a different synthetic heap handle."""
    refs = Counter(decode_arm(r["factory"]+16, word(image,r["factory"]+16)) for r in rows)
    (selector, link), count = refs.most_common(1)[0]
    require(link and count*5 > 4*len(rows), "Missing common heap selector")
    pool = m.literal(selector+4)
    require(m.hi <= pool <= 0x01400000-256, "Heap handles must be staged outside the image")
    for k in range(64):
        m.bind(pool+4*k, rt.HEAP+4*k)
        m.put(rt.HEAP+4*k, rt.u32(rt.HEAP+0x200))
    m.put(rt.HEAP+0x200, b"".join(rt.u32(rt.SERVICE+4*i) for i in range(64)))
    m.uc.mem_map(BLOCK, CAPACITY, m.lib.UC_PROT_READ | m.lib.UC_PROT_WRITE)

    def first_touch(uc, access, addr, size, value, _):
        require(m.touch is None, "Repeated write at the stop point")
        m.touch = addr-BLOCK, size, uc.reg_read(m.a.UC_ARM_REG_PC)
        uc.emu_stop()

    m.uc.hook_add(m.lib.UC_HOOK_MEM_WRITE, first_touch, begin=BLOCK, end=BLOCK+CAPACITY-1)
    return selector


def factory_runs(m, image, rows):
    selector = bind_pool(m, image, rows)
    for r in rows:
        start = r["factory"]
        root = not r["parent_input"]
        service = rt.SERVICE + (32 if root else 36)
        handle = rt.HEAP + (4 if root else r["selector"]*4)
        def drive(result):
            m.touch = None
            m.stubs = {service:lambda *_:result}
            return begin(m, start, r["descriptor"])

        value = drive(0)
        require(not value and not m.touch, "A refusal returned an object or touched the grant buffer")
        r.update(outcome="null", request="", first_offset="", first_bytes="", first_pc="")
        if not m.events:
            require(len(m.trace) == 2, "Unclassified refusal")
            require(drive(BLOCK) == 0 and not m.events and not m.touch and len(m.trace) == 2, "Null method drift")
            continue

        def request():
            require(len(m.events) == 1 and m.events[0][:4] == (service, handle, r["size"],16) and
                    ((selector not in m.trace) if root else
                     (selector in m.trace and m.events[0][-1] == int(r["type_id"],16))),
                    "Allocation route, heap index, size, alignment or class key mismatch")
            return m.trace[m.trace.index(service)-1]

        site = request()
        drive(BLOCK)
        require(request() == site and m.touch is not None, "The grant missed the first object write")
        delta, width, pc = m.touch
        require(0 <= delta < delta+width <= r["size"] and BASE <= pc < m.end, "First write not in bounds")
        r.update(outcome="base" if root else "tagged", request=site,
                 first_offset=delta, first_bytes=width, first_pc=pc)
    return selector



def field_controls(image, region, registrar_pc, selector):
    """Vary flag bits and pool independently. Reuse no game object or real allocation."""
    m = Registration(image,region)
    require(m.registrar == registrar_pc, "Registrar rediscovery failed")
    m.registrar = None
    pool = m.literal(selector+4)
    require(m.hi <= pool <= 0x01400000-256, "Selector table outside test globals")
    for k in range(64):
        m.bind(pool+4*k, rt.HEAP+4*k)
    parent = rt.ARENA + 0x3000
    count = 0
    for flags in range(8):
        for idx in (0, 1, 2, 15, 16, 31, 32, 63):
            desc = parent + 256*(count+1)
            ptr = desc+128
            label = f"TestUnit{flags:02d}_{idx:02d}".encode("ascii")
            m.put(ptr,label + bytes(1))
            amount = 0x100+4*count
            preset = (0x12340000+count) if count&1 else 0
            m.put(desc,bytes(0x40))
            result = m.run("register synthetic descriptor", registrar_pc,
                           desc,ptr,parent,amount,stack=(preset,flags,idx))
            require(result == desc and m.word(desc+16) == parent and
                    m.word(desc+24) == amount | (idx<<23) | (flags<<29) and
                    m.word(desc+28) == (preset or (~zlib.crc32(label) & 0x7fffffff)),
                    "Packed descriptor or explicit key changed")
            require(m.run("select synthetic pool", selector,desc) == rt.HEAP+4*idx,
                    "Flags or object size affected heap choice")
            count += 1
    require(count == 64 and m.word(parent+12) == parent+256 and
            all(m.word(parent+256*i+8) == parent+256*(i+1) for i in range(1,count)) and
            not m.word(parent+256*count+8), "Child and sibling order")


def survey(region, image):
    reader, slots = walk(image, region)
    m, rows, counts = registrations(image, region, slots)
    selector = factory_runs(m, image, rows)
    field_controls(image, region, m.registrar, selector)
    return reader, m.registrar, selector, slots, counts, rows
