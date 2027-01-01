"""Audit the local v1.2.8 glyph planner and CPU transfer through the regional native finalizer."""
from __future__ import annotations

import argparse
import json
import struct
from collections import Counter
from itertools import product
from pathlib import Path

from digit_policy import Digits,pose,tail,HEAP,RENDER,WIRE,RANGES,words,wire,label,pack,near,u32
from entry_checks import targets
from linked_model import profiles
from native_index import require
from seal_probes import lookup as command_sites
from verify_ports import images

CONTROL = HEAP+0x75000
NODE = CONTROL+256
PEER = CONTROL+512
TABLE = CONTROL+4096
OTHER = TABLE+4096
WRAPPERS = OTHER+4096
HEADER = WRAPPERS+4096
PLAN = HEADER+256
CALLER = HEADER+1024
BASE = 0x31000000
ROOM = 0x40000
ATLAS = 0x21000000
POSITION = 0x22000000
SURFACE = 0x18080000
SOURCE = SURFACE+0x07000000+112*1024
PIN = {
    "jpn":(0xD61E7C,0xD63A80,0x1037BF0,0x109CD44,0x10380E8,0x10380EC,0x10621B8,0xE5A6DC),
    "usa":(0xD808DC,0xD824E0,0x10571C8,0x10BDCB4,0x1057758,0x105775C,0x10818F0,0xE7B0A0),
    "eur":(0xD8092C,0xD82530,0x10571C8,0x10BDCB4,0x1057758,0x105775C,0x10818F0,0xE7B0A0),
}


def glyphs(m,n):
    return list(struct.iter_unpack("<6f3I",m.get(m.glyphs,36*n))) if n else []


def lookup(m,piece):
    return m.find(lambda key:piece in key and "___ZN" in key)


