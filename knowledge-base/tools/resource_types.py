"""Recover stock class dispatch for observed and registered resource types in one region.

Only type metadata is emitted. Executed addresses come from the supplied,
hash-checked program. The structural function index is used afterwards.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
import zlib

from native_index import ROOT, require, address, records
from replay_native import Replay, ARENA, STACK, RETURN, u32
from stock_flow import BASE, REGIONS, decode_arm, read_image

HERE = ROOT / "formats"
HEAD = ("region type_id population signature suffix class_name initializer registration descriptor parent "
        "size type_table factory vtable delete type_getter suffix_getter read first_stream slot_3c").split()
HEAP = ARENA
INSTANCE = ARENA+0x2000
STREAM = ARENA+0x8000
TEMP = ARENA+0x10000
SERVICE = ARENA-0x4000
TRAP = SERVICE+0x200
GUARD = b"\xA7"*16


def kinds(region):
    found = {int(r["container"],16):r["signature"] for r in records(HERE/"catalog.tsv")
             if r["region"] == region and not r["container"].startswith(".")}
    require(len(found) == 43,"Unexpected archive inventory")
    return found


def class_labels(data,types):
    labels = {}
    for m in re.finditer(rb"(?<![a-zA-Z0-9_:])r[A-Za-z0-9_]{2,78}\x00",data):
        name = m[0][:-1]
        key = (~zlib.crc32(name)) & 0x7FFFFFFF
        if key in types:
            require(key not in labels,"Ambiguous class tag")
            labels[key] = name.decode("ascii"),BASE+m.start()
    require(set(labels) == set(types),"Missing class tag")
    return labels


def references(read,pos):
    for pc in range(pos-4,pos-1028,-4):
        w = read(pc)
        if w & 0xFFFFF000 == 0xE28F1000:
            rotation = 2*((w>>8)&15)
            low = w&255
            value = ((low >> rotation) | (low << (32-rotation))) & 0xFFFFFFFF
            if pc+8+value == pos:
                yield pc


def initializer(read,pos):
    """Find an address materialization, the following call and a preceding stack save."""
    refs = list(references(read,pos))
    require(len(refs) == 1,"Expected one local class reference")
    pc = refs[0]
    start = next((p for p in range(pc,pc-512,-4)
                  if read(p) == 0xE52DE004 or read(p)&0xFFFF4000 == 0xE92D4000),None)
    call = next((p for p in range(pc,pc+44,4) if read(p)>>24 == 0xEB),None)
    require(start and call,"Missing initialization edges")
    return start,call,decode_arm(call,read(call))[0]


class Types(Replay):
    """Fresh ARM11 instance with zero-filled scratch for the program's uninitialized globals."""

    def __init__(self,image,region):
        super().__init__(image,region)
        self.hi = BASE+((len(image)+4095)&~4095)
        self.uc.mem_map(self.hi,0x01400000-self.hi,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.uc.mem_map(SERVICE,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_EXEC)
        self.registrar = None
        self.seen = {}
        self.intercept = False
        self.stop = None

    def _visit(self,uc,pc,size,opaque):
        if pc == self.registrar:
            desc,name,parent,amount = (uc.reg_read(r) for r in self.regs[:4])
            require(name not in self.seen,"Repeated registration")
            self.seen[name] = (desc,parent,amount,uc.reg_read(self.a.UC_ARM_REG_LR)-4)
        if self.intercept and TRAP <= pc < TRAP+0x100:
            self.stop = pc-TRAP,tuple(uc.reg_read(r) for r in self.regs[:4])
            uc.emu_stop()
            return
        if SERVICE <= pc < SERVICE+4096:
            require(pc in self.stubs and size == 4,"Unknown synthetic service")
            args = tuple(uc.reg_read(r) for r in self.regs[:4])
            self.events.append((pc,*args))
            self.trace.append(pc)
            value = self.stubs[pc](self,*args)
            uc.reg_write(self.regs[0],value)
            uc.reg_write(self.a.UC_ARM_REG_PC,uc.reg_read(self.a.UC_ARM_REG_LR))
            return
        super()._visit(uc,pc,size,opaque)

    def first_input(self,pc):
        """Run the reader only up to its first call on the synthetic input stream."""
        self.put(STREAM,u32(STREAM+0x100))
        self.put(STREAM+0x100,b"".join(u32(TRAP+i) for i in range(0,256,4)))
        self.intercept = True
        self.stop = None
        self.events.clear()
        self.trace.clear()
        self.halted = None
        self.stubs = {SERVICE+4:lambda *_:0,SERVICE+8:lambda *_:TEMP}
        uc,a = self.uc,self.a
        uc.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,reg in enumerate(self.regs):
            uc.reg_write(reg,(INSTANCE,STREAM)[i] if i<2 else 0)
        uc.reg_write(a.UC_ARM_REG_SP,STACK)
        uc.reg_write(a.UC_ARM_REG_LR,RETURN)
        self.put(STACK-0x2000,bytes(0x2100))
        try:
            uc.emu_start(pc,RETURN,timeout=1500000,count=15000)
        finally:
            self.intercept = False
        require(self.stop and self.stop[1][0] == STREAM and self.trace[0] == pc,
                "Did not reach the expected input object")
        require(all(p != SERVICE+8 or 0 < n <= 0x10000 for p,_,n,_,_ in self.events),
                "Scratch allocation outside fixture")
        self.summary["input prefix"] += 1
        return self.stop[0]

    def literal(self,pc):
        w = self.word(pc)
        require(w & 0xFFFF0000 == 0xE59F0000,"Expected an ARM literal load")
        return self.word(pc+8+(w&4095))

    def branch(self,pc):
        result = decode_arm(pc,self.word(pc))
        require(result and result[1] and BASE <= result[0] < self.end,"Expected direct call")
        return result[0]

    def check_guards(self,n):
        require(self.get(INSTANCE-16,16) == self.get(INSTANCE+n,16) == GUARD,"Resource span changed")

    def instance(self,tag,key,descriptor,size,factory):
        """Bind an allocator at the native selector and compare failure with success."""
        if tag in ("rConstraint","rLtSoundSource"):
            require(self.run("null factory",factory,descriptor) == 0 and len(self.trace) == 2,"Expected null result")
            return None
        selector = self.branch(factory+(20 if tag == "rSoundSimpleCurve" else 16))
        pool = self.literal(selector+4)
        require(self.hi <= pool <= 0x013FFF00,"Allocator table must be synthetic")
        self.bind(pool,HEAP)
        self.bind(pool+24,HEAP)
        self.bind(pool+4,HEAP)
        self.put(HEAP,u32(HEAP+0x100))
        self.put(HEAP+0x124,u32(SERVICE))
        self.put(HEAP+0x138,u32(SERVICE+4))
        self.put(HEAP+0x120,u32(SERVICE+8))
        if tag in ("rChainCol","rChain"):
            self.bind(self.literal(factory+(108 if tag == "rChain" else 104)),HEAP+0x1000)
            self.put(HEAP+0x1018,u32(0x12345678))
        require(0x64 <= size < STREAM-INSTANCE-16,"Unexpected object size")
        children = []

        def allocate(_,heap,n,alignment,flags):
            require(tag in ("rEnemyDtBaseEtc","rSoundSimpleCurve") and heap == HEAP and alignment == 16 and
                    len(children) < 8 and 0 < n < 256, "Unexpected constructor allocation")
            result = TEMP + 0x20000+len(children)*512
            self.put(result,bytes(n))
            children.append(result)
            return result

        for allocated in (0,INSTANCE):
            self.put(INSTANCE-16,GUARD+bytes(size)+GUARD)
            result = self.run("factory",factory,descriptor,stubs={SERVICE:lambda *_:allocated,SERVICE+8:allocate})
            require(result == allocated and self.events[0] == (SERVICE,HEAP,size,16,key) and
                    len(self.events) == 1+len(children),
                    "Allocation size, alignment, result or type differs")
            self.check_guards(size)
            if not allocated:
                require(not any(self.get(INSTANCE,size)),"Failed allocation touched the instance")
        if tag in ("rChainCol","rChain"):
            require(self.word(INSTANCE+120) == 0x12345678,"Chain collision context missing")
        vt = self.word(INSTANCE)
        require(self.end <= vt < self.hi-64,"Missing resource method table")
        delete,get_class,get_ext,reader,clear = (self.word(vt+i) for i in (4,20,28,44,60))
        require(all(BASE <= p < self.end and p%4 == 0 for p in (delete,get_class,get_ext,reader)),
                "Unexpected resource dispatch")
        require(self.run("type getter",get_class,INSTANCE) == descriptor,"Type getter mismatch")
        pos = self.run("suffix getter",get_ext,INSTANCE)
        raw = self.get(pos,12).partition(b"\0")[0]
        require((not raw and tag == "rMovie") or
                (0 < len(raw) < 12 and re.fullmatch(rb"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?",raw)),
                "Unexpected suffix")
        fresh = self.get(INSTANCE,size)
        if tag == "rMovie":
            require(self.run("empty movie",reader,INSTANCE,STREAM) == 0 and len(self.trace) == 2,
                    "Expected no stream access on this base type")
            slot = None
        else:
            slot = self.first_input(reader)
        self.check_guards(size)
        self.put(INSTANCE,fresh)
        self.run("empty deletion",delete,INSTANCE,stubs={SERVICE+4:lambda *_:0})
        require(sorted((h,p) for _,h,p,_,_ in self.events if p) == sorted((HEAP,p) for p in [*children,INSTANCE]) and
                self.events[-1][2] == INSTANCE,"Unexpected non-null release")
        self.check_guards(size)
        return raw.decode("ascii"),vt,delete,get_class,get_ext,reader,slot,clear


def survey(region,image):
    keys = kinds(region)
    labels = class_labels(image,keys)
    m = Types(image,region)
    by_kind = {k:initializer(m.word,pos) for k,(_,pos) in labels.items()}
    common = {v[2] for v in by_kind.values()}
    require(len(common) == 1,"Expected one regional type registrar")
    m.registrar = common.pop()
    # Additional class descriptors must reach that same routine. These types
    # need not have a member in the surveyed archives.
    for match in re.finditer(rb"(?<![a-zA-Z0-9_:])r[A-Z][a-zA-Z0-9_]{1,48}\x00",image):
        pos = match.start()+BASE
        if not 0xC00000 <= pos < m.end or pos%4:
            continue
        try:
            route = initializer(m.word,pos)
        except ValueError:
            continue
        if route[2] == m.registrar:
            raw = match[0][:-1]
            key = (~zlib.crc32(raw)) & 0x7FFFFFFF
            require(key not in labels or labels[key][1] == pos,"Ambiguous resource tag")
            labels[key] = raw.decode("ascii"),pos
            by_kind[key] = route
    file_types = {r["container"][1:]:r["signature"] for r in records(HERE/"catalog.tsv")
                  if r["region"] == region and r["container"].startswith(".")}
    for start in sorted({v[0] for v in by_kind.values()}):
        m.run("initializer",start)
    rows = []
    for k,(name,pos) in sorted(labels.items()):
        start,call,_ = by_kind[k]
        desc,parent,size,actual = m.seen[pos]
        require(call == actual and m.word(desc+4) == pos and m.word(desc+16) == parent and
                m.word(desc+28) == k and m.word(desc+24)&0x7FFFFF == size,"Type registration mismatch")
        table = m.word(desc)
        factory = m.word(table+8)
        require(m.end <= table < m.hi-12 and BASE <= factory < m.end,"Missing type table")
        result = m.instance(name,k,desc,size,factory)
        suffix = result[0] if result else ""
        population = "member" if k in keys else ("file" if suffix in file_types else "registered")
        row = [region,f"{k:08X}",population,keys.get(k,file_types.get(suffix,"")),suffix,name]
        row += [address(v) for v in (start,call,desc,parent)]
        row += [str(size),address(table),address(factory)]
        if result:
            _,vt,delete,get_class,get_ext,reader,slot,clear = result
            row += [address(v) for v in (vt,delete,get_class,get_ext,reader)]
            row += [f"+0x{slot:02X}" if slot is not None else "",address(clear) if clear else ""]
        else:
            row += [""]*7
        require(len(row) == len(HEAD),"Dispatch columns changed")
        rows.append(dict(zip(HEAD,row)))
    return rows,dict(m.summary)


def render(rows):
    return "\t".join(HEAD)+"\n"+"".join("\t".join(row[k] for k in HEAD)+"\n" for row in rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region",required=True,choices=REGIONS)
    p.add_argument("--image",required=True,type=Path)
    p.add_argument("--json",action="store_true")
    a = p.parse_args()
    rows,checks = survey(a.region,read_image(a.image,a.region))
    expected = [r for r in records(HERE/"dispatch.tsv") if r["region"] == a.region]
    require(rows == expected,"Dispatch evidence differs")
    print(json.dumps({"region":a.region,"checks":checks,"classes":rows if a.json else len(rows)}))


if __name__ == "__main__":
    main()
