"""Integrate native collision setup and the separate event dispatch for hunters, monsters and companions."""
from __future__ import annotations

from itertools import product
import math
import struct

from actor_probes import load_word
from contact_rules import routes as control_routes
from entry_checks import recover, targets
from geometry_probes import (GEOMETRY, HIT, ACTOR, STATE, OFFENSE, DEFENSE, LEFT, RIGHT, OUT,
                             Geometry,REGIONS,f32,points,shape,lookup as objects)
from native_index import require
from replay_native import ARENA, h16, u32

MONSTERS = ARENA+0x50000
PLAYERS = ARENA+0x54000
OTHERS = ARENA+0x58000
SESSION = ARENA+0x5C000
HUNTER = ARENA+0x60000
BASE = ARENA+0x70000
PLAYER = ARENA+0x80000
SOURCE = ARENA+0x90000
PEER = ARENA+0xA0000
TABLE = ARENA+0xB0000
P1 = ARENA+0xB1000
P2 = ARENA+0xB2000
BUDDY = ARENA+0xC0000
COMPANION = ARENA+0xD0000
PET = ARENA+0xE0000


def lookup(images):
    rows = objects(images)
    extra = recover(images,{21231:(0,0x3B0),21216:(0,0x148),21215:(0,0x2D4),19939:(0,0xDC)})
    for reg,row in rows.items():
        im = images[reg]
        row.update(extra[reg])
        targets(im,row,((21231,0xC0,19939),(19939,0x64,15901),(19939,0x80,21198),
            (19939,0xBC,21198),(19939,0xAC,21211),(21211,0x7C,21212),(21231,0x260,21212),
            (21212,0x284,15823),(21212,0x32C,18622),(21212,0x338,24703),(21212,0x360,24695),
            (24717,0x28,24703),(21231,0x138,19110),(21231,0x148,19269),(21231,0x15C,19841),
            (21231,0x1A4,13578),(21231,0x1B4,15831),(21231,0x2EC,13734),(21231,0x2FC,1820),
            (21231,0x484,21218),(21231,0x4F4,21216),(21231,0x504,13976),(21231,0x530,19935),
            (21231,0x560,19110),(21231,0x570,19269),(21231,0x584,19841),(21231,0x608,19938),
            (21231,0x620,19944),(21231,0x658,19870),(19870,48,24319),(21231,0x688,24324),
            (21231,0x6A4,21215),(21231,0x6D4,13578),(21231,0x6E4,15831),(21231,0x70C,16522),
            (21231,0x780,19938),(21231,0x798,19937),(21231,0x7B0,19944),(21231,0x888,21208),
            (21231,0x8AC,13734),(21231,0x8BC,1820),(21231,0x940,19938),(21231,0x958,19944),
            (21231,0xB08,21210),(21210,0x238,21201),(21231,0x9E0,16988),(21231,0x9F8,16692),
            (21231,0xA74,16986),(21231,0xA8C,17020),(21231,0xAD4,17006),(21231,0xAEC,17006),(19937,0x44,15842),(19937,0x70,15842),(16522,0x34,16123),
            (16522,0x74,16123),(16522,0x58,16499),(16522,0x9C,16499),
            (21216,0x54,19110),(21216,0xC0,13578),(21216,0xCC,16295),(21216,0xF0,13734),
            (21215,0x74,21197),(21215,0xB0,21196),(21215,0x21C,21193),(21215,0x230,21202),
            (21218,0x1C,19206),(21218,0x2C,19206)))
        for p,q in ((0x3BC,0x820),(0x3C0,0x828),(0x3C8,0xC04)):
            require(load_word(im,row[21231]+p)==load_word(im,row[21231]+q),"Manager identity")
    return rows


def put(m,p,n):
    m.put(p,u32(n&0xFFFFFFFF))


def byte(m,p,n):
    m.put(p,bytes([n]))


