"""Compare request banks, packed indices, line lengths and pane lookup in the three builds."""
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
HUNTERS = ARENA+0xd0000
HUNT = ARENA+0xe0000
SERVICE = ARENA+0xf0000

STARTS = (11144,11160,11162,11163,11176,11181,18892,18893,18895,18896,18911,18926,
          23378,23380,23382,26116,26118)


def lookup(images):
    starts = recover(images,{17430:(0,0x100),12195:(0,0x138),12194:(0,0x1f8),
                             18892:(0,0x180),18896:(0,0x14c),18926:(0,0x44),26118:(0,0xc8)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((17430,0x4c,11160),(17430,0x90,11162),(17430,0xec,11176),
                      (12195,0x100,11163),(12195,0x10c,11144),(12194,0x110,11163),
                      (12194,0x440,11181),(12194,0x450,11181),(12194,0x170,11162),
                      (11160,0x54,18892),(11176,0x54,18892),(11162,0x34,18892),
                      (11163,0x24,18892),(11144,0x24,18892),(18892,0x2c,21153),(18892,0x40,21152),
                      (18896,0x90,23382),(18896,0xb8,23380),(18896,0xcc,18911),
                      (18896,0xe0,24289),(18896,0xf4,18899),(18896,0x144,18897),
                      (18911,0x80,23378),(18911,0xf4,23378),(18911,0x118,23378),
                      (18926,0x14,26118),(26118,0x8c,26116),(26116,0x58,26116)))
        r[18895] = tail(im,r[11181]+0x10)
        r[18893] = r[18892]+0x58
        targets(im,r,((18893,0x38,23382),(18893,0x64,23380),(18893,0x74,18911),(18893,0x84,24289),
                      (18893,0x98,18899),(18893,0xf0,18947),(18893,0x10c,18901),(18893,0x118,18897)))
        for name,i,p in (("banks",11160,0x68),("request",11160,0x6c),
                         ("optional",18911,0x18c),("sentinel",26118,0xc8)):
            r[name] = load_word(im,r[i]+p)
        for k,p in ((11176,0x70),(11162,0x40),(11163,0x30),(11144,0x30)):
            require(r["banks"]==load_word(im,r[k]+p) and r["request"]==load_word(im,r[k]+p+4),
                    "Shared request and bank array")
        require(r["sentinel"]==load_word(im,r[26116]+0x7c) and r["request"]==load_word(im,r[11181]+0x14),
                "Slot owners")
    return starts


class Lexicon(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(sentinel=0x76543210,optional=0)
        self.data(r["banks"],4*71)
        self.data(r["request"],0x130)
        self.nodes = tuple(DATA+i*0x100 for i in range(8))
        for i in range(71):
            self.bind(r["banks"]+4*i,SERVICE+256*i)
        self.put(OWNER,u32(ROSTER)+u32(CHILD))
        self.put(CHILD+8,u32(STATE))
        self.put(CHILD+20,u32(PEER))
        self.put(PEER+8,u32(OUT)+u32(VT))
        self.put(PEER+32,u32(DATA))
        for k,p in enumerate(self.nodes):
            self.put(p+20,u32(p+0x100 if k<7 else 0))
        self.put(SPEC+0x64,u32(PARAM))
        self.put(PARAM+8,u32(4)+u32(7))
        self.put(PARAM+20,u32(QUEST)+u32(SYS)+u32(HUNT))
        for k,(pos,tag) in enumerate(((0,0),(2,17),(6,1023),(7,1))):
            self.put(QUEST+8*k,u32(0x4040+k)+u32((tag<<22)+pos))
        for k,size in enumerate((1,3,7,12)):
            self.put(HUNT+12*k,u32(24*k)+u32(4*k)+u32(size))
        self.put(SYS,u32(1)+u32(1)+bytes(8)+u32(22))
        self.put(SYS+32,u32(1)+u32(2)+bytes(8)+u32(2)+bytes(12)+u32(22))
        self.put(SYS+96,u32(22))


def request(m):
    r = m.r
    p = r["request"]
    for i,low,n,base in ((11160,1,6,15),(11176,7,14,27),(11162,0,71,0),(11144,0,1,7),(11163,0,1,6)):
        for k,key in product((*range(low+n+2),MASK),(17,65537)):
            m.uc.mem_write(p,bytes(0x130))
            fixed = i in (11144,11163)
            bank = base if fixed else base+k-low
            val = k if fixed else key
            ok = fixed or low<=k<low+n
            def entry(t,owner,value,option,d):
                require((owner,value,option)==(p,val,1),"Message selector and option")
                return 99
            got = m.call(i,OWNER,k,key,stubs={r[18893]:entry,r[21152]:zero},
                         allow=((p+4,12),))
            require(got==99*ok and (not m.events)==(not ok),"Accepted name range")
            if ok:
                ref = SERVICE+256*bank
                require(m.get(p+4,12)==u32(CHILD)+u32(ROSTER)+u32(ref) and
                        [v[0] for v in m.events_of(21152)]==[ref] and r[18892] in m.trace,
                        "Selected bank and reordered handle")
    for index in (*range(10),MASK):
        for i,argv in ((18895,(p,index,DATA,11)),(11181,(index,DATA,11))):
            m.uc.mem_write(p,bytes(0x130))
            m.call(i,*argv,allow=((p+0x2c,64),))
            want = bytearray(64)
            if index<8:
                struct.pack_into("<I",want,4*index,DATA)
                struct.pack_into("<I",want,32+4*index,11)
            require(m.get(p+0x2c,64)==want,"Eight replacements")


def lookup_rows(m):
    for slot in (0,1,2,3,4,5,MASK):
        out = m.call(23382,SPEC,slot)
        want = (SYS,SYS+32,SYS+96,0)[slot] if slot<4 else 0
        require(out==want and m.call(23380,SPEC,slot)==((0,17,1023,1)[slot] if slot<4 else 0),
                "Independent index and tag bounds")
    for k in range(4):
        m.put(HUNTERS+4,u32(k))
        require(m.call(23378,SPEC,HUNTERS)==HUNT+12*k,"Literal metadata row")
    m.put(OUT+12,u32(SPEC))
    m.put(OUT+0x4c,u32(5)+u32(8))
    def cmd(x,k=0):
        return u32(x)+u32(k)+bytes(8)
    finish = cmd(22)
    for a,b in product((0,1),(0,1)):
        m.put(OUT+0x24,u32(a)+u32(b))
        alt = cmd(20)+cmd(1,0)+cmd(0)+cmd(1,2)
        other = cmd(21)+cmd(1,1)+cmd(0)+cmd(1,3)
        for line,expect in ((finish,0),(cmd(1,2)+finish,7),(cmd(2)+cmd(2)+finish,13),
                            (cmd(1,3)+cmd(11)+cmd(1,0)+finish,12),
                            (cmd(2)+cmd(11)+cmd(2)+finish,8),
                            (alt+other+finish,(7 if a else 1)+(12 if b else 3)),
                            (cmd(0)+cmd(7)+cmd(1,1)+finish,3)):
            m.put(HUNTERS,line)
            require(m.call(18911,OUT,HUNTERS)==expect,"Maximum over lines")
    m.put(HUNTERS,cmd(0x80000000)+finish)
    m.globals(optional=m.r[18895])
    require(m.call(18911,OUT,HUNTERS,stubs={m.r[18895]:const(24)})==24,"Optional resolver")
    m.globals(optional=0)


def update(m):
    r = m.r
    p = SERVICE
    for i,index,old,options in product((18892,18893,18896),range(5),(0,1,3,4),(0,1,3,15)):
        m.put(p,bytes(0x130))
        m.put(p+0x4c,u32(5))
        m.put(STATE+0x6c,u32(old)+u32(11)+u32(13))
        m.put(STATE+0x5c,u32(options<<24))
        m.put(STATE+0x18,f32(1,2,3,5))
        m.put(VT+18,[0])
        if i==18893:
            m.put(p+4,u32(CHILD)+u32(ROSTER)+u32(SPEC))
            args = (p,index,1)
        else:
            args = (p,CHILD,ROSTER,SPEC)
        stack = () if i==18893 else (index,1)
        stubs = m.stubs_for(21152,18899,18901,18897,18947)
        allow = ((p,0x130),(STATE+0x6c,12),(OUT,36),(VT+18,1))
        got = m.call(i,*args,stack=stack,stubs=stubs,allow=allow)
        require(got==(index<3) and m.word(p+0x10)==index and
                m.word(p+0x124)==(SYS,SYS+32,SYS+96,0,0)[index],"Bank lookup result")
        if index>=3:
            require(not m.events_of(18899) and not m.events_of(18897),"No setup on miss")
            continue
        units = (3,12,0)[index]+(old if i==18896 else 0)
        leaf = m.nodes[old if i==18896 else 0]
        require(m.word(STATE+0x6c)==units and m.word(STATE+0x74)==units*(1+options.bit_count())
                and m.word(p+0x78)==(0,17,1023)[index] and m.get(p+0xf4,1)[0]==1 and
                m.get(p+0xc8,12)==u32(STATE)+u32(leaf)*2 and
                m.events_of(18899)[0][:2]==(CHILD,ROSTER) and
                m.events_of(18897)[0][:2]==(p,m.word(p+0x124)),"Reset and append cursors")
        require((i==18896)==(not m.events_of(18901)) and
                m.get(VT+18,1)[0]==(0 if i==18896 else 3),"Base marker and context")
    for prev,now in product((0,DATA,SPEC),repeat=2):
        m.put(p+12,u32(prev))
        m.call(18892,p,0,0,now,stack=(1,0),stubs=m.stubs_for(21153,21152),allow=((p+4,12),))
        calls = [(m.r[21153],prev)]*bool(prev)+[(m.r[21152],now)]*bool(now) if prev!=now else []
        require([x[:2] for x in m.events]==calls and m.word(p+12)==now,"Reference replacement")


def find(m):
    r = m.r
    sentinel = m.word(r["sentinel"])
    root,a,b,c,d,e,f,g = m.nodes
    for hidden,barrier in product((0,1,255,256),(0,1)):
        m.put(OWNER+8,u32(root))
        for k,(p,next_node,child) in enumerate(((root,a,b),(a,0,0),(b,c,d),(c,0,0),
                                                (d,e,f),(e,0,0),(f,0,0),(g,0,0))):
            m.put(p,u32(sentinel if p==d and barrier else 70+k))
            m.put(p+16,u32(hidden)+u32(next_node))
            m.put(p+32,u32(child))
        for k in range(9):
            m.put(HUNT,u32(k+70))
            deep = k in (4,5,6)
            target = m.nodes[k] if k<7 and not (deep and barrier) else 0
            require(m.call(26118,OWNER+8,HUNT)==target,"Tree traversal")
            direct = m.nodes[k] if deep and (not barrier or k!=4) else 0
            require(m.call(26116,OWNER+8,HUNT,b)==direct,"Lookup from the supplied parent")
            ok = target and not (hidden&255)
            m.put(OUT,bytes([255]*8))
            m.call(18926,OUT,OWNER,HUNT,allow=((OUT,8),))
            require(m.get(OUT,8)==(u32(OWNER)+u32(target) if ok else bytes(8)),"Handle acceptance")
    m.put(OWNER+8,u32(0))
    for i in (0,1):
        m.put(HUNT,u32(70+i))
        require(m.call(26118,OWNER+8,HUNT)==0,"Empty tree")


def survey(images):
    return measure(images,lookup,STARTS,Lexicon,(request,lookup_rows,update,find))
