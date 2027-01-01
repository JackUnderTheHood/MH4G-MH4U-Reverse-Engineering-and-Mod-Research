"""Test glyph packing from native layout leaves through CPU render-record construction."""
from __future__ import annotations
from itertools import product

from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from glyph_probes import (PAGE,HEAD,FONT,MGR,CHAIN,link,leaf,Font,LAYOUT,TEXT,TMP,STYLE,LEAF,ARENA,words,u32,pack,floats,near,lookup as fonts)
from stock_flow import REGIONS,BASE

QUADS = ARENA+0x100000
PARAMS = QUADS+0x1000
TARGET = PARAMS+0x1000
BUFFER = TARGET+0x1000


def lookup(images):
    rows = fonts(images)
    more = recover(images,{18953:(0,0x188),18923:(0,0x100)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(more[reg])
        targets(im,r,((18953,236,18954),(18953,300,18955),(18923,0x164,18953),(18923,240,18924),
                      (18923,0x154,18968),(18924,32,11710),(18924,84,11669),(18924,244,11709),
                      (18968,48,19045),(18968,244,19045),(18968,516,11687)))
        r["table"] = load_word(im,r[18953]+0x188)
        r["fixed"] = load_word(im,r[18953]+0x18C)
    return rows


CTX = BUFFER+0x2000
MAP = CTX+0x8000
DEFAULT = MAP+0x8000
CACHE = DEFAULT+0x1000
KEY = CACHE+0x3000
OP = KEY+0x2000


class Letter(Font):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.budget = 120000
        self.uc.mem_map(r["table"]&~4095,0x6000,self.lib.UC_PROT_READ)
        self.uc.mem_write(r["table"],words(*(0x110000+i for i in range(4096))))
        self.bind(r["fixed"],0)
        self.bind(r["fixed"]+4,0)
        self.bind(self.word(r[18968]+0x460),DEFAULT)
        self.bind(self.word(r[18968]+0x464),47)
        self.bind(self.word(r[18968]+0x468),55)
        self.bind(self.word(r[18968]+0x480),0)
        self.services.update({r[11687]:lambda *_:0,r[11710]:lambda *_:0})

    def base(self):
        self.put(CTX,bytes(0x7000))
        self.put(CTX+16,words(MAP,OP,OP+4096))
        self.put(CTX+52,words(KEY,0))
        self.put(CTX+0x1B8,u32(11))
        self.put(CTX+0x1C0,u32(3))
        self.put(CTX+0x1C8,words(7,11,12,13,14))
        self.put(LEAF,bytes(4096))
        self.put(BUFFER,bytes(4096))
        self.put(PARAMS,bytes(0x100))
        self.put(TARGET,bytes(0x100))
        self.put(TARGET+24,u32(BUFFER))
        self.put(TARGET+48,u32(80))
        self.put(PARAMS,u32(TARGET))
        self.put(DEFAULT+0x338,words(CACHE+512,0,CACHE+768))
        self.put(MGR+0xDC+8,u32(FONT))
        self.put(PAGE+8,u32(CACHE))
        self.put(FONT+132,u32(CACHE+128))


def feed(m,ks=(65,65,66),mask=0,layer=1,skip=()):
    m.base()
    m.prepare(ks,mask)
    m.call(18905,LAYOUT,TEXT,len(ks))
    n = len(ks)*(1+(mask>>24&15).bit_count())
    for i in range(n):
        p = leaf(i)
        m.put(link(i)+16,u32(layer<<8))
        m.put(p+40,pack(1,1))
        m.put(p+88,u32((m.word(p+88)&255)|(i+sum(i>=v for v in skip))<<8))
    m.put(link(n-1)+20,u32(0))
    m.put(STYLE,bytes(128))
    m.call(18923,STYLE,CTX,PARAMS,CHAIN)
    return n

def uv(mode,x,y,w,h):
    variants = ((x,y,w,0,0,h),(x+w,y,-w,0,0,h),(x,y+h,w,0,0,-h),
                (x,y+h,0,-h,w,0),(x+w,y+h,-w,0,0,-h),(x+w,y,0,h,-w,0))
    return variants[mode] if mode<len(variants) else None


def extents(mode,w,h):
    if mode>8:
        return None
    x,y = divmod(mode,3)
    return -w*x/2,-h*y/2,w*(2-x)/2,h*(2-y)/2


def directions(m):
    for shape in ((3,5,11,17),(-2,.25,7,15),(29,49,-1,2)):
        m.put(STYLE,pack(*shape))
        for mode in range(16):
            m.put(TMP,b"K"*28)
            m.run(18954,m.r[18954],TMP,TMP+8,TMP+16,STYLE,stack=(STYLE+8,mode))
            want = uv(mode,*shape)
            require(m.get(TMP+24,4)==b"K"*4 and (near(floats(m.get(TMP,24)),want)
                    if want else m.get(TMP,24)==b"K"*24),"Texture axes")
            m.put(TMP,b"K"*20)
            m.call(18955,TMP,STYLE+8,mode)
            want = extents(mode,*shape[2:])
            require(m.get(TMP+16,4)==b"K"*4 and (near(floats(m.get(TMP,16)),want)
                    if want else m.get(TMP,16)==b"K"*16),"Glyph anchor")
    for code,tag,angle in product(range(16),range(16),(-47.25,31.5)):
        m.base()
        flags = code|((code%6)<<4)|(128 if angle>0 else 0)|(2<<8)
        m.put(LEAF,pack(9,7,5,99,8,10,2,3,3,5,11,17)+words(101,102,103,104)+pack(angle,35.5)+u32(flags))
        m.put(CTX+224,pack(100,-10,1))
        m.put(PARAMS+12,u32(tag<<28))
        m.put(BUFFER+156,b"K"*88)
        m.call(18953,LEAF,CTX,PARAMS)
        p = BUFFER+160
        loc = (109,-3,6) if tag==1 else (9,7,5)
        size = extents(code,16,30) if angle>0 else (0,0,0,0)
        slot = ((-int(angle))>>4)&4095
        require(m.get(p-4,4)==m.get(p+80,4)==b"K"*4 and near(floats(m.get(p,16)),(*loc,35.5))
                and m.get(p+32,16)==words(101,102,103,104) and
                near(floats(m.get(p+48,24)),uv(code%6,3,5,11,17)) and
                m.get(p+72,8)==words(0x110000+((slot+1024)&4095),0x110000+slot),"Output record")
        require(near(floats(m.get(p+16,16)),size) if size else m.get(p+16,16)==b"K"*16,
                "Output bounds")

    for mode,stride,anchor in product(range(8),(80,96,128),(0,1,4,8,9)):
        m.base()
        m.bind(m.r["fixed"],0x40800000)
        m.bind(m.r["fixed"]+4,0xBF800000)
        m.put(TARGET+48,u32(stride))
        m.put(LEAF+16,pack(8,10,2,3,3,5,11,17))
        flags = anchor|mode<<4|128|2<<8
        m.put(LEAF+72,u32(flags))
        p = BUFFER+2*stride
        m.put(BUFFER,b"K"*512)
        m.call(18953,LEAF,CTX,PARAMS)
        want = extents(anchor,16,30)
        require(m.get(BUFFER,2*stride)==b"K"*(2*stride) and
                m.get(p+80,432-2*stride)==b"K"*(432-2*stride),"Record stride")
        require(m.get(p+16,16)==(pack(*want) if want else b"K"*16) or
                (want and near(floats(m.get(p+16,16)),want)),"Selected anchors")
        if mode>=6:
            require(m.get(p+48,24)==b"K"*24,"Unsupported orientation")
        m.put(LEAF+72,u32(flags^128))
        m.call(18953,LEAF,CTX,PARAMS)
        require(m.get(p+16,16)==pack(4,-1,4,-1),"Two fixed pairs")
    m.bind(m.r["fixed"],0)
    m.bind(m.r["fixed"]+4,0)


def pages(m):
    for flagged,channel,index,provide in product((False,True),(0,1),range(3),range(2)):
        m.base()
        m.put(PARAMS+4,words(TMP,2))
        m.put(TMP,words(TMP+128,TMP+512))
        m.put(TMP+128+208,u32(CACHE))
        m.put(TMP+512+208,u32(0))
        m.put(MGR+0xDC+8,u32(FONT if provide else 0))
        if not provide:
            m.put(TMP,words(0,0))
        m.put(CACHE,bytes(1024))
        key = (0x82000000 if flagged else 0)|index
        m.put(LEAF,words(0,key if not channel else 4,key if channel else 4))
        m.call(18968,LEAF,CTX,PARAMS)
        fallback = CACHE+512+channel*256
        first = CACHE if not index and provide else CACHE+128 if flagged and provide and index==2 else fallback
        require(m.word(CTX+0x8EC+4*channel)==first and m.word(first+4)==102 and m.word(CTX+0x188)&1
                and m.get(PARAMS+20,8)==m.get(LEAF+4,8),"Glyph or ordinary texture lookup")
        m.put(first+4,u32(101))
        m.put(CTX+0x188,u32(0))
        m.call(18968,LEAF,CTX,PARAMS)
        require(not m.word(CTX+0x188) and m.word(first+4)==101,"Unchanged page")


def chain(m):
    for ks in product((65,66),repeat=4):
        for gap in ((),(1,),(2,),(3,),(1,3)):
            feed(m,ks,skip=gap)
            groups = []
            for j,key in enumerate(ks):
                pos = j+sum(j>=i for i in gap)
                if not j or j in gap or key!=ks[j-1]:
                    groups.append([0,pos])
                groups[-1][0] += 1
                require(m.get(BUFFER+pos*80,8)==m.get(leaf(j)+16,8),"Ordinal and placement")
            require(m.word(CTX+56)==len(groups) and m.word(STYLE+64)==len(ks) and
                    m.word(PARAMS+32)==0,"List flush")
            for i,(count,start) in enumerate(groups):
                p = OP+i*32
                require(m.get(KEY+i*8,8)==words(11<<27|24,p) and
                        m.get(p,28)==words(3<<28,14,11,12,13,count,start),"Packed draw group")
    for mask in range(16):
        n = feed(m,(65,65),mask<<24)
        require(m.word(STYLE+64)==n and m.word(PARAMS+28)==n and not m.word(PARAMS+32),
                "Outline group consumption")
        offset = 0
        for i in range(m.word(CTX+56)):
            p = m.word(KEY+8*i+4)
            require(m.word(p+24)==offset,"Contiguous outline groups")
            offset += m.word(p+20)
        require(offset==n and m.word(CTX+56)==(4 if mask else 1),"Order changes")
    for layer,mask in product(range(8),(0,1,5,15)):
        n = feed(m,(65,65,66),mask<<24,layer)
        spans = [m.word(m.word(KEY+8*i+4)+20) for i in range(m.word(CTX+56))]
        expected = ([1,mask.bit_count()]*3 if mask else [2,1]) if layer==1 else [1]*n
        require(spans==expected and m.word(leaf(0))==0x22|((layer-1)&7)<<29 and
                m.word(PARAMS+12)==m.word(leaf(0)),"Layer and ordering changes")
    for bits,expected in ((0,0),(8,0),(16,0),(24,8),(64,64),(88,88)):
        m.put(CTX+76,u32(bits))
        m.call(11709,CTX)
        require(m.word(CTX+76)==expected,"Clear transient mode")
    for start,count,bits in product((0,77),(0,2,17),(0,8,16,64)):
        m.base()
        m.put(PARAMS+28,words(start,count))
        m.put(CTX+76,u32(bits))
        m.call(18924,STYLE,CTX,PARAMS)
        good = count and not bits&0x50
        require(m.get(PARAMS+28,8)==words(start+count,0) and m.word(CTX+56)==int(bool(good))
                and m.word(CTX+20)==OP+32*int(bool(good)),"Suppressed span")
        if good:
            require(m.get(OP+20,8)==words(count,start),"Emitted span")


def survey(images):
    rows = lookup(images)
    result = {}
    for reg,r in rows.items():
        m = Letter(images[reg],reg,r)
        directions(m)
        pages(m)
        chain(m)
        counts = {i:n for i,n in m.summary.items() if i!=18905}
        require(all(counts.values()) and (not result or result==counts),"Glyph records")
        result = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in result.items()}
