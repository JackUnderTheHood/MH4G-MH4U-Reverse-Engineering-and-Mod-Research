"""Distinguish the main service root, its base clock and the allocator feeding the constructor."""
from __future__ import annotations

import struct

from actor_probes import load_word, jump
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32
from stock_flow import BASE, REGIONS, TEXT_END, decode_arm

ROOT = ARENA+0x3000
ALLOC = ARENA+0x1000
TABLE = ALLOC+256
OPS = ALLOC+512
GFX = ARENA+0x10000
DEV = ARENA+0x20000
PAGE = ARENA+0x50000
SYSTEM = ARENA+0x60000
AUX = ARENA+0x70000
SERVICE = ARENA+0x80000
DEFAULT = 0x0FFB0FF0
OWN = {165,388,421,6082,12540,12543,19069,24303,26222,26227,26230,26231}


def u64(n):
    return struct.pack("<Q",n&0xFFFFFFFFFFFFFFFF)


def f64(n):
    return struct.pack("<d",n)


def lookup(images):
    rows = recover(images,{12543:(0,0x338),165:(0,56),26222:(0,48),12540:(0x54,0x630)})
    marker = b"LtShaderPackage\0"
    for reg,row in rows.items():
        im = images[reg]
        jp = reg=="jpn"
        # Locate the base constructor first. Only one caller has the resource literal,
        # singleton write, resident clock and three allocator paths at these positions.
        at = -1
        found = set()
        while (at:=im.find(marker,at+1))>=0:
            pc = at+BASE-(0x4F8 if jp else 0x510)
            if not pc%4 and BASE<=pc<=TEXT_END[REGIONS.index(reg)]-0x780 and (
                    decode_arm(pc+8,load_word(im,pc+8))==(row[12543],True)):
                found.add(pc)
        require(len(found)==1,"Ambiguous main constructor")
        row[19070] = found.pop()
        pc = row[19070]
        row[19069] = pc-(0x31C if jp else 0x354)
        require(jump(im,row[19069]+68)==row[12540]+84 and
                load_word(im,pc-12)==load_word(im,pc+(0x4DC if jp else 0x4F4)),"Clock phase links")
        matches = []
        for i in range(3,TEXT_END[REGIONS.index(reg)]-BASE,4):
            if im[i]==234:
                site = BASE+i-3
                if decode_arm(site,load_word(im,site))==(pc,False):
                    matches.append(site-60)
        require(len(matches)==1,"Main factory tail")
        row[24303] = matches[0]
        targets(im,row,((24303,16,173),(19070,0x6AC if jp else 0x6C4,173),
             (12543,12,165),(12543,0x1B4,6082),(12543,0x1BC,26222),
             (12543,0x1FC,26222),(12543,0x2D8,26222),(12543,0x1D0,487),
             (12543,0x2B8,487),(12540,0x138,6082),(12540,0x90,487),(12540,0xB8,26222),
             (12540,0x218,388),(12540,0x2A8,388),(12540,0x250,26231),(12540,0x2E4,26231),
             (12540,0x270,421),(12540,0x338,26230),(12540,0x654,26230),(12540,0x488,26227),
             (12540,0x498,26227),(12540,0x5BC,26227),(12540,0x37C,386),(12540,0x4F4,386)))
        require(load_word(im,row[24303]+0x44)==load_word(im,row[24303]+0x50)
                and load_word(im,row[6082]+36)==DEFAULT,"Factory descriptor and rate")
    return rows