class Packets(Digits):
    def __init__(self,pin,data,image,r):
        super().__init__(pin,data)
        cp,seal,*addresses,table = PIN[self.region]
        r = dict(r)
        r[25469] = cp
        targets(image,r,((25469,56,424),(25469,88,25492),(25469,152,10295)))
        require(r[25492]==seal,"Native terminal")
        for i,n in ((25469,224),(25492,408),(424,192)):
            p = r[i]
            self.page(p,n,execute=True)
            self.cpu.mem_write(p,image[p-0x100000:p-0x100000+n])
        for i in (10295,10296):
            self.delegate(r[i],lambda *_:0)
        self.r = r
        self.root,self.cursor = r["root"],r["cursor"]
        self.page(self.root,512,writable=True)
        page = self.cursor&~4095
        rw = self.u.UC_PROT_READ|self.u.UC_PROT_WRITE
        if page in self.pages:
            self.cpu.mem_protect(page,4096,rw)
            self.pages[page] = rw
        self.page(self.cursor,8,writable=True)
        self.cpu.mem_map(BASE,ROOM,rw)
        self.native = []
        self.snap = []
        for i in (25469,25492):
            self.cpu.hook_add(self.u.UC_HOOK_CODE,self.observe,begin=r[i],end=r[i])
        self.transfer = self.find("unified_upper_pass")
        self.plan = lookup(self,"L9PlanUpper")
        self.commands = self.state("commands",4064)
        self.pose = self.state("pose",2072)
        self.pending_pose = self.find("NativePosePending")
        self.meshes = self.state("meshes",192)
        self.crop = self.state("DigitCrop",400)
        self.pulse = self.state("RedPulse",8816)
        self.next_mesh = self.state("nextMesh",4)
        self.fault = self.state("publicationFault",1)
        self.template = self.state("KnownTail",936)
        self.prefix = self.find(lambda n:"PrimeCpu" in n and n.endswith("6prefix"))
        self.end = self.find(lambda n:"PrimeCpu" in n and n.endswith("3end"))
        self.put(self.state("warmed",4),u32(6))
        self.put(self.state("atlasPhysical",4),u32(ATLAS))
        self.put(self.reason,u32(0))
        self.put(CALLER,words(0x1F000000,240,400))
        keys = (HEAP+0x90000,HEAP+0xA0000,BASE+0x80000,0x1000000,0x10000000)
        for p,key in zip(addresses,keys,strict=True):
            if p&~4095 not in self.pages:
                self.page(p)
            self.put(p,u32(key))
        for i in range(6):
            p = WRAPPERS+64*i
            data_va = BASE+0x90000+8192*i
            self.put(p,words(table,0xFFFFFFFF,1,0,0,6464,data_va))
            self.put(self.meshes+32*i,words(p,data_va,POSITION+i*8192,*keys))
        self.put(RENDER-160+0x8A64,words(1,2))
        self.put(self.root+28+4,words(NODE,PEER))
        self.put(PEER,words(2,BASE+ROOM,ROOM,0,0,0,OTHER,48,0,0,0,0x300))
        self.mutate = None

    @staticmethod
    def memory(m,info,page,p,a):
        if BASE<=p<BASE+ROOM:
            m.put(info,words(BASE,ROOM,3,5))
            m.put(page,u32(0))
            return 0
        return Digits.memory(m,info,page,p,a)

    def observe(self,cpu,pc,_size,_):
        self.native.append(pc)
        if pc==self.r[25469]:
            p,n,mode = (cpu.reg_read(q) for q in self.regs[:3])
            require(p==self.commands and mode==1 and 0<n<=4064 and not n%8,"Command input")
            self.snap.append((self.word(self.cursor),self.get(p,n)))
        elif self.mutate:
            self.mutate(self)

    def prior(self,omit=False,drop=False):
        # Read only the linked object's own dry-run inputs. Never store a command dump.
        rows = [words(0,15<<16|r) for r in range(0x208,0x227,3)]
        if drop:
            rows[-1] = words(0,15<<16|0x208)
        rows.append(words(0,0))
        prefix = u32(SURFACE>>3)+self.get(self.prefix+4,92)
        tail = self.get(self.template,936)
        if omit:
            tail = tail[:168*4]+tail[172*4:]
        return b"".join(rows+[prefix,tail,self.get(self.end,40)])

    def window(self,items=None,stamp=131,omit=False,drop=False,peer=False,weight=0):
        self.put(self.root+16,u32(0x10001 if peer else 1))
        self.put(self.root+156,words(NODE,PEER if peer else NODE))
        tick,driver = self.state("poseStamp",4),self.state("poseDriver",4)
        if items is None:
            require(self.word(self.pending_pose)==1 and self.word(tick)==stamp and
                    self.word(RENDER+0x6AF0)==stamp and self.word(driver)==RENDER-160,
                    "Pending upper draw")
        else:
            self.put(RENDER+0x6AF0,u32(stamp))
            self.put(tick,u32(stamp))
            self.put(driver,u32(RENDER-160))
            self.put(self.pending_pose,u32(1))
            self.put(self.pose,wire(items,weight))
        background = self.prior(omit,drop)
        length = len(background)
        self.put(BASE,background+bytes(ROOM-length))
        self.put(self.cursor,words(BASE+length,BASE+ROOM))
        self.put(NODE,words(1,BASE,ROOM,length,0,length,TABLE,48,1,0,0,0x300)+bytes(20))
        self.put(TABLE,words(1,BASE,length)+bytes(28*48-12))
        self.put(PEER+32,words(1,1,1) if peer else words(0,0,0))
        self.put(OTHER,words(3,SOURCE,0x1F000000,0,0x019000F0,0,0))
        self.put(HEADER,words(TABLE,1,48,TABLE,BASE,length,BASE+length))
        self.native.clear()
        self.snap.clear()
        return length

    def submit(self,src=SOURCE):
        self.run(self.transfer,src,CALLER,limit=1600000)
        return self.word(NODE+32)-1


