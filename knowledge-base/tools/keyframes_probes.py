"""Probe stock effect vector and packed color curves with independent interpolation controls."""
from itertools import product
from bisect import bisect_left

from actor_probes import load_word
from coordinates_probes import Coordinates, TABLE, lagrange, packed, lookup as intervals
from entry_checks import recover, targets
from native_index import require
from pose_probes import near, floats, axes
from region_fixture import f32, measure
from replay_native import ARENA, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
PARAM = ARENA+0x60000
SYS = ARENA+0x70000
VT = ARENA+0x80000
SPEC = ARENA+0x90000
OUT = ARENA+0xb0000

STARTS = (2991,18805,18811,18812,18813,18820,18822,18827,18830,18837,18838,18839,
          18842,18843,18846,18848,18849,19991,19992,19993,19994)


def lookup(images):
    rows = intervals(images)
    more = recover(images,{2992:(0,0x350),18822:(0,0x2b4)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(more[reg])
        targets(im,r,((2992,0x4c,2991),(2992,0x11c,2991),(2992,0x174,2991),(2992,0x1b0,682),
                      (2991,0xa8,18830),(2991,0x100,18830),(2991,0x12c,18830),
                      (18830,0x34,18806),(18830,0xb0,18820),(18830,0xdc,18842),(18830,0x108,18846),
                      (18830,0x134,18843),(18842,0x48,18820),(18846,0x6c,18820),(18843,0x80,18820),
                      (18843,0x594,19993),(18843,0x5a8,19991),
                      (18822,0x38,18805),(18822,0x18c,18849),(18822,0x1b8,18848),(18822,0x20c,18813),
                      (18822,0x240,18837),(18822,0x274,18839),(18822,0x2a8,18838),
                      (18837,0x44,18813),(18839,0x64,18811),(18839,0x1c0,18827),(18838,0x5e0,19994),
                      (18838,0x600,19992),(18838,0x60c,18827),(18848,0x5c,18812),(18848,0x570,19994),
                      (18848,0x590,19992),(18848,0x59c,18827),(18849,0x5c,18812),(18849,0x1b4,18827)))
        require(load_word(im,r[19993]+0xe0)==load_word(im,r[19994]+0xcc)==r["matrix"],"Shared polynomial basis")
        r["empty"] = load_word(im,r[18830]+0x140)
        r["black"] = load_word(im,r[18822]+0x2b4)
        require(r["clock"]==load_word(im,r[2991]+0x188),"Shared manager clock")
    return rows

VALUES = ((1,7,18),(3,11,2),(7,8,6),(5,10,14),(13,8,8))
SLOPES = ((4,-2,1),(6,2,3),(2,-2,-2),(0,2,0),(4,4,2))
A = ((5,70,120,200),(40,53,230,177),(75,35,63,148),(92,155,91,128),(56,185,115,159))
B = tuple(tuple(237-v for v in row) for row in A)


def vectors(first=0):
    return b"".join(u32(first+4*j)+f32(*[v for pair in zip(a,b) for v in pair])
                    for j,(a,b) in enumerate(zip(VALUES,SLOPES)))


def colors(first=0):
    return b"".join(u32(first+j*4)+bytes(a+b) for j,(a,b) in enumerate(zip(A,B)))


class Curves(Coordinates):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.data(r["empty"],16)
        require(self.get(r["empty"],12)==bytes(12),"Empty vector")
        self.put(SPEC,f32(.5,-.25,2,0))
        self.put(STATE+0x100,u32(OWNER))

    def v(self,p=OUT):
        return floats(self.get(p,16))

SEED = (.5,-.25,2)


def vector_rows(seed):
    return [tuple(a+d*s for a,d,s in zip(v,k,seed)) for v,k in zip(VALUES,SLOPES)]


def blend(a,b,w):
    return tuple(x+((y-x)*w>>8) for x,y in zip(a,b))


def fit(v):
    return bytes(min(255,max(0,int(x))) for x in v)


def interval(times,t,wrap):
    first,last = times[0],times[-1]
    if len(times)==1 or (not wrap and t<=first) or (wrap and t in (first,last)):
        return 0,2,0.
    if not wrap and t>=last:
        return len(times)-1,3,0.
    if wrap and t<first:
        t = last-(first-t)%(last-first)
    if wrap and t>last:
        t = first+(t-last)%(last-first)
    k = bisect_left(times,t,1)
    if times[k]==t:
        return k,1,0.
    return k-1,0,(t-times[k-1])/(times[k]-times[k-1])


def channel(v,j,t,mode,wrap):
    period = len(v)-1
    if mode==3:
        return v[j]
    if mode==2:
        if wrap:
            return lagrange([v[k%period] for k in range(j-1,j+3)],t+1)
        start = min(max(j-1,0),len(v)-4)
        return lagrange(v[start:start+4],t+j-start)
    if mode>=4:
        return 0
    a,b = v[j],v[(j+1)%period if wrap else j+1]
    y = a+(b-a)*t
    if mode==1 and (wrap or j+2<len(v)):
        c = v[(j+2)%period if wrap else j+2]
        y += (a+c-2*b)*t*t*(t-1)
    return y


def interpolate(rows,j,t,mode,wrap):
    return tuple(channel(col,j,t,mode,wrap) for col in zip(*rows))


def at(rows,times,t,mode,wrap):
    j,status,f = interval(times,t,wrap)
    return (rows[j] if status else interpolate(rows,j,f,mode,wrap)),status


def polynomial(m):
    for cut,lanes in product((0,1),(3,4)):
        rows = [tuple(x/16 for x in row) for row in A[cut:cut+4]]
        for j,row in enumerate(rows):
            m.put(PEER+j*16,f32(*row))
        m.put(OUT,bytes([0x44])*72)
        m.call(19990+lanes,OUT,PEER,allow=((OUT,4),(OUT+8,64)))
        require(m.word(OUT)==m.r["tag"] and m.word(OUT+4)==0x44444444,"Coefficient header")
        for k in range(4):
            values = [sum(TABLE[n*4+k]*col[n] for n in range(4)) for col in zip(*rows)]
            expected = values[:lanes]+[0]*(4-lanes)
            require(near(m.v(OUT+8+k*16),expected),"Polynomial lanes")
        for x in (0,.25,1.,1.5,2.,2.5,3.):
            m.singles(x/3)
            m.call(19988+lanes,PARAM,OUT,allow=((PARAM,16),))
            y = [lagrange(col,x) for col in zip(*rows)]
            require(near(m.v(PARAM),y[:lanes]+[0]*(4-lanes),.00008),"Normalized polynomial evaluation")


def samples(m):
    m.put(DATA,vectors())
    m.put(PEER,colors())
    for j in range(5):
        for w in (0,1,40,127,128,249,255,256):
            y = blend(A[j],B[j],w)
            m.call(18813,OUT,PEER+j*12,w,allow=((OUT,4),))
            require(m.get(OUT,4)==bytes(y),"Dual color seed")
            m.call(18811,OUT,PEER+j*12,w,allow=((OUT,16),))
            require(m.v()==y,"Expanded dual color")
        m.call(18812,OUT,PEER+j*12,allow=((OUT,16),))
        require(m.v()==A[j],"Expanded single color")
        m.put(PEER+j*12+8,bytes([j])*4)
        m.call(18812,OUT,PEER+j*12,allow=((OUT,16),))
        require(m.v()==A[j],"Single color ignores the replacement second word")
        for seed in (SEED,(1.,-1.,0.)):
            m.put(SPEC,f32(*seed))
            m.call(18820,OUT,DATA+j*28,SPEC,allow=((OUT,16),))
            require(m.v()==(*vector_rows(seed)[j],0),"Seeded vector sample")
    m.put(SPEC,f32(*SEED))
    for row in ((-10,-.1,255.75,256),(1000,201.8,3.1,-23),(15,232,0,1),(254.99,1.51,.99,1.01)):
        m.put(PEER,f32(*row))
        m.call(18827,OUT,PEER,allow=((OUT,4),))
        require(m.get(OUT,4)==fit(row),"Color truncation and saturation")
    for stride,step in ((12,4),(28,7)):
        times = [4+j*step for j in range(5)]
        for j,x in enumerate(times):
            m.put(DATA+j*stride,u32(x))
        for wrap,n,t in product((0,1),(1,5),range(36)):
            j,status,f = interval(times[:n],t,wrap)
            m.put(OUT,bytes([0x44])*24)
            m.call(18805,OUT,n,DATA,stride,stack=(wrap,t),allow=((OUT,20),))
            require(m.get(OUT,24)==packed(n,j,wrap,status,int(f*256),0x44444444),"Fixed fraction lookup")


def single(x):
    return floats(f32(x))[0]


def color_word(rows,j,f,mode,wrap):
    y = interpolate(rows,j,f,mode,wrap)
    if mode!=2:
        return fit(y)
    n = len(rows)
    start = j-1 if wrap else min(max(j-1,0),n-4)
    x = single(3*single(single((j-start)*single(1/3))+single(f*single(1/3))))
    def rounded(v):
        coeff = []
        for k in range(4):
            c = 0
            for i in range(4):
                index = (start+i)%(n-1) if wrap else start+i
                c = single(c+single(v[index]*single(TABLE[4*i+k])))
            coeff.append(c)
        a,b,c,d = coeff
        return single(a+single(x*single(b+single(x*single(c+single(x*d))))))
    result = [rounded(v) for v in zip(*rows)]
    require(near(result,y,.001),"Cubic agrees with interpolation through the four colors")
    return fit(result)


def tracks(m):
    m.put(DATA,vectors())
    m.put(PEER+4,colors())
    m.put(SPEC,f32(*SEED))
    vec = vector_rows(SEED)
    times = [0,4,8,12,16]
    for j,wrap,k in product(range(4),(0,1),(64,128,192)):
        f = k/256
        for mode,entry in enumerate((18842,18846,18843)):
            m.singles(f)
            m.call(entry,OUT,5,DATA,wrap,stack=(SPEC,j),allow=((OUT,16),))
            row = interpolate(vec,j,f,mode,wrap)
            require(near(m.v(),(*row,0),.00007),"Direct vector interpolation")
        for w in (None,64,128,255):
            palette = A if w is None else [blend(a,b,w) for a,b in zip(A,B)]
            stack = (j,k) if w is None else (w,j,k)
            for mode,entry in enumerate((None,18849,18848) if w is None else (18837,18839,18838)):
                if entry:
                    m.call(entry,OUT,5,PEER+4,wrap,stack=stack,allow=((OUT,4),))
                    require(m.get(OUT,4)==color_word(palette,j,f,mode,wrap),"Packed segment")
    for mode,wrap,t in product(range(8),(0,1),range(20)):
        m.call(18830,OUT,5,DATA,wrap,stack=(mode,t,SPEC,VT),allow=((OUT,16),(VT,4)))
        row,status = at(vec,times,t,mode,wrap)
        require(near(m.v(),(*row,0),.00007) and m.word(VT)==status,"Vector route and interval state")
        for single in (0,1):
            m.put(PEER,u32(5|mode<<27|wrap<<30|single<<9))
            m.call(18822,OUT,PEER,t,64,allow=((OUT,4),))
            palette = A if single else [blend(a,b,64) for a,b in zip(A,B)]
            j,cs,f = interval(times,t,wrap)
            color = bytes(palette[j]) if cs else color_word(palette,j,f,mode,wrap)
            require(m.get(OUT,4)==color,"Color dispatch")
    for j in range(5):
        m.put(PEER+12+12*j,bytes([200+j])*4)
    for mode,t in product((0,1,2,3),(2,6,10,14)):
        m.put(PEER,u32(5|mode<<27|1<<9))
        m.call(18822,OUT,PEER,t,255,allow=((OUT,4),))
        require(m.get(OUT,4)==color_word(A,t//4,.5,mode,0),"Replacement second word on single path")


def clocks(m):
    m.put(DATA+4,vectors())
    m.put(SPEC,f32(*SEED))
    vec = vector_rows(SEED)
    times = [0,4,8,12,16]
    for owner,provider,flag,t,weight in product((0,PEER),range(8),(0,64),(0,6),(0.,.25,1.)):
        m.put(DATA,u32(5|provider<<24|1<<27|0x200))
        m.put(OWNER+0x1d0,u32(owner))
        m.put(OWNER+0xf0,u32(flag))
        m.put(OWNER+0x104,f32(weight))
        m.put(OWNER+0x110,u32(0xff000002))
        m.put(OWNER+0x10c,u32(t))
        m.put(PEER+0x10c,u32(9))
        m.put(SYS+0x64,u32(11))
        m.put(STATE+0x118,u32(3))
        m.call(2991,OUT,STATE,DATA,SPEC,allow=((OUT,16),))
        now = {2:t,3:9 if owner else t,4:11}.get(provider,3)
        now -= int(now>0 and provider!=1)
        special = flag and provider==2
        now += 0 if special else 2
        a,b = (at(vec,times,x,1,0)[0] for x in (now,now+1))
        row = a if special else tuple(x+(y-x)*weight for x,y in zip(a,b))
        require(near(m.v(),(*row,0)),"Clock, bias and subframe weight")


def descriptor(m,flags,ptr=SPEC):
    m.put(STATE,bytes(0x140))
    m.put(STATE+0x80,f32(-8,-4,1,0,0,0,0,1))
    m.put(STATE+0xf0,f32(*SEED))
    m.put(STATE+0x100,packed(OWNER,DATA,0,flags))
    m.put(STATE+0x128,u32(ptr))
    m.put(SPEC,f32(*SEED,0,*SEED,0))
    m.put(OWNER+0x60,f32(2,3,4))
    m.put(OWNER+0x104,f32(0))
    m.put(OWNER+0x110,u32(0))


def compose(m,t,scale,position,rotation,tol=.0001):
    m.put(STATE+0x118,u32(t))
    m.put(PARAM,bytes(16))
    m.put(OUT,bytes([0x77])*64)
    m.singles(0)
    m.call(2992,STATE,OUT,PARAM,allow=((OUT,64),(PARAM,16),(STATE+224,16),(STATE+252,4)))
    y = tuple(a*b for a,b in zip(scale,(2,3,4)))
    require(near(m.v(STATE+224),(*y,0),tol) and abs(m.v(STATE+240)[3]-max(y))<tol,"Sampled scale")
    require(near(m.v(PARAM),(*position,0),tol),"Sampled translation")
    require(near(floats(m.get(OUT,64)),axes(rotation,(0,1,2)),tol),"Sampled rotation")


def integrated(m):
    for k in range(3):
        p = 0x100+0x100*k
        m.put(DATA+0x68+2*k,h16(p))
        m.put(DATA+p,u32(5|1<<24|k<<27)+vectors())
    for flags,ptr,mirror,t in product(range(0,128,16),(0,SPEC),(0,0x400),(0,3,10,13,16)):
        descriptor(m,flags,ptr)
        m.put(STATE+0x110,u32(mirror))
        v = [at(vector_rows(SEED),[0,4,8,12,16],t,k,0)[0] for k in range(3)]
        scale = v[0] if flags&16 else SEED
        pos = v[1] if flags&32 and ptr else (-8,-4,1)
        x,y,z = v[2] if flags&64 and ptr else (0,0,0)
        compose(m,t,scale,pos,(x,-y,-z) if mirror else (x,y,z))
    require(m.summary.pop(2992)==160,"Separate local composition controls")


def survey(images):
    return measure(images,lookup,STARTS,Curves,(polynomial,samples,tracks,clocks,integrated))
