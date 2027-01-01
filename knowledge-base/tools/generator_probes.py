"""Exercise EFL selection, constructor dispatch, transform compaction and release on synthetic state."""
from __future__ import annotations

from itertools import product

from actor_probes import load_word
from entry_checks import targets
from native_index import require
from owner_probes import (Owner,lookup as owners,BASE,MAN,SLOT,O,P,T,EFL,DATA,
                          STORE,PARTS,MEMBERS,DRIVER,POOL,REMOVE,FULL,ZERO,UNIT,IDENTITY)
from replay_native import h16,u32
from stock_flow import REGIONS

# Each choice records the call site, the allocation wrapper and the constructor.
CASES = {0:(0x260,6448,6446),1:(0x2B8,6430,6428),2:(0x310,6404,6402),
         3:(0x338,6417,6415),4:(0x360,6270,6268),5:(0x388,6312,6310),
         6:(0x3B0,6496,6494),7:(0x3D8,6456,6454),9:(0x400,6362,6360),
         10:(0x428,6293,6291),11:(0x450,6216,6214),15:(0x478,10572,10570),
         16:(0x4A0,6355,6353),20:(0x4C8,10596,10594),21:(0x4F0,6508,6506),
         23:(0x518,6522,6520),25:(0x208,4140,4138),26:(0x540,6331,6329)}
ALTERNATE = {0:(0x23C,10586,10584),1:(0x294,10551,10549),
             2:(0x2EC,6531,6529),25:(0x1E4,6226,6224)}
MULTI = (0xC4,6108,6106)
ALL = [*CASES.values(),*ALTERNATE.values(),MULTI]
BUILD = BASE+0x54
WORK = SLOT+0x2000


def lookup(images):
    entries = owners(images)
    for reg,r in entries.items():
        im = images[reg]
        targets(im,r,((19135,0xA4,12540),(19135,0xB8,19032),(19135,0x230,2988),
                      (19135,0x70,2987),(19130,0x6C,2983),(19135,0x24,173),(19135,0x1BC,173),
                      (19135,0x4C,4497),(19135,0x1E0,299),(19135,0xE8,5837),(12540,20,222),(19126,0x8C,2984),
                      (19126,0xB4,2985),(19126,0xC0,2994),(19126,0x13C,5531)))
        for offset,alloc,constructor in ALL:
            targets(im,r,((19138,offset,alloc),(19138,offset+(12 if alloc==6108 else 16),constructor),
                          (alloc,16,173)))
        targets(im,r,((6446,4,5937),(5937,4,5550),(4138,4,5550)))
        for offset,alloc,constructor in ALL:
            base = 5550 if constructor==4138 else 4138 if constructor==6224 else 5937
            targets(im,r,((constructor,4,base),))
            addr = r[constructor]+{4138:0x1AC,6224:0x20}.get(constructor,20)
            v = r["table",constructor] = load_word(im,addr)
            dtor = constructor+1
            r[dtor] = load_word(im,v+4)
            targets(im,r,((dtor,4,5551 if base in (5550,4138) else 5939),(dtor,16,173)))
            require(load_word(im,r[dtor]+40)==load_word(im,r[alloc]+52),"Matching pool tag")
        targets(im,r,((5551,36,5124),(5939,68,173)))
        require(len({r["table",j] for _,_,j in ALL})==len(ALL),"Distinct generator classes")
    return entries

def width(kind):
    return 584 if kind==25 else 448


def factory(kind,flags):
    if flags&0xF0 and kind in ALTERNATE:
        return ALTERNATE[kind]
    return CASES.get(kind)


