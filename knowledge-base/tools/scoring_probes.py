"""Check distance bands and two independent monster score updates on synthetic actors."""
from __future__ import annotations

import itertools
import struct

from actor_probes import load_word, jump
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, u32, h16
from selection_probes import floats
from stock_flow import BASE, REGIONS

O = ARENA+0x1000
S = ARENA+0x5000
MAN = ARENA+0x11000
REC = ARENA+0x13000
TUNE = REC+0x1000
ALT = TUNE+0x1000
DIST = ALT+0x400
WEIGHT = ALT+0x500
HUNTERS = [ARENA+0x20000+i*0x10000 for i in range(4)]
OTHERS = [ARENA+0x60000+i*0x10000 for i in range(2)]
PEER = ARENA+0x90000
CONTROL = ARENA+0xA0000
BANDS = (100,200,400,600)
DEFAULT = (150,7,5,2,-1,-2,50)
CUSTOM = (121,91,62,31,-7,-5,12)


def lookup(images):
    starts = recover(images,{
        15944:(0x320,0x4B0),16169:(0,0x88),15810:(0,0x474),15858:(0,0xC4),15859:(0,0x1B4),15947:(0,0x58),15950:(0,0x18),
        15965:(0,0x50),15966:(0,0x88),15967:(0,0x50),15969:(0,20),16038:(0,0xF8),
        16059:(0,0x70),16067:(0,0x18),16091:(0,0x2BC),16129:(0,48),16130:(0,56),
        16219:(0,0x3D4),16221:(0,0x48),16521:(0,0x48C)})
    for reg,row in starts.items():
        image = images[reg]
        base = row[15944]
        require([load_word(image,base+0x194+4*i)-base for i in range(9)]==
                [0x1B8,0x274,0x1184,0x1C4,0x1F0,0x21C,0x2A0,0x2CC,0x320],"Selection modes")
        targets(image,row,[(15944,0x67C,16169),(15944,0xA5C,16169),(15944,0xFC4,16169),(15810,0xEC,16221),(15810,0x100,16221),(15859,0xA8,16067),
             (15858,0x44,15947),(16219,0x184,15947),(16521,16,16221),
             (16521,0x12C,16219),(16521,0x2D0,16219),(16521,0x4C4,16219),
             (16091,32,16038),(16091,0xFC,15967),(16091,0x118,16059),
             (16091,0x19C,15966),(16091,0x220,15965)])
        for pairs in (((15810,0x284),(15859,0x8C),(16219,0x94),(16091,0x270)),
                      ((15810,0x29C),(16219,0x244),(16038,0x30)),
                      ((15810,0x400),(15858,0x2C),(16521,0x228)),
                      ((15810,0x80),(15859,0x40),(16521,0x50),(16091,0x6C))):
            require(len({jump(image,row[i]+k) for i,k in pairs})==1,"Score path disagrees")
    return starts


def s32(value):
    return struct.pack("<i",value)


def clip(x,cap=40000):
    return max(0,min(x,cap))


def f32(n):
    return struct.unpack("<f",floats(n))[0]


def zero(*_):
    return 0


def yes(*_):
    return 1


def primary(cpu,manager,k,*_):
    require(manager==MAN and k<4,"Unexpected hunter slot")
    return HUNTERS[k]


def secondary(cpu,_,k,*args):
    require(k<2,"Unexpected secondary slot")
    return OTHERS[k]


