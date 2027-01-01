"""Check named arena panels, text handles and animation queues with modeled services."""
from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from hudpool_probes import (Pool,MAN,EXT,HEAP,TAG,BODY,INPUT,SCRIPT,SIG,words,
                            POOLS,setup,lookup as pool_lookup)
from native_index import require
from region_fixture import MASK,f32,measure,zero
from replay_native import ARENA,u32,h16

STARTS = (5570,17353,17421,17902,18868,18869,18870,18873,18874,18875,18876,18883,18886,18957,
          19179,19183,19184,19185,21081,21519,21520,21553,21554,21568,24292)


def lookup(images):
    starts = pool_lookup(images)
    extra = recover(images,{17902:(0,0x1a4),17421:(0,0xc4),19179:(0,0xac),19183:(0,0x70),
                            19184:(0,0x44),18874:(0,0x34),18875:(0,0x20)})
    for reg,r in starts.items():
        im = images[reg]
        r.update(extra[reg])
        targets(im,r,((17421,0x34,21553),))
        r[21554] = r[21553]+0xd0
        r["tail"] = 0 if reg=="jpn" else -4
        targets(im,r,((19179,0x84,24292),(19179,0x38,18932),(19183,0x34,18929),
                      (19184,0x20,21153),(19184,0x38,21152),(17902,0x28,17353),(17902,0x148,21568),
                      (17353,0x28,21562),(17353,0x38,18921),(17353,0x50,18936),(17353,0x68,24530),
                      (17421,0x4c,18957),(17421,0x70,21081),(17421,0xbc,18912),
                      (21081,0x7c,4501),(21553,0x14,19185),(21553,0x4c,19188),(21553,0x5c,18928),
                      (21562,0xc,19185),(21520,0xc,21519),(21519,0x30,18883),(21554,0x18,18883),
                      (21568,0x84,18868),(21568,0xb0,18869),(18869,0x50,18886),(18869,0x68,5570),
                      (18869,0x78,18876),(18874,0x28,5570),(18883,8,18886),(18876,0xa0,19185)))
        r[18870] = r[18869]+0x98
        targets(im,r,((18870,0x13c,18873),))
        r["desk"] = load_word(im,r[17902]+0x1bc)
        r["hidden"] = load_word(im,r[18876]+0x27c)
        require(r["desk"]==load_word(im,r[17353]+0xc8)==load_word(im,r[17421]+0xe8) and
                tail(im,r[19179]+0xa4)==r[19178]+0x1ec and tail(im,r[21562]+0x1c)==r[19188],
                "Panel service and group expansion")
    return starts


FACADE = MAN+0x8000
CELL = MAN+0x9000
VIEW = ARENA+0xd0000
TITLE = MAN+0xb000
FIELDS = (0x104,0x138,0x188,0x1b0,0x1b4,0x1c0,0x1cc,0x1d0)
CAPS = (13,20,10,1,3,3,1,2)
BANK = (4,6,5,2,3,2,10,6,1,2)


class Panels(Pool):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(desk=FACADE)
        self.a8 = FACADE+0x210+r["tail"]
        self.a48 = self.a8+20
        self.services.update({r[21152]:zero})
        self.caps = CAPS[:-1]+((2 if reg=="jpn" else 1),)

    def create(self,*args,**kwargs):
        super().create(*args,**kwargs)
        require(self.summary.pop(19191)==self.summary.pop(19177)==1,"Bank support")

    def fresh(self,small=3,wide=3):
        self.create(BANK)
        self.put(FACADE,bytes(0x300))
        self.put(FACADE+0x100,u32(MAN))
        self.put(CELL,words(*BANK,small,wide))
        self.run_entry(21520,FACADE,CELL)

    def panel(self,slot=0,group=810,text=900):
        self.put(EXT+100,u32(BODY))
        self.put(BODY,bytes(256))
        self.put(BODY+8,u32(1))
        self.put(BODY+44,u32(BODY+48))
        self.put(BODY+48,u32(SCRIPT))
        self.put(SCRIPT,words(2,0,group,0)+bytes(24)+words(3,1,text,0)+bytes(108)+u32(255))
        self.run_entry(19179,MAN,slot,EXT,0)
        owner = self.word(self.word(MAN+0x154)+slot*4)
        return owner,self.word(owner+8)

    def anim(self,group=810,leaf=900,n=1):
        self.put(EXT+100,u32(BODY))
        self.put(BODY,bytes(256))
        self.put(BODY+8,words(1,SCRIPT))
        self.put(SCRIPT,words(INPUT,0,0,n,0,20,MASK,MASK))
        self.put(INPUT,words(0,0,group,leaf)*max(1,n))



