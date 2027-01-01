"""Bound sight, area, candidate and collision decisions with synthetic owners and query services."""
from itertools import product
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, STACK, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
CHILD = ARENA+0x50000
PARAM = ARENA+0x60000
SYS = ARENA+0x70000
VT = ARENA+0x80000
SPEC = ARENA+0x90000
QUEST = ARENA+0xa0000
OUT = ARENA+0xb0000
ROSTER = ARENA+0xc0000
HUNTERS = ARENA+0xd0000
HUNT = ARENA+0xe0000
SERVICE = ARENA+0xf0000
STARTS = (1116,1312,1315,1380,1387,3689,3690,13390,14025,14098,15825,15846,
          15938,16104,16500,19205,19437)


def lookup(images):
    spans = {1312:0xbc,1315:0x98,15846:0x3b8,16104:0xa8,16500:0x180,
             3690:0xf8,1387:0x118,1116:0xf4,15938:0xc8}
    starts = recover(images,{i:(0,n) for i,n in spans.items()})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((15846,0x6c,16530),(15846,0x7c,16221),(15846,0xe0,16104),
                      (15846,0x150,10206),(15846,0x170,10206),(15846,0x29c,19110),
                      (15846,0x2ac,19269),(15846,0x2cc,13404),(15846,0x2e8,15948),
                      (15846,0x398,13390),(15846,0x448,16500),(15846,0x47c,3689),
                      (15846,0x494,14025),(15846,0x4e4,13480),(15846,0x52c,13734),
                      (15846,0x544,16692),(15846,0x630,16500),(15846,0x664,3689),
                      (15846,0x6b4,13480),(15846,0x6f0,16123),(15846,0x734,16123),
                      (15846,0x7e0,16500),(15846,0x818,16221),(15846,0x82c,16221),
                      (15846,0x844,16221),(15846,0x870,16080),(15846,0x95c,15880),
                      (15846,0x96c,16239),(16104,12,19205),(16104,32,19205),
                      (16500,0x60,10206),(16500,0xe4,10206),(16500,0x158,10206),
                      (13390,16,24318),(13390,32,19437),(3689,0x24,15825),
                      (3689,0x30,15938),(3689,0x50,3690),(3690,0x68,1387),
                      (3690,0xb8,1380),(3690,0xd4,1116),(1116,0x70,4497),
                      (1116,0xe8,1164),(15938,0x58,14098),(15938,0x80,14098),
                      (15938,0xb4,16499),(14098,0x14,13772),(1312,0xb0,1001),(1315,0x80,1349)))
        for key,i,p in (("hunters",15846,0x3bc),("world",15846,0x3c4),("system",15846,0x3c8),
                        ("manager",15846,0x3dc),("service",15846,0x998),("quest",15846,0x99c),
                        ("partners",15846,0x9a4),("records",15825,0x70),("pair",1312,0xbc),
                        ("vector",1387,0x138),("initial",1116,0xf4)):
            r[key] = load_word(im,r[i]+p)
        require(r["records"]==load_word(im,r[15938]+0xc8) and
                r["quest"]==load_word(im,r[14098]+0x5c),"Area sources")
    return starts


