"""Trace independent monster displacement queries and their two body lists."""
from __future__ import annotations

from itertools import product
import math
import struct

from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from geometry_probes import ACTOR,STATE,GEOMETRY,DEFENSE,LEFT,RIGHT,OUT,shape,unpack,points,f32
from replay_native import ARENA,h16,u32
from roster_probes import Roster,put,byte,SESSION,lookup as rosters
from stock_flow import REGIONS,decode_arm

LIST = ARENA+0x116000
QUERY = ARENA+0x119000
ROOT = LIST+0x1000


def lookup(images):
    rows = rosters(images)
    more = recover(images,{20727:(0,0xD8),20734:(0,0x298),21359:(0,0x9C)})
    for reg,row in rows.items():
        row.update(more[reg])
        targets(images[reg],row,((21359,0x3C,20727),(20727,0x40,13578),(20727,0x50,15831),
            (20727,0x74,15963),(20727,0x88,16506),(20727,0xB0,20734),(15963,8,15872),(15963,28,15936),
            (20734,0xD4,15901),(20734,0xFC,21217),(20734,0x144,11114),(20734,0x1B4,11112),
            (20734,0x244,20731),(21217,0x7C,21212),(11114,0x34,1992),(11112,0x50,1997)))
        pc = row[15936]+24
        row[13480],link = decode_arm(pc,load_word(images[reg],pc))
        require(not link,"Definition tail")
    return rows


def body(x=0,tag=0,flags=0,disable=0):
    first = points(x,-2 if tag else 0,0)
    return h16(255)+h16(0)+h16(tag)+bytes(4)+h16(flags)+h16(disable)+h16(0)+f32(1)+first+points(x,2,0)


class Push(Roster):
    def __init__(self,image,reg,row):
        super().__init__(image,reg,row)
        self.bind(load_word(image,row[20734]+0x2A4),GEOMETRY)
        self.bind(load_word(image,row[21359]+0x388),QUERY)
        require(load_word(image,row[15936]+32)==load_word(image,row[20727]+0xD8),"Shared monster manager")
        self.bind(load_word(image,row[13480]+20),ROOT)
        self.put(ROOT,u32(ROOT+0x500)*256)
        put(self,ROOT+0x500,ROOT+0x800)
        byte(self,ROOT+0x808,2)
        self.defaults()

    def defaults(self):
        self.reset()
        byte(self,ACTOR+0xD2C,1)
        byte(self,STATE+0x1C0,1)
        self.put(DEFENSE,body()+h16(65535))
        self.put(LIST,body(10)+h16(65535))
        put(self,STATE+0x578,LIST)
        put(self,SESSION+0xC90,0)

    def vector(self,p):
        return struct.unpack("<3f",self.get(p,12))

    def scale(self,value):
        self.uc.reg_write(self.a.UC_ARM_REG_S0,int.from_bytes(f32(value),"little"))

    def query(self,i=20734,x=1,mode=0,radius=1,level=1):
        self.put(OUT,points(x,0,0)+f32(88))
        self.scale(radius)
        args = (ACTOR,mode) if i==20734 else (level,mode) if i==20727 else (mode,)
        return self.call(i,QUERY,OUT,*args),self.vector(OUT)

