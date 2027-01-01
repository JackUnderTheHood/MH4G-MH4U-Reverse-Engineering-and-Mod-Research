"""Check composite effect admission, parent class and clock dispatch with synthetic owners."""
from itertools import product

from actor_probes import load_word
from binding_probes import tail
from entry_checks import targets
from lighting_probes import (Lighting, lookup as lighting, words, OWNER, STATE, PEER, SPEC, VT, OUT, SYS,
                             OTHER, SESSION, TINT, ARENA, f32, u32, single, CAMERA)
from owner_probes import lookup as owners
from native_index import require
from region_fixture import measure

STARTS = (2674,2676,2678,5029,5032,19041,19128,19133,21453,21475,22243,22246,22249,22250)


def lookup(images):
    rows = lighting(images)
    binders = owners(images)
    for reg,r in rows.items():
        im = images[reg]
        r[2667],r[21152] = binders[reg][2667],binders[reg][21152]
        r[2674] = load_word(im,r["effect"]+132)
        targets(im,r,((22249,0x16e0,21453),(2674,16,19041),(19128,0x158,2676),(19128,0x6b4,19133),
                      (19128,0x748,2678),(5032,0x28,21475)))
        require(load_word(im,r[2674]+0x34)==r["clock"] and
                tail(im,r[5032]+0x44)==r[5029]+16,"Step rate and parent")
        r["class"] = tuple(load_word(im,r[21475]+0x4cc+4*j) for j in range(15))
        require(r["class"][:3]==tuple(load_word(im,r[21453]+0x204+4*j) for j in range(3)) and
                load_word(im,r[5029]+0x144)==r["global"] and load_word(im,r[2676]+0x124)==r["camera"],
                "Parent kind, camera and session")
        r["extra_class"] = load_word(im,r[21453]+0x210)
        targets(im,r,((2676,0x8c,23235),(22249,0x74,22233),(19128,0x280,2682)))
        r["ones"] = load_word(im,r[22243]+0x15c)
        r["rate"] = load_word(im,r[19041]+32)
        require(r["rate"]==load_word(im,r[2667]+0x100),"Shared rate fallback")
    return rows

PARENT = ARENA+0x110000
KIND = PARENT+0x8000
TAG = KIND+64
REAL = OTHER+0x4000
SLOTS = tuple(range(1,14))+(15,16)


class Cadence(Lighting):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(rate=OTHER)
        self.data(r['ones'],12)
        self.uc.mem_write(r['ones'],f32(1,1,1))
        for j,addr in enumerate((*r["class"],r["extra_class"])):
            self.data(addr,8)
            self.uc.mem_write(addr+4,u32(400+j))
        self.put(SESSION+0xc90,u32(15))
        self.put(PARENT,u32(VT))
        self.put(VT+20,u32(r[21428]))
        self.put(PARENT+0xe28,u32(OUT))
        self.put(PARENT+0xe30,u32(OUT))
        self.put(PEER+0x1f0,u32(0))
        self.put(VT+64,u32(r[22242]))
        self.put(VT+96,u32(r[22247]))
        self.put(PARENT+176,f32(1,0,0,0,0,1,0,0,0,0,1,0,1,3,5,1))
        self.stub = {r[21428]:lambda *_:KIND}

    def parent(self,k):
        self.put(KIND+4,u32(400+SLOTS.index(k) if k in SLOTS else 0))


def kinds(m):
    for k,parent in product((0,*SLOTS),(0,1)):
        m.parent(k)
        if parent:
            m.put(TAG+4,m.get(KIND+4,4))
            m.put(KIND+4,u32(3))
        m.put(KIND+16,u32(TAG if parent else 0))
        require(m.call(21475,SYS,PARENT,stubs=m.stub)==(k or 14) and
                len(m.events)==(SLOTS.index(k)+1 if k else 15),"Parent class and comparison order")
    require(m.call(21475,SYS,0)==0,"Null parent")
    m.put(KIND+16,u32(0))
    for k,bits in product((2,3,10),(*[1<<j for j in range(25)],0,10,0x1200,0x800006,0x104a)):
        m.parent(k)
        m.put(OUT+(0x478 if k==2 else 0x5f8),u32(bits))
        expected = 5 if bits&0x800000 else 3 if bits&512 else 1 if bits&6 else 2 if bits&0x1040 else 4 if bits&8 else 0
        require(m.call(21453,SYS,PARENT,stubs=m.stub)==(expected if k in (2,3) else 0),
                "Attachment response from two parent families")

