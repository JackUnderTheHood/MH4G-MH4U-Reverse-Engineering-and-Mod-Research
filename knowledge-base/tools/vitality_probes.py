"""Check monster HP writes, paired percentage gates, status decay and an event window."""
from __future__ import annotations

import itertools
import struct

from actor_probes import jump, load_word
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, h16, u32
from scoring_probes import O, S, zero, f32
from selection_probes import floats
from stock_flow import REGIONS, decode_arm

MAN = ARENA+0x30000
QUEST = ARENA+0x40000
META = QUEST+0x1000
TUNE = QUEST+0x2000
PAIRS = QUEST+0x3000
VALUE = QUEST+0x4000
TIMER = QUEST+0x5000
QIDS = (0x4E2,0x4E3,0x5AA,0x546,0x60E,0x2CA,0x38A,0x3E9,0x3F2,0x3F7,0x3FD,0x400,0x672)
CUTOFFS = (20,30,50,65,75,85,100,115,125,135,140)
LABELS = (1,1,3,3,3,4,5,5,5,6,6)
OWN = {15909,15995,16022,16184,16205,16364,16520,13743,13883,13920,13921,15807,15907,15946,16177,16212,16251,16331,16332}


def lookup(images):
    found = recover(images,{15909:(0,76),15995:(0,0xA4),16022:(0,0x580),16205:(0,100),16520:(0,204),
              13921:(0,100),13883:(12,144),15807:(0,80),15907:(0,76),
              15946:(0,204),16177:(0,0x174),16212:(0,120),16251:(0,120),
              16303:(0,100),16331:(0,56),16332:(0,0xE0)})
    for reg,row in found.items():
        image = images[reg]
        targets(image,row,[(16022,0x274,15995),(16022,0x2A0,15907),(16022,0x2B4,16205),
             (16022,0x2F0,16184),(16022,0x28C,16364),(15807,0x3C,13743),(15907,0x38,13743),(16303,0x50,13743),
             (16331,0x24,13743),(13743,0x34,13883),(13743,0x5C if reg=="jpn" else 0x58,13920),
             (13920,4,13921),(15907,12,15946),(15807,0x24,16221),(15907,0x20,16221),
             (16303,0x34,16221),(16331,12,16221),(16177,8,16221),(16177,0x30,16212),
             (16177,0x58,16212),(16177,0x80,16212),(16177,0xA8,16212),(16177,0xD0,16212),
             (16177,0xF4,19237),(16212,0x28,19237)])
        for i,at in ((15807,0x50),(15907,0x4C),(16303,0x64),(16331,0x38)):
            offsets = [load_word(image,row[i]+at+4*k)-row[i] for k in range(5)]
            low = 0x7C if i==15907 else at+20
            require(offsets==[low+24,low+24,low+16,low+8,low],"Paired threshold switch")
        pc = row[16177]+0x174
        tail = decode_arm(pc,load_word(image,pc))
        require(tail and not tail[1] and tail[0]+16==row[19237],"Final countdown adapter")
    return found


def setup(image,reg,row):
    m = Replay(image,reg)
    def call(i,off):
        return jump(image,row[i]+off)
    def lit(i,off):
        return load_word(image,row[i]+off)
    def invoke(i,*args,stubs=None):
        return m.run(i,row[i],*args,stubs={row[16221]:lambda *_:TUNE,**(stubs or {})})
    def reset():
        m.put(O+0xE28,u32(S))
        m.put(O+0x14,floats(1))
        m.put(S,bytes(0x8000))
        m.put(TUNE,bytes(0x120))
        m.put(QUEST+100,u32(META))
        m.put(TUNE+0x50,u32(PAIRS))
        m.put(S+0x14C,b"\1")
    def quest(active=0,key=0,flag=0,tier=1,level=1):
        for at,on in ((0 if reg=="jpn" else 1,True),(1 if reg=="jpn" else 0,False)):
            m.put(MAN+(0xD480,0xDC88)[at],u32(QUEST if on==bool(active) else 0))
            m.put(MAN+0xAD4C+4*at,u32(key if on else (0 if key in QIDS else QIDS[0])))
            m.put(MAN+0xAD60+4*at,u32(0x10000 if on==bool(flag) else 0))
            m.put(MAN+(0xD9EA,0xE1F2)[at],bytes([level if on else 140]))
        m.put(META+0x8B,bytes([tier]))
    require(lit(13743,104 if reg=="jpn" else 100)==(0xAD60 if reg=="jpn" else 0xAD64),
            "Quest selector flag displacement")
    pointers = {lit(i,off) for i,off in ((15807,0xC0),(15907,0xFC),(16303,0x14C),(16331,0xCC))}
    require(len(pointers)==1,"Shared quest context")
    m.bind(pointers.pop(),MAN)
    return m,invoke,call,lit,reset,quest


