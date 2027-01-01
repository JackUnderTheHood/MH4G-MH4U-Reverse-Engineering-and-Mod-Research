"""Exercise the stock Hunter's Notes menu with synthetic page nodes and modeled I/O."""
from __future__ import annotations

import struct

from actor_probes import load_word, jump
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, h16, u32
from stock_flow import BASE, REGIONS, decode_arm

MENU = ARENA+4096
MGR = ARENA+8192
OWNER = ARENA+12288
TABLE = ARENA+16384
CURSOR = ARENA+20480
CLOCK = ARENA+24576
MOTION = ARENA+28672
HANDLE = ARENA+32768
SLOT = ARENA+36864
PATH = ARENA+40960
GROUP = ARENA+65536
LABEL = ARENA+131072
POOL = ARENA+196608
PAPER = ARENA+200704
OWN = {10874,11739,11763,11786,12066,12130,12171}


def lookup(images):
    rows = recover(images,{10874:(0,0x8C),11786:(0,0x8C),12066:(0x54,0x50),
                           12130:(0,0x15C),12171:(0,0x110)})
    for reg,row in rows.items():
        im = images[reg]
        shift = 0 if reg=="jpn" else 40
        targets(im,row,((12066,0x88,11739),(12066,0xC8,11763),(12066,0x17C,11763),
              (11739,0x18,11786),(11763,0x1C,11786),(12066,0x188,12130),
              (12066,0x1F0,12130),(12066,0x3E4-shift,12130),(12130,0x1F4,12171),
              (12066,0x98,4672),(11786,0x40,4672),(11786,0x68,4672),
              (12066,0x444-shift,18872)))
        require(load_word(im,row[12171]+0x214)==load_word(im,row[12130]+0x6FC)
                ==load_word(im,row[12066]+(0x464 if not shift else 0x42C)),"Notes owner")
    return rows


def integer(m,p):
    return int.from_bytes(m.get(p,2),"little")


def floats(value):
    return struct.pack("<f",value)


