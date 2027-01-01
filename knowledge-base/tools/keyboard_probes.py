"""Regional input dispatch, text copies and panel updates with synthetic controls."""

from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word, jump
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32, h16
from stock_flow import BASE, RODATA, REGIONS

KEY = ARENA+0x1000
EDIT = ARENA+0x2000
MANAGER = ARENA+0x3000
LINE = ARENA+0x4000
FONT = ARENA+0x5000
PANEL = ARENA+0x6000
CELLS = ARENA+0x7000
TEXT = ARENA+0x9000
OUT = ARENA+0xa000
GAME = ARENA+0xc000
MODEL = ARENA+0x12000
MASK = 0xffffffff
CHECK = (5714,6436,13012,13016,13028,13029,13031,13055,13057,24106,24109,24127)


def lookup(images):
    found = recover(images,{5714:(0x5c,0xac),6436:(0,0x238),13016:(0,0x6c),
                             13057:(0,0xa8),3640:(0x20,0x6c),13028:(0,0x34),
                             13029:(0,0x58),13012:(0,0x80),13031:(0x80,0x94),
                             24109:(0,0xf4),24127:(0,0x40),24106:(0,0x2c)})
    for reg,r in found.items():
        im = images[reg]
        # One shorter address calculation precedes the shared poll body.
        shift = 0 if reg=="jpn" else 4
        r[3640] += shift
        targets(im,r,((5714,0x68,13055),(5714,0x94,13050),(5714,0xa8,13279),
                      (5714,0xc0,13057),(5714,0xd8,13071),(5714,0xe8,13028),(5714,0xf4,13111),
                      (6436,0xb0,6434),(6436,0x1d4,18947),(6436,0x218,18947),
                      (3640,0x74-shift,13016),(3640,0xa4-shift,24106),
                      (13028,8,13031),(13029,0x24,24109),(13029,0x3c,24109),
                      (13031,0x34,24127),(13031,0xa4,13023),(13031,0xf0,13021),
                      (13057,0x30,5501),(13057,0x3c,5502),(13057,0x78,13343)))
        require(r[13028]+0x34==r[13029] and tail(im,r[13029]+0x58)==r[13012],
                "Countdown fallthrough or line update")
        k = r[5714]
        require([load_word(im,k+0x44+4*i)-k for i in range(6)]==
                [0x104,0x88,0x88,0x5c,0x88,0x104],"Keyboard state dispatch")
        r["manager"] = load_word(im,k+0x108)
        r["global"] = load_word(im,r[6436]+0x23c)
        require(all(load_word(im,pc)==r["global"] for pc in
                    (r[3640]+0xf0-shift,r[24109]+0xf4,r[13031]+0x118)),"Keyboard singleton")
        lo,hi = RODATA[REGIONS.index(reg)]
        for i,offset in ((5714,0x1c),(6436,0x48)):
            raw = u32(r[i])
            require(im.count(raw,lo-BASE,hi-BASE)==1,"Nonunique control method")
            r["table"+str(i)] = BASE+im.index(raw,lo-BASE,hi-BASE)-offset
        r["owner"] = load_word(im,r[3640]+0xf4-shift)-8
        require(r["owner"]==(0x2f18 if reg=="jpn" else 0x2fbc),"Game keyboard field")
    return found


def words(*items):
    return struct.pack("<%dI"%len(items),*(x&MASK for x in items))


class Keyboard(Batch):
    def __init__(self,im,reg,r):
        super().__init__(im,reg)
        self.r = r
        self.bind(r["global"],KEY)
        self.bind(r["manager"],MANAGER)
        self.put(KEY,u32(r["table5714"]))
        self.put(KEY+0x51c,u32(MODEL))

    def call(self,i,*args,stubs=None):
        return self.run(i,self.r[i],*args,stubs=stubs)


