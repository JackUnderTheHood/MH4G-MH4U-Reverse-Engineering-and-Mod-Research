"""Exercise texture dimensions, child surfaces and renderer service startup on synthetic data."""
from itertools import product

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, f32, zero, const, measure
from replay_native import ARENA, BASE, u32, h16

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
HUNT = ARENA+0xe0000
SERVICE = BASE+0x54

STARTS = (12439,12356,12363,12374,12380,12386,12440,12441,21248,12378,12381,12382,12383,12384,12387,12389,12390,12391,12393,12394,12396,12398,
          12399,12400,12403,14080,14092,19986,21265)


def lookup(images):
    starts = recover(images,{12378:(0,0x3dc),14092:(0,0x31c)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((12378,12,12434),(12378,0x144,12403),(12378,0x194,12400),(12378,0x250,12398),
                      (12378,0x378,12431),(12378,0x524,12433),(12403,16,173),
                      (12400,0x2c,12381),(12400,0x7c,12393),(12400,0x90,12396),
                      (12398,0xbc,21265),(12398,0xd0,12396),
                      (12396,0xa8,12384),(12396,0x2f8,12383),(12396,0x3f8,12363),
                      (12396,0x4a8,12356),(12396,0x530,10275),(12384,0x68,12382),
                      (12383,0x28,12389),(12383,0x70,12387),(12383,0x90,12386),(12383,0xa0,12390),
                      (12389,0x98,12298),(12389,0xe0,12380),(12389,0xec,12441),(12389,0xfc,21248),
                      (14092,0x14,165),(14092,0x220,12310),(14092,0x22c,12309),(14092,0x238,14080),
                      (14092,0x260,14074),(14092,0x278,14071),(14092,0x298,857),(14092,0x2c4,11386),
                      (14080,0x120,12400),(14080,0x13c,12391),(14080,0x168,12394),
                      (14080,0x560,19986),(14080,0x5e0,19985),(14080,0x764,12399),(12394,0x70,12300)))
        targets(im,r,((12363,0x204,12374),(12356,0x180,12374),(12380,0x8c,12440),(12440,0x250,12439),(12380,0xa4,12433),
                      (12394,0x2c,12441),(12394,0x3c,21248),(21248,0x40,12431),(12374,0x94,12298)))
        for k,i,off in (("alloc",173,0x18),("surface",12403,0x34),("device",12398,0x104),
                        ("texture",12400,0xc4),("display",12378,0x4a4),("system",14080,0x3f0),
                        ("memory",12389,0x124),("origin",12381,0x30),("parameters",12393,0x17c),
                        ("codes",12387,0xe8),("cube",12390,0x140),("resource",14092,0x31c),("published",14092,0x324),
                        ("class",14092,0x328),("defaults",14092,0x32c),("initial",14092,0x334),
                        ("registry",14092,0x340),("messages",14092,0x358),("inline",12310,0x34),
                        ("slot2",12396,0x5a8),("slot5",12396,0x5ac),("lock",21265,0x1d0),("limit",12440,0x25c),("transfer",12380,0xb0),
                        ("aux",12380,0xb4),("child2",12363,0x3cc),("child5",12356,0x294)):
            r[k] = load_word(im,r[i]+off)
        require(r["surface"]==load_word(im,r[12396]+0x5a4) and r["device"]==load_word(im,r[12394]+0x80),
                "Shared device and allocation service")
    return starts


def words(*values):
    return b"".join(map(u32,values))


class Texture(Fixture):
    budget = 300000
    seconds = 6

    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(device=OWNER,memory=PARAM,system=PEER,registry=ROSTER,messages=STATE,published=0)
        self.data(r["alloc"],32)
        self.data(r["initial"],128)
        self.data(r["defaults"],32)
        self.uc.mem_write(r["initial"]+64,f32(0,1,0,0))
        for j,k in enumerate(("surface","class","inline","slot2","slot5","transfer")):
            self.data(r[k],32)
            self.uc.mem_write(r[k]+24,words(j<<23,321+j))
            self.uc.mem_write(r["alloc"]+4*j,u32(SYS+128*j))
            self.put(SYS+128*j,u32(VT))
        self.put(VT+32,u32(SERVICE))
        self.put(VT+36,u32(SERVICE+4))
        self.bind(r["limit"],1024)
        self.bind(r["lock"],0)
        self.put(OWNER+0x8a80,u32(HUNT))
        self.put(VT+44,u32(SERVICE+16))
        self.put(VT+56,u32(SERVICE+8))
        self.put(PEER,u32(VT+128))
        self.put(VT+184,u32(SERVICE+12))
        require(self.end<=r["published"]<self.after-4,"Publication outside executable code")
        self.uc.mem_protect(r["published"]&~4095,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.stores = {r[10275]:lambda cpu,a,*rest:a,r[12298]:const(DATA),SERVICE+8:zero,
                       SERVICE:const(QUEST),SERVICE+16:const(DATA+0x8000),SERVICE+4:const(CHILD)}

BITS = (0,16,16,32,16,8,8,16,32,32,16,4,8,32,4,4,8,24,24,32,16)


def grid(x,y,level,fmt):
    x,y = max(1,x>>level),max(1,y>>level)
    if fmt in (11,12):
        return ((x+3)//4*(8 if fmt==11 else 16),(y+3)//4)
    return ((x*BITS[fmt]//8+3)&~3,y)


def geometry(m):
    for fmt in range(23):
        require(m.call(12382,fmt)==(BITS[fmt] if fmt<len(BITS) else 0),"Nominal bits")
    for fmt,x,y,level in product(range(21),(1,2,3,4,5,8,13,64),(1,3,4,5,16,31),(0,1,3,7)):
        m.call(12384,OUT,x,y,level,stack=(fmt,),allow=((OUT,8),))
        require(m.get(OUT,8)==words(*grid(x,y,level,fmt)),"Level pitch and rows")
    for kind,place in product((0,1,2,4,5),(0,1,2)):
        m.put(OUT,bytes([33])*36)
        m.call(12381,OUT,kind,place,allow=((OUT,28),))
        require(m.word(OUT)==m.r["origin"] and m.get(OUT+16,4)==bytes([kind,place,33,33])
                and m.get(OUT+20,8)==bytes(8) and m.word(OUT+28)==0x21212121,"Base header")
    for fmt,x,y,levels,flag in product((3,6,10,11,12),(8,64),(8,31,64),(0,1,3),(0,32,256,512)):
        m.put(OUT,bytes(140))
        m.call(12393,OUT,2,x,y,stack=(1,levels,1,fmt,flag,0,0),allow=((OUT,140),))
        effective = levels or max(x,y).bit_length()
        require(m.word(OUT+28)==x|(y<<16) and m.word(OUT+32)==0x20010001|(effective<<8)
                and m.word(OUT+36)==fmt|(flag<<8) and m.word(OUT+40)==m.word(m.r["parameters"]+4*fmt),
                "Texture header and automatic level count")
        if levels:
            rounded = 1<<(y-1).bit_length()
            sx = x*(2 if flag&768 else 1)
            sy = y*(2 if flag&512 else 1)
            ry = rounded*(2 if flag&512 else 1)
            def size(height):
                return sum(a*b for a,b in (grid(sx,height,j,fmt) for j in range(levels)))
            amount = size(sy if flag&32 else ry)
            diff = size(ry)-amount
            m.call(12396,OUT,0,0,0,stubs=m.stores,allow=((OUT,140),))
            require(m.word(OUT+20)==amount and m.word(OUT+72)==diff and m.word(OUT+24)==DATA-diff
                    and m.word(OUT+28)==x|(rounded<<16) and m.word(OUT+76)==(y if flag&32 else rounded)
                    and m.word(OUT+84)==(sx<<16)|ry and m.word(OUT+100)==(DATA-diff)>>3,
                    "Logical extent, adjusted pointer and encoded dimensions")


def mapping(m):
    for fmt,x,y,layers,n in product((3,6,11,12),(8,64),(16,64),(1,3),(1,2,4)):
        m.put(OUT,bytes(140))
        m.call(12400,OUT,x,y,n,stack=(layers,fmt,0,0,0,0,0,0),stubs=m.stores,allow=((OUT,140),))
        pitches = [grid(x,y,j,fmt) for j in range(n)]
        sizes = [a*b for a,b in pitches]
        total = sum(sizes)
        require(m.word(OUT)==m.r["texture"] and m.word(OUT+20)==layers*total
                and m.word(OUT+32)>>28==(5 if layers>1 else 2),"Layer extent")
        for level,mode in product((0,n*layers-1),(0,3)):
            base = DATA+level//n*total+sum(sizes[:level%n])
            span = pitches[level%n][0]
            m.call(12391,CHILD,OUT,level,mode,stack=(0,),allow=((CHILD,12),(OUT,140)))
            require(m.get(CHILD,12)==words(base,span,span) and m.word(OUT+64)==(base if mode else 0),
                    "Selected address and two row lengths")
            m.call(12394,OUT,stubs=m.stores,allow=((OUT,140),))
            require(not m.word(OUT+64) and not m.events,"Local unmap")


def transfer(m):
    for n in (8,64,1024,1032,2048,2096,4064):
        for request in (12380,12440):
            for fallback in (False,True):
                m.put(CHILD,bytes(48))
                blocks = []
                def take(cpu,ctx,size,align,_):
                    p = DATA+8192+len(blocks)*2048
                    blocks.append((p,size,align))
                    return p
                stubs = {**m.stores,SERVICE:take,SERVICE+16:zero if fallback else take}
                if request==12380:
                    p = m.call(12380,OUT,ROSTER,n,128,stubs=stubs,allow=((CHILD,48),(DATA+8192,16384)))
                    require(p==CHILD and m.word(CHILD)==m.r["aux"] and m.word(CHILD+8)==1,"Staging object")
                else:
                    require(m.call(12440,CHILD,ROSTER,n,128,stubs=stubs,
                                   allow=((CHILD,48),(DATA+8192,16384)))==1,"Staging ready")
                count = (n+1023)//1024
                require(m.word(CHILD+44)==count,"Staging count")
                if count==1:
                    require(m.get(CHILD+28,12)==words(ROSTER,blocks[0][0],n),"Single span")
                    parts = blocks
                else:
                    p = blocks[0][0]
                    require(m.word(CHILD+40)==p and blocks[0][1:]==(12*count,16),"Staging table")
                    parts = blocks[1:]
                    for j,(part,size,align) in enumerate(parts):
                        require(m.get(p+12*j,12)==words(ROSTER+1024*j,part,size),"Span metadata")
                require(len(parts)==count and all((size,align)==(min(1024,n-1024*j),128)
                        for j,(part,size,align) in enumerate(parts)),"Transfer sizes")
                raw = bytes((i*29+i//1024)&255 for i in range(n))
                m.put(PARAM,raw)
                m.call(12441,CHILD,PARAM,allow=tuple((a,b) for a,b,c in parts))
                require(b"".join(m.get(a,b) for a,b,c in parts)==raw,"Scatter copy")
                m.call(12439,CHILD,stubs=stubs,allow=((CHILD,48),(DATA+8192,16384)))
                released = [b for pc,a,b,c,d in m.events if pc==SERVICE+8]
                require(released==[a for a,b,c in parts]+([blocks[0][0]] if count>1 else [])
                        and m.word(CHILD+32)==m.word(CHILD+40)==0,"Stage retirement")
    for size in (8,2048):
        m.put(CHILD,bytes(48))
        no_memory = {**m.stores,SERVICE:zero,SERVICE+16:zero}
        require(m.call(12440,CHILD,DATA,size,16,stubs=no_memory,allow=((CHILD,48),))==0,
                "Allocation refused")
    for active,count in product((0,1),(0,2,4)):
        m.put(OWNER+0x8a84,u32(count))
        m.put(CHILD+8,u32(1))
        m.call(21248,OWNER,CHILD,allow=((OWNER+0x8a84,4),(CHILD+8,4),(HUNT+count*4,4)))
        require(m.word(HUNT+count*4)==CHILD and m.word(OWNER+0x8a84)==count+1
                and m.word(CHILD+8)==2,"Retain a transfer")
        m.put(OWNER+0x6bfc,words(PEER if active else 0,0,HUNT+64,0))
        m.put(PARAM,u32(85))
        value = m.call(21265,OWNER,SPEC,CHILD,OUT,stack=(PARAM,0),
                       allow=((HUNT+64,12),(OWNER+0x6c08,4),(PARAM,4)))
        require(value==(PEER if active else 0) and m.word(OWNER+0x6c08)==active
                and m.get(HUNT+64,12)==(words(SPEC,CHILD,OUT) if active else bytes(12)),
                "Named surface registration")
        m.put(HUNT+64,bytes(12))
        m.put(OWNER+0x6bfc,bytes(16))


def children(m):
    for kind,idx in product((2,5),range(4)):
        fmt = 3 if kind==2 else 19
        m.put(OUT,bytes(140))
        m.call(12393,OUT,2,64,32,stack=(1,4,1,fmt,0,0,0),allow=((OUT,140),))
        m.put(OUT+16,bytes([kind,0]))
        m.put(OUT+76,u32(32))
        m.put(OUT+24,u32(DATA))
        size = 76 if kind==2 else 72
        m.put(CHILD,bytes(size)+bytes([113]))
        m.call(12363 if kind==2 else 12356,CHILD,OUT,idx,stubs=m.stores,allow=((CHILD,size),))
        require(m.word(CHILD)==m.r["child"+str(kind)] and m.word(CHILD+16)==OUT
                and m.get(CHILD+24,4)==h16(64>>idx)+h16(32>>idx) and m.get(CHILD+28,1)==bytes([idx])
                and m.word(CHILD+32)==(0x8058 if kind==2 else 0x88f0) and m.word(CHILD+40)==DATA
                and m.get(CHILD+size,1)==bytes([113]),"Child view and parent")
    for addr,flag in product((0,DATA),(0,32)):
        m.put(OUT,bytes(64))
        diff = 128 if flag and not addr else 0
        m.call(12374,OUT,32,15,3,stack=(0,1,flag,3,addr),stubs=m.stores,allow=((OUT,20),))
        require(m.get(OUT,16)==words(DATA-diff,DATA-diff,flag,diff)
                and bool(m.events_of(12298))==bool(not addr),"Inherited or new view")
    for fmt,typ,prev in product((3,8,11,18,19,20),(2,6),(0,CHILD)):
        m.put(OUT,bytes(140))
        m.put(OUT+20,words(4096,prev,0,typ<<28,fmt))
        m.call(12389,OUT,0,stubs=m.stores,allow=((OUT,140),))
        require(m.word(OUT+24)==(prev or DATA)
                and bool(m.events_of(12298))==bool(not prev),"Acquire once")
    for typ,entry in ((2,12387),(6,12390)):
        for fmt,n in product((3,6,11,12),(1,3)):
            m.put(OUT,bytes(140))
            m.put(OUT+20,words(12288,DATA,0,typ<<28|n<<8,fmt))
            m.call(entry,OUT,n,0x6752,1,stack=(64,32,12288,0),stubs=m.stores,allow=((OUT,140),))
            table = m.r["cube" if typ==6 else "codes"]
            require(m.word(OUT+84)==(64<<16)|32 and m.word(OUT+92)==(n-1)<<16
                    and m.word(OUT+96)==m.word(table+4*fmt) and m.word(OUT+100)==DATA>>3,
                    "Encoded descriptor fields")
            if typ==6:
                require(m.get(OUT+104,20)==words(*(((DATA>>3)+j*256)&(0x3fffff if j==5 else 0xc03fffff) for j in range(1,6))),
                        "Five additional addresses")
            m.put(OUT+40,u32(0x67521401))
            m.call(12383,OUT,0,64,32,stubs=m.stores,allow=((OUT,140),))
            require(m.r[entry] in m.trace and m.word(OUT+44)==DATA,"Descriptor selection")
    for size,missing in product((8,16,32,256,512),(0,1)):
        m.put(SPEC,bytes(4096))
        for entry in (12386,12399):
            m.put(OUT,bytes(140))
            m.put(QUEST,bytes([91])*2048)
            data = 0 if missing else SPEC
            if entry==12386:
                m.call(entry,OUT,1,0,size,stack=(data,),stubs=m.stores,allow=((OUT,140),(QUEST,2048)))
            else:
                m.call(entry,OUT,size,1,1,stack=(13,0,0,0,0,0,data),stubs=m.stores,
                       allow=((OUT,140),(QUEST,2048),(DATA,size*4)))
                require(m.word(OUT+20)==size*4 and m.word(OUT+32)>>28==1,"Linear resource")
            rows = {16:16,256:128,512:256}.get(size,0) if data else 0
            require(m.word(OUT+80)==(QUEST if rows else 0),"Optional lookup data")
            if rows:
                require(m.get(QUEST+4,8)==words(rows-1,rows)
                        and m.get(QUEST+12+rows*4,1)==bytes([91]),"Lookup extent")

def display(m):
    for addr in (0,CHILD):
        p = m.call(12403,140,16,stubs={SERVICE+4:const(addr)})
        require(p==addr and m.events==[(SERVICE+4,SYS,140,16,321)],"Surface allocator")
    for capacity,kind,offset in product((8192,8319,8320,8448),(2,5),(0,1,128,129)):
        m.put(OUT,bytes(140))
        m.put(PEER,bytes(140))
        m.put(PEER+8,u32(7))
        m.put(PEER+16,words(0x100,capacity,ROSTER,0,kind<<28))
        m.put(PEER+68,u32(998))
        m.call(12393,OUT,2,64,32,stack=(1,1,1,3,0,0,0),allow=((OUT,140),))
        m.call(12396,OUT,PEER,offset,0,stubs=m.stores,allow=((OUT,140),(PEER+8,4)))
        pos = (offset+127)&~127
        share = capacity>=8192+pos and kind==2
        require(m.word(OUT+48)==(PEER if share else 0) and m.word(PEER+8)==7+share
                and m.word(OUT+24)==(ROSTER+pos if share else DATA),"Aligned reuse or fresh storage")
    m.put(PEER,u32(VT+128))
    m.put(OWNER+0x6bfc,bytes(16))
    for x,y in ((400,240),(256,400),(320,240),(640,240)):
        m.put(OUT,bytes(140))
        m.call(12398,OUT,SPEC,STATE,x,stack=(y,1,1,3,2,0,2,0),stubs=m.stores,allow=((OUT,140),(CHILD,76),(QUEST,4)))
        require(m.r[21265] in m.trace and m.word(OUT+28)&0x40000000,"Named route")
    for (x,y),f,b,c in product(((400,240),(256,400),(320,240),(640,240)),(0,1),(0,1,2),(0,1<<17)):
        m.put(OUT,bytes(320))
        m.put(SPEC,words(x,y,f,b,c,2))
        m.put(OWNER+0x6bfc,bytes(16))
        rows = []
        def alloc(cpu,p,n,a,key):
            loc = CHILD+256*(1+len(rows))
            rows.append((loc,n))
            return loc
        nvec = []
        def vector(cpu,ctx,n,a,key):
            nvec.append(n)
            return QUEST+256*len(nvec)
        stubs = {**m.stores,SERVICE+4:alloc,SERVICE:vector}
        m.call(12378,OUT,SPEC,stubs=stubs,allow=((OUT,304),(CHILD,0x2000),(QUEST,4096)))
        count = 6 if c else 5
        color,depth,third,half,quarter,extra = [CHILD+256*j for j in range(1,12,2)]
        require(nvec==[4]*count and [size for p,size in rows]==[140,76,140,72]+[140,76]*(count-2)
                and m.get(OUT+288,12)==words(2,f,b) and m.word(OUT+16)==c,"Surface inputs and allocations")
        require(m.get(OUT+212,16)==words(*([depth]*4)) and m.get(OUT+236,20)==words(color,color,color,0,color)
                and m.get(OUT+260,8)==words(half,quarter) and m.get(OUT+280,8)==words(extra if c else 0,third)
                and m.word(color+8)==m.word(depth+8)==4,"Primary and auxiliary bindings")
        for j in range(16):
            a = extra if c and j==9 else color
            require([m.word(OUT+n+4*j) for n in (20,84,148)]==([0]*3 if j<2 else [a,depth,a]),
                    "Display slots")
        rx,ry = 1<<(x-1).bit_length(),1<<(y-1).bit_length()
        for p,fmt in ((color,3),(depth,19)):
            require(m.word(p+20)==rx*y*(4<<b) and m.word(p+72)==rx*(ry-y)*(4<<b)
                    and m.word(p+36)==fmt|0x2000|(b<<16)|((f<<30) if p==color else 0)
                    and m.word(p+76)==y,"Padded primary span and flags")
        for p,k in ((third,0),(half,1),(quarter,2)):
            require(m.word(p+20)==(rx*ry*4)>>(2*k),"Secondary extent")
        if c:
            require(m.word(extra+36)==9,"Optional descriptor")
    for cycle in range(2):
        m.writes.clear()
        m.run("release",m.r[12378]+0x504,OUT,stubs=m.stubs_for(12433))
        calls = [e[0] for e in m.events_of(12433)]
        require(calls==([] if cycle else [depth]*4+[color]*4+[half,quarter,extra,third])
                and all(OUT<=p<=OUT+288-n for p,n in m.writes),"Paired cleanup")
    require(m.summary.pop("release")==2,"Interior cleanup calls excluded from entry count")

def startup(m):
    seeds = (0,1,12345,0xffffffff,0x61a8,1)
    states = {}
    for seed in seeds:
        m.put(OUT,bytes([73])*20)
        m.call(19986,OUT,seed,allow=((OUT,16),))
        state = m.get(OUT,16)
        require(m.word(OUT+16)==0x49494949 and state==states.setdefault(seed,state),"Repeatable seed")
    require(len(set(states.values()))==len(set(seeds)),"Seed perturbation")
    m.put(OUT,states[12345])
    m.writes.clear()
    sample = bytes(m.run("next",m.r[19985],OUT)>>8&255 for j in range(1024))
    require(m.summary.pop("next")==1024 and len(set(sample))>200
            and all(OUT<=p<=OUT+16-n for p,n in m.writes),"Random stream check")
    for active in (0,1):
        rows,requests = [],[]
        def alloc(cpu,context,n,align,word):
            rows.append(n)
            return CHILD+256*len(rows)
        def memory(cpu,a,b,place,n):
            requests.append((cpu.stack(),cpu.stack(1)))
            return DATA+4096*len(requests)
        def scratch(cpu,*args):
            return DATA+0x8000+4096*cpu.word(OWNER+0x8a84)
        m.put(OUT,bytes([213])*2048)
        m.put(OWNER+0x8a84,u32(0))
        m.put(PEER+0xd0,u32(SPEC))
        m.put(SPEC+8,u32(3))
        m.put(PEER,u32(VT+128))
        stubs = {**m.stores,SERVICE+12:const(active*PEER),SERVICE+4:alloc,m.r[12298]:memory,SERVICE+16:scratch}
        m.call(14080,OUT,stubs=stubs,allow=((OWNER+0x8a84,4),(HUNT,24),(QUEST,2048),(OUT+0x338,56),
                                          (SPEC+8,4),(CHILD,0x4000),(DATA,0x10000)))
        sizes = [64,128,64,64,256,1024,2048]
        fields = (0x338,0x33c,0x340,0x35c,0x360,0x348,0x354)
        require(requests==[(n,128) for n in sizes] and rows==[140,48]*6+[140],"Startup memory requests")
        for i,(off,fmt,n) in enumerate(zip(fields,(6,10,6,6,3,6,13),sizes)):
            p = m.word(OUT+off)
            dest = DATA+4096*(1+i)
            require(p==CHILD+256*(2*i+1) and m.get(p+20,8)==words(n,dest)
                    and m.word(p+36)==fmt and not m.word(p+64),"Resource format and size")
            if i<6:
                require(m.word(HUNT+4*i)==p+256 and m.get(p+284,12)==words(dest,DATA+0x8000+4096*i,n),
                        "Staged upload target")
        require(m.word(OWNER+0x8a84)==6 and m.word(p+80)==QUEST and m.word(QUEST+8)==256,
                "Six queued transfers and one lookup")
        require(m.get(OUT+0x364,12)==words(*([PEER*active]*3)) and m.word(SPEC+8)==3+2*active
                and m.word(OUT+0x344)==m.word(OUT+0x34c)==SPEC*active,"Optional fallbacks")
        require(m.trace.count(m.r[19985])==1024 and m.get(DATA+0xd000,1024)==sample,
                "Four successive bytes per generated word")
    for a,b in ((2,3),(19,5)):
        allocations = []
        def malloc(cpu,ctx,size,align,key):
            allocations.append((ctx,size,align,cpu.word(m.r["published"])))
            return DATA+len(allocations)*0x1000
        m.put(ROSTER+0x74,u32(SPEC))
        m.put(OUT,bytes(0x400))
        m.bind(m.r["published"],0)
        stubs = {**m.stores,SERVICE:malloc,m.r[14080]:zero,m.r[14074]:const(QUEST),m.r[14071]:const(HUNT),
                 **m.stubs_for(857,11386)}
        m.call(14092,OUT,a,b,stubs=stubs,allow=((OUT,0x400),(m.r["published"],4),(CHILD,104)))
        require(allocations==[(SYS+128,size,16,OUT) for size in (4*a,8*b,98304,98304)]
                and m.word(OUT)==m.r["resource"] and m.get(OUT+20,20)==words(DATA+8192,0,b,DATA+4096,0)
                and m.word(OUT+44)==a and m.get(OUT+288,8)==words(DATA+12288,DATA+16384),
                "Publication, capacities and arenas")
        require(m.word(OUT+896)==CHILD and m.r[12309] in m.trace and m.events_of(14080)[0][0]==OUT
                and m.events_of(14074)[0][:3]==(OUT,2,SPEC) and m.events_of(14071)[0][:3]==(OUT,3,SPEC)
                and m.get(OUT+880,16)==words(QUEST,0,0,HUNT) and len(m.events_of(11386))==2,
                "Inline state, default textures, helper returns and subscriptions")


def survey(images):
    return measure(images,lookup,STARTS,Texture,(geometry,mapping,transfer,children,display,startup))