class G(Owner):
    budget = 125000
    seconds = 4

    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.inject(self.val(5550,0x158),UNIT+u32(0)+ZERO+u32(0))
        self.inject(self.val(4138,0x1B4),IDENTITY)
        require(self.val(4138,0x1C0)+8<=BASE+len(im),"Embedded pair")
        self.inject(self.val(19135,0x2EC),bytes(32))
        self.put(EFL+112,u32(STORE))
        self.put(POOL+128+32,u32(BUILD))
        self.tags = {}
        self.commands = {}
        for tag,(_,a,b) in enumerate(ALL,1):
            self.inject(self.val(a,0x34),bytes(28)+u32(tag))
            self.tags[a] = tag
            table = r["table",b]
            self.commands[load_word(im,table+24)] = self.init
            self.commands[load_word(im,table+28)] = self.extend
        require(len(self.commands)==len(ALL)+3,"Init and reservation slots")
        self.bind(self.val(19135,0x2F0),DRIVER)
        self.put(DRIVER+0x70,u32(19))
        self.commands[r[222]] = self.sample
        self.commands[BUILD] = self.build
        self.setup()

    def setup(self):
        self.sample_id = 19
        self.actions = []
        self.started = []
        self.failed = None
        self.sizes = []
        self.clear()
        self.call(22251,O)
        self.put(O+244,u32(EFL))
        self.put(O+0x1C8,u32(FULL)*2)
        self.put(MAN+0x130,u32(0))
        self.put(MAN+0x64,u32(T)+u32(WORK)+u32(512))
        self.put(T+0x1D4,u32(P))
        self.put(EFL+112,u32(STORE))

    def sample(self,m,p,key,*_):
        require(key==self.word(self.val(12540,56)),"Dispatch identity")
        self.put(p,u32(self.sample_id))
        return 0

    def build(self,m,p,n,a,*_):
        require((p,a)==(POOL,16) and n<=0x1F000,"Member storage request")
        if self.failed=="member":
            return 0
        self.put(MEMBERS,bytes([157])*n+b"end!")
        return MEMBERS

    def init(self,m,p,owner,seq,k):
        self.started.append((p,owner,seq,k))
        return int(self.failed!=("init",k))

    def allocate(self,m,p,n,a,tag):
        if n==680:
            return super().allocate(m,p,n,a,tag)
        seq = len(self.actions)
        require((p,a)==(POOL,16) and n in (448,584),"Generator allocation")
        self.actions.append((tag,n))
        if self.failed==("alloc",seq):
            return 0
        address = PARTS+640*seq
        self.put(address,bytes(n)+b"end!")
        return address

    def extend(self,m,p,*args):
        self.sizes.append((p,*args))
        return 1

    def create(self,cases,transforms,skip=(),options=0):
        self.setup()
        n = len(cases)
        require(0<n<=128 and 0<len(transforms)<=128,"Synthetic bounds")
        self.put(EFL+116,h16(n)+h16(len(transforms))+h16(n)+h16(16*n)+u32(options))
        self.put(EFL+0x8C,u32(0x4000))
        self.put(STORE,bytes(56*n))
        for j,bits in enumerate(transforms):
            self.put(DATA+16*n+4*j,u32(0x4000+32*j))
            self.put(DATA+0x4000+32*j,u32(0)+u32(bits))
        for j,(kind,flags,t) in enumerate(cases):
            where = 0x1000+16*j
            first = (where<<8)|t
            self.put(DATA+16*j,u32(first)+u32(kind)+u32(0)+u32(flags))
            self.put(DATA+where,u32(0 if j in skip else 1)+u32(2))

    def members(self):
        p = self.word(O+0x1F0)
        nodes = []
        while p:
            require(p==PARTS+640*len(nodes) and len(nodes)<128,"Generator list order")
            nodes.append(p)
            p = self.word(p+8)
        return nodes


def constructors(m):
    for fill in (0,71,255):
        for i in (5550,5937):
            m.put(PARTS,bytes([fill])*448+b"edge")
            require(m.call(i,PARTS)==PARTS and m.word(PARTS+12)==7 and m.get(PARTS+4,8)==bytes(8) and
                    m.word(PARTS+24)==FULL and m.word(PARTS+148)==256 and m.get(PARTS+448,4)==b"edge",
                    "Generator common state")
        for offset,a,b in ALL:
            n = width(25 if b in (4138,6224) else 0)
            for fails in (False,True):
                m.actions.clear()
                m.failed = ("alloc",0) if fails else None
                p = m.call(a,n,16)
                require(p==(0 if fails else PARTS) and m.actions==[(m.tags[a],n)],"Allocator identity")
            m.put(PARTS,bytes([fill])*n+b"edge")
            p = m.call(b,PARTS)
            require(p==PARTS and m.word(p)==m.r["table",b] and m.get(p+n,4)==b"edge" and
                    m.word(p+12)==7 and m.word(p+60)==(0x2000001B if n==584 else 27) and
                    m.get(p+16,16)==u32(FULL)+u32(0)+u32(FULL)+u32(0) and m.word(p+148)==256 and
                    (n==448 or bool(m.word(p+0x214)&0x8000000)==(b==6224)),"Constructor and guard")


