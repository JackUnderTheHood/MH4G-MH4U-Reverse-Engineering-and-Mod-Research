"""Bounded Palico controls with synthetic equipment, choices and event records."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (1817,16749,16775,16778,16779,16796,16800,16826,16856,19940,19941)
ACT = ARENA+0x10000
CTX = ARENA+0x30000
WORK = ARENA+0x40000
EVENT = ARENA+0x50000
TABLE = ARENA+0x61000
VT = ARENA+0x70000
ARGS = ARENA+0x80000
ITEMS = ARENA+0x90000
LEVEL = ARENA+0xa0000


def lookup(images):
    rows = recover(images,{16796:(0,0x2c0),19941:(0,0x34)})
    for reg,r in rows.items():
        im = images[reg]
        r[16749] = tail(im,r[16796]+0x294)
        targets(im,r,((16796,0x44,19947),(16796,0x7c,16775),(16796,0x90,16856),
                      (16796,0x108,3637),(16796,0x154,3637),(16796,0x17c,16775),
                      (16796,0x1d0,19940),(16796,0x25c,16779),(16796,0x274,19942),
                      (19941,12,16779),(16749,80,16775),(16749,0x128,4270),(16749,0x178,16778),
                      (16778,0x34,4269),(16778,0x48,16775),(16778,0x6c,16800),
                      (16779,0x2c,4269),(16779,0x40,16826),(16779,0x54,16826),
                      (16779,0x6c,16826),(16779,0x84,16800),(16856,0x54,1817),(16856,0x70,1817)))
        def val(i,n):
            return load_word(im,r[i]+n)
        r["items"] = val(16778,0xa4)
        r["level"] = val(16796,0x2c0)
        require(r[19941]+52==r[19942] and val(16779,0xd8)==val(16749,0x1d0)==r["items"],
                "Fall-through writer and shared item service")
    return rows

def byte(m,addr,n):
    m.put(addr,bytes([n&255]))


def signed(n):
    return ((n+128)&255)-128


class Companion(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(items=ITEMS,level=LEVEL)
        self.put(ACT,u32(VT))
        self.put(VT+132,u32(r[4270]))
        self.put(ACT+0xe28,u32(CTX))
        self.put(ACT+0x3c78,u32(WORK))
        self.put(CTX+0x2dec,h16(21))
        self.put(CTX+0x2df0,h16(22))
        self.put(CTX+0x2df4,h16(23))
        self.put(TABLE,u32(41)+u32(43))
        byte(self,ARGS+25,1)

    def configure(self,state,codes,seed,options=0):
        self.put(WORK+0x2f2,bytes(codes)+bytes(11-len(codes)))
        self.put(WORK+0x368,u32(options))
        byte(self,WORK+0x4f6,state)
        self.put(WORK+0x4f8,h16(seed))
        byte(self,WORK+0x50e,0)

    def item(self,n,answer):
        def respond(cpu,a,b,c,d):
            require((a,b,c,d,cpu.stack())==(ITEMS,n,23,22,21),"Lookup inputs")
            return answer&0xffffffff
        return {self.r[4269]:respond}

    def base(self):
        self.put(EVENT,bytes(160))
        self.put(EVENT+0x40,u32(256)+u32(9)+h16(42))
        return ((EVENT,160),)

def gates(m):
    for i in range(13):
        m.configure(0,[],0)
        byte(m,WORK+0x2f1+i,83)
        require(m.call(16775,ACT,83)==int(1<=i<=11)
                and m.call(16826,ACT,83)==int(4<=i<=7),"Eleven bytes and four-byte subset")
    for group,action in product((0,1,2,3),(4,31,32,33,34,287)):
        byte(m,CTX+0x2dbc,group)
        m.put(CTX+0x2dbe,h16(action))
        for expected in (31,32,33):
            require(m.call(1817,ACT,2,expected)==int(group==2 and action==expected),"Two action identifiers")
        for state,alt in product((0,65,86,122,123,124,125,126),(0,1,2)):
            byte(m,WORK+0x4f6,state)
            byte(m,WORK+0x50e,alt)
            require(m.call(16856,ACT,1)==int(state in (65,86,123,124,125) or alt==1)
                    and m.call(16856,ACT,0)==int(state==65 or group==2 and action in (31,32,33)),
                    "Different state filters")
    for v,mask in product((0,1,3,65536,0x80000000),(0,1,2,4,65537,0x80000000)):
        m.put(WORK+0x368,u32(v))
        require(m.call(16800,ACT,mask)==int(bool(mask&v)),"Any selected flag")


def affinity(m):
    for state,skill,mask,base in product((0,96,97,98,99,100),range(8),(0,1,2,3),(-135,-10,0,126)):
        codes = [v if skill>>j&1 else 0 for j,v in enumerate((47,75,81))]
        m.configure(state,[0,0,0]+codes,17,(mask&1)<<20|(mask>>1)<<26)
        answer = m.call(16779,ACT,stubs=m.item(10,base))
        add = (1 if skill&1 else 0)+(1 if skill&2 else 0)-(1 if skill&4 else 0)
        total = signed(base+10*add+(0,15,0,20)[mask])
        require(answer==((100 if 97<=state<=99 else total)&0xffffffff),"Signed affinity and final override")
    for v,seed in product((-15,0,15,125),(0,3,12345,65535)):
        m.configure(0,[],seed)
        m.call(19941,ACT,EVENT,stubs=m.item(10,v),allow=m.base())
        require(m.r[19942] in m.trace and m.get(EVENT+136,4)==h16(v&65535)+h16(seed)
                and m.word(EVENT+48)==0x20000,"Fall through to a common writer")

def auxiliary(m):
    r = m.r
    for base,boost,mask in product((-1,0,10,35),(0,1),(0,1,2,3)):
        m.configure(0,[94]*boost,0,(mask&1)<<13|(mask>>1)<<28)
        m.call(16778,ACT,stubs=m.item(9,base))
        factor = (1,1.08,1,1.1)[mask]
        extra = 10 if boost and base>0 else 0
        require(m.bits()==f32((base+extra)*struct.unpack("<f",f32(factor))[0]),"Positive-only input boost")
    groups = ([],[32],[33],[34],[31],[31,33,32,34],[34,33,31])
    for ids,seed,opt,kind in product(groups,(1,3,4,6),range(4),range(7)):
        allow = m.base()
        m.configure(0,ids,seed,((opt&1)<<21)|((opt>>1)<<27))
        m.call(16749,ACT,EVENT,stubs={**m.item(9,27),r[4270]:const(kind)},allow=allow)
        flag,amount = 0,0
        for key,bit,v in ((32,4,25),(33,2,28),(34,1,25),(31,131072,13)):
            if seed%3==0 and key in ids:
                flag,amount = bit,int(v*(1,1.1,1,1.15)[opt])
                break
        else:
            flag = (0,16,32,64,128,512,0)[kind]
            amount = 27 if flag else 0
        require(m.get(EVENT+64,10)==u32(256|flag)+u32(9)+h16(amount),
                "Divisibility and priority before a fallback lookup")
    for args in ((0,0,0,0),(1,2,3,4),(17,0,0,12)):
        allow = m.base()
        m.put(EVENT+48,u32(32))
        m.call(19940,EVENT,*args[:3],stack=args[3:],allow=allow)
        require(m.word(EVENT+48)==288 and m.get(EVENT+108,16)==struct.pack("<IIII",*args),
                "Auxiliary flag and four words")

def event(m):
    r = m.r
    def initial(cpu,a,b,c,d):
        require((a,b,c,d,cpu.stack(),cpu.stack(1),cpu.stack(2))==(EVENT,3,ACT,ARGS,43,71,4),
                "Common initialization handoff")
        return 0
    def submit(flags,x,y,rnd):
        allow = m.base()
        hooks = {r[19947]:initial,r[3637]:const(rnd),r[4270]:const(0x302),**m.item(10,8)}
        m.call(16796,ACT,EVENT,ARGS,0,stack=(TABLE,flags,x,y,71),stubs=hooks,allow=allow)
        require(m.get(EVENT+103,5)==bytes([3])+u32(ACT) and m.get(EVENT+108,16)==u32(0x302)+bytes(12),
                "Direct actor, owner tag and virtual result")
        boost = 32768 if flags&16 else 32 if flags&1 else 0
        require(m.word(EVENT+48)==(0x708|boost|0x20000*x),"Parent and event flags")
    choices = {2:{5,6,8,9,10,22,23},3:{0,1,26}}
    for category,sub,roll in product((1,2,3),range(28),(0,49,50,99,100,149,150)):
        m.configure(0,[83,88],9)
        byte(m,WORK+0x2fd,8)
        byte(m,CTX+0x2dbc,category)
        m.put(CTX+0x2dbe,h16(sub))
        submit(0,0,0,roll)
        use = sub in choices.get(category,set())
        require(len(m.events_of(3637))==int(use) and
                m.get(EVENT+58,1)==bytes([34 if use and roll%100<50 else 0]) and
                m.get(EVENT+81,1)==bytes([10]),"Selector, remainder and independent byte")
    for rank,skill,block,flags,x,y in product((7,8),(0,1),(0,65),(0,1,16,17),(0,1),(0,1)):
        m.configure(block,[32]+[83]*skill,9)
        byte(m,WORK+0x2fd,rank)
        byte(m,CTX+0x2dbc,3)
        m.put(CTX+0x2dbe,h16(1))
        submit(flags,x,y,0)
        require(m.get(EVENT+58,1)==bytes([34 if rank==8 and skill and not block else 0])
                and m.get(EVENT+81,1)==bytes(1) and m.get(EVENT+136,4)==(h16(8)+h16(9) if x else bytes(4))
                and m.get(EVENT+64,10)==(u32(260)+u32(9)+h16(25) if y else bytes(10)),
                "Independent qualification, affinity and additional result")


def survey(images):
    return measure(images,lookup,STARTS,Companion,(gates,affinity,auxiliary,event))