def layout(m,frame,scale=5):
    """Use the linked crop and pulse data. Recompute positions in double precision."""
    count,weight = struct.unpack_from("<II",frame,16)
    rows,ranges = [],[]
    if count>64 or weight>=5:
        return rows,ranges

    def place(x,y,w,h,ink,tile,crop=0):
        if x<400 and y<240 and x+w>0 and y+h>0:
            rows.append((x/200-1,y/120-1,w/200,0,0,h/120,ink,tile,crop))

    for i in range(count):
        _,n,color,x,y,sx,sy,g = struct.unpack_from("<3I5f",frame,24+32*i)
        if 1<=n<=32767 and color>>24:
            tall = 8*sy
            w,h = 8*sx,tall*128/72
            if 0<abs(g)<=1:
                idx = int(.5+550*(1-abs(g)))
                k,hx,hy,c = struct.unpack("<3fI",m.get(m.pulse+idx*16,16))
                w,h = w*k,h*k
                rx = 2.6*w*hx
                ry = (1-hy)*(.35/3)+hy*(2.6*tall*k)
                if c>>24:
                    if g<0:
                        r,b = c&255,(c>>16)&255
                        c = (c&0xFF00FF00)+(r<<16)+(r+b)//2
                    place(x-rx,y-ry,2*rx,2*ry,c,256)
            compact = int(scale*max(sx,sy)<=2.5)
            first = len(rows)
            for j,d in enumerate(str(n)):
                tile = int(d)+32*weight+1024*compact
                bounds = m.get(m.crop+4*(int(d)+10*weight+50*compact),4)
                l,t,r,b = bounds
                dx = (j-(len(str(n))-1)/2)*.574
                u,v = w/(72>>compact),h/(128>>compact)
                place(x+w*(dx-.5)+l*u,y-h/2+t*v,(r-l)*u,(b-t)*v,color,tile,
                      int.from_bytes(bounds,"little"))
            fill = 16+(2048 if len(rows)-first==1 else 0)
            rows.extend([(*r[:7],r[7]|fill,r[8]) for r in rows[first:]])
        ranges.append(len(rows))
    return rows,ranges


def test_layout(m,out):
    for weight,s in product(range(5),(.5,.5001,.6,1,1.8)):
        cases = [label(n,s=s,glow=g) for n,g in product(
            (0,1,7,10,98,111,256,3456,12345,32767,32768),(-.5,0,.5,1,1.5))]
        cases.extend([label(166,x=x,y=y,s=s) for x,y in (
            (-200,120),(406,12),(50,0),(345,256),(400,120),(0,120),(15,240),(50,-256))])
        cases.append(label(1,0x00112233))
        frame = wire(cases,weight)
        expected,ranges = layout(m,frame)
        m.put(WIRE,frame)
        m.put(RANGES,bytes([255])*256)
        count = m.run(m.host,WIRE,RANGES,limit=600000)
        require(count==len(expected) and m.get(RANGES,256)==words(*ranges),"Glyph boundaries")
        for actual,row in zip(glyphs(m,count),expected,strict=True):
            require(near(actual[:6],row[:6],.000002) and actual[6:]==row[6:],"Position or mask")
        out["geometry"] += count
        out["labels"] += 64
    for n,w in ((0,0),(65,0),(1,5),(1,0xFFFFFFFF)):
        m.put(WIRE,wire([label()]*min(n,64),w))
        m.put(WIRE+16,u32(n))
        require(not m.run(m.host,WIRE,RANGES),"Frame bounds")
        out["layout_refused"] += 1


def batches(rows,start):
    while rows:
        colors = 0
        size = 86
        n = 0
        previous = None
        for g in rows:
            color,flags = g[6:8]
            paint = color if flags&272 else (color&0xFF000000)|0x101010
            new = paint!=previous
            add = 20+2*new+24*bool(flags&256)-6*bool(n and flags&2048)
            if size+add>1016:
                break
            size += add
            colors += new
            n += 1
            previous = paint
        used = size*4
        sealed = used+(24 if (start+used)&8 else 32)
        yield (start,used,sealed,n,colors)
        start += sealed
        rows = rows[n:]