def make_fixture(image,reg,row):
    m = Replay(image,reg)

    def call(i,k):
        return jump(image,row[i]+k)

    def literal(i,k):
        return load_word(image,row[i]+k)

    def invoke(i,*args,stubs=None,stack=()):
        return m.run(i,row[i],O,*args,stubs=stubs,stack=stack)

    def state(off,count=1):
        return struct.unpack("<"+"i"*count,m.get(S+off,4*count))

    for i,k in ((15810,0x47C),(15859,0x1B4),(16521,0x490),(16091,0x2C4)):
        m.bind(literal(i,k),MAN)
    getter = call(16221,0x24)
    m.bind(load_word(image,getter+20),CONTROL)
    for key in (1,2,0x59):
        m.put(CONTROL+key*4,u32(CONTROL+0x200))
    m.put(CONTROL+0x200,u32(REC))
    m.put(REC+0x50,u32(REC+0x100))
    m.put(REC+0x100,h16(2700))
    m.put(REC+0xB4,u32(TUNE))
    vec = literal(16219,0x3D4)
    if vec+12>BASE+len(image):
        require(vec<0x02000000 and vec%4096<=4084,"Unexpected vector")
        m.uc.mem_map(vec&~4095,4096,m.lib.UC_PROT_READ)
    m.uc.mem_write(vec,bytes(12))
    traits2 = load_word(image,literal(16521,0x4AC)+8)
    require(BASE+len(image)<=traits2<0x02000000 and traits2%4096<=4072,"Expected external trait state")
    m.uc.mem_map(traits2&~4095,4096,m.lib.UC_PROT_READ)
    m.uc.mem_write(traits2,bytes(24))
    for i,hunter in enumerate(HUNTERS):
        b = hunter+0x1000
        m.put(hunter+0xE30,u32(b))
        m.put(hunter+0xA29C,u32(hunter+0xB000))
        m.put(b+0x33,bytes([i]))
    for actor in OTHERS+[PEER]:
        m.put(actor+0xE28,u32(actor+0x1000))
        m.put(actor+0x3C78,u32(actor+0x5000))

    def reset():
        m.put(S,bytes(0x8000))
        m.put(O+0xE28,u32(S))
        m.put(O+20,floats(1))
        m.put(S+0x1C0,b"\1")
        m.put(S+0x400,floats(1))
        m.put(MAN+0xAA8,u32(4))
        m.put(TUNE+0x20,u32(ALT)+u32(0))
        m.put(ALT,u32(DIST)+u32(0))
        m.put(DIST,floats(*BANDS))
        for actor in HUNTERS+OTHERS:
            m.put(actor+0x1008,bytes(32))
            m.put(actor+0x1027,b"\0")
            m.put(actor+0x1370,bytes(2))
            m.put(actor+0x57C8,bytes(4))
        m.put(PEER+0x1000,bytes(0x300))
    stubs = {call(15810,0x80):primary,call(15810,0x90):yes,call(15810,0xB0):zero,
             call(15810,0x400):secondary,call(15810,0x414):zero,call(15810,0x54C):zero}
    return m,invoke,reset,call,literal,state,stubs


