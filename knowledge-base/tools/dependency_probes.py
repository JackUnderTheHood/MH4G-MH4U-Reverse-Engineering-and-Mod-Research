"""Distinguish list read success, typed lookups, per-row status and lifetime."""
from __future__ import annotations

from itertools import product
import struct

from bounded_cpu import Batch
from effect_lists import Reader,INSTANCE,LIST,ANIM,MODEL,STRIP,TEXTURES,HANDLE
from entry_checks import recover,targets
from native_index import require
from replay_native import u32,h16
from resource_streams import FONT_CONTEXT
from stock_flow import REGIONS

ROW = FONT_CONTEXT+0x1000
BLOCK = ROW+0x200
SCRIPT = [(label,b"color",mode) for mode in (128,1) for label in TEXTURES]


def lookup(images):
    rows = recover(images,{2473:(0,0xA0),2464:(0,0xC8)})
    for g,r in rows.items():
        im = images[g]
        targets(im,r,((2473,0x44,2468),(2473,0xC8,2469),(2473,0xE4,2470),
                      (2473,0x354,2464),(2473,0x428,2473),(2464,0x38,2468),
                      (2470,0x140,2465),(2470,0x1F0,2467),(2470,0x290,2465),(2470,0x2A8,2467)))
    return rows


class Choices(Reader,Batch):
    def __init__(self,im,g,r):
        super().__init__(im,g)
        self.r = r
        self.ready()
        self.reset()
        require(self.reader==r[2473]+0x22C,"Independent reader slot")

    def acquire(self,m,manager,kind,ptr,mode):
        super().acquire(m,manager,kind,ptr,mode)
        return HANDLE+len(self.refs)*128 if self.give or len(self.refs)==self.at else 0

    def reset(self,give=False,at=0):
        self.give,self.at = give,at
        self.refs.clear()
        self.drops.clear()
        self.put(ROW,bytes(56)+b"edge")
        self.put(BLOCK,bytes(0x480))

    def call(self,i,*args):
        result = self.run(i,self.r[i],*args,stubs={**self.services(),**self.hooks})
        require(self.get(ROW+56,4)==b"edge","Dependency record overflow")
        return result

    def clear_row(self):
        expected = [self.word(ROW+k) for k in range(8,44,4) if self.word(ROW+k)]
        self.call(2468,ROW)
        require(not any(self.get(ROW,44)) and self.drops==expected,"Release in slot order")


def names(m):
    for i,hit in product(range(3),range(7)):
        m.reset(at=hit)
        m.put(BLOCK,b"color")
        m.call(2467,ROW,BLOCK,i)
        fail = (1<<i)|(0 if i else 0x10000)
        state = (0,0x1000000,0x10000000)[(hit-1)%3]<<i if hit else fail
        require(m.refs==SCRIPT[:hit or 6] and m.word(ROW)==state and
                m.word(ROW+8+4*i)==(HANDLE+128*hit if hit else 0),"Texture lookup order")
        m.clear_row()
    for i in range(3):
        m.reset()
        m.call(2467,ROW,BLOCK,i)
        require(not m.refs and m.word(ROW)==(0 if i else 0x10000),"Optional texture")
    for name,give in product((b"",b"anim"),(False,True)):
        m.reset(give)
        m.put(BLOCK,name or b"\0")
        m.call(2465,ROW,BLOCK)
        require(m.refs==([(ANIM,name,1)] if name else []) and m.word(ROW)==
                (0x1000 if not name else 0 if give else 8),"Animation status")
        m.clear_row()


def linked(m):
    for kind,more,strip,give in product(range(16),(0,1),(0,1),(False,True)):
        m.reset(give)
        expect = []
        code = 0
        if strip:
            m.put(BLOCK+128,b"strip")
        if kind==3:
            if strip:
                expect.append((STRIP,b"strip",1))
                code = 0 if give else 64
            else:
                code = 0x4000
        if more:
            m.put(BLOCK+6,h16(256))
            m.put(BLOCK+256+28,h16(48)+h16(120))
            m.put(BLOCK+304,b"first")
            m.put(BLOCK+376,b"second")
            if kind<=8:
                expect += [(LIST,b"first",1),(LIST,b"second",1)]
                code |= 0 if give else 0x180
        m.call(2469,ROW,BLOCK,kind)
        require(m.refs==expect and m.word(ROW)==code and
                m.word(ROW+4)==(8 if more and kind<=8 else 0),"Nested lists and strip")
        m.clear_row()

