"""Verify native CPU program overrides on synthetic dependency and descriptor blocks."""
from __future__ import annotations

from itertools import product
import struct

from draw_probes import Draw,CTX,DEPS,DESC,TEX,MAT,OP,POOL,MAP,u32,pack,words,lookup as drawing
from entry_checks import targets
from native_index import require
from stock_flow import REGIONS

Q = DESC+0x4000
COMMANDS = DESC+0x4800
VARIABLES = DESC+0x5000
FIRST = DESC+0x6000
SECOND = FIRST+256
SOURCE_KEYS = (0x6210,0x6211,0x84C0,0x84C1,0x84C2,0x84C3,0x8576,0x8578,0x8579)
KEYS = {
    12369:dict(zip(SOURCE_KEYS,(1,2,3,4,5,6,14,15,13))),
    12370:{0x301:1,0x302:2,0x303:3,0x8580:4,0x8581:8,0x8582:12,0x8583:5,0x8584:9,0x8585:13},
    12372:{0x2100:1,0x104:2,0x8574:3,0x8575:4,0x84E7:5,0x86AE:6,0x86AF:7,0x6401:8,0x6402:9},
    12373:{0x303:1,0x8580:2,0x8581:4,0x8582:6,0x8583:3,0x8584:5,0x8585:7},
    12376:{0x8578:1},
}


def lookup(images):
    rows = drawing(images)
    for g,r in rows.items():
        targets(images[g],r,((11670,0x26C,12371),(11670,0x9FC,12372),(11670,0xA40,12369),
                             (11670,0xB04,12370),(11670,0xB64,12373),(11670,0xDA0,12376)))
    return rows


def conversions(m):
    keys = {k+v for table in KEYS.values() for k in table for v in (-1,0,1)}
    keys.update((0,1,0x300,0x1E01,0x8577,0x8579,0xFFFFFFFF))
    for fn,table in KEYS.items():
        for key in sorted(keys):
            require(m.call(fn,key)==table.get(key,0),f"Conversion {fn} {key}")
    for value in (-4,-1,0,.5,1,1.5,2,2.00001,3,4,4.5,8):
        m.uc.reg_write(m.a.UC_ARM_REG_S0,int.from_bytes(pack(value),"little"))
        require(m.call(12371)=={2:1,4:2}.get(value,0),"Exact scales")


def replace(word,mask,value):
    return word&~mask|value&mask


def edit(buf,position,value,mask=0xFFFFFFFF):
    k = struct.unpack_from("<I",buf,position)[0]
    struct.pack_into("<I",buf,position,replace(k,mask,value))


def uniform(a,b,op,vals):
    channels = [int(x*(256 if 63<=op<=66 else 255)) for x in vals]
    if 62<=op<=66:
        edit(b,(4,0,8,12,16)[op-62],sum((v&1023)<<shift for v,shift in zip(channels,(20,10,0))),0x3FFFFFFF)
    elif op==10:
        a[8:12] = bytes(j&255 for j in channels)
    else:
        for j in range(6):
            first = 7+10*j
            if first<=op<=first+1:
                shift = 16*(op-first)
                edit(a,28+20*j,{2:1,4:2}.get(vals[0],0)<<shift,3<<shift)
            elif op==first+2:
                a[24+20*j:28+20*j] = bytes(k&255 for k in channels)


def selectors(a,op,keys):
    j,k = divmod(op,10)
    if op==60:
        edit(a,0,int(keys[0]!=0x84C2)<<13,0x2000)
    elif op==61:
        if 0x84C0<=keys[0]<=0x84C2:
            edit(a,0,(keys[0]-0x84C0)<<8,0x300)
    elif k==0 and 2<=j<=5:
        for index,source in enumerate(keys[:2]):
            shift = 8+4*index+j-2
            edit(a,4,KEYS[12376].get(source,0)<<shift,1<<shift)
    elif 1<=k<=6 and j<6:
        fn = (12372,12372,12369,12369,12370,12373)[k-1]
        pos = (20,20,12,12,16,16)[k-1]+20*j
        first = (0,16,0,16,0,12)[k-1]
        for t,source in enumerate(keys[:1 if k<=2 else 3]):
            shift = first+4*t
            mask = (7 if k==6 else 15)<<shift
            edit(a,pos,KEYS[fn].get(source,0)<<shift,mask)

