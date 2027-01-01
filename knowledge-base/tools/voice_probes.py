"""Test request ownership up to synthetic voice admission and release, without a mixer."""

from itertools import product
from struct import pack

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
import sound_probes as s
from replay_native import u32, h16
from sound_probes import (Sound, MAN, QUEUE, RING, BANK, GROUPS, SAMPLES, SLOT,
                          DATA, REQUEST, INDEX, ARG, MASK, TOOLS)
from stock_flow import REGIONS

V = MAN+0x18
STRIDE = 0x3d0
CHECK = (20892,20905,20911,20959,20978,20984,20988,24454)


def lookup(images):
    lens = {20892:0x100,20911:0x94,20959:0x9c,20978:0x4c,20984:0x70,20988:0x1c0,24454:0xf4}
    rs = s.lookup(images)
    for reg,p in recover(images,{i:(0,n) for i,n in lens.items()}).items():
        im,r = images[reg],rs[reg]
        r.update(p)
        targets(im,r,((20892,0xac,20911),(20892,0x170,20978),(20905,0x2bc,24454),
                      (20905,0x310,20911),(20905,0x364,23266),(20905,0x3cc,20892),
                      (20905,0x3dc,20984),(20905,0x3f8,21153),(20905,0x408,21152),
                      (20905,0x43c,21152),(20905,0x450,21152),(20905,0x664,20988),
                      (20978,0x18,21153),(20978,0x2c,21153),(20978,0x40,21153),
                      (20984,8,20959),(20988,0x30,23266),(24454,0x18,23266)))
        require(load_word(im,r[20905]+0x794)==load_word(im,r[20988]+0x1f0)==r["manager"],
                "Voice manager identity")
        r["base3"] = load_word(im,r[20959]+0x1b4)
        r["base4"] = load_word(im,r[20959]+0x1bc)
    return rs


class Voice(Sound):
    def __init__(self,image,reg,r):
        super().__init__(image,reg,r)
        # Only synthetic defaults. No inference about the live vectors.
        for page in sorted({(r[k]+i)&~4095 for k in ("base3","base4") for i in (0,15)}):
            require(page>=0x100000+len(image) and page+4096<s.ARENA,"Default vector region")
            if not any(low<=page<=high for low,high,_ in self.uc.mem_regions()):
                self.uc.mem_map(page,4096,self.lib.UC_PROT_READ)
        self.ops = {r[k]:lambda *_:0 for k in (21152,21153,316,318)}

    def prepare(self):
        self.put(MAN,bytes(0xa000))
        self.put(QUEUE+8,u32(1))
        self.put(REQUEST,bytes(144))
        self.put(REQUEST+100,u32(DATA)+u32(1)+u32(DATA))
        self.put(DATA,h16(72)+bytes([72,127])+u32(0)+u32(1)+bytes(80))
        self.put(DATA+20,bytes([35,1]))
        self.put(DATA+28,h16(65535)+h16(21))
        self.put(DATA+88,u32(BANK))
        self.put(BANK+100,u32(1)+u32(GROUPS)+u32(1)+u32(SAMPLES))
        self.put(GROUPS,u32(21+(1<<17))+u32(SAMPLES)+u32(0))
        self.put(SAMPLES,bytes(84))
        self.put(SAMPLES+8,b"\x01")
        self.put(SAMPLES+21,bytes([72,72]))
        self.put(SAMPLES+32,bytes([0,127]))
        self.put(QUEUE+48,u32(RING)*3)
        self.put(SLOT,u32(REQUEST)+u32(72)+u32(475)+u32(1)+bytes(36)+u32(REQUEST))
        self.put(ARG,pack("<4I",SLOT,REQUEST,DATA,72)+bytes([255,255]))


