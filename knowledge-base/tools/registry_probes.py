"""Recheck address range admission, renderer registrations and inline state setup."""
from itertools import product
import struct
import zlib

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, BASE, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
CHILD = ARENA+0x50000
PARAM = ARENA+0x60000
SYS = ARENA+0x70000
VT = ARENA+0x80000
SPEC = ARENA+0x90000
QUEST = ARENA+0xa0000
OUT = ARENA+0xb0000
HUNT = ARENA+0xe0000
SERVICE = BASE+0x54

ALLOC = (12310,12271,12366,12355,12282)
INITIAL = (12309,12270,12365,12354,12281)
SIZES = (104,56,48,116,60)
STARTS = (166,6836,6842,6851,4101,12432,12434,21288,21290,21297,*ALLOC,*INITIAL)


def lookup(images):
    starts = recover(images,{6851:(0,0x50),21288:(0,0x88),21297:(0x78,0x94)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((6851,12,6842),(6851,20,6836),(21288,0x14,4497),(21288,0x48,21290),
                      (21290,12,173),(21290,0x84,4497),(21290,0xc0,11466),(21290,0x164,286),
                      (21297,0x80,12433),(21297,0xbc,173),(21297,0xf4,21153)))
        r[166] = tail(im,r[21297]+0x10c)
        for i,(a,b) in enumerate(zip(ALLOC,INITIAL)):
            targets(im,r,((21288,0xfc+i*36,a),(21288,0x108+i*36+20*(i==4),b),(a,16,173),(b,8,12434)))
            r[-a] = load_word(im,r[a]+0x34)
        targets(im,r,((12281,0x30,12432),(12281,0x24c,173),(12281,0x784,4101)))
        for k,i,off in (("range",6842,12),("adjust",6851,0x50),("allocator",173,0x18),
                        ("storage",21290,0x1c8),("manager",21297,0x118),("free",166,20),("tag",12434,28),
                        ("material",12309,0x538),("small",12270,0x148),("pair",12365,0x1b0),
                        ("wide",12354,0x354),("group",12281,0x8d8)):
            r[k] = load_word(im,r[i]+off)
        require(load_word(im,r[6836]+12)==r["range"] and load_word(im,r[21297]+0x114)==r["storage"],
                "Manager and range roots")
    return starts


class Registry(Fixture):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(manager=OWNER)
        for addr,n in ((r["range"],8),(r["adjust"],16),(r["allocator"],28),(r["storage"],32)):
            if addr>=self.after:
                self.data(addr,n)
            else:
                require(self.end<=addr<self.after-n,'Read-only globals')
        require(self.end<=r["manager"]<self.after-4,"Manager pointer cell")
        self.uc.mem_protect(r["manager"]&~4095,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        for j,p in enumerate((r["storage"],*(r[-a] for a in ALLOC))):
            self.data(p,32)
            self.uc.mem_write(p+24,u32(j<<23)+u32(256+j))
            self.uc.mem_write(r["allocator"]+4*j,u32(SYS+128*j))
            self.put(SYS+128*j,u32(VT))
        self.put(VT+32,u32(SERVICE))
        self.put(VT+36,u32(SERVICE+4))
        self.put(VT+56,u32(SERVICE+8))


def regions(m):
    for start,n,delta in product((0,4096,65536),(0,1,32),(0,24,MASK)):
        m.uc.mem_write(m.r["range"],u32(start)+u32(n))
        m.uc.mem_write(m.r["adjust"]+4,u32(delta))
        require(m.call(6842,OWNER)==start and m.call(6836,OWNER)==n,"Range components")
        for pos,size in product((-1,0,1,n-1,n,n+1),(0,1,n,n+1,MASK)):
            a = (start+pos)&MASK
            ok = 0<=pos and size>0 and pos+size<=n
            require(m.call(6851,a,size)==(((a+delta)&MASK) if ok else 0),"Bounded translation")
    for j,(a,size) in enumerate(zip(ALLOC,SIZES),1):
        for align,out in ((16,0),(32,OUT)):
            result = m.call(a,size,align,stubs={SERVICE+4:const(out)})
            require(result==out and m.events==[(SERVICE+4,SYS+128*j,size,align,256+j)],"Allocator class")
    for index in (166,12434):
        for marker in (81,219):
            m.put(OUT,bytes([marker])*20)
            require(m.call(index,OUT,allow=((OUT,16),))==OUT,"Base return")
            expected = (u32(m.r["free"])+bytes([marker])*8+u32(MASK) if index==166 else
                        u32(m.r["tag"])+u32(MASK)+u32(1)+u32(0))
            require(m.get(OUT,20)==expected+bytes([marker])*4,"Base fields")


def tables(m):
    permitted = ((OWNER+24,16),(OWNER+44,8192),(CHILD,1024))
    for supplied in (0,PARAM):
        m.put(OWNER,bytes([171])*8400)
        m.put(PARAM,bytes(112))
        m.call(21288,OWNER,supplied,stubs={SERVICE:const(CHILD),SERVICE+8:zero},allow=permitted)
        require(m.get(OWNER+43,8194)==bytes([171])+bytes(8192)+bytes([171])
                and m.word(OWNER+24)==m.word(OWNER+36)==0,"Exact registry span")
        if not supplied:
            require(m.get(OWNER+28,8)==bytes([171])*8,"Null descriptor")
    for count,duplicate in product((2,6,15),(0,1)):
        m.put(OWNER+24,u32(DATA)+u32(HUNT)+u32(HUNT+512)+u32(count))
        m.put(CHILD,bytes([97])*128)
        names = []
        for j in range(count):
            key = b"box" if duplicate and j<2 else f"record{j}".encode()
            names.append((zlib.crc32(key)^MASK)&0xfffff)
            m.put(SPEC+32*j,key+bytes(1))
            m.put(DATA+4*j,u32(PEER+64*j))
            m.put(PEER+64*j,u32(SPEC+32*j)+u32(0)+u32(j))
        m.call(21290,OWNER,stubs={SERVICE:const(CHILD),SERVICE+8:zero,m.r[286]:zero},allow=permitted)
        require(m.word(OWNER+28)==CHILD and [m.word(CHILD+8*j) for j in range(count)]==names
                and not any(m.word(CHILD+8*j+4) for j in range(count))
                and len(m.events_of(286))==duplicate,"Name keys and duplicate warning")
        require([b for pc,a,b,c,d in m.events if pc==SERVICE+8]==[HUNT,HUNT+512]
                and [e[2:4] for e in m.events if e[0]==SERVICE]==[(count*8,16)],"Name buffer lifetime")
    for failed,high in product((0,1),(0,64)):
        for kind in range(14):
            m.put(PARAM+104,u32(DATA)+u32(2))
            m.put(DATA,bytes(4)+u32(PEER))
            m.put(PEER+8,u32(kind|high))
            m.put(PEER+20,u32(4<<12))
            m.put(PEER+32,u32(QUEST))
            ptr = 0 if failed else OUT
            stubs = {**{m.r[i]:const(ptr) for i in INITIAL},SERVICE:const(CHILD),SERVICE+8:zero,
                     SERVICE+4:const(ptr)}
            m.call(21288,OWNER,PARAM,stubs=stubs,allow=permitted)
            expected = {1:(QUEST,0),3:(PEER,1),8:(PEER,0),9:(PEER,0)}
            group = {4:0,5:1,6:2,7:3,10:4,11:0}.get(kind)
            if group is not None:
                expected[kind] = ptr,0
                require([e[2:4] for e in m.events if e[0]==SERVICE+4]==[(SIZES[group],16)]
                        and m.r[ALLOC[group]] in m.trace,"Allocation route")
                require((m.r[INITIAL[group]] in m.trace)==bool(ptr),"Skip constructor on refusal")
                if ptr:
                    args = m.events_of(INITIAL[group])[0]
                    require(args[:2]==(OUT,PEER+(28 if kind==10 else 20)),"Constructor arguments")
                    if kind==10:
                        require(args[2]==4,"Group row count")
            require(m.get(OWNER+44,16)==bytes(8)+b"".join(u32(x) for x in expected.get(kind,(0,0))),
                    "Registry dispatch")
    for kind,high in product(range(14),(0,64)):
        m.globals(manager=OWNER)
        m.put(PEER+8,u32(kind|high))
        m.put(OWNER+20,u32(STATE)+u32(DATA)+u32(HUNT)+u32(HUNT+160)+u32(2))
        m.put(OWNER+52,u32(OUT))
        m.put(OWNER+0x2030,u32(SPEC))
        calls = []
        def release(c,a,*args):
            calls.append((a,m.word(m.r["manager"]),m.word(OWNER+36)))
            return 0
        stubs = {m.r[12433]:release,m.r[21153]:release,SERVICE+8:zero}
        m.call(21297,OWNER,stubs=stubs,allow=((OWNER,40),(OWNER+0x2030,4),(m.r["manager"],4)))
        selected = kind in (2,4,5,6,7,10,11)
        want = ([(OUT,OWNER,2)] if selected else [])+[(SPEC,OWNER,2),(STATE,OWNER,0)]
        require(calls==want and m.word(m.r["manager"])==0 and m.word(OWNER)==m.r["free"]
                and m.word(OWNER+12)==MASK and m.word(OWNER+0x2030)==m.word(OWNER+20)==0,
                "Release policy and late clear")


def descriptor_crc(data):
    if len(data)%4==0:
        data = b"".join(data[i:i+4][::-1] for i in range(0,len(data),4))
    return zlib.crc32(data)^MASK


def setup(m):
    for n,shift in product(range(41),range(4)):
        raw = bytes((17*j+shift*37)&255 for j in range(n))
        m.put(PARAM+shift,raw+b"suffix")
        m.call(12432,OUT,PARAM+shift,n,allow=((OUT+12,4),))
        require(m.word(OUT+12)==descriptor_crc(raw),"Descriptor checksum order")
    for a,b in product((b"",b"stone",b"StoNe",b"stones",b"Rock",b"S",b"1"),repeat=2):
        m.put(STATE,a+b"\0discard")
        m.put(PEER,b+b"\0tail")
        expected = next((x-y for x,y in zip(a.lower()+b"\0",b.lower()+b"\0") if x!=y),0)
        require(m.call(4101,STATE,PEER)==expected&MASK,"Case-folded name")
    for mode in range(256):
        m.put(PARAM,u32(mode)+bytes(36))
        m.put(OUT,bytes([127])*108)
        require(m.call(12309,OUT,PARAM,allow=((OUT,104),))==OUT,"Material return")
        k = min(mode%9,7)
        first = 0x2600+((k>>1)&1)
        second = 0x2700+((k>>2)&1)+2*(k&1)
        expected = h16(first)+h16(second) if mode<18 else bytes(4)
        packed = ((k&6)|((k&1)<<24)) if mode<18 else 0
        require(m.word(OUT)==m.r["material"] and m.get(OUT+16,40)==m.get(PARAM,40)
                and m.get(OUT+56,4)==expected and m.word(OUT+92)==0x2200|packed
                and m.get(OUT+104,4)==bytes([127])*4,"Material mode map")
    for x,a,b,sign in product((-32,-16,-1,0,.5,1,8,16,20),range(4),range(4),(0,1)):
        tag = (sign<<31)|(b<<11)|(a<<8)
        m.put(PARAM,u32(tag)+f32(x,2,3,1,.25,.75,.5,2,x))
        m.call(12309,OUT,PARAM,allow=((OUT,104),))
        options = (0x2901,0x8370,0x812f,0x812d)
        packed = min(4095,max(-4096,int(x*256)))&8191
        fraction = (min(0xfffffe,max(0,int(x*(1<<24))))&~1)|(1-sign)
        require(m.get(OUT+60,4)==h16(options[a])+h16(options[b])
                and m.get(OUT+64,16)==f32(1,.25,.75,.5)
                and m.get(OUT+88,4)==bytes([255,63,191,127])
                and m.word(OUT+96)==(2<<24)|packed
                and m.word(OUT+100)==(1<<24)|fraction,"Material flags and numeric fields")
    for x,exponent in ((0,129),(.25,254),(.5,255),(1,0),(2,1),(4,2)):
        m.put(PARAM,bytes(32)+f32(x,.25))
        m.call(12309,OUT,PARAM,allow=((OUT,104),))
        require(m.get(OUT+103,1)==bytes([exponent]),"Biased exponent")
    for mode in range(8):
        m.put(PARAM,u32(mode)+bytes(36))
        for i,size,width,key in ((12270,56,16,"small"),(12365,48,8,"pair"),(12354,116,36,"wide")):
            m.put(OUT,bytes([201])*(size+1))
            require(m.call(i,OUT,PARAM,allow=((OUT,size),))==OUT and m.get(OUT+size,1)==bytes([201])
                    and m.word(OUT)==m.r[key] and m.get(OUT+16,width)==m.get(PARAM,width),
                    "Child tag and input copy")
            if i==12270:
                require(m.word(OUT+32)==256 and m.word(OUT+48)==(15 if mode>=2 else 0)
                        and m.word(OUT+52)==15,"Small masks")
            if i==12365:
                require(m.word(OUT+32)==(mode&1)+((mode&2)<<11)+((mode&4)<<4)
                        and m.word(OUT+36)==(mode&1)*2 and m.word(OUT+40)==2*(mode&3==3)
                        and m.word(OUT+44)==(3<<24)*bool(mode&4),"Two-word modes")
            if i==12354:
                require(m.get(OUT+52,32)==m.get(OUT+84,32),"Matched initial blocks")
    for x in (-3,-1,.25,.5,.75,1,1.5,2,8):
        m.put(PARAM,bytes(20)+f32(x)+bytes(16))
        m.call(12354,OUT,PARAM,allow=((OUT,116),))
        require(m.get(OUT+60,4)==struct.pack("<ee",-x,x),"Half pair")
    for count in range(5):
        m.put(SPEC,b"example\0")
        raw = (u32(SPEC)+u32(0))*count
        m.put(PARAM,raw+bytes(16))
        m.put(CHILD,bytes([123])*128)
        m.call(12281,OUT,PARAM,count,stubs={SERVICE:const(CHILD)},allow=((OUT,60),(CHILD,len(raw)+4)))
        require(m.word(OUT)==m.r["group"] and m.word(OUT+12)==descriptor_crc(raw)
                and m.word(OUT+16)==CHILD+len(raw) and m.word(OUT+24)==CHILD and m.word(OUT+28)==count
                and m.get(CHILD,len(raw))==raw and m.events[0][1:4]==(SYS+640,len(raw)+4,16),
                "Group input and attached suffix")


def combined(m):
    for kind,j in ((4,0),(5,1),(6,2),(7,3),(10,4),(11,0)):
        m.put(PARAM+104,u32(DATA)+u32(1))
        m.put(DATA,u32(PEER))
        m.put(PEER,u32(SPEC)+u32(0)+u32(kind)+bytes(84))
        m.put(OUT,bytes([37])*120)
        tag = ("material","small","pair","wide","group")[j]
        m.call(21288,OWNER,PARAM,stubs={SERVICE:lambda c,p,*args:CHILD if p==SYS else QUEST,
                                      SERVICE+4:const(OUT),SERVICE+8:zero},
               allow=((OWNER+24,16),(OWNER+44,8192),(CHILD,8),(OUT,SIZES[j]),(QUEST,4)))
        require(m.r[21290] in m.trace and m.r[ALLOC[j]] in m.trace and m.r[INITIAL[j]] in m.trace
                and m.word(OWNER+44)==OUT and m.word(OUT)==m.r[tag]
                and m.get(OUT+SIZES[j],1)==bytes([37]),"Integrated registration")


def survey(images):
    return measure(images,lookup,STARTS,Registry,(regions,tables,setup,combined))