def threshold_cases(f):
    m,invoke,reset,call,literal,state,stubs = f
    reset()
    for value in (0,1,2,4,5,128,255):
        for k in range(4):
            m.put(S+0x290,bytes([value]))
            require(invoke(16067,k)==(value>>k&1),"Eligibility bit")
    for bits,mask,value in itertools.product((0,1,2,65535),(1,2,3,4),(-5,0,1,3600)):
        m.put(S+0x3D8,h16(bits)+h16(123))
        require(invoke(15950,mask)==int(bool(bits&mask)),"Control bit test")
        invoke(16130,value&0xFFFFFFFF,7)
        require(m.get(S+0x3D8,8)==h16(bits|2)+h16(123)+floats(value) and
                m.get(S+0x3E1,1)==b"\7","Timer set")
        invoke(16129)
        require(m.get(S+0x3D8,8)==h16(bits&~2)+h16(123)+floats(0) and
                m.get(S+0x3E1,1)==b"\7","Timer cancel")
    for base,override in itertools.product((0,REC),(0,ALT)):
        m.put(CONTROL+0x200,u32(base))
        m.put(S+0x580,u32(override))
        require(invoke(16221)==(ALT+100 if override else TUNE if base else 0),"Tune precedence")
    for flag,disabled,area in itertools.product((0,1),repeat=3):
        reset()
        actor = OTHERS[0]
        m.put(actor+0x57CB,bytes([disabled]))
        m.put(actor+0x1027,bytes([area]))
        require(invoke(15947,actor,stubs={call(15947,20):lambda *_:flag})==
                int(not (flag or disabled or area)),"Second set eligibility")
    for mask,reject in itertools.product((0,1,2,15),(0,1)):
        reset()
        m.put(S+0x290,bytes([mask]))
        m.put(S+0x198,floats(10,20,30))
        for k,a in enumerate(HUNTERS):
            m.put(a+0x1010,floats(10+3*k,20+4*k,30+12*k))
        m.put(HUNTERS[1]+0x1009,bytes([reject]))
        m.put(HUNTERS[3]+0x1371,bytes([8*reject]))
        invoke(15859,stubs=stubs)
        expect = [13*k if not (reject and k%2) else -1 for k in range(4)]
        require(m.get(S+0x37C,16)==floats(*expect) and m.get(S+0x34A,1)==
                bytes([int(not (mask&(5 if reject else 15)))]),"Three-axis distance or availability flag")
        for k,a in enumerate(OTHERS):
            m.put(a+0x1008,floats(10,20+3*(k+1),30+4*(k+1)))
        m.put(OTHERS[1]+0x57CB,bytes([reject]))
        invoke(15858,stubs=stubs)
        require(m.get(S+0x38C,8)==floats(5,-1 if reject else 10),"Two-slot distances")
    for k,old,delta,species in itertools.product((0,3,4,255),(0,120,19999),(-8,0,3,30000),(1,0x59)):
        reset()
        m.put(S+0x1C0,bytes([species]))
        expected = [old]*6
        m.put(S+0x330,s32(old)*6)
        invoke(16059,k,delta&0xFFFFFFFF)
        if k<4 and (species!=0x59 or delta>0):
            expected[k] = clip(old+delta,20000)
        require(state(0x330,6)==tuple(expected),"Primary update clamp")

    for species,fast,program in itertools.product((1,0x59),(0,1),(0,3)):
        reset()
        m.put(S+0x1C0,bytes([species]))
        m.put(S+0x348,bytes([fast]))
        m.put(S+0xB0C,bytes([program]))
        prior = (1,999,20000,20005,140,30000)
        m.put(S+0x330,struct.pack("<6i",*prior))
        m.put(S+0x37C,floats(-1,-1,-1,-1,-1,-1))
        invoke(15810,stubs=stubs)
        want = prior if species==0x59 or (program and not fast) else tuple(
            clip(v-(20000 if fast else 2),20000) for v in prior)
        require(state(0x330,6)==want,"Fast reduction or program bypass")

    for custom,step,dist,mode,halves in itertools.product(
            (0,1),(0.5,1,2),(-1,0,100,101,200,201,400,401,600,601),(0,2),(0,1)):
        reset()
        rates = CUSTOM if custom else DEFAULT
        if custom:
            m.put(ALT+4,u32(WEIGHT))
            m.put(WEIGHT,struct.pack("<7i",*rates))
        m.put(O+20,floats(step))
        m.put(S+0x34C,bytes([mode]))
        m.put(S+0x290,b"\x05\0\x01")
        m.put(S+0x330,s32(500)*6)
        m.put(S+0x37C,floats(*([dist]*6)))
        m.put(HUNTERS[0]+0x1370,bytes([halves]))
        m.put(OTHERS[1]+0x57C8,bytes([halves]))
        gates = {**stubs,call(15810,0x54C):lambda cpu,actor,*_:int(actor==OTHERS[0] and halves)}
        invoke(15810,stubs=gates)
        want = []
        for k in range(6):
            rate = rates[5 if dist<0 else sum(dist>x for x in BANDS)]
            if halves and k in (0,5):
                if rate>0:
                    rate //= 2
            elif mode==2 and k in (0,2,4):
                rate += rates[6]
            if halves and k==4 and rate>0:
                rate //= 2
            want.append(500+int(step*rate))
        require(state(0x330,6)==tuple(want),"Band, bonus, halving or step")


