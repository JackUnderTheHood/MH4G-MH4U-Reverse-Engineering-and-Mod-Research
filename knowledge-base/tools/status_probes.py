"""Compare poison staging, blast settlement and visual requests without a renderer."""
from __future__ import annotations

import struct
from itertools import product

from damage_math import fold,hp_writes
from entry_checks import recover,targets
from geometry_probes import ACTOR,STATE,f32,points
from hitzone_probes import PARAM,HIT,QUEST,narrow,half
from native_index import require
from replay_native import h16,u32
from resolver_probes import Resolve,INFO,lookup as core
from roster_probes import byte,put,single
from stock_flow import decode_arm,REGIONS

TICK = INFO+0x9000
BLAST = INFO+0x9100
MAP = INFO+0xA000
BANK = INFO+0xB000
POISON = (113,77,7,60,31,189,8,12)
BURST = (53,0,0,0,19,108,105,0)


def lookup(images):
    rows = core(images)
    more = recover(images,{16261:(0,0xF0),16000:(0,0xAC),16001:(0,0xE0),15870:(0,0x6C),
              16394:(0,0x144),16275:(0,0x9C),19206:(0,0x34),24253:(0xB8,0x40)})
    for reg,row in rows.items():
        row.update(more[reg])
        targets(images[reg],row,((16261,8,16221),(16261,0x60,19202),(16261,0x80,4486),(16261,0x90,4486),
           (16000,12,16221),(16000,0xA0,16466),(16001,16,16221),(16001,24,16221),(16001,0x60,16241),
           (16001,0xD0,16466),(15953,0x844,16022),(16022,0x3C,15999),(16022,0x5C,16001),
           (15999,16,16221),(15999,0x50,16325),(15953,0x21C,15869),(15953,0x230,15871),
           (15869,16,15936),(15869,0x58,16325),(15870,12,15936),(15870,0x28,16044),(15870,0x60,16466),
           (15871,12,15936),(15871,0x7C,16131),(15871,0xB0,16154),(15871,0x104,16044),(15871,0x138,16466),
           (16154,0x28,16506),(16154,0x140,21443),(16154,0x154,16105),(16154,0x170,4666),
           (16105,16,19206),(16105,0x28,19206),(16394,0xC,16218),(16394,0x14,16499),
           (16394,0x58,19237),(16394,0x80,5404),(16394,0x88,16275),(16394,0xE8,5404),
           (16275,0xC,16499),(16275,0x40,19237),(16275,0x18C,21443),(16218,0x214,21443)))
        def tail(i,off):
            pc = row[i]+off
            goal,link = decode_arm(pc,int.from_bytes(images[reg][pc-0x100000:pc-0x100000+4],"little"))
            require(not link,"Unexpected linked tail")
            return goal
        row["reset"] = tail(16241,0x38)
        targets(images[reg],row,(("reset",0x10,16184),("reset",0x60,16000),("reset",0x68,16099),
                   ("reset",0x88,15996),("reset",0xA8,16435)))
        row[16351] = tail("reset",0xBC)
        for i,off,goal in ((16261,0xF0,16000),(16218,0x128,5404),(16275,0x9C,5404),(16394,0x158,5404),(16394,0x17C,5404)):
            require(tail(i,off)==row[goal],"Status tail")
    return rows


def threshold(row,count,scale):
    n = min(30,(count+1)&255)
    upper = narrow(int(single(row[0]+fold(row[5]-row[0],scale))))
    return n,min(narrow(row[0]+int(fold(n*row[4],scale))),upper)