class Roster(Geometry):
    def __init__(self,im,reg,row):
        super().__init__(im,reg,row)
        for i,k,addr in ((21231,0x3BC,PLAYERS),(21231,0x3C0,MONSTERS),(21231,0x3C8,OTHERS),
                         (21231,0x814,SESSION),(19110,0x2C,SESSION),(19939,0xE0,GEOMETRY)):
            self.bind(load_word(im,row[i]+k),addr)
        self.joints = {16:P1,19:P2,11:P1,13:P2,4:P1,7:P2}
        self.ex = dict(self.capture)
        self.ex.update({row[13976]:lambda *_:0,row[24319]:lambda *_:0,row[19206]:self.joint,
                row[21193]:lambda *_:1,row[21202]:lambda *_:2,row[21201]:lambda *_:0})
        self.ex[row[15901]+40] = lambda *_:0
        self.ex[row[15901]+44] = self.other_end
        self.ex[row[15901]+48] = self.radius
        put(self,TABLE+24,row[15901]+40)
        put(self,TABLE+176,row[15901]+44)
        put(self,TABLE+184,row[15901]+48)
        self.reset()

    def joint(self,m,owner,index,*_):
        return self.joints[index]

    def other_end(self,m,owner,out,*_):
        self.put(out,points(0,4,0))
        return out

    def radius(self,*_):
        self.uc.reg_write(self.a.UC_ARM_REG_S0,0x3F800000)
        return 0

    def reset(self):
        self.seed(shape(0,0),shape(0,0))
        for p,n in ((STATE,0x8000),(BASE,0x1000),(PLAYER,0x9400),(PEER,0x8000),
                    (COMPANION,0x4000),(PET,0x1000),(MONSTERS,160),(PLAYERS,0xAB0),(OTHERS,48)):
            self.put(p,bytes(n))
        put(self,ACTOR+0x38,0)
        put(self,HUNTER,TABLE)
        put(self,HUNTER+0xE30,PLAYER)
        put(self,HUNTER+0xA29C,BASE)
        put(self,SOURCE+0xE28,PEER)
        put(self,BUDDY+0xE28,COMPANION)
        put(self,BUDDY+0x3C78,PET)
        put(self,HIT,TABLE)
        put(self,GEOMETRY+0x2028,HIT)
        put(self,MONSTERS+24+31*4,ACTOR)
        byte(self,STATE+0x140,1)
        byte(self,STATE+0x143,1)
        byte(self,HIT+5,1)
        byte(self,HIT+8,3)
        self.put(HIT+0x34,h16(65535))
        self.put(HIT+20,f32(1))
        self.put(STATE+0x1B8,f32(1)*2)
        put(self,STATE+0x574,DEFENSE)
        self.put(OFFENSE,h16(255))
        self.put(OFFENSE+12,f32(1)+points(0,0,0)+points(0,4,0))
        self.put(DEFENSE,h16(255))
        self.put(DEFENSE+16,f32(1)+points(1,0,0)+points(1,4,0))
        self.put(P1,points(-1,0,0))
        self.put(P2,points(1,0,0))

    def player(self):
        put(self,PLAYERS+0xAA8,1)
        put(self,PLAYERS+0xA98,HUNTER)
        byte(self,PLAYER,1)
        byte(self,PLAYER+0x93D4,1)

    def companion(self):
        put(self,OTHERS+36,BUDDY)
        byte(self,COMPANION,1)
        byte(self,COMPANION+0x2DC1,1)
        self.put(PET+0x21C,f32(1))
        byte(self,HIT+8,7)

    def call(self,i,*args,stack=()):
        return self.run(i,self.row[i],*args,stack=stack,stubs=self.ex)

    def build(self):
        self.call(21231,GEOMETRY)

    def dispatch(self):
        self.bindings_seen.clear()
        return self.run("pairs",self.row[21231]+0x4E8,GEOMETRY,stubs=self.ex)


