"""Stock input, action flags, Wystone and menu controls in bounded synthetic ARM11 calls."""

from __future__ import annotations
from itertools import product
import math
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, STACK, u32, h16
from stock_flow import REGIONS

PLAYER = ARENA+0x1000
WORK = ARENA+0x10000
DATA = ARENA+0x14000
ZONE = ARENA+0x18000
CAM = ARENA+0x20000
TEST = ARENA+0x30000
MASK = 0xffffffff
CHECK = (1496,10198,10206,11200,11204,11206,18641,19330,19365,19399,19453,19487,
         19505,19532,19576,19620,19632,19653,19799,22947,24321,24357)


def lookup(images):
    spans = {1496:40,10198:0x3c,10206:0x12c,11200:0x40,11204:0x3c,11206:0x38,
             18641:0x50,19330:0x54,19365:0x50,19399:40,19453:0x100,19487:24,
             19505:24,19532:0xac,19576:24,19620:60,19632:72,19653:56,19799:84,
             22947:0x6c,24321:36,24357:0x84}
    found = recover(images,{i:(0,n) for i,n in spans.items()})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((10206,0x90,10198),(10206,0xf8,10198),(11200,0x2c,20163),
                      (11204,0x28,20163),(11206,0x28,20163),(19532,0x4c,19365),(19653,8,19365),
                      (19453,0x14,24319),(19453,0x21c,24357),(22947,8,24319),(22947,0x54,24321)))
        targets(im,r,[(19453,o,24318) for o in (0x2c4,0x2e4,0x3d4,0x3ec)])
        for index,off,dst in ((19365,0x50,10206),(19330,0x94,11206),(19330,0xa4,11204),
                              (19330,0xb4,11204),(19330,0xc8,11204),(19330,0xdc,11200),(22947,0x6c,19505)):
            require(tail(im,r[index]+off)==r[dst],"Wrong control delegate")
        r["camera"] = load_word(im,r[19365]+0x58)
        r["zone"] = load_word(im,r[19330]+0xe0)
        require(r["zone"]==load_word(im,r[24319]+0x60),"Local-owner roots disagree")
        for i,off in enumerate((0x88,0x98,0xa8,0xb8,0xcc)):
            require(load_word(im,r[19330]+0x54+4*i)==r[19330]+off,"Message dispatch")
    return found


def real(x):
    return struct.pack("<f",x)