class Status(Resolve):
    def __init__(self,image,reg,row):
        super().__init__(image,reg,row)
        require(self.literal(16000,0xAC)==self.literal(16001,0xE0)==self.literal(16044,44) and
                self.literal(16506,36)==self.literal(19110,0x2C),"Status inputs")
        self.put(INFO+0x801C,f32(1))
        put(self,ACTOR+0x224,BANK)
        put(self,ACTOR+0x228,MAP)
        self.put(MAP,bytes((i*5+2)%256 for i in range(256)))
        self.put(TICK,struct.pack("<8h",*POISON))
        self.put(BLAST,struct.pack("<8h",*BURST))
        self.bind(self.literal(16154,0x1AC),INFO+0x5000)
        self.bind(self.literal(16154,0x1B0),INFO+0x6000)
        vec = self.literal(16154,0x1A0)
        require(0x100000+len(image)<=vec<0x1200000 and all(self.literal(i,k)==vec and
                self.literal(i,k+4)==vec+16 for i,k in ((16154,0x1A0),(16218,0x230),(16275,0x1A8))),
                "Shared default vectors outside the recorded image")
        self.uc.mem_map(vec&~4095,((vec+32+4095)&~4095)-(vec&~4095),self.lib.UC_PROT_READ)
        self.effect_stubs = {row[i]:self.effect for i in (5404,21443,4666)}
        self.visual = []
        self.fresh()

    def effect(self,m,owner,key,selector,room):
        site = self.trace[-1]
        if site==self.row[21443]:
            self.visual.append((owner,self.get(key,0x64)))
        elif site==self.row[4666]:
            self.visual.append((owner,key,self.get(selector,16),room))
        else:
            self.visual.append((owner,key,selector))
        return 0

    def fresh(self):
        self.event()
        self.visual.clear()
        put(self,PARAM+0x34,TICK)
        half(self,STATE+0x7968,POISON[0])
        self.put(ACTOR+20,f32(1))

    def tick(self,elapsed=11,step=1,active=1):
        self.put(STATE+0x7970,f32(elapsed))
        self.put(ACTOR+20,f32(step))
        byte(self,STATE+0x7E80,2*active)
        self.call(16261,ACTOR)

    def rows(self,slot=1):
        put(self,PARAM+0x54,BLAST)
        half(self,STATE+0x7AB0,BURST[0])
        byte(self,STATE+0x7AB8,slot)

def thresholds(m):
    for row,scale,k,mode in product((None,POISON,BURST,(32000,1,1,180,500,32760,20,9),
                                       (10,20,1,100,-3,14,9,17)),
                                      (0,0.7,1,1.5),(0,1,2,5,28,29,30,31,254,255),(0,2,4)):
        p = TICK+0x20
        if row:
            m.put(p,struct.pack("<8h",*row))
        m.put(p+16,bytes([k,23])+h16(6)+h16(77))
        m.setv(0,scale)
        m.call(16466,ACTOR,p if row else 0,p+16,p+18,stack=(p+20,mode))
        n,v = threshold(row,k,scale) if row else (k,6)
        require(m.get(p+16,6)==bytes([n,23])+h16(v&65535)+h16(77 if mode==2 or not row else 0),
                "Threshold, count and carry")
    m.fresh()
    for mask,prior,pending,ready in product(range(256),(0,3),(0,0xF3),(0,1)):
        byte(m,STATE+0x1D9,ready)
        m.put(STATE+0x7E80,bytes([prior,pending]))
        byte(m,STATE+0x7A70,0)
        m.call(16241,ACTOR,mask)
        expect = (32,0) if mask&32 else (prior|mask,pending&~mask)
        require(m.get(STATE+0x7E80,2)==bytes(expect) and m.get(STATE+0x7A70,1)==
                bytes([int(bool(mask&32 and ready and (prior|mask)&2))]),"Status override")
    for mask in range(256):
        m.put(STATE+0x7E80,bytes([255,mask]))
        m.call(16351,ACTOR,mask)
        m.call(16435,ACTOR)
        require(m.get(STATE+0x7E80,2)==bytes([255-mask,0]),"Clear active subset and pending flags")
    for a,b in product((-1,0,0.01,2),repeat=2):
        m.put(STATE+0x7A34,f32(a))
        m.put(STATE+0x7AC0,f32(b))
        require(m.call(15996,ACTOR)==(a>0) and m.call(16099,ACTOR)==(b>0),"Positive timers")
    m.fresh()