class Sight(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(system=SYS,quest=QUEST,manager=ROSTER,hunters=HUNTERS,records=DATA,
                     world=OUT,partners=CHILD,service=SERVICE)
        self.ident = QUEST+(0xad4c if region=="jpn" else 0xad50)
        self.data(r["vector"],12)
        self.uc.mem_write(r["vector"],f32(0,0,0))
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(HUNT+0xe30,u32(HUNT+0x1000))

    def clear(self):
        for p in (STATE,PEER,DATA,CHILD,PARAM,SPEC,OUT):
            self.put(p,bytes(0x8000))


def volume(m):
    m.clear()
    m.put(DATA,f32(1,4,1))
    m.put(PARAM+12,f32(6,4)+h16(32)+h16(15))
    def short(a):
        return abs((a+32768)%65536-32768)
    def direction(t,*args):
        horizontal = len(t.events)==1
        s0 = 3 if horizontal else -height
        s1 = 4 if horizontal else 5
        require((t.bits()==f32(s0) or (not s0 and t.bits()==f32(-0.0))) and t.bits(1)==f32(s1),
                "Direction input")
        return 0x210
    for strict,limit,height,yaw,pitch in product((0,1),(4.5,5,6),(-5,-4,0,6,7),
                                                (-33,-32,0,32,33,32768),(-16,-15,0,15,16)):
        m.put(PEER,f32(4,4+height,5))
        m.singles(limit)
        got = m.call(16500,OWNER,strict,PARAM,DATA,stack=(PEER,(0x210+pitch)&65535,(0x210+yaw)&65535),
                     stubs={m.r[10206]:direction})
        twice = limit>=5 and short(yaw)<=32
        inside = -4<=height<=6
        want = twice and ((inside and short(pitch)<=15) if strict else (inside or short(pitch)<=15))
        count = (limit>=5)+int(twice and inside==bool(strict))
        require(got==want and len(m.events)==count,"Range, wrapped bearing and height policy")


def transform(m):
    m.clear()
    m.put(OWNER+0x224,u32(DATA)+u32(PARAM))
    m.put(PARAM,[2,4,255])
    m.put(DATA+2*168+8,f32(*range(16)))
    m.put(DATA+4*168+8,f32(*range(10,26)))
    for n in (0,1,2,256,257,258):
        slot = n&255
        expected = DATA+(2 if not slot else 4)*168+8
        require(m.call(19205,OWNER,n)==(0 if slot==2 else expected),"Byte alias and 168-byte stride")
        m.put(OUT,bytes(64))
        m.call(16104,OWNER,n,OUT,allow=((OUT,64),))
        want = DATA+2*168+8 if slot==2 else expected
        require(m.get(OUT,64)==m.get(want,64) and m.trace.count(m.r[19205])==1+(slot==2),
                "Copy or fall back to slot zero")


def masks(m):
    m.clear()
    r = m.r
    m.put(STATE+0x14c,[3])
    m.put(DATA+0x18,u32(8))
    m.put(DATA+0x74c,u32(CHILD))
    m.put(CHILD+12,u32(SPEC))
    m.put(SPEC,[5,9,255,15,255])
    for area,key in product((2,3,4),(0,5,9,15,255,261)):
        require(m.call(14098,DATA,area,key)==1+(area==3 and key in (5,9)),"Area key list")
    for flags,mode,match,extra in product((0,1,0x10000001,0x80000000),range(8),
                                          (0,1),range(4)):
        m.put(STATE+0x1b4,u32(flags))
        m.put(STATE+0x1c8,[mode])
        m.put(STATE+0x5f5,[5 if match else 15])
        m.put(STATE+0x1f1,[extra==1,extra==2])
        m.put(STATE+0x1ee,[extra==3])
        first = 4 if not flags&1 else 0
        if mode in (1,2,5,6):
            first |= 65536
        if mode in (1,2,5):
            first |= 131072
        if mode==5:
            first |= 8
        require(m.call(15825,OWNER)==first,"Area and mode bits")
        choice = flags in (1,0x80000000)
        second = 4 if choice else 8
        if match and mode!=6:
            second |= 0x1800 if choice else 0x800
        for group in (0,11):
            m.put(STATE+0x1ca,[group])
            want = second|0x8000 if extra and not group else second
            require(m.call(15938,OWNER)==want and (r[14098] in m.trace)==(mode!=6),"Mask composition")
    for code in (0xef15,0xef16,0xef17,0x1ef16):
        m.put(m.ident,u32(code))
        require(m.call(14025,QUEST)==(code==0xef16),"Full quest code")
    m.put(HUNT+0xa29c,u32(PEER))
    for byte,hit in product((0,1,255),(0,1)):
        m.put(PEER+0x594,[byte])
        require(m.call(19437,HUNT)==bool(byte),"Second hunter predicate")
        require(m.call(13390,ROSTER,HUNT,stubs={r[24318]:const(hit)})==bool(hit or byte) and
                m.events[0][1:3]==(HUNT,256) and (r[19437] in m.trace)==(not hit),"Hunter short circuit")


def collision(m):
    m.clear()
    r = m.r
    for tag in (0,1,255):
        m.put(PARAM,bytes([0xab]*224))
        m.call(1387,PARAM,17,18,99,stack=(13,14,15,16,17,28,19,tag),allow=((PARAM,204),))
        require(m.get(PARAM+4,12)==u32(17)+u32(28)+u32(18) and m.get(PARAM+0x50,8)==u32(19)+u32(15)
                and m.get(PARAM+0xc0,12)==bytes([0,0,0,tag,0,0,0,1,1,1,0,1]),"Query defaults")
        m.put(PARAM+0xc8,[0])
        m.call(1380,PARAM,52,72,tag,allow=((PARAM+4,12),(PARAM+0xc8,1)))
        require(m.get(PARAM+4,12)==u32(52)+u32(tag)+u32(72) and m.get(PARAM+0xc8,1)[0]==1,
                "Query override argument order")
    m.put(PEER,f32(3,0,6,0))
    m.put(OUT,f32(9,8,-7,0))
    m.put(STATE+0x14c,[3])
    m.put(DATA+0x18,u32(8))
    for area,result in product((0,3,31,32,255),(0,1,23)):
        def submit(t,service,segment,job,other):
            info = t.word(job+0xd8)
            require(service==SERVICE and t.word(job)==SERVICE and
                    t.get(segment,32)==f32(3,0,6,0,9,8,-7,0) and
                    t.get(info+4,12)==u32(first)+u32((1<<area)&MASK)+u32(second)
                    and t.get(info+0xc8,2)==bytes([1,bool(final&4)]),"End-to-end segment request")
            return result
        stub = {r[1164]:submit}
        first,second,final = 2,24,4
        require(m.call(3689,SERVICE,OWNER,PEER,OUT,stack=(area,16),stubs=stub)==result,
                "Owner segment result")
        first,second,final = 7,11,0
        require(m.call(3690,SERVICE,PEER,OUT,area,stack=(first,second,final),stubs=stub)==result,
                "Direct segment result")
        require(m.call(1116,SERVICE,PEER,PARAM,stubs={r[1164]:const(result)})==result and
                m.events_of(1164)[0][:2]==(SERVICE,PEER),"World request return")


def filter_pair(m):
    m.clear()
    m.put(SERVICE+0x88,u32(DATA))
    m.put(DATA+8,u32(CHILD))
    m.put(OUT+0xd8,u32(PARAM))
    m.put(OUT+0x110,u32(2)+u32(7))
    m.put(OUT+0x128,u32(102))
    m.put(OUT+0xf8,u32(HUNT))
    m.put(PARAM+4,u32(4)+u32(32))
    m.put(PARAM+0x10,u32(OWNER))
    m.put(PARAM+0x44,u32(CHILD))
    r = m.r
    for active,owner,ignore,left,right,payload,swap in product((0,1),(0,OWNER,PEER),range(3),
                                                              (1,5),(1,33),(0,SPEC),(0,1)):
        m.put(CHILD+5,[active])
        m.put(CHILD+0x1c,u32(owner))
        m.put(CHILD+0x10,u32(left)+u32(right))
        m.put(CHILD+0x54,u32(payload))
        m.put(PARAM+0x40,u32(ignore))
        m.put(OUT+0xf4,[swap])
        m.put(OUT+0xe0,bytes([255]*12))
        common = active and owner!=OWNER and ignore!=1 and left==5 and right==33
        def cb(t,a,b,c,d):
            require((a,b,c,d)==(SPEC,HUNT if swap else STATE,PEER,t.word(r["pair"]+76)) and
                    [t.stack(i) for i in range(3)]==[t.word(r["pair"]+80),OUT,102],"Callback forwarding")
            return 33
        got = m.call(1312,PEER,STATE,CHILD,OUT,stubs={r[1001]:cb},allow=((OUT+0xe0,4),(OUT+0xe8,4)))
        on = bool(common and payload)
        require(got==33*on and m.word(OUT+0xe0)==(CHILD if on else MASK) and
                m.word(OUT+0xe8)==(0 if on else MASK),"Pointer route")
        def indexed(t,a,b,c,d):
            require((a,b,c,d)==(SERVICE,STATE,CHILD,7) and t.stack()==OUT and not t.stack(1),
                    "Indexed dispatch")
            return 22
        got = m.call(1315,SERVICE,STATE,OUT,stubs={r[1349]:indexed})
        require(got==22*common,"Indexed route")


def common(m):
    m.clear()
    r = m.r
    m.put(STATE+0x14c,[3])
    m.put(STATE+0x1c0,[26])
    m.put(STATE+0x797e,[9])
    m.put(STATE+0x28c,[2,3])
    m.put(STATE+0x198,f32(11,0,0))
    m.put(STATE+0x1a8,u32(30)+u32(24))
    m.put(HUNT+0x1010,f32(14,-50,4))
    m.put(HUNT+0x1033,[2])
    m.put(PEER+0xe28,u32(PEER+0x1000))
    m.put(PEER+0x3c78,u32(PEER+0x2000))
    m.put(PEER+0x1027,[3])
    m.put(PEER+0x1008,f32(14,-50,4))
    m.put(PARAM+0x14,u32(DATA))
    m.put(DATA+2*28,u32(MASK)+f32(3,5,6,4)+h16(25)+h16(10)+h16(12)+h16(7))
    m.put(SPEC+0x50,u32(DATA+0x500))
    m.put(DATA+0x500,h16(103))
    m.put(SYS+0x40,u32(4))
    m.put(HUNTERS+0xaa8,u32(0))
    def seed(t,owner,raw,variant,d):
        require((owner,raw,variant)==(ROSTER,26,9),"Timer source")
        return SPEC
    return {r[16530]:zero,r[16221]:const(PARAM),r[13480]:seed,r[19110]:zero,r[19269]:const(1),
            r[13404]:zero,r[15948]:const(1),r[13734]:zero,r[16692]:zero,r[10206]:const(24),
            r[3689]:zero,r[16239]:zero,r[15880]:zero}


def detect(m):
    r = m.r
    stubs = common(m)
    m.put(HUNTERS+0xaa8,u32(0x10004))
    def hunter(t,manager,i,*args):
        require(manager==HUNTERS and 0<=i<4,"Hunter count width")
        return HUNT if i==2 else 0
    def partner(t,manager,i,*args):
        require(manager==CHILD and 0<=i<2,"Companion count")
        return PEER if i==1 else 0
    stubs.update({r[19110]:hunter,r[13734]:partner})
    def segment(t,service,owner,a,b):
        require(service==SERVICE and owner==OWNER and t.get(a,16)==f32(11,50,0,0)
                and t.get(b,16)==f32(14,50,4,0) and (t.stack(),t.stack(1))==(3,16),"Segment offsets")
        return obstruction
    stubs[r[3689]] = segment
    for score,near,obstruction,override,multiplier in product((-1,0,3,4,15,20,21),(0,1),(0,1),(0,1),
                                                            (1,5,7)):
        m.put(STATE+0x28f,bytes([255,8,4,8]))
        m.put(STATE+0x35c,f32(0))
        m.put(STATE+0x368,f32(0))
        m.put(STATE+0x384,f32(score))
        m.put(STATE+0x390,f32(score))
        m.put(STATE+0x34e,[multiplier!=1,multiplier==7])
        m.put(OUT+0x2ec,f32(near)+bytes([3]))
        m.put(m.ident,u32(0xef16 if override else 3))
        m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,4),(STATE+0x35c,4),(STATE+0x368,4)))
        direct = 0<=score<3*multiplier
        ray = score>=3*multiplier and not near
        yes = direct or (ray and not obstruction) or (score>=0 and override)
        other = direct or (ray and not obstruction)
        expect = [4*yes,8+4*yes,4+2*other,8+2*other]
        require(m.get(STATE+0x28f,4)==bytes(expect) and m.get(STATE+0x35c,4)==f32(103*yes)
                and m.get(STATE+0x368,4)==f32(103*other) and len(m.events_of(19110))==4 and
                len(m.events_of(13734))==2 and len(m.events_of(3689))==2*ray and
                m.trace.count(r[16500])==2*ray,"Detection masks, timers and segment policy")


