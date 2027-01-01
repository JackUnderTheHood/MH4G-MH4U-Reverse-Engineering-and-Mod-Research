"""Trace program entry, descriptor output and vector resolution as separate observations."""
from __future__ import annotations

import itertools

import scoring_probes as score
from actor_probes import jump
from entry_checks import recover, targets
from native_index import require
from replay_native import u32
from scoring_probes import S, O, HUNTERS, OTHERS, PEER, zero, yes, floats, CONTROL
from stock_flow import REGIONS

STREAM = CONTROL+0x600
TABLE = CONTROL+0x800
ITEMS = CONTROL+0x900
NEW = (35,19,71)
OWNERS = (15798,15864,16055,16056,16084,16248)


def lookup(images):
    scores = score.lookup(images)
    found = recover(images,{15798:(0,0x3E8),15864:(0,0xC0),16055:(64,0x1E8),16056:(0,0x74),
                            16084:(0x9C,0x294),16248:(0xC0,0x2C4),16519:(44,0x2C0)})
    for r,entries in found.items():
        entries.update(scores[r])
        targets(images[r],entries,[(15798,0x388,15859),(15798,0x394,15858),(15798,0x3B8,15810),
            (15798,0x3C4,16521),(15798,0x3DC,15949),(15864,0xB4,16084),(16084,0xB0,15944),
            (16055,0x224,15864),(16056,0x68,16248),(16084,0x148,16248),
            (16519,0x794,16055),(16519,0x28C,15864),(16519,0x2B0,15864)])
    return found


def exercise(image,reg,row):
    m,invoke,reset,call,literal,state,stubs = score.make_fixture(image,reg,row)
    require(literal(15798,0x3E8)==literal(16519,0x344)==literal(16219,0x3D4),"Vector identity")
    hooks = {**stubs,call(16248,0x1F4):zero,call(16248,0x298):yes,
             call(16248,0x334):lambda cpu,_,k,*args:PEER if k==1 else 0,
             call(15944,0x89C):zero,call(15944,0x7AC):zero}

    def initial():
        reset()
        score.traits(m,3)
        m.put(S+0x278,b"\0"*8)
        m.put(S+0x218,floats(*([12]*8)))
        m.put(S+0x294,u32(7))
        m.put(S+0x290,b"\x0f\0\x03")
        m.put(S+0x29C,u32(90))
        m.put(S+0x2AC,u32(91))
        m.put(S+0x2B4,u32(92))
        for j in range(1,4):
            actor = (HUNTERS[1],OTHERS[1],PEER)[j-1]
            m.put(actor+0x1000+(16,8,0x198)[j-1],floats(*(x+j for x in NEW)))

    def descriptor(slot):
        return tuple(m.get(S+k+slot,1)[0] for k in (0x278,0x27A,0x27C))

    def vector(slot):
        return m.get(S+0x218+slot*16,12)

    for slot,raw in itertools.product((0,1),(0,1,2,3,4)):
        initial()
        args = (S+0x278+slot,S+0x27A+slot,S+0x27C+slot,S+0x27E+slot,
                S+0x280+slot*4,S+0x288+slot*2,S+0x218+slot*16,slot)
        invoke(16084,raw,0,0,stack=args,stubs=hooks)
        expected = (2,1,2,3,3)[raw]
        require(descriptor(slot)==(expected,2,1) and state(0x294)==(0,) and
                descriptor(1-slot)==(0,0,0),"Selector-specific search")

    for slot,kind,mode in itertools.product((0,1),(1,2,3),(0,2)):
        initial()
        invoke(15864,kind,mode,1 if mode else 0,stack=(slot,),stubs=hooks)
        require(descriptor(slot)==(kind,2,1) and state(0x294)==(0,) and
                vector(slot)==floats(12,12,12),"Descriptor write or premature vector")
        invoke(16056,0,slot,stubs=hooks)
        require(vector(slot)==floats(*(x+kind for x in NEW)) and vector(1-slot)==floats(12,12,12),
                "Typed resolution")

    for kind,area,mask in itertools.product((1,2,3),(0,1),(0,1)):
        initial()
        m.put(S+0x278,bytes([kind,0,10 if mask else 2,0,2 if mask else 1]))
        m.put(S+0x14C,bytes([area]))
        addr = (S+0x27A,S+0x27C,S+0x27E,S+0x280,S+0x288)
        invoke(16248,0,S+0x218,S+0x278,stack=addr,stubs=hooks)
        require(vector(0)==(floats(12,12,12) if area else floats(*(x+kind for x in NEW))),
                "Mask resolution or cross-area rejection")
    for slot,kind,mode in itertools.product((0,1),(1,2,3),(0,2)):
        initial()
        m.put(STREAM,bytes([slot,kind,mode,1 if mode else 0]))
        invoke(16055,STREAM,0,stubs=hooks)
        require(descriptor(slot)==(kind,2,1) and vector(slot)==floats(*(x+kind for x in NEW))
                and row[15864] in m.trace and row[16248] in m.trace,"Command one transfer")

    delegates = {call(15798,k):zero for k in
                 (0xD4,0x1AC,0x1C4,0x200,0x228,0x258,0x2A8,0x354,0x388,0x394,0x3A0,
                  0x3AC,0x3B8,0x3C4,0x3D0,0x3DC)}
    for gate,byte in itertools.product((0,1),repeat=2):
        initial()
        m.put(S+0x79B8,bytes([byte]))
        m.put(S+0x198,floats(1,2,3))
        invoke(15798,stubs={**delegates,call(15798,0x360):lambda *_:gate})
        sequence = [call(15798,k) for k in (0x388,0x394,0x3A0,0x3AC,0x3B8,0x3C4,0x3D0,0x3DC)]
        expected = [] if gate or byte else sequence
        require([event[0] for event in m.events if event[0] in sequence]==expected and
                m.get(S+0x150,12)==floats(1,2,3),"Scheduler gate or order")

    m.bind(literal(16519,0x338),CONTROL+0x2000)
    m.put(CONTROL+0x2000,bytes(4096))
    m.bind(m.word(call(16519,0x77C)+60),CONTROL+0x5000)
    accept = jump(image,call(16519,0x77C)+52)
    delegates = {**hooks,accept:zero,call(16519,0xD8):zero}
    for index in range(4):
        initial()
        m.put(S+0x290,bytes(4))
        m.put(S+0x1D9,b"\1")
        m.put(S+0x330+4*index,u32(20000))
        m.put(S+0xB04,u32(TABLE))
        m.put(TABLE,u32(ITEMS+16))
        m.put(ITEMS+16,u32(STREAM+128))
        m.put(HUNTERS[index]+0x1010,floats(12+index,5,15))
        m.put(TABLE+12,u32(ITEMS))
        m.put(ITEMS,u32(STREAM))
        m.put(STREAM,bytes([0,7,18,255]))
        invoke(15949)
        require(m.word(S+0xB08)==STREAM and m.get(S+0x3E0,1)==bytes([index]),
                "Program three was not selected")
        invoke(16519,0,0,stubs=delegates)
        require(row[15864] in m.trace and row[15944] in m.trace and descriptor(0)==(1,2,index)
                and vector(0)==floats(12+index,5,15) and m.events[-1]==(accept,O,7,18,0),"Threshold-to-descriptor propagation")
    require(m.summary.pop(15949)==m.summary.pop(16519)==4,"Integrated invocation count")
    require(set(m.summary)==set(OWNERS),"Missing descriptor probe")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Descriptor invocation counts")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