def poll(m):
    r = m.r
    handlers = (13050,13279,13057,13071,13028,13111)
    sent = (KEY+0x600,KEY+0x700,KEY+0x800,KEY+0x900,KEY+0xa00,KEY+0xb00)
    for n in (0,1,2,MASK):
        m.put(sent[2]+8,u32(n))
        require(m.call(13055,sent[2])==int(n!=0),"Panel presence predicate")
    for gate,mode,children,opened,mask in product(range(3),(-1,0,1,2,3,4,5),(0,1),(0,1),(0,1,6,7)):
        m.put(MANAGER+0x50,words(int(gate==2),int(gate!=0)<<24))
        m.put(KEY+0x504,words(*[p if children else 0 for p in (*sent[:2],0,*sent[2:])]))
        m.put(sent[2]+8,u32(opened))
        m.put(KEY+0x520,words(mode,33,19,mask))
        m.call(5714,KEY,stubs={r[i]:(lambda *args:3) for i in handlers})
        skipped = gate==1
        active = not skipped and mode not in (-1,4)
        expired = active and mode==2 and not (children and opened)
        expected = (3 if expired else mode,33 if skipped else 19 if expired else -1,
                    19,0 if active and mask&1 else mask)
        require(m.get(KEY+0x520,16)==words(*expected),"Result or update mask")
        require([(pc,p) for pc,p,*_ in m.events]==
                ([(r[i],obj) for i,obj in zip(handlers,sent)] if children and active else []),
                "Child dispatch sequence")
        if m.events:
            require([x[2] for x in m.events[1:4]]==[mask]*3,"Child masks")
    # A child can consume bit zero before the final mask test.
    for j in range(3):
        m.put(KEY+0x520,words(1,0,0,7))
        m.call(5714,KEY,stubs={r[i]:(lambda *args,keep=i!=handlers[j+1]:int(keep))
                              for i in handlers})
        require(m.word(KEY+0x52c)==7,"Consumed mask was cleared")
    m.put(KEY+0x504,bytes(0x20))
    m.put(MANAGER+0x50,bytes(8))


def copies(m):
    for a,b,c in product((-1,0,14),repeat=3):
        m.put(KEY+0x478,u32(TEXT))
        m.put(KEY+0x158,words(19,a,b,c,0x8067,0x43210))
        m.put(OUT,bytes([0xcd])*32)
        m.call(13016,OUT,KEY)
        require(m.get(OUT,32)==words(19,*(0 if k<0 else TEXT+k for k in (a,b,c)),
                                        0xcdcd8067,0x43210)+bytes([0xcd])*8,"Result pointer conversion")
    for text,n in product(("","x","abc","\u3000 a"),(0,1,2,3,8)):
        m.put(TEXT,(text+"\0").encode("utf-16le"))
        m.put(OUT+12,u32(TEXT))
        m.put(LINE,b"!"*28)
        expected = ((text+"\0")[:n]).encode("utf-16le")
        if n>len(text)+1:
            expected = expected.ljust(2*n,b"\0")
        require(m.call(24106,OUT,LINE,n)==1 and m.get(LINE,28)==expected+b"!"*(28-len(expected)),
                "Bounded UTF-16 result copy")
    m.put(OUT+12,u32(0))
    m.put(LINE,b"!"*8)
    require(m.call(24106,OUT,LINE,0)==1 and m.get(LINE,8)==bytes(2)+b"!"*6 and
            m.call(24106,OUT,0,4)==0,"Absent source or destination")
    p = GAME+m.r["owner"]
    for code,text,want in ((-1,"x",MASK),(0,"",MASK),(0," \u3000",MASK),(0," \u3000A",1)):
        m.put(KEY+0x520,words(2,0,0,0))
        m.put(KEY+0x158,words(code,-1,-1,0,0,0))
        m.put(TEXT,(text+"\0").encode("utf-16le"))
        m.put(p,words(KEY,0,8)+bytes(32))
        require(m.call(3640,GAME)==want and all(m.r[i] in m.trace for i in (5714,13016))
                and (m.r[24106] in m.trace)==(code==0),"Game poll into keyboard virtual slot")


