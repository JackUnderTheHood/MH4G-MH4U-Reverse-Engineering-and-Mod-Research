"""Memory footprint and ABI checks shared by offline three-region probes."""

import struct

from bounded_cpu import Batch
from native_index import require
from replay_native import ARENA, STACK, u32

MASK = 0xffffffff


def f32(*values):
    return struct.pack("<"+"f"*len(values),*values)


def zero(*args):
    return 0


def const(n):
    return lambda *args:n


class Fixture(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.region = region
        self.after = 0x100000+len(image)
        self.pages = set()
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def globals(self,**slots):
        for name,val in slots.items():
            addr = self.r[name]
            if addr>=self.after:
                self.data(addr,4)
            self.bind(addr,val)

    def stack(self,i=0):
        return self.word(self.uc.reg_read(self.a.UC_ARM_REG_SP)+4*i)

    def singles(self,*values):
        for i,v in enumerate(values):
            self.uc.reg_write(self.a.UC_ARM_REG_S0+i,struct.unpack("<I",f32(v))[0])

    def bits(self,i=0):
        return u32(self.uc.reg_read(self.a.UC_ARM_REG_S0+i))

    def stubs_for(self,*ids):
        return {self.r[i]:zero for i in ids}

    def events_of(self,i):
        return [e[1:] for e in self.events if e[0]==self.r[i]]

    def data(self,addr,length):
        lo = addr&~4095
        hi = (addr+length+4095)&~4095
        require(self.after<=lo<hi<ARENA,"Synthetic data outside the image only")
        for page in range(lo,hi,4096):
            if page not in self.pages:
                bits = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
                self.uc.mem_map(page,4096,bits)
                self.pages.add(page)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        lost = [(p,n) for p,n in self.writes if not any(a<=p<=a+b-n for a,b in allow)]
        require(not lost,f"Unplanned state write in {i}: {lost[:2]}")
        return result


def measure(images,lookup,starts,model,tests):
    points = lookup(images)
    counts = None
    for reg,r in points.items():
        m = model(images[reg],reg,r)
        for test in tests:
            test(m)
        require(set(m.summary)==set(starts) and min(m.summary.values())>=2,"Entry coverage")
        if counts is None:
            counts = m.summary
        require(counts==m.summary,"Regional case counts")
    return {i:(points["jpn"][i],points["usa"][i],points["eur"][i],counts[i]) for i in starts}