def eligibility(m):
    m.reset()
    for owner,flag,code,reader,base in ((HUNTER,PLAYER,0x93D4,19269,PLAYER),
                                       (BUDDY,COMPANION,0x2DC1,1820,COMPANION)):
        for a,b in product((0,1,2,255),repeat=2):
            byte(m,flag,a)
            byte(m,base+code,b)
            require(m.call(reader,owner)==bool(a and b==1),"Pair readiness")
    for a in range(32):
        byte(m,STATE+0x140,a)
        require(m.call(15831,ACTOR)==bool(a),"Monster readiness")
        byte(m,PLAYER+0x371,a)
        require(m.call(19841,HUNTER)==(a==8),"Hunter event gate")
        byte(m,PET+0x50E,a)
        require(m.call(16988,BUDDY)==(a==1),"Companion event gate")
        byte(m,COMPANION+0x2DBC,a)
        require(m.call(17020,BUDDY)==(a==4),"Companion mode")
        byte(m,STATE+0x78E7,a)
        require(m.call(15842,ACTOR)==(1<=a<=5),"Linked owner range")
    for stage,sub in product((0,4,7,8),range(19)):
        byte(m,PLAYER+0x371,stage)
        m.put(PLAYER+0x372,h16(sub))
        require(m.call(24324,HUNTER)==(stage==7 and sub in (2,5,6,9,10,12,13,15,16)),
                "Hunter special cases")
        byte(m,COMPANION+0x2DBC,stage)
        m.put(COMPANION+0x2DBE,h16(sub))
        require(m.call(16986,BUDDY)==(stage==4 and sub in (2,4,5,7)),"Companion special cases")
    for value in (-1,0,1):
        m.put(PET+0x890,f32(value))
        require(m.call(17006,BUDDY)==(value>0),"Companion scalar")
    for flag,mask in product((0,1,32,64,96,128,255,65535,65536),repeat=2):
        put(m,PET+0x7D0,flag)
        put(m,STATE+0x420,flag)
        require(m.call(16692,BUDDY,mask)==bool(flag&mask&65535),"Any requested bit")
        require(m.call(16123,ACTOR,mask)==(flag&mask==mask),"All requested bits")
    for slot in range(4):
        put(m,PLAYERS+0xA98+4*slot,HUNTER+4*slot)
    for slot in range(2):
        put(m,OTHERS+36+4*slot,BUDDY+4*slot)
    for gate in (0,1,2):
        byte(m,SESSION+90,gate)
        for slot in range(6):
            require(m.call(19110,PLAYERS,slot)==(HUNTER+4*slot if slot<4 and gate!=1 else 0),
                    "Hunter slot and mode")
    byte(m,SESSION+90,0)
    for slot in (0,1,2,3,0xFFFFFFFF):
        require(m.call(13734,OTHERS,slot)==(BUDDY+4*slot if slot in (0,1) else 0),"Companion slot")
    for control,value in product((0,1,2),(-1,0,1)):
        byte(m,HIT+5,control)
        m.put(HIT+0x54,f32(value))
        require(m.call(19935,HIT)==bool(control and value<=0),"Event activity")
    for flag,a,b,target in product((0,64,128,192,1<<22),(0,ACTOR),(0,ACTOR),(0,ACTOR,SOURCE)):
        put(m,HIT+48,flag)
        put(m,HIT+12,a)
        put(m,HIT+104,b)
        put(m,HIT+132,a)
        require(m.call(19938,HIT,target)==(not flag&64 and target in (a,b)),"Direct owner")
        require(m.call(19944,HIT,target)==(not flag&(1<<22) or bool(target and target==a)),"Target filter")
    for code,flags,mode,type_byte,special in product((0,8,9,10),(0,32,64,96),(0,1,2),(0,11),(0,1)):
        put(m,STATE+0x420,flags)
        byte(m,STATE+0x1C8,mode)
        byte(m,STATE+0x1CA,type_byte)
        byte(m,STATE+0x5EC,special)
        accept = bool(flags&32 and mode==0) if code==8 else bool(flags&64 and mode in (0,2))
        require(m.call(16522,ACTOR,code)==(not special and
                (code not in (8,9) or (accept and type_byte!=11))),"Target and category")
    m.reset()
    for indirect,direction,link,flags in product((False,True),("source","target"),(0,1,5,6),(0,64,128)):
        put(m,HIT+48,flags)
        byte(m,HIT+16,int(not indirect))
        byte(m,HIT+103,int(indirect))
        put(m,HIT+12,0 if indirect else SOURCE)
        put(m,HIT+104,SOURCE if indirect else 0)
        for p,who,target in ((STATE,"target",SOURCE),(PEER,"source",ACTOR)):
            byte(m,p+0x78E7,link if who==direction else 0)
            put(m,p+0x78E8,target)
        require(m.call(19937,HIT,ACTOR)==(link in (1,5) and not flags),"Linked owner")
    for yes,values in product((0,1),product((-1,0,1),repeat=3)):
        m.ex[m.row[24319]] = lambda *_:yes
        for k,v in zip((0x1B8,0x1BC,0x13C),values):
            m.put(BASE+k,f32(v))
        require(m.call(19870,HUNTER)==(values[0]>0 or values[1]>0 or (yes and values[2]>0)),
                "Hunter exclusions")
    m.ex[m.row[24319]] = lambda *_:0
    m.reset()


