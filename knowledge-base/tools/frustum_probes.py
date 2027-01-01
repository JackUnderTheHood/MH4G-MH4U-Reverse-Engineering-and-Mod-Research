"""Verify native viewport bounds and distinguish the 2D AA and stereo selectors."""
from __future__ import annotations

from itertools import product
from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from pose_probes import pack,floats,near
from replay_native import ARENA,u32
from stereo_probes import Display,VIDEO,CTX,VIEW,SERV,TEX,LIVE,words,lookup as display
from stock_flow import REGIONS

CAM = ARENA+0x88000
AUX = CAM+0x4000
IDENTITY = pack(*(int(i%5==0) for i in range(16)))
PROJECTION = pack(2,0,0,0,0,4,0,0,0,0,-1.25,-1,0,0,-2.25,0)


def lookup(images):
    rows = display(images)
    extra = recover(images,{19022:(0,0x100)})
    for g,r in rows.items():
        r.update(extra[g])
        im = images[g]
        targets(im,r,((19022,36,19020),(19022,0x690,10254),(19022,0x6A4,10255),(19022,0x6D4,10256),
                      (19022,0x1544,11672),(19022,0x1564,14073),(19022,0x1574,14086),
                      (11672,0x624,11679),(10254,24,10258),(10255,28,381),(10258,24,469),
                      (10256,0x2CC,10201),(10256,0x2D8,10199),(10256,0x304,10200)))
    return rows


class View(Display):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.services.update({r[i]:lambda *_:0 for i in (11672,14073,14086)})
        identity = self.word(r[19022]+0x1118)
        require(identity==self.word(r[19022]+0x1120)+64 and
                0x1090000<identity<0x1200000,"Fixture identity")
        self.uc.mem_map((identity-64)&~4095,8192,self.lib.UC_PROT_READ)
        self.uc.mem_write(identity-64,IDENTITY*2)

        self.limit = self.word(r[10256]+0x32C)
        require(0x1090000<self.limit<0x1200000,"Stereo scale")
        self.uc.mem_map(self.limit&~4095,4096,self.lib.UC_PROT_READ)
        self.uc.mem_write(self.limit+12,pack(100))

    def view(self,flags=0):
        self.wipe()
        self.put(CAM,bytes(0x200))
        self.put(CAM+16,u32(1))
        self.put(CAM+0x98,IDENTITY+PROJECTION)
        self.put(CAM+0x198,pack(7,100,1,1))
        self.put(VIDEO+0x6C20,words(240,400))
        self.put(LIVE,u32(flags))
        self.put(CTX+0x1BC,u32(0x4100))


def vector(m,*args):
    for j,value in enumerate(args):
        m.uc.reg_write(m.a.UC_ARM_REG_S0+j,int.from_bytes(pack(value),"little"))


def orientation(m):
    for mode in range(6):
        m.put(AUX,pack(*range(1,17)))
        m.call(10199,AUX,mode)
        x,y = (1,2,3,4),(5,6,7,8)
        a,b = (-1,-2,-3,-4),(-5,-6,-7,-8)
        require(floats(m.get(AUX,64))==(x+y,y+a,a+b,b+x,x+y,y+a)[mode]+tuple(range(9,17)),
                "Screen rotation")
    for l,r in ((-1,1),(0,3),(-2,1)):
        for b,t in ((-2,2),(1,4)):
            for n,f in ((3,6),(1,100)):
                vector(m,l,r,b,t,n,f)
                m.call(10201,AUX)
                expected = (2*n/(r-l),0,(r+l)/(r-l),0,0,2*n/(t-b),(t+b)/(t-b),0,
                            0,0,f/(f-n),f*n/(f-n),0,0,-1,0)
                require(near(floats(m.get(AUX,64)),expected),"Frustum")


def rotated_views(m):
    from math import hypot
    def unit(v):
        return tuple(c/hypot(*v) for c in v)
    def cross(p,q):
        return tuple(p[k-2]*q[k-1]-p[k-1]*q[k-2] for k in range(3))
    eye = (2,3,5)
    for up,delta in (((0,1,0),(1,0,0)),((1,0,0),(0,0,-1)),((0,1,0),(3,0,-4)),
                     ((0,0,1),(0,-1,0)),((0,2,1),(1,2,-1))):
        m.put(AUX,pack(*eye,*up,*(a+b for a,b in zip(eye,delta))))
        m.call(10200,CAM,AUX,AUX+12,AUX+24)
        front = unit(delta)
        right = unit(cross(front,up))
        top = cross(right,front)
        want = []
        for axis in (right,top,tuple(-x for x in front)):
            want.extend((*axis,-sum(a*b for a,b in zip(axis,eye))))
        require(near(floats(m.get(CAM,48)),want),"Rotated view")
        m.call(10258,CAM,AUX,AUX+12)
        require(near(floats(m.get(AUX,48)),(*eye,*right,*top,*front)),"Recovered frame")
    for x in (-2,0,0.5,3):
        m.put(CAM,pack(x,1,2,7,0,2,1,9,0,0,-1,-4))
        m.put(AUX,b"K"*48)
        require(m.call(469,AUX,CAM)==int(bool(x)),"Invertible camera")
        if not x:
            require(m.get(AUX,48)==b"K"*48,"Singular inverse modified output")
            continue
        p,q = (floats(m.get(t,48))+(0,0,0,1) for t in (CAM,AUX))
        for a,b in ((p,q),(q,p)):
            values = [sum(a[4*i+k]*b[4*k+j] for k in range(4)) for i,j in product(range(4),repeat=2)]
            require(near(values,floats(IDENTITY)),"Affine product")