def exclusions(m):
    r = m.r
    stubs = common(m)
    m.put(HUNTERS+0xaa8,u32(1))
    stubs.update({r[19110]:const(HUNT),r[13734]:lambda t,a,b,*args:0 if b else PEER})
    m.put(STATE+0x37c,f32(4))
    m.put(STATE+0x38c,f32(4))
    for reason in range(23):
        m.put(STATE+0x1ca,[{1:11,2:12,3:14}.get(reason,13),2])
        m.put(STATE+0x5dc,f32(reason==4))
        m.put(STATE+0x5e4,f32(reason==5))
        m.put(STATE+0x28d,[2 if reason==6 else 3])
        m.put(STATE+0x1c2,[reason==7])
        m.put(STATE+0x1b4,u32({14:0x8000,15:0x2000000}.get(reason,0)))
        m.put(STATE+0x28f,[3,0,0,0])
        m.put(PEER+0x1027,[4 if reason==10 else 3])
        m.put(PEER+0x27cb,[reason==11])
        m.put(DATA+56+8,f32(4 if reason in (16,17) else 5))
        m.put(m.ident,u32(0xef16 if reason in (17,18) else 0))
        m.put(OUT+0x2ec,f32(reason in (20,21,22))+bytes([4 if reason==20 else 3]))
        m.put(STATE+0x298,u32(reason==22))
        stubs.update({r[16530]:const(int(reason==8)),r[15948]:const(int(reason!=9)),
                      r[13404]:const(int(reason in (12,18))),r[16692]:const(int(reason==13)),
                      r[13390]:const(1),r[19269]:const(int(reason!=19))})
        m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,4),(STATE+0x354,4),(STATE+0x364,4)))
        both = reason==0 or reason>8
        seen = both and reason not in (9,12,16,18,19,21)
        partner = both and reason not in (10,11,13,16,17,21,22)
        require(m.get(STATE+0x28f,4)==bytes([seen,seen,partner,partner]),"Eligibility gates")
    m.put(OUT+0x2ec,f32(0))
    m.put(DATA+0x500,h16(65533))
    m.put(STATE+0x1b4,u32(0x8000))
    m.put(DATA+56+8,f32(2))
    m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,4),(STATE+0x354,4),(STATE+0x364,4)))
    require(m.get(STATE+0x28f,1)[0]==1 and m.get(STATE+0x354,4)==f32(-3) and
            m.trace.count(r[16500])==1,
            "Hunter-only bypass leaves companion volume check")


