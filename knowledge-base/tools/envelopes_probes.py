"""Test generator scheduling, active chains, particle envelopes and paired motion points."""
from itertools import product
import struct
from actor_probes import load_word
from entry_checks import targets
from cadence_probes import (Cadence,lookup as clocks,words,OWNER,STATE,PEER,SPEC,VT,OUT,SYS,
                            OTHER,ARENA,f32,u32,single,CAMERA)
from native_index import require
from region_fixture import measure
from replay_native import h16
from tints_probes import DATA,BASE,PARAM,CHILD

STARTS = (5536,5537,5538,5546,5790,5794,5822,5828,5845,5855,5888,5929,5931,23462,24494)


def lookup(images):
    rows = clocks(images)
    for reg,r in rows.items():
        im = images[reg]
        def val(i,off):
            return load_word(im,r[i]+off)
        r[5828],r[5929],r[5931],r[6308] = (val("model",k) for k in (64,72,44,80))
        targets(im,r,((5828,0x1d4,5538),(5828,0x224,5798),(5538,0x90,23464),
                      (5929,0x44,5855),(5929,0x4c,5845),(5929,0xa0,5794),(5929,0x178,5798),
                      (5931,12,5546),(5793,0xc4,5536),(5820,0x148,5888),
                      (5888,0x44,5537),(5888,0xc8,5537),(5888,0x8c,5798),
                      (5845,0xc0,23050),(5845,0xd0,5790),(5845,0x140,23462),
                      (5845,0x268,5822),(5855,0xdc,23050),(6308,0x90,24494),(6308,0x1dc,24494)))
        require(val(5536,0x30c)==val(5790,0x9c)==val(5822,0xa8)==val(5845,0x330)==val(5855,0xfc)
                ==r["integers"] and val(5536,0x310)==val(23462,0x54)==r["clock"] and
                val(5538,0x188)==r["camera"] and val(5929,0x274)==r["origin"],"Generator data")
    return rows

SIDE = ARENA+0x13c000
TRACK = ARENA+0x140000


class Envelope(Cadence):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.put(OWNER+0x34,u32(TRACK))
        self.put(PEER+280,u32(0x20000))
        self.put(PEER+0x1a0,f32(1,1,1,0,1))
        self.put(PEER+0x1f0,u32(0))
        self.put(OWNER+240,f32(1))
        self.put(CHILD+224,f32(2,3,4,0,0,0,0,4))
        self.put(VT,bytes(1024))

    def side(self,p=SIDE):
        return struct.unpack("<f6H",self.get(p,16))

def trajectory(a,b,c):
    """Raw scalar, cursor, phase, keep, request a multiply on this update."""
    if a:
        yield (single(1/(a+1)),0,1,1,0)
        for t in range(1,a):
            yield (single((t+1)/(a+1)),t,1,1,1)
        yield (1.,b or c or a,2 if b else 3 if c else 4,1,1)
    elif b:
        yield (1.,b,2,1,0)
    else:
        yield (1.,c or 1,3,1,0)
    if b:
        for n in range(b-1,0,-1):
            yield (1.,n,2,1,0)
        yield (1.,c,3 if c else 4,1,0)
    if c:
        for n in range(c-1,0,-1):
            yield (single(n/c),n,3,1,1)
        yield (0.,0,4,0,0)
    elif a or b:
        yield (1.,0 if b else a,4,0,0)
    else:
        yield (0.,0,4,0,0)