def single(x):
    return struct.unpack("<f",f32(x))[0]


def transforms(m):
    for k,tag in enumerate((1,2,2,0,3,0)):
        m.reset()
        m.put(OFFENSE+4,h16(k))
        m.put(DEFENSE+4,h16(k))
        m.build()
        require(m.get(GEOMETRY+0x2034,1)==bytes([tag]) and m.word(GEOMETRY+0x2834)==1 and
                m.get(GEOMETRY+36,1)==bytes([tag]) and m.word(GEOMETRY+0x2024)==bool(tag),
                "Event and body shape categories")
        m.put(OUT,bytes(36))
        require(m.call(21211,GEOMETRY,0,OFFENSE,OUT,stack=(0,))==tag,"Event descriptor")
    for mode,angle,scale,turn in product((0,1,2),(-16384,0,16384,32768,49152,65536),(0.5,1,2),range(6)):
        m.reset()
        put(m,ACTOR+0x38,turn)
        m.put(STATE+0x198,points(8,16,24))
        put(m,STATE+0x1AC,angle)
        m.put(STATE+0x1B8,f32(scale)+f32(1.25))
        m.put(LEFT,h16(255)+h16(0)+h16(mode)+h16(0)+f32(2)+f32(0)+
              points(0,1,1)+f32(0)+points(1,0,0)+f32(0)+u32(1)+f32(2))
        m.put(OUT,bytes(36))
        tag = m.call(21212,GEOMETRY,ACTOR,LEFT,OUT)
        s = 2.5*scale
        a = single(single(angle&0xFFFFFFFF)*single(math.tau))/65536
        expected = (8+s*math.sin(a),16+s,24+s*math.cos(a))
        if mode:
            expected += (0,8+s*math.cos(a),16,24-s*math.sin(a))
        require(tag==1+bool(mode) and m.get(OUT+32,4)==f32(2*s) and
                all(abs(x-y)<0.00002 for x,y in zip(expected,struct.unpack("<9f",m.get(OUT,36)))),
                "Monster transform at the no-joint selector")
    for angle in (0,1,2,256,8192,16384,32768,49152,65536,-16384,0xFFFFFFFF):
        raw = (angle&0xFFFFFFFF,1,(angle+16384)&0xFFFFFFFF)
        m.put(LEFT,struct.pack("<III",*raw))
        m.put(OUT,b"\xAA"*16)
        m.call(18622,LEFT,OUT)
        expected = tuple(single(single(k)*single(math.tau))/65536 for k in raw)
        require(m.get(OUT,12)==struct.pack("<3f",*expected) and m.get(OUT+12,4)==b"\xAA"*4,"Unsigned turn conversion")
        for i,operation in ((24703,math.sin),(24695,math.cos)):
            for value in (expected[0],angle*math.tau/65536,0.25,-0.25):
                v = single(value)
                m.uc.reg_write(m.a.UC_ARM_REG_S0,int.from_bytes(f32(v),"little"))
                m.call(i)
                actual = struct.unpack("<f",u32(m.uc.reg_read(m.a.UC_ARM_REG_S0)))[0]
                require(abs(actual-operation(v))<0.000001,"Trigonometric helper")
    m.reset()
    for pos in (0,1,63,64,65):
        m.reset()
        put(m,GEOMETRY+0x2834,pos)
        m.put(OUT,points(1,2,3)+bytes(4)+points(4,5,6)+bytes(4)+f32(7))
        before = m.get(GEOMETRY+0x2034,0x800)
        require(m.call(21198,GEOMETRY,2,OUT)==pos and m.word(GEOMETRY+0x2834)==pos+1,"Slot advance")
        if pos>=64:
            require(m.get(GEOMETRY+0x2034,0x800)==before,"Out-of-bank write")
        else:
            require(m.get(GEOMETRY+0x2034+32*pos,32)==u32(2)+f32(7)+points(1,2,3)+points(4,5,6),
                    "Cached event row")
    for blocked in (False,True):
        m.reset()
        put(m,HIT+12,SOURCE)
        byte(m,HIT+16,1)
        m.put(OFFENSE+8,h16(2))
        m.put(PEER+0x42C,h16(2 if blocked else 0))
        m.put(PEER+0x1B8,f32(1)*2)
        put(m,GEOMETRY+0x2834,2)
        require(m.call(19939,HIT)==1 and m.word(HIT+28)==2 and m.word(GEOMETRY+0x2834)==3
                and m.get(GEOMETRY+0x2074,1)==bytes([int(not blocked)]),"Excluded shape consumes a slot")
    for ok in (False,True):
        m.reset()
        put(m,HIT+128,OFFENSE if ok else 0)
        m.put(OFFENSE,h16(65535))
        put(m,HIT+28,42)
        require(m.call(19939,HIT)==0 and m.word(HIT+28)==(0 if ok else 42),"Absent event list")
    for x,y in product((0,P1),(0,P2)):
        m.reset()
        m.joints[16],m.joints[19] = x,y
        m.put(OUT,b"\x50"*36)
        m.call(21218,GEOMETRY,HUNTER,OUT)
        if x and y:
            require(m.get(OUT,12)==points(0,1,0) and m.get(OUT+16,12)==points(0,3,0)
                    and m.get(OUT+32,4)==f32(1),"Hunter shortened segment")
        else:
            require(m.get(OUT,36)==b"\x50"*36,"Absent joint")