def descriptors(m):
    base = {0,3,13,19,20,21}
    optional = {1,2,12,15,17,18,23,26}
    special = {5:0x2000,7:0x11000,8:0x11000,25:0x10000}
    for kind in range(256):
        m.reset()
        m.call(2470,ROW,BLOCK,kind)
        state = 0x11000 if kind in base else 0x10000 if kind in optional else special.get(kind,0)
        flags = 1 if kind==10 else 2 if kind==18 else 0
        require(not m.refs and m.word(ROW)==state and m.word(ROW+4)==flags,
                "Blank per-kind dependency block")
    for kind in sorted(base|optional|{16}):
        m.reset(True)
        m.put(BLOCK+4,u32(1024))
        m.put(BLOCK+104,h16(123)+h16(1234)+u32(91))
        for j in range(3):
            m.put(BLOCK+112+j*64,bytes((65+j,0)))
        m.put(BLOCK+304,b"anim")
        m.call(2470,ROW,BLOCK,kind)
        require(m.refs==[(ANIM,b"anim",1)]+[(TEXTURES[0],bytes([i]),128) for i in (65,66,67)]
                and m.word(ROW+4)==(6 if kind==18 else 4) and m.word(ROW)==0 and
                m.word(ROW+52)==91,"Common names and flags")
        m.clear_row()
    for flag,present in product(range(16),(False,True)):
        m.reset(True)
        m.put(BLOCK+368,u32(flag))
        if present:
            m.put(BLOCK+304,b"anim")
        m.call(2470,ROW,BLOCK,6)
        expect = [(ANIM,b"anim",1)] if present and flag in (1,3,5) else []
        status = 0x10000 if flag in (1,3,5) else 0
        require(m.refs==expect and m.word(ROW)==status,"Type six subcases")
        m.clear_row()


def artificial():
    data = bytearray(48+2048)
    struct.pack_into("<4sIIIIIII4I",data,0,b"EFL",0x30111104,2048,0,0x10001,0x131,0,0,64,896,1408,1536)
    struct.pack_into("<4I",data,48,64<<8,(288<<8)|5,0,(896<<8)|3)
    struct.pack_into("<I",data,64,1408)
    def add(p,s):
        data[48+p:48+p+len(s)] = s
    add(64+184,h16(192))
    add(64+192,b"strip-a")
    add(288+80,b"model")
    add(288+312,h16(400))
    add(288+400,b"anim")
    add(896+128,b"strip-b")
    add(1536+10,h16(32))
    add(1536+32,b"last")
    return bytes(data)


def lifecycle(m):
    data = artificial()
    expect = [(STRIP,b"strip-a",1),(STRIP,b"strip-b",1),(MODEL,b"model",1),(ANIM,b"anim",1),
              (STRIP,b"strip-a",1),(STRIP,b"strip-b",1),(LIST,b"last",1)]
    for first,second in product((False,True),repeat=2):
        m.ready(first)
        m.at = 0
        m.read_member(data,m.hooks)
        base = m.word(INSTANCE+112)
        require(m.refs==expect and m.word(INSTANCE+120)==0x100002 and
                m.word(base)==(0 if first else 0x78) and m.word(base+56)==(0 if first else 0x60),
                "Extra dependency row")
        m.refs.clear()
        m.give = second
        m.call(2473,INSTANCE)
        order = [HANDLE+128*i for i in (4,3,1,2,5,6,7)]
        require(m.refs==expect and m.drops==(order if first else []) and
                m.word(base)==(0 if second else 0x78) and m.word(base+56)==(0 if second else 0x60),
                "Rebinding drops prior references")
        m.drops.clear()
        m.call(2464,INSTANCE)
        require(m.drops==(order if second else []) and not m.live and
                not any(m.get(INSTANCE+104,12)) and not m.word(INSTANCE+128) and
                m.get(INSTANCE+116,8)==u32(0x10001)+u32(0x100000),"Release incl. extra row")
        m.call(2464,INSTANCE)
        require(len(m.drops)==7*second,"Second release")
        m.close(m.hooks)


def survey(images):
    rows = lookup(images)
    first = None
    for reg in REGIONS:
        m = Choices(images[reg],reg,rows[reg])
        names(m)
        linked(m)
        descriptors(m)
        lifecycle(m)
        actual = {i:n for i,n in m.summary.items() if isinstance(i,int)}
        require(not first or actual==first,"Different EFL case counts")
        first = actual
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in first.items()}