def clear(m):
    m.prepare()
    for fill,idx in product((0,1,170,255),(20959,20984)):
        m.put(V,bytes([fill])*STRIDE+b"tail")
        m.call(idx,V,allow=((V,STRIDE),))
        expect = 0x01010101*fill
        require(m.get(V+4,2)==bytes(2) and m.word(V+8)==0 and m.word(V+12)==MASK
                and m.word(V+16)==MASK and m.word(V+36)==0 and m.word(V+48)==MASK
                and m.word(V+112)==0x3f800000 and m.word(V+116)==MASK and
                m.word(V+0x210)==expect and m.get(V+STRIDE,4)==b"tail","Voice reset")
        if idx==20984:
            require(m.word(V+0x214)==0 and m.word(V+0x280)==0x3f800000 and
                    m.word(V+0x284)==0 and m.word(V+0x270)==(expect&~3) and
                    m.word(V+0x3cc)==((expect&~255)|15),"Extended voice reset")
    for request,bank,resource in product((0,REQUEST),(0,BANK),(0,TOOLS)):
        for pos,ptr in ((0x290,request),(0x210,bank),(0x1fc,resource)):
            m.put(V+pos,u32(ptr))
        m.call(20978,V,allow=[(V+p,4) for p in (0x290,0x210,0x1fc)],stubs=m.ops)
        require([e[:2] for e in m.events]==[(m.r[21153],p) for p in (request,bank,resource) if p]
                and all(not m.word(V+p) for p in (0x290,0x210,0x1fc)),"Release and clear references")


def reserve(m):
    m.prepare()
    for size in range(6):
        m.put(QUEUE+8,u32(size))
        for first in range(size):
            for i in range(size):
                m.put(V+i*STRIDE+4,bytes([int(i<first),0]))
            require(m.call(20892,MAN,37,1)==V+first*STRIDE,"First free voice")
    m.put(QUEUE+8,u32(3))
    m.put(TOOLS+12,u32(m.r[318]))
    for a,b,c,e,locked,admit in product((7,8,9),(7,8,9),(7,8,9),(2,3,4),(0,1),(0,1)):
        scores = (a,b,c)
        order = (e,4,3)
        for i,k in enumerate(scores):
            v = V+i*STRIDE
            m.put(v,u32(TOOLS)+bytes([1,1]))
            m.put(v+36,u32(k))
            m.put(v+48,u32(order[i]))
            m.put(v+0x270,u32(locked if not i else 0))
        expected = min((i for i in range(3) if not(i==0 and locked and not admit)),
                       key=lambda i:(scores[i],order[i],i))
        hit = m.call(20911,MAN,0,1,MASK,stack=(MASK,MASK,MASK,admit))
        require(hit==V+expected*STRIDE,"Priority, age and tie")
    for score,tie in product(range(6,11),(0,1,2)):
        m.put(QUEUE+8,u32(1))
        m.put(V+4,bytes([1,1]))
        m.put(V+36,u32(8))
        m.put(V+0x270,u32(0))
        move = score>8 or score==8 and tie==1
        out = m.call(20892,MAN,score,tie,allow=((V+5,1),) if move else (),stubs=m.ops)
        require(out==(V if move else 0) and len(m.events)==int(move),"Preemption gate")
    m.put(QUEUE+8,u32(0))
    require(not m.call(20892,MAN,255,1),"Missing pool")


def repeat(m):
    m.prepare()
    m.put(QUEUE+0x33c,u32(80))
    m.put(V+0xf0,u32(60))
    m.put(V+0xf8,u32(16))
    for mark,active,live,pending,elapsed,wrong in product((0,1,2),(0,1),(0,1),(0,1,2),(0,1,4,5),(0,1,2)):
        m.put(SAMPLES+9,bytes([int(mark>0),8 if mark==2 else 0]))
        m.put(V+4,bytes([active,pending]))
        m.put(V+0xfc,u32(live))
        m.put(V+0x210,u32(BANK+(wrong==1))+u32(int(wrong==2)<<16))
        m.put(MAN+0x98fc,u32(elapsed))
        gate = elapsed>4 if active and live else pending==1 and elapsed>0
        require(m.call(24454,MAN,BANK,0)==int(mark==1 and not wrong and gate),"Request repeat guard")