def draws(payload,group,mesh,colors,out):
    i = 0
    keys = {}
    seen = []
    changed = 0
    uniforms = 0
    while i<len(payload):
        value,h = struct.unpack_from("<II",payload,i)
        r,k = h&65535,(h>>20)&255
        require(i+8+4*(k+k%2)<=len(payload),"Packet boundary")
        keys[r] = value
        if r==0x2C0 and k==4:
            require(value==0x80000005 and h>>31,"C5 upload")
            shape = struct.unpack_from("<4f",payload,i+8)
            uniforms += 1
        if r==0xC3:
            changed += 1
        if r==0x22E:
            g = group[len(seen)]
            color,flags = g[6:8]
            halo,fill = bool(flags&256),bool(flags&16)
            tile = 100 if halo else ((flags>>5&7)*10+(flags&15))*2+fill
            ink = color if halo or fill else (color&0xFF000000)|0x101010
            require(value==1 and keys[0x22A]==4*tile and keys[0xC3]==ink and
                    keys[0x200]*8==POSITION+8192*mesh and keys[0x85]*8==ATLAS+524288*halo,
                    "Wrong tile, mask, paint or mesh")
            require(shape==(-g[0],-g[1],-g[2],-g[5]),"C5 geometry")
            seen.append(tile)
            out["halo"] += int(halo)
            out["fills"] += int(fill)
        i += 8+4*(k+k%2)
    require(len(seen)==len(group) and changed==colors+1 and
            uniforms==len(group)-sum(bool(g[7]&2048) for g in group[1:]),"State sharing")
    require(keys[0xC3]==keys[0x253]==0 and keys[0x101]==0x01110000,"Trailing state")
    out["draws"] += len(seen)
    out["shared_c5"] += len(seen)-uniforms
    out["saved_color"] += len(seen)-colors


def transfer(m,out,items=None,**options):
    before = m.window(items,**options)
    expected,_ = layout(m,m.get(m.pose,2072))
    n = len(expected)
    pl = list(batches(expected,BASE+before))
    chunks = len(pl)
    k = m.word(m.next_mesh)
    mesh = (2,3,4,0,1,5)[k]
    accepted = m.run(m.plan,m.pose,HEADER,NODE,m.cursor,stack=(PLAN,0),limit=800000)
    require(accepted and m.word(PLAN+468)==chunks,"Plan size")
    end = pl[-1][0]+pl[-1][2]
    require(m.word(PLAN+472)==end and m.word(m.cursor)==BASE+before,"Dry run")
    # Exactly one record left for the game. Compare the selected range after each actual copy.
    m.put(NODE+28,u32(2+chunks))
    m.put(m.cursor+4,u32(end))
    prior = m.get(BASE,before)
    require(m.submit()==chunks and not m.word(m.fault,1) and not m.word(m.pending_pose),
            "Finalizer result")
    require(m.native==[m.r[25469],m.r[25492]]*chunks and len(m.snap)==chunks,"Copy/finish order")
    require(m.word(m.next_mesh)==(k+1)%6 and m.word(m.cursor)==end and
            m.word(NODE+12)==m.word(NODE+20)==end-BASE and m.get(BASE,before)==prior,"Consumption")
    require(m.get(TABLE+28*(chunks+1),28)==bytes(28) and
            m.get(TABLE,28)==words(1,BASE,before,0,0,0,0),"Adjacent records")
    rows = glyphs(m,n)
    at = 0
    for j,(start,used,sealed,count,colors) in enumerate(pl):
        require(m.get(PLAN+12*j,12)==words(start,used,sealed) and
                m.word(PLAN+432+j,1)==count,"Reserved bytes")
        p,payload = m.snap[j]
        require(p==start and len(payload)==used and m.get(p,used)==payload,"Native CPU copy")
        require(m.get(TABLE+28*(1+j),28)==words(1,start,sealed,0,0,0,0) and
                m.get(start+sealed-8,8)==words(0x12345678,0xF0010),"Native record and terminator")
        draws(payload,rows[at:at+count],mesh,colors,out)
        at += count
        out["bytes"] += sealed
        out["seal_"+str(sealed-used)] += 1
    require(at==n,"Glyph coverage")
    out["accepted"] += 1
    out["lists"] += chunks
    out["max_lists"] = max(out["max_lists"],chunks)