def buildup(m):
    for bit,prior,blocked,has,delta in product((0,1,2,4,8,16),(0,1),(0,1),(0,1),(-1,0,1,2,3,32767)):
        byte(m,STATE+0x7E80,prior*bit)
        byte(m,STATE+0x41A,blocked)
        pos = STATE+0x795C
        timer = STATE+0x796C
        half(m,pos,111)
        m.put(timer,f32(1))
        result = m.call(16325,ACTOR,delta&0xFFFFFFFF,TICK if has else 0,bit,stack=(pos,timer,113))
        enter = bool(has and (not prior or bit in (0,2)))
        stop = (bit in (1,4,16) and blocked) or (bit==2 and prior)
        value = narrow(111+delta) if enter else 111
        expect = value if value<113 else 112 if stop else 113
        require(result==int(value>=113 and not stop) and m.get(pos,2)==h16(expect&65535) and
                m.get(timer,4)==f32(77 if enter and delta>0 else 1),"Buildup and eligibility")
    for poison,has,delta,stored in product((0,1),(0,1),(-1,0,1,2,3),(0,1,112,32767)):
        m.fresh()
        if not poison:
            m.rows()
        s = STATE+(0x795C if poison else 0x7AB2)
        goal = (POISON if poison else BURST)[0]
        if not has:
            put(m,PARAM+(0x34 if poison else 0x54),0)
        half(m,s,stored)
        result = m.call(15999 if poison else 15869,ACTOR,delta&0xFFFFFFFF)
        value = narrow(stored+delta) if has else stored
        require(result==int(has and value>=goal) and m.get(s,2)==h16((min(value,goal) if has else stored)&65535),
                "Poison and blast inputs")
    m.fresh()
    for active,old,delta in product((0,1),(0,111),(0,2,114)):
        m.fresh()
        half(m,STATE+0x795C,old)
        half(m,STATE+0x4E6,delta)
        byte(m,STATE+0x7E80,active*2)
        m.commit(True)
        start = not active and old+delta>=113
        expect = 0 if start else min(112,old+delta)
        require(m.get(STATE+0x7E80,1)==bytes([2*int(start or active)]) and
                m.get(STATE+0x795C,2)==h16(expect) and
                (m.row[16001] in m.trace)==start and not m.hp_stores,"Start from status ledger")
    m.fresh()

