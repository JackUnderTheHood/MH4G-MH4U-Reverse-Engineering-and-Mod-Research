"""Check the two shape banks and all nine pair routes into the contact resolver."""
from __future__ import annotations

from itertools import product
import math
import struct

from actor_probes import load_word
from contact_rules import body_gate
from bounded_cpu import Batch
from entry_checks import recover,targets
from native_index import require
from replay_native import ARENA,h16,u32
from stock_flow import REGIONS

GEOMETRY = ARENA+0x1000
HIT = ARENA+0x6000
ACTOR = ARENA+0x10000
STATE = ARENA+0x20000
OFFENSE = ARENA+0x30000
DEFENSE = ARENA+0x31000
LEFT = ARENA+0x32000
RIGHT = ARENA+0x32100
OUT = ARENA+0x32200
PAIRS = ((11111,11108,11109),(11106,11101,11102),(11107,11104,11105))
SITE = (0x244,0x288,0x304,0x390,0x404,0x4A0,0x558,0x5D0,0x674)


def lookup(images):
    rows = recover(images,{21196:(0,0xBC),21197:(0,0xB8),21208:(0,0x760),11111:(0,0xE0),24717:(0,0x3E8)})
    for reg,row in rows.items():
        im = images[reg]
        targets(im,row,[(21208,off,i) for off,i in zip(SITE,sum(PAIRS,()))]+[(21208,0xA0,21196),(21208,0xC8,15901),(21208,0x178,16061),
                        (21208,0x1B8,16049),(21208,0x1F8,21197),(21208,0x728,21199),(11105,0x48,1955),(1955,0x2C,4952),
                        (1955,0x44,25706),(25706,0x11C4,25676),(11108,0x48,1997),
                        (11109,0x48,1952),(11107,0x34,1952),(11102,0x48,1953),
                        (11104,0x34,1953),(11106,0x34,11096),(11101,0x48,11096),
                        (11101,0x54,11096),(11101,0x74,11100),(11106,0x50,11103)])
    return rows


def f32(v):
    return struct.pack("<f",v)


def points(x,y,z):
    return struct.pack("<3f",x,y,z)


def top(m,pc,count):
    return [m.word(pc+4*i) for i in range(count)]


def shape(kind,x,r=1.,axis=(0,2,0)):
    start = points(x,0,0) if kind==1 else points(x-axis[0],-axis[1],-axis[2])
    end = points(x+axis[0],axis[1],axis[2])
    return bytes([kind,0,0,0])+f32(r)+start+end


def unpack(raw):
    if raw[0]==1:
        return raw[8:20]+raw[4:8]
    return raw[8:20]+bytes(4)+raw[20:32]+bytes(4)+raw[4:8]


