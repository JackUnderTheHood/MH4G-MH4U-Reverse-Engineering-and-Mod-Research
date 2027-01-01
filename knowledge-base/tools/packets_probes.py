"""Distinguish cache identity, reserved command words and actual native CPU stores."""
from itertools import product

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, measure
from replay_native import ARENA, u32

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
ROSTER = ARENA+0xc0000
HUNTERS = ARENA+0xd0000
HUNT = ARENA+0xe0000

STARTS = (497,499,21244,21246,21254,21255,21259,21269,21273,21274,21283)


def lookup(images):
    starts = recover(images,{21244:(0,0x1f4),21255:(0,0x244),21259:(0,0xfc)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((21255,0xc8,21249),(21255,0xfc,424),(21255,0x108,21273),
                      (21255,0xac4,21269),(21255,0xbdc,21283),(21255,0xcb4,21274),
                      (21255,0xcc4,21254),(21254,0x218,497),(21259,0x14,4497),
                      (21259,0x3c,21246),(21259,0x7c,499),(21246,24,25481)))
        require(tail(im,r[21269]+0x1e0)==tail(im,r[21283]+0x154)==r[424],"Aligned payload calls")
        for k,i,off in (("flags",21244,0x1f8),("root",25481,0x1c0),("cursor",25481,0x1c4)):
            r[k] = load_word(im,r[i]+off)
    return starts


def words(*values):
    return b"".join(map(u32,values))


def series(n,first=1):
    return words(*range(first,first+n))


class Emit(Fixture):
    budget = 75000

    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.data(r["root"],1024)
        self.uc.mem_write(r["root"]+0x9c,u32(SYS))
        self.reads = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_READ,self.observe,None,OUT,OUT+0x7fff)

    def observe(self,uc,access,addr,size,value,user):
        self.reads.append((addr,size))

    def prep(self,start=0):
        self.put(STATE,bytes(0xdb0))
        self.put(STATE+0xc04,words(OUT,start))
        self.put(OUT-4,bytes([171])*0x8008)
        self.put(OWNER+0x6bb4,words(ROSTER,9))
        self.put(SYS,words(2,OUT,0x8000,0,17,64,OUT+0x8000,8,1,0,0,0x300)+bytes(40))
        self.uc.mem_write(self.r["cursor"],words(OUT+4*start,OUT+0x8000))

    def emit(self,i,*args):
        self.reads.clear()
        start = self.word(STATE+0xc08)
        self.call(i,OWNER,STATE,*args,allow=(((SYS+12,4),) if i in (21246,21259) else ())+((STATE,0xda8),(OUT+4*start,0x8000-start*4)))
        pos = OUT+4*start
        end = OUT+4*self.word(STATE+0xc08)
        marks = {j for x,n in self.writes if x>=OUT for j in range(x,x+n)}
        require(not self.reads and pos<=end<=OUT+0x8000 and all(pos<=n<end for n in marks),
                "CPU cursor and output-only footprint")
        self.stored = {((n-pos)//4) for n in marks}
        require(len(self.stored)*4==len(marks),"Whole output words")
        return (end-pos)//4,pos


def base(m):
    for n,offset in product((4,8,12,16,28,32,48,60),(-8,-4,0,4,8)):
        raw = bytes(range(96))
        m.put(DATA,raw)
        m.call(497,DATA+12+offset,DATA+12,n,allow=((DATA+12+offset,n),))
        expected = bytearray(raw)
        expected[12+offset:12+offset+n] = raw[12:12+n]
        require(m.get(DATA,96)==expected,"Overlap order")
    for n,value in product((1,2,3,4,16,20,32,33),(0,1,255,273)):
        m.put(DATA,bytes([31])*64)
        m.call(499,DATA+4,n,value,allow=((DATA+4,n),))
        require(m.get(DATA+3,n+2)==bytes([31])+bytes([value&255])*n+bytes([31]),"Fill byte")
    for x,n in product((0,1,4,16,25,112),(0,1,9)):
        for i in (21246,21259):
            m.prep(x)
            m.put(OWNER+0x6bb8,u32(n))
            if i==21259:
                m.put(STATE,bytes([111])*0xda8)
                m.put(STATE+0xc08,u32(x))
            m.put(STATE+0xda8,u32(MASK))
            count,pos = m.emit(i)
            require(m.get(STATE+0xc04,16)==words(OUT,x+count,x,8192)
                    and m.word(SYS+12)==x*4 and m.word(STATE+0xda8)==MASK,"Cursor word conversion")
            if i==21259:
                require({p+j-STATE for p,n in m.writes if STATE<=p<STATE+0xda8 for j in range(n)}
                        ==set(range(0xda8)),"Cache initialization span")
                require(count==44 and m.get(STATE+4,8)==words(ROSTER,ROSTER+8*n)
                        and m.word(STATE+0xcc8)==0x179fffff and m.word(STATE+0xcdc)==0xfff4ffff
                        and m.word(STATE+0xce0)==MASK and m.get(STATE+0xd04,32)==bytes([255])*32,
                        "Entry range and cache")
                for j in range(11):
                    p = pos+16*j
                    require(m.word(p)==m.word(p+8)==m.word(p+12)==0
                            and m.word(p+4)==0x802f0206+j*3,"Initial command groups")
            else:
                require(count==0,"No initialization output")


def segments(m):
    for x,k in product((0,3,862),range(16)):
        m.prep(x)
        m.put(STATE+0xccc,u32(k))
        count,pos = m.emit(21273)
        active = (k&7)==3
        require(count==(52 if active else 0) and
                m.stored==(set(range(52))-{43} if active else set()),"Reserved conditional slot")
    for x,start in product((0,7,862),(1,19,4096)):
        m.prep(x)
        m.put(DATA,series(1024,start))
        count,pos = m.emit(21269,0,DATA)
        require(count==928 and set(range(928))-m.stored=={7,139,271,403,535,665,797,927},
                "Unit three reserved footprint")
        for j,off in enumerate((10,142,274,406,536,668,798)):
            q = pos+4*off
            p = DATA+52+512*j
            require(m.word(q)==m.word(p) and m.get(q+8,508)==m.get(p+4,508),"Unit three payload")
    for index,n in product((0,1,6,10),(0,1,2,126,127,128,129,252,255,256)):
        m.prep()
        m.put(DATA,series(300,61))
        m.put(DATA,words(42,n))
        m.put(CHILD,series(300,93))
        m.put(CHILD,words(43,256))
        m.put(PEER,words(43,0))
        count,pos = m.emit(21283,index,DATA)
        require(count==262 and len(m.stored)==260 and m.word(pos)==index<<8
                and m.get(pos+16,508)==m.get(DATA+16,508)
                and m.get(pos+536,508)==m.get(DATA+528,508),"Initial 256-word body")
        require(m.emit(21283,index,DATA)[0]==0 and not m.writes,"Same payload pointer")
        count,pos = m.emit(21283,index,CHILD)
        skip = n&~1
        length = 256-skip
        blocks = (length+127)//128
        require(count==2+length+2*blocks and len(m.stored)==count-blocks
                and m.word(pos)==(index<<8)|skip,"Changed suffix")
        for j in range(blocks):
            size = min(128,length-128*j)
            q = pos+8+j*520
            p = CHILD+12+4*skip+j*512
            require(m.word(q)==m.word(p) and m.get(q+8,4*size-4)==m.get(p+4,4*size-4),
                    "Suffix bytes")
        require(m.emit(21283,index,PEER)[0]==0 and m.word(STATE+0xd48+4*index)==PEER,
                "Different pointer with identical leading word")


def formats(m):
    for side,kind,index,extra in product((0,1),range(4),range(8),(0,1)):
        m.prep(11)
        flags = 5+(side<<8)+(index<<12)+(extra<<20)+(extra<<29)
        m.put(PARAM,words(194,flags,CHILD,SPEC,PEER))
        m.put(CHILD,series(48,101))
        m.put(SPEC,series(48,201))
        m.put(PEER,words(*(400+x*4+kind for x in range(48))))
        count,pos = m.emit(21244,PARAM)
        require(count==34 and set(range(34))-m.stored=={9,19},"Format reserve")
        first = m.word(PEER+52+32*side)
        slot = m.word(m.r["flags"]+4*index)
        expected = {0:109|first,2:110,3:111,4:194,5:((slot<<4)&MASK)|(extra<<8)|extra,
                    6:207|(5<<16),7:208,8:112|209,20:first+12,22:first+4,24:(first+28)|212,
                    26:first+8,28:first+24,30:first+16,32:first+20}
        values = (113,114,210,211) if kind==0 else (15,15,3 if kind==1 else 0,0)
        expected.update(zip((14,16,17,18),values))
        require(all(m.word(pos+4*k)==v for k,v in expected.items()),"Independent input roots")
        m.put(PARAM,u32(117))
        require(m.emit(21244,PARAM)[0]==0 and not m.writes,"Format identity")
    for kind in range(16):
        m.prep()
        m.put(DATA,series(256))
        m.put(DATA,u32(kind))
        count,pos = m.emit(21254,DATA)
        k = kind&7
        header = {5:4,7:14}.get(k,2)
        require(count=={5:136,7:166}.get(k,2) and len(m.stored)==count,"Object output")
        if header!=2:
            p = pos+4*header
            require(m.word(p+8)==m.word(DATA+28) and m.get(p+16,508)==m.get(DATA+32,508)
                    and not m.word(p+524),"Object payload")
        if k==7:
            require(m.get(pos+600,60)==m.get(DATA+544,60) and not m.word(pos+660),"Last subarray")
        require(m.emit(21254,DATA)[0]==0 and not m.writes,"Object identity")
        m.put(STATE+0xce4,u32(0))
        require(m.emit(21254,DATA)[0]==header,"Secondary payload identity")
    for enabled,tables,index in product((0,1),(0,1,4,8),range(21)):
        m.prep()
        m.put(PARAM,words(enabled,0, max(0,tables-1),0,0,
                          *(CHILD+64*j for j in range(tables)))+bytes(4))
        m.put(CHILD,bytes(512))
        m.put(DATA,bytes(24))
        m.put(SPEC,bytes(24))
        m.put(SPEC+index,bytes([1]))
        count,pos = m.emit(21274,PARAM,DATA)
        expected = 4 if not enabled else (12+14*tables if tables else 18)
        holes = (set(range(25,count,14)) if tables else {17}) if enabled else set()
        require(count==expected and set(range(count))-m.stored==holes,"Table extent")
        count,pos = m.emit(21274,PARAM,SPEC)
        require(count==(expected if index<20 else 0),"Compare all twenty argument bytes")


def setup(m):
    m.prep(7)
    for p in (PARAM,CHILD,DATA,PEER,SPEC,HUNT,VT,HUNTERS,ROSTER,QUEST):
        m.put(p,bytes(512))
    m.put(PARAM,words(0,CHILD,DATA,PEER,SPEC,HUNT,VT))
    m.put(VT+28,u32(HUNTERS))
    m.put(PARAM+56,words(ROSTER,QUEST))
    m.put(ROSTER+124,u32(SYS+1024))
    m.put(SYS+1024,series(1024))
    m.put(PEER+20,u32(MASK))

def units(m):
    for unit,present,preamble,style in product(range(4),(0,1),(0,1),(0,1,2)):
        setup(m)
        offset = (8,10,11,12)[unit]
        m.put(PARAM+24+4*offset,words(QUEST,ROSTER if present else 0))
        m.put(VT+48,u32(1<<24))
        m.put(HUNTERS,u32((offset<<22)|((offset-1)<<12)|unit))
        if style==1:
            m.put(ROSTER+104,u32(1))
        if style==2:
            m.put(ROSTER+88,u32(1<<20))
        if preamble:
            m.put(VT+4,words(1,ROSTER+512,16))
            m.put(STATE+0xca0,u32(ROSTER+1024))
            m.put(ROSTER+1024+24,u32(ROSTER+1280))
            m.put(ROSTER+512,series(4))
        count,pos = m.emit(21255,PARAM)
        amount = (20 if style==2 else 18,12,12,928)[unit] if present else 0
        require(count==62+12*preamble+amount and (m.r[21269] in m.trace)==(present and unit==3),
                "Dependency slots and total output")
        hot = int(bool(present and unit==3))
        require(len(m.stored)==count-8*hot and m.word(STATE+0xce0)==0x1000+(1,2,4,1024)[unit]*present
                and m.word(STATE+0xd04+4*unit)==(ROSTER if present else 0)
                and m.word(STATE+0xd14+4*unit)==(QUEST if present else 0),"Per-unit mask and cache")
        require(m.word(STATE+0xc9c)==PARAM and m.word(STATE+0xcf8)==PARAM+28,"Packet and dependency caches")
        require(m.emit(21255,PARAM)[0]==0 and not m.writes,"Exact packet reuse")
        m.put(PARAM+1024,m.get(PARAM,256))
        require(m.emit(21255,PARAM+1024)[0]==2,"Same inner pointers")


def vectors(m):
    for tag,n,distance in product((0,1,5,6,12,15),(1,2,3,4,5,31,32,33,63,64,96,127),(0,4,81,511)):
        setup(m)
        m.put(VT+36,u32(1<<5))
        m.put(HUNTERS,u32(7|(distance<<5)|(n<<21)))
        m.put(PARAM+56,u32(ROSTER|tag))
        m.put(ROSTER,series(1056,11))
        count,pos = m.emit(21255,PARAM)
        amount = 4*(min(6*tag,n) if tag else n)
        blocks = (amount+127)//128 if tag else 1
        require(count==64+amount+2*blocks and len(m.stored)==count-blocks,"Payload reservation")
        for j in range(blocks):
            size = min(128,amount-128*j) if tag else amount
            p = pos+8+520*j
            first = 11+(128*j if tag else distance)
            supplied = [m.word(p)]+[m.word(p+4*i+4) for i in range(1,size)]
            expected = list(range(first,first+size))
            if n==4 and not tag:
                expected = [first+4*(k%4)+k//4 for k in range(16)]
            require(expected==supplied,"Linear, transposed and tagged vectors")
        m.put(PARAM+1024,m.get(PARAM,128))
        require(m.emit(21255,PARAM+1024)[0]==2,"Reused dependency")
    for mask,data,code in product((0,1,255,256,500,1023),(0,1,32,128,256,511),(0,1,2)):
        m.prep()
        shift = code*10
        m.put(PARAM,words(1,mask<<shift,0,0,0,0))
        m.put(DATA,words(data<<shift,0,0,0,0))
        count,pos = m.emit(21274,PARAM,DATA)
        require(count==18 and m.word(pos+16)==min(255,(mask*data)>>8)<<shift,"Channel scale")


def survey(images):
    return measure(images,lookup,STARTS,Emit,(base,segments,formats,units,vectors))
