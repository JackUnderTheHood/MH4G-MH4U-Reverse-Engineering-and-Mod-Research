"""Follow a synthetic composite request through stock type checks, attachment and registration."""
from __future__ import annotations

from itertools import product
import math
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover,targets
from native_index import require
from replay_native import ARENA,h16,u32
from stock_flow import REGIONS,BASE

MAN = ARENA+0x4000
SERVICE = MAN+0x2000
GROUP = MAN+0x4000
SESSION = MAN+0x8000
SLOT = MAN+0xA000
O = ARENA+0x18000
P = ARENA+0x20000
T = ARENA+0x28000
REQ = ARENA+0x38000
EFL = ARENA+0x3A000
DATA = ARENA+0x3C000
ROWS = ARENA+0x40000
STORE = ARENA+0x50000
PARTS = ARENA+0x60000
MEMBERS = ARENA+0x80000
DRIVER = ARENA+0xA0000
POOL = ARENA+0xB0000
GET,RELEASE,KIND,ALLOC,REMOVE = (BASE+0x30+4*i for i in range(5))
FULL = 0xFFFFFFFF
ZERO = bytes(12)
UNIT = struct.pack("<3f",1,1,1)
IDENTITY = struct.pack("<16f",*(int(i%5==0) for i in range(16)))


