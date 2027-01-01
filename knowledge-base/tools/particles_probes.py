"""Isolate effect particle color, phase, scale and angle routes in stock model updates."""
from itertools import product

from actor_probes import load_word
from entry_checks import recover, targets
from keyframes_probes import (Curves, A, B, SEED, colors, vectors, at, vector_rows, single,
                              lookup as keys, interval, color_word, blend, OWNER, STATE, DATA,
                              PEER, PARAM, VT, OUT, SPEC)
from native_index import require
from pose_probes import near
from region_fixture import measure, f32
from replay_native import u32, h16, ARENA

CHILD = ARENA+0x50000
STARTS = (2343,5035,5548,5792,5793,5809,5811,5825,5827,5834,5849,5860,5861,6296,6300,6303,18829,23050,24164)


def lookup(images):
    rows = keys(images)
    more = recover(images,{6296:(0x1b8,0x328),6300:(0x12c,0x300)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(more[reg])
        targets(im,r,((6296,0x18,5793),(6296,0x30,6303),
                      (6303,0x270,5035),(6303,0x334,24164),(5035,0x30,2343),
                      (5793,0x40,5808),(5793,0x5c,5878),(5878,0x1c,5861),(5861,0x198,5548),
                      (5861,0xc0,23050),(5861,0x6c,23050),(5035,0x80,2343),
                      (6300,0x2c,6298),(6300,0x78,23463),(6300,0x8c,18822),(6300,0x1ec,5827),
                      (6300,0x23c,23463),(6300,0x258,18829),(6300,0x338,5811),(6300,0x418,6305),
                      (6296,0xc0,5849),(6296,0x10c,23463),
                      (6296,0x120,18822),(6296,0x150,5792),(6296,0x23c,5825),(6296,0x274,5860),
                      (6296,0x304,5809),(6296,0x3b0,6304),(6296,0x424,5830),(6296,0x458,4987),
                      (6296,0x4c4,5834),(5860,0x94,18829),(5811,0xb8,18829),(5827,0x50,18816),
                      (18829,0x3c,18806),(18829,0xc0,18820),(18829,0xf0,18842),(18829,0x120,18846),
                      (18829,0x150,18843),(5792,0x104,5535),(5809,0xa4,18829),(5809,0x178,5893)))
        require(r["empty"]==load_word(im,r[18829]+0x15c)==load_word(im,r[5809]+0x240),"Empty vector")
        require(r["table"]==load_word(im,r[5548]+0x24),"Secondary sampler")
        r["integers"] = r["table"]-4*4096
        for j,off in ((5792,0x1cc),(5809,0x248),(5834,0x4c),(6296,0x4e4)):
            require(r["integers"]==load_word(im,r[j]+off),"Shared seed table")
        for j,p in ((6296,0x194),(6300,0x108)):
            require([load_word(im,r[j]+p+4*k)-r[j]-p for k in range(9)]==[144]+[36,60]*4,
                    "Color scaling selection")
    return rows


def words(*v):
    return b"".join(u32(a) for a in v)


def selected(a,b,t):
    return tuple(x+((y-x)*w>>8) for x,y,w in zip(a,b,t))


class Particle(Curves):
    def __init__(self,image,reg,r):
        super().__init__(image,reg,r)
        self.ints = [self.word(r["integers"]+i*4) for i in range(4096)]
        self.put(OWNER+4,u32(PEER))
        self.put(OWNER+0x14,u32(CHILD))
        self.put(OWNER+0x20,u32(VT))
        self.put(OWNER+0x24,u32(PARAM))
        self.put(PARAM+0x18,u32(OUT+0x100))
        self.put(OWNER+0x38,u32(OUT+0x300))
        self.put(OWNER+0x30,u32(DATA))
        self.put(OWNER+0xbc,words(4,64))
        self.put(OWNER+0xd0,u32(0x400000))
        self.put(VT+64,f32(3,-4,0))
        self.put(VT+128,f32(-3,0,4))
        self.put(OWNER+0x180,f32(.625))

    def clear(self,flags=0,src=0,dest=1,opt=0,time=0):
        self.put(STATE,bytes(0x200))
        self.put(STATE+8,words(1,opt|src<<25|dest<<24,flags,time))
        self.put(STATE+0x104,bytes(A[0]))

    def draw(self,seed,n):
        return self.samples[(seed+n)&4095]

    def roll(self,seed):
        return self.ints[seed&4095]


def phases(m):
    m.put(DATA+0x6c,u32(PEER+0x400))
    for n,flag,pos in product((1,3,7,31),(0,0x25,0x10024),(-9.5,0,2,7,24.25)):
        m.put(PEER+0x444,u32(n))
        m.put(SPEC,words(flag,2)+f32(2.5,pos,11))
        m.singles(2.5,pos)
        m.call(2343,OUT,DATA,2,flag,allow=((OUT,16),))
        header = h16(flag&65535)+h16(2)+h16(n)+h16(n-1)
        part = f32(2.5,pos-int(pos/n)*n)
        require(m.get(OUT,16)==header+part,"Phase length and signed remainder")
        for source in (DATA,0):
            m.put(STATE+12,u32(0x08000045))
            m.put(STATE+176,bytes([71])*32)
            ret = m.call(5035,STATE,source,SPEC,13,allow=((STATE+12,4),(STATE+176,29)))
            want = header+part+f32(2.5,2.5,11)+bytes([13]) if source else words(0,1)+bytes(21)
            require(ret==int(not source) and m.word(STATE+12)==(0x08000045 if source else 0x45)
                    and m.get(STATE+176,32)==want+b"GGG","Phase record and missing source")
    m.put(DATA+0x74,u32(DATA+0x500))
    for count in range(9):
        m.put(DATA+0x78,u32(count))
        values = (47,23,20,23,25,4095,0,2)[:count]
        for j,v in enumerate(values):
            m.put(DATA+0x504+j*48,u32(0x5abde000|v))
        for key in (0,2,3,20,23,25,47,4095,0x1017):
            expected = values.index(key) if key in values else 0
            require(m.call(24164,DATA,key)==expected,"First low twelve-bit match")
    m.put(DATA,bytes(0x800))


def palette(m):
    first,last = (19,87,250,4),(250,86,0,5)
    m.put(OWNER+0x168,bytes(first+last))
    for flags,seed in product((0,16,32,1,2,4,3,15,17,18,31,33,49),(0,1,2,3,4094,4095,4098)):
        m.put(OWNER+0x18c,u32(flags))
        m.put(OWNER+0x48,u32(seed))
        m.call(5792,OUT,OWNER,allow=((OUT,4),(OWNER+0x48,4)))
        n = int(bool(flags&32))
        value = last if n and not m.roll(seed+1)&1 else first
        if flags&15:
            n = 4 if flags&16 else 1
            t = [int(m.draw(seed,(j if n==4 else 0)+1)*256) for j in range(4)]
            value = selected(first,last,t)
        require(m.get(OUT,4)==bytes(value) and m.word(OWNER+0x48)==seed+n,"Color draws and count")
    m.put(OWNER+0x18c,u32(0))
    for width,seed in product((0,1,3,8,221),(0,1,2,4095,4097)):
        m.put(OWNER+0xe4,u32(30<<16|width<<24))
        m.put(OWNER+0x48,u32(seed))
        m.call(5834,OWNER,STATE,allow=((STATE+14,1),(OWNER+0x48,4)))
        extra = m.roll(seed+1)%width if width else 0
        require(m.get(STATE+14,1)==bytes([30+extra]) and m.word(OWNER+0x48)==seed+int(bool(width)),
                "Byte range assignment")
    m.put(OWNER+0xe4,u32(0))
    for v in (0,.125,.49,.5,1,2.5):
        m.put(OWNER+0x180,f32(v))
        m.call(5849,OWNER,STATE,allow=((STATE+0x50,12),))
        fixed = int(single(v)*256)
        require(m.get(STATE+0x50,12)==words(fixed,fixed)+f32(v),"Initial fixed and floating values")

def lanes(m):
    for seed in (0,1,4,4094,4095,4096,8200):
        m.put(OWNER+0x44,u32(seed))
        m.call(5548,OWNER,allow=((OWNER+0x44,4),))
        require(m.word(OWNER+0x44)==seed+1 and m.bits()==f32(m.draw(seed,1)),"Second float counter")
    for a,b,rand in product((0,6,65535),(0,1,2,5,255,65535),(0,1,2,13,77,0xffffffff)):
        m.put(PEER+0x18,u32(a|b<<16))
        require(m.call(23050,PEER+0x18,rand)==a+rand%(b+1),"Inclusive random range")
    for seed,bits,optional in product((0,3,4095),(0,2,4,6),(None,0,3)):
        m.put(PEER,words(0x00120000)+f32(1,21,0,2,4)+words((3<<16)|(optional or 0)))
        m.put(OUT+0x300,words(bits,0xaa)+f32(-1,4))
        m.put(OWNER+0xe8,u32(PEER if optional is not None else 0))
        m.put(OWNER+0x44,u32(seed))
        m.put(VT+16,bytes([255])*16)
        m.put(SPEC+40,u32(0))
        m.call(5861,OWNER,VT,SPEC,allow=((OWNER+0x44,4),(VT+16,16)))
        active = optional is not None
        a = (m.roll(seed+1)%4+optional) if active else 0
        n = 1+int(active)+int(bool(a))
        flags = (0x11 if active else 2) | (4 if not bits&2 else 0)
        expected = bytes([flags|8,a,18 if active else 0,170])+f32(-1+4*m.draw(seed,n))
        expected += f32(21 if active else 0,2+4*m.draw(seed,2) if a else 0)
        require(m.get(VT+16,16)==expected and m.word(OWNER+0x44)==seed+n,"Optional branch and draw order")
    m.put(OWNER+0xe8,u32(0))
    m.put(OUT+0x300,bytes(32))

def scale(m):
    start = OWNER+0x48
    m.put(DATA+0x28,f32(.5,1,-3,.125))
    m.put(DATA+0x300,u32(2)+u32(0)+f32(2,1)+u32(8)+f32(10,1))
    for seed,floor,mode in product((0,2,4095),(0.,1.,3.),range(4)):
        m.clear(time=3)
        m.put(start,u32(seed))
        m.put(DATA+0x3a,h16(0x300 if mode else 0))
        m.put(OWNER+0x18c,u32((mode==3)<<27))
        m.put(DATA+0x300,u32(2|((mode==2)<<31)))
        m.singles(floor)
        m.call(5825,OWNER,STATE,allow=((STATE+16,4),(STATE+64,12),(start,4)))
        k = m.draw(seed,1)
        value = max(floor,5+k if mode in (1,2) else .5+k)
        step = k if mode==1 else -3+.125*m.draw(seed,2)
        flags = 0x100000 if mode==1 else 0x100
        require(m.get(STATE+64,12)==f32(value,value,step) and m.word(STATE+16)==flags and
                m.bits()==f32(value) and m.word(start)==seed+(1 if mode==1 else 2),"Static versus keyed scalar")
    m.put(OWNER+0x18c,u32(0))
    m.put(DATA+28,f32(.5))
    for d,s,flags,delta,floor in product((0,1),(0,1),(0,0x100,0x100000,0x100100),(-3.,-.5,.25),(0.,1.,9.)):
        m.clear(flags,s,d,time=2)
        m.put(STATE+64,f32(.5,2,delta))
        m.singles(floor)
        ret = m.call(5827,OWNER,STATE,allow=((STATE+64+d*4,4),(STATE+72,4)))
        pair = [.5,2]
        ok = True
        if flags&0x100000:
            pair[d] = max(floor,4+delta)
        elif flags:
            x = pair[s]+delta
            ok = x>=floor
            pair[d] = max(floor,x)
            delta *= .5
        require(m.get(STATE+64,12)==f32(*pair,delta) and ret==int(ok),"Scalar result and early return")
    m.put(DATA,bytes(0x400))


def vector(m):
    m.put(DATA+0x300,u32(5)+vectors())
    m.put(SPEC,f32(*SEED))
    times = [0,4,8,12,16]
    for t,mode,wrap in product(range(20),range(8),(0,1)):
        m.put(DATA+0x300,u32(5|mode<<27|wrap<<30))
        m.call(18829,OUT,DATA+0x300,t,SPEC,stack=(VT,),allow=((VT,4),(OUT,16)))
        target,flag = at(vector_rows(SEED),times,t,mode,wrap)
        require(m.word(VT)==flag and near(m.v(),(*target,0),.00007),"Header-based vector evaluation")
    m.put(DATA+0x90,f32(2,1,3,-1,4,2))
    m.put(DATA+0xa8,f32(-4,-1,-6,2,-8,4))
    for seed,mode in product((0,8,9,4095),range(3)):
        m.clear(time=4)
        m.put(OWNER+0x48,u32(seed))
        m.put(DATA+0x300,u32(5|((mode==2)<<31)))
        m.call(5860,OWNER,STATE,OUT,OUT+16,stack=(DATA+0x90,DATA+0xa8,0x300 if mode else 0),
               allow=((OUT,32),(OWNER+0x48,4),(STATE+16,4)))
        a,b,c,d,e,f = (m.draw(seed,j) for j in range(1,7))
        pos = vector_rows((c,b,a))[1] if mode else (2+a,3-b,4+2*c)
        step = (c,b,a) if mode==1 else (-4-d,-6+2*e,-8+4*f)
        require(near(m.v(),(*pos,0)) and near(m.v(OUT+16),(*step,0))
                and m.word(OWNER+0x48)==seed+(3 if mode==1 else 6)
                and m.word(STATE+16)==(0x800000 if mode==1 else 0),"Paired vector sources")
    m.put(DATA,bytes(0x400))

def angles(m):
    m.put(DATA+0xd0,f32(1,0,2,0,3,0,4,0,5,0,6,0))
    for seed,source,flip,sign in product((0,3,5,4095),range(3),(0,1),(0,1,2)):
        m.clear(time=4)
        m.put(DATA+0x300,u32(5|((source==2)<<31))+vectors())
        m.put(OWNER+0x4c,u32((0x800000 if sign else 0)|(0x10000 if sign==2 else 0)))
        m.put(OWNER+0x48,u32(seed))
        m.put(OWNER+0xb8,u32(0x4000 if flip else 0))
        m.call(5809,OWNER,STATE,DATA+0xd0,DATA+0xe8,stack=(0x300 if source else 0,),
               allow=((STATE+16,4),(STATE+96,32),(STATE+160,16),(OWNER+0x48,4)))
        abc = tuple(m.draw(seed,n) for n in (3,2,1))
        x,y,z = vector_rows(abc)[1] if source else (1,2,3)
        if flip:
            y,z = -y,-z
        n = 3
        mode = 0
        step = (0,0,0)
        if source==1:
            step,mode = abc,0x200000
        elif sign:
            n += int(sign==2)
            direction = -1 if sign==2 and m.roll(seed+n)&1 else 1
            step = (4*direction,5*direction,6*direction)
            if flip:
                step = (step[0],-step[1],-step[2])
            n += 3
            mode = 0x400
        require(near(m.v(STATE+96),(x,y,z,0)) and m.v(STATE+96)==m.v(STATE+112)
                and m.word(STATE+16)==mode and near(m.v(STATE+160),(*step,0))
                and m.word(OWNER+0x48)==seed+n,"Two angle banks and seeded step")
    m.put(OWNER+0x4c,u32(0))
    m.put(VT+128+28,f32(3))
    for d,s,flags,attach,flip in product((0,1),(0,1),(0,0x400,0x200000,0x200400),(0,0x2000),(0,1)):
        m.clear(flags,s,d,attach,4)
        m.put(OWNER+0xb8,u32(0x4000 if flip else 0))
        pair = [(2,3,4,0),(-6,7,1,0)]
        for j,row in enumerate(pair):
            m.put(STATE+96+16*j,f32(*row))
        m.put(STATE+160,f32(*SEED,0))
        m.singles(.5)
        m.call(5811,OWNER,STATE,0x300,allow=((STATE+96+16*d,16),(STATE+160,12)))
        step = SEED
        if flags&0x200000:
            x,y,z = vector_rows(step)[1]
            pair[d] = (x,-y,-z,0) if flip else (x,y,z,0)
        elif flags:
            pair[d] = (*[a+b for a,b in zip(pair[s],step)],0)
            step = tuple(a*(1.5 if attach else .5) for a in step)
        require(m.v(STATE+160)==(*step,0) and all(m.v(STATE+96+16*k)==v for k,v in enumerate(pair)),
                "Angle refresh, increment and factor")
    m.put(DATA,bytes(0x400))
    m.put(OWNER+0xb8,u32(0))

def prepare(m):
    m.put(OUT+0x174,words(SPEC,5))
    for i in range(5):
        m.put(SPEC+4+48*i,u32(i+2))
    for index,repeat,seed in product((0,2,3,4,6,7),(0,3,17),(0,2,4095)):
        m.clear(0x40)
        m.put(DATA+0x100,u32(index<<12|repeat<<22))
        m.put(OWNER+0x48,u32(seed))
        m.call(6303,OWNER,STATE,allow=((STATE+12,8),(STATE+176,32),(STATE+256,16),(OWNER+0x48,4)))
        q = index+m.roll(seed+1)%(repeat+1)
        k = q-2 if 2<=q<=6 else 0
        require(m.get(STATE+0x108,8)==f32(q,0) and m.word(STATE+0x100)==k
                and m.word(OWNER+0x48)==seed+1 and m.word(STATE+12)==1<<24,"Model selection and bin")
    m.put(OUT+0x174,bytes(8))
    m.put(DATA,bytes(0x400))
    m.put(SPEC,bytes(0x200))
    for entry in (5793,6296):
        m.clear(0x42)
        ret = m.call(entry,OWNER,STATE,SPEC,stubs=m.stubs_for(5808))
        require(ret==0 and m.events_of(5808)==[(OWNER,STATE,VT+128,SPEC)] and m.word(STATE+16)==0x42,
                "Refused before the first initialized value")
    for seed,b in product((8,4095),(0,0x40000000)):
        m.clear()
        m.put(OWNER+0x3c,u32(b))
        m.put(OWNER+0x44,u32(seed))
        m.put(VT+4,f32(3))
        ret = m.call(5793,OWNER,STATE,SPEC,allow=((STATE+12,2),(STATE+32,32),(SPEC,16),(SPEC+32,4),
                                                   (VT+4,4),(VT+128,64),(OWNER+0x44,4)))
        require(ret==1 and m.get(SPEC+32,4)==m.get(VT+4,4)==f32(1) and m.word(OWNER+0x44)==seed+1
                and sum(p==VT+4 for p,n in m.writes)==1+int(bool(b)),"Scalar transfer on admission")
    m.put(OWNER+0x3c,u32(0))


def sample(times,left,right,t,weight,mode,wrap):
    values = left if not right else tuple(blend(a,b,weight) for a,b in zip(left,right))
    j,status,f = interval(times,t,wrap)
    frac = int(f*256)/256
    return bytes(values[j]) if status else color_word(values,j,frac,mode,wrap)


def key_weight(raw):
    return (raw&255) or (raw&256)


def create(m):
    require((m.roll(448)&511,m.roll(703)&511)==(0,256),"Zero low-byte control")
    for active,constant,seed,t in product((0,1),(0,1),(0,1,9,446,701,4095),(0,6,16)):
        m.clear(time=t)
        m.put(DATA+0x42,h16(0x300 if active else 0))
        m.put(DATA+0x10c,u32((seed&1)<<31))
        m.put(DATA+0x300,u32(5|constant<<31)+colors())
        m.put(OWNER+0x168,bytes(A[2]+B[4]))
        m.put(OWNER+0x48,u32(seed))
        m.put(SPEC,bytes(80))
        ret = m.call(6296,OWNER,STATE,SPEC,allow=((STATE,0x120),(OWNER+0x44,8),(VT+4,4),(VT+128,64),
                                                (SPEC,16),(SPEC+32,4)))
        w = key_weight(m.roll(seed+2)) if active else 0
        value = sample((0,4,8,12,16),A,B,t,w,0,0) if active else bytes(A[2])
        flags = 3|(0x20000 if active and not constant else 0)|((seed&1)<<15)
        require(ret==0 and m.word(STATE+12)==1<<24 and m.word(STATE+16)==flags
                and m.word(STATE+256)==w<<16 and m.get(STATE+260,4)==value
                and m.get(STATE+240,8)==2*value and m.word(OWNER+0x48)==seed+12+active,
                "Initial base, independent weight, continuing flag and both colors")
        require(sum(p==STATE+260 for p,n in m.writes)==1,"Single first base store")
    m.put(DATA,bytes(0x400))


def scale_word(word,mode,gain):
    result = list(word)
    if 1<=mode<=8:
        for i in ([3] if mode&1 else [0,1,2]):
            result[i] = (word[i]*int(gain*256)>>8)&255
    return bytes(result)


def updates(m):
    m.put(DATA+0x42,h16(0x300))
    m.put(DATA+0x300,u32(5)+colors())
    m.put(VT+128,f32(-3,0,4))
    for refresh,d,mode,gain,apply in product((0,1),(0,1),range(10),(0,.75,255/256,1,1.5),(0,64)):
        m.clear(refresh<<17,1-d,d,apply,time=6)
        m.put(STATE+256,u32(63<<16))
        m.put(OWNER+0x3c,u32(mode<<12))
        m.put(VT+4,f32(gain))
        ret = m.call(6300,OWNER,STATE,allow=((STATE+16,4),(STATE+260,4),(STATE+240+4*d,4),
                                             (STATE+128+16*d,16),(STATE+208+16*d,16)))
        word = sample((0,4,8,12,16),A,B,6,63,0,0) if refresh else bytes(A[0])
        actual = scale_word(word,mode,gain) if apply else word
        flags = refresh<<17 | (2 if apply or refresh else 0)
        require(ret==1 and m.word(STATE+16)==flags and m.get(STATE+260,4)==word
                and m.get(STATE+240+4*d,4)==actual and sum(p==STATE+260 for p,n in m.writes)==refresh
                and near(m.v(STATE+128+16*d),(-.6,0,.8,0)),"Endpoint gain or refreshed base")
    m.put(OWNER+0x3c,u32(0))
    m.put(DATA+0x132,h16(0x300))
    m.put(DATA+0x300,u32(5)+vectors())
    m.put(DATA+0xc0,f32(-1,2,.5))
    for src,dst,keyed,factor,copy in product((0,1),(0,1),(0,1),(0,1),(0,1,2)):
        flags = keyed<<23|factor<<15
        m.clear(flags,src,dst,time=6)
        m.put(CHILD+0x110,u32(128 if copy==1 else 0))
        m.put(OWNER+0x3c,u32(0x20000000 if copy==2 else 0))
        pair = [(3,4,5,0),(8,-9,3,0)]
        m.put(STATE+208,f32(*pair[0],*pair[1]))
        m.put(STATE+272,f32(*SEED,0))
        m.call(6300,OWNER,STATE,allow=((STATE+240+dst*4,4),(STATE+128,32),
                                       (STATE+208+16*dst,16),(STATE+272,12)))
        step = SEED
        if keyed:
            pair[dst] = (*at(vector_rows(step),(0,4,8,12,16),6,0,0)[0],0)
        else:
            pair[dst] = (*[a+b for a,b in zip(pair[src],step)],0)
            if factor:
                step = tuple(x*y for x,y in zip(step,(-1,2,.5)))
        require(m.v(STATE+272)==(*step,0) and all(m.v(STATE+208+16*j)==row for j,row in enumerate(pair))
                and all(near(m.v(STATE+128+16*j),(-.6,0,.8,0) if j==dst or copy and j==src else (0,0,0,0))
                        for j in (0,1)),"Vector banks, update multiplier and direction copy")
    m.put(CHILD+0x110,u32(0))
    m.put(OWNER+0x3c,u32(0))
    m.put(DATA,bytes(0x400))
    # An additive scalar can stop the update after the color was already stored.
    for delta in (-2.,-.25,.25):
        m.clear(0x100)
        m.put(STATE+64,f32(1,0,delta))
        ret = m.call(6300,OWNER,STATE,allow=((STATE+244,4),(STATE+68,8),(STATE+144,16),(STATE+224,16)))
        require(ret==int(delta>=-1) and m.get(STATE+244,4)==bytes(A[0]) and
                bool(any(p==STATE+144 for p,n in m.writes))==bool(ret),"Color precedes scalar failure")


def survey(images):
    return measure(images,lookup,STARTS,Particle,(phases,palette,lanes,scale,vector,angles,prepare,create,updates))
