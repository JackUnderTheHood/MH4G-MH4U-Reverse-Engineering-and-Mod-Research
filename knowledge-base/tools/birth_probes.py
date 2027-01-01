"""Check monster activation, material references, placement and parameter-dependent state."""
from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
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
SERVICE = ARENA+0xf0000
STARTS = (473,1472,1525,12433,13485,13509,13540,13969,14018,15863,15896,15926,15980,15994,
          16135,16148,16242,16262,16278,16304,16305,16354,16375,16388,16404,16431,16461,16463,
          16479,19207,19217,19218,24663)

# Offset of each call in Japan and the two overseas builds. Labels refer to the Japanese inventory.
SCHEDULE = (
    (0x34,0x34,13480),(0x50,0x50,1525),(0x70,0x70,13485),(0x7c,0x7c,16182),
    (0x198,0x198,16242),(0x1d0,0x1d0,16221),(0x220,0x220,15981),(0x248,0x248,15896),
    (0x268,0x268,15864),(0x3f4,0x3f4,15799),(0x408,0x408,16226),(0x448,0x448,13509),
    (0x4b8,0x4b8,16328),(0x584,0x584,15799),(0x5d8,0x5d8,15799),(0x5ec,0x5ec,15863),
    (0x750,0x750,4497),(0x77c,0x77c,16295),(0x7d0,0x7d0,16316),(0x7e4,0x7e4,16221),
    (0x844,0x844,3637),(0x850,0x850,4486),(0x89c,0x89c,16120),(0xa18,0xa18,16262),
    (0xa24,0xa24,16135),(0xa30,0xa30,16431),(0xa3c,0xa3c,16304),(0xad8,0xad8,15980),
    (0xae4,0xae4,16461),(0xbac,0xbac,24663),(0xd78,0xd78,13404),(0xe48,0xe48,13745),
    (0xf38,0xf34,16375),(0x1130,0x112c,16221),(0x11a0,0x119c,16221),(0x11b4,0x11b0,16221),
    (0x11fc,0x11f8,16221),(0x1210,0x120c,16221),(0x1254,0x1250,16221),(0x12d4,0x12d0,16221),
    (0x12e8,0x12e4,16221),(0x1338,0x1334,15994),(0x1380,0x137c,16221),(0x1394,0x1390,16221),
    (0x1420,0x141c,16221),(0x1434,0x1430,16221),(0x14c8,0x14c4,16221),(0x14dc,0x14d8,16221),
    (0x1570,0x156c,16324),(0x1688,0x1684,21203),(0x173c,0x1738,22069),(0x175c,0x1758,13480),
    (0x17b8,0x17b4,12557),(0x17d8,0x17d4,3677),(0x17f8,0x17f4,3677),(0x1818,0x1814,3677),
    (0x1834,0x1830,16148),(0x196c,0x1968,16305),(0x19ac,0x19a8,13480),(0x19d0,0x19cc,16439),
    (0x1a24,0x1a20,13836),(0x1a4c,0x1a48,13969),(0x1b80,0x1b7c,16509),(0x1b8c,0x1b88,22075),
    (0x1ba4,0x1ba0,14018),(0x1c44,0x1c40,13480),(0x1d80,0x1d78,15964),(0x201c,0x2018,1380),
    (0x203c,0x2038,1388),(0x20b0,0x20ac,5408),(0x20d8,0x20d4,21415),(0x2114,0x2110,5408),
    (0x2140,0x213c,21417),(0x2160,0x215c,21020),(0x216c,0x2168,19218),(0x218c,0x2188,19217),
    (0x21c0,0x21bc,16417),(0x2228,0x2224,16314),
)