class Controls(Batch):
    def __init__(self,image,reg,r):
        super().__init__(image,reg)
        self.r = r
        self.put(PLAYER+0xe30,u32(DATA))
        self.put(PLAYER+0xa29c,u32(WORK))
        self.bind(r["camera"],CAM)
        self.bind(r["zone"],ZONE)
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.write_site)

    def write_site(self,uc,access,loc,size,value,user):
        if not STACK-0x2000<=loc<STACK+0x100:
            self.writes.append((loc,size))

    def call(self,i,*args,writes=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        require(all((addr,size) in writes for addr,size in self.writes),f"Unexpected write in {i}")
        return result

    def set_vector(self,x,y):
        self.uc.reg_write(self.a.UC_ARM_REG_S0,int.from_bytes(real(x),"little"))
        self.uc.reg_write(self.a.UC_ARM_REG_S1,int.from_bytes(real(y),"little"))


def directions(m):
    for i in range(65):
        m.set_vector(i/64,0)
        m.call(10198)
        result = m.uc.reg_read(m.a.UC_ARM_REG_S0)
        v = struct.unpack("<f",u32(result))[0]
        require(abs(v-math.atan(i/64)*128/math.pi)<0.005,"Arctangent segment")
    pairs = {(0,0)}
    for step in range(65):
        for a,b in ((64,step),(step,64)):
            for dx,dy in product((-1,1),repeat=2):
                pairs.add((dx*a,dy*b))
    for x,y in sorted(pairs):
        m.set_vector(x,y)
        got = m.call(10206)
        goal = math.atan2(x,y)*32768/math.pi
        require(abs((got-goal+32768)%65536-32768)<=2,"Quantized heading")
    m.put(CAM+0x1c,u32(CAM+0x100))
    for mask,mode in product((0,0x4000),range(3)):
        m.put(WORK+0xf0,u32(mask))
        m.put(WORK+0x150,[mode])
        m.put(WORK+0x14c,u32(0x2468))
        for x,y,angle in ((0,2,0),(4,0,0x4000),(0,-8,0x8000),(-3,0,0xc000),(0,0,0)):
            m.put(CAM+0x140,real(3)+real(5)+real(8))
            m.put(CAM+0x160,real(3+x)+real(1)+real(8+y))
            want = 0x2468 if mask and mode==1 else angle
            require(m.call(19365,PLAYER)==want,"Heading override")
            for val in (0,0x3fff,0x4000,0xffff):
                m.put(DATA+0x3c0,h16(val))
                m.call(19653,PLAYER,writes={(WORK+0xb0,4)})
                require(m.word(WORK+0xb0)==(val+want-0x4000)&65535,"Heading storage")
    m.put(CAM+0x1c,u32(0))
    m.put(WORK+0xf0,u32(0))
    require(m.call(19365,PLAYER)==0,"Null camera")


def sectors(m):
    # Each tested angle includes its wraparound neighbors. The second stick uses its own strength.
    for arm,lo,hi in ((0,0xa38e,0xdc72),(1,0xff00,0x0100),(0,0,0),(1,0,0xffff)):
        for strength,angle in product((0,49,50,51,65535),sorted({d&65535 for a in
                                           (0,lo,hi,0x4000,0xc000) for d in (a-1,a,a+1)})):
            m.put(DATA+0x3c0,u32(MASK)+u32(0))
            m.put(DATA+0x3c0+2*arm,h16(angle))
            m.put(DATA+0x3c4+2*arm,h16(strength))
            for value,orientation,override,extra in ((0,0,0,0),(0x2200,1,0x4000,0),(0xc000,1,0,0),
                                                     (0x1200,0,0,1),(0x8000,1,0x4000,1)):
                m.put(WORK+0xb0,u32(value))
                m.put(WORK+0xf0,u32(override))
                m.put(WORK+0x14c,u32(0x3400))
                m.put(WORK+0x150,[1])
                m.put(DATA+0x451,[orientation])
                rot = value-(0x3400 if override else 0) if (orientation and not override) or extra else 0
                for key,shift in ((19532,rot),(19632,0)):
                    inside = ((angle-shift-lo)&65535)<=((hi-lo)&65535)
                    out = m.call(key,PLAYER,arm,lo,hi,stack=(extra,))
                    require(out==int(strength>=50 and inside),"Stick strength or direction")
                    require((m.r[19365] in m.trace)==(key==19532 and (orientation and not override or bool(extra))),
                            "Wrong orientation path")


def flags(m):
    m.put(ZONE+0x2b,[0])
    m.put(ZONE+0x2f,[0])
    m.put(DATA+0x33,[0])
    for value,mask in product((0,1,2,0x35,0x80,255),(0,2,4,0x80,0x100,MASK)):
        m.put(WORK+0x489,[value])
        require(m.call(19576,PLAYER,mask)==int(bool(value&mask)),"Pending test")
        m.call(19505,PLAYER,mask,writes={(WORK+0x489,1)})
        require(m.get(WORK+0x489,1)[0]==(value|mask)&255,"Pending set")
        m.put(WORK+0x489,[value])
        m.call(19487,PLAYER,mask,writes={(WORK+0x489,1)})
        require(m.get(WORK+0x489,1)[0]==value&~mask,"Pending clear")
    for low,high,mask in product((0,MASK,0x102),(0,MASK,0x201),(0,0x10,0xff,0x80000000,0x80000010,MASK)):
        m.put(WORK+0xf0,u32(low)+u32(high))
        addr = WORK+0xf0+(4 if mask>>31 else 0)
        bits = mask&0x7fffffff
        require(m.call(24321,PLAYER,mask)==(high if mask>>31 else low)&bits,"State read")
        m.call(19399,PLAYER,mask,writes={(addr,4)})
        pair = (low,high&~bits) if mask>>31 else (low&~bits,high)
        require(m.get(WORK+0xf0,8)==struct.pack("<II",*pair),"State clear")
    m.put(PLAYER,u32(TEST))
    stub = m.r[1496]
    m.put(TEST+0x84,u32(stub))
    for local,amount,code,action,old in product((0,1),(-1,0,1,32767),(0x56a,0x56b,0x592,0x593),
                                               (0,0x10,0x20),(0,0x22,0x81)):
        m.put(DATA+0x33,[1-local])
        m.put(DATA+0x36e,h16(amount&65535))
        m.put(WORK+0xf0,u32(action))
        m.put(WORK+0x489,[old])
        m.call(22947,PLAYER,writes={(WORK+0x489,1)},stubs={stub:lambda *_:code})
        active = bool(local and amount>0 and code in (0x56b,0x592) and action&0x10)
        require(len(m.events)==local and (m.r[19505] in m.trace)==active and
                m.get(WORK+0x489,1)[0]==(old|2 if active else old),"Trigger path")
    m.put(PLAYER,u32(0))


def messages(m):
    def response(cpu,_,kind,code,value):
        sp = cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP)
        require(cpu.get(sp,12)==bytes(12),"Message stack")
        return success
    r = m.r
    for mode,slot,who,actor,kind,success in product((0,2),(0,1,255),(0,1,255),(0,3),range(7),(0,27)):
        m.put(ZONE+0x2b,[mode])
        m.put(ZONE+0x2f,[slot])
        m.put(DATA+0x30,[actor])
        m.put(DATA+0x33,[who])
        got = m.call(19330,PLAYER,kind,0x121234,0x5b,stubs={r[20163]:response})
        local = (actor!=3 and who==0) if mode==2 else (who==slot and slot!=255)
        valid = kind<5 and (local or kind==3)
        if valid:
            k = (0,1,1,1,2)[kind]
            val = (0,0,0x5b,who,0x5b)[kind]
            require(r[(11206,11204,11200)[k]] in m.trace and
                    m.events==[(r[20163],0,k,0x1234,val)] and got==int(bool(success or not k)),"Message route")
        else:
            require(not m.events,"Rejected notification")
    for i,kind in ((11206,0),(11204,1),(11200,2)):
        for success in (0,3,MASK):
            out = m.call(i,7,9,0,stubs={r[20163]:response})
            require(m.events==[(r[20163],0,kind,7,9)] and out==int(kind==0 or bool(success)),"Delegate result")