def poison(m):
    for k,scale,idx in product((0,1,2,3,29,30),(0.7,1,1.5),(0,2)):
        m.fresh()
        byte(m,STATE+0x416,idx)
        m.put(INFO+0x801C+32*idx,f32(scale))
        byte(m,STATE+0x7A70,k)
        m.put(STATE+0x7E80,bytes([4,7]))
        half(m,STATE+0x795C,92)
        for p in (0x796C,0x7970,0x791C):
            m.put(STATE+p,f32(5))
        m.call(16001,ACTOR)
        n,v = threshold(POISON,k,scale)
        require(m.get(STATE+0x7E80,2)==bytes([6,5]) and m.get(STATE+0x7A70,1)==bytes([k]) and
                m.get(STATE+0x7968,2)==h16(v) and m.get(STATE+0x796C,8)==f32(77)+f32(0) and
                m.get(STATE+0x791C,4)==f32(0) and m.get(STATE+0x795C,2)==h16(0),"Poison start")
        half(m,STATE+0x795C,91)
        m.put(STATE+0x791C,f32(17))
        m.call(16000,ACTOR)
        require(m.get(STATE+0x7E80,2)==bytes([4,5]) and m.get(STATE+0x7A70,1)==bytes([n]) and
                m.get(STATE+0x7968,2)==h16(v) and not any(m.get(STATE+0x796C,8)) and
                m.get(STATE+0x791C,4)==f32(17) and m.get(STATE+0x795C,2)==h16(91),"Poison end")
    m.put(INFO+0x801C,f32(1))
    for old,step in product((-0.5,0,3,10000),(0.1,0.5,1,1.5,5)):
        m.put(STATE+0x7970,f32(old))
        m.put(ACTOR+20,f32(step))
        m.call(19202,ACTOR,STATE+0x7970)
        require(m.get(STATE+0x7970,4)==f32(single(old)+single(step)),"Step addition")
    for active,ready,has,elapsed,step in product((0,1),(0,1),(0,1),
                  (0,10,11,11.5,12,59,60,60.5),(0,0.5,1,2,37,60,61)):
        m.fresh()
        byte(m,STATE+0x1D9,ready)
        put(m,PARAM+0x34,TICK if has else 0)
        half(m,STATE+0x7A6E,90)
        m.tick(elapsed,step,active)
        t = elapsed+step
        staged = bool(active and has and int(t)//12!=int(elapsed)//12)
        clear = bool(active and (not has or (ready and t>60)))
        end = 0 if clear else min(t,60) if active else elapsed
        require(m.get(STATE+0x7970,4)==f32(end) and m.get(STATE+0x7A6E,2)==h16(8 if staged else 0)
                and m.get(STATE+0x7E80,1)==bytes([2 if active and not clear else 0])
                and (m.row[16000] in m.trace)==clear and not m.hp_stores,"One tick per change of quotient")
    m.fresh()


def settlement(m):
    for has,slot,count in product((0,1),range(8),(0,1,2,3,30)):
        m.fresh()
        m.rows(slot)
        if not has:
            put(m,PARAM+0x54,0)
        m.put(STATE+0x7AAE,bytes([count,0])+h16(53)+h16(52))
        m.call(15870,ACTOR)
        n,v = threshold(BURST,count,1) if has else (count,53)
        require(m.get(STATE+0x7AAE,6)==bytes([n,0])+h16(v)+h16(0 if has else 52),"Blast reset")
        m.put(STATE+0x7AAE,bytes([count,0])+h16(53)+h16(52))
        put(m,PARAM+8,TICK+0x40)
        m.put(TICK+0x40,bytes([126,127]) if slot&1 else bytes([127,126]))
        half(m,STATE+0x4B4+2*slot,57)
        m.call(15871,ACTOR)
        primary = [0]*8
        primary[slot] = 57+105*has
        selected = [0]*16
        selected[slot+(0 if slot&1 else 8)] = 105*has
        require(m.get(STATE+0x7AAE,6)==bytes([n,0])+h16(v)+h16(0 if has else 52) and
                m.get(STATE+0x7AB9,1)==bytes(1) and m.get(STATE+0x4B4,48)==struct.pack("<24h",*primary,*selected)
                and not m.events and not m.hp_stores,"Blast contribution at a different store")
    for hp,immune,mask,shot,poisoned,burst in product((5,8,18,50,58,163,1000),(0,1),(0,512),
                                                        (0,1),(0,1),(0,52,53)):
        m.fresh()
        m.rows()
        put(m,STATE+0x3E8,hp)
        if shot:
            m.resolve()
            require(m.get(STATE+0x4B4,4)==h16(50)+h16(0),"Independent ordinary value")
        m.tick(active=poisoned)
        put(m,STATE+0x1B4,immune)
        put(m,STATE+0x420,mask)
        half(m,STATE+0x4EC,burst)
        m.commit(True)
        log = []
        end = hp
        for amount in (8*poisoned,50*shot+105*(burst==53)):
            if amount:
                log.extend(hp_writes(end,-amount,1000,1000,0))
                end = log[-1]
                if not end and immune:
                    end = 1
                    log.append(end)
        code = (17 if mask and poisoned else 1) if end==0 else 0
        require([v for _,v in m.hp_stores]==log and m.word(STATE+0x3E8)==end
                and m.get(STATE+0x4B4,4)==h16(50*shot)+h16(105*(burst==53))
                and m.get(STATE+0x426,2)==h16(code)
                and m.get(STATE+0x7A6E,2)==h16(8 if poisoned and not end else 0)
                and (m.row[15871]+0x70 in m.trace)==(burst==53),"Two commits and later setters")
    m.fresh()

def joints(m):
    m.fresh()
    for key in (0,1,2,47,101,102,127,128,254,255,256,257,-1,-2):
        index = m.get(MAP+(key&255),1)[0]
        pos = BANK+168*index
        pos_key = 0 if index==255 else pos+56
        matrix = ACTOR+0xB0 if index==255 or key<0 else pos+8
        require(m.call(19206,ACTOR,key&0xFFFFFFFF)==pos_key and
                m.run("matrix",m.row[24253]+0xB8,ACTOR,key&0xFFFFFFFF)==matrix,"Joint views")
        xyz = points(2,key+1,3)
        m.put(pos_key or BANK+2*168+56,xyz)
        m.call(16105,ACTOR,key&0xFFFFFFFF,INFO+0xD000)
        require(m.get(INFO+0xD000,16)==xyz+bytes(4) and m.trace.count(m.row[19206])==1+int(index==255),
                "Joint location and fallback")
    for source,room in product((0,1,2,255,257),(0,1,2,255)):
        put(m,INFO+0xC90,source)
        byte(m,STATE+0x14C,room)
        require(m.call(16506,ACTOR)==(source==room),"Active room word")
    put(m,INFO+0xC90,1)
    for slot,joint,visible in product(range(8),(-1,2,101,127,256),(0,1)):
        m.fresh()
        m.rows(slot)
        byte(m,STATE+0x14C,visible)
        m.put(BLAST+16+20*slot,struct.pack("<i4f",joint,4,2,1,2))
        j = joint if joint!=-1 else 0
        idx = m.get(MAP+(j&255),1)[0]
        loc = points(5,slot,8)
        m.put(BANK+168*(2 if idx==255 else idx)+56,loc)
        m.call(16154,ACTOR,stubs=m.effect_stubs)
        require(len(m.visual)==2*visible,"Room filter for blast effect")
        if visible:
            manager,p = m.visual[0]
            require(manager==INFO+0x5000 and p[6:10]==h16(1)+h16(129) and
                    p[0x28:0x34]==(points(4,2,1) if j else bytes(12)) and
                    p[0x48:0x54]==f32(fold(2 if j else 1,0.7))*3 and p[92:100]==u32(ACTOR)+u32(j)
                    and m.visual[1]==(INFO+0x6000,63,loc+bytes(4),1),"Blast visual and location request")
    m.fresh()


def bubble(m):
    for i,act,key,ready,left in product((16275,16218),(96,97,100,101),(1,17,18,19),(0,1),(0,0.5,1,1.5)):
        m.fresh()
        byte(m,STATE+0x1C0,key)
        byte(m,STATE+0x1CA,10)
        byte(m,STATE+0x1CB,act)
        byte(m,STATE+0x7E80,2*ready)
        addr = STATE+(0x791C if i==16275 else 0x7920)
        m.put(addr,f32(left))
        m.call(i,ACTOR,stubs=m.effect_stubs)
        allowed = ready if i==16275 else act==100
        emit = allowed and left<=1
        expected = left if not allowed else 90 if emit else left-1
        require(len(m.visual)==int(emit) and m.get(addr,4)==f32(expected),"Separate visual timer")
        if emit:
            if key in (17,18) and act==(97 if i==16275 else 100):
                manager,p = m.visual[0]
                require(manager==INFO+0x5000 and p[6:10]==(h16(1)+h16(94) if i==16275 else h16(0)+h16(1))
                        and p[12:16]==u32(24) and p[40:52]==points(0,245,-63) and
                        p[72:84]==f32(2.5)*3 and p[92:100]==u32(ACTOR)+u32(3),"Alternate request")
            else:
                require(m.visual==[(ACTOR+0xC78,1002 if i==16275 else 1004,0xFFFFFFFF)],"Ordinary request")
    for key,mask,clock_a,clock_b,elapsed,visual in product((1,65,66,67),(0,2,4,6),(0,1),(0,1),(0,11),(0,2)):
        m.fresh()
        byte(m,STATE+0x1C0,key)
        m.tick(elapsed,1,int(bool(mask&2)))
        byte(m,STATE+0x7E80,mask)
        m.put(STATE+0x7A34,f32(clock_a))
        m.put(STATE+0x7AC0,f32(clock_b))
        m.put(STATE+0x791C,f32(visual))
        m.call(16394,ACTOR,stubs=m.effect_stubs)
        events = []
        if mask&4:
            events.append((1003,0xFFFFFFFF))
        if mask&2 and not visual:
            events.append((1002,0xFFFFFFFF))
        if clock_a:
            events.append((1006,0))
        if clock_b:
            events.append((1011,0xFFFFFFFF) if key in (65,66) else (1006,1))
        times = ((1 if visual else 90) if mask&2 else visual,60 if mask&4 else 0,
                 36 if clock_a else 0,(120 if key in (65,66) else 40) if clock_b else 0)
        require(m.visual==[(ACTOR+0xC78,*v) for v in events] and not m.hp_stores and
                m.get(STATE+0x791C,16)==struct.pack("<4f",*times) and
                m.get(STATE+0x7A6E,2)==h16(8 if elapsed and mask&2 else 0),"Independent HP and visual clocks")
    m.fresh()

def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Status(images[reg],reg,rows[reg])
        thresholds(m)
        buildup(m)
        poison(m)
        settlement(m)
        joints(m)
        bubble(m)
        for i,n in ((15953,348),(21199,168),("matrix",14)):
            require(m.summary.pop(i)==n,"Outer and interior status tests")
        require(prior is None or prior==m.summary,"Status sample count")
        prior = m.summary
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
