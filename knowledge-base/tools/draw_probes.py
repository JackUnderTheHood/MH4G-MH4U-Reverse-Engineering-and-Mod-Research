"""Exercise the native frame, shader, geometry and ordering records as separate CPU objects."""
from __future__ import annotations

from itertools import product
from random import Random

from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from letter_probes import (Letter,CTX,MAP,DEFAULT,CACHE,KEY,OP,ARENA,PARAMS,TARGET,words,pack,floats,
                           feed,lookup as letters)
from replay_native import u32
from stock_flow import REGIONS

VIDEO = ARENA+0x130000
MGR = VIDEO+0xA000
DESC = MGR+0x1000
DEPS = DESC+1024
TEX = DESC+0x2000
MAT = TEX+256
POOL = DESC+0x3000
SCRATCH = KEY+4096
ONE = pack(*(int(i%5==0) for i in range(16)))


def lookup(images):
    rows = letters(images)
    other = recover(images,{11666:(0,132),11675:(0,60),11702:(0,0xE0)})
    for g,r in rows.items():
        r.update(other[g])
        im = images[g]
        targets(im,r,((11666,56,11680),(11666,112,11680),(11666,84,424),
                      (11675,16,11706),(11669,40,21257),(11710,72,11713),
                      (11687,68,21294),(11713,76,21257),(11713,188,21257),(11713,0x1E4,21257),
                      (11713,0x254,21257),(11713,0x2FC,21257),(11713,0x3CC,11670)))
        def read(i,off):
            return load_word(im,r[i]+off)
        r["video"] = read(11706,0x22C)
        r["programs"] = read(11706,0x228)
        r["identity"] = read(11706,0x244)
        require(r["video"]==read(11669,68)==read(11713,0x3DC) and
                read(11702,228)==read(18968,0x464) and read(11702,232)==read(18968,0x468),
                "Graphics globals")
    return rows


class Draw(Letter):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.bind(r["video"],VIDEO)
        self.bind(r["programs"],MGR)
        self.uc.mem_map(r["identity"]&~4095,8192,self.lib.UC_PROT_READ)
        self.uc.mem_write(r["identity"],ONE)
        self.uc.mem_write(self.word(r[11706]+0x23C),pack(0))
        require(self.word(r[11687]+156)==r["programs"],"Program lookup")
        del self.services[r[11710]]
        del self.services[r[11687]]
        self.budget = 350000

    def begin(self,slots=0):
        self.slots = slots
        self.base()

    def base(self):
        super().base()
        slots = self.slots
        self.put(VIDEO,bytes(0x8000))
        self.put(VIDEO+0x6B98,words(POOL,0,0x20000))
        self.put(POOL,bytes(0x20000))
        self.put(DESC,bytes(1024))
        self.put(CTX+0x1A0,u32(DESC))
        self.put(CTX+0x1E0,u32(0))
        self.put(MAP,u32(MAT))
        self.put(MAT,bytes(256))
        self.put(KEY,bytes(12288))
        self.put(CTX+68,u32(SCRATCH))
        self.put(MGR+20,u32(MGR+80))
        self.put(MGR+80+112,u32(MGR+256))
        self.put(MGR+256,u32(DESC))
        self.token = self.word(self.word(self.r[18968]+0x46C)-24+8)
        self.put(MAP+8*(self.token&4095),u32(MAT))
        self.put(DESC+64,words(DEPS,slots))
        for i in range(slots):
            slot = (i*27+5)%1024
            self.put(DEPS+4*i,u32(0xDA000000|slot))
            self.put(CTX+0x210+4*slot,u32(0x44000000|slot))

def limits(m):
    for cap,used,want in product((0,64,4096,8193),(0,1,63,64,4096),(0,1,31,32,4096,8192)):
        m.put(VIDEO+0x6B98,words(POOL,used,cap))
        m.put(PARAMS,u32(42))
        got = m.call(21257,VIDEO,want,PARAMS)
        n = min(want,max(0,cap-used))
        require(got==(POOL+used if used<cap else 0) and m.word(PARAMS)==n and
                m.word(VIDEO+0x6B9C)==used+n,"Actual available length")
    for used,room,want in product((0,16),(0,16,4096,8192),(1,32,4095,4096,4097,8208)):
        m.put(VIDEO+0x6B98,words(POOL,used,used+room))
        m.call(11669,CTX,want)
        n = min((want+4095)&~4095,room)
        p = POOL+used if room else 0
        require(m.get(CTX+20,8)==words(p,p+n) and m.word(VIDEO+0x6B9C)==used+n,
                "Rounded request and returned interval")


