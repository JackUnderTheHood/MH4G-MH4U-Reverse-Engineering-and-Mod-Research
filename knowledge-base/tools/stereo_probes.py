"""Separate the requested flags, active flags, transfer list and two CPU display records."""
from __future__ import annotations

import struct
from itertools import product

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from replay_native import ARENA,u32
from seal_probes import Seal,VIDEO,OUTPUT,lookup as commands,words
from stock_flow import BASE,REGIONS

CTX = VIDEO+160
TRANSFER = ARENA+0x30000
KEYS = TRANSFER+0x1000
SERV = TRANSFER+0x2000
VIEW = SERV+0x200
MAIN = SERV+0x1800
SCREEN = SERV+0x2000
LOWER = SCREEN+128
TEX = SERV+0x2400
FIRST,OTHER = 0x18000000,0x1F000000
LIVE,REQUEST = VIDEO+0x6BA4,VIDEO+0x6BA8
HIGH = (0x6C2C,0x6CC8)
LOW = 0x6D64
TRIGGER,SET,END,VIEWPORT,CHANGED = (BASE+0x64+4*i for i in range(5))


def lookup(images):
    rows = commands(images)
    more = recover(images,{21279:(0,0x74),21262:(0,76),21264:(0,40),21268:(0,68),21277:(0,32)})
    for g,r in rows.items():
        r.update(more[g])
        im = images[g]
        def val(i,k):
            return load_word(im,r[i]+k)
        r[21241] = tail(im,r[21279]+116)
        targets(im,r,((21279,48,431),(21279,80,21281),(21279,88,21243),(21279,104,21250),
                      (21241,156,11675),(21241,200,19050),(21241,0x204,11697),(21241,0x23C,11682),
                      (21241,0x278,11697),(21241,0x2D8,18715),(21241,0x318,11697),(21241,0x32C,19049),
                      (21241,0x338,11666),(21241,0x368,216),(21241,0x3B0,10269),
                      (21243,64,21242),(21243,72,21281),(21243,100,21258),(21243,244,21240),
                      (21262,28,21258),(21250,84,487),(21250,140,25472),(21250,152,25486),
                      (21250,232,25494),(21258,132,21253),(21258,204,25496),(21258,252,25496),
                      (21258,324,25496),(21258,352,25474),(21258,392,25500),(21258,416,25487),
                      (21253,44,487),(21253,120,25500),(21253,164,25499),(25496,104,10271),
                      (25496,260,25502),(25502,20,10267),(10267,32,443),(10271,12,6842),
                      (10271,20,6836),(10271,56,6871),(10271,68,6870)))
        r[21272] = tail(im,r[21243]+256)
        targets(im,r,((21272,8,25484),(21272,132,25489),(21272,260,10278),(21272,316,21250)))
        r["slider"] = val(25484,48)
        r["service"] = val(21241,0x400)
        r["mirror"] = val(21250,0x120)
        r["stop"] = tail(im,r[21258]+0x1AC)
        require(val(25489,68)==val(25496,0x128)==r["root"] and
                val(21243,0x110)==r["service"]==val(21250,0x12C) and
                tail(im,r[21262]+76)==r[25500] and tail(im,r[21264]+40)==r[25472],"Display links")
    return rows


