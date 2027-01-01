"""Isolate group distance, palette and pre-birth generator color changes."""
from itertools import product
import math
import struct

from actor_probes import load_word
from binding_probes import tail
from entry_checks import targets, recover
from native_index import require
from region_fixture import measure
from tints_probes import (lookup as tints,Colors,words,OWNER,STATE,DATA,PEER,SPEC,PARAM,VT,OUT,SYS,
                           OTHER,SESSION,TINT,CHILD,ARENA,f32,u32,single,alpha)

LIGHT = ARENA+0xe0000
CAMERA = ARENA+0xe4000
TABLE = ARENA+0xe8000
STARTS = (5545,5930,14101,19158,21428,22232,22239,22240,22242,22247,23201,23204,24504)


def lookup(images):
    rows = tints(images)
    more = recover(images,{22242:(0,108)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(more[reg])
        def val(i,off):
            return load_word(im,r[i]+off)
        r[19158],r[22239],r[5930] = val("effect",228),val("effect",244),val("model",48)
        r[22246],r[22250] = val("effect",24),val("effect",40)
        r[22232] = tail(im,r[22246]+100)
        r[19128] = tail(im,r[22250]+132)
        targets(im,r,((5930,8,5545),(22239,0x44,21428),(22239,0x238,21428),
                      (22239,0x150,22240),(22239,0x360,22240),(22239,0x398,22240),
                      (22240,0x24,22247),(22240,0x44,1467),(22240,0x6c,22235),
                      (22232,0x34,14101),(22232,0x170,24504),(22232,0x264,24702),
                      (22232,0x270,24696),(14101,0xd4,23201),(23201,0x70,4560),
                      (22246,0x38,22243),(22246,0x44,5032),(22246,0x58,22249),
                      (22250,16,5029),(22250,0x48,22236),(22250,0x78,22249)))
        require([val(21428,12+4*k)-r[21428] for k in range(6)]==[36,60,48,72,84,60] and
                [val(14101,36+4*k)-r[14101] for k in range(6)]==[60,88,116,144,172,200],
                "Palette and kind dispatch")
        r[23204] = tail(im,r[14101]+0xec)
        r["lighting"],r["camera"] = val(22232,0x320),val(22232,0x328)
        r["kind5"],r["label5"] = val(14101,0x178),r[14101]+0x16c
        require(im[r["label5"]-0x100000:r["label5"]-0x100000+9]==b"ColorFog\0","Slot five label")
        r["origin"] = val(24504,20)
        require(r["clock"]==val(5930,0xac)==val(22239,0x324)
                and val(22240,0x78)==r["check"] and val(19158,0x94)==r["origin"]
                and val(22239,0x328)==r["black"],"Owner table, position and session services")
    return rows

class Lighting(Colors):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(lighting=LIGHT,camera=CAMERA)
        self.data(r["kind5"],12)
        self.uc.mem_write(r["kind5"]+4,u32(0x123))
        self.put(CAMERA+28,u32(CAMERA+0x100))
        self.put(LIGHT+152,u32(TABLE))
        self.put(TABLE+76,words(TABLE+0x100,1))
        self.put(TABLE+0x100,u32(TABLE+0x200))
        self.put(TABLE+0x200,words(TABLE+0x300,0,LIGHT+0x100))
        self.put(TABLE+0x308,words(r["label5"],TABLE+0x400))
        self.put(TABLE+0x404,u32(0x123))
        self.put(PEER+0x1f0,u32(OWNER))
        self.put(OWNER+8,u32(0))

def find(m):
    flag = m.r["kind5"]
    name = m.r["label5"]
    m.put(SPEC,b"CaseA\0\0\0CaseB\0\0\0")
    for length,desired in product(range(6),range(7)):
        m.put(TABLE+80,u32(length))
        for j in range(6):
            rec = TABLE+0x800+0x80*j
            m.put(TABLE+0x100+4*j,u32(rec))
            m.put(rec,words(rec+16,0,LIGHT+0x100+16*j))
            m.put(rec+24,words(name if j==desired else SPEC,rec+48))
            m.put(rec+48,words(0,0x120,0,0,rec+80))
            m.put(rec+80,words(0,0x123 if j%3!=2 else 0x222,0,0,0))
        hit = desired<length and desired%3!=2
        expected = LIGHT+0x100+16*desired
        require(m.call(23201,TABLE,flag,name)==(desired if hit else 0xffffffff),"Name and type intersection")
        require(m.call(23201,TABLE,flag,SPEC+8)==0xffffffff,"Second name")
        require(m.call(23204,TABLE,desired)==(expected if desired<length else 0),"Indexed payload")
        require(m.call(14101,LIGHT,5)==(expected if hit else 0),"Slot five result")
    m.put(TABLE+80,u32(1))
    m.put(TABLE+0x100,u32(TABLE+0x200))
    for slot in (*range(8),0xffffffff):
        want = (0x1df0,0x1df4,0x1e04,0x1dfc,0x1df8,0x1df4)
        require(m.call(21428,SYS,slot)==SYS+(want[slot] if slot<6 else want[0]),"Palette address")
        require(m.call(24504,CAMERA)==CAMERA+0x140 and m.call(24504,VT)==m.r["origin"],
                "Camera position or zero triple")
    for n in (-2.,-.5,0,.5,1.,1.5,4):
        m.singles(n)
        m.call(22242,PEER,allow=((PEER+384,32),(PEER+576,8)))
        v = f32(max(0,min(1,n)))
        require(m.get(PEER+384,32)==8*v and m.get(PEER+576,8)==v+f32(-1),"Eight owner coefficients")

def stage(m,d,near,far,k,channels,mode=0,falloff=1,offset=0):
    m.put(PEER+64,f32(d+offset,3,4))
    m.put(CAMERA+0x140,f32(offset,3,4))
    m.put(LIGHT+0x134,u32(mode)+f32(*channels,1,near,far,k,falloff))
    m.call(22232,PEER,allow=((PEER+0x23c,4),(PEER+0x260,4)))
    return struct.unpack("<f",m.get(PEER+0x23c,4))[0],m.get(PEER+0x260,4)


def fog(m):
    for d,on,style in product((0,1,4,5,10,16,21),(0,1,2,3),(.5,1,2)):
        rgb = (.125,.5,1.)
        m.put(PEER+0x228,u32(8 if on==1 else 0))
        m.put(LIGHT+152,u32(0 if on==2 else TABLE))
        m.put(TABLE+80,u32(int(on!=3)))
        mul,add = stage(m,d,4,16,style,rgb,offset=7)
        t = max(0,min(1,single((d-4)/12))) if not on else 0
        part = single(t*style/2)
        expected = bytes(int(x*255)*int(part*256)>>8 for x in (*rgb,0))
        require(mul==single(1-part) and add==expected,"Distance and separately quantized RGB addition")
    m.put(TABLE+80,u32(1))
    for d,falloff in product((0,1,2,8,16,64),(1,2,4)):
        mul,add = stage(m,d,4,16,2,(0,0,0),2,falloff)
        expect = math.exp(-d/(falloff**4))
        require(abs(mul-expect)<.000001 and add==bytes(4),"Exponential distance")

def product_bytes(a,b):
    return bytes(alpha(x,y) for x,y in zip(a,b))


def change(a,mul,bias):
    return bytes([min(255,(int(single(x*mul))&255)+y) for x,y in zip(a[:3],bias)]+[a[3]])


def colors(m):
    for v,k,z in product((0,1,32,63,127,128,229,254,255),(0,1,17,127,128,254,255),range(4)):
        a,b = bytes([v,255-v,239,v]),bytes([k,k,255-k,128])
        m.put(SPEC,a+b)
        m.call(22247,OUT,PEER,SPEC,SPEC+4,allow=((OUT,4),))
        pair = product_bytes(a,b)
        require(m.get(OUT,4)==pair,"Single-precision normalized products")
        m.put(PEER+0x228,u32(8 if z==1 else 0))
        m.put(TINT+32,bytes([0,int(z==2)]))
        m.put(SESSION+0xd72,bytes([int(z==3)]))
        m.put(PEER+0x23c,f32(.5))
        m.put(PEER+0x260,bytes([222,14,55,255]))
        for apply in (0,1):
            m.call(22240,OUT,PEER,SPEC,SPEC+4,stack=(apply,),allow=((OUT,4),))
            start = pair if apply else a
            expected = start if z else change(start,.5,(222,14,55))
            require(m.get(OUT,4)==expected,"Optional product and pass gate")
    m.put(SESSION+0xd72,u32(0))
    m.put(PEER+0x228,u32(0))
    m.put(PEER+0x23c,f32(1))
    m.put(PEER+0x260,u32(0))
    for slot in range(6):
        m.put(SYS+0x1df0+4*slot,bytes([44+slot,67+slot,215+slot,161+slot]))
    m.put(SYS+0x1e0c,f32(.5,.25,.75,1))
    direct = bytes([154,82,173,255])
    m.put(PEER+0x25c,direct)
    m.put(OWNER+0x178,words(DATA,DATA+8))
    m.put(DATA,bytes([12,25,66,128,244,129,23,17,11,233,81,225,179,166,199,0]))
    for mode,flags,index,local,step in product((0,1,5),(0,1,3),range(6),(0,1,255),(0,1)):
        m.put(OWNER+60,u32(mode<<24))
        m.put(PEER+0x228,u32(flags))
        m.put(PEER+0x238,bytes([local,index]))
        m.put(PEER+0x24c,bytes([local]))
        m.put(OWNER+0x168,bytes(16))
        m.put(OWNER+0x18c,u32(step))
        m.put(PEER+0x270,u32(0))
        m.call(22239,PEER,OWNER,allow=((OWNER+0x168,16),(PEER+0x270,4)))
        target = bytearray(16)
        sample = None
        if mode==5 or not mode and flags==3:
            slot = (0,1,5,3,2,1)[index]
            sample = m.get(SYS+0x1df0+4*slot,4)
            if local==1:
                gain = (.5,.25,1,.75,.5,.25)[index]
                sample = bytes([int(x*gain) for x in sample[:3]]+[sample[3]])
        elif not mode and flags==1 and local==1:
            sample = direct
        if mode!=1:
            for i in range(0,16,4):
                if not i&4 or step:
                    raw = m.get(DATA+i,4)
                    target[i:i+4] = product_bytes(raw,sample) if sample else raw
        require(m.get(OWNER+0x168,16)==target and
                m.get(PEER+0x270,4)==(sample if mode==5 else bytes(4)),"Input words and owner route")

def examples():
    # Use midpoints well inside valid truncation intervals, then choose a reachable
    # additive input. No fitted coefficient is a claim about the historical camera.
    for a in range(19):
        low = max((a+1)/255,a/229)
        high = min((a+2)/255,(a+1)/229)
        if high<=low:
            require(a==18,"First disjoint open intervals")
            break
        fraction = single((low+high)/2)
        strength = int(256*fraction)
        color = next(x for x in range(256) if x*strength>>8==a)
        yield fraction,min(1,single((color+.125)/255)),a


def before_birth(m):
    m.put(PEER+0x228,u32(0))
    m.put(OWNER+60,u32(0))
    m.put(OWNER+0x178,words(DATA,0))
    m.put(OWNER+0x18c,u32(1))
    m.put(DATA,words(0x80ffffff,0x80e5e5e5))
    m.put(PEER+0x104,words(12,29))
    m.put(SYS+64,f32(8,1,-4,3))
    m.put(PEER+0x1f4,u32(OTHER))
    m.put(OWNER+0x30,u32(SPEC))
    m.put(SPEC+20,u32(0x05030000))
    for high,ignore in product((0,1,49,50,51,52,99),(0,256)):
        m.put(OWNER+64,u32(high<<16))
        m.put(PEER+240,u32(ignore))
        m.put(OWNER+12,u32(3))
        m.call(5545,OWNER,allow=((OWNER+144,8),))
        require(m.get(OWNER+144,8)==words(12,29),"Time pair")
        m.call(5930,OWNER,allow=((OWNER+12,4),(OWNER+144,8),(OWNER+230,2),
                                  (OWNER+328,16),(OWNER+360,8)))
        require(m.get(OWNER+328,16)==f32(8,1,-4,0) and m.word(OWNER+12)==0x10003
                and m.get(OWNER+230,2)==(bytes([3,5]) if high<51 and not ignore else bytes(2)),
                "Group sample, pair and owner service")
    passed = []
    for d,c,a in examples():
        mul,add = stage(m,d,0,1,2,(c,c,c))
        require(add==bytes([a,a,a,0]) and mul==single(1-d),"Separate affine parameters")
        for n in (0,1,3):
            m.put(PEER+0x1e4,u32(0x350000|n))
            m.put(OTHER,bytes([85])*912)
            m.put(OWNER+360,bytes(8))
            m.call(19158,PEER,allow=((OWNER+12,4),(OWNER+144,8),(OWNER+230,2),
                                     (OWNER+328,16),(OWNER+360,8),*((OTHER+304*j+208,16) for j in range(n))))
            require(m.get(OWNER+360,8)==words(0x80fdfdfd,0x80e4e4e4) and m.trace.count(m.r[5930])==1
                    and all(m.get(OTHER+304*j+208,16)==(bytes(16) if j<n else b"U"*16)
                            for j in range(3)),"Different native inputs, same paired RGB")
        passed.append(a)
    require(passed==list(range(18)),"Admitted examples")
    for d,k,start,end in ((0,0,255,229),(1,0,253,228),(2,0,252,227),(2,1,253,228),(3,1,253,228),(20,1,253,229)):
        stage(m,d,0,250,2,(k,k,k))
        m.call(19158,PEER,allow=((OWNER+12,4),(OWNER+144,8),(OWNER+230,2),
                                 (OWNER+328,16),(OWNER+360,8),*((OTHER+304*j+208,16) for j in range(3))))
        require(m.get(OWNER+360,8)==bytes([start]*3+[128]+[end]*3+[128]),"Neighbor distances")


def survey(images):
    return measure(images,lookup,STARTS,Lighting,(find,fog,colors,before_birth))