def hit_cases(f):
    m,invoke,reset,call,literal,state,stubs = f
    for old,delta in itertools.product((0,100,39999),(-200,0,3,50000)):
        reset()
        m.put(S+0x298,s32(old)*38)
        for i,k in ((15965,31),(15966,1),(15967,3)):
            arg = delta&0xFFFFFFFF
            hooks = {**stubs,call(15966,0x24):yes,call(15966,0x38):yes}
            invoke(i,k,arg,stubs=hooks)
            value = delta//2 if i==15966 and delta>0 else delta
            off = {15965:0x2B0,15966:0x2A8,15967:0x298}[i]
            require(state(off+4*k)==(clip(old+value),),"Accumulated score bounds")
        require(invoke(15969,3)==clip(old+delta) and invoke(15969,0)==old,"Score reader")

    # One-time scaling and the mask it records have a separate owner from the score arrays.
    for amount,factor,mode in itertools.product((-12,0,1,25,100,20000),(0.5,1,2),(0,1,2)):
        reset()
        m.put(S+0x400,floats(factor))
        result = invoke(16038,amount&0xFFFFFFFF,mode,2,stubs={call(16038,0x54):zero})
        n = int(amount*factor)
        expected = amount if amount<=0 else max(1,((n+32768)%65536)-32768)
        require(result==expected&0xFFFFFFFF,"Normal signed scaling")
    for mode,prior,exception in itertools.product((0,1,2),(0,1),(0,67,68)):
        reset()
        m.put(S+0x554,b"\1")
        m.put(S+0x500,u32(4 if prior else 0))
        m.put(S+0x4B0,bytes([exception]))
        result = invoke(16038,10,mode,4,stubs={call(16038,0x54):zero})
        expected = 10 if prior or exception else (30,20,10)[mode]
        require(result==expected and state(0x500)==(4,),"First flagged multiplier or recorded bit")

    for mode,amount in itertools.product(range(4),(-2,0,1,13,125)):
        reset()
        m.put(MAN+0xAA8,u32(2))
        m.put(S+0x290,bytes(4))
        hooks = {**stubs,call(16038,0x54):zero,call(16091,0x90):zero,call(16091,0xC0):zero,
                 call(16091,0x130):zero,call(16091,0x1B8):zero,call(15966,0x24):zero}
        invoke(16091,mode,1,amount&0xFFFFFFFF,stack=(0,),stubs=hooks)
        scores = [0]*38
        index = (1,7,5,0)[mode]
        scores[index] = clip(50+amount*(20,15,12,10)[mode],2000)
        if mode==3:
            scores[1] = scores[0]
        raised = mode==0 and amount>0
        require(state(0x298,38)==tuple(scores) and state(0x330,4)==(0,20000*raised,0,0) and
                m.get(S+0x290,1)==bytes([2 if mode==0 else 0]) and
                m.get(S+0x358,4)==floats(2700 if mode==0 else 0),"Per-mode transfer or timer")


def traits(m,kind,slot=0):
    if kind==1:
        return HUNTERS[slot]
    if kind==2:
        return OTHERS[slot]
    m.put(PEER+0x1140,b"\1")
    m.put(PEER+0x11C0,b"\2")
    return PEER