def clearing(m):
    for code in (0,0xABCD,0x12345678,0xFFFFFFFF):
        m.reset()
        for p in (STATE,PEER):
            m.put(p+0x400,b"\xCD"*0x110)
        put(m,STATE+0x1AC,code)
        m.call(16295,ACTOR)
        require(m.get(STATE+0x4B0,20)==bytes(2)+h16(code&65535)+bytes(16)
                and m.get(STATE+0x482,42)==b"\xCD"*42 and m.get(STATE+0x418,2)==bytes(2)
                and m.get(STATE+0x424,2)==bytes(2) and m.get(STATE+0x505,3)==b"\xFF\xFF\0"
                and m.get(PEER+0x400,0x110)==b"\xCD"*0x110,"Ledger clear extent")
    for mask in range(8):
        m.reset()
        if mask&1:
            m.player()
        if mask&4:
            m.companion()
        if not mask&2:
            put(m,MONSTERS+24+31*4,0)
        for p,n in ((BASE+0x490,100),(PET+0x316,80),(STATE+0x4B4,16)):
            m.put(p,b"\xCC"*n)
        m.call(21216,GEOMETRY)
        for n,start,length in ((1,BASE+0x490,100),(4,PET+0x316,80)):
            require(m.get(start+2,42)==b"\xCC"*42 and
                    m.get(start+44,length-44)==bytes([0 if mask&n else 204])*(length-44)
                    and m.get(start,1)==bytes([0 if mask&n else 204]),"Retain ID window on clear")
        require(m.get(STATE+0x4B4,16)==bytes([0 if mask&2 else 204])*16,"Monster roster clear")
    for initial in (0,1,18,19,20,255):
        m.reset()
        p = STATE+0x482
        m.put(p,b"\xA1"*44)
        byte(m,p,initial)
        for k in range(22):
            index = m.get(p,1)[0]
            if index>=20:
                index = 0
            m.run("ring",m.row[21197]+0xB8,0,p,65536+k)
            require(m.get(p,1)[0]==(index+1)%20 and m.get(p+2+2*index,2)==h16(k)
                    and m.get(p+42,2)==b"\xA1"*2,"Identifier ring")


