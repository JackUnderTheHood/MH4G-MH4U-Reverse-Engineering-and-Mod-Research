"""Observe two exit paths, spawn delays, list removal and the separate neighboring entries."""
from __future__ import annotations

import itertools
import struct

from actor_probes import jump, load_word
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, h16, u32
from scoring_probes import O, S, zero
from selection_probes import floats
from stock_flow import REGIONS, decode_arm

MAN = ARENA+0x20000
TABLE = MAN+0x1000
PEER = MAN+0x2000
VT = MAN+0x3000
DATA = MAN+0x4000
GLOBAL = MAN+0x5000
AUX = MAN+0x6000
EXEMPT = {0x51,0x54,0x55,0x56,0x57,0x68,0x7B}
OWN = {13545,13586,13587,15818,15823,15834,15845,15889,16005,16117,16498}


def lookup(images):
    found = recover(images,{13545:(0,0x488),13586:(0,0x50),13587:(0,0x10C),15818:(0,100),
                15834:(0,0x138),15845:(0,88),15889:(0,0x3D8),16005:(0,0x44),16163:(0,0x25C),
                13493:(0,0x30),13569:(0,0x2C)})
    for reg,row in found.items():
        image = images[reg]
        targets(image,row,((15834,12,15823),(15834,0xC4,16005),(15834,0x158,16117),
                (15834,0x404,16163),(16163,0x220,13545),(16163,0x22C,13493),(16163,0x240,13545),
                (13545,0x2E0,16498),(13545,0x33C,16498),(13545,0x3EC,16498),
                (13545,0x474,13569),(13493,0x24,13569),(13569,12,13480),(16005,32,13480),
                (15889,0x280,15864),(15889,0x328,15864)))
        for i,o,t in ((15834,0x17C,16163),(15834,0x374,16163),(15834,0x454,16163),
                      (16163,0x25C,13586)):
            pc = row[i]+o
            require(decode_arm(pc,load_word(image,pc))==(row[t],False),"Exit tail")
        a = row[15834]
        require(all(load_word(image,a+0x138+4*i)==a+d for i,d in
                enumerate((0x154,0x180,0x2D8,0x364,0x378,0x444,0x428))),"Mode dispatch")
        require(row[13586]+80==row[13587],"Roster fallthrough")
    return found


class World:
    def __init__(self,image,reg,row):
        self.row = row
        self.image = image
        self.m = m = Replay(image,reg)
        self.pool = self.lit(13545,0x488)
        self.man = self.lit(16163,0x264)
        require(self.man==self.lit(13587,0x10C)==self.lit(16005,0x44) and
                self.lit(15889,0x3D8)==self.lit(15818,0x64) and
                self.lit(15834,0x460)==0x798A,"Shared roots")
        for ptr,n in ((self.pool,0x4000),(self.man,4),(self.lit(15818,0x64),4),
                      (self.lit(15889,0x3DC),4),(self.lit(13480,20),4),(self.lit(13545,0x48C),4)):
            require(m.end<=ptr<=0x01180000-n,"Data root outside title range")
            for page in range(ptr&~4095,(ptr+n+4095)&~4095,4096):
                if not any(lo<=page<=hi for lo,hi,_ in m.uc.mem_regions()):
                    m.uc.mem_map(page,4096,m.lib.UC_PROT_READ|m.lib.UC_PROT_WRITE)
        m.bind(self.man,MAN)
        m.bind(self.lit(13480,20),TABLE)
        m.bind(self.lit(15818,0x64),GLOBAL)
        m.bind(self.lit(15889,0x3DC),AUX)
        m.bind(self.lit(13545,0x48C),AUX)
        for k in range(124):
            m.put(TABLE+4*k,u32(TABLE+0x400))
        m.put(TABLE+0x400,u32(DATA))
        m.put(DATA+4,floats(2))
        m.put(DATA+0x58,u32(DATA+0x100))
        m.put(DATA+0x102,h16(4800))
        self.release = self.call(13587,0xC0)
        self.prepare = self.call(13587,0xCC)
        m.put(VT+0x40,u32(self.release))
        m.put(VT+0xD4,u32(self.prepare))
        m.put(VT+0xDC,u32(self.release))
        m.put(PEER,u32(VT))
        self.void = {self.release:zero,self.prepare:zero,self.call(13586,48):zero,
                     self.call(13586,60):zero,self.call(13545,60):zero}

    def lit(self,i,n):
        return load_word(self.image,self.row[i]+n)

    def call(self,i,n):
        return jump(self.image,self.row[i]+n)

    def play(self,i,*args,off=0,stubs=None):
        return self.m.run((i,off) if off else i,self.row[i]+off,*args,stubs=stubs)

    def reset(self,kind=51,slot=0):
        m = self.m
        m.put(O,u32(VT))
        m.put(O+0xE28,u32(S))
        m.put(S,bytes(0x8100))
        m.put(S+0x1C0,bytes([kind,0,slot,0])+h16(122))
        m.put(S+0x143,b"\1")
        m.put(S+0x3E8,u32(125))
        m.put(MAN,bytes(0x800))
        m.put(MAN+0x98,u32(3))
        if slot<32:
            m.put(MAN+0x18+4*slot,u32(O))

    def record(self,index,old=0,key=122):
        r = self.pool+128*index
        frame = bytearray(128)
        frame[0] = 1
        frame[2] = 51
        frame[8] = old
        frame[10] = 3
        frame[24:26] = h16(key)
        frame[28:32] = floats(7.5)
        frame[0x4C] = frame[0x4F] = 1
        self.m.uc.mem_write(r,bytes(frame))
        return r


