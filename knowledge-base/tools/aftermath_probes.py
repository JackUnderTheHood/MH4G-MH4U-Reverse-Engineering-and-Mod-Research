"""Observe local effects of committing an action. Intercept external and virtual services."""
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

STARTS = (13407,13429,13440,13534,13757,13910,13946,16021,16085,16144,16150,16247,
          16294,16297,16307,16340,16343,21158,21355,21899,24320,24345)


def lookup(images):
    starts = recover(images,{15863:(0,0x1c4),16021:(0x94,0x2c8),16085:(0,0x2fc),
                             13407:(0,0x78),21158:(0,0x284),21355:(0,0x8c)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((15863,0x1bc,16021),(16021,0x38,13480),(16021,0x90,21158),(16021,0xb4,16343),
                      (16021,0xd0,16247),(16021,0x100,16144),(16021,0x108,16221),(16021,0x178,16144),
                      (16021,0x184,16307),(16021,0x190,16150),(16021,0x19c,16297),(16021,0x1b4,16294),
                      (16021,0x20c,13743),(16021,0x2c4,16080),(16021,0x2f4,16316),(16021,0x44c,13429),
                      (16021,0x824,16241),(16021,0x898,15916),(16021,0xb84,16242),(16021,0xbe0,15981),
                      (16021,0xcf4,13534),(16021,0xd10,13440),(16021,0xd30,13440),(16021,0xd4c,13440),
                      (13429,8,13407),(13440,0x74,13946),(16247,0x34,19110),(16247,0x60,19269),
                      (16247,0xa8,24345),(16247,0xc8,24320),(16307,0x10,16340),(16307,0x40,21355),
                      (21355,0x74,21153),(16085,0x48,16221),(16085,0xac,16080),
                      (21158,0x48,3643),(21158,0x60,13976),(21158,0x7c,424),(21158,0x94,13960),
                      (21158,0xac,2552),(21158,0xc4,21899),(21158,0x128,13972),(21158,0x13c,13757),
                      (21158,0x158,13910),(21158,0x178,13960),(21158,0x194,13745),
                      (21158,0x1c4,21760),(21158,0x26c,21732)))
        for i,p,label in ((16021,0x49c,"seven"),(16021,0x4dc,16239),(16021,0x628,16085),
                          (16021,0x7ec,"advance"),(16021,0xa4c,5404),(16021,0xaa8,"resume"),
                          (16021,0xd6c,13869),(16343,0x44,"test"),(13440,0x98,13427),
                          (16294,0x158,15925)):
            dest = tail(im,r[i]+p)
            require(r.setdefault(label,dest)==dest,"Action tail agreement")
        for i,p in ((16294,0x160),(16294,0x168),(16021,0x92c),(16021,0x950),(16021,0xa68),
                    (16144,0x54),(16150,0x44),(16297,0x14),(16307,0x80)):
            key = 15925 if i==16294 else (16085 if p<0xa00 else 5404) if i==16021 else 21355
            require(tail(im,r[i]+p)==r[key],"Common continuations")
        for name,i,p in (("manager",16021,0x360),("system",16021,0x368),("quest",16021,0x36c),
                         ("scales",16021,0xd70),("targets",16247,0xfc),("fields",13534,0x24),
                         ("collection",16343,0x50),("profile",21158,0x29c),("owner",21158,0x2a0),
                         ("tasks",21899,0x88),("limit",21158,0x284),("rows",21158,0x288),
                         ("key",21158,0x298)):
            r[name] = load_word(im,r[i]+p)
        for name,points in (("quest",((13440,0xa0),(21158,0x290))),("system",((21158,0x28c),(19110,0x2c),
                             (16144,0x5c),(16150,0x4c),(16307,0x88),(16343,0x4c))),
                             ("collection",((16144,0x60),(16150,0x50),(16297,0x18),(16307,0x8c)))):
            require(all(r[name]==load_word(im,r[i]+p) for i,p in points),"Current globals")
        require((r["limit"],r["key"])==((326,0xad4c) if reg=="jpn" else (330,0xad50)),
                "Request table length and quest word")
    return starts


class Actions(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(system=SYS,manager=ROSTER,quest=QUEST,targets=HUNTERS,collection=DATA,
                     profile=PEER,owner=OUT,scales=CHILD)
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(VT+0xbc,u32(r[24320]))
        self.put(VT+0xd0,u32(r[24345]))
        self.put(HUNT+0xe30,u32(SERVICE))
        self.put(HUNT+0xa29c,u32(PARAM))
        self.put(HUNTERS+0xaa8,u32(4))
        self.put(HUNTERS+0xaa4,u32(HUNT))
        self.put(STATE+0x1c4,h16(17))
        self.put(SERVICE+0x93d4,[1])
        self.put(PARAM+0x31c,u32(17))


def hunters(m):
    for a,b in product((0,1,2,254),(24,25,26,255)):
        m.put(SERVICE+0x371,bytes([a])+h16(b))
        require(m.call(24320,HUNT,2,25)==(a==2 and b==25),"Hunter pair")
        m.put(PARAM+0xf0,u32((a<<16)+b))
        require(m.call(24345,HUNT)==(a&2!=0),"Hunter option")
    m.put(STATE+0x14c,[2])
    for mode,slot,case,third in product((0,1,2),(0,1,3),range(8),(0,1)):
        m.put(OUT,[251])
        m.put(HUNTERS+0xa98,bytes(16))
        m.put(HUNTERS+0xa98+slot*4,u32(HUNT))
        m.put(HUNTERS+0xaa8,u32(slot if case==0 else 4))
        m.put(SYS+0x5a,[case==1])
        m.put(SERVICE,[case!=2])
        m.put(SERVICE+9,[2+(case==3)])
        m.put(PARAM+0x31c,u32(17+(case==4)))
        m.put(PARAM+0xf0,u32((case!=5)<<17))
        m.put(SERVICE+0x371,bytes([2])+h16(24 if case==6 else 25))
        ok = case>=5 and (mode!=0 or case!=5) and (mode!=1 or case!=6)
        require(m.call(16247,OWNER,mode,OUT*third,allow=((OUT,1),))==ok and
                m.get(OUT,1)[0]==(slot if third and ok else 251),"Hunter candidate and optional output")


def mark(m,row,kind=4,actor=OWNER,live=1,reference=0):
    addr = DATA+0x1058+row*216
    m.put(addr+0x80,u32(actor)+u32(reference))
    m.put(addr+0xcc,[kind,0,0,0,0,0,0,live])
    return addr


def retirement(m):
    r = m.r
    for key,valid,action in product((4,6,17),(0,1,2,3),(0,1,7)):
        target = mark(m,0,key+(valid==1),OWNER if valid!=2 else OUT,valid!=3,CHILD)
        other = mark(m,1,key,reference=OUT)
        m.call(21355,DATA,OWNER,key,action,stubs=m.stubs_for(21153),
               allow=tuple((v+p,n) for v in (target,other) for p,n in ((0x84,4),(0xd2,2))))
        for base,ref,match in ((target,CHILD,valid==0),(other,OUT,True)):
            drop = bool(match and action)
            require(m.get(base+0xd2,2)==bytes([match and not action,(match or valid!=3) and not drop])
                    and m.word(base+0x84)==(0 if drop else ref),"Two registration slots")
        require([v[0] for v in m.events_of(21153)]==(([CHILD] if valid==0 else [])+[OUT] if action else []),
                "Referenced service release")
    for seat,local,flag in product((0,1,254,255),(0,1,254,255),(0,1)):
        m.put(STATE+0x1da,[seat])
        m.put(STATE+0x78e6,[seat])
        m.put(SYS+0x2f,[local])
        m.put(STATE+0x278,[1,2])
        m.put(STATE+0x27c,[seat,seat])
        for idx in (0,1):
            require(m.call(16340,OWNER,idx)==(255 if idx else seat),"Descriptor kind")
        first = mark(m,0,4,live=flag)
        mark(m,1,6)
        same = seat==local
        positive = same and seat<128
        require(m.call(16343,OWNER)==(positive and flag),"Type four presence")
        for i,kinds,ok in ((16144,[4],positive),(16150,[6],same),(16307,[2,3,17,18],positive),(16297,[7],True)):
            m.call(i,OWNER,flag,stubs=m.stubs_for(21355),allow=((STATE+0x78e6,1),))
            require(m.events_of(21355)==([(DATA,OWNER,v,flag) for v in kinds] if ok else []),
                    "Local comparison and record types")
        require(m.get(STATE+0x78e6,1)[0]==(255 if positive else seat),"Type four reset")


def roster(m):
    r = m.r
    for i in range(44):
        key = m.get(r["fields"]+i,1)[0]
        require(m.call(13534,ROSTER,i,key)==1 and m.call(13534,ROSTER,i,key^255)==0,"Action class")
    for i in (44,45,100,MASK):
        require(m.call(13534,ROSTER,i,0)==0,"Action table bound")
    for match,slot,count in product(range(5),(0,1,2,3,255),(0,1,7,128,129,255)):
        for k in range(4):
            m.put(ROSTER+0x338+5*k,bytes([7 if k==match else k])+bytes([count])*4)
        m.put(STATE+0x1c0,[7])
        m.put(STATE+0x7a67,[slot])
        base = ROSTER+0x338+5*match if match<4 else 0
        require(m.call(13407,ROSTER,OWNER)==base,"Four short rows")
        addr = base+1+slot if base and slot<4 else 0
        m.call(13429,ROSTER,OWNER,allow=((STATE+0x7a67,1),(addr,1)))
        require(m.get(STATE+0x7a67,1)[0]==(255 if addr else slot),"Release actor slot")
        if addr:
            expect = (count-1)&255
            require(m.get(addr,1)[0]==(expect if expect<128 else 0),"Signed slot after decrement")
    for key,lane,hit in product((7,9999,10000,19099),(0,1,2,3),(0,1,2)):
        m.put(QUEST+0xac90,bytes(96))
        m.put(QUEST+0x8058+lane*2048,bytes(96))
        m.put(QUEST+0x9858+lane*4,u32(3))
        start = QUEST+(0xac90 if key<10000 else 0x8058+lane*2048)
        offset = (4 if key<10000 else 2)*16 if hit==1 else 0 if hit==2 else 80
        m.put(start+offset,u32(key)+bytes([3,4,88]))
        expect = start+offset if hit and lane<3 else 0
        require(m.call(13946,QUEST,key,lane)==expect,"Quest sublist endpoint")
    m.put(STATE+0x7985,[44,2,0,0,7])
    for allowed,forced,found in product((0,1),(0,1),(0,1)):
        m.put(STATE+0x1c4,h16(99))
        m.put(STATE+0x1b4,u32(0 if allowed else 8))
        m.put(QUEST+0xac90,bytes(80))
        m.put(QUEST+0xaca0,u32(99 if found else 1)+bytes([1,2,83]))
        p = ROSTER+0x1360
        m.put(p,bytes([255])*8)
        m.call(13440,ROSTER,OWNER,5,forced,stubs=m.stubs_for(13427),allow=((p,8),))
        active = allowed or forced
        want = h16(99)+bytes([7,44,5,255,2,83 if found else 255])
        require(m.get(p,8)==(want if active else bytes([255])*8)
                and m.events_of(13427)==[(ROSTER,ROSTER+0x350,1,0)]*active,"Notification record")


def changes(m):
    # Negative steps are observed before applying the shared gauge function.
    expected = {15:(7,9,10,11,12,13,16,17,18,19,20,22,24,25,26),
                50:(8,15,21,33,35,36,37,52,54,55,56,57,59,60,61,62,63,65,66,67,83,86,87,90,93,94,
                    96,103,114,115,175,176),200:(27,28)}
    for i in range(256):
        m.call(16294,OWNER,i,stubs=m.stubs_for(15925))
        require([v[:2] for v in m.events_of(15925)]==
                [(OWNER,(-amount)&MASK) for amount,ids in expected.items() if i in ids],"Signed request")
    for mode,n,has,state in product(range(5),(0,1,19,20,255),(0,1),range(3)):
        m.put(STATE+0x7a6c,[n,n])
        m.put(STATE+0x7ac4,f32(-8))
        m.put(STATE+0x530,[int(state==1)])
        m.put(STATE+0x51c,[2 if state==2 else 0])
        m.put(STATE+0x7e80,[0])
        m.put(PARAM+0x58,u32(SPEC*has))
        m.put(SPEC,u32(OUT)+u32(0)+u32(OUT+8)+u32(OUT+16))
        for k in range(3):
            m.put(OUT+k*8,struct.pack("<hhh",3100+k,2400+k,2790+k))
        m.call(16085,OWNER,mode,stubs={m.r[16221]:const(PARAM)},
               allow=((STATE+0x7a6c,2),(STATE+0x7ac4,4)))
        counts = bytearray([n,n])
        if mode in (0,1,2):
            counts[mode==1] = min(20,(n+1)&255)
        value = -8
        if mode<4:
            raw = ((3100,2400,2790)[state]+(0,1,0,2)[mode]) if has else (1800,600,1800,300)[mode]
            value = max((480,300,480,0)[mode],raw-(600,300,240,0)[mode]*(0 if mode==3 else n))
        require(m.get(STATE+0x7a6c,2)==counts and m.get(STATE+0x7ac4,4)==f32(value),"Recovery duration")


def queue(m):
    r = m.r
    word = r["key"]
    for bit,code in product((0,1,4,5),(0,10,11,24,25,65547,MASK)):
        m.put(QUEST+word+20,u32(bit<<16))
        require(m.call(13757,QUEST)==bool(bit&4) and m.call(13910,QUEST,code)==(11<=code<=24),
                "Flag and quest interval")
    vals = struct.unpack("<489H",m.get(r["tasks"],978))
    require(vals[-1]==65535 and len(set(vals))==489 and 65535 not in vals[:-1],"Task terminator")
    seen = PEER+(0xdc4c if m.region=='jpn' else 0xdc50)
    for n in range(488):
        flag = seen+(n//32)*4
        m.put(flag,u32(1<<(n%32)))
        require(m.call(21899,PEER,vals[n])==1 and m.call(21899,PEER,vals[n^1])==0,"Profile flag")
        m.put(flag,u32(0))
    m.put(seen,u32(1))
    for n in (0,65535,65536+vals[0]):
        require(m.call(21899,PEER,n)==0,"No low-half alias")
    m.put(seen,u32(0))
    m.put(QUEST+word,u32(11))
    m.put(QUEST+word+20,u32(0))
    p = SPEC+0x400
    stubs = m.stubs_for(13976,21760,21732)
    for op,enabled in product(range(332),(0,1)):
        m.put(p,bytes(52))
        m.put(SYS+0x5d,[enabled])
        m.singles(2.25)
        row = r["rows"]+12*op if op<r["limit"] else None
        ok = row and not (m.get(row+1,1)[0] and enabled)
        flag = m.word(row+8) if row else MASK
        got = m.call(21158,p,op,1,stubs=stubs,allow=((p+8,4),(p+44,4),(p+49,1)))
        require(got==bool(ok) and m.get(p+49,1)[0]==bool(ok) and
                m.word(p+8)==(op if ok else 0) and m.get(p+44,4)==f32(2.25 if ok else 0),"Request table")
        for i in (21760,21732):
            require([x[:2] for x in m.events_of(i)]==([(PEER,flag)] if ok and flag<0x80000000 else []),
                    "Optional seen flag")
    m.put(SYS+0x5d,[0])
    for block,op,has,req in product((0,4,30),(2,3,18),(0,1),(0,1)):
        m.put(p,bytes(52))
        m.put(QUEST+word,u32(25))
        m.put(QUEST+word+20,u32((1<<18) if block==4 else (1<<30) if block==30 else 0))
        got = m.call(21158,p,op,req,stubs={**stubs,r[21760]:const(has)},allow=((p,52),))
        require(got==((block!=4 or op==18) and (block!=30 or op!=2) and not (has and req)),"Quest veto")
    m.put(QUEST+word,u32(11))
    m.put(QUEST+word+20,u32(0))
    for busy,dup,free in product((0,1),(-1,0,1,7,8),(0,3,7,8)):
        data = [1]+[j+30 if j<free else MASK for j in range(8)]
        if dup>=0:
            data[dup] = 17
        m.put(p+8,struct.pack("<9I",*data)+f32(8)+bytes([busy,1-busy]))
        m.call(21158,p,17,0,stubs=stubs,allow=((p+12,32),))
        if dup<0 and free<8:
            data[free+1] = 17
        require(m.get(p+8,40)==struct.pack("<9I",*data)+f32(8) and not m.events_of(21732),
                "Active request and eight waiting slots")


def effects(m):
    r = m.r
    # Direct actions with controlled consumers. Preserve the tested memory writes.
    m.put(STATE,bytes(0x8000))
    m.put(PARAM,bytes(0x1000))
    m.put(CHILD+16,f32(2))
    for k in (0x38,0x3c,0x40,0x44,0x4c):
        m.put(PARAM+k,u32(SPEC+k*16))
        m.put(SPEC+k*16,struct.pack("<hhhhh",100,0,0,10+k,8)+h16(260))
    stubs = m.stubs_for(21158,16343,16144,16307,16150,16297,15925,24320,13429,16241,15916,
                        16316,15981,13534,13440,13869,5404,16239,16085)
    stubs.update({r[13480]:const(SPEC),r[16221]:const(PARAM)})
    stubs.update({r[key]:zero for key in ("seven","advance","resume")})
    warm = set(range(161,167)) | {187,189,190,191,193,194,218,220}
    high = set(range(167,175)) | {219,221,222}
    low = set(range(154,161))
    shifts = {1:(29,33,38,52,57,63,99,125,131,143),
              4:(31,35,40,54,59,65,101,127,133),
              16:(32,36,41,55,60,66,102,128,134)}
    for op in range(256):
        m.put(STATE+0x1ce,[0])
        m.put(STATE+0x5e2,[1])
        m.put(STATE+0x78b8,f32(-5))
        m.put(STATE+0x7e68,[0,0])
        m.put(STATE+0x7a8a,h16(9)+h16(10))
        m.put(STATE+0x7a94,[4])
        m.put(STATE+0x7aa2,h16(17))
        m.put(STATE+0x7aac,[18,56])
        m.put(STATE+0x78e5,[9])
        m.put(STATE+0x7e84,f32(-1))
        for j in (0x7960,0x7976,0x7a7e):
            m.put(STATE+j,h16(81))
        m.call(16021,OWNER,10,op,MASK,stubs=stubs,allow=((STATE,0x8000),))
        flag = next((k for k,group in shifts.items() if op in group),0)
        base = {1:0x38,4:0x3c,16:0x40}.get(flag)
        require(m.get(STATE+0x7e68,2)==bytes([1,1]) and
                m.get(STATE+0x78b8,4)==f32(1200 if op in warm else 0) and
                m.get(STATE+0x5e2,1)[0]==(op in (97,99,100,101,102,103)) and
                m.get(STATE+0x78e5,1)[0]==(0 if op in (187,191) else 9) and
                m.events_of(24320)[0][:3]==(OWNER,10,op) and
                [x[1] for x in m.events_of(16241)]==([flag] if flag else []) and
                m.get(STATE+0x7e84,4)==f32(10+base if base else -1),"Action ten branches")
        for x,k in ((0x7960,1),(0x7976,4),(0x7a7e,16)):
            require(m.get(STATE+x,2)==h16(0 if flag==k else 81),"Separate status clears")
        require(m.get(STATE+0x7aac,2)==bytes([18+(op in low),56+(op in high)]) and
                m.get(STATE+0x7aa2,2)==h16(0 if op in low else 17) and
                (r["advance"] in m.trace)==(op in (low|high)) and
                (r["resume"] in m.trace)==(op in (148,150,152,195)),"Counter branches")
        require(m.get(STATE+0x7a8a,4)==(h16(0)+h16(280) if op in (27,28) else h16(9)+h16(10)) and
                bool(m.events_of(5404))==(op in (27,28)),"Threshold and request")
        mode = {96:0,103:3,110:1,111:1}.get(op)
        require([v[1] for v in m.events_of(16085)]==([] if mode is None else [mode]),"Duration selector")
    for op,option,force in product((7,8,9,15,16,17,18,19),range(4),(0,1)):
        stubs[r[24345]] = const(option)
        stubs[r[13534]] = const(force)
        m.put(STATE+0x797f,[5 if option&1 else 4])
        m.put(STATE+0x1c9,[8])
        m.put(STATE+0x7a18,h16(2)+bytes([4]))
        m.put(STATE+0x7a76,h16(3))
        m.put(STATE+0x7e80,[255])
        m.put(STATE+0x28f,bytes([255]*4))
        m.put(STATE+0x51e,bytes(4))
        m.put(STATE+0x528,bytes([255]*16))
        m.put(STATE+0x7ac8,bytes([5]*3))
        m.call(16021,OWNER,11,op,123,stubs=stubs,allow=((STATE,0x8000),))
        kind = 6 if op==8 else 5 if force else 1
        shift = op in (16,17,18)
        require(m.events_of(13440)==[(ROSTER,OWNER,kind,option&1)] and
                [x[1] for x in m.events_of(16241)]==([8] if shift else []) and
                m.get(STATE+0x7a76,2)==h16(0 if shift else 3) and
                m.get(STATE+0x51e,4)==h16(1000)*2 and m.get(STATE+0x28f,4)==bytes(4) and
                m.get(STATE+0x1c9,1)[0]==(8 if option&1 else 0) and
                m.get(STATE+0x7a18,3)==(h16(2)+bytes([4]) if option&2 else h16(65535)+bytes([1])) and
                m.get(STATE+0x7ac8,3)==bytes([0,255,0]) and m.get(STATE+0x7e80,1)[0]==40 and
                m.events[-1][:4]==(r[13869],QUEST,OWNER,0),"Group eleven settlement")
    for group,prev,gate in product((0,7,8,9,12,15,16,17),(9,16),range(4)):
        m.put(SYS+0xc90,u32(5))
        m.put(STATE+0x14c,[5+(gate==1)])
        m.put(STATE+0x1f1,[int(gate!=2),0,int(gate!=3)])
        m.put(STATE+0x1cc,[prev])
        m.call(16021,OWNER,group,44,0,stubs=stubs,allow=((STATE,0x8000),))
        ref = QUEST+(0xda18 if m.region=="jpn" else 0xe220)
        require([x[:3] for x in m.events_of(21158)]==([(ref,3,1)] if not gate else []) and
                (r["seven"] in m.trace)==(group==7) and
                bool(m.events_of(16239))==(group in (9,16) and group!=prev),"Group and quest request")
    for eligible,mod,species,step in product(range(4),range(5),(1,42,113),(-80,-30,24,60)):
        m.put(STATE+0x1c0,[species])
        m.put(STATE+0x1b4,u32((1,0,0x80001,1)[eligible]))
        m.put(STATE+0x7904,u32(0 if not mod else 32))
        m.put(STATE+0x53a,[mod==2])
        m.put(STATE+0x7e80,[32 if mod in (3,4) else 0])
        m.put(STATE+0x51c,[0])
        m.put(STATE+0x51e,h16(120)+h16(49))
        m.put(PARAM+0x30,u32(SPEC))
        m.put(PARAM+0x70,u32(OUT))
        m.put(OUT+4,f32(1.5))
        m.put(SPEC+8,u32(SERVICE))
        selector = 5 if eligible!=3 else 6
        m.put(SERVICE,struct.pack("<BBhBBhB",5,8,-10,selector,9,step,255))
        stubs[r[13743]] = const(2 if mod==3 else 6)
        m.call(16021,OWNER,5,9,3,stubs=stubs,allow=((STATE,0x8000),))
        level = 49
        if not eligible:
            scale = (1,1,1.5,2,0.75)[mod]
            if species in (42,113) and mod!=3:
                scale *= 2/3
            level = min(120,max(0,49+int(step*scale)))
        require(m.get(STATE+0x520,2)==h16(level),"Conditional action change")


def survey(images):
    return measure(images,lookup,STARTS,Actions,(hunters,retirement,roster,changes,queue,effects))