def slots(m):
    for k in (0,2):
        m.fresh()
        owner,node = m.panel(k)
        m.put(TAG,words(810,99))
        require(m.word(owner)==810 and m.word(node)==900 and m.run_entry(19185,MAN,TAG)==k,
                "Find registered owner")
        for index in (0,1,MASK):
            require(m.run_entry(24292,EXT,index)==(SCRIPT if index==0 else 0),"Group bound")
        m.run_entry(19179,MAN,k,0,0)
        m.run_entry(19179,MAN,4,EXT,0)
        require(m.run_entry(19185,MAN,TAG)==k,"No replacement")
        m.run_entry(19179,MAN,k,EXT,1)
        require(m.run_entry(19185,MAN,TAG)==MASK and not any(m.word(p+12) for p in POOLS),
                "Valid slot retired before invalid resource position")
        m.panel(k)
        m.run_entry(19183,MAN,4)
        require(m.run_entry(19185,MAN,TAG)==k,"Out of bounds")
        for _ in range(2):
            m.run_entry(19183,MAN,k)
            require(m.run_entry(19185,MAN,TAG)==MASK and not any(m.word(p+12) for p in POOLS),
                    "Empty or released slot")
        prior = 0
        for dst in (EXT,EXT,BODY,0,0):
            m.run_entry(19184,MAN,dst)
            expected = [(j,a)for j,a in [(21153,prior),(21152,dst)] if a and dst!=prior]
            require([(pc,a)for pc,a,b,c,d in m.events]==[(m.r[j],a)for j,a in expected]
                    and m.word(MAN+0x128)==dst,"Reference transition")
            prior = dst


def text(m):
    for enabled in (0,1,2):
        m.fresh()
        _,node = m.panel()
        state = m.word(node+8)
        group = m.word(state)
        m.run_entry(18957,state,enabled)
        require(bool(m.word(state+92)&(1<<28))==bool(m.word(group+36)&1)==bool(enabled),
                "Text header control")
        m.put(TAG,words(810,0,900,7))
        for i in range(4):
            handle = m.run_entry(21553,FACADE,TAG,TAG+8)
            require(bool(handle)==(i<3) and m.word(m.a8+12)==min(3,i+1),"Handle bound")
            if handle:
                require(handle==m.word(m.word(m.a8+16)+4*i) and m.word(handle+4)==node
                        and m.word(node+4)==7,"Lookup and auxiliary word")
    for units in ((),(65,66),(65,0xd842,0xdc00,66),(65,66,67,68)):
        data = b"".join(map(h16,units+(0,)))
        for n in range(2,14,2):
            m.put(TITLE,data)
            m.put(SIG,bytes([0xaa])*16)
            copied = 0
            count = 0
            while copied<len(units):
                width = 2 if units[copied]&0xf800==0xd800 else 1
                if 2*(copied+width)+2>n:
                    break
                copied += width
                count += 1
            ret = m.run_entry(21081,SIG,TITLE,n,TAG)
            require(ret==2*copied+2 and m.word(TAG)==count and
                    m.get(SIG,16)==data[:copied*2]+h16(0)+bytes([0xaa])*(14-copied*2),
                    "UTF-16 copy bound")
    for mode in ("found","group","leaf","full"):
        for n in (0,1,63,64):
            m.fresh(small=0 if mode=="full" else 3)
            owner,node = m.panel()
            m.put(TITLE,h16(65)*n+h16(0))
            m.services[m.r[18912]] = zero
            m.run_entry(17421,VIEW,811 if mode=="group" else 810,901 if mode=="leaf" else 900,TITLE if n else 0)
            hit = m.events_of(18912)
            require(len(hit)==int(mode=="found") and m.word(m.a8+12)==0,"Balanced temporary handle")
            if hit:
                p,q,data,length = hit[0]
                require((p,q,length)==(node,owner,min(n,63)) and m.get(data,2+2*length)==
                        h16(65)*length+h16(0),"Title destination and transport unit limit")
            del m.services[m.r[18912]]