def initialize(m):
    for slot,count in product(range(2),(0,1,2,3,63,64,1023,1024)):
        m.begin()
        m.put(MGR+24,words(100,101,102,103))
        m.put(VIDEO+0x6BC0,words(5,6,7,8,9,10))
        m.put(VIDEO+0x6BE8,u32(slot))
        m.put(CTX+0x66E8,u32(3))
        m.put(CTX+0x6AEC,u32(4))
        require(m.call(11706,CTX)==CTX and not m.word(CTX+0x66E8) and not m.word(CTX+0x6AEC) and
                m.get(CTX+4,24)==words(103,100,101,MGR+44,0,0) and m.word(CTX+252)==5+slot and
                m.word(CTX+268)==7+slot and m.get(CTX+96,128)==ONE*2,"Frame initialization")
        m.call(11675,CTX,KEY,count)
        n = count//2
        require(m.get(CTX+52,20)==words(KEY,0,n,n,KEY+n*8),"Entry partition")


def bindings(m):
    for first,second,option,flag in product(range(2),range(2),(0,1,32,64,255),(0,1)):
        if not (first or second):
            continue
        m.begin()
        a,b = TEX*first,(TEX+80)*second
        m.put(TEX+24,words((flag<<31)|(400<<16)|240,0x70000000))
        m.put(TEX+80+24,u32((flag<<31)|(320<<16)|240))
        m.call(11702,CTX,a,b,option)
        shape = 240|((400 if first else 320+(flag<<15))<<16)
        require(m.get(CTX+0x120,12)==words(a,b,option<<4|9) and m.word(CTX+0x14C)==shape and
                m.word(CTX+0x1C4)==(7 if first else 11) and m.word(CTX+0x188)==3 and
                all(m.word(p+4)==102 for p in (a,b) if p),"Bound shape")
        m.put(CTX+0x128,u32(option<<4|1))
        for p in (a,b):
            if p:
                m.put(p+4,u32(103))
        m.call(11702,CTX,a,b,option)
        require(m.word(CTX+0x128)==option<<4|1 and all(m.word(p+4)==103 for p in (a,b) if p),
                "Repeated binding")


