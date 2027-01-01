"""Run a bounded callback in one exact local v1.2.8 build with synthetic memory and services."""
from __future__ import annotations

import hashlib
import struct

from native_index import records, require
from replay_native import ARENA, RETURN, STACK, u32, h16
from terrain_policy import PINS, inspect_image

FRAME = ARENA+0x4000
HEAP = 0x08000000


def symbols(blob):
    def words(fmt,pos):
        return struct.unpack_from("<"+fmt,blob,pos)
    sections, = words("I",32)
    n,size = words("HH",46)
    parts = [words("10I",sections+n*i) for i in range(size)]
    for _,kind,_,_,pos,amount,link,_,_,stride in parts:
        if kind==2:
            strings = parts[link][4]
            for p in range(pos,pos+amount,stride):
                offset,value,count = words("III",p)
                start = strings+offset
                name = blob[start:blob.index(b"\0",start)].decode("ascii","replace")
                if name and value:
                    yield name,value,count


def profiles(directory):
    files = {}
    for path in sorted(directory.rglob("*.elf")):
        if path.stat().st_size<=64000000 and not path.is_symlink():
            files[hashlib.sha256(path.read_bytes()).hexdigest()] = path
    for r in records(PINS):
        key = r["linked_elf"]
        require(key in files,"Missing reviewed linked image "+key)
        yield r,files[key].read_bytes()


class Guest:
    """One ARM11 address space per local ELF. No guest files or host calls."""

    def __init__(self,receipt,data):
        import unicorn as u
        import unicorn.arm_const as a
        require(receipt in list(records(PINS)) and
                hashlib.sha256(data).hexdigest()==receipt["linked_elf"],"Unrecognized ELF")
        self.region = receipt["region"]
        self.build = receipt["platform"]
        self.symbols = list(symbols(data))
        self.u,self.a = u,a
        self.cpu = c = u.Uc(u.UC_ARCH_ARM,u.UC_MODE_ARM)
        c.ctl_set_cpu_model(a.UC_CPU_ARM_11MPCORE)
        c.reg_write(a.UC_ARM_REG_C1_C0_2,c.reg_read(a.UC_ARM_REG_C1_C0_2) | (15<<20))
        c.reg_write(a.UC_ARM_REG_FPEXC,1<<30)
        self.regs = [getattr(a,"UC_ARM_REG_R"+str(i)) for i in range(13)]
        c.mem_map(RETURN,4096,u.UC_PROT_READ|u.UC_PROT_EXEC)
        c.mem_map(ARENA,0x200000,u.UC_PROT_READ|u.UC_PROT_WRITE)
        c.mem_map(HEAP,0x400000,u.UC_PROT_READ|u.UC_PROT_WRITE)
        segments,_ = inspect_image(data,self.region)
        end = max(p+length for p,_,length,_ in segments)
        c.mem_map(0x07000000,(end+4095&~4095)-0x07000000,u.UC_PROT_READ|u.UC_PROT_WRITE)
        for p,raw,total,flags in segments:
            c.mem_write(p,raw)
            if flags&1:
                self.text = p,p+len(raw)
                c.mem_protect(p&~4095,((p+total+4095)&~4095)-(p&~4095),u.UC_PROT_READ|u.UC_PROT_EXEC)
        self.pages = {}
        self.stubs = {}
        self.events = []
        self.calls = 0
        self.lookups = {}

    def find(self,part,local=True,size=None):
        key = (part,local,size)
        if isinstance(part,str) and key in self.lookups:
            return self.lookups[key]
        candidates = {pc for name,pc,n in self.symbols if
                      (not local or name.startswith(self.region+"__")) and
                      (name==part or name==self.region+"__"+part if isinstance(part,str) else part(name)) and
                      (size is None or size==n)}
        require(len(candidates)==1,"Not a unique linked symbol "+str(part))
        pc = candidates.pop()
        if isinstance(part,str):
            self.lookups[key] = pc
        return pc

    def page(self,p,length=4,execute=False,writable=False):
        require(0x100000<=p<p+length<=0x02000000 and not (writable and execute),"Unexpected guest page")
        u = self.u
        flags = u.UC_PROT_READ|(u.UC_PROT_EXEC if execute else u.UC_PROT_WRITE if writable else 0)
        for lo in range(p&~4095,(p+length+4095)&~4095,4096):
            if lo not in self.pages:
                self.cpu.mem_map(lo,4096,flags)
                self.pages[lo] = flags
            require(self.pages[lo]==flags,"Conflicting page protection")

    def delegate(self,pc,service):
        if not self.text[0]<=pc<self.text[1]:
            self.page(pc,execute=True)
        if pc not in self.stubs:
            self.cpu.hook_add(self.u.UC_HOOK_CODE,self.intercept,begin=pc,end=pc)
        self.stubs[pc] = service

    def intercept(self,c,pc,size,_):
        args = tuple(c.reg_read(reg) for reg in self.regs[:4])
        self.events.append((pc,*args))
        result = self.stubs[pc](self,*args)
        if result is not None:
            c.reg_write(self.regs[0],result)
        c.reg_write(self.a.UC_ARM_REG_PC,c.reg_read(self.a.UC_ARM_REG_LR))

    def put(self,p,b):
        require(not (self.text[0]<p+len(b) and p<self.text[1]),"No code writes")
        self.cpu.mem_write(p,bytes(b))

    def get(self,p,n):
        return bytes(self.cpu.mem_read(p,n))

    def word(self,p,n=4):
        return int.from_bytes(self.get(p,n),"little")

    def run(self,entry,*args,stack=(),limit=60000):
        a,c = self.a,self.cpu
        require(self.text[0]<=entry<self.text[1] and len(args)<=4 and len(stack)<=16,"Guest entry")
        self.events.clear()
        self.put(STACK-0x8000,bytes(0x8100))
        c.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,r in enumerate(self.regs):
            c.reg_write(r,args[i] if i<len(args) else 0)
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,RETURN)
        for k,v in enumerate(stack):
            self.put(STACK+4*k,u32(v))
        try:
            c.emu_start(entry,RETURN,timeout=1600000,count=limit)
        except self.u.UcError as ex:
            raise ValueError(f"Guest failed at 0x{c.reg_read(a.UC_ARM_REG_PC):08X}") from ex
        require(c.reg_read(a.UC_ARM_REG_PC)==RETURN and c.reg_read(a.UC_ARM_REG_SP)==STACK,
                "Unfinished linked call")
        self.calls += 1
        return c.reg_read(self.regs[0])

    def policy(self,name,values,lr=0):
        self.put(FRAME,bytes(68))
        for register,value in values.items():
            require(0<=register<13,"Saved register")
            self.put(FRAME+8+4*register,u32(value))
        self.put(FRAME+60,u32(lr))
        self.run(self.find(name),FRAME,0)
        return self.word(FRAME+64)
