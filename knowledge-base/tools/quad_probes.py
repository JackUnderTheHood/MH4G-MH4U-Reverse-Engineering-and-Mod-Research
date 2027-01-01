"""Trace the two screen-space selectors into stock calls and generated quad vertices."""
from __future__ import annotations

from itertools import product
from binding_probes import tail
from entry_checks import recover,targets
from frustum_probes import View,CAM,AUX,VIDEO,CTX,VIEW,pack,floats,near,words,u32,lookup as viewport
from native_index import require
from replay_native import ARENA
from stereo_probes import TRANSFER,KEYS
from stock_flow import REGIONS

OUTPUT = ARENA+0x90000
TARGET = OUTPUT+0x10000
SURFACE = TARGET+0x800
SOURCE = TARGET+0x1000


def lookup(images):
    rows = viewport(images)
    extra = recover(images,{11665:(0,0x168)})
    for g,r in rows.items():
        r.update(extra[g])
        im = images[g]
        targets(im,r,((11665,68,11677),(11665,232,11679),(11665,0x1A8,11678),
                      (11665,0x1BC,11696),(11665,0x1E4,11681),(11665,0x260,11702),
                      (11665,0x27C,11687),(11665,0x384,24500),(11665,0x390,11671),
                      (11665,0x4A4,24500),(11665,0x4D0,11688),(11665,0x630,11707),
                      (11665,0x704,14085),(11665,0xBE4,21239),(24500,28,11679),
                      (24500,168,11710),(24500,184,11708)))
        r[11709] = tail(im,r[24500]+280)
    return rows


class Quads(View):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.services.update({r[k]:lambda *_:0 for k in (
            11702,11687,11707,14085,21239,11710)})
        self.reset()

    def reset(self):
        self.view()
        self.put(CTX+28,words(OUTPUT,OUTPUT,OUTPUT+0x1000))
        self.put(CTX+0x12C,words(0,0,240,400))
        self.put(TARGET,bytes(8192))
        self.put(TARGET+0xA4,u32(SOURCE))
        self.put(TARGET+0x11C,u32(SURFACE))
        self.put(TARGET+0xEC,u32(SURFACE))
        self.put(SURFACE+52,u32(SURFACE+128))
        self.put(SURFACE+128,u32(SOURCE))
        self.put(SOURCE+24,u32(240|(400<<16)))


def snapshots(m):
    data = words(*range(1,1085))
    base = CTX+0x120
    chosen = (128,132,131,134,135,257,0,1)
    for n,expand,level in product((0,1,35,1024),range(2),range(5)):
        m.reset()
        m.put(CTX+4,u32(n))
        m.put(base,data)
        m.put(CTX+0x66E8,u32(level))
        p = CTX+0x1210+level*0x10F0
        m.call(11677,CTX,expand)
        if expand:
            expected = data[:240+4*n]
        else:
            expected = data[:208]+words(*(61+k for k in chosen))
        require(m.word(CTX+0x66E8)==level+1 and m.get(p,len(expected))==expected,"Saved scope")
        m.put(base,bytes(len(data)))
        m.call(11671,CTX,expand)
        require(m.word(CTX+0x66E8)==level and m.get(base,len(expected))==expected,"Popped scope")
        if not expand:
            require(all(m.word(CTX+0x210+k*4)==61+k for k in chosen),"Selective restoration")
    for i,tag in ((11681,1),(11688,5),(11696,0)):
        for slot in range(4):
            m.reset()
            m.put(CTX+56,u32(slot))
            m.put(CTX+96,data[:128])
            m.put(CTX+0x410,u32(127))
            m.call(i,CTX)
            require(m.word(CTX+20)==TRANSFER+144 and m.word(CTX+56)==slot+1 and
                    m.word(KEYS+slot*8+4)==TRANSFER and m.get(TRANSFER,8)==words(11<<24,tag),
                    "View packet")
            if i==11696:
                require(m.get(TRANSFER+16,128)==data[:128],"Projection pair")
            if i==11688:
                require(m.word(TRANSFER+8)==127,"Single-view parameter")