def selection(m):
    m.create([(0,0,0),(1,0,0)],[4])
    for bit in range(32):
        flag = 1<<bit
        for status,owner,global_ in product((0,1),repeat=3):
            m.put(MAN+0x130,u32(global_*flag))
            m.put(O+0x114,u32((owner*flag<<16)&FULL))
            m.put(STORE+60,u32(status*flag))
            reject = status and (global_ or owner and bit<8)
            require(m.call("allow",O,1)==int(not reject),"Runtime row disallow bits")
    m.put(MAN+0x130,u32(0))
    m.put(O+0x114,u32(0))
    m.put(STORE+60,u32(0))
    for bit in range(32):
        flag = 1<<bit
        for x,y,p,q in product((flag,flag^FULL),repeat=4):
            m.put(O+0x1C8,u32(x)+u32(y))
            m.put(DATA+0x1010,u32(p)+u32(q))
            require(m.call("allow",O,1)==int(bool((x&p) and (y&q))),"Both descriptor masks")
    for key in (0,1,255):
        m.put(DATA+16,u32(key))
        require(m.call("allow",O,1)==0,"No descriptor")

def branch(m,cases,hidden=(),options=0,related=0,suppressed=False,failure=None):
    m.create(cases,[0,4,8,12,5],skip=hidden,options=options)
    m.put(O+0x1D0,u32(related))
    m.put(O+240,u32(0x180001|(0x20000 if suppressed else 0)))
    m.failed = failure
    aggregate = bool(options&15 and not suppressed and not related)
    active = [j for j in range(len(cases)) if j not in hidden]
    if aggregate and active:
        active = [0]
    act,started,chain = [],[],[]
    flag = 0
    for k,j in enumerate(active):
        kind,flags,_ = cases[j]
        chosen = MULTI if aggregate else factory(kind,flags)
        if chosen:
            at,a,b = chosen
            n = 448 if aggregate else width(kind)
            act.append((m.tags[a],n))
        if not chosen or failure==("alloc",k):
            flag = 0x2000000
            break
        p = PARTS+640*k
        chain.append((p,b,n))
        started.append((p,O,j,k))
        if failure==("init",k):
            flag = 0x4000000
            break
    if not active:
        flag = 0x1000000
    count = len(started)-int(flag==0x4000000)
    result = m.call(19138,O,extra=m.commands)
    source = (P if related else T) if options&15 and not suppressed else 0
    require(result==int(not flag) and m.actions==act and m.started==started and
            m.members()==[p for p,_,_ in chain] and m.word(O+0x1D4)==source and
            m.get(O+0x1E0,2)==h16(count) and m.word(O+240)&0x7080000==flag|(0x80000 if aggregate else 0),
            "Generator filtering, link order and outcomes")
    for p,b,n in chain:
        require(m.word(p)==m.r["table",b] and m.r[b] in m.trace and m.get(p+n,4)==b"end!",
                "Constructed class and guard")


def branches(m):
    for kind,flag in product(range(256),(0,0xF0)):
        branch(m,[(kind,flag,0)])
    for kind in ALTERNATE:
        for flag in (1,2,4,8,16,32,64,128,256,0x80000000):
            branch(m,[(kind,flag,0)])
    cases = [(0,16,1),(2,128,4),(25,16,4),(9,0,2),(25,0,4)]
    for opts,related,suppress,skip in product((0,1,2,4,8,16,255),(0,T),(False,True),
                                              ((),(0,1),(3,4),tuple(range(5)))):
        branch(m,cases,skip,opts,related,suppress)
    for fault in ("init","alloc"):
        for i in range(4):
            branch(m,cases,(1,),failure=(fault,i))
        branch(m,cases,(1,),1,failure=(fault,0))
    branch(m,[(1,0,0),(255,0,1),(2,0,2)])
    branch(m,[(1,0,0),(255,0,1),(2,0,2)],(1,))

# Size beyond the 96-byte linked-owner prefix, indexed by the second option nibble.
SIZES = (64,112,96,144,112,144,128,64,160,0,0,0,0,0,0,0)


