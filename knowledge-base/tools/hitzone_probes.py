"""Replay the active body row lookup, weighted melee channels and component adjustments."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from bounded_cpu import Batch
from entry_checks import recover,targets
from geometry_probes import GEOMETRY,HIT,ACTOR,STATE,DEFENSE,OUT,f32,points
from roster_probes import HUNTER,PLAYER,BASE,PEER,SOURCE,byte,put,single
from native_index import require
from replay_native import ARENA,h16,u32
from stock_flow import REGIONS

ZONE = ARENA+0x40000
DEFS = ARENA+0x43000
EXTRA = ARENA+0x44000
PARAM = ARENA+0x45000
SUB = ARENA+0x46000
PAIR = ARENA+0x47000
QUEST = ARENA+0x49000
INFO = ARENA+0x59000
MODES = (0,16,32,64,512,128)


def lookup(images):
    rows = recover(images,{21199:(0,0x1C0),21206:(0,0x15C),21214:(0,0xB8),15955:(0,0xAC),
                           19942:(0,0x18),19934:(0,84),15981:(0,0xF4),24318:(0,0x60)})
    for reg,row in rows.items():
        targets(images[reg],row,((21199,0x1F8,19943),(21199,0x244,15975),(21199,0x2B8,16209),
              (21199,0x2D0,16184),(21199,0x3C8,21206),(21199,0x674,21206),(21199,0x6C4,21206),
              (21199,0xC30,21206),(21199,0xC80,15997),(21199,0xCB8,19716),(21199,0xDCC,16428),
              (21199,0x138C,21214),(21199,0x13D8,21214),(21199,0x1420,21214),
              (21199,0x1468,21214),(21199,0x14B0,21214),(21199,0x1654,19635),
              (21199,0x1730,24318),(21199,0x2214,15955),
              (21206,0x34,15997),(21206,0x88,19716),(21206,0xA0,19716),
              (21206,0xC4,16209),(21206,0xDC,16184),(21206,0xF0,16428),
              (19716,0x14,24318),(19716,0x28,24318),(19635,0x44,24318),
              (19635,0x60,24318),(19635,0x84,24318),
              (21199,0x558,19934),(15981,0x90,16221),(15981,0xA4,16221),
              (15981,0x150,16221),(15981,0x16C,16221),(15981,0x1D8,16450),
              (15955,0x28,16038),(15955,0x58,16131),(15955,0x84,16131),
              (16038,0x30,16530),(16038,0x54,16184),(16038,0x80,13743),
              (16131,8,16221),(16428,4,16221),(16221,0x24,13480)))
    return rows


def narrow(n):
    return ((n+32768)&65535)-32768


def half(m,p,n):
    m.put(p,h16(n&65535))


def adjust(value,component,mode):
    extra = 5 if mode==6 else 20 if 1<=mode<=5 and component==MODES[mode] else 0
    return (value+extra)&255 if value else 0


class Hit(Batch):
    def __init__(self,image,reg,row):
        super().__init__(image,reg)
        self.image = image
        self.reg = reg
        self.row = row
        for i,off,value in ((13480,20,DEFS),(16221,76,DEFS+0x800),(16038,248,QUEST)):
            self.bind(self.literal(i,off),value)
        self.put(DEFS,u32(DEFS+0x500)*256)
        put(self,DEFS+0x500,EXTRA)
        put(self,EXTRA+180,PARAM)
        put(self,HUNTER+0xE30,PLAYER)
        put(self,HUNTER+0xA29C,BASE)
        put(self,ACTOR+0xE28,STATE)
        put(self,SOURCE+0xE28,PEER)
        self.hat = 0xD480 if reg=="jpn" else 0xDC88
        self.reset()

    def reset(self):
        for p,size in ((HIT,256),(STATE,0x8000),(PLAYER,0x500),(BASE,0xB00),
                       (PARAM,0x100),(ZONE,0x200),(DEFENSE,128),(GEOMETRY,0x2850)):
            self.put(p,bytes(size))
        self.put(STATE+0x400,f32(1))
        self.put(PLAYER+0x380,f32(1))
        self.put(PEER+0x3FC,f32(1))
        put(self,STATE+0x460,ZONE)
        put(self,PARAM+0x70,SUB)
        put(self,SUB+16,0)
        put(self,QUEST+self.hat,0)

    def literal(self,i,off):
        return load_word(self.image,self.row[i]+off)

    def call(self,i,*args,stack=(),stubs=None):
        return self.run(i,self.row[i],*args,stack=stack,stubs=stubs)

    def setv(self,i,x):
        self.uc.reg_write(getattr(self.a,"UC_ARM_REG_S"+str(i)),int.from_bytes(f32(x),"little"))

    def getv(self,i):
        return struct.unpack("<f",u32(self.uc.reg_read(getattr(self.a,"UC_ARM_REG_S"+str(i)))))[0]

    def tier(self,value):
        put(self,QUEST+self.hat,INFO)
        put(self,INFO+100,INFO+256)
        byte(self,INFO+256+139,value&255)

def channel(m):
    m.reset()
    for i in range(8):
        put(m,STATE+0x460+4*i,ZONE+16*i)
    for i in range(9):
        require(m.call(15975,ACTOR,i)==(ZONE+16*i if i<8 else 0),"Current row pointer")
    for value in (-256,-1,0,1,255,511):
        for flag in (0,1,0x20000,0x402):
            put(m,HIT+0x30,flag)
            seed = value*285
            m.call(19942,HIT,value&0xFFFFFFFF,seed&0xFFFFFFFF)
            require(m.word(HIT+0x30)==flag|0x20000 and
                    m.get(HIT+0x88,4)==h16(value&65535)+h16(seed&65535),"Affinity inputs")
    for key,flag in product(range(9),(0,32)):
        byte(m,HIT+16,key)
        put(m,HIT+12,SOURCE if key==1 else HUNTER)
        put(m,HIT+48,flag)
        m.put(PEER+0x3FC,f32(1.75))
        m.put(PLAYER+0x380,f32(1.25))
        m.call(19943,HIT)
        expected = 1.75 if key==1 else 1.25 if key==0 and flag else 1
        require(m.getv(0)==expected,"Source multiplier")
    for stage in (-1,0,0.001,1):
        m.put(STATE+0x7ABC,f32(stage))
        require(m.call(15997,ACTOR)==int(stage>0),"Active penalty")
    for i in range(256):
        byte(m,STATE+0x53A,i)
        require(m.call(16209,ACTOR)==(i if i<128 else i+0xFFFFFF00),"Signed status byte")
    for v in (-25,0,20):
        put(m,SUB+16,v)
        for ptr in (0,SUB):
            put(m,PARAM+112,ptr)
            require(m.call(16428,ACTOR)==(v&0xFFFFFFFF if ptr else 0),"Tuning adjustment")
    m.reset()
    for value,key in product((0,42,44,44.999,45,45.001,46,250),(0,1,10,44,45)):
        half(m,PLAYER+0x2FC+38,key)
        m.setv(0,value)
        m.call(19716,HUNTER)
        expect = single(single(value)+(5 if single(value)>=45 and key in (44,10) else 0))
        require(m.getv(0)==expect,"Hunter modifier at 45")
    for gate,active,key,slot in product((0,1),(0,1),((0,), (79,), (80,), (81,), (82,), (83,), (82,81,80)),(0,1)):
        byte(m,BASE+0xA1F,active)
        byte(m,BASE+0xA20,slot)
        put(m,BASE+0x1F8,gate<<27)
        m.put(PLAYER+0x2FC,b"".join(h16(k) for k in key).ljust(40,b"\0"))
        expect = struct.unpack("<b",m.get(m.literal(19635,156)+slot,1))[0]
        expect += next((n for k,n in ((80,5),(81,10),(82,15)) if k in key),0)
        require(m.call(19635,HUNTER)==(expect&0xFFFFFFFF if active and not gate else 0),
                "Conditional affinity adjustment")
    m.reset()
    for value,mode,low,high in product((0,1,20,44,45,235,236,250,251,255),range(8),
                                        (*MODES,48,1024),(0,1)):
        byte(m,STATE+0x7ACC,mode)
        actual = m.call(21214,GEOMETRY,ACTOR,value,17,stack=(low,high))
        require(actual==adjust(value,low+(high<<32),mode),"Element adjustment and byte wrap")


def select(a,b,cut,impact,decrease,hunter,change):
    def score(weight,raw,leading):
        current = max(0,raw-decrease)
        if hunter and leading and current>=45:
            current += 5
        current = max(0,current+change)
        return single(single(weight*single(0.01))*single(current*single(0.01)))
    left = score(a,cut,a>b)
    right = score(b,impact,a<=b)
    return max(left,right),int(left<right)


def melee(m):
    m.reset()
    controls = ((0,0,0,0,0),(0,1,0,0,0),(0,0,0,1,0),(0,0,256,0,18),(0,0,256,1,-18),
                (0,1,256,32,7),(1,0,256,1,15),(1,1,0,0,0),(1,1,256,32,-18))
    for (a,b),(cut,impact),(decrease,hunter,mask,gate,delta) in product(
            ((100,0),(0,100),(70,30),(30,70),(50,50),(100,100),(0,0)),
            ((0,0),(14,15),(15,16),(45,44),(44,45),(45,45),(45,46),(59,60),(75,35),(100,255)),
            controls):
        m.put(ZONE,bytes((cut,impact)))
        m.put(OUT,b"\xCC"*4)
        m.setv(0,a)
        m.setv(1,b)
        m.put(STATE+0x7ABC,f32(decrease))
        put(m,STATE+0x7904,mask)
        byte(m,STATE+0x53A,int(gate==1))
        byte(m,STATE+0x7E80,gate&32)
        put(m,SUB+16,delta)
        half(m,PLAYER+0x2FC,10)
        m.call(21206,GEOMETRY,ACTOR,ZONE,OUT,stack=(HUNTER if hunter else 0,))
        value,which = select(a,b,cut,impact,decrease*15,hunter,delta if mask and gate else 0)
        require(m.get(OUT,4)==bytes([which,204,204,204]) and m.getv(0)==value,
                "Weighted physical channel and output column")
    m.reset()

def factors(m):
    m.reset()
    for a,b in product((-101,-100,-99,-1,0,1),repeat=2):
        m.put(HIT+92,f32(a)+f32(b))
        expected = 0 if a<=-100 else 1 if a>0 else 2 if b>0 or b<=-100 else 3
        require(m.call(19934,HIT)==expected,"Event sharpness class")
    for i in range(256):
        byte(m,STATE+0x1C0,i)
        m.call(16450,ACTOR)
        require(m.getv(0)==single(1.1 if 112<=i<=115 or 119<=i<=122 else 1),"Species factor")
        if 112<=i<=122:
            k = i-112 if i<=115 else 8 if i<119 else i-115
            require(m.literal(16450,24+4*(i-112))==m.row[16450]+68+12*k,"Species dispatch")
    m.reset()
    table = PAIR+0x100
    m.bind(m.literal(15981,0x1F8),table)
    m.put(STATE+0x408,f32(2))
    for i in range(3):
        m.put(table+32*i+4,f32((i+1)*0.5)+f32((i+2)*0.25))
    for off,p in ((40,PAIR+2560),(120,PAIR+2816)):
        put(m,PARAM+off,p)
        m.put(p+4,f32(2)+f32(1.5)+f32(0.75))
    m.put(SUB+28,f32(7))
    m.put(SUB+36,f32(6))
    m.put(STATE+0x7908,f32(9))
    for outgoing,incoming,mode,group,gate in product(range(3),range(3),range(4),(0,2,4,7),(0,1,2,3)):
        byte(m,STATE+0x415,outgoing)
        byte(m,STATE+0x416,incoming)
        byte(m,STATE+0x530,mode)
        byte(m,STATE+0x1CA,group)
        put(m,STATE+0x7904,8*int(gate!=0))
        byte(m,STATE+0x53A,int(gate==1))
        byte(m,STATE+0x7E80,32*int(gate==2))
        byte(m,STATE+0x1C0,112)
        m.call(15981,ACTOR)
        tune = mode in (1,2)
        send = (outgoing+1)*(1.5 if tune else 1)
        recv = (incoming+2)*0.25*(0.75 if tune else 1)
        third = 2 if tune else 1
        if gate in (1,2):
            third = min(third*9,{2:6,4:6,7:7}.get(group,10))
        if gate==2:
            send *= single(1.1)
        require(m.get(STATE+0x3FC,12)==points(send,recv,third),"Separate attack, received and third products")
    m.reset()


def ledger(m):
    m.reset()
    for x,y,select in product((-1,0,126,127),repeat=3):
        put(m,PARAM+8,PAIR)
        m.put(PAIR,bytes([x&255,y&255]))
        result = m.call(16131,ACTOR,select&0xFFFFFFFF)
        require(result==(0 if x==select else 1 if y==select else 0xFFFFFFFF),"Signed partition filter")
    put(m,PARAM+8,0)
    require(m.call(16131,ACTOR,0)==0xFFFFFFFF,"Absent pair")
    for slot,which,mode in product(range(8),((126,127),(127,126),(0,127),(0,0)),(0,1,2)):
        m.reset()
        put(m,PARAM+8,PAIR)
        m.put(PAIR,bytes(which))
        m.put(STATE+0x400,f32(0.7))
        start = STATE+0x4B4
        m.put(start,bytes(48))
        half(m,start+2*slot,32760)
        m.call(15955,ACTOR,slot,16,mode)
        expected = bytearray(48)
        gain = 10000 if mode==2 else 11
        expected[2*slot:2*slot+2] = h16(32760+gain)
        for i,v in enumerate(which):
            if v in (126,127):
                p = 16*(1+i)+2*slot
                expected[p:p+2] = h16(gain)
        require(m.get(start,48)==expected,"Primary and two optional ledgers")
    m.reset()
    for x,level,mode,action,key,tier in product((-1,0,1,17,100),(0.01,0.7,1),range(3),(0,1),
                                               (0,66,67,68,69),(-1,1)):
        m.put(STATE+0x400,f32(level))
        byte(m,STATE+0x554,action)
        byte(m,STATE+0x4B0,key)
        byte(m,STATE+0x7E80,4)
        m.tier(tier)
        put(m,STATE+0x500,0)
        for mask in (1,1,2):
            first = not m.word(STATE+0x500)&mask and action
            factor = ((3,2,1)[mode] if first else (1.05 if tier>0 else 1.1)) if key not in (67,68) else 1
            expect = max(1,narrow(int(single(x*single(single(level)*single(factor)))))) if x>0 else x
            value = m.call(16038,ACTOR,x&0xFFFFFFFF,mode,mask)
            require(value==(expect&0xFFFFFFFF) and
                    m.word(STATE+0x500)==((mask|1) if action and x>0 else 0),"First use and subsequent masks")
    m.reset()
    for value in (0,1,16383,16384,32767):
        m.put(STATE+0x400,f32(2))
        m.call(15955,ACTOR,0,value,0)
        expected = max(narrow(value*2),1) if value else 0
        require(m.get(STATE+0x4B4,2)==h16(expected),"Signed narrowing before minimum")
        half(m,STATE+0x4B4,0)
    m.reset()

def survey(images):
    rows = lookup(images)
    counts = []
    for reg in REGIONS:
        m = Hit(images[reg],reg,rows[reg])
        channel(m)
        melee(m)
        factors(m)
        ledger(m)
        require(m.summary.pop(16038)==2700 and m.summary.pop(15955)==101,"Established ledger coverage")
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and len(counts[0])==14,"Hitzone entry coverage")
    return {i:(*(rows[r][i] for r in REGIONS),v) for i,v in sorted(counts[0].items())}