def retire(w):
    m,play,row = w.m,w.play,w.row
    for k in range(124):
        w.reset(k)
        play(15845,O)
        require(m.get(S+0x557,1)==b"\1" and play(16117,O)==0,"Neighbor entry overlap")
        play(15845,O,off=16)
        require(play(16117,O)==(0 if k in EXEMPT else 2),"Selector exception")
        m.put(S+0x7984,b"\2")
        play(15834,O,off=0xFC,stubs={row[13545]:zero,row[13586]:zero})
        require((row[16163] in m.trace) and len(m.events)==(0 if k in EXEMPT else 2),
                "Finalizer guard")
    for v in range(256):
        m.put(S+0x7984,bytes([v]))
        require(play(16117,O)==v,"Marker read")
    for state,match,slot in itertools.product((0,1,2),(0,O,PEER),(0,1,31,32,255)):
        w.reset(slot=slot)
        m.put(S+0x143,bytes([state]))
        p = MAN+0x18+4*slot
        if slot<32:
            m.put(p,u32(match))
        full = bool(match and slot<32)
        play(13586,MAN,O,stubs=w.void)
        require(row[13587] in m.trace and m.word(MAN+0x98)==3-int(full) and
                len(m.events)==2+bool(state)+int(full) and
                (not full or (m.events[-1][:2]==(w.release,match) and m.word(p)==0)),
                "Active slot identity")
        w.reset(slot=slot)
        if slot<32:
            m.put(p,u32(match))
        play(13587,MAN,O,stubs=w.void)
        require(m.word(MAN+0x98)==3-int(full) and len(m.events)==int(full),"Direct removal")
    for group,ident in itertools.product((0,1,10,11,12,14,255),(0,8,23,38,255)):
        m.put(S+0x1CA,bytes([group,ident]))
        for x,y in ((group,ident),(group^1,ident),(group,ident^1),(group+256,ident)):
            require(play(16498,O,x,y)==int((group,ident)==(x,y)),"Action tuple width")
        m.put(S+0x1DC,b"\x76")
        play(15818,O,stubs={w.call(15818,n):zero for n in (12,80)})
        require(m.events[0][1:3]==(O,4) and m.get(S+0x1DC,1)==b"\1" and
                len(m.events)==(1 if group==11 else 2) and
                (group==11 or m.events[1][1:]==(O,0,7,2)),"Exit-end request")
    w.reset()
    release = w.call(13545,0x94)
    for n in (0,17,127):
        for old,mark in itertools.product((0,1,3,4,6),(0,1,2)):
            w.reset()
            m.uc.mem_write(w.pool,bytes(0x4000))
            r = w.record(n,old)
            if n:
                w.record(0,0,100)
            if n!=127:
                w.record(127,0)
            m.put(S+0x7984,bytes([mark]))
            m.put(S+0x200,b"\5")
            m.put(S+0x7E42,bytes(range(16)))
            got = play(13545,MAN,O,stubs=w.void)
            expect = mark and old not in (3,4)
            require(got==r and m.get(r+8,1)==bytes([4 if expect else old]) and
                    m.get(r+28,4)==floats(4800 if expect else 7.5) and m.word(r+48)==125 and
                    m.get(r+11,1)==b"\5" and m.get(r+60,16)==bytes(range(16)) and
                    m.get(r+76,4)==bytes(4),"Spawn record fields or first-match priority")
    for mark,reason,found in itertools.product((0,1,2,3),(0,1,2,3,5),(False,True)):
        w.reset()
        m.uc.mem_write(w.pool,bytes(0x4000))
        r = w.record(127,0,122 if found else 99)
        m.put(S+0x7984,bytes([mark]))
        m.put(S+0x798A,bytes([reason]))
        guards = {**w.void,release:zero,w.call(16163,0x80):zero,w.call(16163,0x98):zero}
        play(15834,O,off=0xFC,stubs=guards)
        change = (reason==0 and mark==2) or reason in (3,5)
        update = change and reason!=3
        record = found and update
        require((row[16163] in m.trace)==change and (row[13545] in m.trace)==update and
                (row[13586] in m.trace)==change and (row[13493] in m.trace)==(record and reason==0)
                and m.word(MAN+24)==(0 if change else O) and m.word(MAN+0x98)==3-int(change) and
                m.word(S+0x3E8)==125 and m.get(r+8,1)==bytes([4 if record and mark else 0]) and
                m.get(r+14,1)==bytes([3 if record and reason==5 else 0]) and
                m.get(r+28,4)==floats(4800 if record and mark else 7.5) and
                m.get(S+0x1C6,1)==bytes([int(reason==0 and not change)]),"Retirement chain")