def levels(f,row):
    m,invoke,call,lit,reset,quest = f
    reset()
    for key in sorted({0,1,0x740,*(i+d for i in QIDS for d in (-1,0,1))}):
        quest(key=key)
        for arg in (key,0xFFFFFFFF):
            require(invoke(13883,MAN,arg)==int(key in QIDS),"Quest ID source")
    for level in range(256):
        ix = next((j for j,c in enumerate(CUTOFFS) if level<=c),0)
        require(invoke(13921,level)==ix and invoke(13920,level)==LABELS[ix],"Level bucket")
    for active,key,flag,tier,level in itertools.product((0,1),(0,QIDS[0]),(0,1),(3,255),(0,31,130)):
        quest(active,key,flag,tier,level)
        target = tier if active and (not flag or key in QIDS) else (
                 LABELS[next((j for j,c in enumerate(CUTOFFS) if level<=c),0)] if active else 0)
        require(invoke(13743,MAN)==(0xFFFFFFFF if target==255 else target),"Quest level source")


def hp(f,row):
    m,invoke,call,lit,reset,quest = f
    writes = []
    def store(uc,access,address,size,value,_):
        if address==S+0x3E8:
            require(size==4,"HP store size")
            writes.append((uc.reg_read(m.a.UC_ARM_REG_PC)-row[16251],value&0xFFFFFFFF))
    handle = m.uc.hook_add(m.lib.UC_HOOK_MEM_WRITE,store)
    for old,delta,ceiling,factor in itertools.product((0,37,100),(-148,-37,-1,0,5,200),
                                                      (0,42,100),(0,0.125,0.8,1.2)):
        reset()
        m.put(S+0x3E8,u32(old)+u32(101)+u32(0x12345678)+u32(0x98765432)+floats(factor))
        guard = m.get(S+0x3EC,16)
        writes.clear()
        out = invoke(16251,O,delta&0xFFFFFFFF,ceiling)
        raw = old+delta
        before = max(0,min(raw,max(old,ceiling)))
        after = max(before,int(f32(f32(factor)*101)))
        require(writes==[(32,raw&0xFFFFFFFF),(48 if raw<0 else 64,before),(108,after)] and
                m.word(S+0x3E8)==out==after and m.get(S+0x3EC,16)==guard,"Intermediate or final HP")
    m.uc.hook_del(handle)


def accepted(hp,maximum,rate):
    return f32(f32(hp)/f32(maximum))<=f32(rate*f32(0.01))


def paired(f,row):
    m,invoke,call,lit,reset,quest = f
    choices = ((20,25),(30,35),(40,45),(50,55),(60,65))
    for tier,hp in itertools.product((0,1,2,3,4,5,6,7,255),(0,20,25,31,40,45,51,55,60,65,90)):
        reset()
        quest(active=1,tier=tier)
        m.put(PAIRS,h16(150)+bytes(x for pair in choices for x in pair))
        m.put(S+0x3E8,u32(hp)+u32(100))
        m.put(S+0x7A74,h16(150))
        lo,hi = choices[{2:1,3:1,4:2,5:3,6:4}.get(tier,0)]
        require(invoke(15807,O)==accepted(hp,100,lo),"First percentage")
        require(invoke(16331,O)==accepted(hp,100,hi),"Second percentage")
    for gate,elapsed,wait,room,hp,absent in itertools.product((0,1),(49,50),(0,1),(1,2),(0,20,21),(0,1)):
        reset()
        quest(active=1)
        m.put(PAIRS,h16(150)+bytes([20,25])*5)
        if absent:
            m.put(TUNE+0x50,u32(0))
        m.put(S+0x3E8,u32(hp)+u32(100))
        m.put(S+0x34C,bytes([gate]))
        m.put(S+0x374,floats(50,elapsed))
        m.put(S+0x79A4,floats(wait))
        m.put(S+0x1F1,bytes([0,0,8,3]))
        passes = accepted(hp,100,0 if absent else 20)
        expected = (0 if not passes else 1 if room==1 or wait else
                    0 if gate and elapsed<50 else 2)
        require(invoke(16303,O,room)==expected and m.get(S+0x1F1,4)==(
                bytes([1,0,1,room]) if expected==2 else bytes([0,0,8,3])),"Reason one and timer")
        require(invoke(15807,O)==passes,"Threshold without departure")
    for group,act,lock,mode in itertools.product((10,11,12),(7,18,26,95,96,97,98,99,100,101,102,103,110),
                                                  (0,1),(0,1)):
        reset()
        m.put(S+0x1CA,bytes([group,act]))
        m.put(S+0x5E2,bytes([lock]))
        result = (group==10 and act in {96,97,99,100,101,102,103} or
                  group==11 and act in {7,18,26}) and not (lock and mode)
        require(invoke(15946,O,mode)==result,"Action subset")
    for group,act,remaining,rate,lock in itertools.product(
            (10,11),(7,96,110,12),(-1,0,1,150),(-1,0,50),(0,1)):
        reset()
        quest(active=1)
        m.put(S+0x1CA,bytes([group,act]))
        m.put(S+0x5E2,bytes([lock]))
        m.put(PAIRS,h16(150)+struct.pack("<bb",20,rate)*5)
        m.put(S+0x7A74,h16(remaining&65535))
        m.put(S+0x3E8,u32(41)+u32(100))
        cond = remaining>0 and rate==50
        action = (group==10 and act==96 or group==11 and act==7) and not lock
        require(invoke(16331,O)==cond and invoke(15907,O)==(cond and (action or group==10 and act==110)),
                "Action-specific health gate")
    require(m.summary.pop(16303)==96,"Reason one launches")