def transforms(m):
    m.setup()
    for b,n in enumerate(SIZES):
        require(m.call(5837,b)==n,"Related effect size")
    for p,lane,cap,request in product((0,WORK),(0,1,2,FULL),(0,4,8,512),(0,4,8,12,512,516)):
        m.put(MAN+104,u32(p)+u32(cap))
        target = (p+lane*cap)&FULL if p and 0<request<=cap else 0
        require(m.call(19032,MAN,lane,request)==target,"Scratch lane")
    m.create([(0,0,0)],[0,1,2,4,8,12])
    for fill in (0,71,255):
        for source,bits in enumerate((0,1,2,4,8,12)):
            for compact in (0,2,7):
                m.put(MEMBERS,bytes([fill])*304+b"edge")
                m.call(2988,MEMBERS,O,source,compact)
                require(m.get(MEMBERS+256,13)==u32(O)+u32(DATA+0x4000+source*32)+
                        h16(source)+h16(compact)+bytes([3 if bits&4 else 1]) and
                        m.get(MEMBERS+272,1)==bytes([fill&240]) and
                        m.get(MEMBERS+288,20)==bytes(16)+b"edge","Transform descriptor")
        for rel in (0,0x4000):
            m.put(EFL+140,u32(rel))
            m.put(MEMBERS,bytes([fill])*304+b"edge")
            m.call(2987,MEMBERS,O)
            require(m.get(MEMBERS+256,13)==u32(O)+u32(DATA+rel if rel else 0)+bytes(4)+b"\1" and
                    m.get(MEMBERS+272,1)==bytes([fill&240]) and
                    m.get(MEMBERS+288,20)==bytes(16)+b"edge","Single descriptor")
    for p in (0,STORE,STORE+16):
        m.put(MEMBERS+292,u32(p)+u32(8)+u32(16))
        for turn in range(2):
            m.call(2983,MEMBERS,extra={REMOVE:lambda *_:0})
            expected = [(REMOVE,POOL,p)] if p and not turn else []
            require([e[:3] for e in m.events]==expected and m.get(MEMBERS+292,12)==
                    (bytes(12) if p else u32(0)+u32(8)+u32(16)),"Transform release")


def compaction(m):
    types = (0,25,1,5,9)
    layouts = ((0,0,0,0,0),(4,3,2,1,0),(1,4,2,4,1),(1,0,0,3,2))
    for row,linked,extra,b in product(layouts,(False,True),(False,True),range(16)):
        cases = [(kind,16,t) for kind,t in zip(types,row)]
        m.create(cases,[0,4,8,12,5],options=b<<4)
        if linked:
            m.put(O+0x1D0,u32(T))
        require(m.call(19138,O,extra=m.commands)==1,"Constructor set")
        nodes = m.members()
        sizes = [8,0,32,0,16] if extra else [0]*5
        sources = list(dict.fromkeys(row))
        count = len(sources)
        for p,t,n in zip(nodes,row,sizes,strict=True):
            m.put(p+24,h16(255)+h16(t)+u32(n))
        require(m.call(19135,O,extra=m.commands)==1,"Build distinct members")
        end = count*304+sum(sizes)
        needed = end+(SIZES[b]+96 if linked else 0)
        require(m.word(O+0x1E4)==count*0x10001 and m.word(O+0x1F4)==MEMBERS and
                m.word(O+0x1F8)==(MEMBERS+end if linked else 0) and m.word(O+0x1EC)==needed and
                m.get(MEMBERS+needed,4)==b"end!" and m.events[1][1:4]==(POOL,needed,16),
                "Member count, aligned allocation and tail")
        tail = MEMBERS+count*304
        calls = []
        for p,t,n in zip(nodes,row,sizes,strict=True):
            k = sources.index(t)
            a = MEMBERS+k*304
            require(m.get(p+20,8)==u32(a)+h16(k)+h16(t) and
                    m.get(a+256,12)==u32(O)+u32(DATA+0x4000+32*t)+h16(t)+h16(k),"Compact indices")
            if n:
                calls.append((p,tail))
                tail += n
        require([e[:2] for e in m.sizes]==calls and tail==MEMBERS+end,"Per-generator reservations")
    for opts,fail in product((0,2),("ok","member","scratch")):
        m.create([(0,0,0)],[4],options=opts)
        require(m.call(19138,O,extra=m.commands)==1,"Single generator")
        m.put(PARTS+24,bytes(4))
        m.failed = fail
        if fail=="scratch":
            m.put(MAN+104,u32(0))
        error = 0x2000000 if fail=="member" else 0x4000000 if not opts and fail=="scratch" else 0
        require(m.call(19135,O,extra=m.commands)==int(not error) and
                m.word(O+240)&0x7000000==error and m.word(O+0x1E4)==(0 if error else 0x10001),
                "Aggregate bypass and distinct failure paths")