def signal(m):
    r = m.r
    stubs = common(m)
    m.put(STATE+0x1d9,[1])
    m.put(STATE+0x420,u32(4))
    m.put(STATE+0x28d,[2])
    m.put(STATE+0x1b4,u32(8))
    m.put(STATE+0x1c8,[3])
    m.put(PARAM+0x58,u32(CHILD))
    m.put(CHILD+4,u32(DATA+0x800))
    m.put(DATA+0x800,struct.pack("<hhh",1000,2200,-200))
    for index,level,mode,style in product((0,7,8),(*range(5),255),(0,1,2,3),range(3)):
        m.put(OUT+0x22c,bytes(24*9))
        m.put(OUT+0x22c+index*24,f32(14,50,4,6)+bytes(4)+bytes([3,1]))
        m.put(STATE+0x5dc,f32(0)+bytes([0,level]))
        m.put(STATE+0x51c,[mode])
        m.put(STATE+0x530,[style])
        m.put(PARAM+0x58,u32(CHILD if mode else 0))
        m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,1),(STATE+0x5dc,6)))
        duration = 1800 if not mode else 2200 if style else -200 if mode>=2 else 1000
        expect = f32(max(300,duration-300*level))+bytes([1,min(3,(level+1)&255)])
        yes = index<8
        require(m.get(STATE+0x5dc,6)==(expect if yes else f32(0)+bytes([0,level])) and
                len(m.events_of(16239))==yes and [e[:3] for e in m.events_of(15880)]==[(OWNER,5,1)]*yes
                and m.trace.count(r[16500])==yes,"Strict record and cooldown choice")