def durations(m):
    for mode,seed,extent in product(range(4),(0,8,15,4094,4095,8209),(0,1,4,35)):
        m.put(TRACK,words(1|extent<<16,7|extent<<16,8|extent<<16,0))
        m.put(PEER+280,u32(mode<<16))
        m.put(OWNER+68,u32(seed))
        m.put(SIDE,bytes(16))
        m.call(5536,OWNER,STATE,SIDE,allow=((OWNER+68,4),(SIDE,16)))
        shift = 0 if mode==2 else 1 if mode else 2
        chosen = tuple(max(1,(x+m.roll(seed+j+1)%(extent+1))>>shift) for j,x in enumerate((1,7,8)))
        require(m.word(OWNER+68)==seed+3 and m.side()[1:4]==chosen and
                m.side()[0]==single(1/(chosen[0]+1)),"Inclusive duration ranges and owner adjustment")
    m.put(PEER+280,u32(0x20000))
    for a,b,c in product((0,1,2,5),(0,1,2,4),(0,1,2,7,10,20)):
        m.put(TRACK,words(a,b,c,0))
        m.put(STATE+12,u32(0))
        m.put(OWNER+60,u32(0))
        m.put(SIDE,bytes(16))
        for t,(gain,rem,phase,live,apply) in enumerate(trajectory(a,b,c)):
            m.put(STATE+12,u32(0))
            if not t:
                m.call(5536,OWNER,STATE,SIDE,allow=((OWNER+68,4),(SIDE,16)))
            else:
                ret = m.call(5537,OWNER,STATE,SIDE,allow=((SIDE,16),(STATE+12,4)))
                require(ret==live,"Keep particle")
            require(m.side()==(gain,a,b,c,rem,0,phase) and
                    m.word(STATE+12)==apply<<6,"Envelope phase, gain and option")

    for maximum,clear,force in product((0,1,4,10),(0,1),(0,1)):
        m.put(OWNER+60,u32(1<<28))
        m.put(STATE+12,u32(clear<<1))
        m.put(OWNER+12,u32(force<<29))
        m.put(SIDE,bytes(16))
        m.put(TRACK,words(0,3,4,maximum<<16))
        m.call(5536,OWNER,STATE,SIDE,allow=((OWNER+68,4),(SIDE,16)))
        for j in range(1,8):
            m.call(5537,OWNER,STATE,SIDE,allow=((STATE+12,4),(SIDE,16)))
            expected = 3 if clear else maximum or 999
            if force:
                expected = 1
            require(m.side()[4:]==((4 if j>=expected else 3-j if clear else 3),
                                   (maximum if clear else max(0,maximum-j)),
                                   ((3 if j>=expected else 2)|(0 if clear else 256))),"Sustained hold and override")
            if j>=expected:
                break
    m.put(OWNER+12,u32(0))
    m.put(OWNER+60,u32(0))

def cycle(m):
    for rise,hold,fade,square,ordinal in product((0,2),(0,3),(0,1,7,10,20),(0,1),(0,2)):
        m.put(STATE,bytes(128))
        m.put(STATE+8,words(ordinal,0x4000000))
        m.put(OWNER+0x20,u32(SIDE))
        m.put(OWNER+0xbc,u32(256))
        m.put(OWNER+0xd0,u32(16))
        m.put(OWNER+60,u32(square<<30))
        m.put(OWNER+168,words(STATE,STATE,0,0))
        m.put(SIDE,bytes(512))
        p = SIDE+256+16*ordinal
        m.put(TRACK,words(rise,hold,fade,0))
        seq = list(trajectory(rise,hold,fade))
        m.call(5536,OWNER,STATE,p,allow=((OWNER+68,4),(p,16)))
        for gain,cursor,phase,live,apply in seq[1:]:
            m.put(STATE+12,u32(1<<26))
            m.call(5888,OWNER,allow=((STATE,8),(STATE+12,4),(p,16),(OWNER+168,16)))
            final = single(gain*gain) if live and square else gain
            chains = words(STATE,STATE,0,0) if live else words(0,0,STATE,STATE)
            require(m.side(p)==(final,rise,hold,fade,cursor,0,phase) and m.get(OWNER+168,16)==chains
                    and m.word(STATE+12)==(live<<26|apply<<6),"Squared scalar and release instant")
    m.put(OWNER+60,u32(0))


def lists(m):
    for n,active,d in product(range(5),range(4),(0,1)):
        pending = [STATE+512*i for i in range(n)]
        live = [STATE+2048+512*i for i in range(active)]
        def pair(group):
            return words(group[0],group[-1]) if group else bytes(8)
        for group in (pending,live):
            for j,p in enumerate(group):
                m.put(p,words(group[j-1] if j else 0,(group+[0])[j+1],j,0x89ff0007|d<<25,9,17))
                m.put(p+76,u32(77))
        m.put(OWNER+168,pair(live)+pair(pending))
        ret = m.call(5794,OWNER,0x98765,allow=((OWNER+168,16),*((a,80) for a in pending+live)))
        expected = pending.pop(0) if pending else 0
        if expected:
            live.append(expected)
            require(m.get(expected+8,16)==words(0x87650000,0x86000007,0,0)
                    and m.word(expected+76)==0,"Reset and packed sequence")
        require(ret==expected and m.get(OWNER+168,16)==pair(live)+pair(pending),"Pop free head")
        for group in (pending,live):
            for j,p in enumerate(group):
                # The remaining free tail is cleared through +0xB4, even with multiple nodes.
                previous = group[j-1] if j else 0
                if group is pending:
                    previous = 0 if p==pending[-1] else (pending[j-1] if j else expected)
                require(m.get(p,8)==words(previous,(group+[0])[j+1]),"Live links and free-tail behavior")
    m.put(OWNER+168,bytes(16))