class Display(Seal):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.services.update({r[k]:lambda *_:0 for k in (
            431,21281,21242,21240,11675,19050,19049,18715,216,10269,25472,25474,
            25486,25487,25494,25499,25500,10278,"stop")})
        self.services.update({addr:lambda *_:0 for addr in (TRIGGER,SET,END,VIEWPORT,CHANGED)})
        self.services.update({r[k]:lambda *_,value=v:value for k,v in (
            (6842,FIRST),(6836,0x100000),(6871,OTHER),(6870,0x80000),(443,MAIN))})
        self.services[r[11666]] = lambda *_:self.word(CTX+56)
        self.services[r[487]] = lambda *_:91
        rw = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
        require(self.end<=r["mirror"]<BASE+len(im)-4 and r["slider"]==0x1FF81000,"Fixture globals")
        self.uc.mem_protect(r["mirror"]&~4095,4096,rw)
        self.uc.mem_map(r["slider"],4096,self.lib.UC_PROT_READ)
        self.bind(r["service"],SERV)
        self.bind(self.word(r[21241]+0x404),0)
        self.bind(self.word(r[21241]+0x410),VIEW)
        self.bind(self.word(r[21241]+0x414),MAIN)
        self.bind(self.word(r[21241]+0x424),MAIN)
        self.bind(self.word(r[21253]+0xF0),VIDEO)
        self.put(MAIN+92,words(SCREEN,LOWER))
        self.put(SERV,u32(SERV+64))
        self.put(SERV+104,words(SET,END,TRIGGER))
        self.put(VIEW,u32(VIEW+64))
        self.put(VIEW+104,u32(VIEWPORT))
        self.wipe()

    def slider(self,value,off):
        self.uc.mem_write(self.r["slider"]+128,struct.pack("<fB",value,off))

    def wipe(self):
        self.slider(0,0)
        self.uc.mem_write(self.r["root"],bytes(384))
        self.put(VIDEO,bytes(0x9000))
        self.put(SCREEN,bytes(256))
        self.put(TRANSFER,bytes(0x1200))
        self.put(CTX+20,words(TRANSFER,TRANSFER+2048))
        self.put(CTX+52,words(KEYS,0))
        self.put(VIDEO+0x6BC0,words(TEX,TEX,TEX,TEX))
        self.put(TEX+24,u32(TRANSFER))
        self.put(VIDEO+0x6C28,u32(TEX))
        self.put(VIDEO+0x8A64,words(0xA1,0xA2))
        self.put(VIDEO+0x6E28,u32(CHANGED))
        self.put(MAIN+48,bytes(1))
        self.put(VIEW+0xE08,bytes(1))
        for i in range(9):
            p = VIDEO+0x6C2C+52*i
            self.put(p+24,words(FIRST+1024*i,0,0,240,0,0,0x8058))

    def flip(self,kind,slot,left,right,stride,fmt,mirror):
        p = LOWER if kind else SCREEN
        require(self.word(p)==0x100+slot and self.get(p+4+28*slot,28)==
                words(mirror,left,right,stride,fmt,mirror,0),"CPU surface record")


def publication(m):
    m.wipe()
    r,root = m.r,m.r["root"]
    for p,x in ((FIRST,0x100000),(OTHER,0x80000)):
        for d in (-1,0,1,x-1,x,x+1):
            require(m.call(10271,p+d)==int(0<=d<x),"Address classification")
    for kind,slot in product(range(3),range(2)):
        p = (SCREEN,LOWER,SCREEN)[kind]
        for key in (10267,25502):
            m.put(SCREEN,bytes(256))
            m.put(p,u32(1-slot))
            m.run(key,r[key],kind,7,23,29,stack=(31,37,7),stubs=m.services)
            if kind<2:
                m.flip(kind,slot,23,29,31,37,7)
            else:
                require(m.word(p)==1-slot and not any(m.get(SCREEN+4,252)),"Out-of-range display")
    shapes = {0x8051:(3,1),0x8056:(2,4),0x8057:(2,3),0x8058:(4,0),0x8D62:(2,2)}
    for screen,slot,mode,shape,src in product((0x400,0x401,0x402),range(2),
                                             (0x700,0x701,0x702),(*shapes,0),(FIRST,OTHER,OUTPUT)):
        m.put(SCREEN,bytes(256))
        kind = int(screen!=0x400)
        p = LOWER if kind else SCREEN
        m.put(p,u32(1-slot))
        side = root+0x14C+4*kind
        m.uc.mem_write(side,u32(1))
        m.call(25489,mode)
        require(m.word(root+356)==mode and m.word(root+8)==(800 if mode==0x701 else 400),
                "Selected display width")
        m.run(25496,r[25496],screen,src,OTHER+40,240,stack=(shape,),stubs=m.services)
        if shape:
            bpp,code = shapes[shape]
            fmt = (0x300 if src==OUTPUT else 0x100)|code
            if not kind:
                fmt |= {0x700:64,0x701:0,0x702:32}[mode]
            m.flip(kind,slot,src,OTHER+40,bpp*240,fmt,1)
            require(m.word(side)==0,"Surface toggle")
        else:
            require(m.word(side)==1 and not m.events and m.word(p)==1-slot,"Rejected format")
    for mode in (0,0x6FF,0x703):
        m.call(25489,mode)
        require(m.word(root+356)==0x702 and m.word(root+8)==400,"Rejected display mode")