def signal_gates(m):
    r = m.r
    stubs = common(m)
    m.put(STATE+0x1d9,[1])
    m.put(STATE+0x28d,[2])
    m.put(STATE+0x1c8,[4])
    m.put(OWNER+0x224,u32(PEER)+u32(PEER+0x1000))
    m.put(PEER+0x1000,[0,255,1])
    m.put(PEER+176,f32(1,0,0,0,0,1,0,0,0,0,1,0,11,50,0,1))
    m.put(DATA+56,u32(2))
    def angle(t,*args):
        return 24 if len(t.events_of(10206))%2 else 30
    stubs[r[10206]] = angle
    for cause in range(11):
        m.put(STATE+0x5dc,f32(0)+bytes(2))
        m.put(STATE+0x1d9,[cause!=1])
        m.put(STATE+0x28d,[0 if cause==2 else 2])
        m.put(STATE+0x420,u32(8 if cause==3 else 4 if cause==4 else 12))
        m.put(STATE+0x1c8,[3 if cause==10 else 4])
        if cause==10:
            m.put(STATE+0x420,u32(4))
        m.put(OUT+0x2ec,f32(cause==5)+bytes([3]))
        m.put(OUT+0x22c,f32(14,57 if cause==6 else 50,4,4 if cause==7 else 5)+bytes(4)+
              bytes([4 if cause==8 else 3,2 if cause==9 else 1]))
        m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,1),(STATE+0x5dc,6)))
        require(r[16104] in m.trace and m.get(STATE+0x5e0,1)[0]==(cause in (0,10)),
                "Joint origin, mode prerequisites and strict check")

    m.put(STATE+0x420,u32(12))
    m.put(STATE+0x1c8,[4])
    for slot,area in product(range(11),(3,4)):
        m.put(OUT+0x2ec,bytes(88))
        m.put(OUT+0x2ec+slot*8,f32(1)+bytes([area]))
        m.put(STATE+0x5dc,bytes(6))
        m.call(15846,OWNER,stubs=stubs,allow=((STATE+0x28f,1),(STATE+0x5dc,6)))
        require(m.get(STATE+0x5e0,1)[0]==(slot==10 or area!=3),"Local activity pairs")


def survey(images):
    return measure(images,lookup,STARTS,Sight,
                   (volume,transform,masks,collision,filter_pair,detect,exclusions,signal,signal_gates))
