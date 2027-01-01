"""Verify typed effect admission, capacity, attachment and allocation under independently varied inputs."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from generator_probes import G,SIZES,BUILD,lookup as factories
from native_index import require
from owner_probes import (MAN,O,P,T,REQ,EFL,DATA,STORE,PARTS,MEMBERS,POOL,
                          REMOVE,FULL,ZERO,IDENTITY)
from replay_native import h16,u32
from stock_flow import REGIONS

LANE = (4,16,16,16,16,16,16,48,48,4,4,4,4,4,4,4)
TURN = struct.pack("<16f",0,1,0,0,-1,0,0,0,0,0,1,0,3,5,9,1)
QUATERNION = struct.pack("<4f",0,0,0,1)
OFFSET = struct.pack("<3f",1.25,2.5,-9)
PREVIOUS = struct.pack("<3f",21,17,59)
TURNED = struct.pack("<3f",0.5,6.25,0)


def lookup(images):
    rows = factories(images)
    mounts = recover(images,{19151:(0,128)})
    for g,r in rows.items():
        r.update(mounts[g])
        im = images[g]
        r[6297] = load_word(im,r["table",6310]+24)
        r[5875] = tail(im,r[6297]+92)
        targets(im,r,((19151,56,2670),(2985,44,19034),(19034,44,19985),(6297,8,5801),
                      (5801,12,5532),(5532,60,2466),(5875,68,5837),(5875,80,23465),(5875,104,2472)))
        require(tail(im,r[19034]+88)==r[19985],"Common effect random step")
    return rows


class Mounted(G):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.seed = self.val(19034,0x60)
        self.inject(self.seed,bytes(16))
        # This page is synthetic data outside the pinned program image.
        self.uc.mem_protect(self.seed&~4095,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.inject(self.val(19126,0x22C),ZERO+u32(0))
        self.put(P+0x454,u32(BUILD))
        self.put(T,IDENTITY)
        self.mount_calls = {r[222]:self.sample,BUILD:self.build,REMOVE:lambda *_:0}
        self.restart()

    def restart(self,seed=1):
        self.setup()
        self.put(P+4,u32(1))
        self.put(P+176,TURN)
        self.put(REQ,QUATERNION+OFFSET)
        for p in (self.seed,MAN+24):
            self.uc.mem_write(p,struct.pack("<4I",seed,2,3,4))


def mount(m):
    def joint(cpu,p,k,*_):
        require(p==P and k==logical,"Logical parent lookup")
        return T
    for state,logical,mode in product((0,1,2,3,9),(FULL,0,3),range(4)):
        m.restart()
        m.put(P+4,u32(state))
        m.put(O+0x114,u32(mode<<28))
        m.put(O+64,PREVIOUS)
        m.call(2670,O,REQ,P,logical,stack=(REQ+16,4),extra={BUILD:joint})
        active = state&7 in (1,2)
        lookup = active and mode!=3 and logical!=FULL
        rotate = active and mode<2 and logical==FULL
        loc = PREVIOUS if active and mode==3 else TURNED if active and logical==FULL else OFFSET
        require(m.get(O+48,10)==u32(P)+u32(logical)+h16(4) and m.get(O+80,16)==QUATERNION
                and m.get(O+0x160,12)==OFFSET and m.get(O+64,12)==m.get(O+0x150,12)==loc and
                m.get(O+0x120,48)==(TURN if rotate else IDENTITY)[:48] and
                sum(e[0]==BUILD for e in m.events)==int(lookup),"Parent and high mode")
    for x,y,mode in product((0,1,FULL),(0,2,FULL),range(4)):
        m.restart()
        m.put(O+0x114,u32(mode<<28))
        m.call(19151,O,EFL,x,y,stack=(REQ,P,FULL,REQ+16,4),extra=m.mount_calls)
        require(m.get(O+0x1C8,12)==u32(x)+u32(y)+u32(0) and m.word(O+0x114)>>24==mode*16+6
                and m.word(O+240)&0x4000000 and
                m.trace.index(m.r[2670])<m.trace.index(m.r[19122])<m.trace.index(m.r[19126]),
                "Mount before empty setup")

def admission(m):
    m.create([(5,0,0),(5,0,1)],[0,4])
    for bit in (*range(32),32):
        flag = (1<<bit)&FULL
        m.put(STORE+56,u32(flag))
        m.put(PARTS,bytes(448))
        ok = not flag&0xFFFFF
        require(m.call(2466,STORE+56)==ok and m.call(5532,PARTS,O,1,9)==ok and
                m.word(PARTS+4)==O and m.get(PARTS+16,4)==h16(9)+h16(1) and
                m.get(PARTS+26,2)==h16(1) and m.word(PARTS+36)==STORE+56 and
                m.word(PARTS+44)==(DATA+0x1010 if ok else 0),"Descriptor admission")
    for i in range(256):
        require(m.call(2472,i)==int(i<27 and i not in (7,10,11,24)),"Extension eligibility")
    for i,amount in enumerate(LANE):
        m.put(PARTS+60,u32((i<<12)|0xFFFF0FFF))
        require(m.call(23465,PARTS)==amount,"Additional lane size")


def capacity(m):
    m.create([(5,0,0),(5,0,1)],[0,4])
    shared = DATA+0x1010
    desc = DATA+0x2800
    m.put(DATA+20,u32((0x2800<<8)|5)+u32((0x3000<<8)|0x62)+u32((0x3800<<8)|2))
    for mode,flag,n,adjust in product(range(4),(0,4),(1,3,16,65535),(0,1,2,3,4,9)):
        m.put(O+0x118,u32(mode<<8))
        m.put(shared+8,u32(flag)+u32(n))
        m.put(shared+72,h16(adjust//2)+h16(adjust-adjust//2))
        m.put(PARTS,bytes(448))
        limit = n
        if not flag:
            if mode==0 and adjust>3:
                limit = 5*n//16
            if mode==1 and adjust>1:
                limit = 9*n//16
        require(m.call(5801,PARTS,O,1,0)==1 and m.get(PARTS+0xC8,2)==h16(limit) and
                m.get(PARTS+48,16)==u32(desc)+u32(DATA+0x3000)+u32(DATA+0x3800)+u32(0x226205),
                "Row descriptors and capacity branches")
    m.put(shared+8,u32(4)+u32(3))
    for flag,n,extra in product((0,1,65535),range(16),(0,0x40000,0x800000,0x840000)):
        m.put(desc,u32(extra))
        m.put(desc+0x134,u32(flag)+u32(n<<24))
        m.put(PARTS,bytes(448))
        stride = 288+(32+n*32 if flag else 0)
        total = 3*(stride+96)+48+3*(48 if extra==0x840000 else 0)
        require(m.call(6297,PARTS,O,1,0)==1 and m.get(PARTS+204,4)==h16(288)+h16(stride) and
                m.word(PARTS+28)==total,"Type five model stride")
    m.put(STORE+56,u32(8))
    require(m.call(6297,PARTS,O,1,0)==0,"Animation admission")


def reservation(m):
    m.put(PARTS+48,u32(DATA))
    m.put(DATA,u32(0x840000))
    for i,n,extra in product(range(16),(0,1,3,16),(0,1,17,33)):
        k = (i*7+2)&15
        m.put(PARTS+60,u32(5|(i<<12)|(k<<16)))
        m.put(PARTS+200,u32(n))
        stride = 304+((extra+15)&~15)
        main = stride*n
        related = main+SIZES[k]*n
        before = related+((LANE[i]*n+15)&~15)
        require(m.call(5875,PARTS,289,extra)==1 and
                m.get(PARTS+204,10)==struct.pack("<5H",304,stride,LANE[i],SIZES[k],48) and
                m.get(PARTS+188,12)==u32(related)+u32(main)+u32(before) and
                m.word(PARTS+28)==before+48*n,"Reservation components")
    for i in (0,65521,65535,65536):
        require(m.call(5875,PARTS,i,1)==0,"Zero aligned base halfword")

def side_storage(m):
    for bits,fail in product(range(16),(False,True)):
        m.put(STORE+104,b"".join(h16(1 if bits&(1<<i) else 0) for i in range(4)))
        m.put(MEMBERS,bytes(304))
        m.put(MEMBERS+260,u32(STORE))
        m.put(MEMBERS+268,u32(1))
        m.put(REQ,bytes([111])*96)
        count = (32 if bits&6 else 0)+(48 if bits&8 else 0)
        expected = 1|((bits&7)<<4)|(2 if bits&8 else 0)
        result = m.call(2984,MEMBERS,extra={BUILD:lambda *_:0 if fail else REQ})
        ok = not count or not fail
        require(result==int(ok) and m.word(MEMBERS+268)==expected and
                [e[1:4] for e in m.events]==([(POOL,count,16)] if count else []),"Extra member options")
        if ok:
            require(m.get(MEMBERS+288,16)==u32(count)+u32(REQ if count else 0)+
                    u32(REQ if bits&6 else 0)+u32(REQ+(32 if bits&6 else 0) if bits&8 else 0)
                    and m.get(REQ,count+4)==bytes(count)+bytes([111])*4,"Extra buffer locations")


def initial_values(m):
    # Exercise both game state sources with synthetic data. No host random source is involved.
    for seed in (0,1,117,65535,FULL):
        m.restart(seed)
        for i in range(3):
            first = m.call(19034,MAN,0)
            second = m.call(19034,MAN,8)
            require(first==second==m.word(m.seed+12)==m.word(MAN+36) and
                    m.get(m.seed,16)==m.get(MAN+24,16),"Mirrored effect states")
    for key,value in product((0,8),(0,1,0xFFF,0x1000,0x12345,0x7FFFFFFF,0x80000000,FULL)):
        m.restart(117)
        target = MAN+24 if key else m.seed
        m.put(O+240,u32(key))
        m.put(MEMBERS+256,u32(O)+u32(STORE))
        m.put(MEMBERS+272,u32(0x1234A0F0))
        m.put(STORE+96,u32(value))
        m.call(2985,MEMBERS)
        expected = m.word(target+12)&4095 if value>>31 else value&65535
        require((m.r[19034] in m.trace)==bool(value>>31) and
                m.get(MEMBERS+272,8)==h16(0xA0F0)+h16(expected)+u32(expected),"Member initial value")
        m.put(STORE+12,u32(0)+u32(value))
        m.put(PARTS+4,u32(O))
        m.put(PARTS+44,u32(STORE))
        m.call(5531,PARTS)
        expected = m.word(target+12)&4095 if value>>31 else value&65535
        require((m.r[19034] in m.trace)==bool(value>>31) and
                m.get(PARTS+68,10)==u32(expected)*2+h16(expected),"Generator initial value")


def survey(images):
    rows = lookup(images)
    first = None
    for reg in REGIONS:
        m = Mounted(images[reg],reg,rows[reg])
        mount(m)
        admission(m)
        capacity(m)
        reservation(m)
        side_storage(m)
        initial_values(m)
        actual = {i:n for i,n in m.summary.items() if i!=22251}
        require(not first or actual==first,"Different mount probes")
        first = actual
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in first.items()}
