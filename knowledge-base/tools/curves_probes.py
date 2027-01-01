"""Check motion track selectors, packed rotations and equipment writes on controlled nodes."""
import math
from itertools import product
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, f32, measure
from replay_native import ARENA, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
OUT = ARENA+0xb0000

STARTS = (5054,16580,16581,18973,18974,18975,18976,18977,18978,18979,18980,18981,18982)
WIDTHS = (0,0,0,16,8,4,8,4,12,16,0,4,4,4,6,5,0,4,0,8,4,2)


def lookup(images):
    starts = recover(images,{5054:(0,0xe8),18977:(0,0x180),18982:(0,0x34)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((5054,0x40,23230),(5054,0xcc,18976),(5054,0x108,18981),
                      (5054,0x11c,16580),(5054,0x134,18981),(5054,0x168,18981),(5054,0x17c,16581)))
        table = load_word(im,r[18981]+0x18c)
        r['table'] = table
        require(load_word(im,r[18977]+0x180)==table+16*12 and
                all(load_word(im,table+12*k)==size for k,size in enumerate(WIDTHS)),"Evaluator tables")
        for k,i in ((7,18973),(14,18975),(15,18974)):
            r[i] = load_word(im,table+12*k+8)
        targets(im,r,tuple((i,off,idx) for i,idx in ((18973,18978),(18974,18979),(18975,18980))
                           for off in (0x78,0x104,0x158)))
        require(all(load_word(im,table+k*12+8)==r[i]+offset for k,i,offset in
                    ((5,18976,0xa8),(6,18975,0x208),(9,18976,0x1fc),(11,18980,0x26c),
                     (12,18980,0x480),(13,18980,0x688),(19,18982,0x38),(20,18976,0x24))),
                "Internal table entries")
    return starts


def single(x):
    return struct.unpack("<f",struct.pack("<f",x))[0]


def decode(code,data,basis):
    """Return the components before normalization. Scalar curves use a separate table."""
    if code==3 or code==8:
        return struct.unpack_from("<3f",data)
    if code==9:
        return struct.unpack_from("<4f",data)
    if code==6:
        n = int.from_bytes(data[:8],"little")
        return tuple((((n>>s)+8192)%16384-8192)/8192 for s in (42,28,14,0))
    if code in (4,5):
        raw = struct.unpack_from("<3H" if code==4 else "<3B",data)
        span = 65520 if code==4 else 240
    elif code==7:
        n = int.from_bytes(data[:4],"little")
        raw = tuple((n>>s)&127 for s in (21,14,7,0))
        require(min(raw)>=8,"Unsigned rotation control")
        span = 112
    elif code in (11,12,13):
        n = int.from_bytes(data[:4],"little")
        raw = [8,8,8,8]
        raw[code-11] = n&16383
        raw[3] = (n>>14)&16383
        span = 16368
    elif code==14:
        a,b,c = struct.unpack_from("<3H",data)
        raw = (a&2047,(a>>11)*64+(b&63),(b>>6)*2+(c&1),(c>>1)&2047)
        span = 2032
    else:
        require(code==15,"Unknown motion encoding")
        a,b,c,d,e = data[:5]
        raw = (2*a+(b&1),(b>>1)*4+(c&3),(c>>2)*8+(d&7),(d>>3)*16+(e&15))
        span = 496
    step = single(1/span)
    return tuple(single(basis[i+4]+single(basis[i]*single((v-8)*step))) for i,v in enumerate(raw))


def interpolate(code,x,y,t):
    if len(x)==3:
        return tuple(single(single(v*(1-t))+single(w*t)) for v,w in zip(x,y))
    if code==9 and not t:
        return x
    sign = -1 if sum(v*w for v,w in zip(x,y))<0 else 1
    q = tuple(v*(1-t)+w*sign*t for v,w in zip(x,y))
    length = math.sqrt(sum(v*v for v in q))
    return tuple(v/length for v in q)


def close(actual,wanted):
    require(len(actual)==len(wanted) and all(abs(v-w)<=.000004*max(1,abs(w)) for v,w in zip(actual,wanted)),
            "Motion channel mismatch")


def floats(data):
    return struct.unpack("<"+"f"*(len(data)//4),data)


BASIS = (1.0,-2.0,4.0,.5,-.5,.4,-1.5,.125)


class Pose(Fixture):
    def vector(self,n):
        return floats(b"".join(self.bits(k) for k in range(n)))


def packed(m):
    for code,unpack,sample,hexes in (
            (7,18978,18973,(0x4455510a,0x053c55a0,0x45c20a20)),
            (14,18980,18975,(0x455535657678,0x042418f16334,0x4a2b6f08af08)),
            (15,18979,18974,(0x45258795a1,0x0a52837a02,0x4282be21af))):
        basis = floats(f32(*BASIS))
        m.put(PEER,f32(*basis))
        for lo,hi in zip(hexes,hexes[1:]):
            pair = [v.to_bytes(WIDTHS[code],"little") for v in (lo,hi)]
            m.put(DATA,b"".join(pair))
            a,b = [decode(code,row,basis) for row in pair]
            for j,wanted in enumerate((a,b)):
                raw = (lo,hi)[j] if code==7 else DATA+j*WIDTHS[code]
                m.call(unpack,OUT,raw,PEER,PEER+16,allow=((OUT,16),))
                close(floats(m.get(OUT,16)),wanted)
            for t in (0,.25,.5,.75,1):
                m.singles(t)
                m.call(sample,DATA,PEER)
                close(m.vector(4),interpolate(code,a,b,t))


def scalars(m):
    for code in (2,3,4,5):
        base,step = -.75,2.0
        stride = WIDTHS[code+16]
        m.put(STATE,u32(code)+u32(0)+f32(base,step)+u32(DATA))
        m.put(OWNER,bytes([97])*16)
        m.call(18982,OWNER,STATE,allow=((OWNER,12),))
        require(m.get(OWNER,16)==u32(STATE)+f32(0)+u32(DATA)+b"aaaa","Scalar cursor size")
        if code==3:
            keys = f32(2)+u32(4)+f32(6)+u32(2)+f32(1)+u32(0)
        elif code in (4,5):
            fmt = "<HH" if code==4 else "<BB"
            keys = b"".join(struct.pack(fmt,8+int(x*(65520 if code==4 else 240)),d)
                            for x,d in ((0,4),(1,2),(.25,0)))
        else:
            keys = bytes(1)
        m.put(DATA,keys)
        values = (2,6,1) if code==3 else (base,base+step,base+step/4)
        for t in (0,5.5,4,7,2,6,1):
            j = 0 if t<4 or code==2 else 1 if t<6 else 2
            pos = (0,4,6)[j]
            ratio = 0 if j==2 or code==2 else (t-pos)/(4 if j==0 else 2)
            expected = values[j]+ratio*(values[min(j+1,2)]-values[j])
            m.singles(t)
            m.call(18977,OWNER,allow=((OWNER+4,8),))
            close(m.vector(1),(expected,))
            require(m.get(OWNER+4,8)==f32(pos)+u32(DATA+stride*j),"Scalar cursor position")


def cursors(m):
    m.put(OWNER,bytes(16))
    m.call(18981,OWNER)
    require(m.vector(4)==(0,0,0,1),"Null track fallback")
    for marker in (.25,1,17.5):
        for kind in (1,2,3,6,8,9):
            initial = (.125,.25,-.75,3.5)
            m.put(STATE,u32(kind)+f32(marker)+u32(0)+u32(DATA)+f32(*initial)+u32(PEER))
            m.call(18976,OWNER,STATE,allow=((OWNER,16),))
            require(m.get(OWNER,16)==u32(STATE)+f32(0)+u32(DATA)+f32(marker),"Motion cursor copy")
            if kind==3:
                blob = b"".join(f32(x,y,z)+u32(t) for x,y,z,t in ((1,2,3,2),(4,5,8,2),(1,3,0,0)))
            elif kind==6:
                blob = b"".join(((d<<56)|(x<<42)|(y<<28)|(z<<14)|w).to_bytes(8,"little")
                                for x,y,z,w,d in ((4096,1300,0,6200,2),(9192,0,0,14000,2),(0,6000,0,0,0)))
            elif kind==8:
                blob = f32(1,2,3,4,5,8,1,3,0)
            elif kind==9:
                blob = f32(.6,.8,0,0,-.8,-.6,0,0,0,0,0,1)
            else:
                blob = bytes(1)
            m.put(DATA,blob)
            period = 1 if kind in (8,9) else 2
            for t in (0,1.5,3,2.5,1,3.75,.5):
                time = t*period/2
                m.singles(time)
                m.call(18981,OWNER,allow=((OWNER+4,8),))
                if kind in (1,2):
                    require(m.vector(4)==initial and m.word(OWNER+8)==DATA,"Constant motion")
                    continue
                j = int(time//period)
                stride = WIDTHS[kind]
                a,b = (decode(kind,blob[i*stride:],BASIS) for i in (j,j+1))
                close(m.vector(len(a)),interpolate(kind,a,b,time/period-j))
                require(m.get(OWNER+4,12)==f32(period*j)+u32(DATA+j*stride)+f32(marker),
                        "Interval seek and fourth word")


def equipment(m):
    table = DATA+0x1000
    record = DATA+0x1200
    tracks = DATA+0x1400
    remap = DATA+0x1800
    m.put(OWNER+4,u32(PEER)+bytes(1))
    m.put(PEER+0xe30,u32(STATE))
    m.put(DATA+100,u32(table))
    m.put(table+6,h16(2)+u32(0)+u32(record))
    m.put(record,u32(tracks)+u32(1))
    values = f32(.25,2,-.5,.75)
    m.put(tracks+4,f32(1)+bytes(8)+values+bytes(4))
    for i,entry in enumerate((16580,16581)):
        for word in (values,f32(3,1,0,4)):
            m.put(tracks+16,word)
            off = 0x58+16*i
            m.put(OUT,bytes([85])*168)
            m.call(entry,OUT,tracks+16,allow=((OUT+off,16),))
            require(m.get(OUT+off,16)==(word[:12]+bytes(4) if i else word),"Node setter")
    m.put(tracks+16,values)
    for layer,k in product((0,2),range(7)):
        slot = STATE+0x5bf8+0x10f8*layer
        m.put(slot+0x224,u32(OUT)+u32(remap))
        m.put(tracks,u32(2|(k<<8)|(78<<24)))
        for handle,index,t,mapping in ((DATA,1,0,2),(DATA,1,.5,255),(DATA,255,0,2),
                                       (0,1,0,2),(DATA,2,0,2),(DATA,1,-.5,2)):
            m.put(OWNER+0x27c,u32(handle))
            m.put(remap+78,bytes([mapping]))
            m.put(OUT,bytes([85])*504)
            ok = handle and index==1 and t>=0 and mapping==2 and k<6
            offset = 2*168+(0x58,0x78,0x68)[k%3]
            m.singles(t)
            m.call(5054,OWNER,index,layer,allow=((OUT+offset,16),) if ok else ())
            expected = bytearray([85])*504
            if ok:
                expected[offset:offset+16] = values if k%3==0 else values[:12]+bytes(4)
            require(m.get(OUT,len(expected))==expected,"Bone remapping and destination")


def survey(images):
    return measure(images,lookup,STARTS,Pose,(packed,scalars,cursors,equipment))