def snapshot(m):
    for sh,frame,blend,geometry,n in product(range(2),range(2),range(2),range(2),(0,1,2,3,4,5,21,64)):
        m.begin(n)
        m.put(CTX+0x188,words(4|sh,2,3,4,5,6))
        m.put(CTX+0x128,u32(1|frame<<3))
        m.put(CTX+0x15C,u32(7|blend<<30))
        m.put(CTX+0x180,u32(geometry))
        require(m.call(11713,CTX,MAT,0)==1,"State snapshot")
        start = OP
        for wanted,field,size,copy,source in ((geometry,0x1D4,32,28,0x16C),(blend,0x1CC,32,20,0x158),
                                              (frame,0x1D8,64,56,0x120)):
            if wanted:
                require(m.word(CTX+field)==start and m.get(start,copy)==m.get(CTX+source,copy),
                        "Independent state copy")
                start += size
        require(m.word(CTX+0x128)==1 and m.word(CTX+0x188)==4 and m.word(CTX+0x15C)==7 and
                not m.word(CTX+0x180) and m.word(CTX+0x1D0)==(start if sh else 12),"Refresh predicates")
        if sh:
            require(m.get(start,28)==words(4,2,3,4,5,6,DESC) and
                    all(m.word(start+28+i*4)==0x44000000|((i*27+5)%1024) for i in range(n)),
                    "Ordered dependency vector")
            start += (28+n*4+15)&~15
        require(m.word(CTX+20)==start,"Aligned command allocation")
        old = m.get(CTX+0x1CC,16)+m.get(OP,start-OP)
        m.put(CTX+0x210+20,u32(99))
        require(m.call(11713,CTX,MAT,0)==1 and m.word(CTX+20)==start and
                old==m.get(CTX+0x1CC,16)+m.get(OP,start-OP),"No refresh without dirty bit")
    for ix,iy,iz,changed,variant in product((0,1,1001),(0,3,510),(0,8,1002,2086),(0,1),(0,1,5)):
        m.begin()
        m.put(CTX+0xFC,words(7,8,9,10,11,12,13))
        m.put(CTX+0x184,u32(13+changed))
        for i in (ix,iy,iz):
            m.put(CTX+0x210+4*i,u32(1050+i))
        m.put(MAT+40+28*variant,u32(ix|iy<<10|iz<<20))
        m.call(11713,CTX,MAT,variant)
        target = OP
        if changed:
            require(m.word(CTX+0x114)==14 and m.word(CTX+0x11C)==OP and
                    m.get(OP,28)==words(7,8,9,10,11,12,14),"Changed geometry source")
            target += 32
        if ix or iy or iz:
            expected = words(*(1050+i if i else 0 for i in (ix,iz,iy)))
            require(m.get(CTX+0x160,12)==expected and m.word(CTX+0x1CC)==target and
                    m.get(target+8,12)==expected,"Three independent selectors")
            target += 32
        require(m.word(CTX+20)==target,"Binding interval")
        m.call(11713,CTX,MAT,variant)
        require(m.word(CTX+20)==target,"Idempotent selection")
    for n in (0,1,3,64):
        m.begin(n)
        m.put(CTX+0x188,u32(1))
        m.put(CTX+20,words(OP,OP))
        m.call(11713,CTX,MAT,0)
        require(m.word(CTX+0x1D0)==POOL and m.word(CTX+24)==POOL+4096 and
                m.word(CTX+20)==POOL+((28+n*4+15)&~15),"Alternate allocation")

def programs(m):
    for index,variant,flags in product((0,5,27,125),(0,1,2,255),range(4)):
        m.begin()
        key = 0xCF351000|index
        m.put(MAP+8*index,words(MAT,123))
        m.put(MAT+20,u32(7))
        m.put(MGR+256+4*(7+variant),u32(DESC))
        m.put(DESC,u32(flags<<30))
        m.put(DESC+72,words(41,42,43))
        m.put(CTX+0x1E8,words(TEX,TEX+4))
        m.put(CTX+0x1BC,u32(0xABCD0018))
        m.put(CTX+0x188,u32(8))
        require(m.call(21294,MGR,MAT,variant)==DESC,"Material and variant")
        m.call(11687,CTX,key,variant)
        require(m.r[21294] in m.trace and m.word(CTX+0x1A0)==DESC and m.word(CTX+0x1E0)==key and
                m.word(CTX+0x1BC)==0xABCD0018|variant<<8 and m.word(CTX+0x188)==9 and
                m.get(CTX+0x194,12)==words(41,42,43) and
                m.word(CTX+0x190)==(TEX if flags&2 else m.word(m.r[11687]+160)) and
                m.word(CTX+0x18C)==(TEX+4 if flags&1 else m.word(m.r[11687]+164)),"Cached program")
        m.put(CTX+0x188,u32(8))
        m.put(DESC+72,words(51,52,53))
        m.call(11687,CTX,key,variant)
        require(m.r[21294] not in m.trace and m.word(CTX+0x188)==8 and m.word(CTX+0x194)==41,
                "Unchanged token and variant")
        m.put(MGR+256+4*(7+(variant^1)),u32(DESC))
        m.call(11687,CTX,key,variant^1)
        require(m.r[21294] in m.trace and m.word(CTX+0x194)==51,"New variant")
        m.put(DESC+72,u32(61))
        m.call(11687,CTX,key^0x1000,variant^1)
        require(m.r[21294] in m.trace and m.word(CTX+0x194)==61,"Same slot with a changed token")