def pressure(m,out):
    items = [label(32767,glow=.8)]*64
    n = len(m.prior())
    start = BASE+n
    plan = list(batches(layout(m,wire(items))[0],start))
    chunks = len(plan)
    end = plan[-1][0]+plan[-1][2]
    base = RENDER-160
    k = m.word(m.next_mesh)
    bank = base+0x7B48
    controls = [
        (m.cursor+4,end-8),(NODE+8,end-BASE-8),(NODE+28,1+chunks),
        (NODE+20,n+8),(NODE+36,1),(NODE+40,1),(NODE+52,1),(NODE+61,1),
        (m.root+16,0x10001),(m.root+16,257),(m.pose+8,3),(m.pose+16,0),
        (m.pose+20,5),(m.state("poseStamp",4),132),(m.state("warmed",4),0),
        (base+0x8A64,0),(PEER+44,0),(PEER+24,TABLE),(bank+80,11),
    ]
    for row in (1,chunks,chunks+1):
        controls.extend((TABLE+28*row+4*i,1) for i in range(7))
    for p,v in controls:
        m.window(items)
        old = m.get(p,4)
        m.put(p,u32(v))
        require(not m.submit() and not m.native and not m.word(m.fault,1) and
                m.word(m.cursor)==start and not m.word(m.pending_pose) and m.word(m.next_mesh)==k,
                f"Admission control {out['blocked']}")
        m.put(p,old)
        out["blocked"] += 1
    for p in (start,end-1):
        m.window(items)
        m.put(bank,words(p,1))
        require(not m.submit() and not m.native,"Intersecting saved command")
        m.put(bank,bytes(8))
        out["bank"] += 1
    m.window(items,drop=True)
    require(not m.submit() and not m.native and not m.word(m.pending_pose),"Missing loader reset")
    m.window(items,peer=True)
    m.put(PEER+4,u32(start))
    require(not m.submit() and not m.native,"Active bank overlap")
    out["tail_and_peer"] += 2
    m.put(PEER+4,u32(BASE+ROOM))
    for source in (0x1F000000+112*1024-8,0x1F600000-400*1024+4):
        m.window(items)
        require(not m.submit(source) and not m.native and m.word(m.pending_pose),"Early gate")
        out["early"] += 1
    # Change an unused word *after* planning. The native call already published one list.
    m.window(items)
    m.mutate = lambda g:g.put(TABLE+28+16,u32(1))
    require(m.submit()==1 and m.word(m.fault,1) and len(m.snap)==1 and
            m.word(m.next_mesh)==k and not m.word(m.pending_pose),"Partial publication")
    m.mutate = None
    m.window(items)
    require(not m.submit() and not m.native and m.word(m.pending_pose) and m.word(m.fault,1),
            "Sticky failure must block repeat")
    out["partial"] += 1


def survey(programs,guests):
    sites = command_sites(programs)
    results = {}
    for pin,data in guests:
        reg = pin["region"]
        m = Packets(pin,data,programs[reg],sites[reg])
        out = Counter()
        pose(m,17)
        m.put(m.record+200,pack(-2,7,-10,1))
        require(tail(m,131)[0][1]==17,"Contribution")
        transfer(m,out)
        require((out["draws"],out["bytes"])==(4,704),"Single contribution consumption")
        test_layout(m,out)
        for w,short,peer in product(range(5),range(2),range(2)):
            items = [label((1,72,123,1256,31652)[i%5],(0xFFFFFFFF,0xA100D7FF)[i%2],
                           s=(.6,1,1.8)[i%3],glow=(-.5,0,.5)[i%3]) for i in range(64)]
            transfer(m,out,items,weight=w,omit=short,peer=peer)
        for n,g in product((1,9,11,32767),(0,-.8,.8)):
            transfer(m,out,[label(n,glow=g)]*64)
        pressure(m,out)
        out["linked_calls"] = m.calls
        results[m.region+"-"+m.build] = dict(out)
    require(len(results)==6 and all(v==next(iter(results.values())) for v in results.values()),
            "Regional coverage")
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