def sizes(w):
    m,play = w.m,w.play
    def result(i):
        play(i,O)
        return u32(m.uc.reg_read(m.a.UC_ARM_REG_S0))
    for factor,value in itertools.product((0.5,1,2),(0,1.25,8)):
        w.reset()
        m.put(S+0x1B8,floats(factor,value))
        require(result(15823)==floats(factor*value) and result(16005)==floats(factor*value/2),
                "Actor scale product")
    for state,flag,delta in itertools.product((0,3,4),(0,1),(-128,-100,-10,-5,-2,0,5,10,100,128)):
        w.reset()
        m.put(O+20,floats(1))
        m.put(O+0xD14,floats(20))
        m.put(S+0x1B8,floats(4,1.25))
        m.put(S+0x180,floats(delta))
        m.put(S+0x1C7,bytes([flag,state]))
        play(15834,O,stubs={w.call(15834,0x34):zero})
        reduced = delta
        if state!=4 and not flag:
            if abs(delta)>100:
                reduced = delta-delta*0.1
            else:
                reduced = (max(0,delta-5) if delta>=0 else min(0,delta+5))
        require(len(m.events)==int(state==3) and m.get(O+0x60,16)==floats(5,5,5,0)
                and m.get(S+0x180,4)==floats(reduced) and m.get(O+0xD14,4)==floats(20+2.5*reduced),
                "Scaled vertical update")


