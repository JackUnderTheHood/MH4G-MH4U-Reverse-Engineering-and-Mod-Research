"""Button transitions, stock input snapshot, multi-frame resolution and command consumers."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (3296,3558,3583,12222,13825,19347,19391,19416,19483,19484,19504,19510,19533,
          19605,19627,19650,19654,19722,19743,20146,21347)
ACT = ARENA+0x10000
BODY = ARENA+0x20000
WORK = ARENA+0x30000
VT = ARENA+0x40000
QUEST = ARENA+0x50000
DEVICE = ARENA+0x60000
MAN = ARENA+0x70000
TABLE = ARENA+0x80000
PEER = ARENA+0x90000
INPUT = BODY+0x3a0
FEED = DEVICE+0x30c
RESULT = BODY+0x3d4
HELD = BODY+0x3a0
EDGE = BODY+0x3a4
OPTIONS = 0x64


def lookup(images):
    rows = recover(images,{19391:(0,0x89c),19416:(0x1ec,0x1d8),19533:(0,0x30)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,((19416,0x84,3583),(19416,0x9c,24319),(19416,0xc4,1467),(19416,0x17c,13976),
                      (19416,0x1b0,4497),(19416,0x270,19202),(19416,0x29c,19510),(19416,0x2a8,19504),
                      (19416,0x2b4,19654),(19416,0x2c0,19650),(19416,0x33c,19722),(19416,0x464,19391),
                      (19416,0x4a0,13972),(19416,0x518,13972),(19416,0x560,3558),(19416,0x598,19627),
                      (19416,0x5d0,19483),(19416,0x5f4,19532),(19416,0x618,19365),
                      (19391,0x3c0,19605),(19391,0x404,3558),(19391,0x864,19265),
                      (19605,0x90,19532),(19605,0x11c,19532),(19722,16,24320),(19722,40,24320),
                      (19510,36,21347),(19510,0x90,19237),(19510,0xc8,3583),(19504,16,12222),
                      (19504,36,13825),(19504,0xa0,3296),(19650,12,3296),(19650,0x140,19484),
                      (19650,0x1b0,19483),(19627,12,24314),(19627,0x5c,19743),(19627,0x10c,19347),
                      (19347,0x74,19309),(21347,16,21317),(21347,28,16499),(21347,96,15854)))
        r[20146] = tail(im,r[12222]+16)
        require(tail(im,r[19416]+0xe4)==r[4497] and val(19504,0x194)==val(19416,0x3c8)
                and val(19391,0x89c)==val(19416,0x3cc)==val(21347,0x70)==val(19510,0x1e4),
                "Common zero fill, quest and session sources")
        for key,i,n in (("manager",19416,0x3c8),("quest",19416,0x3cc),("status",19416,0x3d0),
                        ("device",19416,0x3d4),("masks",19416,0x3dc),("camera",19510,0x1d8),
                        ("mode",3296,20),("active",12222,24),("extra",20146,20)):
            r[key] = val(i,n)
    return rows

def word(m,p,x):
    m.put(p,u32(x&0xffffffff))


def byte(m,p,x):
    m.put(p,bytes([x&255]))


def mask(m,p,v):
    m.put(p,h16(v&65535))


def u16(m,p):
    return int.from_bytes(m.get(p,2),"little")


def single(m,p):
    return struct.unpack("<f",m.get(p,4))[0]


def words(m,p,n):
    return struct.unpack("<"+"I"*n,m.get(p,4*n))


class Buttons(Fixture):
    def __init__(self,img,reg,r):
        super().__init__(img,reg,r)
        self.globals(manager=MAN,device=DEVICE,status=PEER,camera=PEER,quest=QUEST)
        for k in ("active","extra","mode"):
            if r[k]>=self.after:
                self.data(r[k],8)
        self.session = MAN+(0xad4c if reg=="jpn" else 0xad50)
        require(struct.unpack("<8H",self.get(r["masks"],16))==(512,256,128,64,32,16,8,4),"Timer button order")
        word(self,ACT,VT)
        word(self,VT+152,r[21317])
        word(self,VT+192,r[15854])
        word(self,VT+132,r[16499])
        word(self,ACT+0xe30,BODY)
        word(self,ACT+0xa29c,WORK)
        self.put(ACT+20,f32(1))
        self.options(0,0,0)
        self.hooks = {r[24319]:const(1),**self.stubs_for(1467,13976,13972,15854,21317,24314)}
        self.reset()

    def options(self,mode,active,extra):
        self.bind(self.r["mode"],mode)
        self.bind(self.r["active"]+4,active)
        self.bind(self.r["extra"]+4,extra)

    def reset(self):
        self.put(BODY,bytes(0x880))
        self.put(WORK,bytes(0xb00))
        self.put(QUEST,bytes(0x118))
        self.put(MAN+0xad20,bytes(84))
        return ((INPUT,196),(WORK,0xb00))

    def buttons(self,hold,press):
        self.put(HELD,u32(hold)+u32(press))

KEYS = (512,256,128,64,32)
COMBOS = ((0x1a0,512),(0x120,8),(0x180,64),(0xc0,256),(0xa0,128))


def chord(keys):
    return next((v for mask,v in COMBOS if keys&mask==mask),0)


def singles(keys):
    return sum(v for mask,v in zip(KEYS,(4,1,32,16,2)) if keys&mask)


def resolve(m):
    for edge,old in product(range(0,1024,32),(0,2048)):
        m.reset()
        m.buttons(0,edge)
        word(m,INPUT+180,0xabd50000|old)
        m.call(19391,ACT,stubs=m.hooks,allow=((INPUT,196),))
        combo = chord(edge)
        expect = old|combo if combo else 0
        waiting = bool(edge and not combo)
        require(m.word(INPUT+180)==(0xabd50000|expect) and m.get(INPUT+178,1)==bytes([waiting]) and
                u16(m,INPUT+188)==(edge if waiting else 0) and u16(m,INPUT+190)==(edge&256 if waiting else 0)
                and single(m,INPUT+184)==2*waiting,"Immediate priority and pending state")
    for saved,edges,held,delay in product(range(0,1024,32),range(0,1024,32),(0,32),(1,2)):
        m.reset()
        m.buttons(held,edges)
        byte(m,INPUT+178,1)
        mask(m,INPUT+180,2048)
        m.put(INPUT+184,f32(delay))
        mask(m,INPUT+188,saved)
        m.call(19391,ACT,stubs=m.hooks,allow=((INPUT,196),))
        skip = delay==2 and not edges and held
        expected = 0 if skip else (singles(edges)|chord(saved|edges) if edges else singles(saved))
        require(u16(m,INPUT+180)==(2048|expected) and single(m,INPUT+184)==delay-1
                and m.get(INPUT+178,1)==bytes([bool(skip)]),"Pending resolution and adjacent combination")
    for held,edge,want in ((32,32,2),(96,32,2),(96,96,18),(96,64,16),(0x160,0x160,8)):
        m.reset()
        m.buttons(held,edge)
        m.call(19391,ACT,stubs=m.hooks,allow=((INPUT,196),))
        first = u16(m,INPUT+180)
        require(first==(8 if want==8 else 0),"Chord can precede single button resolution")
        if not first:
            word(m,EDGE,0)
            for i in range(2):
                m.call(19391,ACT,stubs=m.hooks,allow=((INPUT,196),))
        require(u16(m,INPUT+180)==want,"A with B held or newly pressed, X and A chord")

def flags(m):
    r = m.r
    for edge,hold,source,busy in product(range(0,1024,32),(0,8,32,64,128,0x1e8),(0,1),(0,1)):
        m.reset()
        m.buttons(hold,edge)
        word(m,WORK+232,busy)
        m.put(INPUT+136,f32(18))
        m.call(19391,ACT,stubs={r[21317]:const(source)},allow=((INPUT,196),))
        a,b,c = 0,0,2 if hold&64 else 4
        if hold&128:
            a |= 0x88020001
        if edge&64:
            a |= 0x1000098
            b |= 64
            c |= 0x400|(512 if hold&128 else 0)
        if edge&512:
            a |= 0x506000|(0 if hold&8 else 2)
        if edge&32:
            a |= 0x264
            b |= 0x80000181
            c |= 128
            if not busy:
                a |= 0x4000000 if source else 0x2000000
            if hold&128:
                b |= 0x14000000 if a&2 else 0x1e000000
        if edge&256:
            a |= 0x40000000
            b |= 1
        if hold&32:
            b |= 2
        if edge&128:
            c |= 0x2000
        if (hold&128 and chord(edge)==8) or chord(edge)==512:
            a |= 0xd8000
        elif chord(edge)==64:
            a |= 0x18000
        if hold&128 and hold&0x120==0x120:
            c |= 256
        require(words(m,RESULT,3)==(a,b,c) and len(m.events_of(21317))==int(bool(edge&32 and not busy)),
                "Three independent command words")
    for setting,key,body,kind,timer,raw in product((0,1,2),(0,1,0x8000),(0,1),(1,14),(0,1,16,17),
                                                  (0,1024,2048,4096,8192,0x3c00)):
        m.reset()
        byte(m,QUEST+OPTIONS+17,setting)
        byte(m,BODY+49,kind)
        byte(m,WORK+0x59d,body)
        m.put(INPUT+120,f32(timer))
        mask(m,INPUT+24,raw)
        m.buttons(0,key)
        m.call(19391,ACT,stubs=m.hooks,allow=((INPUT,196),))
        mapped = key==1 or key==0x8000 and setting==1
        directions = (1024 if raw else 0)|(2048 if raw&8192 else 4096 if raw&4096 else 0)
        directions |= 16384 if raw&1024 else 8192 if raw&2048 else 0
        require(m.word(EDGE)==(key|mapped) and bool(m.word(RESULT)&256)==mapped
                and m.word(RESULT+4)==directions+(512 if 0<timer<=16 else 0)
                and m.word(RESULT+16)==(0x20000000 if body and kind==1 else 0),
                "Secondary direction, option 17 remap, recent release and weapon-specific flag")

def inside(x,a,b):
    return (x-a)&65535<=(b-a)&65535


def directions(m):
    branches = (
        ((0xc000,0x238e,2),(0x5c72,0xc000,4),(0x238e,0x5c72,0.5)),
        ((0xeaab,0x4000,2),(0x4000,0x9555,4),(0x9555,0xeaab,1)),
        ((0xe000,0x2000,2),(0x6000,0xa000,4),(0xa000,0xe000,1),(0x2000,0x6000,0.5)))
    cuts = sorted({(x+j)&65535 for table in branches for row in table for x in row[:2] for j in (-1,0,1)})
    for kind,force,a in product((0,3,5,6,9,14),(49,50),cuts):
        m.reset()
        byte(m,BODY+49,kind)
        mask(m,BODY+0x3c0,a)
        mask(m,BODY+0x3c4,force)
        m.call(19605,ACT,allow=((RESULT,12),))
        table = branches[1 if kind in (3,9) else 2 if kind in (5,6) else 0]
        expected = 0 if force<50 else next(int(65536*w) for lo,hi,w in table if inside(a,lo,hi))
        require(words(m,RESULT,3)==(0x01000010,64|expected,0),"Roll sector priority on shared endpoints")
    r = m.r
    for stick,enabled,edge,angle in product((0,1),(0,1),(0,4,0x400),cuts):
        mask(m,BODY+0x3bc,edge)
        mask(m,BODY+0x3c0+2*stick,angle)
        for i in (19483,19484):
            out = m.call(i,ACT,stick,0xe000,0x2000,stubs={r[21317]:const(enabled)})
            gate = i==19483 or bool(edge&(0x3c if stick else 0x3c00))
            require(out==int(enabled and gate and inside(angle,0xe000,0x2000)) and
                    len(m.events_of(21317))==int(gate),"Raw circular test and optional direction edge")
    for slot,key in product(range(3),range(96)):
        m.put(RESULT+16,bytes(12))
        word(m,RESULT+16+slot*4,1<<(key%32))
        require(m.call(19533,ACT,key)==int(slot==key//32),"Logical command word and bit")
    for mode,raw,edge in product((0,1),(0,1),range(0,1024,32)):
        m.reset()
        word(m,BODY+0x3cc,mode*2048)
        word(m,WORK+232,raw)
        word(m,EDGE,edge)
        m.call(19654,ACT,allow=((BODY+0x3cc,4),))
        bits = (0x8000 if edge&32 else 0x4000 if edge&512 else 0)|(0x2000 if edge&64 else 0x1000 if edge&256 else 0)
        require(m.word(BODY+0x3cc)==(mode*2048|bits if raw or mode else 0),"Two independent modifier pairs")
    for mode,edge,held in product((0,1),range(16),range(16)):
        m.options(mode,0,0)
        m.reset()
        m.buttons(held<<10,edge<<10)
        m.call(19650,ACT,stubs=m.hooks,allow=((BODY+0x3cc,4),))
        def pair(k,a,b):
            return a if k&2 else b if k&1 else 0
        z = pair(edge,32,128)|pair(held,64,256)
        if not z:
            z = pair(edge>>2,2,8)|pair(held>>2,4,16)
        require(m.word(BODY+0x3cc)==(0 if mode else 512|z),"Held and edge direction precedence")
    m.options(0,0,0)

def service(m):
    r = m.r
    for mode,active,extra in product((0,1,8,9),(0,1,2),(0,1,2)):
        m.options(mode,active,extra)
        for value in (0,1,8,128):
            require(m.call(3296,value)==int(bool(value&mode)),"Service overlap")
        require(m.call(20146)==int(bool(extra)) and m.call(12222)==int(active==1 or extra!=0),
                "Two service states")
    m.options(0,0,0)
    m.reset()
    m.put(QUEST+OPTIONS,bytes(range(11,43)))
    for i in (*range(34),0xffffffff):
        require(m.call(3558,QUEST,i)==(11+i if i<32 else 0),"Bounded option read")
        for j in (i+11 if i<32 else 0,12):
            require(m.call(3583,QUEST,7,i,j)==int(i<32 and j==i+11),"Bounded option comparison")
    for code,n,bit in product((99,100,1450,1451),(8,9,13,18,19,20,127,255),(0,1)):
        m.put(MAN+0xad4c,u32(99)*2)
        m.put(MAN+0xad60,u32(0x40000000*(1-bit))*2)
        word(m,m.session,code)
        word(m,m.session+20,0x40000000*bit)
        byte(m,MAN+0xad20,n)
        ok = code==100 and n in (8,13,18) or code==1450 and 20<=n<=127 and bit
        require(m.call(13825,MAN)==int(ok),"Regional gate with adjacent opposite values")
    for enabled,obj,exclude,match,ready,allowed in product((0,1),repeat=6):
        byte(m,PEER+0xed5,enabled)
        word(m,ACT+0xe28,BODY)
        byte(m,BODY+0x14c,33 if match else 0)
        word(m,QUEST+0xc90,33)
        byte(m,BODY+0x7eec,ready)
        hooks = {r[21317]:const(ACT if obj else 0),r[16499]:const(exclude),r[15854]:const(allowed)}
        expect = enabled and obj and not exclude and match and ready and allowed
        require(m.call(21347,PEER,stubs=hooks)==int(expect),"Local object and area gates")
    byte(m,PEER+0xed5,0)
    for special,held,press,duration,timer,opt in product((0,1),(0,8),(0,8),(0,1,2,16,17),(0,1,2),(0,1)):
        m.reset()
        m.buttons(held,press)
        byte(m,QUEST+OPTIONS+18,opt)
        m.put(INPUT+136,f32(duration))
        m.put(INPUT+168,f32(timer))
        m.call(19510,ACT,stubs={r[21347]:const(special)},allow=((INPUT,196),))
        bits = 0
        t = timer
        if special:
            second = False
            if held and duration>16:
                bits,t = 0xa00,0
            elif not (held and duration>1) and timer:
                t -= 1
                if press or not t:
                    second = bool(press)
                    t = 0
                    bits = 1|(0x20000000 if opt==int(not press) else 0)
            if not t and not second and press:
                t = 12
        elif held and duration>16:
            bits = 0xa00
        elif not held and 0<duration<=16:
            bits = 1
        require((m.word(BODY+0x3cc),single(m,INPUT+168))==(bits,t),"Short release, long hold and second edge")

def consumers(m):
    r = m.r
    for kind,code,value in product((0,1,12),(0,11,145,146,147,151,152,164,165),(0,1)):
        m.reset()
        byte(m,BODY+0x371,kind)
        mask(m,BODY+0x372,code)
        m.put(WORK+56,f32(value))
        require(m.call(19722,ACT)==int(not kind and code in (164,165) and value),"Positive action timer")
        for slot in range(4):
            for turned,over in ((0,0),(1,0),(1,1)):
                hooks = {r[16499]:const(526 if turned else 52),r[19309]:const(over)}
                ok = not kind and (code==147 and slot in (1,2) or code in (145,146) and
                                  (slot!=2 or turned and over))
                require(m.call(19347,ACT,slot,stubs=hooks)==int(ok),"Three action codes and timed exception")
    for match,which,delay,blocked in product((0,1,2,3),(0,1,2),(0,1,2),(0,1)):
        m.reset()
        word(m,WORK+256,TABLE)
        for i in range(3):
            m.put(TABLE+22*i,bytes(22))
            byte(m,TABLE+22*i,0 if i==match else 1)
            mask(m,TABLE+22*i+2,49)
            mask(m,TABLE+22*i+6,32768 if delay else 0)
            mask(m,TABLE+22*i+14,16384 if delay==2 else 0)
            byte(m,WORK+266+i,i==which)
        byte(m,TABLE+66,255)
        m.put(WORK+0x140,f32(0 if blocked<1 else 1,1))
        require(m.call(19743,ACT,0,49)==int(match==which and not blocked and delay!=2),
                "Terminator, cache ordinal and two independent inhibit tests")
    for gate,action,flag,held,first,second in product((0,1),range(5),(0,1),(0,1),(0,1),(0,1)):
        allow = m.reset()
        word(m,RESULT,flag<<28)
        word(m,RESULT+8,4096)
        word(m,WORK+220,55)
        word(m,WORK+232,32+held*16)
        m.put(WORK+0x50c,bytes([first,second]))
        kind,code = [(0,0),(0,147),(4,12),(4,22),(4,24)][action]
        byte(m,BODY+0x371,kind)
        mask(m,BODY+0x372,code)
        m.call(19627,ACT,stubs={r[24314]:const(gate)},allow=allow)
        expected = action==1 and not first and not second
        if gate:
            expected = action<=1 and (flag or expected)
        require(m.word(WORK+232)==32+16*expected and m.word(WORK+224)==55*gate,
                "Action exclusions, edge latch and earlier word")
    for service,slot,mark,kind in product(range(4),range(4),range(3),range(5)):
        allow = m.reset()
        m.options(service==1,service==2,service==3)
        m.put(INPUT,bytes([5])*196)
        if slot:
            byte(m,WORK+0x9db+slot,1)
        word(m,WORK+232,512*(mark==1))
        if mark==2:
            word(m,m.session,100)
            byte(m,MAN+0xad20,8)
        group,code = [(0,0),(0,151),(0,152),(12,11),(12,12)][kind]
        byte(m,BODY+0x371,group)
        mask(m,BODY+0x372,code)
        ans = m.call(19504,ACT,INPUT,allow=allow)
        skip = service or slot or mark or kind in (1,2,3)
        expected = int(bool(skip))
        require(ans==expected and (not any(m.get(INPUT,24)))==bool(skip) and
                u16(m,INPUT+36)==(0 if mark==2 else 1285) and
                m.get(INPUT+102,8)==(bytes(6)+bytes([5 if service else 0,0]) if skip else bytes([5])*8),
                "Partial flush and timer exception")
    m.options(0,0,0)

def cycle(m):
    r = m.r
    def frame(held,edge,mode=0,permit=1,screen=0,pause=0):
        mask(m,FEED,held)
        mask(m,FEED+4,edge)
        mask(m,FEED+18,0x2345)
        mask(m,FEED+32,0x3864)
        m.call(19416,ACT,mode,stubs={**m.hooks,r[24319]:const(permit),r[13972]:const(screen),
                                     r[13976]:const(pause)},allow=((INPUT,196),(WORK,0xb00)))
    for held,edge,expected in ((32,32,2),(96,32,2),(96,96,18),(96,64,16),(0x160,0x160,8)):
        m.reset()
        frame(held,edge)
        require(m.word(HELD)==held and m.word(EDGE)==edge and u16(m,HELD+8)==held and
                u16(m,HELD+12)==edge and r[19391] in m.trace,"Physical input to request")
        require(u16(m,INPUT+180)==(8 if expected==8 else 0) and
                bool(m.word(RESULT)&16)==bool(edge&64),"Immediate roll and resolved B bit are distinct")
        if expected!=8:
            frame(held,0)
            require(not u16(m,INPUT+180),"One tick of continued holding")
            frame(held,0)
            require(u16(m,INPUT+180)==expected,"Three snapshots into a resolved pair")
    for a,b in ((32,256),(256,32),(32,64),(64,32),(128,32),(128,256)):
        m.reset()
        frame(a,a)
        frame(a|b,b)
        require(u16(m,INPUT+180)==(singles(b)|chord(a|b)) and m.get(INPUT+178,1)==bytes(1),
                "Only the second edge contributes a single on a fresh combination")
    for pressed,restrict,gate,pause in product((0,32,64,96,0x120,0x3e0),(0,1),(0,1,2),(0,1)):
        m.reset()
        m.put(INPUT,bytes([123])*196)
        m.put(INPUT+102,bytes(8))
        word(m,INPUT+48,0x88300)
        m.put(INPUT+84,struct.pack("<4I",1,2,3,5))
        m.put(INPUT+184,f32(1))
        m.put(HELD+12,h16(17))
        if gate==2:
            m.put(WORK+0x13c,f32(1))
        byte(m,WORK+0x588,restrict)
        frame(pressed,pressed,permit=gate!=1,pause=pause)
        if gate==2:
            require(not any(m.get(INPUT,196)) and r[19391] not in m.trace,"Whole snapshot clear")
        elif gate==1:
            require(m.word(INPUT+44)==0x88300 and words(m,INPUT+68,4)==(1,2,3,5) and
                    not any(m.get(RESULT,16)) and r[19391] not in m.trace,"History before owner refusal")
        elif pause:
            require(not m.word(HELD) and not m.word(EDGE) and u16(m,INPUT+26)==0x2345 and
                    u16(m,INPUT+32)==0x3864 and r[19391] in m.trace,"Pause retains selected non-button lanes")
        else:
            x = pressed&0x94 if restrict else pressed
            require(words(m,HELD,2)==(x,x) and u16(m,INPUT+14)==(17&0x94 if restrict else 17)
                    and words(m,INPUT+68,4)==(1,2,3,5),"Filtered input, previous edge and prior command bank")
    for k,msk in enumerate((512,256,128,64,32,16,8,4)):
        m.reset()
        p = INPUT+112+4*k
        q = INPUT+102+k
        frame(msk,msk)
        require(single(m,p)==1 and m.get(q,1)==bytes([1]),"Held onset")
        frame(msk,0)
        require(single(m,p)==2,"Held duration")
        m.put(p,f32(999))
        frame(msk,0)
        require(single(m,p)==999,"Hold cap")
        frame(0,0)
        require(single(m,p)==999 and m.get(q,1)==bytes(1),"Release still has duration")
        frame(0,0)
        require(not single(m,p),"Inactive tick clears time")
    for held,pressed,block in product((0,32,128),(0,32,64,256,512),(0,1)):
        m.reset()
        m.buttons(held,pressed)
        word(m,RESULT,0x1000)
        frame(1,1,mode=1,screen=block)
        require(words(m,HELD,2)==(held,pressed) and bool(m.word(RESULT)&4096)==(not block)
                and bool(m.word(RESULT)&16)==(pressed==64)
                and bool(m.word(RESULT)&2)==(pressed==512 and not block),"Use an existing snapshot and late veto")


def survey(images):
    return measure(images,lookup,STARTS,Buttons,(resolve,flags,directions,service,consumers,cycle))