def weights(f):
    m,invoke,reset,call,literal,state,stubs = f
    base = {**stubs,call(16219,0x278):zero,call(16219,0x4AC):zero,call(16219,0xBC):zero,
            call(16219,0xE8):zero,call(16219,0xFC):zero,call(16219,0x1B0):zero,
            call(16219,0x1CC):zero}
    rates = (17,11,7,3,-3,9,-13,-20)
    for kind,mode,dist,bonus,previous in itertools.product((1,2,3),(0,1),(0,100,101,201,401,601),(0,1),(0,1)):
        reset()
        actor = traits(m,kind)
        m.put(S+0x34C,bytes([mode]))
        m.put(S+0x37C,floats(dist))
        m.put(actor+0x1000+(0x10 if kind==1 else 8 if kind==2 else 0x198),
              floats(800 if kind==1 else dist,0,0))
        m.put(ALT,u32(0)+u32(WEIGHT)+u32(0))
        m.put(TUNE,u32(DIST)+u32(0))
        m.put(WEIGHT,struct.pack("<8i",*rates))
        if previous:
            m.put(S+0x1CA,b"\7")
            m.put(S+0x278,bytes([kind,0,2,0,0]))
        hooks = {**base,call(16219,0x278):lambda *_:bonus<<12}
        value = invoke(16219,ALT,TUNE,actor,stack=(kind,0),stubs=hooks)
        want = rates[4] if not mode else rates[sum(dist>x for x in BANDS)]+rates[5]*bonus+rates[7]*previous
        require(value==want&0xFFFFFFFF,"Distance, bonus, descriptor or default")

    for kind in (1,2,3):
        reset()
        m.put(S+0x34C,b"\1")
        actor = traits(m,kind)
        m.put(actor+0x1000+{1:9,2:0x27,3:0x14C}[kind],b"\5")
        m.put(ALT,u32(DIST)+u32(WEIGHT)+u32(0))
        m.put(WEIGHT,struct.pack("<8i",*rates))
        value = invoke(16219,ALT,TUNE,actor,stack=(kind,0),stubs=base)
        require(value==rates[6]&0xFFFFFFFF,"Ineligible target")

    for kind,dist in itertools.product((1,2,3),(0,600,1000,1500,3000,5000,5001)):
        reset()
        actor = traits(m,kind)
        m.put(S+0x34C,b"\1")
        m.put(S+0x37C,floats(dist))
        m.put(actor+0x1000+{1:16,2:8,3:0x198}[kind],floats(dist,0,0))
        ptr = literal(16521,(0x48C,0x4AC,0x4B8)[kind-1])
        value = invoke(16219,ptr,ptr,actor,stack=(kind,0),stubs=base)
        cuts = ((1000,2000,3000,5000),(1100,1800,3000,5000),(500,1500,3000,5000))[kind-1]
        profile = ((3,2,2,1,0),(2,1,0,0,0),(2,1,-1,-2,-2))[kind-1]
        require(value==profile[sum(dist>x for x in cuts)]&0xFFFFFFFF,"Default score branch")

    for step,mode,blocked in itertools.product((0,0.5,1,2),(0,1),(0,1)):
        reset()
        m.put(S+0x34C,bytes([mode]))
        m.put(S+0x298,s32(100)*38)
        m.put(O+20,floats(step))
        m.put(S+0x37C,floats(0,2000,3500,5001))
        m.put(HUNTERS[3]+0x1009,bytes([blocked]))
        m.put(MAN+0xAA8,u32(4))
        traits(m,3)
        m.put(PEER+0x11CA,bytes([11 if blocked else 0]))
        hooks = {**base,call(16521,0x144):zero,call(16521,0x228):zero,
                 call(16521,0x424):lambda cpu,_,k,*args:PEER if k==1 else 0}
        invoke(16521,stubs=hooks)
        actual = state(0x298,38)
        expected = [100+int(step*v) for v in ((3,2,1,-15 if blocked else 0) if mode else (0,)*4)]
        require(actual[:4]==tuple(expected) and actual[4:6]==(100,100) and
                actual[7]==(0 if blocked else 100+int(step*(2 if mode else -2))),
                "Status updates and peer gates")



def exercise(image,reg,row):
    f = make_fixture(image,reg,row)
    threshold_cases(f)
    hit_cases(f)
    weights(f)
    choose(f)
    require(set(f[0].summary)==set(row),"Missing score probe")
    return f[0].summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Score replay count changed")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}