def special(f,row):
    m,invoke,call,lit,reset,quest = f
    for hp,limit,factor in itertools.product((-5,-1,0,1,10,100,105),(75,101),(0,0.125,1.2)):
        reset()
        m.put(S+0x3E8,u32(81)+u32(limit))
        m.put(S+0x3F8,floats(factor))
        invoke(15909,O,hp&0xFFFFFFFF)
        want = 0 if hp<0 else limit if hp>limit else max(hp,int(f32(f32(factor)*limit)))
        require(m.word(S+0x3E8)==want,"Absolute write boundaries")
    for hit,initial,threshold,mask in itertools.product((-1,0,10,150),(0,140,150),
                                                        (0,150),(0,1,2,4,8)):
        reset()
        m.put(S+0x7A74,h16(threshold)+h16(initial)+floats(7))
        m.put(S+0x7E80,bytes([mask&8]))
        m.put(S+0x41A,bytes([mask&1,mask&2,mask&4]))
        result = invoke(15995,O,hit&0xFFFFFFFF)
        enabled = bool(threshold and not mask&8)
        raw = initial+(hit if enabled else 0)
        reached = enabled and raw>=threshold
        value = threshold-int(bool(mask&7)) if reached else raw
        delay = 600 if enabled and hit>0 else 7
        require(result==reached and m.get(S+0x7A76,6)==h16(value&65535)+floats(delay),
                "Event threshold and clamp")
    for i,offset in ((16184,0x7E80),(16364,0x7E81)):
        for bit in (0,1,2,4,8,16,255):
            m.put(S+offset,b"\x1a")
            require(invoke(i,O,bit)==bool(26&bit),"Flag byte")
    for group,act in itertools.product((9,10,11),(0,37,56,61,62,67,68,96,110)):
        m.put(S+0x1CA,bytes([group,act]))
        require(invoke(16205,O)==(group==10 and act in {37,56,61,62,67}),"Blocking actions")

    hooks = {call(16022,k):zero for k in (0x3C,0x70,0xB8,0xF8,0x140,0x188,0x200,0x244)}
    for hp,amount,act,override,lock in itertools.product((0,19,25,26,100),(0,149,150),
                                                        (37,60,96,110),(0,8),(0,8)):
        reset()
        quest(active=1)
        m.put(S+0x3E8,u32(hp)+u32(100))
        m.put(S+0x4EA,h16(amount))
        m.put(S+0x1CA,bytes([10,act]))
        m.put(S+0x7A74,h16(150))
        m.put(PAIRS,h16(150)+bytes([20,25])*5)
        m.put(S+0x7E80,bytes([lock,override]))
        value = invoke(16022,O,stubs=hooks)
        called = (amount==150 and not lock) or bool(override)
        expected = called and hp<=25 and act in (96,110) and not lock
        require(value==(3 if expected else 0) and (row[15907] in m.trace)==called,
                "Reaction three gate")

    for special,flag,mode,check in itertools.product((0,1),(0,1),range(5),(0,1)):
        reset()
        m.put(O,u32(PAIRS))
        m.put(PAIRS+0x148,u32(row[16184]))
        m.put(S+0x1B4,u32(flag))
        m.put(S+0x1C0,bytes([94 if special else 1]))
        m.put(S+0x5F8,u32(64 if mode==3 else 0))
        m.bind(lit(16520,0xCC),MAN)
        m.put(MAN+0xC90,u32(2 if mode==1 else 1))
        hooks = {row[16184]:lambda *_:check,call(16520,0x1C):lambda *_:special,
                 call(16520,0x58):lambda *_:int(mode==2),call(16520,0x94):lambda *_:int(mode==4)}
        out = invoke(16520,O,stubs=hooks)
        reached = not special and (not flag or mode==0)
        require(out==bool(special or reached and check) and (row[16184] in m.trace)==reached,
                "Reaction application gate")