def reason(m):
    for i,typ,linked,option,identifier,gate,deny in product(
            (5029,5032),(1,8,13,15),(0,1),(0,1),(0,15,255),(0,1),(0,1)):
        m.parent(typ)
        m.put(SPEC,bytes(32))
        m.put(SPEC+8,bytes([identifier,0,0 if i==5032 else typ]))
        m.put(SPEC+17,bytes([option if i==5032 else 1-option,option if i==5029 else 1-option,1]))
        m.put(TINT+32,u32(deny))
        m.put(PARENT+0xd2c,u32(1-gate if typ==8 else gate))
        m.put(PARENT+0xfc,u32(gate if typ==8 else 1-gate))
        m.call(i,SPEC,PARENT if linked else 0,stubs=m.stub,allow=((SPEC+10,1),(SPEC+16,1)))
        result = 1 if identifier==15 else 2 if identifier!=255 else 0
        if option and linked:
            if typ!=15 and not gate:
                result = 3 if i==5032 else 2
            elif identifier==255:
                result = 1
        require(m.get(SPEC+16,1)==bytes([2 if result==1 and deny else result]) and
                m.get(SPEC+10,1)==bytes([typ if linked or i==5029 else 0]),"Class, identity and restriction")
    m.put(TINT+32,u32(0))


def rate(m):
    for local,primary,global_rate,speed,factor in product((0,1),(20,25,30),(40,60),(.25,.5,1,2),(1,3)):
        m.put(SYS+40,f32(primary)+u32(local))
        m.put(OTHER+44,f32(global_rate))
        selected = primary if local else global_rate
        m.call(19041,SYS)
        require(m.bits()==f32(selected),"Manager rate selection")
        m.put(PEER+20,f32(speed))
        m.put(PEER+248,f32(30,0,factor))
        m.call(2674,PEER,allow=((PEER+252,4),))
        require(m.get(PEER+252,4)==f32(single(30/selected)*(speed*factor)),"Two scales and rate ratio")
    m.put(SYS+40,f32(60)+u32(1))
    m.put(PEER+20,f32(1))
    m.put(PEER+248,f32(60,0,1))


def stops(m):
    m.put(PEER,u32(VT))
    for bit in range(8):
        m.put(PEER+240,u32(bit|32))
        ret = m.call(2678,PEER,stubs=m.stubs_for(22242,22247),allow=((PEER+240,4),))
        require(ret==int(not bit&4) and m.word(PEER+240)==bit and len(m.events)==1
                and m.events[0][:2]==(m.r[22247 if bit&4 else 22242],PEER)
                and (not bit&4 or m.events[0][2]==1),"Stop service and latch")
    m.put(PEER,u32(m.r["effect"]))
    m.put(PEER+244,u32(SPEC))
    m.put(SPEC+104,u32(OUT))
    m.put(PEER+4,u32(3<<16))
    for mode,enabled,offset,selected,passed in product(range(5),(0,1),(0,24),(0,1),(0,1)):
        m.put(SPEC+144,u32(offset))
        word = 0x90000017|mode<<20|enabled<<27
        m.put(PEER+280,u32(word))
        m.put(CAMERA+28,u32(REAL if selected else 0))
        m.put(CAMERA+28+424,u32(0))
        qualify = bool(mode and enabled and offset)
        want = 4
        if qualify:
            want = 0 if mode==4 else 4 if selected and not passed else mode
        ret = m.call(2676,PEER,stubs={m.r[23235]:lambda *_:passed},allow=((PEER+280,4),))
        require(ret==want and m.word(PEER+280)==((word&0x0fffffff)|want<<28) and
                len(m.events)==int(qualify and selected),"Requested mode and camera predicate")
    m.put(PEER+240,bytes(48))
    m.put(PEER+4,u32(1))