def labels(m):
    # Exercise the single character reader over composing spans, a one-key
    # reveal and a line break. The caller supplies valid indices.
    m.put(EDIT,bytes(0x100))
    m.put(EDIT+8,words(6,6,TEXT,5))
    for show,start,width,timer,narrow,mask in product((0,1),(0,2),(0,2),(0,1),(0,1),(0,1)):
        m.put(KEY+0x28,u32(mask))
        m.put(KEY+0x130,bytes([1-narrow]))
        m.put(EDIT+0x84,words(show,0,timer))
        m.put(EDIT+0x24,words(start,width))
        values = (65,66,10,67,68,69,0)
        m.put(TEXT,struct.pack("<7H",*values))
        for i,ch in enumerate(values):
            revealed = (not mask or i==6 or ch==10 or 5-start-width<=i<5 or
                        (i==4 and (show or timer)))
            expected = ch if revealed else 42 if narrow else 0xff0a
            require(m.call(24109,EDIT,i)==expected,"Masked character choice")
    m.put(EDIT+0x24,words(0,0,0))
    m.put(EDIT+0x84,words(0,0,0))
    m.put(EDIT+4,u32(LINE))
    m.put(LINE+4,u32(1))
    for i,delay in product((0,1,4),(-1,0,1,2,9)):
        m.put(EDIT+0x14,u32(i))
        m.put(EDIT+0x8c,words(delay))
        m.put(LINE+0x14,u32(4))
        m.call(13028,EDIT)
        require(m.word(EDIT+0x8c)==(delay-int(delay>0))&MASK and
                (m.r[13029] in m.trace)==(delay==1),"Countdown boundary")
        require(m.word(LINE+0x14)==(0 if delay==1 and i else 4),"Expiry invalidated wrong row")
    for i,expose in product((0,1,2,3,4,5),(0,1)):
        m.put(EDIT+0x14,u32(i))
        m.put(EDIT+0x84,words(expose,0,1))
        m.call(13029,EDIT)
        require(not m.word(EDIT+0x8c) and (m.r[13012] in m.trace)==
                (bool(i) and not expose and i!=3),"Dirty line after glyph change")
    for stops in ((0,1,3,7),(0,2,4,0),(0,4,0,0)):
        for i in range(10):
            m.put(LINE+4,u32(4))
            m.put(LINE+0x10,words(FONT,4))
            m.put(FONT,struct.pack("<4H",*stops))
            m.call(13012,LINE,i)
            expected = next((j-1 for j in range(1,4) if not stops[j] or stops[j]>i),3)
            require(m.word(LINE+0x14)==expected,"Earliest stale stored line")


def candidate(m):
    m.put(KEY+0x51c,u32(MODEL))
    for count,index in product((0,1,4,12),(-1,0,1,3,4,11,12)):
        m.put(MODEL+0x69bbc,u32(count))
        expected = MODEL+0x69674+112*index if 0<=index<count else 0
        require(m.call(24127,MODEL,index&MASK)==expected,"Candidate address")
    m.put(MODEL+0x69bbc,u32(2))
    for chosen,old,enabled,available in product((-1,0,1,2),("","AB","CD","ABC"),(0,1),(0,1)):
        m.put(MODEL+0x69bca,bytes([available]))
        m.put(EDIT,bytes(0xa0))
        m.put(EDIT+0x10,words(TEXT,3+len(old)))
        m.put(EDIT+0x1c,words(77,9,1,len(old),enabled))
        m.put(EDIT+0x80,words(chosen))
        m.put(MODEL+0x69674,("AB\0").encode("utf-16le"))
        m.put(MODEL+0x69674+112,("E\0").encode("utf-16le"))
        m.put(TEXT,("ab"+old+"x\0").encode("utf-16le"))
        def remove(cpu,owner,where,n,_):
            require(owner==EDIT and where==2 and n==1,"Delete position")
            cpu.put(EDIT+0x28,u32(cpu.word(EDIT+0x28)-1))
            cpu.put(EDIT+0x14,u32(cpu.word(EDIT+0x14)-1))
            return 1
        def insert(cpu,owner,value,where,flags):
            require(owner==EDIT and flags==0 and where==1+len([1 for pc,*_ in cpu.events
                    if pc==m.r[13021]]),"Insertion position")
            return 1
        m.call(13031,EDIT,stubs={m.r[13023]:remove,m.r[13021]:insert})
        new = {0:"AB",1:"E"}.get(chosen)
        active = bool(enabled and available and new is not None and new!=old)
        require([addr for addr,*_ in m.events]==
                ([m.r[13023]]*len(old)+[m.r[13021]]*len(new) if active else []),"Edit requests")
        require([a for pc,p,a,*_ in m.events if pc==m.r[13021]]==
                ([ord(c) for c in new] if active else []),"Candidate content")
        require(m.word(EDIT+0x1c)==(3 if active else 77),"Candidate caret snapshot")