def prepare(m,flags,loops,extra=0,linked=False):
    m.begin(0)
    init = [bytes((i*13+extra+3)&255 for i in range(n)) for n in (132,20)]
    m.put(FIRST,init[0])
    m.put(SECOND,init[1])
    leading = (1,3,5,7) if extra&1 else (0,0,0,0)
    m.put(DESC+0x14,u32(flags))
    m.put(DESC+0x1C,words(COMMANDS,leading[0]|0xCA000000,0,leading[1]|0xF0000000,0,
                         leading[2]<<24,leading[3]|len(loops[0])<<5|len(loops[1])<<14))
    m.put(Q+16,words(FIRST,SECOND))
    a,b = [bytearray(u) for u in init]
    commands = []
    for stage,ops in enumerate(loops):
        for op,values in ops:
            slot = (op*13+extra)%32 if not linked else 0
            offset = 0 if linked else (op*59+extra)%509
            m.put(Q+28+4*slot,u32(VARIABLES))
            ptr = VARIABLES+4*offset
            if stage:
                m.put(ptr,words(*values))
                selectors(a,op,values)
            else:
                m.put(ptr,pack(*values))
                uniform(a,b,op,values)
            commands.append(slot|offset<<5|op<<14|0xBEC00000)
    m.put(COMMANDS+4*sum(leading),words(*commands))
    if linked:
        m.put(CTX+0x188,u32(1))
        m.put(CTX+0x198,words(FIRST,SECOND))
        m.put(DESC+64,words(DEPS,1))
        m.put(DEPS,u32(13))
        m.put(CTX+0x210+13*4,u32(VARIABLES))
        m.call(11713,CTX,MAT,0)
        require(m.r[11670] in m.trace and m.word(CTX+0x1D0)==OP,"Program correction call")
        output,begin = OP,OP+32
    else:
        m.call(11670,CTX,Q,DESC)
        output,begin = Q,OP
    end = begin
    for i,bit,old,want,aligned in ((0,2,FIRST,a,144),(1,4,SECOND,b,32)):
        require(m.get(old,len(want))==init[i],"Shared binding modified")
        current = m.word(output+16+i*4)
        if flags&bit:
            require(current==end and m.get(end,len(want))==bytes(want),
                    f"Selected binding {loops} {i}")
            end += aligned
        else:
            require(current==old,"Inactive override")
    require(m.word(CTX+20)==end,"Override allocation")


def passes(m):
    for flags in range(8):
        prepare(m,flags,([],[]))
    for op in range(128):
        for t,vals in enumerate(((0,.25,.5,1),(2,1,.5,0),(4,0,.75,.125))):
            prepare(m,6,([(op,vals)],[]),t)
        for t,vals in enumerate(((0x8578,0x8579,0x8584),(0x84C1,0x8578,0x84C3),
                                 (0x8583,0x8581,0x303),(0x2100,0x84C2,0x1E01))):
            prepare(m,2,([],[(op,vals)]),t)
    for op,key in product((60,61),range(0x84BF,0x84C4)):
        prepare(m,2,([],[(op,(key,0,0))]),key&1)
    for start in (0,1,27,91):
        for first,last in ((7,1),(17,11),(27,21),(37,31),(47,41),(57,51)):
            data = [(first,(4,1,0,0)),(first+1,(2,0,1,1)),(first+2,(.75,.125,1,.5))]
            state = [(last,(0x86AF,0,0)),(last+2,(0x84C1,0x8579,0x8576)),
                     (last+4,(0x8582,0x8581,0x301))]
            prepare(m,6,(data,state),start)
    for t in range(6):
        for flags in (2,6):
            for op in (7,8,9):
                prepare(m,flags,([(10*t+op,(2,.5,1,0))],[]),1,True)
            for op in (1,3,5,6):
                prepare(m,flags,([],[(10*t+op,(0x8585,0x84C3,0x8580))]),1,True)


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Draw(images[reg],reg,r)
        conversions(m)
        passes(m)
        result = {k:n for k,n in m.summary.items() if k!=11713}
        require(all(result.values()) and (not out or out==result),"Program override coverage")
        out = result
    return {i:(*(rows[reg][i] for reg in REGIONS),v) for i,v in out.items()}
