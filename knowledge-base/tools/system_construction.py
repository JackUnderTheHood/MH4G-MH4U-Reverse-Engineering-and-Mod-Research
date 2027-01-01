"""Follow the cSystem family from descriptor dispatch through allocation to a guarded return.

Only an isolated ARM guest runs here. The whole grant comes from two synthetic
buffers. Unknown services, exceptions and missing dependencies stop that path.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib

import class_runtime as cr
import resource_types as rt
from entry_match import BASE, REGIONS, RODATA
from native_index import require, address
from stock_flow import decode_arm

ONE = rt.ARENA + 0x18000
TWO = ONE + 0xd2000
STOP = 0x1400000
SENTINEL = 0x9b
WARM = 0x43


def family(rows):
    by_parent = defaultdict(list)
    for item in rows:
        by_parent[item["parent"]].append(item["class_name"])
    names, queue = set(), ["cSystem"]
    while queue:
        name = queue.pop()
        require(name not in names, "A system parent chain repeats")
        queue.extend(by_parent[name])
        names.add(name)
    return names


def prepare(region, image):
    """Run real registration groups before looking up the factory in the final table."""
    _, slots = cr.table_locations(image, region)
    m, rows, _ = cr.registrations(image, region, slots)
    selector = cr.bind_pool(m, image, rows)
    names = family(rows)
    return Bench(m, image, region, selector), rows, names


class Bench:
    def __init__(self, m, image, region, selector):
        self.m = m
        self.image = image
        self.selector = selector
        self.region = region
        self.ro, self.top = RODATA[REGIONS.index(region)]
        self.pages = set()
        self.original = m.get(m.low, STOP-m.low)
        self.saved = m.uc.context_save()
        self.reset()
        m.uc.hook_add(m.lib.UC_HOOK_MEM_WRITE, self.store)
        m.uc.hook_add(m.lib.UC_HOOK_MEM_READ, self.read_buffer,
                      begin=rt.ARENA+0x400, end=rt.STACK-0x4001)
        m.uc.hook_add(m.lib.UC_HOOK_MEM_INVALID, self.invalid)

    def reset(self):
        m = self.m
        m.uc.context_restore(self.saved)
        for a in self.pages:
            i = a - m.low
            m.uc.mem_write(a, self.original[i:i+4096])
        self.pages.clear()
        m.put(ONE-64, bytes([0xbc])*(rt.STACK-0x4000-ONE+64))
        m.touch = None
        m.stubs = {}
        self.start(0,0)

    def start(self, base, length):
        self.base, self.end = base, base + length
        self.changes, self.writes, self.faults = [], [], []
        self.bad = []

    def store(self, uc, _, addr, size, value, data):
        m = self.m
        if rt.STACK-0x4000 <= addr and addr+size <= rt.STACK+0x100:
            return
        if self.base <= addr and addr+size <= self.end:
            self.writes.append((uc.reg_read(m.a.UC_ARM_REG_PC), addr-self.base, size))
        elif m.low <= addr and addr+size <= STOP:
            self.pages.add(addr & ~4095)
            self.pages.add((addr+size-1) & ~4095)
            self.changes.append((uc.reg_read(m.a.UC_ARM_REG_PC),addr,size,value))
        else:
            self.bad.append(("write",addr,size))

    def read_buffer(self, uc, _, addr, size, value, data):
        if not self.base <= addr <= self.end-size:
            self.bad.append(("read",addr,size))

    def invalid(self, uc, access, addr, size, value, data):
        self.faults.append((access,addr,size))
        return False

    def invoke(self, start, argument):
        m, uc = self.m, self.m.uc
        a = m.a
        m.trace.clear()
        m.events.clear()
        m.halted = None
        uc.reg_write(a.UC_ARM_REG_CPSR, 0x13)
        for i, reg in enumerate(m.regs):
            uc.reg_write(reg, 0 if i else argument)
        uc.reg_write(a.UC_ARM_REG_SP, rt.STACK)
        uc.reg_write(a.UC_ARM_REG_LR, rt.RETURN)
        m.put(rt.STACK - 0x4000, bytes(0x4100))
        # Independent instruction bound even on heavily loaded hosts.
        uc.emu_start(start,rt.RETURN,timeout=30000000,count=160000)
        require(not m.halted and m.trace and m.trace[0] == start and
                uc.reg_read(a.UC_ARM_REG_PC)==rt.RETURN and uc.reg_read(a.UC_ARM_REG_SP)==rt.STACK,
                f"Transfer at {address(start)} did not return within bounds")
        return uc.reg_read(m.regs[0])

    def run(self, r, base, fill, grant=True, direct=None):
        m = self.m
        size = r["size"]
        require(base in (ONE,TWO) and 0 < size < TWO-ONE-128 and base+size+32 < rt.STACK-0x4000,
                "System object does not fit isolated buffers")
        if fill is not None:
            m.put(base-32, rt.GUARD*2 + bytes([fill])*size + rt.GUARD*2)
        table = m.word(r["descriptor"])
        factory = m.word(table+8)
        require(table == r["type_table"] and factory == r["factory"], "Factory slot changed")
        self.start(base,size)
        m.stubs = {} if direct else {rt.SERVICE+36:
                    lambda *_: base if grant and len(m.events)==1 else 0}
        problem = ""
        try:
            returned = self.invoke(direct or factory, base if direct else r["descriptor"])
        except m.lib.UcError as exc:
            if exc.errno == m.lib.UC_ERR_READ_UNMAPPED and len(self.faults)==1:
                problem = "unmapped read"
            elif exc.errno == m.lib.UC_ERR_EXCEPTION and not self.faults:
                problem = "CPU exception"
            else:
                raise
        except ValueError as exc:
            if str(exc) != "Unknown synthetic service":
                raise
            problem = "unmodeled service"
        require(not self.bad and m.get(base-32,32)==m.get(base+size,32)==rt.GUARD*2,
                f"Invalid system object boundary for {r['class_name']} {self.bad[:1]}")
        expected = (rt.SERVICE+36,rt.HEAP,size,16,int(r["type_id"],16))
        if not direct:
            require(m.events and m.events[0]==expected and self.selector in m.trace, "Wrong allocator")
        if problem:
            require(grant and not direct and m.trace, "Refusal or direct constructor failed")
            return dict(status=problem, last=m.trace[-1], steps=len(m.trace))
        require(not self.faults and len(m.events)==int(not direct), "Unexpected system dependency")
        if not grant:
            require(not returned and not self.changes and not self.writes, "Refused construction wrote state")
            return dict(status="refused", steps=len(m.trace))
        require(returned==base and self.writes, "Construction did not return the supplied buffer")
        coverage = bytearray(size)
        for pc,offset,width in self.writes:
            coverage[offset:offset+width] = bytes([1])*width
        published = [(addr,pc) for pc,addr,width,val in self.changes
                     if val==base and width==4 and m.word(addr)==base]
        vtable = m.word(base)
        require(self.ro <= vtable <= self.top-24 and vtable%4==0, "Bad final object table")
        getter = m.word(vtable+20)
        require(BASE <= getter <= m.end-8 and not getter%4, "Bad descriptor accessor")
        result = dict(status="returned", steps=len(m.trace), last=m.trace[-1], target=returned,
                      vtable=vtable, getter=getter, stores=len(self.writes), touched=sum(coverage),
                      mask=hashlib.sha256(coverage).hexdigest(), publish=published, trace=m.trace[:],
                      writes=self.writes, global_writes=len(self.changes), body=m.get(base,size))
        # Only the final dispatch counts. The temporary cSystem table cannot identify the subtype.
        self.start(base,size)
        m.stubs = {}
        require(self.invoke(getter,base)==r["descriptor"] and m.trace==[getter,getter+4] and
                not (self.writes or self.changes or self.bad or m.events), "Wrong final descriptor")
        return result

    def tail(self, r, result):
        """Admit only a direct unlinked jump on the success path after the service call."""
        path = result["trace"]
        first = path.index(rt.SERVICE+36) + 1
        for i in range(first, min(first+8,len(path)-1)):
            pc = path[i]
            if not r["factory"] <= pc < r["factory"]+0x50:
                break
            if path[i+1] == pc+4:
                continue
            dest = path[i+1]
            if decode_arm(pc,self.m.word(pc))==(dest,False) and self.m.word(pc)>>28 == 14:
                return pc,dest
            break
        return None,None

    def monitor(self, r, result):
        """Pick independent offsets from actual consumers. Sizes never select the field."""
        spots = {
            "sQuest": (0xad4c,0xad50,0xdd69,0xe571),
            "sGameControl": (0x2f0d,0x2fb1),
            "sUserData": (0xca2e4,0xca2e8)
        }
        observed = []
        for key in spots.get(r["class_name"],()):
            hits = [(pc,offset,width) for pc,offset,width in result["writes"] if offset<=key<offset+width]
            if hits:
                pc,offset,width = hits[-1]
                value = int.from_bytes(result["body"][offset:offset+width],"little")
                observed.append((key,pc,offset,width,value))
            else:
                observed.append((key,None,None,None,None))
        return observed

    def test(self, r):
        m = self.m
        name = r["class_name"]
        self.reset()
        deny = self.run(r,ONE,0x8e,False)
        cold = self.run(r,ONE,SENTINEL)
        out = dict(region=self.region, class_name=name, factory=r["factory"], status=cold["status"],
                   last=cold["last"], steps=cold["steps"], refused=deny["steps"])
        if cold["status"]!="returned":
            return out,[]
        branch,constructor = self.tail(r,cold)
        markers = {
            "sQuest": 0xdd69 if self.region=="jpn" else 0xe571,
            "sGameControl": 0x2f0d if self.region=="jpn" else 0x2fb1,
            "sUserData": 0xca2e4 if self.region=="jpn" else 0xca2e8
        }
        slots = cold["publish"]
        require(len(set(a for a,_ in slots))==len(slots)<=2,"Repeated system publication")
        if name in markers:
            require(len(slots)==1 and cold["body"][markers[name]]==0, "Missing publication or marker")
            m.put(ONE+markers[name], b"\x65")
        original = m.get(ONE,r["size"])
        failed = self.run(r,TWO,WARM,False)
        require(failed==deny and all(m.word(a)==ONE for a,_ in slots), "Warm refusal changed ownership")
        again = self.run(r,TWO,WARM)
        require(again["status"]=="returned" and original==m.get(ONE,r["size"]) and
                self.tail(r,again)==(branch,constructor), "Repeat request changed the first object or branch")
        keep = name=="sQuest"
        owner = ONE if keep else TWO
        require(all(m.word(a)==owner for a,_ in slots) and
                again["publish"]==([] if keep else slots) and
                ((cold["mask"]!=again["mask"])==keep), "Unexpected repeat construction")
        result = self.monitor(r,cold)
        traces = []
        if name in markers:
            mark = markers[name]
            require(again["body"][mark]==(WARM if keep else 0), "Unexpected result at the marker")
            traces += [(offset,"empty",pc,start,width,val) for offset,pc,start,width,val in result]
            traces += [(offset,"occupied",pc,start,width,val) for offset,pc,start,width,val in self.monitor(r,again)]
        if constructor:
            require(branch in cold["trace"] and constructor in cold["trace"],"Constructor not reached")
            if keep:
                self.quest_controls(r, cold, again, slots[0][0], constructor, markers[name])
            if slots:
                for a,_ in slots:
                    m.bind(a,0)
            direct = self.run(r,TWO,WARM,True,constructor)
            require(direct["status"]=="returned" and direct["mask"]==cold["mask"] and
                    direct["publish"]==slots and direct["vtable"]==cold["vtable"] and
                    direct["trace"]==cold["trace"][cold["trace"].index(constructor):],
                    "Direct constructor did not reproduce the complete suffix")
        self.reset()
        zero = self.run(r,ONE,0)
        for key in ("mask","trace","vtable","getter","publish","stores","global_writes"):
            require(cold[key]==zero[key],"Zero fill and sentinel diverged for "+name+" "+key)
        require(self.monitor(r,zero)==result and cold["getter"]==again["getter"] and
                cold["vtable"]==again["vtable"],"Final dispatch or initialized marker changed")
        out.update(vtable=cold["vtable"], getter=cold["getter"], branch=branch, constructor=constructor,
                   stores=cold["stores"], touched=cold["touched"], globals=cold["global_writes"],
                   second_steps=again["steps"], second_stores=again["stores"],
                   second_touched=again["touched"], second_globals=again["global_writes"],
                   repeat=("kept" if keep else "replaced") if slots else "no slot")
        for n,(addr,pc) in enumerate(slots,1):
            out["cell"+str(n)] = addr
            out["writer"+str(n)] = pc
        return out,traces

    def quest_controls(self, r, cold, again, cell, constructor, mark):
        m = self.m
        # A valid older instance is still installed. Re-enter on a separate prefilled buffer.
        foreign = self.run(r,TWO,WARM,True,constructor)
        require(m.word(cell)==ONE and foreign["mask"]==again["mask"] and
                foreign["body"][mark]==WARM and not foreign["publish"],"Foreign owner not preserved")
        # Keep the object's changed marker and pass the already registered receiver.
        same = self.run(r,ONE,None,True,constructor)
        require(m.word(cell)==ONE and same["mask"]==again["mask"] and
                same["body"][mark]==0x65 and not same["publish"],"Self case differs")
        # Keep the same receiver and clear only the published address.
        m.bind(cell,0)
        cleared = self.run(r,ONE,None,True,constructor)
        require(m.word(cell)==ONE and cleared["mask"]==cold["mask"] and
                cleared["body"][mark]==0 and cleared["publish"]==cold["publish"],"Null cell did not restore defaults")
        m.bind(cell,0)
        fresh = self.run(r,TWO,WARM)
        require(m.word(cell)==TWO and fresh["mask"]==cold["mask"] and
                fresh["trace"]==cold["trace"] and fresh["body"][mark]==0,
                "Clearing publication did not restore the original factory path")

def experiment(region, image):
    loaded, rows, names = prepare(region,image)
    original = loaded.m
    # Isolate activation of a type from all unrelated startup side effects.
    # Copy only reconstructed descriptors. No live process or captured RAM is involved.
    m = cr.Registration(image,region)
    for r in rows:
        desc = r["descriptor"]
        m.uc.mem_write(desc, original.get(desc,32))
    selector = cr.bind_pool(m,image,rows)
    bench = Bench(m,image,region,selector)
    outcomes, sites = [], []
    blocked = Counter()
    for r in rows:
        tag = r["class_name"]
        if tag not in names:
            continue
        if tag=="cSystem":
            bench.reset()
            require(bench.invoke(r["factory"],r["descriptor"])==0 and not m.events and
                    len(m.trace)==2,"The common system type now has a factory")
            continue
        actual, watched = bench.test(r)
        outcomes.append(actual)
        for offset,phase,pc,begin,width,value in watched:
            sites.append(dict(region=region,class_name=tag,phase=phase,offset=offset,
                              pc=pc,begin=begin,width=width,value=value))
        if actual["status"]!="returned":
            blocked[actual["status"]] += 1
            continue
        # Re-run every successful path with the entire registration pass still in scope.
        peer, observed = loaded.test(r)
        require(peer==actual and watched==observed, "Global startup dependencies changed " + tag)
    return outcomes,sites