class Geometry(Batch):
    budget = 500000
    seconds = 7

    def __init__(self,im,reg,row):
        super().__init__(im,reg)
        self.im = im
        self.row = row
        self.bindings_seen = []
        self.capture = {row[21199]:self.accept}
        self.put(ACTOR+0xE28,u32(STATE))
        self.table = load_word(im,row[24717]+0x3EC)
        v = load_word(im,row[4952]+0x104)
        bank = load_word(im,row[25676]+0x468)
        require(v==self.table+0x8120 and v==load_word(im,row[25706]+0x334)
                and v==load_word(im,row[24717]+0x41C)+48,"Vector root")
        for p,n in ((self.table,0x8400),(bank,256)):
            require(self.end+4096<=p<0x01180000-n,"Expected a data cell")
            self.uc.mem_map(p&~4095,((p+n+4095)&~4095)-(p&~4095))
        for off in (0x408,0x428):
            p = load_word(im,row[24717]+off)
            require(self.end+4096<=p<0x01180000,"Expected initialized data")
            self.uc.mem_protect(p&~4095,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.run(24717,row[24717])
        wave = struct.unpack("<4096f",self.get(self.table,16384))
        require(max(abs(x-math.sin(i*math.tau/4096)) for i,x in enumerate(wave))<0.000001
                and self.get(self.table+16384,16384)==f32(1/64)*4096,"Scalar defaults")
        for n,xyz in enumerate(((0,0,0),(1,1,1),(-1,-1,-1),(1,0,0),(0,1,0),(0,0,1))):
            require(self.get(v+16*n,16)==points(*xyz)+bytes(4),"Vector defaults")
        pool = ARENA+0x38000
        self.bind(bank+16,pool)
        self.put(pool,u32(pool+64))
        self.put(pool+96,u32(row[15901]+32))
        self.put(pool+120,u32(row[15901]+36))
        self.scratch = {6144:ARENA+0x40000,8192:ARENA+0x42000}
        def reserve(cpu,owner,size,align,_):
            require(owner==pool and size in self.scratch and align==16,"Scratch request")
            self.put(self.scratch[size],bytes(size))
            return self.scratch[size]
        def release(cpu,owner,p,*args):
            require(owner==pool and p in self.scratch.values(),"Scratch return")
            return 0
        self.capture[row[15901]+32] = reserve
        self.capture[row[15901]+36] = release

    def accept(self,cpu,world,hit,actor,position):
        require((world,hit,actor)==(GEOMETRY,HIT,ACTOR),"Resolver inputs")
        sp = self.uc.reg_read(self.a.UC_ARM_REG_SP)
        a,b,body,event = top(self,sp,4)
        self.bindings_seen.append((event,body,*(struct.unpack("<3f",self.get(p,12)) for p in (position,a,b))))
        return 1

    def seed(self,left,right,slot=0,body=0):
        self.bindings_seen.clear()
        self.put(GEOMETRY,bytes(0x2850))
        self.put(HIT,bytes(256))
        self.put(OFFENSE,bytes(512))
        self.put(DEFENSE,bytes(512))
        self.put(HIT+0x1C,u32(slot))
        self.put(HIT+0x80,u32(OFFENSE))
        self.put(STATE+0x574,u32(DEFENSE))
        self.put(STATE+0x518,u32(body))
        self.put(OFFENSE+40,h16(0xFFFF))
        self.put(DEFENSE+44,h16(0xFFFF))
        self.put(GEOMETRY+0x2034+32*slot,left)
        self.put(GEOMETRY+0x24+32*body,right)

    def match(self):
        self.bindings_seen.clear()
        return self.run(21208,self.row[21208],GEOMETRY,HIT,ACTOR,stubs=self.capture)


def load_shapes(m):
    for index,begin,limit in ((21196,0x2034,64),(21197,0x24,256)):
        for slot in (0,limit-1,limit,0xFFFFFFFF):
            for kind in (0,1,2,3,4):
                raw = shape(kind,7,3,(1,2,3))
                if slot<limit:
                    m.put(GEOMETRY+begin+32*slot,raw)
                for missing in (False,True):
                    dest = [LEFT,RIGHT,OUT]
                    if missing and 1<=kind<=3:
                        dest[kind-1] = 0
                    for p in (LEFT,RIGHT,OUT):
                        m.put(p,b"\xAA"*40)
                    value = m.run(index,m.row[index],GEOMETRY,slot,*dest[:2],stack=dest[2:])
                    expected = kind if slot<limit and kind<=3 and not missing else 0
                    require(value==expected,"Shape tag or bounds")
                    for i,p in enumerate((LEFT,RIGHT,OUT),1):
                        goal = bytearray(b"\xAA"*40)
                        if value==i:
                            goal[:12] = raw[8:20]
                            if i==1:
                                goal[12:16] = raw[4:8]
                            else:
                                goal[16:28] = raw[20:32]
                                goal[32:36] = raw[4:8]
                        require(m.get(p,40)==goal,"Sparse output")
    for x in (-3,0,2):
        for k in range(5):
            before = unpack(shape(2,x,axis=(k,3,0)))
            m.put(LEFT,before)
            m.run(11096,m.row[11096],LEFT,RIGHT)
            radius = struct.unpack("<f",f32(math.sqrt(k*k+9)))[0]+1
            require(m.get(RIGHT+40,12)==points(2*k,6,0) and m.get(RIGHT+56,12)==points(x,0,0)
                    and m.get(RIGHT+72,4)==f32(radius),"Axis, center and bound")


def pair_cases(m):
    for a,b in product((1,2,3),repeat=2):
        index = PAIRS[a-1][b-1]
        for x in (0,0.5,1,1.5,1.999,2,2.001,4):
            left,right = shape(a,0),shape(b,x)
            m.put(LEFT,unpack(left))
            m.put(RIGHT,unpack(right))
            m.put(OUT,bytes(128))
            expected = x<2 or (x==2 and (a,b) not in ((2,1),(2,2)))
            if a==b==3:
                expected = x in (0.5,1)
            require(m.run(index,m.row[index],LEFT,RIGHT,OUT,stubs=m.capture)==expected,"Pair result")
            result = m.get(OUT,12)
            m.seed(left,right)
            m.match()
            require(m.row[index] in m.trace and bool(m.bindings_seen)==expected,"Pair dispatch")
            if expected:
                event,body,pos,source,target = m.bindings_seen[0]
                require(len(m.bindings_seen)==1 and event==OFFENSE and body==DEFENSE
                        and points(*pos)==result and points(*source)==points(0,0,0)
                        and points(*target)==points(x,0,0),"Resolver arguments")
            if a==b==3 and expected:
                require([v for p,_,v,*_ in m.events if p!=m.row[21199]]==
                        [6144,8192,*m.scratch.values()],"Scratch lifetime")
            helper = {(1,2):1997,(1,3):1952,(3,1):1952,(2,3):1953,(3,2):1953,(3,3):1955}.get((a,b))
            if helper:
                first,second = (RIGHT,LEFT) if a<=b else (LEFT,RIGHT)
                for missing in (False,True):
                    hit = expected or (missing and helper==1955 and x==0)
                    require(m.run(helper,m.row[helper],first,second,0 if missing else OUT,0,
                                  stubs=m.capture)==hit,"Direct pair helper")
    for a,b in ((1,2),(1,3),(2,1),(3,1)):
        index = PAIRS[a-1][b-1]
        for y in (0,1.999,2,2.001,2.999,3,3.001,3.5,3.999,4,4.001,5):
            m.put(LEFT,unpack(shape(a,0)))
            m.put(RIGHT,unpack(shape(b,0)))
            m.put(LEFT if a==1 else RIGHT,points(0,y,0))
            expected = y<=3 if 3 in (a,b) else y<4 if a==2 else y<=4
            require(m.run(index,m.row[index],LEFT,RIGHT,OUT,stubs=m.capture)==expected,"Axial endpoint")


def gates(m):
    def bit(pos,k):
        m.put(STATE+pos,u32(k&0xFFFFFFFF))
    for i,offset in ((16061,0x7E64),(16049,0x7E60)):
        for k in (-0x80000000,-1,0,1,0x7FFFFFFF):
            bit(offset,k)
            require(m.run(i,m.row[i],ACTOR)==(k>0),"Signed status counter")
        bit(offset,0)
    for a,b in product((0,1,2,3,0x8000,65535,65536),repeat=2):
        bit(0x42C,a)
        require(m.run(15901,m.row[15901],ACTOR,b)==bool(a&b&65535),"Body exclusion")
    bit(0x42C,0)
    for code in range(256):
        for mask in (0,*(1<<n for n in range(16)),0xAD,0x155,0x801F,65535):
            m.seed(shape(1,0),shape(1,1))
            m.put(HIT+58,bytes([code]))
            m.put(DEFENSE+10,h16(mask))
            allowed = body_gate(code,mask)
            m.match()
            require(bool(m.bindings_seen)==allowed,"Category mask")
    for control,level in product((0,4),(-1,0,1)):
        bit(0x7E64,level)
        m.seed(shape(1,0),shape(1,1))
        m.put(HIT+48,u32(control))
        m.put(DEFENSE+10,h16(0x8000))
        m.match()
        require(bool(m.bindings_seen)==body_gate(0,0x8000,level,control),"High body mask")
    for species,level in product((0,106,107,108,109),(-1,0,1)):
        bit(0x7E60,level)
        m.put(STATE+0x1C0,bytes([species]))
        m.seed(shape(1,0),shape(1,1))
        m.put(DEFENSE+12,h16(0x8000))
        m.put(HIT+0x95,b"\x80")
        m.match()
        changed = species in (107,108) and level>0
        require(len(m.bindings_seen)==1 and m.get(HIT+0x95,1)==bytes([130 if changed else 128]),
                "Pair marker")
    for slot,body in ((0,0),(1,1),(63,255),(64,0),(0,256)):
        m.seed(shape(1,0),shape(1,1),slot,body)
        m.match()
        require(len(m.bindings_seen)==int(slot<64 and body<256),"Boundary indices")
    for stop in (0,1,2,3,4):
        m.seed(shape(1,0),shape(1,1))
        if stop==0:
            m.put(STATE+0x574,u32(0))
        elif stop==1:
            m.put(OFFENSE,h16(0xFFFF))
        elif stop==2:
            m.put(DEFENSE,h16(0xFFFF))
        elif stop==3:
            m.put(STATE+0x42C,h16(8))
            m.put(DEFENSE+12,h16(8))
        else:
            m.put(OFFENSE+40,h16(0))
            m.put(OFFENSE+80,h16(65535))
            m.put(DEFENSE+44,h16(0))
            m.put(DEFENSE+88,h16(65535))
            m.put(GEOMETRY+0x24,shape(1,10))
            m.put(GEOMETRY+0x44,shape(1,11))
            m.put(GEOMETRY+0x2054,shape(1,10))
        value = m.match()
        require(len(m.bindings_seen)==int(stop==4),"List guard")
        if stop==0:
            require(value==STATE,"Empty bank return is not a hit flag")
        if stop==4:
            require(m.bindings_seen[0][:2]==(OFFENSE+40,DEFENSE) and
                    m.trace.count(m.row[11111])==3,"Outer and inner order")


def survey(images):
    rows = lookup(images)
    counts = []
    for reg in REGIONS:
        m = Geometry(images[reg],reg,rows[reg])
        load_shapes(m)
        pair_cases(m)
        gates(m)
        counts.append(m.summary)
    require(len(counts[0])==21 and counts[0]==counts[1]==counts[2],"Shape coverage")
    return {i:(*(rows[r][i] for r in REGIONS),v) for i,v in sorted(counts[0].items())}