def arrive(w):
    m,play = w.m,w.play
    def callback(*_):
        return 7
    stubs = {w.call(15889,n):zero for n in (0x104,0x220,0x280,0x330,0x38C,0x418)}
    stubs.update({w.call(15889,0x24C):callback,w.release:zero})
    for stage,refresh,goal,target,pending,local in itertools.product(
            (0,13),(0,1),(4,6,255),(0,9),(0,1),(1,3)):
        w.reset()
        m.put(S+0x198,floats(1,2,3))
        m.put(S+0x14B,bytes([stage,1]))
        m.put(S+0x278,bytes([target]))
        m.put(S+0x27C,b"\3")
        m.put(S+0x1EE,b"\1")
        m.put(S+0x1F1,b"\1\1\1\0")
        m.put(S+0x7E70,bytes([pending]))
        m.put(S+0x201,bytes([4,goal]))
        m.put(S+0x370,floats(30,100))
        m.put(S+0x7AC8,b"\5\4\6")
        m.put(GLOBAL+0xC90,u32(local))
        play(15889,O,refresh,stubs=stubs)
        done = goal in (4,255)
        require(m.get(S+0x150,16)==floats(1,2,3,0) and m.get(S+0x14C,1)==b"\4" and
                m.get(S+0x200,3)==bytes([255 if refresh else 1,4 if done else 7,255 if done else goal])
                and m.get(S+0x1EE,1)==bytes([int(not done)]) and
                m.get(S+0x1F1,4)==(b"\0\0\0\xff" if done else b"\1\0\1\0")
                and m.get(S+0x1F8,4)==floats(1800) and m.get(S+0x79A4,4)==floats(1800 if stage==13 else 0)
                and m.get(S+0x7AC8,3)==(b"\4\xff\0" if done else b"\5\4\6")
                and m.get(S+0x370,8)==(floats(5430,3700) if pending else floats(30,100))
                and m.get(S+0x7E70,1)==b"\0","Arrival publication")
        ends = [pc for pc,*_ in m.events]
        selections = [e[1:] for e in m.events if e[0]==w.row[15864]]
        expect = [(O,6,254,0)] if done and not target else [(O,9,7,3)] if not done and target else []
        require(selections==expect and (w.call(15889,0x104) in ends)==(local==1) and
                ends.count(w.call(15889,0x220))==2 and ends[-1]==w.release,"Next leg or final target")


def join(w):
    import ecology_probes as e
    m = w.m
    a = w.call(15889,0x330)
    b = w.call(15889,0x24C)
    def resolve(i,off):
        return jump(w.image,i+off)
    g = resolve(b,0x78)
    ctl = load_word(w.image,b+0xA8)
    require(ctl==load_word(w.image,a+0x1CC)==w.lit(15889,0x3D8) and
            resolve(b,0x2C)==resolve(a,0x2C)==w.row[13480],"Area load linkage")
    m.bind(ctl,e.CTX)
    stubs = {w.call(15889,n):zero for n in (0x104,0x220,0x280,0x418)}
    stubs.update({w.release:zero,resolve(a,0xF8):zero,resolve(a,0x7C):lambda cpu,_,k,*args:k,
                  resolve(g,32):lambda *_:6})
    m.put(e.CTX+0xC8C,u32(5))
    for target,pending,gate,span,seed in itertools.product((1,5,255),(0,1),(0,1),(1,3),(0,1)):
        w.reset()
        m.put(DATA+0x30,u32(e.MAP))
        m.put(DATA+0x3C,u32(e.AREA))
        m.put(e.MAP,b"\5\0\0\0"+u32(e.TABLE)+b"\xff")
        m.put(e.AREA,b"\5\0\0\0"+u32(e.LIMIT)+b"\xff")
        m.put(e.LIMIT,struct.pack("<Bx3hBx3h",1,31,-9,77,255,41,19,-17))
        for k in range(6):
            m.put(e.TABLE+k*4,u32(e.TABLE+0x100+16*k))
            m.put(e.TABLE+0x100+16*k,bytes(int(i!=k) for i in range(6)))
        m.put(e.TABLE+0x110,bytes([255,0,1,1,255,span]))
        m.put(S+0x14B,b"\5\3")
        m.put(S+0x7E70,bytes([pending]))
        m.put(S+0x201,bytes([1,target]))
        m.put(S+0x799E,h16(seed))
        m.put(S+0x53A,bytes([gate]))
        m.put(S+0x7A34,floats(120))
        m.put(e.DRAWS+34,h16(1))
        w.play(15889,O,0,stubs=stubs)
        next_leg = 1 if target!=5 else 5 if span==1 else 2+seed
        require(m.get(S+0x201,1)==bytes([next_leg]) and (g in m.trace)==(target==5) and
                m.get(S+0x799E,2)==h16(176) and m.get(S+0x1FC,4)==floats(3600 if gate else 2700) and
                m.get(S+0x36C,16)==floats(77,31+5400*pending,-9+3600*pending,0),
                "Route and residence did not agree")


def exercise(image,reg,row):
    w = World(image,reg,row)
    for check in (sizes,retire,arrive,join):
        check(w)
    counts = w.m.summary
    require({i for i in counts if type(i)==int}==OWN and counts[15845,16]==124 and
            counts[15834,0xFC]==164,"Missing path")
    return {i:counts[i] for i in OWN}


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Retirement counts")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