def deletion(m):
    m.inject(m.val(5939,124),bytes(32))
    m.bind(m.val(5551,60),MAN)
    hooks = {**m.commands,REMOVE:lambda *_:0,m.r[5124]:lambda *_:0}
    for i in (5551,5939):
        for side,resource in product((0,WORK),(0,STORE)):
            m.put(PARTS,bytes(448))
            m.put(PARTS+40,u32(resource))
            m.put(PARTS+424,u32(side)+u32(7)+u32(8))
            released = ([(REMOVE,POOL,WORK)] if side and i==5939 else [])
            if resource:
                released.append((m.r[5124],MAN,STORE))
            require(m.call(i,PARTS,extra=hooks)==PARTS and [e[:3] for e in m.events]==released and
                    m.word(PARTS)==m.val(5551,56) and not m.word(PARTS+40) and
                    (not side or i!=5939 or not any(m.get(PARTS+424,12))),"Base cleanup")
    for off,a,b in ALL:
        for resource in (0,STORE):
            m.put(PARTS,bytes(584))
            m.call(b,PARTS)
            m.put(PARTS+40,u32(resource))
            m.call(b+1,PARTS,extra=hooks)
            calls = ([(m.r[5124],MAN,STORE)] if resource else [])+[(REMOVE,POOL,PARTS)]
            require([e[:3] for e in m.events]==calls and m.word(PARTS)==m.val(5551,56),
                    "Deleting slot, resource before pool")
    for kind,high,failure in product(CASES,(0,16),("init","alloc","member")):
        m.create([(kind,high,0)]*2,[0])
        m.failed = failure if failure=="member" else (failure,1)
        def attach(cpu,p,*args):
            cpu.put(p+24,u32(0))
            return cpu.init(cpu,p,*args)
        selected = factory(kind,high)[2]
        table = m.r["table",selected]
        methods = {**hooks,load_word(m.im,table+24):attach}
        require(m.call(19126,O,extra=methods)==0 and not m.members() and not m.word(O+0x1E0) and
                [e[2] for e in m.events if e[0]==REMOVE]==([PARTS] if failure=="alloc" else [PARTS,PARTS+640])
                and m.word(O+240)&0x7000000==(0x4000000 if failure=="init" else 0x2000000),
                "Enclosing failure cleans even an uncounted tail")


def survey(images):
    rows = lookup(images)
    first = None
    for reg in REGIONS:
        m = G(images[reg],reg,rows[reg])
        constructors(m)
        selection(m)
        branches(m)
        transforms(m)
        compaction(m)
        deletion(m)
        actual = {i:n for i,n in m.summary.items() if isinstance(i,int) and i not in (22251,19126)}
        require(not first or actual==first,"Different generator coverage")
        first = actual
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in first.items()}

def registry(images):
    rows = lookup(images)
    header = ("condition kind bytes alignment allocate construct delete "+
              " ".join(reg+"_"+k for reg in REGIONS for k in ("table","init","extend","stop")))
    out = ["\t".join(header.split())]
    for choice in ALL:
        off,a,b = choice
        if choice==MULTI:
            name,key = "aggregate",None
        elif choice in ALTERNATE.values():
            key = next(k for k,v in ALTERNATE.items() if choice==v)
            name = "high"
        else:
            key = next(k for k,v in CASES.items() if choice==v)
            name = "low" if key in ALTERNATE else "any"
        line = [name,"-" if key is None else str(key),str(width(key)),"16",
                *(f"J12-{k:05d}" for k in (a,b,b+1))]
        for reg in REGIONS:
            table = rows[reg]["table",b]
            for p in (table,*(load_word(images[reg],table+d) for d in (24,28,44))):
                line.append(f"0x{p:08X}")
        out.append("\t".join(line))
    return ("\n".join(out)+"\n").encode()