def states(m):
    for stage,resources,enable in product((0,4,5,10,15),range(4),range(2)):
        m.reset()
        m.put(CTX+0x1B8,u32(0xFFE1))
        m.put(CTX+0x1E4,u32(TARGET))
        m.put(TARGET+16,u32(enable<<16))
        m.put(TARGET+0x12C,u32(enable))
        m.put(TARGET+20+4*stage,u32(SURFACE if resources&1 else 0))
        m.put(TARGET+84+4*stage,u32(SURFACE if resources&2 else 0))
        m.put(SURFACE+56,u32(SURFACE+132))
        m.put(SURFACE+132,u32(SOURCE+64))
        m.call(11678,CTX,stage)
        option = 64 if enable and stage in (4,5) else 32 if enable and stage==10 else 0
        require(m.word(CTX+0x1B8)==0xFFE0|stage and len(m.events)==int(resources!=0),"Stage switch")
        if resources:
            require(m.events[0]==(m.r[11702],CTX,SOURCE if resources&1 else 0,
                                  SOURCE+64 if resources&2 else 0,option),"Stage resource pair")
        m.call(11678,CTX,stage)
        require(not m.events,"Redundant binding")
    for old,point in product((0,1,0xFF),range(5)):
        m.reset()
        m.put(CTX+0x128,u32(old))
        m.put(AUX,m.get(CTX+0x12C,16)+u32(0))
        m.put(AUX+4*point,u32(77))
        m.call(11679,CTX,AUX)
        require(m.word(CTX+0x128)==old|(8 if point<4 else 0) and
                m.get(CTX+0x12C,16)==m.get(AUX,16),"Rectangle dirty bit")


def vertices(rect,dims):
    x,y,r,b = rect
    w,h = dims
    return (-1,1,x/w,b/h,-1,-1,x/w,y/h,1,1,r/w,b/h,1,-1,r/w,y/h)


def geometry(m):
    for n,stride,mode in product((1,4,13),(12,16,20),(0,16,64)):
        m.reset()
        m.put(CTX+76,u32(mode))
        m.put(CTX+0x1C0,u32(7))
        for seq in range(2):
            p = m.call(11708,CTX,n,stride)
            if mode:
                require(not p and m.word(CTX+28)==OUTPUT and not m.word(CTX+56),"Blocked writer")
                continue
            cmd = m.word(KEYS+8*seq+4)
            require(p==OUTPUT+n*stride*seq and m.word(CTX+28)==p+n*stride and
                    m.word(CTX+56)==seq+1 and m.get(CTX+0x100,1)==bytes([stride]) and
                    m.word(cmd)==7<<28 and m.get(cmd+16,12)==words(TRANSFER,n,n*seq) and
                    m.word(CTX+0x118)==n*(seq+1),"Vertex stride and draw counter")
    for rect,dims,mode in product(((0,0,240,400),(8,4,218,300),(-6,27,321,251)),
                                  ((240,400),(128,512)),(0,1,8,16,64)):
        m.reset()
        m.put(OUTPUT,bytes(64)+b"edge")
        m.put(CTX+76,u32(mode))
        m.put(AUX,words(*(x&0xFFFFFFFF for x in (*rect,*dims))))
        m.run(24500,m.r[24500],VIDEO,CTX,AUX,AUX,stack=(AUX+16,),stubs=m.services)
        require(m.word(CTX+0x1DC)==0x3283002 and m.get(OUTPUT+64,4)==b"edge" and
                m.word(CTX+76)==mode&~24,"Quad state")
        if mode in (16,64):
            require(m.word(CTX+56)==0 and m.get(OUTPUT,64)==bytes(64),"Rejected vertex space")
        else:
            require(m.word(CTX+56)==1 and near(floats(m.get(OUTPUT,64)),vertices(rect,dims)),
                    "Clip and texture coordinates")


def route(m):
    for active,stereo,aa,side,gate,skip in product(range(2),repeat=6):
        m.reset()
        m.put(VIDEO+0x6BA4,u32((active<<6)|(stereo<<24)|(aa<<10)))
        m.put(VIEW+0xE08,bytes([gate]))
        m.put(TARGET+16,u32(skip<<17))
        m.put(CAM+22,bytes([side]))
        m.call(19022,CAM,CTX)
        bits = m.word(CTX+0x1BC)&192
        m.call(11665,CTX,TARGET,0,0)
        special = active and aa and not side and not stereo and gate and not skip
        expected = [0,1,16,2,16] if special else [5] if gate and not bits else [0,1]
        markers = []
        for i in range(m.word(CTX+56)):
            ptr = m.word(KEYS+8*i+4)
            tag = m.word(ptr)>>24
            require(tag in (11,16),"Packet tag")
            markers.append(m.word(ptr+4) if tag==11 else tag)
        require(markers==expected and m.trace.count(m.r[24500])==2*int(special),
                "Stereo, single-view and two-quad paths")
        if special:
            require(m.get(OUTPUT,128)==pack(*vertices((0,0,240,400),(240,400)))*2,"Two quads")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Quads(images[reg],reg,r)
        snapshots(m)
        states(m)
        geometry(m)
        route(m)
        counts = {i:n for i,n in m.summary.items() if i!=19022}
        require(all(counts.values()) and (not out or out==counts),"Quad coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