def gain(m):
    from struct import unpack
    for lo,hi,pitch,override in product((-96,-95,-6,-1.5,0,6),(-96,-6,-2,0,1),(-700,0,600,800),(0,1)):
        m.prepare()
        if override:
            m.put(ARG+16,bytes([75,0]))
        m.put(DATA+36,pack("<ffi",lo,hi,pitch))
        out = m.call(20905,MAN,SAMPLES,ARG,allow=((V,STRIDE),(QUEUE+0x340,4)),stubs=m.ops)
        require(out==1 and m.word(V+120)==(pitch&MASK) and m.word(V+36)==(75 if override else 35)
                and m.word(V+40)==(0 if override else 1) and m.word(V+48)==1,"Queued voice identity")
        for off,value in ((112,lo),(132,hi)):
            expected = 10**(0.05*value) if value>-96 else 0
            if off==132 and expected<0.001:
                expected = 0
            require(abs(unpack("<f",m.get(V+off,4))[0]-expected)<0.000002,"Voice level")
    for ready,source,free in product((0,1),(0,1,2),(0,1)):
        m.prepare()
        m.put(QUEUE+8,u32(free))
        m.put(SAMPLES,u32(TOOLS if source else 0)+bytes(4)+bytes([ready]))
        if source:
            m.put(TOOLS,u32(INDEX))
            m.put(TOOLS+124,u32(int(source==2)))
            m.put(INDEX+80,u32(m.r[318]))
            m.put(INDEX+112,u32(m.r[316]))
        accepted = bool(free and (source==2 or not source and ready))
        result = m.call(20905,MAN,SAMPLES,ARG,allow=((V,STRIDE),(QUEUE+0x340,4)) if accepted else (),
                        stubs=m.ops)
        require(result==int(accepted) and m.word(QUEUE+0x340)==int(accepted),"Voice candidate refusal")


def setup(m):
    m.prepare()
    for kind,root,code in product((0,1,7),(0,1),range(128)):
        m.put(V,bytes(STRIDE))
        m.put(V+36,u32(50))
        m.put(V+0x210,u32(BANK))
        m.put(SAMPLES+8,bytes([kind,root]))
        m.put(SAMPLES+20,b"\x3c")
        m.call(20988,V,21,0,127,stack=[code],allow=((V,STRIDE),))
        require(m.word(V+0x200)==50 and m.word(V+0x218)&15==kind,"Selector setup")
        if kind==1:
            key = 60 if root else code
            distance = key-57 if key<48 else key-93 if key>=96 else key%12-9
            require(m.get(V+0x284,4)==pack("<f",distance*100.),"Selector range")


def joined(m):
    for request,selector,capacity,full in product((72,82),(71,72,73),(0,1),(False,True)):
        m.prepare()
        m.put(QUEUE+8,u32(capacity))
        m.put(DATA+2,bytes([selector]))
        m.put(DATA+36,pack("<ffi",-6,-6,800))
        if full:
            m.put(QUEUE+48,u32(RING+64))
        m.call(21007,MAN,REQUEST,request,475,stack=[0,0],stubs=m.ops,allow=((RING,64),(QUEUE+52,4)))
        if full:
            require(m.word(QUEUE+52)==RING and m.get(RING,64)==bytes(64),"Full sound ring")
            continue
        require(m.word(QUEUE+52)==RING+64 and m.get(RING,12)==pack("<III",REQUEST,request,475),
                "Command was not retained")
        m.put(QUEUE+56,u32(RING+64))
        allow = ((V,STRIDE),(QUEUE+0x340,4),(RING,64),(QUEUE+48,4),(QUEUE+60,4))
        m.call(20835,MAN,allow=allow,stubs=m.ops)
        ok = bool(capacity and selector==72 and request==72)
        require(m.word(QUEUE+0x340)==int(ok) and m.get(RING,64)==bytes(64) and
                m.word(QUEUE+48)==RING+64 and (m.r[20984] in m.trace)==ok,"Voice transfer")
        expected = [(m.r[21152],REQUEST),(m.r[21152],BANK)] if ok else []
        require([x[:2] for x in m.events]==expected+[(m.r[21153],REQUEST)],"Queue and voice lifetime")
        if ok:
            require(m.word(V+0x290)==m.word(V+8)==REQUEST and m.word(V+0x210)==BANK and
                    m.word(V+12)==72 and m.word(V+16)==475 and m.word(V+120)==800,"Voice fields")


def survey(images):
    rs = lookup(images)
    tests = []
    for reg,r in rs.items():
        m = Voice(images[reg],reg,r)
        for task in (clear,reserve,repeat,gain,setup):
            task(m)
        tests.append(m.summary.copy())
        joined(m)
    require(tests[0]==tests[1]==tests[2] and set(tests[0])==set(CHECK),"Unequal voice checks")
    return {i:(*(rs[g][i] for g in REGIONS),tests[0][i]) for i in CHECK}
