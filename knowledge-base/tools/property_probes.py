"""Trace display properties from stock registration through their exact reader and writer callbacks."""
from __future__ import annotations

import csv
from itertools import product
from pathlib import Path

from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from replay_native import ARENA,u32
from seal_probes import Seal,VIDEO,OUTPUT,lookup as commands,words
from stock_flow import BASE,REGIONS

STORE = ARENA+0x30000
DESK = ARENA+0x60000
EDGE = ARENA+0x70000
TEST = ARENA+0xB0000
ALLOC = BASE+0x70


def lookup(images):
    rows = commands(images)
    props = recover(images,{21251:(0,0x3B8),22254:(0,0x90)})
    for g,r in rows.items():
        r.update(props[g])
        im = images[g]
        targets(im,r,((21251,0x7C,4980),(21251,0x264,847),(21251,0x270,4980),
                      (4980,12,4978),(4978,8,316),(4978,92,173),(4978,192,318),
                      (22254,0x1DC,848),(22254,0x204,849),(22254,0x6C,4980)))
        ptr = load_word(im,r[21251]+0x3B8)
        require(load_word(im,ptr+92)==r["read"] and load_word(im,ptr+100)==r["write"],
                "ULCD getter and setter")
    return rows


class Desk(Seal):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.front = self.word(r[4978]+0xF4)
        self.local = self.word(r[4978]+0x100)
        require(self.end<=self.front<BASE+len(im)-12 and
                BASE+len(im)<self.local-0x1C000<self.local<0x1200000,"Property storage bounds")
        rw = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
        self.uc.mem_protect(self.front&~4095,4096,rw)
        self.uc.mem_map((self.local-0x1C000)&~4095,0x1E000,rw)
        self.services.update({r[316]:lambda *_:0,r[318]:lambda *_:0,r[173]:lambda *_:TEST,
                              ALLOC:self.allocate})
        self.put(TEST,u32(TEST+64))
        self.put(TEST+96,u32(ALLOC))
        self.clear()

    def allocate(self,m,heap,amount,alignment,unused):
        require((heap,amount,alignment)==(TEST,0xE010,16),"Property slab request")
        return EDGE

    def clear(self):
        self.uc.mem_write(self.front,bytes(12))
        self.put(DESK,bytes(16))

    def chain(self):
        nodes = []
        p = self.word(DESK+4)
        while p:
            require(len(nodes)<64 and self.word(p+48)==(nodes[-1] if nodes else 0),"Property links")
            nodes.append(p)
            p = self.word(p+52)
        result = []
        for p in reversed(nodes):
            text = self.get(self.word(p),80).split(b"\0")[0]
            result.append((text,p))
        return result


PROPERTIES = (
    ("VSyncEdit",0),("UpsideToTopEdit",3),("YFlipEdit",4),("ParallelRenderingEdit",8),
    ("TripleBufferRenderWaitEdit",2),("ULCDEnableEdit",6),("DitherDisplay0",20),("DitherDisplay1",21),
    ("ProfileRFPS",22),("FSAA_2D",10),("ParallelExecute",9),
)


def controls(m):
    m.clear()
    m.call(21251,VIDEO,DESK)
    chain = m.chain()
    callbacks = [(name,p) for name,p in chain if m.word(p+4)==0x800003]
    require(len(chain)==m.word(m.front+8)==16 and len(callbacks)==11,"Display registration")
    table = {}
    for i,((key,bit),(name,p)) in enumerate(zip(PROPERTIES,callbacks,strict=True)):
        read,write = m.word(p+12),m.word(p+28)
        offset = 0x6BA8 if i<6 else 0x6BA4
        require(name==b"m"+key.encode("ascii") and m.word(p+8)==VIDEO and
                not (m.word(p+16) or m.word(p+32)),"Plain method pair")
        if bit==6:
            require((read,write)==(m.r["read"],m.r["write"]),"ULCD method pair")
        table[key] = (offset,1<<bit,read,write)
        for live,request,value,extra in product(range(2),range(2),(0,1,5),range(2)):
            bits = (0x81113082&~(1<<bit))|(live<<bit)
            pending = (0xCC43502F&~(1<<bit))|(request<<bit)
            m.put(VIDEO+0x6BA4,words(bits,pending))
            m.put(VIDEO+0x6C28,u32(extra))
            m.run("write",write,VIDEO,value)
            want = (pending&~(1<<bit))|(int(value!=0)<<bit)
            enabled = (value!=0 if i<6 else live) and (bit!=3 or extra)
            require(m.get(VIDEO+0x6BA4,8)==words(bits,want) and
                    m.run("read",read,VIDEO)==int(enabled),"Display flag difference")
    return table