def mixed(m):
    m.reset()
    m.player()
    m.companion()
    m.build()
    require(m.word(GEOMETRY+0x2024)==4 and m.word(BASE+0x4F4)==0 and
            m.word(STATE+0x518)==1 and m.word(PET+0x4DC)==2 and
            [m.get(GEOMETRY+36+32*i,1)[0] for i in range(4)]==[2,1,1,1],"Mixed target list")
    def routes():
        m.dispatch()
        return sum(1<<k for k,i in enumerate((21193,21199,21201)) if m.row[i] in m.trace)
    for mask in range(8):
        byte(m,HIT+8,mask)
        require(routes()==mask,"Three independent target bits")
    for k,addr in enumerate((PLAYER+9,STATE+0x14C,COMPANION+39)):
        byte(m,addr,1)
        require(routes()==7-(1<<k),"Target key mismatch")
        byte(m,addr,0)
    for n,start in enumerate((BASE+0x494,STATE+0x484,PET+0x31A)):
        for slot,token in product(range(-1,21),(17,65535)):
            m.put(HIT+52,h16(token))
            m.put(start+2*slot,h16(token))
            forbid = token!=65535 and 0<=slot<20
            require(routes()==7-((1<<n) if forbid else 0),"Repeated contact filter")
            m.put(start+2*slot,h16(0))
    for index in (0,HUNTER,ACTOR,BUDDY,SOURCE):
        put(m,HIT+132,index)
        put(m,HIT+48,1<<22)
        require(routes()=={HUNTER:1,ACTOR:2,BUDDY:4}.get(index,0),"Pinned target")
    put(m,HIT+48,0)
    for src,k in product((HUNTER,ACTOR,BUDDY),(12,104)):
        put(m,HIT+k,src)
        require(routes()==7-{HUNTER:1,ACTOR:2,BUDDY:4}[src],"Source exclusion")
        put(m,HIT+48,64)
        require(routes()==7,"Owner exception")
        put(m,HIT+48,0)
        put(m,HIT+k,0)
    for family in range(256):
        byte(m,HIT+58,family)
        m.dispatch()
        # Inspect arrival at the target-specific geometry entry before its own rejection tests.
        expected = control_routes(family)
        require(tuple(m.row[i] in m.trace for i in (21215,21208,21210))==expected,
                f"Default admission by category {family}")
    for species,code in product((0,46,77,78,79,82,89,90),(14,53,64,66)):
        byte(m,STATE+0x1C0,species)
        byte(m,HIT+58,code)
        m.dispatch()
        accept = control_routes(code,species)[1]
        require((m.row[21208] in m.trace)==accept,"Species exceptions")
    byte(m,HIT+58,0)
    for species,flag in product((0,23,24,25,82,83,84,109,110,111,112),(0,2,8,10)):
        byte(m,STATE+0x1C0,species)
        byte(m,HIT+0x95,flag)
        m.dispatch()
        require((m.row[21208] in m.trace)==control_routes(0,species,flag)[1],"Species and event marker")
    byte(m,HIT+0x95,0)
    for code in (8,9):
        byte(m,HIT+58,code)
        m.put(DEFENSE+10,h16(1 if code==8 else 8))
        put(m,STATE+0x420,32 if code==8 else 64)
        for test in (0,1):
            byte(m,STATE+0x1D9,test)
            require(routes()==2*test,"Category override")
    for i,target,base,child in ((21215,HUNTER,BASE+0x4F4,21193),(21210,BUDDY,PET+0x4DC,21201)):
        for tag,x in product((0,1,2,3),(0,1,10)):
            m.reset()
            m.seed(shape(tag,x),shape(2 if i==21215 else 1,0))
            m.put(GEOMETRY+0x44,shape(1,0))
            put(m,base,0)
            m.call(i,GEOMETRY,HIT,target)
            require((m.row[child] in m.trace)==bool(tag and x<10),"Direct target geometry")
    for which in range(4):
        m.reset()
        sec = HIT+0x200
        m.put(sec,m.get(HIT,256))
        put(m,HIT+44,sec)
        byte(m,HIT+5,which&1)
        byte(m,sec+5,which>>1)
        put(m,HIT+28,37)
        put(m,sec+28,38)
        m.put(GEOMETRY+36+32*255,b"\x56"*32)
        m.put(GEOMETRY+0x2034+32*63,b"\x78"*32)
        m.build()
        require(m.word(GEOMETRY+0x2834)==which.bit_count() and
                m.word(HIT+28)==(0 if which&1 else 37) and
                m.word(sec+28)==(which&1 if which&2 else 38),"Event list cursor")
        for p,b in ((GEOMETRY+36+32*255,86),(GEOMETRY+0x2034+32*63,120)):
            require(m.get(p,32)==bytes(1)+bytes([b])*31,"Only the tag was cleared")
    m.reset()


def survey(images):
    rows = lookup(images)
    counts = []
    for reg in REGIONS:
        m = Roster(images[reg],reg,rows[reg])
        eligibility(m)
        transforms(m)
        clearing(m)
        mixed(m)
        require(m.summary.pop("ring")==132 and m.summary.pop("pairs")==496 and m.summary.pop(24717)==1,
                "Additional frame controls")
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2],"Roster coverage")
    return {i:(*(rows[r][i] for r in REGIONS),v) for i,v in sorted(counts[0].items())}