def cameras(m):
    for x,y,z in product((-5,2),(-4,6),(-1,10)):
        m.put(AUX,pack(x,y,z,0,1,0,x,y,z-1))
        m.call(10200,CAM,AUX,AUX+12,AUX+24)
        require(near(floats(m.get(CAM,48)),(1,0,0,-x,0,1,0,-y,0,0,1,-z)),"Eye, up, target")
        m.call(469,AUX,CAM)
        require(near(floats(m.get(AUX,48)),(1,0,0,x,0,1,0,y,0,0,1,z)),"Affine inverse")
        m.call(10258,CAM,AUX,AUX+12)
        frame = (x,y,z,1,0,0,0,1,0,0,0,-1)
        require(near(floats(m.get(AUX,48)),frame),"Extract frame")
        m.put(AUX,pack(-1,1,-.5,.5,1,100))
        m.call(10254,AUX,CAM)
        require(near(floats(m.get(AUX+24,48)),frame),"Store frame")
        for strength in (0,7):
            vector(m,strength)
            m.call(10255,AUX)
            require(m.get(AUX+72,4)==pack(strength),"Camera scalar")
            for slide,off,weight,distance in product((0,.5,1),range(2),(.5,1),(10,100,120)):
                m.slider(slide,off)
                vector(m,distance,weight)
                m.run(10256,m.r[10256],AUX,AUX+256,AUX+512,AUX+768,stack=(AUX+1024,0))
                shift = (distance*strength*weight*slide/2/(100-distance)
                         if distance<100 and not off else 0)
                require(near(floats(m.get(AUX+76,20)),(2*distance,distance,1,100,shift)),
                        "Stereo displacement")
                for delta,side in ((256,1),(768,-1)):
                    require(near(floats(m.get(AUX+delta,64)),
                                 (1,0,side*shift/distance,0,0,2,0,0,0,0,100/99,100/99,0,0,-1,0)) and
                            near(floats(m.get(AUX+delta+256,48)),(1,0,0,-x+side*shift,0,1,0,-y,0,0,1,-z)),
                            "Paired frusta and views")


def rectangle(m):
    sentinel = (3,5,11,13)
    for screen,side,selector in product(range(2),range(2),range(12)):
        m.view()
        m.put(VIDEO+0x6C28,u32(screen*TEX))
        m.put(CAM+21,bytes([selector,side]))
        m.put(CAM+36,words(*sentinel))
        m.call(19020,CAM)
        y = 80 if screen and side else 0
        mid = (y+400)//2
        index = selector if screen or selector==1 else 0
        zones = ((0,y,240,400),sentinel,(0,y,240,mid),(0,mid,240,400),(0,y,120,400),
                 (120,y,240,400),(0,y,120,mid),(0,mid,120,400),(120,y,240,mid),(120,mid,240,400))
        require(m.get(CAM+36,16)==words(*(zones[index] if index<10 else sentinel)),"Viewport selector")


def passes(m):
    for on,side,enable,slide,aa,mode in product(range(2),range(2),range(2),range(2),range(2),range(3)):
        flags = (enable<<6)|(slide<<24)|(aa<<10)
        m.view(flags)
        m.put(CAM+16,u32(on))
        m.put(CAM+22,bytes([side]))
        m.put(TEX+0x128,u32(mode))
        m.put(CTX+0x1BC,u32(0x41C0))
        require(m.call(19022,CAM,CTX)==on,"Active view")
        if not on:
            require(not m.events and m.word(CTX+0x1BC)==0x41C0,"Inactive view")
            continue
        upper = not side and enable
        bits = (128 if slide else aa*64) if upper else 0
        require(m.word(CTX+0x1BC)==0x4100|bits and (m.r[10256] in m.trace)==bool(upper) and
                [e[0] for e in m.events]==[m.r[i] for i in (11672,14073,14086)],"AA or stereo lane")
        if upper:
            offset = ((-1/240,-1/400),(0,-1/400),(-1/960,-1/1600))[mode]
            require(near(floats(m.get(CTX+128,8)),(0,0) if slide else offset) and
                    near(floats(m.get(CTX+192,8)),(0,0)),"Projection sample offset")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = View(images[reg],reg,r)
        orientation(m)
        rotated_views(m)
        cameras(m)
        rectangle(m)
        passes(m)
        counts = dict(m.summary)
        require(all(counts.values()) and (not out or out==counts),"Projection count")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
