"""Companion slot lifetime, input copy and manager controls in the three stock programs."""
from itertools import product
import struct
from actor_probes import jump,load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (13729,13730,13731,13732,13733,13735,13736,13737,16726,16728,16729,16750,16762,17002,17005,17028,17029,17030,17031)
FIRST = ARENA+0x10000
SECOND = ARENA+0x20000
CTX = ARENA+0x30000
MAN = ARENA+0x40000
ROSTER = ARENA+0x50000
VT = ARENA+0x60000
SERVICE = ARENA+0x70000
IDS = ARENA+0x80000
VIEW = ARENA+0x90000
RESULT = ARENA+0xa0000
ITEMS = ARENA+0xb0000
HUNTER = ARENA+0xc0000
QUEUE = ARENA+0xd0000
SLOTS = FIRST,SECOND


def lookup(images):
    rows = recover(images,{13731:(0x144,0x78),13733:(0,52),13734:(0,32),13735:(0,44),13736:(0,108),16796:(0,0x2c0)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        narrow = reg!="jpn"
        r["manager"] = val(13736,108)
        r["instance"] = val(13736,112)
        r[13737] = val("manager",4)
        r[13730] = val("manager",24)
        r[13729] = val("manager",28)
        targets(im,r,((13736,4,165),(13736,84,4497),(13737,20,13730),(13737,40,166),(13737,52,173),
                      (13729,52,13676),(13729,88,21153),(13730,52,21153),(13730,124,21153),
                      (13733,32,17002),(13735,24,17029),(17002,12,16729),(17002,48,16762),
                      (17029,8,16750),(17029,36,16729),(16750,12,17028),(16750,24,17028),
                      (16750,36,16728),(16762,32,5635),(16796,68,19947),(16796,0x1d0,19940),(13731,0x88,17032),(13731,0x98,17030),
                      (13731,0xc4,16726),(13731,0x104,4308),(13731,0x11c,4296),(13731,0x13c,4296),
                      (13731,0x154,13706),(13731,0x228 if narrow else 0x22c,1822),(16726,0x1d8,2578),
                      (17030,8,1832),(17030,40,19948),(17030,48,21068),(17030,0xd4,17005),
                      (17005,0x3dc,299),(17005,0x3ec,4497)))
        r["actor"] = val(17030,0xe4)
        r["layer"] = val("actor",132)
        r["queue"] = val(19947,0x204)
        targets(im,r,((19947,0x38,21195),))
        r[17031] = val("actor",4)
        r["elements"] = jump(im,r[17030]+0x84)&~1
        r[16719] = tail(im,r[17002]+92)
        targets(im,r,((17031,32,13732),(17031,40,21069),(17031,60,1833),(17031,72,173)))
        require(val(13737,0x50)==val(17031,0x60)==r["instance"] and val(13737,0x4c)==r["manager"]
                and val(17031,100)==r["actor"] and val(16726,0x278)==val(13731,0x2e4 if narrow else 0x2ec),
                "Shared manager, actor and quest inputs")
        for key,src,n in (("roster",13731,0x2ec),("result",13731,0x2fc),("ids",16726,0x27c),
                          ("items",13731,0x2f4)):
            r[key] = val(src,n-8 if narrow and src==13731 else n)
    return rows

def byte(m,p,n):
    m.put(p,bytes([n&255]))


def context(p):
    return CTX+(p-FIRST)//2


def words(*args):
    return struct.pack("<"+"I"*len(args),*args)


class Roster(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(instance=MAN,roster=ROSTER,result=RESULT,items=ITEMS,ids=IDS,queue=QUEUE)
        self.data(self.word(r[17005]+0x3b4),256)
        self.count = RESULT+(0xeaa4 if region=="jpn" else 0xf2ac)
        self.put(SERVICE,u32(VT))
        self.put(VT+56,u32(r[21153]))
        self.dispose = {r[173]:const(SERVICE),r[1833]:const(FIRST),r[166]:const(MAN),
                        **self.stubs_for(21069,21153)}
        self.make = {r[i]:(lambda cpu,a,b,c,d:a) for i in (165,1832,19948,21068,"elements")}
        self.setup = {**self.stubs_for(13706,1822),r[4308]:const(31),r[4296]:const(12),**self.make,
                      r[2578]:const(5),r[299]:zero}
        self.actors()

    def actors(self):
        for p in SLOTS:
            self.put(p,bytes(0x4a80))
            self.put(context(p),bytes(0x3100))
            self.put(p+0xe28,u32(context(p)))
            self.put(p+0x3c78,u32(p+0x3c80))

    def manager(self,a=0,b=0):
        self.put(MAN,bytes(228))
        self.put(MAN+36,words(a,b))
        byte(self,MAN+17,bool(a)+bool(b))
        return ((MAN,228),)

def lifespan(m):
    r = m.r
    loc = r["instance"]
    require(m.end<=loc<loc+4<=m.after,"The guest singleton must be in a non-code data page")
    m.uc.mem_protect(loc&~4095,4096,m.lib.UC_PROT_READ|m.lib.UC_PROT_WRITE)
    for n in (0,77,255):
        m.put(MAN,bytes([n])*228)
        out = m.call(13736,MAN,allow=((MAN,228),(loc,4)),stubs=m.make)
        require(out==MAN and m.word(loc)==MAN and m.word(MAN)==r["manager"] and
                m.get(MAN+17,1)==bytes(1) and not any(m.get(MAN+20,208)),"Empty pair and both subrecords")
        m.put(MAN+36,words(FIRST,SECOND))
        byte(m,MAN+17,2)
        for slot in (0,1):
            p = MAN+44+92*slot
            for i in (0,12,32,44,48,88):
                m.put(p+i,u32(VIEW+92*slot+i))
        m.call(13737,MAN,stubs=m.dispose,allow=((MAN,228),(loc,4)))
        require(not m.word(loc) and m.get(MAN+17,1)==bytes(1) and not any(m.get(MAN+44,184))
                and len(m.events_of(21153))==13 and m.get(MAN+36,8)==words(FIRST,SECOND),
                "Destroy shared state with the final release captured")
    m.bind(loc,MAN)
    for i in range(10):
        m.manager(FIRST,SECOND)
        keep = []
        for j in (0,1):
            for v in range(10):
                if (i+v+j)%3==0:
                    p = MAN+44+92*j+(0,4,8,12,32,36,40,44,48,88)[v]
                    m.put(p,u32(VIEW+v+10*j))
                    keep.append(VIEW+v+10*j)
        m.call(13730,MAN,stubs=m.stubs_for(21153),allow=((MAN,228),))
        require(sorted(e[1] for e in m.events)==sorted(keep) and not any(m.get(MAN+44,184))
                and m.get(MAN+17,1)==bytes(1) and m.get(MAN+36,8)==words(FIRST,SECOND),
                "Clear held references without writing the slot pair")
    for ptr,a,b in product((0,MAN),(0,FIRST,SECOND),(0,FIRST,SECOND)):
        m.bind(loc,ptr)
        m.manager(a,b)
        n = int(bool(a))+int(bool(b))
        m.call(17031,FIRST,stubs=m.dispose,allow=((MAN,228),(FIRST,0x4a80)))
        expected = [t if not ptr or t!=FIRST else 0 for t in (a,b)]
        require(m.get(MAN+36,8)==words(*expected) and m.get(MAN+17,1)==bytes([n])
                and m.word(FIRST)==r["actor"] and (r[13732] in m.trace)==bool(ptr),"Clear only identical pointers")
    m.bind(loc,MAN)
    m.uc.mem_protect(loc&~4095,4096,m.lib.UC_PROT_READ)
    for a,b in product((0,FIRST,SECOND),repeat=2):
        m.manager(a,b)
        m.call(13732,MAN,FIRST,allow=((MAN+36,8),))
        require(m.get(MAN+36,8)==words(*(0 if v==FIRST else v for v in (a,b))),"Duplicate slot removal")

def actor(m):
    r = m.r
    for slot,n in product(SLOTS,(0,13,255)):
        m.put(slot,bytes([n])*0x4a80)
        v = slot+0x3c80
        ret = m.call(17030,slot,allow=((slot,0x4a80),),stubs=m.setup)
        require(ret==slot and m.word(slot)==r["actor"] and m.word(slot+0x3c78)==v
                and m.events_of("elements")[0][2:]==(48,10)
                and m.events_of(19948)[0][0]==v+40 and m.events_of(21068)[0][0]==v+192,
                "Derived actor and two typed subobjects")
        m.put(v,bytes([n])*0xe00)
        m.call(17005,slot,allow=((v,0xe00),),stubs=m.setup)
        require(not any(m.get(v+0x2f2,12)+m.get(v+0x368,300)+m.get(v+0x4f6,4)) and
                m.get(v+0x2fe,1)==bytes([255]) and not m.word(v+0xdfc)
                and max(a+t for a,t in m.writes)==slot+0x4a80,"End of work and cleared selectors")
    m.actors()
    for kind,same,source in product((0,1,2,3),(0,1),(0,VIEW)):
        v = FIRST+0x3c80
        byte(m,ROSTER+0x308,kind)
        byte(m,CTX+36,5 if same else 3)
        m.put(ROSTER+0xd6e,bytes([99,98,97,96]))
        byte(m,ROSTER+0xd78,53)
        byte(m,ROSTER+0xd7a,55)
        data = bytes(range(72))
        m.put(VIEW,data)
        m.put(v+0x2f5,bytes([88])*8)
        ret = m.call(16726,FIRST,source,stubs=m.setup,allow=((CTX+0x2dc3,0x80),(v,0xe00)))
        require(ret==int(bool(source)) and len(m.events_of(2578))==int(kind==2 and source!=0),
                "Roster permission lookup")
        if not source:
            require(not m.writes,"No read from a missing entry")
            continue
        first = 56 if kind==2 else 52
        suffix = bytes([99,98,97,96]) if kind==2 and same else bytes([88])*4
        require(m.get(CTX+0x2dc3,24)==data[:24] and m.get(CTX+0x2ddc,14)==data[24:38]
                and m.get(CTX+0x2dea,12)==data[40:52] and m.get(CTX+0x2e38,2)==data[70:72]
                and m.get(v+0x2f5,8)==data[first:first+4]+suffix and m.get(v+0x2fd,2)==bytes([38,53])
                and m.get(v+0x2eb,1)==bytes([55]) and m.get(v+0x4e0,5)==data[60:65],"Selected roster bytes and local-only supplement")

def admit(m):
    r = m.r
    v = SLOTS
    allow = ((MAN,228),(m.count,4))+tuple((p,0x4a80) for p in v)+tuple((context(p),0x3100) for p in v)
    for mode,total,bits,owned,reuse,fail in product(range(4),(0,1,2),range(4),(0,1),(0,1,3),(0,1,2,3)):
        m.actors()
        pair = [p if reuse&(1<<i) else 0 for i,p in enumerate(v)]
        m.manager(*pair)
        byte(m,MAN+17,0)
        m.put(m.count,u32(0x55555555))
        m.put(ROSTER+0x308,bytes([mode,total,5 if bits&1 else 3,5 if bits&2 else 3]))
        byte(m,ROSTER+47,5 if owned else 1)
        for i in range(2):
            src = ROSTER+0x238+104*i
            m.put(src,bytes([36+i])*24)
            byte(m,src+33,i)
            m.put(src+46,h16(0))
        def allocate(cpu,a,b,c,d):
            t = len(cpu.events_of(17032))-1
            require((a,b)==(0x4a80,16),"Size and alignment")
            return 0 if fail&(1<<t) else v[cpu.get(MAN+17,1)[0]]
        ret = m.call(13731,MAN,5,HUNTER,stubs={**m.setup,r[17032]:allocate},allow=allow)
        good = []
        n = 0
        for i in range(total):
            if not bits&(1<<i) or mode<2 and i and not pair[0]:
                continue
            j = len(good)
            if not pair[j]:
                n += 1
                if fail&(1<<(n-1)):
                    continue
                pair[j] = v[j]
            good.append(i)
        require(m.get(MAN+36,8)==words(*pair) and len(m.events_of(17032))==n and
                m.get(MAN+17,1)==bytes([len(good)]) and len(m.events_of(1822))==len(good),
                "Filter by owner before insertion, keep holes and handle failure")
        require((m.word(m.count)==len(good) and ret==len(good)) if total else
                (m.word(m.count)==0x55555555 and not m.writes),"Zero records leave the previous mirror alone")
        for j,i in enumerate(good):
            p = pair[j]
            w = p+0x3c80
            ctx = context(p)
            flags = (owned,1,0) if mode==2 else (1,1-j,0 if mode<2 and not pair[1] else 1+j)
            require(m.get(ctx+36,2)==bytes([5,j]) and m.word(w+0xdfc)==HUNTER
                    and m.get(ctx+0x2dc3,24)==bytes([36+i])*24 and
                    m.get(w+0xb29,2)+m.get(w+0x7c9,1)==bytes(flags) and
                    m.events_of(13706)[j]==(MAN,j,12,44 if i else 35),"Ordinal, selected record and owner")

    for state,code,value in product((0,1,2,5),(0,7),(0,1,31,0xffffffff)):
        m.actors()
        m.manager(FIRST)
        byte(m,MAN+17,0)
        m.put(ROSTER+0x308,bytes([1,1,5]))
        src = ROSTER+0x238
        m.put(src+32,bytes([17,1]))
        m.put(src+46,h16(code))
        bank = MAN+44
        m.put(bank+52,bytes([state])*4)
        m.put(bank+72,words(22,23,24,25))
        controls = {**m.setup,r[4296]:lambda cpu,a,b,c,d:value if b else 12}
        m.call(13731,MAN,5,HUNTER,stubs=controls,allow=allow)
        ok = 1<=value<2**31
        open_slot = state<2
        expected = (12 if code else 44,value if ok else 23,31,17) if open_slot else (22,23,24,25)
        next_state = (2,2 if ok else state,2,2) if open_slot else (state,)*4
        require(m.get(bank+72,16)==words(*expected) and m.get(bank+52,4)==bytes(next_state)
                and len(m.events_of(4296))==1+bool(code),"Input availability and existing handles")

def detach(m):
    for a,b in product(range(-1,8),repeat=2):
        pair = [v if t>=0 else 0 for v,t in zip(SLOTS,(a,b))]
        m.manager(*pair)
        expected = []
        saved = []
        for i,(v,t) in enumerate(zip(SLOTS,(a,b))):
            m.put(v+4,u32(0xf00+max(0,t)))
            for n in (0,4,8,12,32,36,40,44,48,88):
                slot = MAN+44+92*i+n
                handle = VIEW+92*i+n
                m.put(slot,u32(handle))
                if t==3 and (n<=12 or n==88):
                    expected.append(handle)
                    saved.append((slot,0))
                else:
                    saved.append((slot,handle))
        m.call(13729,MAN,stubs=m.stubs_for(13676,21153),allow=((MAN,228),))
        end = [v if t in (1,2) else 0 for v,t in zip(SLOTS,(a,b))]
        require(m.get(MAN+36,8)==words(*end) and m.get(MAN+17,1)==bytes([sum(map(bool,end))])
                and len(m.events_of(13676))==sum(map(bool,pair)) and
                [e[0] for e in m.events_of(21153)]==expected and all(m.word(u)==val for u,val in saved),
                "Release five references in state three and detach all but one and two")


def mode(m):
    r = m.r
    m.actors()
    def lane(p):
        q = context(p)
        return p+4,q+0x344,q+0x116c,q+0x1f94
    for status,enabled,alive,choice in product((0,0xffff),(0,1,9),(0,VIEW),range(4)):
        p = FIRST
        w = p+0x3c80
        for loc in lane(p):
            m.put(loc,u32(status))
        m.call(16729,p,enabled,allow=tuple((x,4) for x in lane(p)))
        require(all(m.word(x)==(status&~1024|bool(enabled)*1024) for x in lane(p)),"Four related flags")
        m.put(w+0x7d0,h16(status))
        m.call(17028,p,enabled,allow=((w+0x7d0,2),))
        require(m.get(w+0x7d0,2)==h16(status|enabled),"Halfword merge")
        m.call(16728,p,choice,allow=((w+0xb1c,1),))
        require(m.get(w+0xb1c,1)==bytes([choice]),"Byte assignment")
        m.put(w+0x1f0,u32(alive))
        byte(m,w+0xae8,7)
        byte(m,w+0x50e,1)
        m.call(16762,p,choice,stubs={r[5635]:const(enabled)},allow=((w,0xe00),))
        n = 1+choice if alive and enabled and choice<2 else 7
        require(m.get(w+0xae8,1)==bytes([n]) and m.get(w+0x50e,1)==bytes(1),"Two selections clear request")
        m.put(w+0xc84,u32(0xf81ff007))
        m.put(w+0xc64,f32(4.0))
        m.put(w+0xc40,h16(7))
        m.call(16750,p,allow=((w,0xe00),))
        require(m.get(w+0x7d0,2)==h16(status|enabled|17) and m.word(w+0xc84)==0x181ff007
                and not any(m.get(w+0xc64,4)+m.get(w+0xc40,2)+m.get(w+0xb1c,1)),"Reset and high-bit clear")
    for bits,gate,pending in product(range(4),(0,1),(0,1,2)):
        m.actors()
        pair = [p if bits&(1<<i) else 0 for i,p in enumerate(SLOTS)]
        m.manager(*pair)
        allow = []
        for p in SLOTS:
            w = p+0x3c80
            byte(m,w+0x7cd,gate)
            byte(m,w+0x50e,pending)
            for x in lane(p):
                m.put(x,u32(0x828))
                allow.append((x,4))
            allow.append((w,0xe00))
        for k in (13733,13735):
            m.call(k,MAN,71,stubs=m.stubs_for(16719),allow=tuple(allow))
            require([e[:3] for e in m.events_of(16719)]==[(p,62,1) for p in pair if p and k==13733 and not gate],
                    "Broadcast skips holes")
            for p in SLOTS:
                x = 0x828 if p not in pair else 0xc28 if k==13733 else 0x28
                require(all(m.word(loc)==x for loc in lane(p)),"Enable and disable across four positions")
        for i in (17002,17029):
            w = FIRST+0x3c80
            byte(m,w+0x50e,pending)
            m.call(i,FIRST,71,stubs=m.stubs_for(16719),allow=tuple(allow))
            require(m.get(w+0xb1c,1)==bytes([i==17002 and not gate]) and
                    m.get(w+0x50e,1)==bytes([0 if i==17002 and pending==1 else pending]),
                    "Optional request consumer and guarded mode assignment")

def tagged(m):
    r = m.r
    m.put(IDS,bytes(64))
    serial = QUEUE+0x2030
    for p,motion,room,seed in product(SLOTS,(0,1,72,0x301,0xffff),(0,79),(4,59999)):
        m.actors()
        m.call(17030,p,allow=((p,0x4a80),),stubs=m.setup)
        m.put(p+0x244,h16(motion))
        m.put(p+0x248,h16(0xdb3))
        byte(m,context(p)+39,room)
        m.put(serial,h16(seed))
        m.put(VIEW,bytes([101])*160)
        m.call(16796,p,VIEW,IDS,0,stack=(ITEMS,0,0,0,0),allow=((VIEW,152),(serial,2)))
        require(all(r[i] in m.trace for i in (19947,21195,"layer",19940)) and
                m.get(VIEW+102,10)==bytes([4,3])+words(p,motion) and m.word(VIEW+12)==p and
                m.get(VIEW+16,1)==bytes([3]) and m.get(VIEW+7,1)==bytes([room]) and
                m.get(VIEW+52,2)==m.get(serial,2)==h16((seed+1)%60000),
                "Typed actor and comparison key, live serial, motion value apart from owner")
    m.summary.pop(16796)


def survey(images):
    return measure(images,lookup,STARTS,Roster,(lifespan,actor,admit,detach,mode,tagged))