def probes(m):
    for k in range(256):
        byte(m,STATE+0x556,k)
        require(m.call(15872,ACTOR)==int(bool(k)) and m.call(15963,ACTOR)==(9 if k else 2),
                "Override and rank byte")
    m.defaults()
    for disabled,override,room,flag,level in product((0,1,2),(0,1),(0,1),(0,1),(0,2,3,9,10,0xFFFFFFFF)):
        byte(m,STATE+0x55A,disabled)
        byte(m,STATE+0x556,override)
        byte(m,STATE+0x14C,room)
        byte(m,ACTOR+0xD2C,flag)
        b,_ = m.query(20727,level=level)
        expected = bool(disabled!=1 and flag and not room and level<=(9 if override else 2))
        require(b==expected and (m.row[20734] in m.trace)==expected and m.trace.count(m.row[13578])==32,
                "Actor filters before position correction")
    m.defaults()
    for other,mode,x in product((0,LIST),(0,1,2),(1,5,9,10,11)):
        put(m,STATE+0x578,other)
        enabled,xyz = m.query(20734,x,mode)
        center = 10 if mode==1 and other else 0
        valid = mode<2 and abs(x-center)<=2
        value = center+(2 if x>center else -2) if valid else x
        require(enabled==valid and xyz==(value,0,0),"Second body list with optional fallback")
    m.defaults()
    for mode in (0,1):
        for x in (-12,-11,-10,0,1,10,11,30,31,32):
            valid = mode==1 and abs(x-10)<=21
            end = (31 if x>10 else -11) if valid else x
            require(m.query(21359,x,mode)==(int(valid),(end,0,0)) and
                    (m.row[20727] in m.trace)==bool(mode),"Higher request with hardcoded probe radius")
    for mask,avoid in product((0,0x7F4D,*(1<<i for i in range(16))),(0,1)):
        m.put(DEFENSE,body(flags=mask,disable=1))
        m.put(STATE+0x42C,h16(avoid))
        b,_ = m.query()
        require(b==int(not avoid and not (mask&~0x7F4D)),"Correction mask")
    m.defaults()
    for seq,final in (((0,0,0,0),2),((0,2),1),((0,2,0),2),((0,0,2,2),2),((0,2,2,0),0),((0,1.25),-0.75)):
        m.put(DEFENSE,b"".join(body(x) for x in seq)+h16(65535))
        require(m.query()==(1,(final,0,0)) and m.trace.count(m.row[11114])==min(3,len(seq))
                and m.get(OUT+12,4)==f32(88),"Combine at most three accepted corrections")
    m.defaults()


def vectors(m):
    for kind,x in product((0,1,2,3),(-3,-2,-1,0,1,2,3)):
        m.put(DEFENSE,body(x,kind))
        m.put(LEFT,bytes(64))
        m.scale(1)
        result = m.call(21217,GEOMETRY,ACTOR,DEFENSE,LEFT,stack=(1,))
        require(result==(1,2,2,0)[kind] and (kind==3 or
            m.vector(LEFT)==(x,-2 if kind else 0,0) and m.get(LEFT+32,4)==f32(1)
            and (not kind or m.vector(LEFT+16)==(x,2,0))),"Reformat body with radius")
    for x,a,b in product((-3,-2,-1,-0.01,0,0.01,1,2,3),(0.5,1),(0.5,1)):
        m.put(LEFT,unpack(shape(1,0,a)))
        m.put(RIGHT,unpack(shape(1,x,b)))
        hit = abs(x)<=a+b
        direction = 1 if x*x<0.001 or x>0 else -1
        distance = abs(x) if x*x>=0.001 else 0
        depth = distance-(a+b)
        for both in (0,1):
            res = m.call(1992,LEFT,RIGHT,OUT if both else 0,OUT+64)
            require(res==hit and m.vector(OUT+80)==(-direction,0,0)
                    and m.get(OUT+96,4)==f32(depth) and m.get(OUT+104,1)==bytes([hit]),
                    "Pair distance, direction and validity")
            if both:
                require(m.vector(OUT+16)==(direction,0,0) and m.get(OUT+32,4)==f32(depth)
                        and m.get(OUT+40,1)==bytes([hit]),"Opposite contact")
        m.put(OUT,bytes(32))
        require(m.call(11114,LEFT,RIGHT,OUT)==hit and m.vector(OUT)==
                ((-abs(depth)*direction,0,0) if hit else (0,0,0)),"Sphere correction")
    for x in (-3,-2,-1,0,1,2,3):
        m.put(LEFT,unpack(shape(2,0)))
        m.put(RIGHT,unpack(shape(1,x)))
        m.put(OUT,bytes(32))
        hit = abs(x)<=2
        require(m.call(11112,LEFT,RIGHT,OUT,OUT+16)==hit and
                m.vector(OUT)==(-x if abs(x)==1 else 0,0,0) and
                m.vector(OUT+16)==(x if abs(x)==1 else 0,0,0),"Long shape corrections")
    for xyz,n in product(((0,0,0),(3,4,0),(0,-1,0),(0,0,-1)),(0,1,4,25)):
        m.put(OUT,points(*xyz)+f32(18))
        m.put(OUT+16,f32(n))
        m.call(20731,QUERY,OUT,OUT+16)
        length = math.sqrt(sum(v*v for v in xyz)) or 1
        require(all(abs(v-w*math.sqrt(n)/length)<0.000001 for v,w in zip(m.vector(OUT),xyz))
                and m.get(OUT+12,4)==f32(0),"Rescale a combined vector")


def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Push(images[reg],reg,rows[reg])
        probes(m)
        vectors(m)
        require(m.summary.pop(24717)==1 and (prior is None or m.summary==prior),"Correction sample count")
        prior = m.summary
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