def children(m):
    queue = KEY+0x700
    sentinel = queue+12
    block = LINE
    for n,mask in product((0,1,2,5),(0,1,7,0x8000000f)):
        m.put(queue,bytes(0x40))
        m.put(queue+16,u32(block+0x30 if n else sentinel))
        for i in range(n):
            p = block+i*0x80
            m.put(p,bytes(0x80))
            m.put(p+0x34,u32(sentinel if i+1==n else p+0xb0))
        result = m.call(13057,queue,mask,stubs={m.r[5501]:lambda *_:None,m.r[5502]:lambda *_:0})
        require(result==mask and not m.word(queue+24) and m.word(queue+28)==mask and
                [(a,b,c) for a,b,c,*_ in m.events]==[(m.r[method],block+i*0x80,flags)
                 for i in range(n) for method,flags in ((5501,block+(i-1)*0x80 if i else 0),(5502,mask))],"Child input traversal")
    # A completed child is unlinked before the virtual release. Model only
    # the unlink result, the child vtable slot and its two update calls.
    m.put(queue+16,u32(block+0x30))
    m.put(block,words(FONT,0x2800))
    m.put(block+0x3c,u32(10))
    m.put(FONT+0x40,u32(m.r[13016]))
    require(m.call(13057,queue,7,stubs={m.r[5501]:lambda *_:0,m.r[5502]:lambda *_:0,
            m.r[13343]:lambda *_:sentinel,m.r[13016]:lambda *_:0})==7,"Finished child mask")
    require(m.word(block+4)==0x800 and [p for p,*_ in m.events]==
            [m.r[i] for i in (5501,5502,13343,13016)] and m.events[-1][1]==block,
            "Finished child callback order")


def panel(m):
    m.put(KEY+0x518,words(EDIT,MODEL))
    choices = (0x11115713,0x22225714)
    m.put(PANEL,u32(m.r["table6436"]))
    m.put(PANEL+0x598,words(*choices))
    for k in range(12):
        p = CELLS+0x100*k
        m.put(PANEL+0x530+4*k,u32(p))
        m.put(p+8,u32(p+0x20))
        m.put(p+0x28,u32(p+0x30))
        m.put(p+0x30,u32(p+0x40))
        m.put(p+0x64,u32(int(k!=9)))
    for k in range(3):
        p = CELLS+0xc00+0x100*k
        m.put(PANEL+0x5a0+8*k,words(FONT,p))
        m.put(p+8,words(p+0x20,p+0x60 if k else 0))
    for changed,delay,index,flag,busy in product((0,1),(-1,0,9,10,11),(-1,0,5,11,12),(0,1),(0,1)):
        m.put(KEY+0x498,bytes([flag]))
        m.put(EDIT+0x2c,bytes([int(index>=0)]))
        m.put(EDIT+0x80,words(index))
        m.put(MODEL+0x69bb4,u32(47))
        m.put(MODEL+0x69bc0,words(8,11))
        m.put(MODEL+0x69bca,bytes([busy]))
        m.put(PANEL+0x4f0,words(11-changed,delay,0,1|((1-flag)<<8)))
        for k in range(12):
            p = CELLS+0x100*k
            m.put(p+0x10,b"\0")
            m.put(p+0x6c,words(0,0))
        for k in range(3):
            p = CELLS+0xc00+0x100*k
            m.put(p+0x44,u32(0x71))
            m.put(p+0x72,b"\0")
        result = m.call(6436,PANEL,17,stubs={m.r[6434]:lambda *_:None,m.r[18947]:lambda *_:None})
        if changed:
            delay = 10 if busy else 8
        refresh = delay>=10
        ticks = -1 if refresh or delay<0 else delay+1
        require(result==PANEL and m.get(PANEL+0x4f0,16)==
                words(11,ticks,47 if refresh else 0,flag<<8|int(refresh)),"Panel refresh state")
        require([x[0] for x in m.events]==[m.r[6434]]*int(refresh)+[m.r[18947]],
                "Refresh and visibility callbacks")
        for k in range(12):
            p = CELLS+0x100*k
            expected = choices[k==index] if k!=9 else 0
            require(m.get(p+0x6c,8)==words(expected,expected) and
                    m.get(p+0x10,1)==bytes([k!=9]),"Hidden or selected panel item")
        for k in range(3):
            p = CELLS+0xc00+0x100*k
            require(m.word(p+0x44)==0x70+flag and
                    m.get(p+0x72,1)==bytes([3 if k else 0]),"Visibility refresh")


def survey(images):
    found = lookup(images)
    counts = []
    for g,r in found.items():
        m = Keyboard(images[g],g,r)
        for f in (poll,copies,labels,candidate,children,panel):
            f(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2],"Unequal keyboard coverage")
    return {k:(*(found[g][k] for g in REGIONS),counts[0][k]) for k in CHECK}