def choose(f):
    m,invoke,reset,call,literal,state,stubs = f
    m.put(DIST+64,floats(6,9,12))
    for mode,limit in itertools.product((0,1,2,3),(0,179,180,260,261)):
        m.put(DIST+32,floats(0,0,0))
        m.uc.reg_write(m.a.UC_ARM_REG_S0,int.from_bytes(floats(limit),"little"))
        result = invoke(16169,mode,DIST+32,0,stack=(DIST+64,DIST+96))
        expect = 180 if mode==3 else 261
        require(m.get(DIST+96,4)==floats(expect) and result==int(mode==0 or limit>=expect),
                "Squared separation and inclusive limit")

    def pick(kind,mode,radius=3,sample=0):
        m.put(CONTROL+0x400,bytes([kind,mode,radius]))
        hooks = {**stubs,call(15944,0x7AC):lambda *_:sample,call(15944,0x89C):zero,
                 call(15944,0xCE8):lambda cpu,_,slot,*args:PEER if slot==1 else 0}
        invoke(15944,CONTROL+0x400,CONTROL+0x401,CONTROL+0x402,stubs=hooks,stack=(1,))
        return tuple(m.get(CONTROL+0x400,3))

    for amounts,mask,floor,sample in itertools.product(
            ((5,7,9,3),(7,7,7,7),(5,5,8,8),(0,1,2,3)),range(16),(0,7),(0,1,2,3)):
        reset()
        m.put(S+0x290,bytes([mask]))
        m.put(S+0x298,struct.pack("<4i",*amounts))
        m.put(S+0x294,s32(floor))
        chosen,best,ties = 255,-1,0
        for k,value in enumerate(amounts):
            if mask&(1<<k) and value>=floor:
                if value>best:
                    best,chosen = value,k
                elif value==best:
                    ties += 1
                    if sample%(ties+1)==0:
                        chosen = k
        actual = pick(1,0,sample=sample)
        require(actual==(1,2,chosen) and sum(e[0]==call(15944,0x7AC) for e in m.events)==ties,
                "Score floor, maximum or tied sample")
    for mode,radius in itertools.product((0,1,3,4,6,7),(0,1,2,3)):
        reset()
        m.put(S+0x290,b"\x0f")
        m.put(S+0x298,struct.pack("<4i",70,5,80,10))
        m.put(S+0x188,floats(300,0,0))
        for k,dist in enumerate((100,40,300,150)):
            m.put(HUNTERS[k]+0x1010,floats(dist,0,0))
        actual = pick(1,mode,radius)
        index = {0:2,1:1,3:(255,0,0,2)[radius],4:2,6:1 if radius else 255,7:2}[mode]
        require(actual==(1,2,index),"Score or nearest origin")
    for kind,a,b,c in itertools.product((1,2,3,4),(11,43),(12,42),(13,41)):
        reset()
        traits(m,3)
        m.put(S+0x290,b"\1\0\1")
        m.put(S+0x298,s32(a))
        m.put(S+0x2A8,s32(b))
        m.put(S+0x2B4,s32(c))
        expected = kind if kind!=4 else (a,b,c).index(max(a,b,c))+1
        actual = pick(kind,0)
        require(actual==(expected,2,int(expected==3)),"Score comparison across actor types")
    for same,area,excluded,skip in itertools.product((0,1),repeat=4):
        reset()
        traits(m,3)
        m.put(PEER+0x11C0,bytes([1 if same else 2]))
        m.put(PEER+0x114C,bytes([area]))
        m.put(PEER+0x11CA,bytes([11 if excluded else 0]))
        m.put(REC+0x5C,u32(REC+0x400 if skip else 0))
        m.put(REC+0x400,h16(2)+h16(0))
        actual = pick(3,0)
        require(actual==((1,2,255) if same or area or excluded or skip else (3,2,1)),
                "Peer exclusion result")