def selectors(m):
    m.put(PEER+268,u32(12))
    m.put(SYS+100,u32(553))
    m.put(OTHER+268,u32(43))
    m.put(OWNER+128,u32(7))
    for mode,alternate in product(range(8),(0,1)):
        m.put(PEER+464,u32(OTHER if alternate else 0))
        m.put(SPEC,u32(mode<<24))
        require(m.call(23462,OWNER,SPEC)=={2:12,3:43 if alternate else 12,4:553}.get(mode,7),
                "Generator-only clock")
    m.put(PEER+464,u32(0))
    for i,off in ((5790,0),(5822,4)):
        for delta,progress,seed in product((0.,-2.,.5),(0.,1.25,-5.,3.5,4.5),(0,6,4095)):
            m.put(BASE+80+off,words(2|3<<16))
            m.put(BASE+88+off,f32(delta))
            m.put(OWNER+408+off,f32(progress))
            m.put(OWNER+68,u32(seed))
            count = m.call(i,OWNER,allow=((OWNER+68,4),(OWNER+218,2),(OWNER+408+off,4)))
            n = int(2+progress)
            want = max(2,min(n,5)) if delta else 2+m.roll(seed+1)%4
            change = progress+delta if delta and 2<=n<=5 else progress
            require(m.get(OWNER+218,2)==h16(want) and m.get(OWNER+408+off,4)==f32(change) and
                    m.word(OWNER+68)==seed+int(not delta) and (i!=5822 or count==1),"Two delay sources")
    m.put(BASE,bytes(256))
    for d,s,t in product((0,1),(0,1),(-.25,0.,.25,1.,1.5)):
        m.clear(0,s,d)
        pair = ((1,3,4),(8,-5,2))
        m.put(STATE+32,f32(*pair[0],1,*pair[1],1))
        m.singles(t)
        m.call(24494,OUT,STATE,allow=((OUT,16),))
        require(m.get(OUT,16)==f32(*[(1-t)*a+t*b for a,b in zip(pair[s],pair[d])],0),
                "Position interpolation and extrapolation")

def control(m):
    for direct,opt,requested,mode,mark in product((5546,5931),range(4),(0,1),(0,5,6),(0,1)):
        m.put(OWNER+12,u32(4|mark<<31))
        m.put(OWNER+60,u32(0x10000014))
        m.put(OWNER+67,bytes([mode]))
        m.put(OWNER+68,words(47,19,0x3456abcd))
        m.put(OWNER+132,u32(opt))
        m.call(direct,OWNER,requested,allow=((OWNER+12,4),(OWNER+60,4),(OWNER+67,1)))
        extra = direct==5931
        flags = (mark<<31)|4
        if extra:
            if opt&1:
                flags |= 1<<29
            if not opt&2 or requested:
                flags |= 1<<31
                mode = 5
            else:
                mode = 6
        require(m.word(OWNER+12)==flags and m.word(OWNER+60)==(20 if requested else 0x10000014) and
                m.get(OWNER+67,1)==bytes([mode]) and m.get(OWNER+68,8)==words(47,19),"End state selection")
    m.put(OWNER+60,u32(0))
    m.put(OWNER+132,u32(0))
    for camera,halt,repeat in product(range(5),(0,1),(0,1)):
        m.put(OWNER+76,u32(0))
        m.put(PEER+280,u32(camera<<28))
        m.put(OWNER+12,u32(halt<<31|4))
        m.put(OWNER+60,u32(repeat<<28))
        ret = m.call(5538,OWNER,allow=((OWNER+12,4),))
        blocked = camera==1 and (not halt or repeat)
        require(ret==(1 if blocked else 4) and m.word(OWNER+12)==(halt<<31|(0 if blocked else 4)),
                "Direct activity gate")
    m.put(PEER+280,u32(0x20000))
    for scaled,q in product((0,1),(1,.5,2)):
        m.put(OWNER+60,u32(0))
        m.put(OWNER+12,u32(4))
        m.put(PEER+0x1a0,f32(2,4,1,0,q))
        m.put(CHILD+0x10c,u32(scaled<<20))
        m.put(OWNER+240,f32(.5))
        m.put(OWNER+228,u32(0))
        m.call(5828,OWNER,allow=((OWNER+12,4),(OWNER+244,84)))
        x,y,z,w = (2,4,1,1) if scaled else (4,12,4,4)
        a,b,c,d = (v*q*.5 for v in (x,y,z,w))
        require(m.word(OWNER+12)==0x20004 and m.get(OWNER+244,4)==f32(d)
                and m.get(OWNER+248,80)==f32(a,0,0,0,0,b,0,0,0,0,c,0,1,3,5,1,a,b,c,0),
                "Scale basis and retain translation")
    m.put(CHILD+0x10c,u32(0))