def lookup(images):
    rows = recover(images,{21443:(0,0x1E8),21427:(0,68),21511:(0,0xB8),21408:(0,28),
                           22251:(0,0x124),19138:(0,0x88),22233:(0,0x7C),22248:(0,20),
                           19122:(0,0x60),21515:(0,0xBC)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,off):
            return load_word(im,r[i]+off)
        r["create"] = r[21515]+0xD4
        matches = [im.find(u32(r["create"])),im.rfind(u32(r["create"]))]
        require(matches[0]==matches[1] and matches[0]>96 and matches[0]%4==0,"Unique manager service")
        r["manager"] = BASE+matches[0]-96
        r["vtable"] = val(22251,0x124)
        r["predicate"] = load_word(im,val(21511,0xC4))
        require(tail(im,r["create"]+28)==r[22251],"Allocation tail")
        for delta,i in ((0x48,19157),(0x58,19127),(0x6C,"setup"),(0x70,19149),(0x7C,19120),
                        (0x80,19148),(0xD0,19126),(0xD4,19130),(0xDC,"allow")):
            r[i] = val("vtable",delta)
        require(r["setup"]+80==r[19122],"Effect override prefix")
        targets(im,r,(("create",12,22252),(22252,16,173),(22251,4,19159),(22251,16,5033),
                      (22251,0x15C,21408),(19159,4,2685),(19159,32,19125),(19125,0xB8,19042),
                      (2685,4,14247),(2685,100,2673),(21443,80,24319),(21443,188,21475),
                      (21443,208,21455),(21443,236,21453),(21443,0x124,21409),(21443,0x16C,21484),
                      (21409,0xF4,19131),(21409,0x100,21153),(21409,0x11C,14245),(21409,0x1B4,12557),
                      (21427,0xA0,19131),(21427,0xC4,12557),(12557,156,12546),(12546,44,12547),
                      (21484,60,22244),(22244,12,19139),(19127,144,19140),(19122,48,2667),
                      (19122,56,19123),(2667,28,21153),(2667,200,21152),(19126,60,19138),
                      (19126,76,19135),(19126,0x1AC,19140),(19148,8,2681),(22233,48,2682),
                      (19149,32,19129),(19120,32,19129),(14245,76,24703),(14245,112,24695)))
        r["retain"] = tail(im,r[21152]+12)
        require(r[19139]+24==r[19140] and val(19125,0xF8)==val(21427,0xD4)==val("allow",0x80)
                and val(21409,0x20C)==val(21153,24) and val(21409,0x218)==val(21427,0xD8)
                and val(21511,0xBC)==val(22251,0x12C),"Service identities")
    return rows


class Owner(Batch):
    """Only the managers, type descriptor, storage, vector constants and service results are staged."""
    def __init__(self,im,reg,r):
        super().__init__(im,reg)
        self.im,self.reg,self.r = im,reg,r
        self.pages = set()
        self.want = True
        self.room = True
        for name,off,ptr in ((21409,0x20C,SERVICE),(21409,0x218,GROUP),(21443,0x1E8,SESSION),
                             (19125,0xF8,MAN),(2673,0x250,DRIVER),(173,24,POOL)):
            address = self.val(name,off)
            if address<BASE+len(im):
                self.bind(address,ptr)
            else:
                self.inject(address,u32(ptr))
        self.inject(self.val(21511,0xBC),ZERO+bytes(4))
        self.inject(self.val(21511,0xC0),UNIT+bytes(4))
        self.inject(self.val(2673,0x258),IDENTITY)
        self.inject(self.val(22251,0x138),u32(0))
        self.inject(self.val(19127,0xA4),u32(0)+u32(17))
        self.inject(self.val(22252,0x34),bytes(28)+u32(45))
        self.put(POOL,u32(POOL+128))
        self.put(POOL+128+36,u32(ALLOC))
        self.put(POOL+128+56,u32(REMOVE))
        self.put(SERVICE,u32(SERVICE+64))
        self.put(SERVICE+64+56,u32(GET))
        self.put(SERVICE+64+72,u32(RELEASE))
        self.put(MAN,u32(r["manager"]))
        self.put(P,u32(P+0x400))
        self.put(P+0x414,u32(KIND))
        self.put(P+0xE28,u32(T))
        self.put(P+0xE30,u32(T))
        self.put(P+0x3C78,u32(T))
        self.put(P+0x700,bytes(4)+u32(17))
        self.put(SESSION+0xC90,u32(9))
        self.put(T+9,b"\x09")
        self.put(T+0x14C,b"\x09")
        self.put(EFL+72,u32(4))
        self.put(EFL+100,u32(50)+u32(DATA))
        self.put(EFL+112,u32(ROWS))
        self.handlers = {GET:self.get_efl,RELEASE:self.drop,KIND:self.parent_type,ALLOC:self.allocate}
        self.clear()

    def val(self,i,off):
        return load_word(self.im,self.r[i]+off)

    def inject(self,ptr,v):
        require(BASE+len(self.im)<=ptr and ptr+len(v)<=0x1200000,"Fixture constant")
        for page in range(ptr&~4095,ptr+len(v),4096):
            if page not in self.pages:
                self.uc.mem_map(page,4096,self.lib.UC_PROT_READ)
                self.pages.add(page)
        self.uc.mem_write(ptr,v)

    def clear(self,fill=0):
        self.put(O,bytes([fill])*680+b"edge")
        self.put(GROUP,bytes(0x1400))
        self.put(MAN+0x1F4,bytes(1028))
        self.put(EFL+72,u32(4))
        self.put(EFL+116,bytes(32))
        self.want = self.room = True
        self.lookups = []

    def call(self,i,*args,stack=(),extra=None):
        return self.run(i,self.r[i],*args,stack=stack,stubs={**self.handlers,**(extra or {})})

    def get_efl(self,m,manager,kind,p,mode):
        require(manager==SERVICE and kind==self.val(21409,0x210) and mode==1,"EFL request")
        self.lookups.append(p)
        return EFL if self.want else 0

    def drop(self,m,manager,p,*_):
        require(manager==SERVICE and p in (EFL,EFL+256),"Resource release")
        return 0

    def allocate(self,m,p,n,a,tag):
        require((p,n,a,tag)==(POOL,680,16,45),"Composite storage")
        return O if self.room else 0

    def parent_type(self,m,p,*_):
        require(p==P,"Parent type")
        return P+0x700

    def start(self,g=1,s=94,kind=3,area=9,idx=255):
        self.call(21511,REQ)
        self.put(REQ+6,h16(g)+h16(s))
        self.put(REQ+90,bytes([kind]))
        self.put(REQ+92,u32(P)+u32(idx))
        self.put(T+0x14C,bytes([area]))
        self.put(T+9,bytes([area]))


def constructs(m):
    r = m.r
    for fill in (0,71,255):
        m.put(REQ,bytes([fill])*112)
        require(m.call(21511,REQ)==REQ and m.word(REQ)==m.val(21511,0xC4) and
                m.get(REQ+4,6)==bytes([255,fill])+bytes(4) and
                m.get(REQ+12,24)==u32(0)+u32(FULL)*2+bytes(8)+u32(FULL)
                and m.get(REQ+40,48)==bytes(32)+UNIT+bytes(4)
                and m.get(REQ+88,12)==bytes([3,1,0,fill])+u32(0)+u32(255)
                and m.get(REQ+100,12)==bytes([fill])*12,"Request defaults and bounds")
        for mode,bit in product(range(6),(0,1,2,255)):
            m.put(REQ+88,bytes([mode,bit]))
            require(m.call("predicate",REQ)==int(mode!=3 and bit==1),"Request vector destination")
        for i in (2673,2685,5033,19125,19159,22251):
            m.clear(fill)
            tag = m.word(MAN+0x134)
            m.call(i,O)
            if i in (2673,2685,19159,22251):
                require(m.word(O+244)==0 and m.get(O+0xFC,12)==UNIT,"Basic effect defaults")
            if i in (2685,19159,22251):
                require(m.get(O+0x180,32)==struct.pack("<8f",*([1]*8)),"Opacity defaults")
            if i in (19125,19159,22251):
                require(m.word(O+240)==0x100001 and m.get(O+0x1A0,20)==UNIT+bytes(4)+struct.pack("<f",1)
                        and m.word(O+0x1E8)==tag and not m.word(O+0x1F0) and not m.word(O+0x1F4),
                        "Owner basis and serial")
            if i in (5033,22251):
                part = O if i==5033 else O+0x210
                require(m.get(part+4,16)==u32(0)+u32(255)+struct.pack("<f",-1)+u32(0),"Embedded state")
            if i==22251:
                require(m.word(O)==r["vtable"] and m.get(O+0x278,48)==bytes(32)+UNIT+u32(0)
                        and m.word(O+0x224)==FULL and m.word(O+0x274)==0 and m.get(O+680,4)==b"edge",
                        "Composite layout")
    for old in (0,12,0x7FFFFFFF,0xFFFFFFFF):
        m.put(MAN+0x134,u32(old))
        require(m.call(19042,MAN)==old and m.word(MAN+0x134)==(old+1)&FULL,"Serial")
    for success in (0,1):
        for i,args in ((22252,(680,16)),("create",(MAN,))):
            m.clear()
            m.room = success
            require(m.call(i,*args)==O*success and bool(m.word(O))==bool(success and i=="create"),
                    "Allocator and owner factory")


def quaternion(values,order):
    """Hamilton products in the listed factor order, with the scalar last."""
    q = 0,0,0,1
    for axis in order:
        t = values[axis]*0.5
        x,y,z,w = q
        a,b,c = [math.sin(t) if j==axis else 0 for j in range(3)]
        d = math.cos(t)
        q = w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c
    return tuple(-v for v in q) if q[3]<0 else q


def rotations(m):
    for i,func in ((24703,math.sin),(24695,math.cos)):
        for j in range(-100,101):
            value = j/16
            m.uc.reg_write(m.a.UC_ARM_REG_S0,int.from_bytes(struct.pack("<f",value),"little"))
            m.call(i)
            actual = struct.unpack("<f",u32(m.uc.reg_read(m.a.UC_ARM_REG_S0)))[0]
            require(abs(actual-func(value))<2e-6,"Finite angle in radians")
    m.clear()
    m.call(22251,O)
    orders = ((2,1,0),(1,2,0),(2,0,1),(0,2,1),(1,0,2),(0,1,2),())
    for i,order in enumerate(orders):
        for x,y,z in product((0,0.125,1,-2,3.25),(0,0.25,-1),(0,0.5,-1.5)):
            m.put(O+56,h16(i))
            m.put(REQ,struct.pack("<3f",x,y,z))
            m.call(14245,O,REQ)
            actual = struct.unpack("<4f",m.get(O+80,16))
            expected = quaternion((x,y,z),order)
            require(all(abs(a-b)<5e-6 for a,b in zip(actual,expected)),"Euler conversion")


def area(m):
    for kind in range(256):
        m.put(P+0xE28,u32(T)+bytes([0,0,45,46])+u32(T))
        for offset,b in ((0x130,51),(0x10B6,52),(0x204,53),(0xC80,54)):
            m.put(P+offset,bytes([b]))
        if kind in (6,7,11):
            m.put(P+{6:0xE2B,7:0xE30,11:0xE32}[kind],b"\x37")
        m.put(T+9,b"\x23")
        m.put(T+0x14C,b"\x24")
        m.put(T+0x27,b"\x25")
        expected = {1:35,2:35,3:36,4:37,5:45,6:55,7:55,8:51,9:46,10:52,11:55,15:53,16:54}
        require(m.call(21455,MAN,P,kind)==expected.get(kind,255) and
                m.call(21455,MAN,0,kind)==255,"Parent area selector")


def registration(m):
    for group in (0,5,18,20,32,63):
        m.clear()
        h = GROUP+20+24*group
        require(m.call(12557,GROUP,group,0)==0 and m.get(h+12,8)==bytes(8),"Null object")
        for i in range(5):
            p = O+1024*i
            m.put(p+4,u32(0x812371AB))
            require(m.call(12557,GROUP,group,p,0,stack=(0,0))==1 and m.word(h+12)==O and
                    m.word(h+16)==p and m.word(p+12)==0 and m.word(p+16)==(p-1024 if i else 0)
                    and (not i or m.word(p-1024+12)==p) and
                    m.word(p+4)==(0x812371AB&~0x3F8)|(group<<3),"Doubly linked group")
    m.clear()
    m.call(22251,O)
    m.put(GROUP+0xD1C,u32(64))
    def ptr(i):
        return GROUP+0x624+28*i
    for i in range(64):
        p = ptr(i)
        m.put(p+4,u32(0)+u32(4)+u32(0)+u32(STORE+16*i))
    for j in (*range(64),64,65):
        value = 1<<j if j<64 else 0 if j==64 else 0xA05A55AA55AAFF00
        expected = value|16
        m.call(12546,GROUP,O,value&FULL,value>>32)
        require(int.from_bytes(m.get(O+24,8),"little")==expected,"Active groups")
        for i in range(64):
            n = (expected>>i)&1
            require(m.word(ptr(i)+4)==n and (not n or m.word(STORE+16*i)==O),"Bit to group")
        m.call(12547,GROUP,O)
        require(not any(m.word(ptr(i)+4) for i in range(64)) and not any(m.get(O+24,8)),"Remove memberships")
    for at in range(4):
        m.put(O+24,u32(1))
        m.put(ptr(0)+4,u32(4))
        bank = [P,T,EFL]
        bank.insert(at,O)
        m.put(STORE,struct.pack("<4I",*bank))
        m.call(12547,GROUP,O)
        require(m.word(ptr(0)+4)==3 and m.get(STORE,12)==struct.pack("<3I",P,T,EFL),"Compact entries")
    m.clear()

def activate(m):
    m.clear()
    m.call(22251,O)
    masks = ((4,4),(8,32),(16,256),(32,1),(0x2000,0x10000),(0x4000,0x8000),(0x8000,0x20000))
    for kind,flags in product(range(5),(*range(64),0x80,0x100,0x200,0x400,0x800,0xC00,
                                        0x2000,0x4000,0x8000,0xF3FF,0xFFFF,FULL)):
        m.put(O+240,u32(0x100001))
        m.put(O+0x274,u32(0))
        m.call(21484,MAN,O,flags,kind)
        f,s = 0x100001,0
        if kind<4:
            f |= (flags&128)<<2
            if kind in (1,3) and flags&1:
                f |= 0x40000
            elif not flags&2:
                f |= 0x4000
            if kind in (1,3):
                s = sum(out for bit,out in masks if flags&bit)
                s |= 0x1000 if flags&0x400 else 0x2000 if flags&0x800 else 0x1000 if kind==3 else 0
        require((m.word(O+240),m.word(O+0x274))==(f,s),"Activation branch and option bits")
    for value in (0,1,2,FULL):
        m.put(REQ,u32(value))
        m.call(22248,O,REQ)
        require(m.get(O+0x24C,1)==b"\1" and m.word(O+0x25C)==value,"Parameter override")


def attachments(m):
    m.clear()
    m.call(22251,O)
    for parent,logical,kind in product((0,P),(0,1,255,65535,FULL),(0,1,2)):
        m.put(P+0x704,u32(17 if kind==1 else 18))
        m.put(P+0x710,u32(P+0x800 if kind==2 else 0))
        m.put(P+0x804,u32(17))
        m.put(O+0x118,u32(0x33200019))
        m.call(19127,O,parent)
        require(m.word(O+48)==parent and m.word(O+0x118)==0x31200019|(0x4000000 if kind and parent else 0),
                "Parent class or ancestor")
        m.call(19157,O,parent,logical)
        require(m.word(O+52)==logical and m.r[19127] in m.trace,"Logical attachment")
    m.put(O+0x1E4,u32(4))
    m.put(O+0x1F4,u32(MEMBERS))
    m.put(O+48,u32(0))
    for j in range(4):
        v = MEMBERS+304*j
        h = ROWS+16*j
        m.put(v+0x104,u32(h))
        m.put(v+0x10C,u32((0,2,0,1)[j]))
        m.put(h+4,u32(8 if j>=2 else 0))
    for p,h,g in product((0,P),(0,T),(0,1)):
        m.put(O+48,u32(p))
        m.put(O+0x1D0,u32(h))
        for i in (19139,19140):
            m.put(O+240,u32(0x40000*g))
            for j in range(4):
                m.put(MEMBERS+304*j+0x110,u32(0x13570081))
            if i==19139:
                m.put(O+240,u32(0x40000*(1-g)))
                m.call(i,O,g)
            else:
                m.call(i,O)
            enabled = [g,True,g or p or h,g or p or h]
            for j,val in enumerate(enabled):
                require(m.word(MEMBERS+304*j+0x110)==0x13570001|int(bool(val))*128,"Member bit seven")
    m.clear()


def submit(m):
    # A valid pointer from the outer call does not ensure any generators survived.
    for g,s in ((1,94),(0,1),(16,14),(16,25),(16,28)):
        for hole in (0,1,123,255,256):
            m.clear()
            m.start(g+0x100,s+0x100)
            m.put(REQ+16,u32(0x1357)+u32(0x2468)+u32(4))
            m.put(MAN+0x1F8,u32(P)*hole)
            m.put(MAN+0x1F4,u32(hole&255))
            result = m.call(21409,MAN,REQ)
            ptr = m.word(m.word(m.val(21409,0x208)+4*g)+4*s)
            require(m.lookups==[ptr] and result==O and m.get(O+680,4)==b"edge" and
                    m.word(O+244)==EFL and m.word(EFL+72)==5 and
                    m.get(O+0x1C8,8)==u32(0x1357)+u32(33) and m.word(O+0x224)==0x2468 and
                    m.word(GROUP+20+24*20+12)==O and m.word(O+240)&0x4000000,"Non-null failed setup")
            if hole<256:
                require(m.word(MAN+0x1F8+4*hole)==O and m.word(O+0x214)==hole and
                        m.get(MAN+0x1F4,1)==bytes([(hole+1)&255]),"First unused manager slot")
                m.call(21408,MAN,hole)
                require(m.word(MAN+0x1F8+4*hole)==0 and m.get(MAN+0x1F4,1)==bytes([hole]),"Remove slot")
            else:
                require(m.get(MAN+0x1F8,1024)==u32(P)*256 and m.get(MAN+0x1F4,1)==b"\0","Full manager")
    for want,room in ((0,1),(1,0)):
        m.clear()
        m.start()
        m.want,m.room = want,room
        require(m.call(21443,MAN,REQ)==0 and [e[0] for e in m.events]==([GET,ALLOC,RELEASE] if want else [GET])
                and not m.word(MAN+0x1F8),"Lookup and allocation failures")
    for mode,alt,logical in product((0,1,2,3,4,255),(0,1,2),(0,3,255,256)):
        m.clear()
        m.start(idx=logical)
        m.put(REQ+88,bytes((mode,alt)))
        m.put(REQ+40,struct.pack("<3f",19,37,53))
        m.put(REQ+72,struct.pack("<3f",2,4,8))
        require(m.call(21443,MAN,REQ)==O and m.word(O+48)==P and m.word(O+52)==(FULL if logical==255 else logical)
                and m.get(O+0x21A,1)==b"\3" and m.word(O+0x114)>>28=={0:0,1:2,2:1,3:3}.get(mode,0),
                "Binding after a composite request")
        local = alt==1 and mode!=3
        require(m.get(O+(0x160 if local else 0x40),12)==m.get(REQ+40,12) and
                m.get(O+0x60,12)==m.get(REQ+72,12),"Request vector destination")
        path = [m.r[i] for i in (21409,19131,19122,19130,2667,19123,19126,12557,19157,19127,21484)]
        require(all(m.trace.index(a)<m.trace.index(b) for a,b in zip(path,path[1:])) and
                m.r[19138] not in m.trace,"Ordering and zero row case")
    for kind,stage,mask,who in product((1,2,3,4),(9,11,255),(0,256,512,768),(0,1)):
        m.clear()
        m.start(kind=kind,area=stage)
        m.put(T+39,bytes([stage]))
        m.put(REQ+12,u32(mask))
        m.put(T+0x33,bytes([who]))
        m.put(T+0x1DA,bytes([who]))
        m.put(T+0xB29,bytes([who]))
        reject = bool(mask&512) and (who==1 if kind==4 else who==0)
        accept = not reject and (stage in (9,255) or mask&256)
        require(m.call(21443,MAN,REQ)==(O if accept else 0) and bool(m.lookups)==bool(accept),
                "Locality, owner and area gates")
    m.clear()
    m.start()
    m.put(REQ+92,u32(0))
    require(m.call(21443,MAN,REQ)==0 and not m.lookups,"Missing parent")
    for kind,mask,which in product(range(8),(1,0x80000000,FULL),(0,1)):
        m.clear()
        m.room = which
        got = m.call(21427,MAN,EFL,7,kind,stack=(12,mask))
        require(got==O*which and not m.word(MAN+0x1F8),"Supplied resource route")
        if got:
            require(m.get(O+0x238,2)==bytes([12,kind]) and m.get(O+0x218,1)==b"\7" and
                    m.get(O+0x1C8,8)==u32(mask)+u32(1|(2<<(kind if kind<6 else 0))),
                    "Direct route masks and kind")

def recycle(m):
    for word,mode in product((0,1,2,3,4,0x2001,0x2002),range(5)):
        m.clear()
        m.call(22251,O)
        m.put(O+4,u32(word))
        m.put(O+0x118,u32(mode))
        m.put(O+0x1F0,u32(PARTS))
        m.put(PARTS,u32(SLOT)+bytes(12))
        m.put(PARTS+60,u32(0x10000000))
        m.put(SLOT+44,u32(ALLOC))
        m.call(22233,O,extra={ALLOC:lambda *_:0})
        live = word&7 in (1,2)
        other = live and mode==2
        commands = (2 if mode==0 else 1 if mode==2 else 0) if live else 0
        require(m.trace.count(m.r[19149])==commands==len(m.events) and
                m.trace.count(m.r[19120])==int(other) and
                (m.word(PARTS+12),m.word(PARTS+60))==((0x40000000,0) if other else (0,0x10000000)),
                "Retirement command order and multiplicity")
        change = word in (1,2) and mode not in (0,2)
        require(m.get(O+0x22C,1)==b"\1" and m.word(O+4)==(3 if change else word),"Retirement request")
        m.call(22233,O)
        require(m.r[2682] not in m.trace,"One retirement request")
    m.clear()
    m.call(22251,O)
    m.put(O+0x1F0,u32(PARTS))
    m.put(SLOT+4,u32(REMOVE))
    m.put(SLOT+44,u32(ALLOC))
    events = []
    def service(cpu,p,v,*_):
        events.append((cpu.trace[-1],p,v if cpu.trace[-1]==ALLOC else None))
        return 0
    hooks = {ALLOC:service,REMOVE:service}
    for i in range(5):
        m.put(PARTS+512*i,u32(SLOT)+bytes(4)+u32(PARTS+(i+1)*512 if i<4 else 0))
        m.put(PARTS+512*i+60,u32(0x10000009))
    for mode in range(4):
        m.put(O+0x118,u32(mode))
        require(m.call(2682,O,extra=hooks)==int(mode==1),"Mode choice")
    events.clear()
    m.call(19149,O,extra=hooks)
    require(events==[(ALLOC,PARTS+512*i,1) for i in range(5)],"Stop request per generator")
    for i in range(5):
        m.put(PARTS+512*i+12,u32(3))
        m.put(PARTS+512*i+60,u32(0x10000009))
    m.call(19120,O,extra=hooks)
    for i in range(5):
        require(m.word(PARTS+512*i+12)==0x40000003 and m.word(PARTS+512*i+60)==9,"Second retirement mode")
    events.clear()
    m.put(O+0x1E0,u32(5))
    m.put(O+0x1E4,u32(3))
    m.put(O+0x1F4,u32(MEMBERS))
    for j in range(3):
        m.put(MEMBERS+304*j+292,u32(STORE+32*j))
    m.call(19130,O,extra={ALLOC:service,REMOVE:lambda u,x,y,*_:events.append(
        (REMOVE,y if x==POOL else x,None)) or 0})
    require(events==[(REMOVE,ptr,None) for ptr in ([PARTS+512*i for i in range(5)]+
            [STORE+32*j for j in range(3)]+[MEMBERS])] and not any(m.get(O+0x1E0,8))
            and not any(m.get(O+0x1F0,12)),"Generator and transform release")
    for flags in (0,0xFFFFFFFF):
        m.put(O+240,u32(flags))
        m.put(O+0x118,u32(flags))
        m.put(O+0x1B4,u32(0x1A2B3333))
        m.call(2681,O)
        expected = (flags&~0x1F000032)|1
        require(m.word(O+240)==expected and m.word(O+0x108)==256 and not m.word(O+0x10C)
                and not m.word(O+0x118)&0x02000000,"Effect reset")
        m.call(19148,O)
        require(m.word(O+240)==expected|0x100000 and m.get(O+0x1B4,4)==h16(0x1A2B)*2,"Group reset")


def setup(m):
    for new,old,feature in product((0,EFL),(0,EFL+256),(0,1,2,3,8,16,0x1B)):
        m.clear()
        m.call(22251,O)
        m.put(O+244,u32(old))
        m.put(EFL+0x90,u32(0x200))
        m.put(DATA+0x200,u32(feature)+u32(0x00B5012C)+u32(0x00800000)+u32(0))
        m.put(DATA+0x280+72,u32(0x89340E00))
        m.put(EFL+128,u32(1))
        m.call(2667,O,new)
        require(m.word(O+244)==new and m.word(EFL+72)==4+int(bool(new)) and
                [(a[0],a[2]) for a in m.events]==([(RELEASE,old)] if old else []),"Swap EFL")
        if new:
            require(m.word(O+0xF8)==50 and (m.word(O+4)>>16)&0x3FF==(300 if feature&1 else 1) and
                    (m.word(O+0x118)>>20)&15==(5 if feature&2 else 0) and
                    m.word(O+0x118)&0x08000000,"Resource options")
        else:
            require(m.word(O+240)&0x4000000,"Missing resource")
        m.call(19123,O)
        require(m.word(O+240)&0x8000 and (not new or (m.word(O+0x204)&0xFFFF000F)==0x8934000E
                and bool(m.word(O+240)&0x4000)==bool(feature&8)),"Secondary option record")
    for rows,allow,other,first in product((0,1,5),(0,1),(0,1),(0,4)):
        m.clear()
        m.call(22251,O)
        m.put(EFL+116,u32(rows))
        if rows:
            m.put(DATA,bytes(16*rows))
        m.put(EFL+0x90,u32(0x200))
        m.put(DATA+0x200,u32(0x10*allow)+bytes(8)+u32(other<<16))
        m.put(O+240,u32(first))
        m.call(19131,O,EFL,0x11223344,0x155)
        require(m.get(O+0x1C8,12)==u32(0x11223344)+u32(0x155)+u32(0) and
                m.word(O+0x228)==(0 if not allow else 1 if other else 3),"Owner setup and options")
        require((m.r[19126] in m.trace)==(not first) and
                bool(m.word(O+240)&(0x1000000 if rows else 0x4000000))==(not first),"Early setup outcomes")
        m.call(19122,O,0)
        require(not m.word(O+244) and m.word(O+240)&0x4000000,"No EFL")
        m.call(19126,O)
        require(m.word(O+240)&0x4000000,"Activation without a resource")
    m.clear()

def survey(images):
    rows = lookup(images)
    first = None
    for reg in REGIONS:
        m = Owner(images[reg],reg,rows[reg])
        constructs(m)
        rotations(m)
        area(m)
        registration(m)
        activate(m)
        attachments(m)
        submit(m)
        recycle(m)
        setup(m)
        actual = {i:n for i,n in m.summary.items() if isinstance(i,int) and i not in (21409,22244,24695,24703)}
        require(not first or first==actual,"Differences in owner cases")
        first = actual
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in first.items()}