def state(m):
    for mode,selector in product((0,8,16,64,88),(0,1,2,0xFF)):
        m.begin()
        m.put(CTX+76,u32(mode))
        m.put(CTX+56,u32(4))
        m.put(CTX+0x1BC,u32(selector<<8))
        m.put(CTX+0x188,u32(1))
        m.put(CTX+80,u32(6))
        require(m.call(11710,CTX)==0,"Prepare draw status")
        blocked = bool(mode&64)
        require((m.r[11713] in m.trace)!=blocked and m.word(CTX+80)==(6 if blocked else 4) and
                m.word(CTX+76)==(mode if blocked else mode|8),"Draw readiness")
    for mask,group in product((0,1,3,15),((65,65,66),(65,66,65),(66,66,65))):
        m.begin(4)
        n = feed(m,group,mask<<24)
        require(not m.events and m.word(CTX+0x1E0)==m.token and m.word(CTX+0x1A0)==DESC and
                all(m.r[i] in m.trace for i in (18953,18968,11687,21294,18924,11710,11713)),
                "Program path through the native producer")
        used = m.word(CTX+56)
        entries = [(m.word(KEY+j*8),m.word(KEY+j*8+4)) for j in range(used)]
        spans = [(m.word(p+20),m.word(p+24)) for _,p in entries]
        end = 0
        for size,ordinal in spans:
            require(end==ordinal and size,"Glyph span partition")
            end += size
        require(end==n and all(m.word(m.word(p+12)+24)==DESC for _,p in entries),
                "Shader descriptor on each group")
        require(m.call(11666,CTX)==used and m.get(m.word(CTX+52),8*used)==
                b"".join(words(*pair) for pair in sorted(entries,key=lambda pair:pair[0])),
                "Published group order")


def ordering(m):
    source = Random(4)
    m.begin()
    for count in (*range(24),31,32,33,63,64,65,127,128,129,255):
        for style in range(4):
            def make(i):
                if style==0:
                    return 0xFFFFFFFF-i
                if style==1:
                    return (i%3)*0x7FFFFFFF
                if style==2:
                    return source.randrange(1<<32)
                return 0x80000000
            entries = [(make(i),0x80A000+i*4) for i in range(count)]
            raw = b"".join(words(*pair) for pair in entries)
            expected = b"".join(words(*pair) for pair in sorted(entries,key=lambda pair:pair[0]))
            m.put(KEY,raw+b"edge")
            m.put(SCRATCH,bytes(len(raw))+b"edge")
            result = m.call(11680,KEY,count,SCRATCH)
            swap = ((count-1).bit_length()%2) if count else 0
            require(result==(SCRATCH if swap else KEY) and m.get(result,count*8)==expected and
                    m.get(KEY+count*8,4)==m.get(SCRATCH+count*8,4)==b"edge","Stable unsigned merge")
        m.put(CTX+52,words(KEY,count,256,256,SCRATCH))
        m.put(CTX+0x6AEC,u32(1))
        m.put(CTX+0x66EC,u32(TARGET))
        m.put(TARGET+8,words(TARGET+128,3))
        m.put(TARGET+128,words(2,0,1,9,1,7))
        require(m.call(11666,CTX)==count and
                m.get(TARGET+128,24)==words(1,9,1,7,2,0) and m.word(TARGET+8)==TARGET+128 and
                m.word(CTX+52)==result and m.get(result,count*8)==expected,"Main and auxiliary order")
    for count in (2,4,6):
        m.begin()
        m.put(CTX+52,words(KEY,0,32,32,SCRATCH))
        m.put(CTX+0x6AEC,u32(1))
        m.put(CTX+0x66EC,u32(TARGET))
        m.put(TARGET+8,words(KEY+512,count))
        m.put(KEY+512,b"".join(words(k,k) for k in reversed(range(count))))
        m.call(11666,CTX)
        require(m.get(KEY+512,8*count)==b"".join(words(k,k) for k in range(count)),
                "Auxiliary result copied back")


def survey(images):
    rows = lookup(images)
    result = {}
    for reg,r in rows.items():
        m = Draw(images[reg],reg,r)
        limits(m)
        initialize(m)
        bindings(m)
        snapshot(m)
        programs(m)
        state(m)
        ordering(m)
        scope = (11666,11669,11675,11680,11702,11706,11713,21257)
        counts = {i:m.summary[i] for i in scope}
        require(all(counts.values()) and (not result or result==counts),"Native draw controls")
        result = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in result.items()}