def banks(m):
    for small,large in product((0,1,4),(0,1,3)):
        m.start()
        m.put(FACADE,bytes(0x300))
        m.put(CELL,words(*BANK,small,large))
        for _ in range(2):
            m.run_entry(21520,FACADE,CELL)
            manager = m.word(FACADE+256)
            require(manager==HEAP and m.log[0][1]==408 and m.get(manager+300,40)==words(*BANK)
                    and m.word(manager+4)&8192,"Cold and live facade")
            for base,n,stride in ((m.a8,small,8),(m.a48,large,48)):
                first = m.word(base)
                require(m.word(base+8)==n and m.word(base+12)==0 and bool(first)==bool(n),
                        "Local bank capacity")
                if n:
                    require(m.word(base+4)==stride and m.word(base+16)==first+n*stride and
                            m.get(first+n*stride,n*4)==words(*(first+j*stride for j in range(n))),
                            "Trailing slot table")
    for group in range(8):
        m.fresh()
        m.panel()
        m.anim()
        for k,n in enumerate(m.caps):
            m.put(FACADE+FIELDS[k],words(*([EXT]*n)))
        for idx in (0,m.caps[group]-1,m.caps[group],MASK):
            p = m.run_entry(21568,FACADE,group,idx,0)
            require(bool(p)==(idx<m.caps[group]),"Animation family")
            if p:
                require(m.get(p,8)==words(EXT,SCRIPT) and m.word(m.a48+12)==1,"Animation owner")
                m.run_entry(21554,FACADE,p)
                require(m.word(m.a48+12)==0 and not m.word(POOLS[7]+12),"Animation return")
        require(m.run_entry(21568,FACADE,8,0,0)==0,"Invalid family")
        m.run_entry(21519,FACADE)
        require(m.get(FACADE+0x1c0,12)==words(EXT,EXT,EXT) and m.get(m.a48,20)==bytes(20)
                and all(m.word(FACADE+FIELDS[j]+4*h)==0 for j,n in enumerate(m.caps) if j!=5
                        for h in range(n)) and len(m.events_of(21153))==sum(m.caps)-3,
                "Explicit sweep omits family five")
    for size in (1,2,3):
        m.fresh(wide=size)
        m.panel()
        m.anim()
        m.put(FACADE+0x104,u32(EXT))
        handles = [m.run_entry(21568,FACADE,0,0,0) for _ in range(size)]
        require(len(set(handles))==size and all(handles) and
                m.run_entry(21568,FACADE,0,0,0)==0,"Animation full")
        m.run_entry(21554,FACADE,handles[0])
        p = m.word(m.a48+16)
        require(m.word(p+4*(size-1))==handles[0] and (size==1 or m.word(p)==handles[-1])
                and m.word(m.a48+12)==size-1,"Fill hole from last slot")
        require(m.run_entry(21568,FACADE,0,0,0)==handles[0],"Reuse")
        m.run_entry(21519,FACADE)
        require(m.word(POOLS[7]+12)==0 and len(m.events_of(21153))==1+size,"Live bindings detached")