def follow(m):
    for mode,gates,ok in product((0,1,2,3,4,15),(0,1,4,32,64,68,0x8000,0x10000,0x20000,0x400,0x60007),(0,1)):
        m.put(PEER+0x274,u32(gates))
        m.put(PEER+0x298,f32(3,1,.5))
        m.put(PEER+48,u32(PARENT))
        m.put(PARENT+96,f32(4,6,2))
        m.put(PEER+96,f32(2,1,3,7))
        m.put(PEER+0x114,u32(mode<<28|7))
        m.put(PEER+0x21a,bytes([1 if ok else 8]))
        m.put(PEER+0x221,bytes(3))
        m.call(22243,PEER,allow=((PEER+96,16),(PEER+276,4),(PEER+0x221,3)))
        v = 2 if gates&0xb94 else mode
        if gates&0x403 and v in (0,1,2):
            v = 3
        factors = (24,6,3,0) if gates&32 and ok and not gates&64 else (6,1,1.5,0)
        require(m.word(PEER+276)==(v<<28|7) and m.get(PEER+96,16)==f32(*(factors if gates else (2,1,3,7)))
                and m.get(PEER+0x221,3)==bytes([(gates>>j)&1 for j in range(15,18)]),
                "Mode override, eligible parent factors and three latches")
    for state,opt,mode in product((0,1,2,3,8,9),(0,1,2,0x1000),(0,3)):
        m.put(PEER+0x274,u32(opt))
        m.put(PEER+0x114,u32(mode<<28))
        m.put(PEER+0x278,f32(7,3,9))
        m.put(PEER+48,words(PARENT if state else 0,0xffffffff))
        m.put(PEER+64,f32(12,5,19,3))
        m.put(PEER+80,bytes(16))
        m.put(PARENT+4,u32(state))
        m.put(PEER+0x21a,bytes([13]))
        m.parent(13)
        m.call(22249,PEER,stubs={**m.stub,**m.stubs_for(22233)},allow=((PEER+48,4),(PEER+64,32)))
        active = (state&7) in (1,2)
        unchanged = not opt or not state or active and not mode
        wanted = (12,5,19,3) if unchanged else (8,3 if opt==1 else 6,14,0) if active else (7,3,9,0)
        require(m.word(PEER+48)==(PARENT if state and (active or not opt) else 0) and
                m.get(PEER+64,16)==f32(*wanted) and m.get(PEER+80,16)==(f32(0,0,0,1) if active and not unchanged else bytes(16)) and
                len(m.events_of(22233))==int(not active and opt==0x1000),"Fallback and parent translation")
    m.put(PEER+0x274,u32(0))

def clock(m):
    m.put(PEER+48,u32(0))
    m.put(PEER+0x1f4,u32(REAL))
    m.put(PEER+0x1e4,u32(0x20003))
    m.put(PEER+0x118,u32(0))
    m.put(PEER+240,u32(0))
    m.put(PEER+0x1f0,u32(0))
    current = f32(2,-1,6,4)
    delta = f32(1,-2,-3,9)
    def shift(cpu,p,slot,*_):
        require(p==PEER,"Transform owner")
        cpu.put(slot+48,f32(5,8,4,0))
        return 0
    for active,flag,block in product((0,1),(0,128),(0,1)):
        for j in range(3):
            p = REAL+304*j
            m.put(p+48,current)
            m.put(p+208,delta)
            m.put(p+268,words(active if j!=1 else 0,flag if j!=2 else 0))
        m.put(PEER+280,u32(block<<25))
        e = m.word(m.r["effect"]+232)
        m.call(19133,PEER,stubs={e:shift},allow=((REAL+208,16),))
        called = active and flag and not block
        want = f32(4,7,-5,0) if called else f32(1,-2,-3,0) if active and flag else delta
        require(m.get(REAL+208,16)==want and m.get(REAL+512,16)==m.get(REAL+816,16)==delta
                and len(m.events)==int(bool(called)),"Only active flagged transforms retain new displacement")
    m.put(PEER+0x1e4,u32(0))
    m.put(PEER+0x1f4,u32(0))
    m.put(PEER+0x118,u32(1<<24))
    m.put(PEER+0x11c,u32(0))
    m.put(PEER+0x1d0,u32(0))
    m.put(PEER+0x1e0,u32(0))
    m.put(PEER+0x1b4,u32(0))
    m.put(PEER+0x204,u32(0))
    m.put(PEER+0x20c,u32(0))
    m.put(PEER+248,f32(60,0,1))
    for first,hold,bias,step,previous in product((0,1),(0,64),(1,2,4),(.125,.25,.5,1,2,3),(0.,.25,.875,1.)):
        m.put(PEER+0xf0,u32(first|hold))
        m.put(PEER+20,f32(step))
        m.put(PEER+0x104,f32(previous)+words(0,71,bias<<16))
        m.call(19128,PEER,stubs=m.stubs_for(2678),allow=((PEER,0x280),))
        f = previous if first else step+previous
        n = int(f)+(bias-1 if first else 0)
        frac = f-int(f)
        require(m.get(PEER+0x104,16)==f32(frac)+words(int(256*frac),71+(0 if hold else n),(bias<<16)|n)
                and m.word(PEER+0x20c)&65535==n and m.word(PEER+0xf0)&1==0 and
                len(m.events_of(2678))==1,"Owner accumulation, first-step bias and empty-chain handoff")

