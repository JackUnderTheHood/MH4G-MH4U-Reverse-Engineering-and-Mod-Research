"""Battle HUD entry and roster routing, with controlled service and queue endpoints."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (1826,11741,19296,19752,20111,20197,20203,20269,21308,24522,24674)
ACT = ARENA+0x10000
BODY = ARENA+0x20000
WORK = ARENA+0x30000
CAM = ARENA+0x40000
QUEST = ARENA+0x50000
HUNTERS = ARENA+0x60000
CATS = ARENA+0x70000
ITEMS = ARENA+0x80000
NODES = ARENA+0x90000
HANDS = ARENA+0xa0000
TABLE = ARENA+0xb0000
FLAGS = ARENA+0xc0000
TRIGGER = ARENA+0xd0000
MAN = ARENA+0xe0000
TICK = ARENA+0xf0000
WHO = tuple(ACT+i*0x2000 for i in range(4))
PAIR = ACT+0x8000,ACT+0xa000
SPECIAL = (20177,20175,20083,20130,20223,11129,20201,20174,20221)


def lookup(images):
    rows = recover(images,{20111:(0xb0,0x700)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(20111,o,i) for o,i in (
            (28,21308),(48,13972),(72,24522),(104,18921),(120,18936),(236,20204),(0x164,10698),
            (0x180,19110),(0x1d0,20177),(0x1dc,20175),(0x1e8,20083),(0x23c,20203),(0x248,20197),
            (0x280,13734),(0x290,1826),(0x2ac,20256),(0x2dc,24314),(0x32c,19296),(0x344,20117),
            (0x400,20115),(0x41c,11741),(0x45c,1467),(0x48c,20130),(0x4a0,20223),(0x4b4,11129),
            (0x5b8,20201),(0x5c8,20174),(0x644,20269),(0x660,24320),(0x6a8,19752),(0x730,20221))])
        targets(im,r,[(20203,20,24674),(20203,32,19092),(19092,60,24319),(20203,44,19296),(20203,88,13734),
                      (20203,128,1826),(20203,208,19110),(20197,68,13734),(20197,120,19296),
                      (11741,68,20146),(19752,8,24315),(20269,0x128,20207),(20269,0xac,18947)])
        require(tail(im,r[20111]+0x7c4)==r[20269] and tail(im,r[20111]+0xac)==r[18936],
                "Final widget group and early order route")
        for k,n in dict(hud=0x7c8,camera=0x7cc,man=0x7d0,window=0x7d4,quest=0x7d8,hunters=0x7dc,
                        masks=0x7e0,widgets=0x7e4,labels=0x7e8,icons=0x7ec,cats=0x7f0,phase=0x7f4,
                        tick=0x7fc,groups=0x800).items():
            r[k] = val(20111,n)
        r["bank"] = val(20197,0x11c)
        r["ids"] = val(20197,0x10c)
        r["lock"] = val(11741,92)
        r["extra"] = val(20146,20)
        require(val(20203,0x184)==val(20197,0x110)==r["hud"] and val(20269,0x17c)==r["groups"]
                and val(20203,0x18c)==r["cats"] and val(20203,0x190)==val(21308,44)==r["quest"],
                "HUD, roster, quest and group table")
    return rows

def byte(m,p,x):
    m.put(p,bytes([x&255]))


def word(m,p,x):
    m.put(p,u32(x&0xffffffff))


def mask(m,p,v):
    m.put(p,h16(v&65535))


def state(p):
    return BODY+p-ACT


def handle(i):
    return HANDS+32*i


def node(i):
    return NODES+128*i


class Battle(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.hud = r["hud"]
        self.slots = self.hud+0x27f
        self.groups = r["groups"]
        self.globals(camera=CAM,man=MAN,quest=QUEST,hunters=HUNTERS,cats=CATS,phase=FLAGS,tick=TICK)
        for k,span in (("hud",0x400),("lock",40),("extra",8),("bank",32),("widgets",28),
                       ("icons",32),("window",16),("groups",0x108)):
            base = r[k]
            if base+span>self.after:
                self.data(max(self.after,base),base+span-max(self.after,base))
        for k,seq in (("masks",(0,1,2,4)),("ids",(0,1,2,3)),("labels",(0,3))):
            require(self.get(r[k],4*len(seq)+4)==b"".join(u32(i) for i in (*seq,0xffffffff)),
                    "Index list and end marker")
        page = self.hud&~4095
        require(page>=self.end,"Isolated HUD data page")
        if page<self.after:
            self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.bind(self.hud,ACT)
        word(self,ACT+0xa29c,WORK)
        for i,p in enumerate(WHO+PAIR):
            word(self,p+(0xe30 if i<4 else 0xe28),state(p))
        for i in range(4):
            self.bind(r["bank"]+4*i,ITEMS+4*i)
        self.local = 0
        def permit(cpu,a,b,c,d):
            return int(a==WHO[cpu.local])
        self.ctrl = {r[24319]:permit,**self.stubs_for(18921,18936,18947,20207)}
        self.need = {**self.ctrl,**self.stubs_for(*SPECIAL,20117,20256,20115,10698,1467,11741,20204,24314)}
        self.init()

    def raw(self,base,content):
        require(self.end<=base<base+len(content)<=min(ARENA,self.hud+0x20000),"HUD data only")
        self.uc.mem_write(base,content)

    def init(self):
        r = self.r
        for k in (r["lock"]+4,r["lock"]+28,r["extra"]+4):
            self.bind(k,0)
        self.put(QUEST,bytes(0xe00))
        self.put(CAM,bytes(0x1800))
        self.put(WORK,bytes(0x1000))
        self.put(BODY,bytes(0xb000))
        word(self,MAN+0xad4c,0)
        word(self,MAN+0xad50,0)
        self.raw(self.hud+4,bytes(0x300))
        for i in range(4):
            self.bind(self.groups+i*4,ITEMS+4*(4+i))
        for i in range(31):
            self.bind(self.groups+16+i*8,ITEMS+300+4*i)
            self.bind(self.groups+20+i*8,handle(i))
            self.put(handle(i),bytes(32))
            word(self,handle(i)+8,node(i))
            self.put(node(i),bytes(128))
        for k in ("icons","widgets"):
            for i in range(5):
                self.bind(r[k]+4*i,ITEMS+100+20*(k=="widgets")+4*i)
        for i in (0,12):
            self.bind(r["window"]+i,ITEMS+200+i)
        self.roster(0,1,0,(0,0))

    def roster(self,local,bits,active,owners):
        self.local = local
        byte(self,QUEST+47,local)
        word(self,HUNTERS+0xaa8,4)
        for i,p in enumerate(WHO):
            byte(self,state(p),int(bool(bits&1<<i)))
            byte(self,state(p)+51,i)
            word(self,HUNTERS+0xa98+4*i,p)
        for i,p in enumerate(PAIR):
            byte(self,state(p),int(bool(active&1<<i)))
            byte(self,state(p)+36,owners[i])
            word(self,CATS+36+4*i,p)

def roster(m):
    m.init()
    for n in (0,1,2,255):
        for p,k in ((ACT,19296),(PAIR[0],1826)):
            byte(m,state(p),n)
            require(m.call(k,p)==int(bool(n)),"Actor availability by the corresponding state")
        m.put(TABLE,bytes([99])*8)
        m.call(24674,TABLE,0x200+n,allow=((TABLE,4),))
        require(m.get(TABLE,8)==bytes([n])*4+bytes([99])*4,"Low byte fill of one word")
    for local,hunters,cats,owners in product(range(4),range(16),range(4),
                                           ((0,1),(2,3),(3,0),(0,0),(1,1),(2,2),(3,3),(255,255))):
        m.roster(local,hunters,cats,owners)
        m.call(20203,stubs=m.ctrl,allow=((m.slots,4),))
        data = []
        if hunters&1<<local:
            for i in (local,*[j for j in range(4) if j!=local]):
                if hunters&1<<i:
                    data.append(i)
                    data.extend(16+j for j in (0,1) if cats&1<<j and owners[j]==i)
        expect = bytes((data+[255]*4)[:4])
        require(m.get(m.slots,4)==expect,"Local hunter first, owned companions, other hunters, four positions")
        m.call(20197,stubs=m.ctrl)
        require([x[:2] for x in m.events_of(18921)]==[(ITEMS+4*j,int(j<min(4,len(data)))) for j in range(4)],
                "Only occupied layout rows")
    for enabled,absent in product((0,1),(0,1)):
        m.roster(1,15,3,(1,0))
        byte(m,QUEST+90,enabled)
        if absent:
            word(m,CATS+36,0)
            word(m,HUNTERS+0xa98,0)
        m.call(20203,stubs=m.ctrl,allow=((m.slots,4),))
        expected = [255]*4 if enabled else [1,2,3,255] if absent else [1,16,0,17]
        require(m.get(m.slots,4)==bytes(expected),"Disabled manager and missing pointers")
    m.init()

def gates(m):
    r = m.r
    m.init()
    for mode,v,lock,part,fallback in product(range(4),(0,ACT),(0,1,2),(0,1,8,16),(0,1)):
        byte(m,QUEST+43,mode)
        word(m,CAM+0xe0c,v)
        m.bind(r["lock"]+4,lock)
        m.bind(r["lock"]+28,part<<16)
        m.bind(r["extra"]+4,fallback)
        require(m.call(21308,CAM)==int(bool(v or mode not in (1,2))),"Two modes require a source")
        expect = bool(lock or part&15 or fallback)
        for ptr in (ACT,0):
            require(m.call(11741,ptr)==int(expect and (not ptr or mode in (1,2))),"Special session restriction")
    for flags in range(16):
        for j,n in enumerate((0x112b,0x1203,0x15a4,0x1645)):
            byte(m,CAM+n,bool(flags&1<<j))
        require(m.call(24522,CAM)==int(bool(flags)),"Four suppression bytes")
    for mode,k,key in product(range(4),range(5),(57,58,59)):
        byte(m,QUEST+43,mode)
        m.put(BODY+0x2f8,bytes(5))
        byte(m,BODY+0x2f8+k,key)
        require(m.call(19752,ACT)==(7 if key==58 and k<4 else 10),"Capacity from body key 58")
    m.init()

def groups(m):
    r = m.r
    m.init()
    for index,count,show,occupied,present in product(range(4),(0,1,3),(0,1),(0,1),(0,1)):
        header = ITEMS+4*(4+index) if present else 0
        m.bind(m.groups+4*index,header)
        ids = (1,8,9)
        m.put(TABLE,struct.pack("<6I",2,1,1,2,1,3))
        allow = []
        for i in ids:
            off = 36 if i==1 else 88
            word(m,node(i)+off,0x200|((1 if i==1 else 128)*(1-show)))
            word(m,handle(i)+12,TRIGGER+32*i if occupied else 0)
            byte(m,TRIGGER+32*i+18,5)
            allow.extend(((node(i)+off,4),(TRIGGER+32*i+18,1)))
        m.call(20269,index,TABLE,count,show,stubs=m.ctrl,allow=tuple(allow))
        toggle = [x[:2] for x in m.events_of(18921)]
        order = [x[:3] for x in m.events_of(18936)]
        require(toggle==([(header,show)] if header else []) and
                order==([(header,1,21 if index==3 else 24)] if header and show else []) and
                len(m.events_of(20207))==int(bool(header and show and index==3)),
                "Header request and group-specific order")
        expected = [] if occupied else [handle(i) for i in ids[:count]]
        require([x[1] for x in m.events_of(18947)]==expected,"Allocate only when a queue link is absent")
        for n,i in enumerate(ids):
            maskbit = 1 if i==1 else 128
            require(m.word(node(i)+(36 if i==1 else 88))==(512|maskbit*(show if n<count else 1-show))
                    and m.get(TRIGGER+32*i+18,1)==bytes([3 if occupied and n<count else 5]),
                    "Group member state and reuse")
    m.init()

def frame(m,stubs=None):
    m.call(20111,stubs={**m.need,**(stubs or {})},
           allow=((m.hud+296,1),(m.slots,4),(m.hud+436,8),(NODES,4096),(TRIGGER,4096)))


def panels(m):
    r = m.r
    m.init()
    for mode,visible,block,kind in product(range(4),(0,1),(0,1),(0,1,2)):
        byte(m,QUEST+43,mode)
        word(m,CAM+0xe0c,visible)
        byte(m,CAM+0x112b,block)
        byte(m,WORK+0x980,int(kind>0))
        m.raw(m.hud+69,bytes([80 if kind==2 else 0]))
        word(m,MAN+(0xad4c if m.region=="jpn" else 0xad50),100)
        frame(m)
        active = visible or mode not in (1,2)
        custom = active and not block and kind==1
        require(len(m.events_of(20204))==int(custom) and
                [e[:3] for e in m.events_of(18936)]==
                ([(ITEMS+200+i,1,27) for i in (0,12)] if active and not custom else [])
                and not m.events_of(20083),"Early suppression, special request and hidden pair")
    m.init()
    for layout,restricted,state,popup,dismiss,weapon in product((0,1,2),(0,1),(0,1),(0,1),(0,1),(0,1)):
        m.roster(0,15,3,(0,1))
        m.raw(m.hud+446,bytes([popup]))
        m.raw(m.hud+453,bytes([dismiss]))
        stubs = {r[20115]:const(layout),r[1467]:const(state),r[11741]:const(restricted),r[24314]:const(weapon)}
        frame(m,stubs)
        show = layout!=1 and not (layout==0 and restricted) and not state and not popup and not dismiss
        require(len(m.events_of(20130))==int(show) and len(m.events_of(20223))==len(m.events_of(11129))==int(not show)
                and len(m.events_of(20201))==len(m.events_of(20174))==1-restricted,
                "Separate panel activation and restricted update branches")
        require([e[:2] for e in m.events_of(20117)]==[(WHO[0],0),(WHO[1],2)] and
                [e[:3] for e in m.events_of(20256)]==[(PAIR[0],1,0),(PAIR[1],3,1)],"Dispatch by row and native ID")
        require([e[1] for e in m.events_of(18921) if e[0]==ITEMS+136]==[1-weapon] and
                [e[1] for e in m.events_of(18921) if ITEMS+100<=e[0]<ITEMS+120]==[1,1]+[0]*5*restricted,
                "Weapon case and five icon suppression calls")
        calls = [x[0] for x in m.events]
        require(calls.index(r[20177])<calls.index(r[20175])<calls.index(r[20083])<calls.index(r[20117])
                and m.trace.count(r[20269])==3,"Weapon, other panel, HP, roster, groups")
    m.init()

def fill(m):
    r = m.r
    m.init()
    for a,b,block,step in product((0,1,4),(0,2),range(4),(0.5,3)):
        m.raw(m.hud+0x1b4,f32(a,b))
        m.put(WORK+0x2d0,f32(block&1,block&2))
        m.put(TICK+92,f32(step))
        frame(m)
        expect = (a if block&1 else max(a-step,0),b if block&2 else max(b-step,0))
        require(m.get(m.hud+0x1b4,8)==f32(*expect),"Two independent timers and lower clamp")
    for kind,code,first,second,value,skill in product((0,7),(163,164,165,166),(0,5,12),(0,8),(-1,0,7,8,10,11,255),(0,1)):
        byte(m,BODY+0x371,kind)
        mask(m,BODY+0x372,code)
        m.put(WORK+0x33c,bytes([first,second]))
        mask(m,WORK+0x9da,value)
        byte(m,BODY+0x2f8,58*skill)
        for j in (9,13):
            m.put(node(j)+40,f32(-7))
        frame(m)
        cap = 7 if skill else 10
        u = bool(kind==7 and first and second)
        v = not kind and code in (164,165) and value!=255 and value<=cap
        require(m.get(node(9)+40,4)==f32(first/second if u else -7) and
                m.get(node(13)+40,4)==f32(value/cap if v else -7) and
                [e[1] for e in m.events_of(18921) if e[0] in (ITEMS+16,ITEMS+20)]==[int(u),int(v)],
                "Action groups and raw ratios, including positive overflow and negative signed input")
    for value,delay,bound in product((-1,0,1,50,100,125),(-1,0,1),(0,1)):
        mask(m,WORK+0x29a,value)
        m.put(WORK+0x29c,f32(delay))
        m.put(node(30)+40,f32(-7))
        word(m,handle(30)+12,TRIGGER if bound else 0)
        byte(m,TRIGGER+18,0)
        frame(m)
        ready = value>0 and delay<=0
        expected = value*struct.unpack("<f",f32(0.01))[0] if ready else -7
        require(m.get(node(30)+40,4)==f32(expected) and
                [e[1] for e in m.events_of(18921) if e[0]==ITEMS+28]==[int(ready)]
                and m.get(TRIGGER+18,1)==bytes([3 if bound else 0]),"Last group timing and existing link")
    m.init()


def survey(images):
    return measure(images,lookup,STARTS,Battle,(roster,gates,groups,panels,fill))
