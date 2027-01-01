"""Check the native text setup, child pools, command interpretation and HUD record paths."""
from itertools import product
import struct

from actor_probes import load_word
from glyph_probes import glyph
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, STACK, u32, h16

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
SERVICE = ARENA+0xf0000

STARTS = (18859,18897,18899,18900,18901,18902,18903,18904,18912,18933,18934,18971,18972)


def lookup(images):
    starts = recover(images,{18859:(0,0xf4),18897:(0,0x174),18904:(0,0x340),18902:(0xac,0x228),18933:(0,0x248),24717:(0,0x3e8)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((18897,0x20,18902),(18897,0x38,18898),(18859,0xec,18912),(18912,0x30,24289),(18912,0x48,18899),
                      (18912,0x60,18900),(18912,0xb8,18934),(18912,0x138,18947),
                      (18899,0x64,18903),(18899,0x1ec,18969),(18899,0x2d0,18934),
                      (18900,0x70,18901),(18900,0x80,18905),(18900,0x8c,18898),
                      (18901,0x114,19045),(18901,0x24,18955),(18903,0xd4,18969),
                      (18902,0xb4,23378),(18902,0x1a8,18955),(18902,0x270,18905),
                      (18933,0x1c,18924),(18933,0x68,18972),(18933,0x78,18971),
                      (18933,0x160,18968),(18933,0x170,18953),(18933,0x198,24289),
                      (18924,0x20,11710),(18968,0x204,11687)))
        for k,i,p in (("anchor",18859,0xf4),("primary",18859,0x108),("alternate",18859,0x10c),
                      ("fixed",18899,0x304),("names",18899,0x308),("service",18901,0x180),
                      ("blank",18905,0x7b4),("global",18901,0x17c),("handlers",18902,0x2d4),
                      ("keys",18971,0x60),("sine",18972,0x18c),("zero",24717,0x408),
                      ("fallback",18968,0x460),("attr1",18968,0x464),("attr2",18968,0x468)):
            r[k] = load_word(im,r[i]+p)
        require(r["blank"]==load_word(im,r[24717]+0x428) and r["blank"]+8==r["fixed"] and
                r["sine"]==load_word(im,r[24717]+0x3ec)==load_word(im,r[18953]+0x188)
                and r["zero"]==load_word(im,r[18953]+0x18c),"Shared vector source")
        require(r[18904]+8==r[18905] and r["blank"]==r["anchor"] and r["fixed"]==load_word(im,r[18903]+0x10c) and
                r["names"]==load_word(im,r[18903]+0x114),"Shared glyph defaults")
    return starts



TABLE = SYS+0x100
ROOT = PEER+0x200
CTX = PARAM
HANDLE = HUNT
NODE = PEER
GEOMETRY = SPEC
GLYPH = VT
LIMIT = 20
FONT = ARENA+0x1000
HEAD = ARENA+0x2000
ROWS = ARENA+0x3000
PAGES = ARENA+0x4000


def words(*items):
    return b"".join(map(u32,items))


def obj(i):
    return CHILD+64*i


def leaf(i):
    return DATA+256*i


def pool(i):
    return SYS+0x400+0x400*i


def item(i,j):
    if i==0:
        return obj(j)
    if i==1:
        return leaf(j)
    return HUNTERS+i*4096+256*j


class Typeset(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(service=SERVICE,primary=0x7a,alternate=0x31)
        for name,raw in (("fixed",f32(16,24)),("names",words(65538,4)),
                         ("global",words(3,7)),("blank",words(0,0)),("handlers",bytes(16))):
            require(self.end<=r[name]<ARENA,"Data segment")
            if r[name]>=self.after:
                self.data(r[name],len(raw))
            self.uc.mem_write(r[name],raw)
        self.data(r["sine"],0x4000)
        self.put(HANDLE,words(OWNER,NODE))
        self.put(GEOMETRY,f32(1,2,3))
        self.put(GEOMETRY+12,f32(4,5)+u32(0x33))
        self.put(GLYPH,h16(65)+h16(66)+h16(0))
        self.put(SERVICE+0xdc,u32(FONT)*256)
        self.put(FONT+100,u32(HEAD)+glyph(0,255,5,7,6,10,4))
        self.put(FONT+136,f32(1/16,1/128,1,0,2,1))
        self.put(HEAD,words(0,3,4,2,1,16)+f32(1/16)+words(ROWS,PAGES))
        self.put(ROWS,glyph(32,0,1,2,9,3,7)+glyph(65,0,31,7,9,16,7)+
                 glyph(66,1,40,1023,16,18,14)+glyph(0xff1f,5,5,7,6,10,4))
        for i in range(2):
            self.put(PAGES+36*i,bytes(12)+f32(1/(64+64*i),1/(128+128*i),2,0,1,1))
        for i in range(6):
            self.put(TABLE+4*i,u32(pool(i)))

    def reset(self,mask=0):
        for p,n in ((OWNER,0x1000),(NODE,0x400),(STATE,0x200),(CTX,0x200),
                    (CHILD,64*LIMIT),(DATA,256*LIMIT),(OUT,0x1000)):
            self.put(p,bytes(n))
        self.put(OWNER+20,u32(TABLE))
        self.put(NODE+8,u32(STATE))
        self.put(NODE+20,u32(ROOT))
        self.put(ROOT+8,u32(OUT))
        self.put(ROOT+16,h16(0x0701))
        self.put(STATE+8,f32(16,20))
        self.put(STATE+0x18,f32(1,2,3))
        self.put(STATE+0x30,f32(100,40))
        self.put(STATE+0x38,words(0x1234,0x3322,0x55,0x6611))
        self.put(STATE+0x50,words(0x4040,0x5050))
        self.put(STATE+0x5c,u32((mask<<24)+0x29100))
        self.put(STATE+0x60,words(0x800,0x101,0x102))
        for i in range(6):
            self.put(pool(i)+8,words(LIMIT,0,pool(i)+0x80))
            self.put(pool(i)+0x80,words(*(item(i,j) for j in range(LIMIT))))

    def resize(self,n):
        self.put(STATE+0x74,u32(n))
        return self.call(18899,NODE,OWNER,allow=CHAIN)

    def check(self,n):
        require(self.word(STATE+0x70)==n and self.word(ROOT+0x20)==(obj(0) if n else 0),
                "Declared count and head")
        for k in range(2):
            require(self.word(pool(k)+12)==n,"Paired pool cursors")
        for i in range(n):
            require(self.word(obj(i)+8)==leaf(i) and self.get(obj(i)+0x14,12)==words(
                obj(i+1) if i+1<n else 0,obj(i-1) if i else 0,ROOT),"Doubly linked child")


CHAIN = ((OWNER,0x100),(NODE,0x400),(STATE,0x100),(CHILD,LIMIT*64),(DATA,LIMIT*256),
         (SYS,0x2000),(OUT,0x1000),(CTX,0x200))


def chains(m):
    for mask in (0,3,15):
        for tag in (0,1,7,255):
            m.reset(mask)
            require(m.call(18903,TABLE,STATE,tag,allow=CHAIN)==obj(0),"Descriptor allocation")
            require(m.get(obj(0),19)==words(65538,4,leaf(0),0)+bytes([0,tag,0])
                    and m.get(leaf(0)+0x50,12)==words(0x5050,0x4040,0x02)
                    and m.word(leaf(0)+0x60)==0x400 and m.get(leaf(0),12)==words(0x800,0x101,0x102)
                    and m.get(leaf(0)+0x28,8)==f32(16,24),"Initialized glyph")
    for start,end in product(range(7),repeat=2):
        m.reset()
        require(m.resize(start)==int(start!=0),"Initial pool result")
        m.check(start)
        changed = m.resize(end)
        require(changed==int(start!=end),"Resize result")
        m.check(end)
        for k in (0,1):
            for j in range(end,start):
                require(m.word(pool(k)+128+4*j)==item(k,j),"Suffix release")
    for role,position,side in product(range(6),range(3),(False,True)):
        m.reset()
        m.resize(3)
        key = obj(position)
        m.put(key+0x10,bytes([role]))
        if side:
            m.call(18947,OWNER,key,allow=CHAIN)
            require(m.summary.pop(18947)==1,"Existing companion control")
        dest = (1,3,4,5,2,None)[role]
        if dest is not None and dest>1:
            m.put(pool(dest)+12,u32(1))
        m.call(18934,OWNER,key,allow=CHAIN)
        left = [obj(j) for j in range(3) if j!=position]
        require(m.word(ROOT+32)==left[0] and m.word(left[0]+20)==left[1] and
                m.word(left[1]+24)==left[0] and m.word(left[0]+24)==m.word(left[1]+20)==0 and
                m.word(pool(0)+12)==2 and m.word(pool(0)+0x88)==key,"Unlink and release")
        require(m.word(OWNER+12)==m.word(OWNER+16)==m.word(key+12)==0,"Companion unlink")
        if dest is not None:
            slot = 2 if dest==1 else 0
            require(m.word(pool(dest)+12)==slot and m.word(pool(dest)+128+4*slot)==leaf(position),
                    "Typed data release")
        else:
            require(m.word(pool(1)+12)==3,"Unknown type")


def requests(m):
    for mask,size,n in product((0,1,5,15),(4,16),(0,1,2)):
        m.reset(mask)
        m.put(GEOMETRY+12,f32(size,5))
        code = m.call(18859,HANDLE,GLYPH,n,GEOMETRY,
                      stack=(GEOMETRY+12,GEOMETRY+20,CTX),allow=CHAIN)
        require(code==1 and m.get(STATE+8,16)==f32(size,5,0,0) and
                m.get(STATE+0x18,12)==f32(1,2,3) and m.get(STATE+0x30,8)==f32(400,240) and
                m.get(STATE+0x38,16)==words(0x33,0x7a,0x7a,0x31) and
                m.word(STATE+0x5c)==0x20000000,"Request defaults")
        m.check(n)
        if n:
            require(m.get(OUT,12)==f32(1,2,3) and m.get(CTX+0x18,8)==f32(400,240) and
                    m.word(CTX+0x50)==obj(n-1) and m.word(CTX+0x4c)==0 and
                    m.get(CTX+0x58,8)==words(n,n),"Live expansion")
            for i in range(n):
                require(m.word(leaf(i)+4)==0x80000000+i and
                        m.get(leaf(i)+0x40,16)==u32(0x7a)*4,"Leaf identity")
    for mask,index in product(range(16),(0,2,15)):
        m.reset(mask)
        m.put(STATE+0x5c,u32(mask<<24|index<<8))
        copies = 1+mask.bit_count()
        for n in (2,1,2):
            require(m.call(18912,NODE,OWNER,GLYPH,n,stack=(CTX,),allow=CHAIN)==1,"Text update")
            m.check(n*copies)
            require(m.word(STATE+0x6c)==n and m.word(STATE+0x74)==n*copies and
                    m.word(CTX+0x64)==index and m.word(OWNER+0x40)>>31,"Copy count")
            for k in range(n*copies):
                require(m.word(leaf(k)+4)==0x80000000|index<<24|k//copies,"Font and page")
        for ptr,count in ((GLYPH,0),(GLYPH+4,1)):
            require(m.call(18912,NODE,OWNER,ptr,count,stack=(CTX,),allow=CHAIN)==1,"Empty input")
            m.check(0)
            require(m.word(STATE+0x6c)==2 and m.word(STATE+0x74)==0,"Preserved logical count")
    for result,available in product((0,1,2),(False,True)):
        m.reset()
        m.put(ROOT+12,u32(ROSTER if available else 0))
        m.put(ROSTER+18,b"\0")
        value = m.call(18912,NODE,OWNER,GLYPH,1,stack=(CTX,),allow=CHAIN+((ROSTER+18,1),),
                       stubs={m.r[18899]:zero,m.r[18900]:const(result),m.r[18947]:zero})
        require(value==result and bool(m.word(OWNER+64)&0x80000000)==bool(result&1) and
                len(m.events_of(18947))==int(not available and not result&1) and
                m.get(ROSTER+18,1)==bytes([3 if available and not result&1 else 0]),
                "Combined result bit")


def layout(m):
    for mode,slot,x,y in product(range(6),(0,2),(15.5,16,16.5),(16,20)):
        m.reset()
        m.put(STATE+8,f32(x,y))
        m.put(STATE+0x5c,u32(mode|slot<<8))
        m.put(CTX+0x48,words(STATE,obj(0)))
        m.call(18901,CTX,allow=CHAIN)
        require(m.get(CTX+0x18,16)==f32(100,40,3,7) and
                m.get(CTX+0x38,8)==f32(x,y) and m.get(CTX+0x40,8)==words(0x3322,0x55) and
                m.get(CTX+0x64,16)==words(slot,1,mode,mode)
                and m.word(STATE+0x60)==(0x800 if int(x)==int(y)==16 else 0x100),
                "Layout inputs and metric check")
    for mask,mode,count in product((0,3,15),range(6),(1,2)):
        m.reset(mask)
        m.put(STATE+0x5c,u32(mask<<24|mode))
        n = count*(1+mask.bit_count())
        m.resize(n)
        require(m.call(18900,NODE,GLYPH,count,CTX,allow=CHAIN)==1,"Prepare characters")
        require(m.get(OUT,16)==f32(1,2,3,0) and m.word(OUT+0x18)==0x1234 and
                m.word(CTX+0x48)==STATE and m.word(CTX+0x50)==obj(n-1) and
                m.word(CTX+0x4c)==0 and m.get(CTX+0x74,1)==b"\x01" and
                all(m.word(leaf(j)+0x58)&128 for j in range(n)),"Prepared chain")


REQUEST = QUEST
COMMAND = HUNTERS
WORK = REQUEST+0x80
SLOT = ROSTER+0x100
EXTRA = CHAIN+((REQUEST,0x140),)


def commands(m):
    def begin(mask=0,mode=0):
        m.reset(mask)
        m.put(STATE+0x5c,u32(mask<<24|mode))
        m.resize(2*(1+mask.bit_count()))
        m.put(REQUEST,bytes(0x140))
        m.put(REQUEST+4,words(NODE,OWNER,ROSTER))
        m.put(REQUEST+0x2c,words(GLYPH,GLYPH+2))
        m.put(REQUEST+0x4c,words(1,1))
        m.put(ROSTER+0x64,u32(SLOT))
        m.put(SLOT+28,u32(SLOT+128))
        m.put(SLOT+128,words(GLYPH,0,1,GLYPH+2,0,1))
        m.put(WORK+0x48,words(STATE,obj(0),obj(0),obj(0)))
        m.put(WORK+0x74,u32(1))
        m.call(18901,WORK,allow=EXTRA)
    def script(*cmds):
        m.put(COMMAND,b"".join(words(k,v,0,0) for k,v in cmds+((22,0),)))
    def work():
        return m.call(18902,REQUEST,COMMAND,WORK,allow=EXTRA)
    undo = 1<<30
    for tag,value in ((3,5),(4,0x41000000),(5,0x9988)):
        begin()
        dst,n,src = {3:(0x64,4,0x11c),4:(0x28,24,0xfc),5:(0x40,4,0x114)}[tag]
        initial = m.get(WORK+dst,n)
        script((tag,value))
        require(work()==0 and m.get(REQUEST+src,n)==initial,"Saved style values")
        if tag==4:
            require(m.get(WORK+dst,24)==f32(0,0,8,8,8,8),"Six layout words")
        else:
            require(m.word(WORK+dst)==value,"Changed style")
        script((tag|undo,0))
        work()
        require(m.get(WORK+dst,n)==initial,"Restored style")
        if tag==5:
            require(m.word(WORK+0x44)==m.word(WORK+0x40),"Common tint after restore")
    for tag,v in ((16,4),(17,0),(18,1)):
        begin()
        script((tag,0),(11,0),(2,0))
        require(work()==0 and m.word(WORK+0x70)==v and m.word(REQUEST+0x128)==COMMAND+16
                and m.word(WORK+0x58)==0,"Stop on line transition")
    for tag,key in product((20,21),(0,1)):
        begin()
        script((tag,0),(1,0),(0,0),(1,1))
        m.put(REQUEST+(0x24 if tag==20 else 0x28),u32(key))
        require(work()==1 and m.word(leaf(0)+4)==0x80000000|key
                and m.word(WORK+0x58)==1,"Conditional literal")
    for first,second in product((0,1),repeat=2):
        begin()
        script((2,0),(2,0))
        m.put(REQUEST+0x4c,words(first,second))
        require(work()==int(first+second>0) and m.word(WORK+0x58)==first+second,
                "Empty replacement")
        if first+second:
            require(m.word(leaf(0)+4)==0x80000000|int(not first),"Skip empty input")
    for mode,mask,opt in product(range(6),(0,1,5,15),(0,1)):
        begin(mask,mode)
        script((1,0),(1,1))
        m.put(REQUEST+0xf4,u32(opt))
        m.call(18897,REQUEST,COMMAND,allow=EXTRA)
        require(m.word(STATE+0x6c)==2 and m.word(STATE+0x74)==2*(1+mask.bit_count()) and
                m.word(REQUEST+0x124)==(0 if opt else COMMAND) and
                m.word(WORK+0x4c)==(0 if opt else obj(0)) and m.word(OWNER+64)>>31,
                "Finish indexed request")
    for count in (1,2):
        begin()
        require(m.call(18904,REQUEST,GLYPH,count,allow=EXTRA)==1 and
                m.r[18905] in m.trace and m.word(WORK+0x58)==count,"Embedded workspace")


def bindings(m):
    m.put(CTX,u32(HUNT))
    m.put(HUNT+0x1c,u32(GLYPH))
    m.put(GLYPH,bytes(256))
    for channel,index,kind in product(range(5),(0,1,3),range(3)):
        m.put(CTX+12,u32(channel<<29))
        m.put(OUT+0x24,u32(index<<1))
        key = m.word(m.r["keys"]+4*channel)&4095
        require(key==391+max(0,channel-1),"Controlled HUD slots")
        slot = OWNER+0x210+4*key
        selected = GLYPH+index*64
        m.put(OWNER+0x188,u32(0x20))
        m.put(slot,u32((0,selected,selected+7)[kind]))
        m.call(18971,OUT,OWNER,CTX,allow=((slot,4),(OWNER+0x188,4)))
        require(m.word(slot)==(selected+7 if kind==2 else selected)
                and m.word(OWNER+0x188)==0x20+int(kind==0)
                and bool(m.writes)==(kind==0),"Compare ignoring low nibble")
    m.put(HUNT+0x1c,u32(0))
    m.put(OUT+0x24,u32(0))
    m.put(OWNER+0x10,u32(ROSTER))
    for channel in range(5):
        m.put(CTX+12,u32(channel<<29))
        key = m.word(m.r["keys"]+4*channel)&4095
        slot = OWNER+0x210+4*key
        m.put(ROSTER+8*key,u32(leaf(channel)))
        m.put(slot,u32(0))
        m.call(18971,OUT,OWNER,CTX,allow=((slot,4),(OWNER+0x188,4)))
        require(m.word(slot)==leaf(channel),"Fallback pointer")
    m.put(HUNT+0x1c,u32(GLYPH))
    m.put(OWNER+0xe0,f32(11,13,17))
    for angle,control,flags in product((0,16,-80.5,2048.75),range(6),(0,1,2,3)):
        m.put(GLYPH,bytes([0xa5])*256)
        m.put(CTX+12,u32(flags<<28))
        m.put(OUT,f32(2,3,5,0,4,7)+words(0xff00ff00)+f32(angle)+words(0x5678,control))
        index = (-int(angle)>>4)&4095
        m.uc.mem_write(m.r["sine"]+index*4,f32(.25))
        m.uc.mem_write(m.r["sine"]+((index+1024)&4095)*4,f32(.5))
        dest = GLYPH+64*(control>>1)
        m.call(18972,OUT,OWNER,CTX,allow=((dest,64),))
        a,b,c,d = (2,1.75,-1,3.5) if control&1 else (0,0,0,0)
        x,y,z = (13,16,22) if flags==3 else (2,3,5)
        expected = f32(a,b,0,x,c,d,0,y)+words(0x5678,0x5678)+f32(z,1,0,1,0,1)
        require(m.get(dest,64)==expected,"Header, offsets, packed word and tint")


def paired(m):
    for mask,count,wanted,with_parent in product((0,1,5,15),(0,1,3,8),(0,1,3),(0,1)):
        m.reset(mask)
        m.resize(count)
        m.put(STATE+0x6c,u32(wanted))
        m.put(HANDLE+0x40,words(0,with_parent<<11))
        m.put(HUNT+0x180+0x1c,u32(GLYPH))
        m.put(CTX,u32(HUNT+0x180))
        m.put(ROOT+0x10,u32(0x100))
        m.put(OUT+0x24,u32(0))
        for i in range(count):
            m.put(leaf(i)+0x58,u32(i<<8))
        m.call(18933,HANDLE,OWNER,CTX,NODE,allow=CHAIN+((GLYPH,64),(HANDLE+0x40,2),
               (OWNER+0x188,4),(OWNER+0x1b8,4),(OWNER+0x82c,4)),
               stubs=m.stubs_for(18924,18968,18953))
        n = min(count,wanted*(1+mask.bit_count()))
        require([v[0] for v in m.events_of(18953)]==[leaf(k)+16 for k in range(n)] and
                m.word(HANDLE+0x40)==n and m.word(CTX+0x20)==n and
                m.word(CTX+12)==(with_parent<<28 if count else 0),"Bounded record calls")


DRAW = ARENA+0x100000
FALLBACK = DRAW+0x9000
STREAM = FALLBACK+0x2000
MAP = STREAM+0x3000
CTRL = MAP+0x4000
ARGS = CTRL+0x100
TARGET = ARGS+0x100
KEYS = TARGET+0x200
BUFF = KEYS+0x400
CONST = BUFF+0x1000


def defaults(m):
    # None of the three measured views may alias each other.
    r = m.r
    m.data(r["sine"],0x8400)
    for page in {r[k]&~4095 for k in ("zero","blank")}:
        require(m.end<=page and page+4096<=m.after,"Read-only image data")
        m.uc.mem_protect(page,4096,m.lib.UC_PROT_READ|m.lib.UC_PROT_WRITE)
    m.budget,m.seconds = 500000,8
    m.call(24717,allow=((r["sine"],0x8400),(r["zero"],32),(r["blank"],48)))
    require(m.summary.pop(24717)==1 and m.get(r["blank"],16)==f32(0,0,1,1),
            "Native defaults")
    m.budget,m.seconds = 30000,2
    m.globals(fallback=FALLBACK,attr1=47,attr2=55)
    m.put(FALLBACK+0x338,words(FALLBACK+512,0,FALLBACK+768))
    m.put(PAGES+8,u32(FALLBACK+1024))
    m.put(PAGES+36+8,u32(FALLBACK+1152))
    m.put(GLYPH,h16(65)+h16(66)+h16(0))
    m.put(HANDLE,words(OWNER,NODE))


def draw_setup(m):
    m.put(DRAW,bytes(0x7000))
    m.put(DRAW+16,words(MAP,STREAM,STREAM+4096))
    m.put(DRAW+52,words(KEYS,0))
    m.put(DRAW+0x1b8,u32(11))
    m.put(DRAW+0x1c0,u32(3))
    m.put(DRAW+0x1c8,words(7,11,12,13,14))
    m.put(CTRL,bytes(0x2000))
    m.put(TARGET+24,words(BUFF,CONST))
    m.put(TARGET+48,u32(80))
    m.put(ARGS,u32(TARGET))
    m.put(GEOMETRY+12,f32(16,16))


def native_chain(m):
    defaults(m)
    r = m.r
    for kind,count in product((0,1,2),(1,2)):
        m.reset()
        draw_setup(m)
        factors = ((1,1),(0,0),(2,3))[kind]
        if kind:
            m.uc.mem_write(r["fixed"],f32(*factors))
        m.call(18859,HANDLE,GLYPH,count,GEOMETRY,
               stack=(GEOMETRY+12,GEOMETRY+20,CTX),allow=CHAIN)
        require(not m.events and m.word(ROOT+32)==obj(0) and m.word(obj(0)+8)==leaf(0)
                and m.get(STATE+0x30,8)==f32(400,240),"Window and node")
        m.call(18933,CTRL,DRAW,ARGS,NODE,allow=((CTRL,0x2000),(DRAW,0x7000),
               (STREAM,0x1000),(DATA,0x1000),*((FALLBACK+k,4) for k in (0x304,0x404,0x484))),
               stubs=m.stubs_for(11687,11710))
        require(m.word(CTRL+64)==m.word(DRAW+56)==count and
                m.get(ARGS+28,8)==words(1,0),"One span per page change")
        for i in range(count):
            require(m.word(leaf(i)+0x58)==128 and m.get(leaf(i)+40,8)==f32(*factors),
                    "No ordinal seeding in this control")
        # A descriptor pool with no ordinals sends both writes to record zero.
        x,y = factors
        require(m.get(BUFF,8)==m.get(leaf(count-1)+16,8) and
                m.get(BUFF+24,8)==f32((9 if count==1 else 16)*x,20*y) and
                m.get(BUFF+80,80)==bytes(80),"Last write wins at ordinal zero")


def survey(images):
    return measure(images,lookup,STARTS,Typeset,
                   (chains,requests,layout,commands,bindings,paired,native_chain))
