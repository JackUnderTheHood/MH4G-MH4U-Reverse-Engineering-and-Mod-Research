"""Connect the active camera to native view constants and the independently ordered command groups."""
from __future__ import annotations

from itertools import product

from actor_probes import load_word
from entry_checks import recover,targets
from frustum_probes import vector,IDENTITY,PROJECTION
from quad_probes import Quads,CAM,AUX,VIDEO,CTX,VIEW,pack,floats,near,words,u32,lookup as quads
from native_index import require
from replay_native import ARENA
from stereo_probes import TRANSFER,KEYS
from stock_flow import REGIONS

TABLE = ARENA+0xE0000
DEFAULT = TABLE+4096
OUTPUT = TABLE+8192
V,P,RECT = TABLE+0x4000,TABLE+0x4100,TABLE+0x4200
EVENT,COMMON,OBJECT = TABLE+0x5000,TABLE+0x6000,TABLE+0x7000
DISPATCH = 0x100084
BLOCKS = (0x200,0x210,0x218,0x20C)


def lookup(images):
    rows = quads(images)
    other = recover(images,{11672:(0,0x58C),19017:(0,0x19C)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(other[reg])
        targets(im,r,((19022,0x1544,11672),(11672,0x624,11679),(11672,0x684,21257),
                      (11672,0x6DC,4501),(11672,0x820,4501),(11672,0xBC8,4501),
                      (11672,0x1D14,4501),(11672,0x1DE4,11688),
                      (19017,0x98,11678),(19017,0x104,19022),(19017,0x130,11665),(19017,0x158,11665),
                      (19017,0x398,19051),(19017,0x7AC,19051),(19017,0x818,11711),
                      (19051,92,11698),(19051,260,19963),(19051,304,23942),(19051,440,11678),
                      (19051,524,11669),(19051,0x444,19963)))
        r["world"] = load_word(im,r[11672]+0xEB8)
    return rows


class Matrix(Quads):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.budget = 150000
        del self.services[r[11672]]
        self.bind(r["world"],VIEW)
        self.bind(self.word(r[19017]+0x440),EVENT)
        self.bind(self.word(r[19017]+0x43C),COMMON)
        self.services.update({r[i]:lambda *_:0 for i in (11665,11711)})
        self.services[DISPATCH] = lambda *_:0
        self.put(EVENT,u32(EVENT+128))
        self.put(EVENT+128+52,u32(DISPATCH))

    def setup(self,flags=0,widths=(128,128,128,128)):
        self.view(flags)
        self.put(CTX+8,u32(TABLE))
        self.put(CTX+20,words(OUTPUT,OUTPUT+0x2000))
        self.put(OUTPUT,bytes(0x2000))
        for n,(slot,count) in enumerate(zip(BLOCKS,widths)):
            d = TABLE+0x400+n*64
            self.put(TABLE+slot,u32(d))
            self.put(d+20,words(count,0,0,DEFAULT))
        self.put(VIEW,bytes(0x1100))
        self.put(COMMON,bytes(0x100))
        self.put(TABLE+0x614,u32(TABLE+0x500))
        self.put(TABLE+0x500+20,u32(40))
        self.put(V,IDENTITY)
        self.put(P,PROJECTION)
        self.put(RECT,words(0,0,240,400))


SIZES = (16,80,24,8)


def mul(a,b):
    return tuple(sum(a[i*4+k]*b[k*4+j] for k in range(4)) for i,j in product(range(4),repeat=2))


def point(x,m):
    return tuple(sum(x[k]*m[k*4+j] for k in range(4)) for j in range(4))


def planes(matrix):
    from math import hypot
    x,y,z,w = (matrix[k::4] for k in range(4))
    rows = []
    for v,sign in ((x,-1),(x,1),(y,-1),(y,1),(z,-1),(z,0)):
        p = [a+sign*b for a,b in zip(w,v)] if sign else z
        rows.extend(k/hypot(*p[:3]) for k in p)
    return rows


def inverse(a,b):
    return near(mul(a,b),floats(IDENTITY),0.0001) and near(mul(b,a),floats(IDENTITY),0.0001)


def camera(m):
    for move,rotation,extent,side,extra in product(((0,0,0),(3,4,5),(-2,7,-3)),
            ((1,0),(.8,.6),(0,-1)),(0,1),range(2),range(2)):
        widths = tuple(n+extra for n in SIZES)
        m.setup(0,widths)
        c,s = rotation
        view = (1,0,0,0,0,c,s,0,0,-s,c,0,*move,1)
        projection = (1.5,0,0,0,0,2,0,0,.2*extent,-.1*extent,-1.1,-1,0,0,-1.5,0)
        prod = mul(view,projection)
        m.put(V,pack(*view))
        m.put(P,pack(*projection))
        m.put(VIEW+24+22,bytes([side]))
        m.put(DEFAULT,pack(*(117 for _ in range(128))))
        vector(m,10)
        m.call(11672,CTX,V,P,RECT)
        cursor = OUTPUT
        for k,n in zip(BLOCKS,widths,strict=True):
            require(m.word(CTX+0x210+k)==cursor,"Constant block placement")
            cursor += (4*n+15)&~15
        a,b,d,e = (m.word(CTX+0x210+k) for k in BLOCKS)
        stored = [floats(m.get(b+64*j,64)) for j in range(5)]
        require(near(floats(m.get(a,64)),prod) and near(stored[0],view) and near(stored[2],projection)
                and inverse(view,stored[1]) and inverse(projection,stored[3]) and inverse(prod,stored[4]),
                "View, projection, composition and inverses")
        require(near(floats(m.get(d,96)),planes(prod),0.0002),"Inward planes")
        require(near(floats(m.get(e,12)),stored[1][12:15]) and
                near(floats(m.get(CTX+0x1A8,12)),stored[1][12:15]) and m.get(e+28,4)==pack(10),
                "Camera and last scalar")
        require(m.word(CTX+20)==cursor+144 and m.word(CTX+56)==1 and m.word(KEYS+4)==cursor
                and m.get(cursor,12)==words(11<<24,5,a) and not m.events,"View marker")
        if extra:
            require(m.get(a+64,4)==pack(117) and m.get(b+320,4)==pack(117),"Initialized tail")


def interpolate(m):
    for mix,origin in product((-.5,0,.125,.5,1,1.5),((0,0,0),(1,1,1),(-7,2,4))):
        m.setup(0,SIZES)
        m.put(VIEW+0xD9C,pack(mix))
        m.put(CTX+224,pack(*origin))
        unit = floats(IDENTITY)[:12]
        m.put(CAM+0x98,pack(*unit,3,4,5,1))
        m.put(CAM+0x118,pack(*unit,7,12,17,1))
        m.put(CAM+0x158,pack(5,0,0,0,0,2,0,0,0,0,-1.25,-1,0,0,-2.25,0))
        m.call(19022,CAM,CTX)
        k = max(mix,0)
        pre = (*unit,3+4*k,4+8*k,5+12*k,1)
        projection = (2+3*k,0,0,0,0,4-2*k,0,0,0,0,-1.25,-1,0,0,-2.25,0)
        stored = floats(m.get(OUTPUT,64))
        require(near(stored,mul((*unit,*(pre[12+i]-origin[i] for i in range(3)),1),projection)),
                "Transition and origin")
        raw = (2,5,-40,1)
        shifted = tuple(raw[i]+origin[i] for i in range(3))+(1,)
        expected = point(raw,mul(pre,projection))
        require(near(point(shifted,stored),expected) and
                (near(point(raw,stored),expected)==(origin==(0,0,0))),"Coordinate basis")

def ortho(w,h,n=0,f=1):
    return (2/w,0,0,0,0,2/h,0,0,0,0,1/(n-f),0,0,0,n/(n-f),1)


def common(m):
    for w,h,near_z,far_z in product((240,400,511),(240,320,400),(0,1),(5,100)):
        vector(m,w,h,near_z,far_z)
        m.call(19963,P)
        require(near(floats(m.get(P,64)),ortho(w,h,near_z,far_z)),"Orthographic bounds")
    for a,b in product((1,3,-4),(1,-7,8)):
        m.put(OBJECT+76,pack(a))
        m.put(OBJECT+92,pack(b))
        m.call(23942,OBJECT)
        require(near(floats(u32(m.uc.reg_read(m.a.UC_ARM_REG_S0))),(b/a,)),"Stereo ratio")
    for tag in range(16):
        m.put(CTX+0x410,u32(OUTPUT+tag))
        require(m.call(11698,CTX)==OUTPUT,"Untag projection")
    for idx,active,stereo,enabled,size in product((0,1,5,7),range(2),range(2),range(2),
                                                ((0,0,240,400),(10,30,220,321))):
        m.setup(enabled<<6,SIZES)
        m.put(VIEW+28+424*idx,u32(OBJECT*active))
        m.put(VIEW+0xDF4,pack(2,5))
        m.put(VIEW+0xE04,pack(6))
        m.put(OUTPUT+4096,PROJECTION)
        m.put(CTX+0x410,u32(OUTPUT+4096+7))
        m.put(CTX+0x1BC,u32(idx*2|stereo<<7))
        m.put(CTX+0x12C,words(*size))
        m.call(19051,COMMON,CTX)
        width,height = size[2]-size[0],size[3]-size[1]
        state = 3*height/5 if active and stereo else 0
        q = m.word(CTX+0x824)
        require(q==OUTPUT and m.word(CTX+20)==q+160 and m.get(q,64)==(PROJECTION if active else IDENTITY)
                and near(floats(m.get(q+64,64)),ortho(width,height)) and
                near(floats(m.get(q+128,16)),(state,width//2,height//2,0),0.0001)
                and m.word(q+144)==active*stereo*enabled,"Published Common state")
    for (a,b,c),flags,side in product(((3,2,5),(8,4,1),(1,4,-1),(2,5,0)),(0,1,64,128,0x1040),(0,1)):
        m.setup(flags,SIZES)
        m.put(VIEW+28,u32(OBJECT))
        m.put(VIEW+0xDF4,pack(a,b))
        m.put(VIEW+0xE04,pack(c))
        m.put(CTX+0x410,u32(OUTPUT+4096+7))
        m.put(CTX+0x1BC,u32(128*side))
        m.put(CTX+0x12C,words(9,15,240,299))
        m.put(COMMON+168,b"A"*16)
        m.put(OUTPUT+144,b"E"*20)
        m.call(19051,COMMON,CTX)
        enabled = int(bool(flags&64 and side))
        require(near(floats(m.get(OUTPUT+128,16)),(side*284*c/(a*b),115,142,0),0.0001)
                and m.get(OUTPUT+144,20)==u32(enabled)+b"E"*16 and
                m.get(COMMON+168,16)==bytes([enabled])+b"A"*15,"Common tail and scale")


def multiple(m):
    for mask,side in product(range(256),range(2)):
        m.setup(0,SIZES)
        for i in range(8):
            slot = VIEW+24+424*i
            m.put(slot,m.get(CAM,424))
            m.put(slot+16,bytes((int(bool(mask&1<<i)),0,0,0,7,0,side,255,255)))
            m.put(slot+4,u32(0))
            m.put(slot+0x98+48,pack(i,-2,3,1))
        m.call(19017,VIEW,CTX,TABLE+0x900,side)
        n = mask.bit_count()
        require(m.word(CTX+20)==OUTPUT+816*n and m.word(CTX+56)==n and len(m.events)==5*n,
                "Multiple accepted camera slots")
        accepted = [i for i in range(8) if mask&1<<i]
        for j,i in enumerate(accepted):
            p = OUTPUT+816*j
            require(m.word(KEYS+8*j+4)==p+512 and m.get(p+64+48,16)==pack(i,-2,3,1) and
                    m.get(p+656,64)==IDENTITY,"Slot order and Common identity")
        if n:
            require(m.word(CTX+0x1BC)&63==side|accepted[-1]<<1 and
                    m.word(CTX+0x824)==OUTPUT+816*n-160,"Last active slot")


def slots(m):
    basis = (1,0,0,0,0,.8,.6,0,0,-.6,.8,0,3,4,5,1)
    for index,active,blocked,side,group,present in product(range(8),range(2),range(2),range(2),range(2),range(2)):
        m.setup(0,SIZES)
        slot = VIEW+24+424*index
        m.put(slot,m.get(CAM,424))
        m.put(slot+16,bytes((active,0,blocked,0,7,0,side,255,255)))
        m.put(slot+4,u32(OBJECT*present))
        m.put(OBJECT+64,pack(1,2,3)+bytes(20)+pack(4,2,7))
        m.put(slot+152,pack(*basis))
        origin = (1,-2,3,0)
        m.put(VIEW+0xD80,pack(*origin))
        m.call(19017,VIEW,CTX,TABLE+0x900,group)
        good = active and not blocked and side==group
        require(bool(m.events)==bool(good) and (m.r[19022] in m.trace)==bool(good) and
                (m.r[19051] in m.trace)==bool(good),"Camera admission")
        if not good:
            continue
        adjusted = (*basis[:12],*(a-b for a,b in zip(basis[12:],point(origin,basis))))
        require(m.get(CTX+224,16)==pack(*origin) and m.word(CTX+0x1BC)&63==group|index<<1 and
                [e[0] for e in m.events]==[m.r[14073],m.r[14086],m.r[11665],DISPATCH,m.r[11711]],
                "View dispatch")
        require(near(floats(m.get(OUTPUT,64)),mul(adjusted,floats(PROJECTION))) and
                m.get(OUTPUT+508,4)==pack(5 if present else 100),"Local view and distance")
        require(m.get(OUTPUT+656,64)==(m.get(OUTPUT,64) if present else IDENTITY),"Common camera")


def survey(images):
    rows = lookup(images)
    result = {}
    for reg,r in rows.items():
        m = Matrix(images[reg],reg,r)
        camera(m)
        interpolate(m)
        common(m)
        slots(m)
        multiple(m)
        counts = {i:m.summary[i] for i in (11672,11698,19017,19051,19963,23942)}
        require(all(counts.values()) and (not result or result==counts),"Camera coverage")
        result = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in result.items()}