def outer(m):
    m.globals(lighting=0)
    m.put(PEER+0x274,u32(0))
    m.put(PEER+0x114,u32(0))
    m.put(PEER+0x118,u32(0x49000000))
    m.put(PEER+0x228,u32(0))
    m.put(PEER+48,u32(PARENT))
    m.put(PEER+4,u32(1))
    m.put(PARENT+4,u32(1))
    m.put(PEER+20,f32(1))
    m.put(PEER+0xf0,u32(0))
    for k,identity,active in product((1,8,13,15),(0,15,255),(1,3)):
        m.put(PEER+48,u32(PARENT))
        m.put(PEER+4,u32(1))
        m.parent(k)
        m.put(PARENT+4,u32(active))
        m.put(PEER+0x218,words(identity,0,0))
        m.put(PEER+0x23c,u32(0))
        m.put(PEER+0x260,u32(0x4111))
        m.put(PEER+0x118,u32(0x49000000))
        m.put(PEER+0x10c,u32(47))
        m.put(PEER+0x104,bytes(8))
        m.call(22246,PEER,stubs=m.stub,allow=((PEER+0x118,4),(PEER+0x21a,1),(PEER+0x220,1),
                                         (PEER+0x23c,4),(PEER+0x260,4)))
        require(m.word(PEER+0x118)==0x41000000 and m.get(PEER+0x21a,1)==bytes([k])
                and m.get(PEER+0x23c,4)==f32(1) and m.word(PEER+0x260)==0,"Composite preparation")
        admitted = k==13 or active==3
        m.call(22250,PEER,stubs=m.stubs_for(2678),allow=((PEER,0x280),))
        require(m.word(PEER+0x10c)==47+int(admitted) and m.word(PEER+4)==(0x801 if identity==15 else 1)
                and (m.r[19128] in m.trace)==admitted,"Parent filter and clock handoff")



def retained_rate(m):
    for use,source,default in product((0,1),(24,30,60),(30,50,60)):
        m.put(SPEC,bytes(200))
        m.put(SPEC+100,f32(source))
        m.put(OTHER+44,f32(default))
        m.put(PEER+244,bytes(8))
        m.put(PEER+20,f32(.5))
        m.put(PEER+256,f32(1))
        m.put(PEER+8,u32(37))
        m.put(SYS+40,f32(60)+u32(1))
        m.call(2667,PEER,SPEC if use else 0,stubs=m.stubs_for(21152),
               allow=((PEER+8,4),(PEER+240,12),(PEER+280,4)))
        n = source if use else default
        require(m.word(PEER+244)==(SPEC if use else 0) and m.get(PEER+248,4)==f32(n)
                and [v[0] for v in m.events_of(21152)]==([SPEC] if use else []),"Copied rate bits")
        m.call(2674,PEER,allow=((PEER+252,4),))
        require(m.get(PEER+252,4)==f32(single(n/60)*.5),"Floating rate consumer")
    require(m.summary.pop(2667)==18,"Retain controls already represented in owner probes")
    m.put(PEER+240,bytes(48))


def survey(images):
    return measure(images,lookup,STARTS,Cadence,(kinds,reason,retained_rate,rate,stops,follow,clock,outer))