def tracks(m):
    p = SIG+32
    for n,miss in product((0,1,3,7),(0,1,2)):
        m.fresh()
        owner,node = m.panel()
        m.anim(group=811 if miss==1 else 810,leaf=901 if miss==2 else 900,n=n)
        m.put(p,bytes([0xa5])*48)
        m.run_entry(18868,p)
        require(m.get(p,48)==bytes(24)+f32(-1,-1)+bytes(16),"Clean animation instance")
        for j in (0,1,MASK):
            require(m.run_entry(5570,EXT,j)==(SCRIPT if not j else 0),"Program directory")
        m.put(p,words(EXT,SCRIPT))
        m.run_entry(18876,p,MAN)
        length = 0 if miss else min(n,6)
        require(m.word(POOLS[7]+12)==length and bool(m.word(p+8))==bool(length),"Target count")
        for i in range(length):
            b = m.address(7,i)
            require(m.get(b,24)==words(m.address(7,i+1) if i+1<length else 0,
                    m.address(7,i-1) if i else 0,owner,node,INPUT+16*i,0),"Resolved target list")
        if length:
            m.put(p+16,m.get(p+8,8))
            m.put(p+8,bytes(8))
        m.run_entry(18873,p)
        require(m.get(p+16,8)==bytes(8) and bool(m.word(p+8))==bool(length),"Merge pending chain")
        m.run_entry(18886,p)
        require(m.get(p+8,16)==bytes(16) and m.word(POOLS[7]+12)==0,"Clear track lists")
        m.run_entry(18883,p)
        require(m.get(p,8)==bytes(8) and len(m.events_of(21153))==1,"Drop program")
    for start,finish,mode,rate in product((-1,4),(3,14),(0,1,2),(-1,1)):
        m.fresh()
        m.panel()
        m.anim()
        m.put(SCRIPT+24,words(start&MASK,finish))
        m.run_entry(18868,p)
        m.singles(7,rate)
        m.run_entry(18869,p,MAN,EXT,0,stack=(mode,))
        require(m.get(p,8)==words(EXT,SCRIPT) and len(m.events_of(21152))==1,"Select program")
        m.singles(7,rate)
        m.run_entry(18870,p,mode)
        lo,hi = (0,20) if mode==2 or start==-1 else (start,finish)
        require(m.get(p+24,8)==f32(lo,hi) and m.get(p+40,4)==f32(rate)
                and bool(m.word(p+44)&0x08000000)==(rate<0),"Playback range and direction")
        for on in (0,1,0):
            m.run_entry(18875,p,on)
            require(bool(m.word(p+44)&0x40000)==bool(on),"Playback override")
        for j in (1,0):
            m.run_entry(18874,p,j)
            require(m.get(p,8)==words(EXT,0 if j else SCRIPT) and m.word(POOLS[7]+12)==0,
                    "Retarget without recreating tracks")


LENGTHS = (4,10,9,5,2,3)
ORDER = (34,None,None,36,35,12)
SLOTS = (0x1cc,0x1dc,0x204,0x228,0x23c,0x244)
DESK = VIEW+0x10660


def identities(m):
    groups = []
    for i,n in enumerate(LENGTHS):
        a = m.word(m.r[17902]+0x1a4+4*i)
        for j in range(n):
            groups.append((m.word(a+j*4),SLOTS[i]+j*4,j if ORDER[i] is None else ORDER[i]))
    require(len(set(key for key,_,_ in groups))==33,"Desk keys")
    return groups


def check_desk(m,expected):
    m.put(DESK,bytes([0xa5])*0x1a00)
    m.call(17902,VIEW,allow=((MAN,0x70000),(DESK,0x1a00)),stubs=m.services)
    for (key,offset,order),owner in zip(identities(m),expected,strict=True):
        require(m.word(DESK+offset)==owner and (not owner or
                (m.word(owner)==key and m.word(owner+24)>>19==256+order)),"Desk binding")
    require(m.get(DESK+0x2c0,12)==bytes(12) and m.get(DESK+0x1924,8)==bytes(8),
            "Desk flags and empty secondary requests")


def desk(m):
    for skip in (-1,0,6,21,24,29,30):
        m.create((33,2,2,2,2,0,2,3,0,0))
        m.put(FACADE,bytes(0x300))
        m.put(FACADE+0x100,u32(MAN))
        expected = []
        for i,(key,offset,order) in enumerate(identities(m)):
            if i==skip:
                expected.append(0)
                continue
            m.put(TAG,words(key,0))
            m.run_entry(19180,MAN,i,TAG)
            owner = m.word(m.word(MAN+0x154)+4*i)
            expected.append(owner)
            selector = i%2
            result = m.run_entry(17353,VIEW,key,17,selector)
            require(result==owner and m.word(owner+24)>>19==17+256*(1-selector),"Conditional ordering")
        require(m.summary.pop(19180)==33-int(skip>=0),"Owner support")
        check_desk(m,expected)


def survey(images):
    return measure(images,lookup,STARTS,Panels,(slots,text,banks,tracks,desk))