def properties(m):
    for slot in (0,1,7):
        m.clear()
        owner = VIDEO+slot*256
        m.call(22254,owner,DESK)
        chain = m.chain()
        require(len(chain)==43 and m.word(m.front+8)==43,"Filter registration")
        require([m.word(p+12)-owner for name,p in chain[:5]]==[72,88,64,68,70] and
                [m.word(p+4) for name,p in chain[:5]]==[20,3,6,5,5],"Field addresses and widths")
        require([m.word(p+12)-owner for name,p in chain[:17] if m.word(p+4)==15]==list(range(92,124,4)),
                "Top and bottom directional endpoints")
        for i in range(3):
            m.clear()
            m.call(21251,owner+i*4,DESK)
            require(m.word(m.chain()[0][1]+12)==owner+i*4+0x8AA8,"Owner relocation")


def descriptors(m):
    for flags,typ in product((0,1,3,128,256),(3,6,25,31)):
        args = (1,2,3,4,flags,6,7,8,9)
        for i in (847,848,849):
            m.put(OUTPUT,b"a"*56+b"edge")
            require(m.run(i,m.r[i],OUTPUT,VIDEO,typ,33,stack=args if i==847 else (flags,2))==OUTPUT,"Descriptor base")
            keep = 0x61616161
            if i==847:
                expected = words(33,((flags|128)<<16)|typ,VIDEO,1,2,6,7,3,4,8,9,0,0,0)
            elif i==848:
                expected = words(typ,((flags|2)<<16)|33,VIDEO,0,keep,keep,keep,0,0,0,0,0,0,0)
            else:
                expected = words(typ,(flags<<16)|15,VIDEO,33,keep,2,keep,0,0,0,0,0,0,0)
            require(m.get(OUTPUT,60)==expected+b"edge","Descriptor bytes")
    m.clear()
    for i in range(2049):
        returned = m.call(4978)
        if i==0:
            require(m.word(m.front+4)==m.local and m.word(m.local)==m.local-0x1C000 and
                    m.word(m.local+4)==0x08000001,"Inline slab")
        if i<2048:
            require(returned==m.local-0x1C000+56*i,"Inline descriptor")
        else:
            require(returned==EDGE+16 and m.word(m.front+4)==EDGE and m.word(m.local+8)==EDGE and
                    m.word(EDGE+12)==m.local and m.word(EDGE+4)==0x04000001,"Slab growth")
    require(m.word(m.front+8)==2049,"Slab accounting")
    m.uc.mem_write(m.front,u32(STORE))
    m.put(STORE+52,u32(STORE+56))
    m.put(STORE+108,u32(0))
    for i in range(2):
        require(m.call(4978)==STORE+56*i,"Recycled descriptor before a fresh slot")
    m.clear()
    for i in range(24):
        item = words(*range(i+1,i+15))
        m.put(OUTPUT,item)
        p = m.call(4980,DESK,OUTPUT)
        require(m.get(p,48)==item[:48] and m.word(DESK+4)==p and
                m.word(p+52)==(p-56 if i else 0) and not m.word(p+48) and
                (not i or m.word(p-8)==p),"Inserted links")


def verify_controls(reg,table):
    path = Path(__file__).resolve().parents[1]/"regional/display-controls.tsv"
    with path.open(encoding="utf-8",newline="") as inp:
        rows = list(csv.DictReader(inp,delimiter="\t"))
    require(len(rows)==len(REGIONS)*len(PROPERTIES),"Control count")
    actual = [row for row in rows if row["region"]==reg]
    for i,((name,(ro,mask,rd,wr)),row) in enumerate(zip(table.items(),actual,strict=True)):
        require(row==dict(region=reg,property="m"+name,read=f"+0x{ro:X}",write="+0x6BA8",
                          mask=hex(mask),getter=f"0x{rd:08X}",setter=f"0x{wr:08X}",
                          condition="+0x6C28" if name=="UpsideToTopEdit" else "",
                          evidence=f"SDF{20+i:03}"),"Display registration metadata")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Desk(images[reg],reg,r)
        descriptors(m)
        properties(m)
        verify_controls(reg,controls(m))
        counts = {i:m.summary[i] for i in (847,848,849,4978,4980,21251,22254)}
        require(all(counts.values()) and (not out or out==counts),"Descriptor coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