def apply(m):
    for value,off in product((-1,0,.25,1),range(3)):
        m.slider(value,off)
        require(m.call(25484)==int(value>0 and not off),"Slider sample")
    root = m.r["root"]
    for old,on,active,slide,flip,aa in product(range(2),repeat=6):
        m.wipe()
        m.slider(slide,0)
        prior = (old<<6)|(active<<24)|flip
        pending = (on<<6)|flip|(aa<<10)
        m.put(LIVE,words(prior,pending))
        m.call(21272,VIDEO)
        pending |= slide<<24
        changed = ((old^on)<<26)|((active^slide)<<25)
        require(m.word(LIVE)==pending|changed and m.word(REQUEST)==pending and
                m.word(root+356)==((0x702 if on else 0x700) if old!=on else 0),"Transition word")
        require([e[1] for e in m.events if e[0]==CHANGED]==([slide] if active!=slide else []) and
                [e[1] for e in m.events if e[0]==m.r[25500]]==([0x402] if old!=on and not flip else []),
                "Notification and wait")
        m.call(21272,VIDEO)
        require(m.word(REQUEST)==m.word(LIVE)==pending and not m.events,"Steady state")
    for countdown in (0,1,2,3):
        m.wipe()
        m.call(21277,VIDEO,countdown)
        require(m.word(REQUEST)==0x10000000,"Countdown request")
        for n in reversed(range(countdown+1)):
            require(m.word(VIDEO+0x8A6C)==n,"Countdown")
            m.call(21272,VIDEO)
            require(m.word(REQUEST)==(0x10000000 if n else 0) and not m.word(LIVE)
                    and bool(m.events)==(n==0),"Deferred completion")
    for gate,display,x,y in product((0,1),(0,1,4),range(2),range(2)):
        m.put(VIDEO+0x6E2C,u32(gate))
        m.put(LIVE,u32((x<<20)|(y<<21)))
        require(m.call(21268,VIDEO,display)==(gate and (y if display else x)),"Dither lookup")


def frame(m):
    for slot,fmt,depth in product((0,2,5),(0,3,41),(0,0x7FFFFFF,0xFEBCDEEF)):
        for i in (11682,11697):
            m.wipe()
            m.put(CTX+56,u32(slot))
            m.put(CTX+0x1B8,u32(fmt))
            m.put(CTX+0x1C8,u32(depth))
            m.run(i,m.r[i],CTX,TEX,OTHER,0x102,stack=(3,7))
            size = 32 if i==11697 else 144
            key = ((fmt&31)<<27)|((depth+(fmt>>5))&0x7FFFFFF)
            require(m.word(CTX+20)==TRANSFER+size and m.word(CTX+56)==slot+1 and
                    m.get(KEYS+8*slot,8)==words(key,TRANSFER),"List writer")
            if i==11697:
                require(m.get(TRANSFER,21)==words(10<<24,TEX,OTHER,3,7)+bytes([2]),"Transfer record")
            else:
                require(m.get(TRANSFER,8)==words(11<<24,2),"Second view marker")
    for flags,upper,lower,override,inside,decline in product((0,2,64,66,80,82),range(2),range(2),
                                                            (0,4,5,6,7),range(2),range(2)):
        m.wipe()
        m.put(LIVE,u32(flags))
        m.put(CTX+0x1BC,u32(inside<<7))
        m.put(VIDEO+0x8AB1,bytes([upper,lower]))
        m.put(MAIN+48,bytes([override]))
        m.put(VIEW+0xE08,bytes([decline]))
        m.put(VIDEO+0x6E00,words(1,0))
        m.call(21241,VIDEO)
        slot = 2 if flags&2 else 0
        expected = []
        if upper:
            expected.append(VIDEO+HIGH[0]+52*slot)
            if flags&64 and (inside or not decline):
                expected.extend((2,VIDEO+HIGH[1]+52*slot))
        if lower or 4<=override<=6:
            expected.append(VIDEO+LOW+52)
        require(m.word(CTX+56)==m.word(VIDEO+0x6BB8)==len(expected) and m.word(VIDEO+0x6BB4)==KEYS,
                "Frame transfer count")
        for n,value in enumerate(expected):
            p = m.word(KEYS+8*n+4)
            require(m.word(p)==(11 if value==2 else 10)<<24 and m.word(p+4)==value and
                    (value==2 or m.get(p+20,1)==bytes([int(bool(flags&16))])),"Frame surface selection")


