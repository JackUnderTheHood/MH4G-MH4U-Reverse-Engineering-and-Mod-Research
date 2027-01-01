"""Check effect coordinate banks, conditional wrapping, control points and time providers."""
from itertools import product
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, measure
from replay_native import ARENA, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
SYS = ARENA+0x70000
OUT = ARENA+0xb0000

STARTS = (5535,5851,5853,5854,6304,6305,18806,18816,18832,18835,19995,23463)


def lookup(images):
    starts = recover(images,{6304:(0,0x208),6305:(0,0x1ac),5853:(0,0xa8),24830:(0xaa8,0xc8)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((6304,0x38,5851),(6305,0x2c,5854),(5851,0x60,5535),(5851,0x74,23463),
                      (5851,0x84,18816),(5854,0x68,23463),(5854,0x16c,18816),
                      (18816,0x38,18806),(18816,0x120,18835),(18816,0x14c,18832),
                      (18832,0x250,19995)))
        for k,i,off in (("table",5535,0x24),("init",5851,0x2f0),("fallback",5853,0xa8),
                        ("clock",23463,0x60),("matrix",19995,0xac),("tag",19995,0xa8)):
            r[k] = load_word(im,r[i]+off)
        r["coefficients"] = r[24830]+0xaa8
        require(load_word(im,r["coefficients"]+0xd8)==r["matrix"],"Matrix initializer")
        require(r["table"]==load_word(im,r[6304]+0x208),"Shared random table")
    return starts


COUNT = 4096
OFFSET = 0x180
POINTS = (0,4,8,12,16)
ROW = ((0,1,-2),(4,3,2),(8,7,-2),(12,5,4),(16,1,-2))
TABLE = (1,-11/6,1,-1/6,0,3,-2.5,.5,0,-1.5,2,-.5,0,1/3,-.5,1/6)


def packed(*vs):
    return b"".join(u32(v) for v in vs)


def delta(x,y,e=1.e-5):
    require(abs(x-y)<=e,"Unexpected curve value")


class Coordinates(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.samples = struct.unpack("<4096f",self.get(r["table"],4*COUNT))
        require(0<=min(self.samples)<=max(self.samples)<=1 and self.get(r["init"],8)==bytes(8),
                "Coordinate constants")
        for key,w in (("matrix",128),("fallback",12)):
            self.data(r[key],w)
        self.globals(clock=SYS)
        self.uc.mem_write(r["fallback"],f32(9,-4,3))
        self.call("coefficients",allow=((r["matrix"],128),))
        require(self.summary.pop("coefficients")==1 and self.get(r["matrix"],64)==f32(*TABLE),
                "Native curve basis")
        self.put(OWNER+0x30,u32(DATA))

    def result(self):
        return struct.unpack("<f",self.bits())[0]


def readout(m):
    for seed in (0,1,4094,4095,4097,65537,MASK):
        m.put(OWNER+0x48,u32(seed))
        m.call(5535,OWNER,allow=((OWNER+0x48,4),))
        require(m.word(OWNER+0x48)==(seed+1)&MASK and m.bits()==f32(m.samples[(seed+1)%COUNT]),"Sample wrap")
    for parent,provider in product((0,PEER),range(8)):
        m.put(OWNER+4,u32(STATE))
        m.put(OWNER+128,u32(17))
        m.put(STATE+0x10c,u32(31))
        m.put(STATE+0x1d0,u32(parent))
        m.put(PEER+0x10c,u32(43))
        m.put(SYS+100,u32(89))
        m.put(OUT+20,u32(4096))
        m.put(DATA,u32((provider<<24)|0xe0000011))
        require(m.call(23463,OWNER,DATA,OUT)==(4096,17,31,43 if parent else 31,89,4096,4096,4096)[provider],
                "Source of the control time")
    for index,present,t in product((0,1),(0,1),(0,.25,1)):
        m.put(OWNER+0x1ac,u32(present*PEER))
        m.put(OWNER+0xe4,u32(index<<8))
        m.put(PEER+16,f32(0,2,4,10,4,6,8,12))
        m.singles(t)
        m.call(5853,OUT,OWNER,allow=((OUT,16),))
        x = 4*(t if index else 1-t)
        require(m.get(OUT,16)==(f32(x,x+2,x+4,0) if present else f32(9,-4,3,0)),"Paired vector read")


def lagrange(values,t):
    result = 0
    for i,y in enumerate(values):
        for j in range(4):
            if i!=j:
                y *= (t-j)/(i-j)
        result += y
    return result


def modes(m):
    blob = b"".join(u32(x)+f32(y,k) for x,y,k in ROW)
    m.put(DATA+4,blob)
    for seed in (0,.5,-.25):
        v = [a+seed*b for _,a,b in ROW]
        for j in (0,1):
            m.put(STATE,f32(*v[j:j+4]))
            m.put(OUT,bytes([110])*24)
            m.call(19995,OUT,STATE,allow=((OUT,4),(OUT+8,16)))
            require(m.word(OUT)==m.r["tag"] and m.word(OUT+4)==0x6e6e6e6e,"Coefficient owner")
            expected = [sum(TABLE[4*n+k]*v[n+j] for n in range(4)) for k in range(4)]
            for x,y in zip(struct.unpack("<4f",m.get(OUT+8,16)),expected):
                delta(x,y)
        for j,t in product(range(4),(.25,.5,.75)):
            p = min(max(j-1,0),1)
            four = lagrange(v[p:p+4],t+j-p)
            a,b = v[j:j+2]
            line = a+(b-a)*t
            curve = line if j==3 else line+(v[j+2]+a-2*b)*t*t*(t-1)
            for entry,target in ((18832,four),(18835,curve)):
                m.singles(seed,t)
                m.call(entry,5,DATA+4,0,j)
                delta(m.result(),target)
            for mode,target in enumerate((line,curve,four,a,0)):
                m.put(DATA,u32(5|(mode<<27)))
                m.singles(seed)
                m.call(18816,DATA,int(4*(j+t)))
                delta(m.result(),target)


def spans(m):
    m.put(DATA,b"".join(u32(x+4)+f32(y,z) for x,y,z in ROW))
    for wrap,n,t in product((0,1),(1,5),range(33)):
        m.put(OUT,bytes([0x44])*24)
        m.call(18806,OUT,n,DATA,12,stack=(wrap,t),allow=((OUT,16),(OUT+20,4)))
        if n==1 or (not wrap and t<=4) or (wrap and t in (4,20)):
            j,key,w = 0,2,0.
        elif not wrap and t>=20:
            j,key,w = 4,3,0.
        else:
            local = t if not wrap else (20-(4-t)%16 if t<4 else 4+(t-4)%16)
            j = (local-4)//4
            key,w = (1,0.) if local%4==0 and local>4 else (0,(local%4)/4)
        require(m.get(OUT,24)==packed(n,j,wrap,key,0x44444444)+f32(w),"Effect time search")


def floats(m,addr,n):
    return struct.unpack("<"+"f"*n,m.get(addr,4*n))


def forward(pairs,d,s,u,v,scale):
    vals = list(pairs)
    for axis,step in enumerate((u,v)):
        if not step:
            continue
        vals[axis+2*d] = vals[axis+2*s]+step
        both = vals[axis],vals[axis+2]
        shift = -2 if min(both)>2 else 2 if max(both)<-2 else 0
        vals[axis] += shift
        vals[axis+2] += shift
    return f32(*vals,u*scale,v*scale)


def banks(m):
    b = STATE+OFFSET
    base = DATA+0x280
    other = DATA+0x300
    for n,slot in product((0,1,2,3),(0,1,3)):
        m.put(STATE,bytes(0x400))
        m.put(OWNER+0xcc,u32(OFFSET))
        m.put(OWNER+0x48,u32(4094))
        m.put(DATA+0x134,packed(0x280|((0x300 if n else 0)<<16),n<<24|slot<<28))
        m.put(base,f32(1,0,-1,0,.25,0,-.5,0,.5)+bytes(28))
        for j in range(n):
            m.put(other+48*j,f32(j,1,-j,-1,1,0,-1,0,.25)+bytes(12))
        m.call(6304,OWNER,STATE,allow=((OWNER+0x48,4),(STATE+16,4),(STATE+0xfc,8),(b,32+32*n)))
        require(m.word(STATE+16)==0x1800 and m.word(STATE+0xfc)==OFFSET|((OFFSET+32 if n else 0)<<16)
                and m.word(STATE+0x100)==(n<<8|slot<<10 if n else 0)
                and m.word(OWNER+0x48)==4098+n*4,"Primary and optional bank allocation")
        require(m.get(b,32)==f32(1,-1,1,-1,.25,-.5,0,.5),"Primary pair defaults")
        for j in range(n):
            x = j+m.samples[3+4*j]
            y = -j-m.samples[5+4*j]
            require(m.get(b+32+32*j,32)==f32(x,y,x,y,1,-1)+u32(0x1800)+f32(.25),
                    "Extra pair and sample order")
        m.put(STATE+12,u32(1<<24))
        vals = [floats(m,b+32*j,6) for j in range(n+1)]
        m.call(6305,OWNER,STATE,allow=((b,32+32*n),))
        for j,row in enumerate(vals):
            require(m.get(b+32*j,24)==forward(row[:4],1,0,*row[4:],.25 if j else .5),
                    "Primary and optional bank update")
    for n in (4,5,7):
        # The producer accepts a nibble. The stored channel count retains only two bits.
        m.put(STATE,bytes(0x400))
        m.put(DATA+0x134,packed(0x3000280,n<<24))
        for j in range(n):
            m.put(other+48*j,f32(1,0,1,0,1,0,1,0,.25)+bytes(12))
        m.call(6304,OWNER,STATE,allow=((OWNER+0x48,4),(STATE+16,4),(STATE+0xfc,8),(b,32+32*n)))
        require(m.word(STATE+0x100)==(n&3)<<8 and m.word(b+32*n+24)==0x1800,"Narrowed slot count")
        m.call(6305,OWNER,STATE,allow=((b,32+32*(n&3)),))


def rebase(m):
    b = STATE+OFFSET
    base = DATA+0x280
    pairs = [(2,-2,2,-2),(2.25,-2.25,2.5,-2.5),(3,-3,0,0),(-3,3,-4,4),(6,-6,6,-6)]
    for d,s,values,scale,u,v in product((0,1),(0,1),pairs,(.5,-1),(0,.25),(0,-.25)):
        m.put(STATE+12,packed((d<<24)|(s<<25),(0x800 if u else 0)|(0x1000 if v else 0)))
        m.put(b,f32(*values,u,v,0,scale))
        m.call(5854,OWNER,STATE,base,OFFSET,allow=((b,24),))
        require(m.get(b,24)==forward(values,d,s,u,v,scale),"Two buffers and signed period")


def sources(m):
    b = STATE+OFFSET
    src = DATA+0x200
    for seed,axis,route,add in product((0,4095,4098),(0,1),range(4),(0,1)):
        # route 0 is unkeyed, 1 is a constant evaluation, 2 and 3 remain active.
        m.put(OWNER+0x48,u32(seed))
        m.put(STATE+12,packed(1<<24,0,4))
        m.put(b,bytes(32))
        values = ((.5,1),(-.25,2))
        steps = ((.25,0),(-.25,0))
        m.put(src,f32(.5,1,-.25,2,.25,0,-.25,0,.5)+bytes(28))
        if route:
            m.put(src+48+4*axis,u32(0x300))
            m.put(src+56+4*axis,u32(add))
            mode = (1<<31 if route==1 else 3<<27 if route==3 else 0)
            m.put(DATA+0x300,u32(2|mode)+u32(0)+f32(.25,1)+u32(8)+f32(1.25,1))
        result = m.call(5851,OWNER,STATE,src,OFFSET,allow=((OWNER+0x48,4),(STATE+16,4),(b,32)))
        row = [0]*6
        flags = 0
        pos = seed
        for j in range(2):
            rnd = m.samples[(pos+1)%COUNT]
            extra = m.samples[(pos+2)%COUNT]
            if j!=axis or not route:
                x,step = values[j][0]+rnd*values[j][1],steps[j][0]
                flags |= 0x800<<j
                pos += 2
            else:
                val = (.25 if route==3 else .75)+rnd
                x = values[j][0]+extra*values[j][1] if add else val
                step = (val if add else steps[j][0]) if route==1 else rnd
                flags |= (0x800 if route==1 and step else 0 if route==1 else 0x20000000)<<j
                pos += 1+int(bool(add or route==1))
            row[j] = row[j+2] = x
            row[4+j] = step
        require(m.word(STATE+16)==flags and m.word(OWNER+0x48)==pos and result==int(route==3),
                "Coordinate source selection")
        for x,y in zip(floats(m,b,8),row+[0,.5]):
            delta(x,y)
        if route in (2,3):
            m.put(STATE+20,u32(8))
            m.call(5854,OWNER,STATE,src,OFFSET,allow=((b,24),))
            expected = 1.25+row[4+axis]+(row[axis] if add else 0)
            delta(floats(m,b,4)[2+axis],expected)


def survey(images):
    return measure(images,lookup,STARTS,Coordinates,(readout,spans,modes,rebase,banks,sources))
