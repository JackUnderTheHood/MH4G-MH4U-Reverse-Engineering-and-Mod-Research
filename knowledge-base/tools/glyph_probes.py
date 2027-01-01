"""Compare native text lookup, spacing, linked leaves and line changes on controlled font data."""
from __future__ import annotations

import struct
from itertools import product

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover,targets
from native_index import require
from pose_probes import pack,floats,near
from replay_native import ARENA,u32
from stock_flow import REGIONS

MGR,FONT,HEAD,PAGE,MEASURE,TEXT,TMP,STYLE,LAYOUT = (ARENA+0x1000*i for i in range(1,10))
CHAIN,LEAF,ROWS = ARENA+0x10000,ARENA+0x20000,ARENA+0x50000


def words(*args):
    return struct.pack("<%dI"%len(args),*args)


def units(*args):
    return struct.pack("<%dH"%len(args),*args)


def lookup(images):
    rows = recover(images,{24103:(0,0xBC),18905:(0,0x340),19046:(0,60),2481:(0,0xB0)})
    for g,r in rows.items():
        im = images[g]
        targets(im,r,((24103,24,2097),(24103,56,21076),(24103,88,23228),(24103,180,21076),
                      (18905,52,19045),(18905,100,21076),(18905,132,23228),(18905,264,18906),
                      (18905,0x2BC,18956),(18905,0x2C8,18969),(18905,0x54C,24289),
                      (18906,132,18898),(18898,92,24289),(18898,148,24289),(19046,32,21153)))
        r[21152] = tail(im,r[19046]+60)
        r["manager"] = load_word(im,r[18905]+0x3D8)
        r["blank"] = load_word(im,r[18905]+0x7B4)
    return rows


def glyph(key,page,x,y,w,h,advance):
    return words(key,page|x<<8|y<<20,w|h<<12|0xA3000000,advance|0xBEEF0000,0xFF005544)


def leaf(n):
    return LEAF+128*n


def link(n):
    return CHAIN+24*n


class Font(Batch):
    def __init__(self,im,reg,r):
        super().__init__(im,reg)
        self.r = r
        self.bind(r["manager"],MGR)
        self.bind(r["blank"],0)
        self.bind(r["blank"]+4,0)
        self.services = {r[21152]:lambda *_:0,r[21153]:lambda *_:0}
        self.setup()

    def call(self,i,*args):
        return self.run(i,self.r[i],*args,stubs=self.services)

    def setup(self):
        self.put(FONT,bytes(160))
        self.put(FONT+100,u32(HEAD)+glyph(0,255,5,7,6,10,4))
        self.put(FONT+124,bytes(12)+pack(1/16,1/128,1,0,2,1))
        self.put(HEAD,words(0,3,4,2,1,16)+pack(1/16)+words(ROWS,PAGE))
        self.put(ROWS,glyph(32,0,1,2,9,3,7)+glyph(65,0,31,7,9,16,7)+
                 glyph(66,1,40,1023,16,18,14)+glyph(0xFF1F,5,5,7,6,10,4))
        for i in range(2):
            self.put(PAGE+36*i,bytes(12)+pack(1/(64+64*i),1/(128+128*i),2,0,1,1))
        self.put(MEASURE+12,u32(FONT))

    def prepare(self,keys,mask=0,horizontal=True,limit=64,index=2):
        self.put(MGR+0xDC+index*4,u32(FONT))
        self.put(TEXT,units(*keys,0))
        self.put(STYLE,bytes(160))
        self.put(STYLE+16,pack(1,2))
        self.put(STYLE+68,words(0xABCD)+pack(3,5))
        self.put(STYLE+88,words(0x11,mask,0x22))
        self.put(LAYOUT,bytes(128))
        self.put(LAYOUT,pack(2,3,2,3))
        self.put(LAYOUT+24,pack(256,512))
        self.put(LAYOUT+44,pack(13))
        self.put(LAYOUT+56,pack(8,13)+words(0x110011,0x220022,STYLE,CHAIN,0,CHAIN))
        self.put(LAYOUT+96,pack(.5)+words(index,0,0 if horizontal else 3,0,1))
        self.put(LEAF,b"\0"*(128*65))
        for k in range(limit):
            self.put(link(k),words(0,0,leaf(k),0,0,link(k+1) if k+1<limit else 0))

    def measure(self,keys,size=16,space=1):
        self.put(TEXT,units(*keys,0,0,0,0,0,0))
        self.put(MEASURE+24,pack(size))
        self.put(MEASURE+36,pack(space))
        self.call(24103,MEASURE,TEXT)
        return floats(u32(self.uc.reg_read(self.a.UC_ARM_REG_S0)))[0]