def duration(m):
    # Isolate the two active bits from the type check and the rest of the packed status.
    m.put(WORK,bytes(0xc00))
    m.put(DATA,bytes(0x500))
    m.put(ZONE,bytes(0x80))
    r = m.r
    for cls,code,amount in product((5,6,7),range(0x80),(-1,0,1)):
        m.put(DATA+0x371,[cls])
        m.put(DATA+0x372,h16(code))
        m.put(WORK+0x224,h16(amount&65535))
        wanted = amount>0 or cls==6 and code in (39,40,42,43,44,45,46,47,63)
        require(m.call(24357,PLAYER)==wanted,"Conditional status bit")
    m.put(DATA+0x371,[0])
    for seed,x,y,aux in product((0,MASK),(-1,0,0.5,3900,18000),(-1,0,0.5,3900,18000),(-1,0,1)):
        m.put(WORK+0x224,h16(aux&65535))
        m.put(WORK+0x1f4,u32(MASK)+u32(seed))
        m.put(WORK+0x2c8,real(x)+real(y))
        wanted = seed&~0x0fb00c00 | int(x>0)<<20 | int(y>0)<<21
        m.call(19453,PLAYER,writes={(WORK+0x1f4,4),(WORK+0x1f8,4),(WORK+0x299,1)})
        require(r[24319] in m.trace and r[24357] in m.trace and m.trace.count(r[24318])==4 and
                m.word(WORK+0x1f4)==(128 if aux>0 else 0) and m.word(WORK+0x1f8)==wanted,"Rebuilt flags")
        for a,b in product((3,4,5,6),repeat=2):
            m.put(WORK+0x2c0,h16(a)+h16(b))
            expected = x>0 and a in (4,5) or y>0 and b in (4,5)
            require(m.call(19799,PLAYER)==expected,"Active types")
    m.put(DATA+0x33,[1])
    m.call(19453,PLAYER)
    require(r[24357] not in m.trace,"Foreign flag publication")


def inventory(m):
    m.put(DATA,bytes(0x600))
    require(m.call(19620,0,255)==0,"Ammo sentinel")
    for slot,kind,total in product((0,1,4,7),(0,86,87,88),(-32768,-1,0,1,27,32767)):
        m.put(DATA+0x236+4*slot,struct.pack("<Hh",kind,total))
        require(m.call(19620,PLAYER,slot)==(30 if kind==0x57 else total&MASK),"Ammo count")
    for kind,base in ((0,0x4a),(1,0x10a)):
        for item,qty,index in product((0,1,65535),(-1,0,1),range(48)):
            m.put(TEST,bytes(0x200))
            m.put(TEST+base+4*index,struct.pack("<Hh",item,qty))
            require(m.call(18641,TEST,kind)==int(item==0) and m.call(18641,TEST,1-kind)==1,"Reward grid")
    for invalid in (2,3,255,MASK):
        require(m.call(18641,0,invalid)==0,"Unsupported grid")
    for mode,now,left,prior in product((0,4,5,6),(0,80,0xfffffff0),(-1,0,69,70,71,0x80000000),(0,2)):
        m.put(TEST+0x11,[mode])
        m.put(TEST+0x18,[prior])
        m.put(TEST+0x98,u32(now)+u32((now+left)&MASK))
        admit = mode==5 and 70<=left<0x80000000
        m.call(1496,TEST,writes={(TEST+0x18,1)} if admit else ())
        require(m.get(TEST+0x18,1)[0]==(1 if admit else prior),"Skip eligibility")


def survey(images):
    rs = lookup(images)
    counts = []
    for g,r in rs.items():
        m = Controls(images[g],g,r)
        for test in (directions,sectors,flags,messages,duration,inventory):
            test(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])==set(CHECK),"Unequal command coverage")
    return {i:(*(rs[g][i] for g in REGIONS),counts[0][i]) for i in CHECK}