def decay(f,row):
    m,invoke,call,lit,reset,quest = f
    for enabled,amount,step,countdown,rate,period in itertools.product((0,1),(-1,0,4,99),
                                (0.5,2),(0,1,2.5),(0,7),(-2,600)):
        reset()
        m.put(O+20,floats(step))
        m.put(VALUE,h16(amount&65535))
        m.put(TIMER,floats(countdown))
        m.put(PAIRS,h16(18)+h16(period&65535)+h16(rate))
        invoke(16212,O,PAIRS if enabled else 0,VALUE,TIMER)
        active = enabled and amount>0
        expired = active and countdown<=step
        expected = max(0,amount-rate) if expired else amount
        delay = period if expired else countdown-step if active else countdown
        require(m.get(VALUE,2)==h16(expected&65535) and m.get(TIMER,4)==floats(delay),"Status decay")
    hooks = {call(16177,k):zero for k in (0x150,0x15C,0x168)}
    slots = ((0x795C,0x796C),(0x7960,0x7964),(0x7976,0x7978),
             (0x7A7E,0x7A84),(0x7A8A,0x7A90))
    for amount,time,flags in itertools.product((-1,0,3,5,6,150),(0,1,2),(0,1,2,5)):
        reset()
        m.put(S+0x7A76,h16(amount&65535))
        m.put(S+0x7A78,floats(time))
        m.put(S+0x548,floats(3))
        for j,(a,b) in enumerate(slots):
            p = PAIRS+16*j
            m.put(p,h16(100)+h16(100+j)+h16(4+j))
            m.put(TUNE+0x34+j*4,u32(p if j<flags else 0))
            m.put(S+a,h16(90))
            m.put(S+b,floats(1))
        invoke(16177,O,stubs=hooks)
        for j,(a,b) in enumerate(slots):
            require(m.get(S+a,2)==h16(86-j if j<flags else 90) and
                    m.get(S+b,4)==floats(100+j if j<flags else 1),"Timer pair order")
        result = max(0,amount-5) if amount>0 and time<=1 else amount
        expected = time if amount<=0 else 600 if time<=1 else time-1
        require(m.get(S+0x7A76,2)==h16(result&65535) and m.get(S+0x7A78,4)==floats(expected)
                and m.get(S+0x548,4)==floats(2),"Separate reduction and tail")


def event(f,row):
    m,invoke,call,lit,reset,quest = f
    for species,act,mask,t,prior in itertools.product((1,0x51,0x54,0x55,0x56,0x57,0x68,0x7B),
                                    (1,11),(0,1,2),(-1,0,1),(0,1)):
        reset()
        m.put(S+0x7A34,floats(t)+h16(prior))
        m.put(S+0x7E19,bytes([prior]))
        m.put(S+0x1FC,floats(77))
        m.put(S+0x1C0,bytes([species]))
        m.put(S+0x1CA,bytes([act]))
        m.put(S+0x1B4,u32(0x40000000 if mask==1 else 0))
        m.put(S+0x7E80,bytes([32 if mask==2 else 0]))
        invoke(16332,O)
        ok = species==1 and act==1 and mask==0
        new = ok and t<=0
        require(m.get(S+0x7A34,6)==floats(3600 if new else t)+h16(prior|(2 if ok else 0)) and
                m.get(S+0x7E19,1)==bytes([prior|(16 if ok else 0)]) and
                m.get(S+0x1FC,4)==floats(0 if new else 77),"Event window and suppression")


def exercise(image,reg,row):
    f = setup(image,reg,row)
    for check in (levels,hp,paired,decay,event,special):
        check(f,row)
    require(set(f[0].summary)==OWN,"Missing health probe")
    return f[0].summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Health invocation counts")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