def pass_end(m):
    r = m.r
    for flags,upper,lower,override,slot in product(
            (0,64,0x1000000,0x1000040,0x3000040,0x5000040,0x7000040,0x1000140),
            range(2),range(2),(0,4,5,6,7),range(3)):
        m.wipe()
        m.put(VIDEO+0x8AB1,bytes([upper,lower]))
        m.put(MAIN+48,bytes([override]))
        m.put(LIVE,u32(flags))
        m.put(VIDEO+0x6E00,words(slot,slot))
        m.call(21258,VIDEO)
        require(m.get(VIDEO+0x6E10,8)==words(slot,slot) and
                (r[25486] in m.trace)==(not (flags&0x100)),"Display slots or fallback")
        if upper:
            two = flags&0x7000040==0x1000040
            left = FIRST+slot*1024
            m.flip(0,1,left,left+3072 if two else left,960,0x140,0)
        else:
            require(m.word(SCREEN)==0,"Inactive upper")
        if lower or 4<=override<=6:
            m.flip(1,1,FIRST+(slot+6)*1024,0,960,0x100,0)
        else:
            require(m.word(LOWER)==0,"Inactive lower")
    for flags,old,diff in product((0,2,4,6,0x400006),range(2),range(2)):
        m.wipe()
        m.put(LIVE,u32(flags))
        m.put(VIDEO+0x6E08,u32(old))
        m.put(VIDEO+0x6E14,u32(diff))
        m.call(21253,VIDEO)
        expected = (([0x400] if old else [])+([0x401] if diff else [])) if flags&6==6 else []
        require([e[1] for e in m.events if e[0]==r[25500]]==expected and r[25499] in m.trace and
                m.trace.count(r[487])==(2 if flags&0x400000 else 0),"Wait predicates")
    for flags,armed,slot in product((0,1,0x200,0x201,0x400200,0x100,0x400100),range(2),range(2)):
        m.wipe()
        m.put(LIVE,words(flags,armed<<28))
        m.put(VIDEO+0x8A7C,u32(slot))
        m.call(21264,VIDEO)
        require([e[1] for e in m.events]==([0xA1+slot] if flags&0x200 else []),"Current half")
        m.call(21262,VIDEO)
        n = int(not flags&1 and not armed)+int(bool(flags&0x200 and (flags&1 or armed)))
        require((r[21258] in m.trace)==bool(flags&0x200) and
                [e[1] for e in m.events if e[0]==r[25500]]==[0x402]*n and
                (r["stop"] in m.trace)==(flags==0x400200),"Parallel presentation")
        m.call(21250,VIDEO)
        switches = ([0xA1+slot] if flags&256 else [])+[0xA1+(slot^1)]
        require(m.word(VIDEO+0x8A7C)==slot^1 and m.word(r["mirror"])==1 and
                [e[1] for e in m.events if e[0]==r[25472]]==switches and
                m.get(VIDEO+0x8AB0,1)==bytes([1]) and m.events[-1][0]==SET,"Parallel handover")


def routing(m):
    r = m.r
    for index,top,low,slot,queued,parallel in product((21243,21279),range(2),range(2),range(2),range(2),range(2)):
        for triple in (0,1):
            m.wipe()
            flags = (triple<<1)|(parallel<<9)
            m.put(LIVE,words(flags,flags))
            m.put(VIDEO+0x8AB0,bytes([queued,top,low]))
            m.put(VIDEO+0x6E00,words(slot,slot))
            m.call(index,VIDEO)
            present = queued and (index==21243 or parallel)
            require((r[21241] in m.trace)==(index==21279) and
                    (r[21258] in m.trace)==bool(present) and
                    (r[21272] in m.trace)==bool(present),"Frame dispatch")
            if present:
                require(m.trace.index(r[21258])<m.trace.index(r[21272]),"Active flags changed before publication")
            step = slot+1 if triple else slot^1
            require(m.get(VIDEO+0x6E00,8)==words(step if present and top else slot,
                    step if present and low else slot),"Buffer rollover")
    for upper,lower,override in product(range(2),range(2),(0,3,4,5,6,7)):
        m.wipe()
        m.put(LIVE,words(2,2))
        m.put(VIDEO+0x8AB0,bytes([1,upper,lower]))
        m.put(MAIN+48,bytes([override]))
        m.put(VIDEO+0x6E00,words(2,2))
        m.call(21243,VIDEO)
        require(m.get(VIDEO+0x6E00,8)==words(0 if upper else 2,0 if lower or 4<=override<=6 else 2)
                and not m.get(VIDEO+0x8AB0,1)[0],"Triple-buffer wrap or queue consumption")
    for before,after in product(range(2),repeat=2):
        m.wipe()
        m.put(VIDEO+0x8AB0,bytes([1,1,1]))
        m.put(LIVE,words((1<<24)|(before<<6),after<<6))
        m.slider(1,0)
        m.call(21243,VIDEO)
        require(m.word(SCREEN+40)==FIRST+3072*before and (m.word(LIVE)>>6)&1==after,"Prior eye pair")
        for expected in (0 if before!=after else after,after):
            m.put(VIDEO+0x8AB0,b"\x01")
            m.call(21243,VIDEO)
            slot = m.word(SCREEN)&1
            require(m.word(SCREEN+12+28*slot)-m.word(SCREEN+8+28*slot)==3072*expected,"Eye transition")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Display(images[reg],reg,r)
        publication(m)
        apply(m)
        frame(m)
        pass_end(m)
        routing(m)
        counts = dict(m.summary)
        require(all(counts.values()) and (not out or out==counts),"Screen coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