class Notes(Batch):
    def __init__(self,im,reg,row):
        super().__init__(im,reg)
        self.jp,self.im,self.row = reg=="jpn",im,row
        self.n = 0x464 if self.jp else 0x42C
        self.global_at = self.cell(0)
        self.nodes = self.lit(12130,0x6E8)
        self.sprites = self.cell(0x30 if self.jp else 0x2C)
        self.clock = self.cell(0x34 if self.jp else 0x30)
        self.manager = self.cell(4)
        self.files = self.cell(16)
        self.directory = self.cell(24)
        self.menu_counts = self.cell(12)
        self.pending = 0x21C if self.jp else 0x218
        self.page_count = [load_word(im,self.menu_counts+4*i) for i in range(15)]
        self.key = [load_word(im,self.lit(12130,0x6F0)+4*i)&255 for i in range(15)]
        self.requests = []
        for i in range(15):
            file = load_word(im,self.files+4*i)
            p = load_word(im,self.directory+4*file)
            require(im[p-BASE:p-BASE+32].split(bytes(1))[0].replace(b"\\",b"/")
                    ==f"data/pl_wp{file:02}_lyt".encode(),"Layout request")
            self.requests.append(p)
        require(sum(self.page_count)==41 and len(set(self.requests))==15 and
                len(set(self.key))==14 and self.key[10]==self.key[11],"Notes lookup counts")
        self.storage(self.global_at,0x400)
        self.storage(self.sprites,0x200)
        self.storage(self.nodes,0x100)
        self.storage(self.manager,4)
        self.storage(self.clock,4)
        self.storage(self.cell(20),4)
        self.bind(self.manager,MGR)
        self.bind(self.cell(20),OWNER)
        if not self.jp:
            self.storage(self.cell(28),4)
            self.bind(self.cell(28),OWNER)
        self.bind(self.clock,CLOCK)
        self.put(CLOCK+0x5C,floats(1.5))
        self.put(MGR+0x100,u32(PAPER))
        self.put(OWNER,u32(TABLE))
        self.put(OWNER+17,bytes([3]))
        self.gate = row[11763]+44
        self.put(TABLE+56,u32(self.gate))
        self.bind(self.sprites+68,CURSOR)
        for k in ((0x158,0x160) if self.jp else (0x14C,)):
            self.bind(self.sprites+k,MOTION)
        self.external = {self.gate:lambda *_:HANDLE}
        for i,length in ((10874,0x8C),(12066,self.n),(12130,0x6E8),(12171,0x210)):
            for off in range(0,length,4):
                if i==12130 and 0x160<=off<0x19C:
                    continue
                pc = self.row[i]+off
                dest = decode_arm(pc,self.lit(i,off))
                if dest and dest[1]:
                    self.external[dest[0]] = lambda *_:0
        for i in (11739,11763,12130,12171):
            self.external.pop(row[i])
        del self.external[self.call(12130,0x1C4)]  # Keep the native page copy.
        self.external[self.call(12171,0x54)] = lambda *_:PAPER
        self.external[self.call(12171,0xB8)] = self.node
        self.external[self.call(12171,0x170)] = self.text
        self.external[row[18872]] = self.move
        if not self.jp:
            self.external[self.call(12066,0x298)] = self.localized
            self.external[self.call(12066,0x2E8)] = lambda *_:1
        self.reset()

    def storage(self,p,n):
        require(self.end<=p<0x01180000-n,"Data must be outside text")
        for page in range(p&~4095,(p+n+4095)&~4095,4096):
            if any(start<=page<=end for start,end,_ in self.uc.mem_regions()):
                self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
            else:
                self.uc.mem_map(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)

    def lit(self,i,k):
        return load_word(self.im,self.row[i]+k)

    def cell(self,k):
        return self.lit(12066,self.n+k)

    def call(self,i,k):
        return jump(self.im,self.row[i]+k)

    def localized(self,cpu,p,out,name,language):
        require(language==3 and name in self.requests,"Locale helper inputs")
        self.uc.mem_write(out,u32(PATH if self.translation else 0))
        return 0

    def move(self,cpu,receiver,*_):
        require(receiver==MOTION and self.uc.reg_read(self.a.UC_ARM_REG_S0)==0x3FC00000,
                "Motion consumes the main clock step in S0")
        return 0

    def pair(self,p):
        self.put(p,u32(MGR)+u32(p+16))
        self.put(p+24,u32(p+64)+u32(p+192))
        self.put(p+36,u32(p+16))
        self.put(p+64,u32(p+256))
        return p

    def node(self,cpu,mgr,k,name,*_):
        require(mgr==MGR,"Page receiver")
        self.active.append((self.word(k),self.word(name)))
        return self.pair(GROUP+512*len(self.active)) if self.resolve else 0

    def text(self,cpu,mgr,k,name,*_):
        require(mgr==MGR,"Label receiver")
        self.labels.append((self.word(k),self.word(name)))
        return self.pair(LABEL+512*len(self.labels)) if self.resolve else 0

    def reset(self):
        self.uc.mem_write(self.global_at,bytes(0x154))
        self.uc.mem_write(self.nodes,bytes(0x78))
        self.put(MENU,bytes(0x600))
        self.put(MENU+0x1F7,b"\x02")
        self.put(CURSOR+0x28,floats(10)+floats(1)+floats(-1))
        self.put(HANDLE,bytes(256))
        self.bind(self.global_at+0x5C,0xFFFFFFFF)
        self.translation = False
        self.resolve = True
        self.clear()

    def clear(self):
        self.active,self.labels = [],[]
        self.put(GROUP,bytes(0x10000))
        self.put(LABEL,bytes(0x10000))
        self.put(MGR+self.pending,u32(100)+u32(POOL))
        for k in range(6):
            p = self.pair(GROUP+0x8000+512*k)
            self.uc.mem_write(self.nodes+0x48+8*k,self.get(p,8))

    def place(self,i):
        self.put(MENU+0x1F6,bytes([i//8]))
        self.put(MENU+24,h16(i%8))

    def state(self):
        return (integer(self,MENU+24)+self.get(MENU+0x1F6,1)[0]*8,
                *(self.word(self.global_at+k) for k in (44,88,92)))

    def press(self,value,repeat=0):
        self.clear()
        self.put(MENU+0x558,u32(value))
        self.put(MENU+0x56C,u32(repeat))
        result = self.run(12066,self.row[12066],MENU,stubs=self.external)
        index = self.state()[0]
        if self.row[12066]+(0x400 if self.jp else 0x3D8) not in self.trace:
            require(result==0 and value==32,"Exit bypass")
            return self.state()
        require(result==0 and self.get(CURSOR+0x28,12)==floats(10)+floats(-18*(index%8))+floats(-1)
                and sum(p==self.row[18872] for p,*_ in self.events)==(2 if self.jp else 1),"Cursor return")
        return self.state()


def controls(m):
    for p in (SLOT,SLOT+512):
        m.put(p,b"\xC3"*96)
        require(m.run(10874,m.row[10874],p,stubs=m.external)==1 and
                m.get(p+24,5)==bytes(4)+b"\1","Binding state")
        require([a for _,a,*_ in m.events[:4]]==[p+n for n in (4,32,56,64)] and
                [c for _,_,_,c,_ in m.events[:4]]==[5,3,1,7] and
                m.events[4][2:]==(1,p+4,5),"Binding requests")
    for count in (0,1,2,7,8):
        for cur in range(max(1,count)):
            for mask in range(4):
                which = 0 if count<2 else 1 if mask&1 else mask&2
                goal = (cur+(-1 if which==1 else 1))%count if which else cur
                for i in (11739,11763,11786):
                    m.put(SLOT,u32(99))
                    tail = {11739:(2,),11763:(2,0),11786:(2,0xFFFFFFFF,SLOT)}[i]
                    require(m.run(i,m.row[i],cur,count,mask,1,stack=tail,stubs=m.external)==goal,
                            "Wrap selector")
                    require((m.word(SLOT)==(which if i==11786 else 99)) and
                            [ev[2] for ev in m.events]==([4 if i==11739 else 0] if which and i!=11786 else []),
                            "Direction and sound helper")
    for i in range(15):
        for route in (1,2,3,4,8,12,16,32):
            m.reset()
            m.place(i)
            m.put(MENU+1,b"\1")
            current = m.press(0,route)
            if route<4:
                count = 8 if i<8 else 7
                j = (i%8+(-1 if route&1 else 1))%count+8*(i//8)
            elif route<16:
                j = (min(6,i)+8 if i<8 else i-8)
            else:
                j = i
            require(current==(j,0,0,0xFFFFFFFF),"Repeat mask or row clamp")
            if route==32:
                require(m.get(MENU+1,1)==b"\1","Repeat cannot exit")
                m.press(32)
                require(m.get(MENU+1,1)==b"\0" and not m.active,"Direct return")
    for value in (0,1,2,0xFFFFFFFF):
        for total in (0,1,3):
            m.reset()
            m.put(SLOT,u32(1)*3)
            m.run(12171,m.row[12171],value,7,total,SLOT,stack=(0,SLOT),stubs=m.external)
            require(len(m.active)==(total if value<total else 0),"Activation page bound")
    for i in (15,16,0xFFFFFFFF):
        m.reset()
        m.run(12130,m.row[12130],i,stubs=m.external)
        require(not m.active and not m.labels and m.word(m.nodes+24)&31==31,
                "Invalid identity still touches the shared header")


def check_page(m,i,page,total):
    require(len(m.active)==total and len({x for x,y in m.active+m.labels})==1 and
            len({y for x,y in m.active})==total,"Diagram directory")
    require([m.word(GROUP+(k+1)*512+64+36)&1 for k in range(total)]==[int(k==page) for k in range(total)]
            and [m.word(GROUP+0x8000+(k+2)*512+64+88)&128 for k in range(4)]==
                [128*int(k==page) for k in range(4)],"Diagram and marker selection")
    require(m.word(m.global_at+0x68)==PAPER and
            m.word(MGR+m.pending)==100-total-len(m.labels),"Resolved child accounting")
    for k in range(len(m.labels)):
        p = LABEL+(k+1)*512
        require(m.word(p+64+92)==0x10000000 and m.word(p+256+36)==1 and m.get(p+192+18,1)==b"\3",
                "Text flag and dirty marker")
    ids = [(code,num) for pc,receiver,code,num,_ in m.events if pc==m.call(12171,0x190)]
    require(len(ids)==1+len(m.labels) and ids[0][0]==0 and all(code==70 for code,num in ids[1:]) and
            [arg for pc,receiver,arg,*_ in m.events if pc==m.call(12130,0x94)]==[m.key[i]],"Label bindings")
    return tuple(m.active),tuple(m.labels),tuple(ids)


def catalog(m):
    controls(m)
    all_pages = {}
    for i,count in enumerate(m.page_count):
        total = 3 if i in (12,13) else count
        for translated in (False,True):
            m.reset()
            m.place(i)
            m.translation = translated
            require(m.press(16)==(i,0,1,i) and m.word(m.global_at+96)==HANDLE,"Request")
            expected = m.requests[i] if m.jp else PATH+8 if translated else m.row[12066]+0x44C
            require([(o,k,v) for pc,o,_,k,v in m.events if pc==m.gate]==[(OWNER,expected,2)],
                    "Localized or direct request")
            m.put(HANDLE+80,u32(2))
            require(m.press(16)==(i,0,1,i) and not m.active,"Wait for readiness")
            m.put(HANDLE+80,u32(3))
            require(m.press(0)==(i,0,2,i) and not m.active,"Bind")
            pages = []
            for page in range(count):
                require(m.press(512 if page else 0)==(i,page,0,i),"Page selection")
                pages.append(check_page(m,i,page,total))
            for key,page in ((512,0),(256,count-1),(16,0)):
                require(m.press(key)==(i,page,0,i) and check_page(m,i,page,total)==pages[page],
                        "Wrap and restart")
            require(all_pages.setdefault(i,pages)==pages,"Repeated load")
            m.press(2)
            require(m.state()[0]!=i and m.state()[3]==i and not m.active,"Focus and loaded identity")
            require(m.press(512)[1:]==(1,0,i) and check_page(m,i,1,total)==pages[1],"Retain current page")
        m.reset()
        m.bind(m.global_at+44,total)
        m.run(12130,m.row[12130],i,stubs=m.external)
        require(not m.active and not m.labels,"Invalid diagram index")
        m.clear()
        m.resolve = False
        m.bind(m.global_at+44,0)
        m.run(12130,m.row[12130],i,stubs=m.external)
        require(len(m.active)==total and m.word(MGR+m.pending)==100,"Missing child")
    keys = [all_pages[i][0][0][0][0] for i in range(15)]
    require(len(set(keys))==14 and keys[12]==keys[13] and keys[10]!=keys[11],"Shared layout")
    a,b = (all_pages[i][0][0] for i in (12,13))
    require(a==(b[0],b[2],b[1]),"Bowgun diagram order")
    return all_pages


def survey(images):
    rows = lookup(images)
    counts,outputs = [],[]
    for reg in REGIONS:
        m = Notes(images[reg],reg,rows[reg])
        outputs.append(catalog(m))
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])==OWN,"Probe counts")
    require(outputs[0]==outputs[1]==outputs[2],"Page requests differ")
    return {i:(*(rows[r][i] for r in REGIONS),counts[0][i]) for i in sorted(OWN)}