def setup(m,i,d,b=1,n=2):
    m.put(OWNER+12,u32(7))
    m.put(OWNER+0x40,u32(0))
    m.put(OWNER+0x44,u32(1))
    m.put(OWNER+0x4c,u32(0))
    m.put(OWNER+0x3c,u32((i==5855)<<8))
    m.put(OWNER+0x84,u32(4))
    m.put(OWNER+0x190,bytes(24))
    m.put(BASE+0x48,words(n,1,b,0))
    m.put(CHILD+0x11c,u32(d))
    m.put(OWNER+0xa8,bytes(16))
    m.put(OWNER+176,words(STATE,STATE+512))
    m.put(STATE,bytes(1024))
    m.put(STATE+4,u32(STATE+512))
    m.put(STATE+512,words(STATE,0,1))
    m.put(OWNER+0x1ac,u32(0))
    m.put(OWNER+0x1b0,u32(0))
    m.put(OWNER+0xc8,u32(2))


def schedule(m):
    for i,delay,repeat,count in product((5845,5855),(0,1,3),(0,1,3),(1,3,5)):
        setup(m,i,delay,repeat,count)
        for t in range(7):
            ret = m.call(i,OWNER,allow=((OWNER+12,4),(OWNER+67,5),(OWNER+128,4),(OWNER+218,2),
                                        (OWNER+397,2),(OWNER+400,8),(OWNER+418,2)))
            j = t-delay
            length = 1 if i==5855 else repeat or 65536
            mode = 1 if j<0 else 5 if j+1>=length else 3
            want = 0 if j<0 or j>=length else 1 if i==5855 else count
            wait = -j-1 if j<0 else max(0,length-1-j)
            require(ret==want and m.get(OWNER+67,1)==bytes([mode]) and m.word(OWNER+216)>>16==wait
                    and m.word(OWNER+128)==max(j+1,0),"Delay, emission count and post state")
    for i,count,reject in product((5845,5855),(1,2,4),(0,1)):
        setup(m,i,0,1,count)
        m.put(OWNER+0x3c,u32((i==5855)<<8))
        m.put(OWNER+0x18c,u32(0))
        m.put(OWNER+0xe4,u32(0))
        m.put(OWNER+0x4c,u32(0))
        m.put(OWNER+0xf0,f32(1))
        m.put(PEER+280,u32(0x20000))
        shared = []
        def admission(cpu,g,s,p,_):
            shared.append((s,struct.unpack("<f",cpu.get(p+36,4))[0]))
            return 1-reject
        hooks = {m.r[6296]:admission,m.r[6299]:lambda *_:1}
        ret = m.call(5929,OWNER,stubs=hooks,allow=((OWNER,448),(STATE,80),(STATE+512,80)))
        requested = count if i==5845 else 1
        attempts = requested if reject else min(requested,2)
        require(ret==0 and len(m.events_of(6299))==1 and len(shared)==attempts and all(
                p==STATE+512*(j%2) and t==single(j*single(1/requested))
                for j,(p,t) in enumerate(shared)) and m.word(OWNER+400)==(0 if reject else attempts)
                and m.word(OWNER+168)==(0 if reject else STATE) and m.word(OWNER+228)==0x300,
                "Requested positions, capacity, return and rejected-slot reuse")


def survey(images):
    return measure(images,lookup,STARTS,Envelope,(durations,cycle,lists,selectors,control,schedule))
