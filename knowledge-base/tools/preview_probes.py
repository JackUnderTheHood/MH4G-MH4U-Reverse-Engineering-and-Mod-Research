"""Probe preview camera selection, mask handling, fade requests and perspective construction."""
import math
from itertools import product
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, BASE, u32, h16

OWNER = ARENA+0x120000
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
SERVICE = BASE+0x54

STARTS = (2752,2754,2756,3363,3754,10674,14089,17181,17381,17563,17675,19168,19966,21328,21342,21368,22223,24705,25916)


def lookup(images):
    starts = recover(images,{3363:(0,0xc0),17381:(0,0xfc),17675:(0,0xe4),19966:(0,0xf4),
                            21328:(0,0xd0)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((3363,0x5c,21342),(3363,0xb4,21342),(21342,0x108,2752),(21342,0x88,2754),
                      (2754,4,3754),(3754,4,19168),(19168,4,12263),(19168,0x3c,14089),(21342,0x7c,2756),(2756,0x10,173),(21342,0xb0,12557),
                      (17381,0x3c,4497),(17381,0x84,10674),(17381,0xa4,10973),
                      (17381,0xb4,4672),(17381,0xcc,21368),(21368,0x14,17563),(21368,0xcc,22223),
                      (17675,0x28,17181),(17675,0xac,17181),(19966,0x24,24705),(19966,0x38,24705),
                      (21328,0x6c,25916),(21328,0x98,25916)))
        targets(im,r,tuple((10674,off,i) for off,i in ((0x28,3253),(0x3c,3253),(0x40,3233),
                                                        (0x4c,3392),(0x50,3326),(0x5c,10685))))
        for k,i,off in (("local",17563,12),("slot",21368,0x17c),("manager",3363,0xc0),
                        ("bar",3363,0xc8),("timing",17675,0xe4),("controls",17181,0x34),
                        ("init",19966,0xfc),("queue",21342,0x118),("audio",17381,0x108),
                        ("pool",17381,0x110),("fade",2754,0x34),("cause",19168,0x4c),("mutex",14089,0x88),
                        ("alloc",2756,0x34),("base",3754,0x48),("color",3754,0x4c)):
            r[k] = load_word(im,r[i]+off)
        require(r["manager"]==load_word(im,r[17381]+0x10c) and
                r["local"]==load_word(im,r[17381]+0x100),"Shared preview state")
        require(load_word(im,r[173]+0x18)==r["pool"],"Preview allocator")
        r["lens"] = r[2756]+0x38
    return starts


BOX = OWNER+0xe8b8
LATCH = OWNER+0x97d6
CAM = STATE+0x1380
ACTOR = PEER+0xa358
FADE = SYS+0x400
CLEAR = 0x4d3c2b19
COLOR = 0x90807060


class Preview(Fixture):
    def __init__(self,im,region,r):
        super().__init__(im,region,r)
        self.data(r["local"],0x240)
        self.data(r["pool"],28)
        self.data(r["init"],64)
        self.bind(r["local"]+0x23c,PEER)
        self.bind(r["pool"]+24,CHILD)
        self.globals(manager=STATE,timing=HUNT,controls=SPEC,bar=PARAM,audio=VT,queue=HUNTERS)
        self.data(r["alloc"],32)
        self.bind(r["alloc"]+24,6<<23)
        self.bind(r["alloc"]+28,111)
        self.globals(mutex=0,cause=SYS)
        self.put(ROSTER+36,u32(SERVICE))
        self.put(SYS+32,u32(OUT))
        self.put(PEER+0xe30,u32(DATA))
        self.put(CHILD,u32(ROSTER))
        self.put(ROSTER+32,u32(SERVICE))
        self.put(DATA,COLOR.to_bytes(4,"little")+u32(CLEAR))
        self.put(STATE+0xe0c,u32(QUEST))
        self.put(QUEST+0x3c,f32(70,11,12,13))
        self.put(QUEST+0x60,f32(14,15,16))
        self.put(QUEST+0xd0,f32(2.5))
        self.put(STATE+0x1208,f32(3,98,4,0,10,22,33))
        self.put(DATA+16,f32(0,1,0))

    def fp(self):
        return struct.unpack("<f",self.bits())[0]

    def expect(self,p,vals):
        got = struct.unpack("<"+"f"*len(vals),self.get(p,len(vals)*4))
        require(all(abs(x-y)<1.e-5*max(1,abs(y)) for x,y in zip(got,vals)),"Camera floats")


def rotation(m):
    for pointer in (0,OWNER,PEER,DATA):
        require(m.call(17563,pointer)==PEER,"Global local slot")
    for mask,locked in product((0,0x400,0x800,0x1000,0xc00,0x7fff),(0,1)):
        m.put(LATCH,h16(locked))
        m.put(SPEC+0x350,h16(mask))
        for choice in (0xc00,0x3c00,0x8000):
            require(m.call(17181,OWNER,choice)==int(not locked and (mask&choice)!=0),"Input halfword gate")
        for mode,armed,scale in product((0,1,2),(0,1),(.125,1.5)):
            m.put(BOX+2,bytes([mode]))
            m.put(BOX+16,u32(PEER))
            m.put(BOX+43,bytes([armed]))
            m.put(HUNT+92,f32(scale))
            m.put(ACTOR,u32(99))
            m.call(17675,OWNER,allow=((BOX+43,1),(ACTOR,4)))
            active = 0 if locked or mode or not armed else mask
            elapsed = int(scale*512)
            wanted = 99+elapsed*(bool(active&1024)-bool(active&2048))
            arm = armed or (not mode and (locked or not mask&0x3c00))
            require(m.word(ACTOR)==wanted&MASK and m.get(BOX+43,1)==bytes([int(arm)]),"Arm then rotate")


def perspective(m):
    for a in (-1.2,-.7,-.0625,.015625,.125,.5,.62,.875,1.125):
        m.singles(a)
        m.call(24705)
        require(abs(math.tan(a)-m.fp())<.000001,"Tangent")
    for i in range(16):
        m.bind(m.r["init"]+4*i,struct.unpack("<I",f32(40+i))[0])
    for z,far,angle,aspect in product((.5,1.),(100,4096),(.5,1,1.75),(1,5/3,4/3)):
        m.singles(z,far,angle,aspect)
        m.call(19966,OUT,allow=((OUT,64),))
        vals = list(range(40,56))
        y = 1/math.tan(angle*.5)
        k = -far/(far-z)
        for i,v in ((0,y/aspect),(5,y),(10,k),(11,-1),(14,k*z),(15,0)):
            vals[i] = v
        m.expect(OUT,vals)
        m.put(SPEC,f32(*([0]*12),far,z,aspect,math.degrees(angle)))
        m.call("lens",OUT,SPEC,allow=((OUT,64),))
        m.expect(OUT,vals)
        require(m.summary.pop("lens")==1 and m.r[19966] in m.trace,"Degree adapter")
        require(m.trace.count(m.r[24705])==2,"Two half-angle tangent calls")


def camera(m):
    for x in (0,1,2):
        m.put(QUEST+0xd0,f32(x+.5))
        m.call(22223,QUEST,CAM,allow=((CAM,56),))
        m.expect(CAM,[11,12,13,0,14,15,16,0])
        m.expect(CAM+48,[x+.5,70])
    for base in (-99,0,49):
        for direction in range(4):
            m.singles(base,5,50,-100)
            m.call(25916,direction,1,2)
            wanted = min(base+5,50) if direction&1 else max(base-5,-100) if direction&2 else base
            require(m.fp()==wanted,"Positive direction first")
    for present,stage,pad,time in product((0,1),(0,1,2),range(16),(0,1,19)):
        m.put(STATE+0xe30,u32(0))
        m.put(STATE+0xe2c,f32(2))
        m.put(CAM,bytes(160))
        m.call(21368,STATE,allow=((CAM,156),))
        m.expect(CAM+64,[180,171,240,0,0,121,0,0,11,12,13,0,14,15,16,0,0,20,30,70,0,0])
        require(m.get(CAM+152,3)==bytes([1,0,1]),"Preview defaults")
        m.put(CAM+128,f32(time,20,30,70,48,-165)+bytes([stage,pad,present]))
        m.call(21328,STATE,allow=((STATE+0xe30,4),(CAM,156)) if present else ())
        require(m.word(STATE+0xe30)==present*128,"Manager mark")
        if not present or stage!=1:
            cleared = present and not stage
            require(m.get(CAM+152,3)==bytes([stage,0 if cleared else pad,0 if cleared else present]),
                    "Inactive preview handling")
            continue
        y = 50 if pad&1 else 44 if pad&2 else 48
        radius = -155 if pad&8 else -170 if pad&4 else -165
        d = math.sqrt(300**2+50**2)
        k = 1+radius/d
        t = min((time+2)/20,1)
        eye = [180*k,121+y+50*k,240*k]
        target = [0,121+y,0]
        wanted = [v+(w-v)*t for v,w in zip((11,12,13,0,14,15,16,0),(*eye,0,*target,0))]
        m.expect(CAM,wanted)
        m.expect(CAM+52,[70-40*t])
        m.expect(CAM+128,[t*20,20,30,70,y,radius])
        require(m.get(CAM+153,1)==bytes(1),"Consume preview directions")


def box(m):
    helpers = m.stubs_for(3253,3233,3392,3326,10685)
    for mode in (0,1,2):
        m.put(OUT,bytes(32))
        m.call(10674,OUT,mode,allow=((OUT,8),),stubs=helpers)
        require(m.get(OUT,8)==bytes([31,0,0,0,0,1,mode,0])
                and [event[0] for event in m.events]==[m.r[i] for i in (3253,3253,3233,3392,3326,10685)],
                "Initial command group")
        for allocation in (0,SYS):
            m.put(OWNER,bytes([115])*0x20000)
            m.put(CAM,bytes(160))
            stubs = {**helpers,**m.stubs_for(10973,4672),SERVICE:const(allocation)}
            m.call(17381,OWNER,mode,stubs=stubs,
                   allow=((OWNER+0x9788,0x46),(BOX,0x1da8),(OWNER+0x1f560,4),(CAM,156)))
            require(m.word(OWNER+0x1f560)==allocation and m.events[-1][1:4]==(CHILD,6000,16),
                    "Menu allocation")
            require(m.get(BOX+2,3)==bytes([mode,0,1]) and m.get(BOX+10,1)==bytes([4 if mode==1 else 7])
                    and m.word(BOX+16)==PEER and m.get(BOX+0x1d54,1)==bytes([31]),
                    "Item box setup")
            require(m.events_of(4672)[0][:2]==(VT,8) and bool(m.events_of(10973))==(mode==0)
                    and (m.r[21368] in m.trace)==(mode==0),"Home and compact routes")
            require(m.get(BOX-1,1)==m.get(BOX+0x1da8,1)==b"s","Box state guards")


def register(m,count=0):
    m.put(SYS+36,u32(count))
    m.put(SYS+44,u32(4))
    m.put(SYS+167,bytes(1))
    m.put(OUT,bytes(32))


def setup(m):
    for count,node in product((0,1,2,3),(FADE,0)):
        register(m,count)
        ok = node and count<2
        m.call(14089,SYS,node,allow=((OUT+4*count,4),(SYS+36,4),(SYS+167,1)) if ok else ())
        require(m.word(SYS+36)==count+int(bool(ok)) and m.word(OUT+count*4)==(node if ok else 0)
                and m.get(SYS+167,1)==bytes([int(bool(ok))]),"Half-capacity registration")
    for bytes_,align in ((96,16),(32,8),(320,16)):
        require(m.call(2756,bytes_,align,stubs={SERVICE:const(FADE)})==FADE and
                m.events[0][1:]==(CHILD,bytes_,align,111),"Heap selection")
    for entry,count in product((19168,3754,2754),(0,2)):
        register(m,count)
        m.put(FADE,bytes([72])*96)
        res = m.call(entry,FADE,allow=((SYS,176),(OUT,32),(FADE,96)))
        require(res==FADE and m.word(SYS+36)==(count or 1) and m.get(FADE+50,2)==h16(5),"Shared setup")
        if entry==19168:
            require(m.word(FADE+52)==1 and m.get(FADE+48,1)==bytes(1),"Initial lifetime")
        else:
            require(m.word(FADE+52)==30000 and m.get(FADE+48,1)==bytes([1]) and
                    m.get(FADE+56,16)==m.get(m.r["color"],4)*4 and m.word(FADE+72)==0,"Long lifetime")
            require(m.word(FADE)==m.r["base" if entry==3754 else "fade"],"Concrete tag")
        if entry==2754:
            require(m.get(FADE+84,10)==bytes(9)+b"\1","Fade state")


def overlay(m):
    for t,mode in product((-1,0,.25,3),(0,1,7)):
        m.put(FADE,bytes([0xa5])*96)
        m.singles(t)
        m.call(2752,FADE,DATA,DATA+4,mode,allow=((FADE+56,16),(FADE+76,18)))
        require(m.get(FADE+56,16)==u32(COLOR)*4 and
                m.get(FADE+76,18)==u32(COLOR)+u32(CLEAR)+f32(t,0)+bytes([1 if t>0 else 4,mode]),
                "Four corners and time")
    for flags,group in product(range(4),range(3)):
        m.put(STATE+0xe20,u32(FADE))
        m.put(FADE+4,u32(0xf5a5512c))
        m.singles(2)
        m.call(21342,STATE,flags,group,DATA,stack=(DATA+4,0),allow=((FADE,96),))
        expected = ((flags&1)|((flags&2)<<6))<<16
        require(m.word(FADE+4)==0xf400512c|expected and
                m.get(FADE+50,6)==h16(6 if group else 5)+u32(0x1a80000 if group==2 else MASK)
                and m.get(FADE+76,18)==u32(COLOR)+u32(CLEAR)+f32(2,0)+bytes([1,0]),"Reuse and flags")
    stubs = {SERVICE:const(FADE),m.r[12557]:zero}
    for dark,block,existing in product((0,1),(0,1,2),(0,1)):
        register(m,0)
        m.put(FADE,bytes([33])*96)
        m.put(PARAM+0x175,bytes([block]))
        m.put(STATE+0xe20,u32(existing*FADE)+b"\5")
        ok = dark or block!=1
        m.call(3363,dark,stubs=stubs,allow=((FADE,96),(SYS,176),(OUT,32),(STATE+0xe20,4)) if ok else ())
        require((m.r[21342] in m.trace)==bool(ok) and bool(m.events)==bool(ok and not existing),
                "Bar route and first use")
        if ok:
            black = u32(0xc8000000 if dark else 0)
            require(m.word(STATE+0xe20)==FADE and m.get(FADE+56,16)==black*4 and
                    m.get(FADE+76,18)==black*2+f32(1,0)+bytes([1,1-dark]),"Bar corner packet")
            if not existing:
                require(m.events[0][1:]==(CHILD,96,16,111) and m.events_of(12557)[0][:3]==(HUNTERS,5,FADE),
                        "New overlay allocation and queue")


def survey(images):
    return measure(images,lookup,STARTS,Preview,(rotation,perspective,camera,box,setup,overlay))