class Root(Batch):
    def __init__(self,im,reg,row):
        super().__init__(im,reg)
        self.im,self.row,self.jp = im,row,reg=="jpn"
        self.delta = 0 if self.jp else 24
        self.bytes = 848 if self.jp else 856
        self.descriptor = self.lit(24303,68)
        self.bank = self.lit(173,24)
        self.frequency = self.lit(6082,32)
        self.anchor = self.word_at(0x4DC)
        self.anchor2 = self.lit(12543,0x344)+16
        require(self.anchor==self.anchor2,"Main registration cells disagree")
        for p,n in ((self.descriptor,32),(self.frequency,8),(self.bank,256),(self.anchor,4),
                    (self.lit(12543,0x370),4),(self.word_at(0x74C),32)):
            self.cells(p,n)
        for o in (0x52C,0x544,0x54C,0x554,0x750,0x760):
            self.cells(self.word_at(o),4)
        self.calls = {}
        for i,stop in ((12543,0x338),(19070,0x740+self.delta)):
            for off in range(0,stop,4):
                if i==19070 and 0x4D8+self.delta<=off<0x560+self.delta:
                    continue
                p = row[i]+off
                dest = decode_arm(p,self.lit(i,off))
                if dest and dest[1]:
                    self.calls[dest[0]] = self.helper(i,off)
        for i in (12543,165,6082,26222):
            self.calls.pop(row[i])
        self.calls[self.call(165,40)] = lambda *_:0
        self.calls[row[487]] = self.tick
        self.calls[row[173]] = lambda *_:ALLOC
        self.stub_allocate = row[24303]+0x48
        self.stub_use = row[6082]+40
        self.calls[self.stub_allocate] = self.allocate
        self.calls[self.stub_use] = lambda *_:0
        self.put(ALLOC,u32(TABLE))
        self.put(TABLE+36,u32(self.stub_allocate))
        self.put(OPS+44,u32(self.stub_use))
        self.put(DEV,u32(OPS))
        self.stores = []
        def written(cpu,kind,p,size,value,tag):
            self.stores.append((p-ROOT,size,value))
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,written,begin=ROOT-16,end=ROOT+1023)
        self.reset()

    def cells(self,p,n):
        require(self.end+4096<=p<=0x01180000-n,"Expected a guest data cell")
        for page in range(p&~4095,(p+n+4095)&~4095,4096):
            if any(start<=page<=end for start,end,_ in self.uc.mem_regions()):
                self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
            else:
                self.uc.mem_map(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)

    def call(self,i,n):
        return jump(self.im,self.row[i]+n)

    def lit(self,i,n):
        return load_word(self.im,self.row[i]+n)

    def word_at(self,n):
        return self.lit(19070,n+self.delta)

    def reset(self):
        self.put(ROOT-16,b"\xA7"*1040)
        self.put(GFX,bytes(0x7000))
        self.put(PAGE,bytes(0xA000))
        self.put(SYSTEM,bytes(0x2000))
        self.stores.clear()
        self.bind(self.anchor,0)
        self.bind(self.lit(12543,0x370),0)
        self.bind(self.frequency,0)
        self.bind(self.frequency+4,0)
        self.bind(self.word_at(0x52C),SYSTEM)
        for n in (0x544,0x54C,0x554):
            self.bind(self.word_at(n),0)
        self.bind(self.word_at(0x750),AUX)
        self.bind(self.word_at(0x760),AUX)
        self.ticks = iter((100,100+DEFAULT))
        self.admit = True
        self.gui = True


    def tick(self,cpu,*args):
        value = next(self.ticks)
        cpu.uc.reg_write(cpu.regs[1],value>>32)
        return value&0xFFFFFFFF

    def helper(self,i,off):
        def call(cpu,r0,r1,r2,r3):
            if i==12543:
                if off==0xD0:
                    cpu.put(r0,u32(26))
                if off==0x1B0:
                    require((r0,r1)==(ROOT+0xE8,112),"Clock member")
                    cpu.put(r0,bytes(r1))
                return 0
            p = off if self.jp else off+16 if 0x220<=off<0x4A4 else off-24 if off>=0x4CC else off
            if p==0x278:
                return GFX
            if p==0x380:
                return DEV
            if p==0x5F0:
                return PAGE
            if not self.jp and off==0x4AC:
                require((r0,r1)==(168,16),"Additional allocation")
                return AUX if self.gui else 0
            if not self.jp and off==0x4C4:
                require((r0,r1,r2)==(AUX,2048,1024),"GUI constructor arguments")
                return AUX
            return SERVICE+32*(off//4)
        return call

    def allocate(self,m,r0,r1,r2,r3):
        require((r0,r1,r2,r3)==(ALLOC,self.bytes,16,0x13579),"Root allocation arguments")
        return ROOT if self.admit else 0

    def invoke(self,i,*args):
        return self.run(i,self.row[i],*args,stubs=self.calls)

    def factory(self,slot,admit=True,gui=True):
        self.reset()
        self.admit,self.gui = admit,gui
        for k in range(64):
            self.bind(self.bank+k*4,ALLOC if k==slot else 0)
        self.bind(self.descriptor+24,(slot<<23)|0xC0001200)
        self.bind(self.descriptor+28,0x13579)
        self.bind(self.word_at(0x74C)+24,slot<<23)
        stubs = dict(self.calls)
        del stubs[self.row[173]]
        return self.run(24303,self.row[24303],stubs=stubs)


    def prepare(self,frequency=60000):
        self.reset()
        self.bind(self.frequency,frequency)
        self.ticks = iter((0,frequency))
        require(self.invoke(12543,ROOT)==ROOT and self.word(self.anchor)==ROOT,"Registration")
        self.put(ROOT+0x30,f32(60))
        self.put(ROOT+0x48,u64(frequency))
        self.calls[self.row[386]] = lambda *_:0

    def phase(self):
        start = self.row[19069]
        p = load_word(self.im,self.row[19070]-8)
        self.cells(p,4)
        self.bind(p,0)
        stubs = dict(self.calls)
        for pos in range(start,self.row[19070]-12,4):
            dest = decode_arm(pos,load_word(self.im,pos))
            if dest and dest[1] and pos!=start+68:
                stubs[dest[0]] = lambda *_:0
        gate = self.row[24303]+0x80
        for k in range(0,0x100,4):
            self.put(OPS+k,u32(gate+k))
            stubs[gate+k] = lambda *_:0
        for k in range(0x288,0x344+(0 if self.jp else 4),4):
            self.put(ROOT+k,u32(SERVICE+4*k))
            self.put(SERVICE+4*k,u32(OPS))
        self.run(19069,start,ROOT,stubs=stubs)
        return [(pc-gate,(v-SERVICE)//4) for pc,v,*_ in self.events if gate<=pc<gate+256]


def f32(n):
    return struct.pack("<f",n)


def single(n):
    return struct.unpack("<f",f32(n))[0]


def pair(n):
    return struct.unpack("<II",u64(n))


def result(m,i,*args):
    return u32(m.invoke(i,*args))+u32(m.uc.reg_read(m.regs[1]))


def conversions(m):
    for v in (0,1,60,1<<24,(1<<24)+1,(1<<24)+3,DEFAULT,1<<32,(1<<53)+1,(1<<53)+3,
              1<<61,-1,-3,-(1<<31),-((1<<24)+3),-((1<<53)+1),-((1<<53)+3),-(1<<61)):
        require(result(m,26222,*pair(v))==f64(v),"Signed ticks to double")
        require(result(m,26227,*pair(v))[:4]==f32(v),"Signed ticks to single")
        for x in (v,v+0.75,v-0.75):
            require(result(m,26230,*struct.unpack("<II",f64(x)))==u64(int(float(x))),"Double to ticks")
            require(result(m,26231,*struct.unpack("<I",f32(x)))==u64(int(single(x))),"Single to ticks")
        for d in (1,-1,3,-7,1000,DEFAULT,1<<33):
            x = (abs(v)//abs(d))*(-1 if (v<0)!=(d<0) else 1)
            y = (v%(1<<64))//(d%(1<<64))
            require(result(m,388,*pair(v),*pair(d))==u64(x),"Signed quotient")
            require(result(m,421,*pair(v),*pair(d))==u64(y),"Unsigned quotient")
    for f in (0,1,1<<32,DEFAULT,DEFAULT+(1<<33)):
        m.bind(m.frequency,f&0xFFFFFFFF)
        m.bind(m.frequency+4,f>>32)
        require(result(m,6082)==u64(f or DEFAULT) and m.get(m.frequency,8)==u64(f or DEFAULT),"Rate cache")


def construction(m):
    for p in (ROOT,ROOT+8,ROOT+128):
        m.reset()
        require(m.invoke(165,p)==p and m.get(p,17)==u32(m.lit(165,56))+bytes(8)+u32(0xFFFFFFFF)+bytes(1)
                and m.events[0][1]==p+4,"Base interface")
    for f in (0,60000,1<<30):
        for first,delta in ((0,0),(200,1),(200,DEFAULT),((1<<32)-16,24),((1<<40)+3,20)):
            m.reset()
            m.bind(m.frequency,f)
            m.ticks = iter((first,first+delta))
            require(m.invoke(12543,ROOT)==ROOT and m.word(m.anchor)==ROOT,"Main base")
            inv = 1/(f or DEFAULT)
            last = first+delta
            for offset,value in ((0,u32(m.lit(12543,0x338))),(0x18,u64(0)),(0x20,u64(last)),(0x28,u32(0)),
                    (0x2C,f32(60)+f32(3000)),(0x5C,f32(1)+f32(100)+f32(16)+f32(1)+f32(0)),
                    (0x80,u32(1)+u32(1)),(0x100,2*f64(last*inv)),
                    (0x110,f32(single(last*inv)-single(first*inv))),
                    (0x120,2*u64(last)+u32(delta)),(0x148,f64(inv)+u64(f or DEFAULT))):
                require(m.get(ROOT+offset,len(value))==value,f"Base initialization at {offset:X}")
    for slot in range(64):
        require(m.factory(slot,False)==0 and not m.stores and m.word(m.anchor)==0 and
                len(m.events)==1 and m.events[0][0]==m.stub_allocate,"Failed allocation")
        for gui in (False,True):
            require(m.factory(slot,True,gui)==ROOT and m.word(m.anchor)==ROOT and
                    all(0<=k<=m.bytes-size for k,size,v in m.stores),"Factory ownership")
            require([v for k,_,v in m.stores if k==0]==[m.lit(165,56),m.lit(12543,0x338),m.word_at(0x4D8)]
                    and [u32(v) for k,_,v in m.stores if k==48]==[f32(3000),f32(60)],"Derived defaults")
            shift = 0 if m.jp else 4
            require(m.word(ROOT+0x290)==GFX and m.word(GFX+0x6BA8)==0x200 and m.word(ROOT+0x2AC)==DEV
                    and m.word(ROOT+0x2CC+shift)==PAGE and m.word(PAGE+0x9314)==1
                    and m.get(ROOT+0x34C+shift,2)==bytes(2),"Distinct services")
            require(m.jp or m.word(ROOT+0x2C4)==(AUX if gui else 0),"Western GUI cell")


def identity(m):
    g = m.lit(12540,56)
    m.cells(g,4)
    m.bind(g,37)
    def service(cpu,p,handle,*_):
        require(handle==37,"Caller service token")
        cpu.uc.mem_write(p,u32(sample))
        return 0
    original = m.calls[m.call(12540,20)]
    m.calls[m.call(12540,20)] = service
    for sample in (0,26,0xFFFFFFFF):
        for other in (0,26,0xFFFFFFFF):
            m.put(ROOT+0x70,u32(other))
            require(m.invoke(12540,ROOT)==(0 if sample==other else 0xFFFFFFFF)
                    and len(m.events)==1,"Identity comparison")
    m.calls[m.call(12540,20)] = original


def phases(m):
    start = m.row[12540]+84
    phase = m.row[19069]
    extra = 0 if m.jp else 4
    for t in (0,1,500,999,1000,1500,3500,16000,20000,99999,100000,100001,121000):
        for speed in (0,0.5,1,2):
            for fixed in (0,1):
                m.prepare()
                m.put(ROOT+0x5C,f32(2))
                m.put(ROOT+0x68,f32(speed))
                m.put(ROOT+0x56,bytes((fixed,1)))
                m.put(ROOT+0x50,u32(3))
                m.put(ROOT+0x84,u32(6))
                m.ticks = iter((60000+t,60000+t,62000+t))
                calls = m.phase()
                require(m.trace.index(phase+68)<m.trace.index(start)<m.trace.index(phase+72)
                        and calls[:3]==[(40,k) for k in (0x290,0x2B8,0x2BC)] and
                        [slot for slot,k in calls if k==0x290]==[40,28,44] and
                        (m.jp or [slot for slot,k in calls if k==0x2C4]==[44,28,52])
                        and len(calls)==(38 if m.jp else 41),"Main phase order")
                wait = t<1000 and not fixed
                expected_ms = t//60
                raw = single(single((t+2000*wait)*60)/60000)
                step = 1 if fixed or raw>100 else min(raw,16)
                loss = raw-1 if not fixed and raw>100 else 0
                work = min(60000,t*60) if fixed else (t+2000*wait)*60
                cursor = (work if loss else 0)+int(step*60000)
                fps = single(1/single((60000+t)/60000)) if t else 0
                for off,value in ((0x344+extra,f32(2)+f32(2/60)),(0x18,u64(expected_ms)),
                        (0x28,u32(expected_ms*60//1000)),(0x34,f32(fps)),(0x38,u64(work)+u64(cursor)),
                        (0x50,u32(2)),(0x5C,f32(step*speed)),(0x6C,f32(loss)),(0x80,u32(6))):
                    require(m.get(ROOT+off,len(value))==value,f"Timing at +{off:X}")
                sleep = [a for pc,a,*_ in m.events if pc==m.row[386]]
                delay = single(single(1000/60)*single(1-single(t/1000)))
                require(sleep==([(int(delay)-1)*1000000] if not fixed and delay>=2 else []),
                        "Delay request")
    # Force a fractional frame limit and separate the clamp, drop threshold and post-scale.
    for t in (250,500,750,1000,2000,2001,2500):
        m.prepare()
        m.put(ROOT+0x30,f32(120))
        m.put(ROOT+0x60,f32(2)+f32(1.25)+f32(3))
        m.put(ROOT+0x6C,f32(7))
        m.ticks = iter((60000+t,60000+t,60500+t))
        m.run("subentry",start,ROOT,stubs=m.calls)
        raw = single((t+500*(t<500))/1000)
        require(m.get(ROOT+0x5C,4)==f32((1 if raw>2 else min(raw,1.25))*3)
                and m.get(ROOT+0x6C,4)==f32(7+(single(raw-1) if raw>2 else 0)),
                "Alternate pacing cap")


def survey(images):
    rows = lookup(images)
    counts = []
    for reg,row in rows.items():
        m = Root(images[reg],reg,row)
        conversions(m)
        construction(m)
        identity(m)
        phases(m)
        require(m.summary.pop("subentry")==7 and set(m.summary)==OWN,"Main experiment coverage")
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2],"Regional launch counts")
    return {i:(*(rows[r][i] for r in REGIONS),counts[0][i]) for i in sorted(OWN)}