def decoding(m):
    for a,b in product((0,32,65,0xD7FF,0xD800,0xD8A5,0xDC00,0xDFFF,0xE000,0xFFFF),
                       (0,65,0xDC00,0xDC20,0xDFFF,0xFFFF)):
        m.put(TEXT,units(a,b,0))
        require(m.call(2097,TEXT)==(0 if not a else 1+bool(b)),"String length in units")
        combined = a&0xF800==0xD800
        p = m.call(21076,TEXT,TMP)
        key = 65536+((a&1023)<<10)+(b&1023) if combined else a
        require(p==TEXT+2+2*combined and m.word(TMP)==key,"One character")
    for n,idx in product(range(1,9),range(4)):
        keys = [32+k//2 for k in range(n)]
        m.put(HEAD+8,u32(n))
        m.put(ROWS,b"".join(glyph(key,i,0,0,9,16,7) for i,key in enumerate(keys)))
        lo,hi = 0,n-1
        key = 32+idx
        target = FONT+104
        while lo<=hi:
            mid = (lo+hi)//2
            if keys[mid]==key:
                target = ROWS+20*mid
                break
            if keys[mid]<key:
                lo = mid+1
            else:
                hi = mid-1
        require(m.call(23228,FONT,key)==target,"Repeated key")
        m.put(FONT+104,b"?"*20)
        require(m.call(2481,FONT,key)==FONT+104 and m.get(FONT+104,20)==m.get(target,20),"Default")
    m.setup()
    for i,k in enumerate((32,65,66,0xFF1F)):
        require(m.call(23228,FONT,k)==ROWS+20*i,"Matched glyph")
    for code in (0,10,64,0xFFFF,0x10000,0xFFFFFFFF):
        require(m.call(23228,FONT,code)==FONT+104,"Default pointer")
    for index,old,new in product((0,2,15),(0,FONT,FONT+256),(0,FONT,FONT+256)):
        p = MGR+220+4*index
        m.put(p-4,words(99,old,101))
        m.call(19046,MGR,index,new)
        expected = ([(m.r[21153],old)] if old else [])+([(m.r[21152],new)] if new else [])
        require(m.get(p-4,12)==words(99,new,101) and
                [row[:2] for row in m.events]==(expected if old!=new else []),"Font replacement")
        require(m.call(19045,MGR,index)==new,"Font selection")
    for size,space in product((8,14,16,24),(0,.75,1,-.25)):
        for sequence,advances in (((),()),((65,),(7,)),((66,65),(14,7)),((65,10,66),(7,14)),
                                  ((65,13,10,66),(7,14,4)),((65,13,66),(7,4)),((0xD83D,0xDE00),(4,4)),
                                  ((67,32,66,66),(4,7,14,14)),((0xD800,65,66),(4,14,4))):
            target = sum(advance*size/16+space for advance in advances)
            require(m.measure(sequence,size,space)==target,"Text width")


def copies(m):
    for i in range(16):
        for junk in (0,0x80000000,0x10F0FFFF):
            m.put(STYLE+92,u32((i<<24)|junk))
            require(m.call(24289,STYLE+8)==i.bit_count(),"Additional leaves")
        src = words(*range(i,i+18),0xBAA50000|17*i)
        m.put(LEAF,src)
        m.put(LEAF+128,b"K"*80)
        m.call(18956,LEAF+128,LEAF)
        require(m.get(LEAF+128,80)==src[:12]+bytes(4)+src[16:73]+b"K"*7,"Leaf body copy")
        m.put(LEAF+128,b"K"*16)
        m.call(18969,LEAF+128,LEAF)
        require(m.get(LEAF+128,16)==src[:12]+b"K"*4,"Leaf prefix copy")


def layout(m):
    for i,index,code in product(range(16),(0,2,15),(65,66,67)):
        m.prepare([code],i<<24,index=index)
        require(m.call(18905,LAYOUT,TEXT,1)==1,"Produce one glyph")
        x,w,h,page,uv = {65:(-3.75,5.5,17,0,(31/64,7/128,9/64,16/128)),
                          66:(-5.5,9,17,1,(40/128,1023/256,16/128,18/256)),
                          67:(-3,5,15,255,(5/16,7/128,6/16,10/128))}[code]
        colors = words(0x110011,0x110011,0x220022,0x220022)
        displacements = [v for k,v in enumerate(((3,5),(-3,5),(3,-5),(-3,-5))) if i&(1<<k)]
        n = len(displacements)
        for j,(dx,dy) in enumerate(displacements+[(0,0)]):
            p = leaf(j)
            require(m.word(p)==0x22 and m.word(p+4)==0x80000000|index<<24|page and
                    m.get(p+16,8)==pack(x+dx,-3+dy) and m.get(p+32,8)==pack(w,h) and
                    m.get(p+48,16)==pack(*uv) and m.get(p+64,16)==(colors if j==n else u32(0xABCD)*4)
                    and m.word(p+88)&0x80,"Leaf tag, origin, metrics or tint")
        require(m.word(LAYOUT+76)==link(n+1) and m.word(LAYOUT+80)==link(n) and
                m.get(LAYOUT+88,8)==words(1,1) and m.get(leaf(n+1),100)==bytes(100),"Glyph count")
    for mask,align in product((0,5,15),range(5)):
        m.prepare([65,66],mask<<24)
        m.call(18905,LAYOUT,TEXT,2)
        m.put(LAYOUT+112,u32(align))
        n = (1+mask.bit_count())*2
        before = [floats(m.get(leaf(j)+16,8)) for j in range(n)]
        m.call(18898,LAYOUT)
        change = -242.5 if align==1 else -121.25 if align in (2,4) else 0
        for j,(x,y) in enumerate(before):
            require(m.get(leaf(j)+16,8)==pack(x+change,y),"Alignment across all leaves")
    for mask,vertical in product((0,1,15),range(2)):
        m.prepare([65],mask<<24,not vertical)
        m.call(18905,LAYOUT,TEXT,1)
        x,y = ((-2,10) if vertical else (-3.75,-3))
        p = leaf(mask.bit_count())
        require(m.get(p+16,8)==pack(x,y) and m.get(p+32,8)==pack(9.5 if vertical else 5.5,17),
                "Vertical and horizontal extents")
        m.call(18906,LAYOUT)
        require(m.get(LAYOUT+8,8)==(pack(-7,3) if vertical else pack(2,18)) and m.word(LAYOUT+104)==1
                and not m.word(LAYOUT+92) and m.word(LAYOUT+84)==m.word(LAYOUT+76),"Next line")
    for mask,end in product((0,3,15),((10,),(13,),(13,10))):
        sequence = (65,*end,66)
        m.prepare(sequence,mask<<24)
        m.call(18905,LAYOUT,TEXT,len(sequence))
        require(m.get(LAYOUT+8,8)==pack(10,18) and m.word(LAYOUT+104)==1 and
                m.word(LAYOUT+88)==len(sequence) and m.word(LAYOUT+92)==1 and
                m.word(LAYOUT+76)==link(len(sequence)*(1+mask.bit_count())),"Break positions")
    for horizontal,enabled,copies in product((True,False),(0,1),(0,5,15)):
        start,step = (2,4.5) if horizontal else (3,15)
        for boundary,delta in product((1,2),(-.125,0,.125)):
            limit = start+step*boundary+delta
            stops = (2 if limit<start+step else int(limit<start+2*step)) if enabled else 0
            m.prepare((65,65),enabled<<29|copies<<24,horizontal)
            m.put(LAYOUT+(24 if horizontal else 28),pack(limit))
            require(m.call(18905,LAYOUT,TEXT,2)==1,"Wrap result")
            used = 1 if stops else 2
            pen = (2+step*used,3+15*stops) if horizontal else (2-9*stops,3+step*used)
            require(m.word(LAYOUT+104)==stops and m.word(LAYOUT+92)==used and
                    m.get(LAYOUT+8,8)==pack(*pen) and m.word(LAYOUT+88)==2 and
                    m.word(LAYOUT+76)==link(2*(1+copies.bit_count())),"Wrap direction and limit")
    for cap,requested in product((1,2,3),(0,1,2,3,5)):
        m.prepare([65,66,67],limit=cap)
        m.call(18905,LAYOUT,TEXT,requested)
        require(m.word(LAYOUT+88)==min(cap,requested,3),"Plain node limit")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Font(images[reg],reg,r)
        decoding(m)
        copies(m)
        layout(m)
        counts = {i:n for i,n in m.summary.items() if i!=2481}
        require(all(counts.values()) and (not out or out==counts),"Text coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