def lookup(images):
    starts = recover(images,{15926:(0,0x22c),13485:(0,0xd0),
                             16388:(0,0x144),16463:(0,0x1dc),16135:(0,0x130),
                             16304:(0,0x190),16262:(0,0x11c)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,[(15926,j if reg=="jpn" else w,i) for j,w,i in SCHEDULE])
        targets(im,r,((1525,0x3c,12433),(1525,0x84,12433),(12433,0x18,473),
                      (13509,0x1c,13834),(14018,0x1c,13578),(14018,0x64,13853),
                      (15896,0x50,16354),(15896,0x6c,19249),(15896,0x7c,19207),(15896,0x90,19207),
                      (16354,0x40,16221),(15863,0x14,16499),(15863,0xa4,3637),(15863,0x1bc,16021),
                      (16148,0x14,16221),(16305,8,16221),(16431,0xe4,13480),
                      (16375,0x10,1472),(16375,0x24,13540),(15994,8,15936),
                      (16262,0x40,16479),(16262,0x7c,16404),(16262,0xa4,16278),
                      (16262,0x108,16576),(16479,0x1c,13480),(16278,0x1c,13480),(16404,0x1c,13480),
                      (16388,0x44,13480),(16463,0x28,13480)))
        require(tail(im,r[16135]+0x130)==r[16388]+28 and tail(im,r[16304]+0x190)==r[16463]
                and r[19217]+8==r[19218],"Continuation identity")
        r["release"] = tail(im,r[12433]+0x54)
        for name,i,p in (("manager",15926,0x3d8),("system",15926,0x3e8),("quest",13509,0x40),
                         ("limit",12433,0x70),("release_queue",12433,0x74),("rules",13485,0xd0),
                         ("guard",16375,0x44),("vector",16135,0x13c)):
            r[name] = load_word(im,r[i]+p)
        for name,p in (("v1",0xa60),("origin",0x1158),("quest2",0x1168),
                       ("coeff",0x18a8),("link",0x18c8),("v2",0x18cc),("manager2",0x18d4),
                       ("field",0x18d8),("world",0x18dc),("taildata",0x1e2c),("cache",0x224c),
                       ("active",0x2250)):
            r[name] = load_word(im,r[15926]+p-(4 if reg!="jpn" and p>=0x1158 else 0))
        require(r["manager"]==r["manager2"]==load_word(im,r[14018]+0x78)==load_word(im,r[16375]+0x48)
                and r["quest"]==r["quest2"] and r["origin"]==r["vector"] and
                r["system"]==load_word(im,r[1472]+0x18),"Global sources")
    return starts


class Birth(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(system=SYS,quest=QUEST,manager=ROSTER,coeff=DATA,link=SERVICE,guard=OUT,
                     limit=100,release_queue=SERVICE,field=SERVICE,world=SERVICE,cache=SERVICE,active=SERVICE)
        self.area = 0xad2a if region=="jpn" else 0xad2c
        for name in ("vector","v1","v2","taildata"):
            self.data(r[name],64)
            self.uc.mem_write(r[name],bytes(64))
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(VT+0xd8,u32(r[13834]))
        self.put(VT+0x9c,u32(r[16499]))
        self.put(VT+0x40,u32(r[13969]))
        self.put(VT+0x18,u32(r[14018]))
        self.put(VT+0xb8,u32(r[13834]))
        self.put(VT+4,u32(r[19207]))
        self.definition = {r[13480]:const(SPEC),r[16221]:const(PARAM)}

    def clear(self):
        for p,n in ((STATE,0x8000),(PEER,0x10000),(DATA,0x8000),(PARAM,0x1000),(SPEC,0x1000),
                    (ROSTER,0x1800),(CHILD,0x3000),(OUT,0x1000),(SYS,0x2000)):
            self.put(p,bytes(n))


def activate(m,mode,percent,placed,seed,quest_code=11023,enabled=1):
    m.clear()
    r = m.r
    m.put(SYS+0xc8c,u32(13))
    m.put(SYS+0x2f,[1])
    m.put(STATE+0x142,[2])
    m.put(STATE+0x1c0,[2])
    m.put(STATE+0x797e,[9])
    m.put(STATE+0x1b4,u32(enabled))
    m.put(SPEC+0xb4,u32(CHILD))
    m.put(STATE+0x3ec,u32(1200)+f32(0.75))
    m.put(STATE+0x1da,[255])
    m.put(STATE+0x14c,[2])
    m.put(STATE+0x28f,bytes([255]*4))
    m.put(STATE+0x298,bytes([15]*24))
    m.put(STATE+0x330,bytes([255]*24))
    m.put(STATE+0x354,f32(*([41]*6)))
    m.put(STATE+0x37c,f32(*([11]*6)))
    m.put(SPEC+4,u32(0x7812))
    m.put(SPEC+100,u32(0x8675))
    draw_mode = {0:"absent",24:"empty",25:"zero",75:"overflow"}.get(percent,"normal")
    m.put(PARAM+0x30,u32(CHILD if draw_mode!="absent" else 0))
    m.put(CHILD+4,u32(DATA+0x800))
    m.put(DATA+0x800,u32(PEER))
    weights = {"empty":(-1,2),"zero":(0,0),"overflow":(32767,1)}.get(draw_mode,(1,2))
    m.put(PEER,struct.pack("<hhhhh",weights[0],123,weights[1],321,-1))
    m.put(STATE+0x1c4,h16(42))
    m.put(STATE+0x624,f32(-1))
    m.put(QUEST+m.area,bytes([percent,0])+h16(2)+bytes([1,7,0])+bytes(range(11,19)))
    m.put(ROSTER+0x18,u32(OWNER))
    stubs = m.stubs_for(*(set(i for j,w,i in SCHEDULE)-{13969,14018,19217,19218,16242}),13853,16499)
    stubs[r[3637]] = const(seed)
    stubs.pop(r[4486],None)
    m.put(QUEST+(0xad4c if m.region=='jpn' else 0xad50),u32(quest_code))
    stubs.pop(r[13836])
    special = bool(enabled and quest_code in (11023,11024,11038))
    def placement(t,manager,key,p,d):
        require((manager,key)==(ROSTER,42),"Activation placement key")
        if placed:
            t.put(p,bytes([5,4])+bytes(6)+f32(8,12,-27)+u32(12)+u32(13)+u32(14))
        return placed
    stubs[r[13509]] = placement
    stubs.update(m.definition)
    m.put(STATE+0x7e52,[5,13])
    def pair(t,a,p,q,*args):
        require(a==OWNER and t.get(p,1)==t.get(q,1)==bytes(1),"Pair output slots")
        t.put(p,[6])
        t.put(q,[32])
    stubs[r[13834]] = pair
    m.call(15926,OWNER,mode,stubs=stubs,allow=((OWNER,65536),(STATE,32768),(QUEST+m.area,1)))
    q = 100 if percent<25 or not special else percent
    ratio = min(q,100)/100 if mode==1 else q/100
    value = int(1200*ratio)
    expect = (6,32,1) if mode in (1,5) else {4:(5,13,4),6:(14,1,1)}.get(mode,(0,0,1))
    require(m.events_of(15799)==[(OWNER,*expect)] and bool(m.events_of(16226))==(mode==1) and
            bool(m.events_of(13485))==(mode!=1) and m.events_of(15863)[0]==(OWNER,15,255,1) and
            len(m.events_of(15864))==2 and m.events_of(13853)==[(QUEST,2,1,0),(QUEST,2,2,0)]*special,
            "Activation actions and seven-bit update")
    gauge = (321 if seed%3 else 123) if draw_mode=="normal" else 1000
    require(m.get(STATE+0x14b,2)==bytes([13,4 if placed and mode in (1,5) else 2]) and
            m.get(STATE+0x28f,4)==bytes(4) and m.get(STATE+0x298,24)==bytes(24) and
            m.get(STATE+0x330,24)==m.get(STATE+0x354,24)==bytes(24)
            and m.get(STATE+0x37c,24)==f32(*([-1]*6)) and m.word(STATE+0x1b8)==0x7812 and
            m.word(STATE+0x214)==0x8675 and m.get(STATE+0x51e,4)==h16(1000)+h16(gauge),
            "Activation arrays and weighted initial gauge")
    require(m.get(QUEST+m.area,1)[0]==(q if special else percent) and m.get(STATE+0x3e8,16)==u32(value)+u32(1200)+f32(ratio)+u32(value)
            and m.get(STATE+0x42c,2)==h16(2*special) and m.get(STATE+0x7987,1)[0]==7*special and
            [m.get(STATE+0x42e+6*i,1)[0] for i in range(8)]==(list(range(11,19)) if special else [0]*8),"Initial HP and slot data")
    if placed and mode in (1,5):
        require(m.get(STATE+0x198,28)==f32(8,12,-27,0)+u32(12)+u32(13)+u32(14)
                and m.get(STATE+0x624,4)==f32(12),"Recovered position and orientation")
    require(m.trace.count(r[19217])==2 and m.trace.count(r[19218])==3 and
            m.trace.count(r[14018])==special and m.trace.count(r[13969])==special and
            m.get(STATE+0x797d,1)[0]==1 and m.events[-1][:2]==(r[16314],OWNER),"Terminal markers")


def activation(m):
    for mode,p,placed in product(range(7),(0,24,25,75,100,150),(0,1)):
        activate(m,mode,p,placed,mode+p+placed)
    for code,enabled in product((11022,11023,11024,11025,11037,11038,11039,0x10000+11023),(0,1)):
        activate(m,2,75,0,1,code,enabled)


def special(m):
    m.clear()
    r = m.r
    m.put(ROSTER+0x18,u32(OWNER))
    m.put(STATE+0x1c0,[253])
    for data in (QUEST,DATA):
        require(m.call(13969,data)==data+m.area,"Regional setup base")
        for x,y in product((0,1,2,31,128,255),(0,1,2,7,127,128,255)):
            m.put(data+m.area+4,[x,y])
            def check(t,q,raw,bit,opt):
                require(q==data and raw==253 and opt==t.stack()==0,"Visited slot arguments")
            m.call(14018,data,stubs={r[13853]:check})
            require([e[2] for e in m.events_of(13853)]==[i for i in range(7) if ((y&~x)>>i)&1],
                    "Set difference on seven slots")
    for key,available in product((0,42,65535,0x1ffff),(0,1)):
        m.put(OUT,bytes([255]*40))
        m.put(DATA+8,u32(CHILD))
        m.put(CHILD+8,bytes(range(32)))
        got = m.call(13509,ROSTER,key,OUT,stubs={r[13834]:const(DATA*available)},allow=((OUT,32),))
        ok = key!=65535 and available
        require(got==ok and (not m.events)==(key==65535) and
                m.get(OUT,40)==(bytes(range(32)) if ok else bytes([255]*32))+bytes([255]*8),
                "Placement result width and exact sentinel")


def flags(m):
    r = m.r
    for code,old in product((*range(8),MASK),(0,0x34563412,MASK)):
        for i in (19217,19218):
            m.put(DATA+8,u32(old))
            m.call(i,DATA,code,allow=((DATA+8,4),))
            tag = 1 if i==19217 else code
            want = old&~0x30c | (12 if tag==1 else 4 if tag==3 else 8 if tag<6 else 0)
            require(m.word(DATA+8)==want and r[19218] in m.trace,"Auxiliary flag mapping")
    for byte in (0,1,5,255):
        m.put(STATE+0x7e81,[9])
        m.call(16388,OWNER,byte,allow=((STATE+0x7e81,1),))
        require(m.get(STATE+0x7e81,1)[0]==9|byte,"Short request setter")
    for i,base,j,n in ((24663,DATA,0,12),(15980,STATE,0x78e4,1),(16461,STATE,0x7910,2),
                       (19207,OWNER,0x3b8,4)):
        for val in (0,17,255):
            addr = base+j
            m.put(addr-1,bytes([255]*(n+2)))
            m.singles(val)
            m.call(i,DATA if i==24663 else OWNER,allow=((addr,n),))
            require(m.get(addr-1,n+2)==bytes([255])+(f32(val) if i==19207 else bytes(n))+bytes([255]),
                    "Clear or scalar write extent")


def room(m):
    m.clear()
    for present,actual,flag in product(range(2),(0,1,7),(0,1,255)):
        m.put(ROSTER+0x137c,u32(PEER*present))
        m.put(PEER+4,u32(DATA))
        m.put(DATA,[actual])
        m.put(STATE+0x14c,[1])
        m.put(SYS+0xcbf,[flag])
        require(m.call(1472,OUT)==bool(flag) and m.call(13540,ROSTER)==actual*present and
                m.call(16375,OWNER)==bool(present and flag and actual==1),"Roster room comparison")
    for key,active,owner,species,specific in product((0,64,65),(0,1),(0,1),(1,3),(0,1,2)):
        m.put(DATA+1,[key])
        m.put(STATE+0x140,[active])
        m.put(STATE+0x1b4,u32(owner))
        m.put(STATE+0x1c0,[species])
        m.put(STATE+0x797e,[9])
        m.put(STATE+0x1bc,f32(2.5))
        if key<65:
            m.bind(m.r["rules"]+key*4,CHILD)
        m.put(CHILD+4,u32(PARAM))
        m.put(PARAM,bytes([2])+bytes(11)+bytes([3,specific,specific+7])+bytes(10))
        m.call(13485,ROSTER,OWNER,allow=((STATE+0x1bc,4),))
        yes = key<65 and active and owner and species==3 and specific!=1
        require(m.get(STATE+0x1bc,4)==f32(1 if yes else 2.5),"Twelve-byte room rule")


def release(m):
    r = m.r
    for old,expected in product((0,1,2,9,MASK),(0,1,9,MASK)):
        m.put(DATA,u32(old))
        got = m.call(473,DATA,expected,17,allow=((DATA,4),))
        require(got==old and m.word(DATA)==(17 if expected==old else old),"Compare and exchange")
    for count,order in product((1,2,3),(99,100,101,MASK)):
        m.put(DATA,u32(VT)+u32(order)+u32(count))
        hooks = {r["release"]:zero,r[19207]:zero}
        m.call(12433,DATA,stubs=hooks,allow=((DATA+8,4),))
        want = [] if count!=1 else [(r["release"],SERVICE)] if 100<=order<0x80000000 else [(r[19207],DATA)]
        require(m.word(DATA+8)==count-1 and [v[:2] for v in m.events]==want,"Final release route")
        if want and want[0][0]==r["release"]:
            require(m.events[0][2]==DATA,"Queue payload")
    for n,available in product((0,1,3),(0,1)):
        m.put(OWNER+0xf0,u32(PEER*available)+u32(PARAM)+u32(n))
        m.put(PEER,u32(VT))
        m.put(CHILD,u32(VT))
        old = [DATA,0,DATA+16]
        for p in (DATA,DATA+16,DATA+32):
            m.put(p,u32(VT)+u32(0)+u32(7))
        m.put(PARAM,b"".join(u32(v) for v in old))
        m.put(OWNER+0x18c,u32(DATA+32)+u32(0)+u32(DATA+32))
        def source(t,owner,slot,*args):
            require(owner==PEER and slot<n,"Material source")
            return CHILD
        m.call(1525,OWNER,stubs={r[13969]:source,r[14018]:const(SPEC)},
               allow=((PARAM,12),(OWNER+0x18c,12),(DATA+8,4),(DATA+24,4),(DATA+40,4)))
        changed = n if available else 0
        require([m.word(PARAM+4*i) for i in range(3)]==[SPEC]*changed+old[changed:] and
                m.word(DATA+8)==7-(changed>0) and m.word(DATA+24)==7-(changed==3)
                and m.word(DATA+40)==7-2*(changed>0) and
                [e[1] for e in m.events_of(13969)]==list(range(changed)),"Reference replacement")


def motion(m):
    m.clear()
    r = m.r
    m.put(STATE+0x404,f32(2,4,3))
    m.put(CHILD,f32(1.25))
    for factor,group,p,negative,skip in product((1,2),(9,10,11,12,13),(0,1),(0,1),(0,1)):
        m.put(STATE+0x79af,[factor])
        m.put(STATE+0x1ca,[group])
        m.put(STATE+0x1b4,u32(4*skip))
        m.put(PARAM+0x2c,u32(CHILD*p))
        m.put(STATE+0x394,f32(1,2,3))
        m.put(STATE+0x410,f32(10))
        m.put(OWNER+0x3b8,f32(4))
        result = 7.5 if factor==2 and group in (9,12) and p else 6
        m.call(16354,OWNER,stubs=m.definition)
        require(m.bits()==f32(result),"Multiplier exclusions")
        def request(t,a,b,c,d):
            require((a,b,c)==(OWNER,7,8+2*negative) and
                    (t.bits(),t.bits(1),t.bits(2))==(f32(5),f32(2),f32(result)),"Motion operands")
        m.singles(-5 if negative else 5,2)
        m.call(15896,OWNER,7,8,stubs={**m.definition,r[19249]:request},
               allow=((STATE+0x394,12),(STATE+0x410,4),(OWNER+0x3b8,4)))
        require(len(m.events_of(19249))==1-skip and m.trace.count(r[19207])==2*(1-skip) and
                m.get(STATE+0x394,12)==(f32(1,2,3) if skip else bytes(12)) and
                m.get(STATE+0x410,4)==f32(10 if skip else 1) and m.get(OWNER+0x3b8,4)==f32(4*skip),
                "Motion guard and clear")


def tune(m):
    m.clear()
    r = m.r
    for tag in (0,1,255):
        m.put(STATE+0x528,bytes([255]*16))
        m.call(16242,OWNER,tag,allow=((STATE+0x528,16),))
        require(m.get(STATE+0x528,16)==bytes(2)+bytes([255]*2)+bytes(5)+bytes([255])+
                (bytes([255]*6) if tag else bytes(6)),"Partial or full reset")
    for ptr in (0,DATA):
        m.put(SPEC+0xb4,u32(CHILD))
        m.put(CHILD+0x54,u32(ptr))
        m.put(DATA,h16(0x8492))
        m.put(STATE+0x7aae,bytes([128]*12))
        m.call(15994,OWNER,stubs={r[15936]:const(SPEC)},allow=((STATE+0x7aae,12),))
        require(m.get(STATE+0x7aae,6)==bytes([0,128])+h16(0x8492 if ptr else 65535)+bytes(2) and
                not m.get(STATE+0x7ab9,1)[0],"Optional signed halfword")
    for ptr,index in product((0,DATA),(0,1,2)):
        m.put(PARAM+0x68,u32(ptr))
        m.put(DATA,bytes(range(1,109)))
        m.put(STATE+0x78be,bytes([255]*38))
        m.call(16148,OWNER,index,stubs=m.definition,allow=((STATE+0x78be,38),))
        row = m.get(DATA+index*36,36) if ptr else bytes(36)
        require(m.get(STATE+0x78be,38)==row[:1]+bytes([255])+row[4:8]+bytes([255]*4)+
                row[8:20]+bytes(4)+row[20:32],"Indexed tuning with gaps")
    for ptr in (0,DATA):
        m.put(PARAM+0x74,u32(ptr))
        m.put(STATE+0x7ebc,bytes([128]*48))
        m.call(16305,OWNER,stubs=m.definition,allow=((STATE+0x7ebc,48),))
        row = m.get(DATA,36) if ptr else u32(0)+f32(0,-50,0)+u32(255)+f32(0,170,0,1000)
        require(m.get(STATE+0x7ebc,2)==row[:2] and m.get(STATE+0x7ec0,16)==row[4:16]+bytes(4)
                and m.get(STATE+0x7ed0,2)==row[16:18] and m.get(STATE+0x7ed8,20)==
                row[20:32]+bytes(4)+row[32:36],"Parameter pair and fallbacks")
    for ptr in (0,DATA):
        m.put(SPEC+0x94,u32(ptr))
        m.put(DATA,u32(0x123)+f32(11,45))
        m.put(STATE+0x77b5,bytes([17]*51))
        m.call(16431,OWNER,stubs=m.definition,allow=((STATE+0x77b5,51),))
        require(m.get(STATE+0x77b5,51)==
                (bytes([1,0,35])+f32(11,45)+bytes(40) if ptr else bytes(51)),"One attachment descriptor")
    for k in (2,11,253):
        m.put(SPEC+0x90,u32(DATA))
        m.put(DATA,u32(k)+f32(*range(12))+u32(k+1)+f32(12,13))
        m.put(STATE+0x7738,bytes([255]*108))
        m.call(16135,OWNER,stubs=m.definition,allow=((STATE+0x7738,108),))
        require(r[16388]+28 in m.trace and r[16388] not in m.trace and
                m.get(STATE+0x7738,2)==bytes([1,0]) and m.get(STATE+0x7740,16)==f32(0,1,0,0)
                and m.get(STATE+0x7750,1)[0]==k and
                m.get(STATE+0x7758,64)==b"".join(f32(i,i+1,i+2,0) for i in range(0,12,3))
                and m.get(STATE+0x7798,12)==u32(k+1)+f32(12,13),"Four vectors and tail")


def parts(m):
    m.clear()
    r = m.r
    for key,offset in ((16479,0x84),(16404,0x94),(16278,0x98)):
        for value in (0,DATA,CHILD):
            m.put(SPEC+offset,u32(value))
            require(m.call(key,OWNER,stubs=m.definition)==value,"Part source offset")
        m.put(SPEC+offset,u32(0))
    m.put(OWNER+0x220,u32(4)+u32(PEER))
    for enable,route in product((0,1,2),range(8)):
        m.put(SPEC+0x84,u32(DATA if route&1 else 0))
        m.put(SPEC+0x94,u32(PARAM if route&2 else 0))
        m.put(SPEC+0x98,u32(CHILD if route&4 else 0))
        m.put(DATA,u32(18)+bytes([enable])+bytes(19)+u32(MASK))
        m.put(PARAM,u32(19))
        m.put(CHILD,u32(OUT))
        m.put(OUT,u32(299)+bytes(40)+u32(455)+bytes(40)+u32(99)+bytes(40)+u32(20)+bytes(40)+u32(MASK))
        for i in range(4):
            m.put(PEER+168*i+0x94,u32(((18+i)<<24)|11))
            m.put(PEER+168*i+0x88,u32(0))
        m.call(16262,OWNER,stubs=m.definition,allow=((OWNER+0x8d80,4),(PEER,4*168)))
        require(m.word(OWNER+0x8d80)==OWNER and
                [m.word(PEER+168*i+0x88) for i in range(4)]==
                [(OWNER+0x8d30)*int(bool(ok)) for ok in (route&1 and enable==1,route&2,route&4,0)],
                "Three independent attachment matches")


def rows(m):
    m.clear()
    r = m.r
    m.put(SPEC+0x98,u32(CHILD))
    m.put(CHILD,u32(DATA)+u32(17)+f32(7,8,9))
    for count,i in product(range(5),(16304,16463)):
        m.put(DATA,bytes(range(1,221)))
        m.put(DATA+44*count,u32(MASK))
        m.put(STATE+0x77e8,bytes([0xaa]*200))
        m.call(i,OWNER,stubs=m.definition,allow=((STATE+0x77e8,200),))
        require(r[16463] in m.trace and m.get(STATE+0x78a0,1)[0]==17 and
                m.get(STATE+0x78a4,12)==f32(7,8,9),"Row series header")
        for n in range(3):
            p = STATE+0x77ec+60*n
            row = m.get(DATA+44*n,44)
            require(m.get(p,1)[0]==(n<count) and m.get(p+26,2)==bytes([170,170]),"Slot activity and gap")
            if n<count:
                require(m.get(p+16,10)==row[:10] and m.get(p+28,32)==row[12:44],"Slot expansion")
            else:
                expect = bytes(10) if i==16304 else bytes([170]*10)
                require(m.get(p+16,10)==expect,"Difference between reset and refresh")


def secondary(m):
    m.clear()
    r = m.r
    m.put(SYS+0x2f,[254])
    m.put(STATE+0x1b4,u32(8))
    for mode,gate,reject,old in product(range(6),(0,1,2),(0,1),(0,1)):
        m.put(STATE+0x147,[2]*4)
        m.put(STATE+0x1d9,[gate])
        m.put(STATE+0x1ca,[11 if reject else 0,5])
        m.put(STATE+0x1de,bytes([3,4,5,6,old,8]))
        m.put(STATE+0x1e6,h16(55))
        m.put(STATE+0x799a,bytes(4))
        def revise(t,a,b,c,d):
            require(a==OWNER,"Secondary virtual owner")
            if t.get(b,1)[0]==15:
                t.put(b,[3])
                t.put(c,[9])
        stubs = {r[3637]:const(123),r[13834]:revise,r[16021]:zero}
        m.call(15863,OWNER,15,255,mode,stubs=stubs,allow=((STATE+0x147,4),(STATE+0x1de,10),(STATE+0x799a,4)))
        if reject and mode!=1:
            require(not m.writes,"Excluded secondary action")
            continue
        if mode in (0,5) and not gate:
            require(m.writes==[(STATE+0x1e3,1)],"Secondary mode gate")
            continue
        virtual = mode==1 or (gate==1 and mode!=3)
        pair = bytes([3,9]) if virtual else bytes([15,255])
        seed = 55 if mode in (3,4) else 123
        require(m.get(STATE+0x1de,6)==pair+bytes([5,6] if old else [3,4])+bytes([mode==2,0])
                and m.get(STATE+0x147,4)==bytes(4) and m.get(STATE+0x1e6,2)==h16(seed) and
                m.get(STATE+0x799a,4)==(pair+h16(seed) if mode in (0,5) else bytes(4)) and
                len(m.events_of(13834))==2*virtual and m.events_of(16021)==[(OWNER,*pair,MASK-1)],
                "Secondary action and signed event byte")


def survey(images):
    return measure(images,lookup,STARTS,Birth,(activation,special,flags,room,release,motion,tune,parts,rows,secondary))
