"""Bounded request and bank selection. No playback, mixer, hardware or filesystem services."""

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, STACK, u32, h16
from stock_flow import REGIONS

MAN = ARENA+0x1000
RING = MAN+0x78d8
RING2 = MAN+0x88d8
QUEUE = MAN+0x9000
REQUEST = ARENA+0x10000
BANK = ARENA+0x11000
GROUPS = ARENA+0x12000
SAMPLES = ARENA+0x14000
DATA = ARENA+0x40000
INDEX = ARENA+0x80000
TOOLS = ARENA+0xb0000
SLOT = TOOLS+0x100
ARG = TOOLS+0x200
LAST = MAN+0x9900
MASK = 0xffffffff
CHECK = (2837,3450,5445,5446,19985,20811,20835,20840,20867,20975,21007,
         23230,23266,23267,23268,23269,23452,24457)


def lookup(images):
    sizes = {2837:0xa4,3450:0x5c,5445:0x64,5446:0x6c,19985:0x3c,
             20811:0x80,20835:0x50,20840:0x1bc,20867:0x180,20975:0x68,20047:0x64,5657:0x78,5054:0x58,
             23230:0x2c,23266:0x14,23267:0xc8,23268:0x1c,23269:0xc0,23452:0x114,
             24457:0x80,3449:0x78,5447:0x38,20905:0x80}
    found = recover(images,{i:(0,n) for i,n in sizes.items()})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((3449,0x58,3450),(3449,0x180,2837),(3449,0x80,173),(2837,0x28,2841),
                      (2837,0x70,2841),(3450,0x40,21153),(3450,0x60,173),
                      (5447,0x10,5445),(5447,0x170,5445),(5447,0x150,5446),
                      (5445,0x48,21153),(5445,0x110,21153),(5446,0x74,173),
                      (5446,0xd0,499),(5446,0x94,173),(5054,0x40,23230),
                      (5657,0x29c,21007),(20047,0x208,21007),(21007,0x44,20811),
                      (20811,0x38,316),(20811,0x8c,318),(20811,0x98,20975),
                      (20811,0xa8,21153),(20811,0xbc,21152),(20975,0x44,21153),
                      (20975,0x58,21153),(20835,0x74,20867),(20835,0x19c,23452),
                      (20835,0x45c,21153),(20835,0x470,21153),(20840,0x210,23266),
                      (20867,0x12c,23452),(20867,0x170,20840),(20867,0x214,20840),
                      (20867,0x198,23267),(20867,0x1f0,23269),(23269,0xdc,24457),
                      (23269,0x110,19985),(23269,0x11c,"mod"),(20905,0x40,23268)))
        require(tail(im,r[20811]+0x80)==r[318],"Unlock without reservation")
        for k,offset in enumerate((0x420,0x6c,0x84,0x9c,0xb4,0x1dc,0x304)):
            require(load_word(im,r[20835]+0x50+4*k)==r[20835]+offset,"Command branch")
        r["bridge"] = load_word(im,r[20867]+0x268)
        r["descriptor"] = load_word(im,r[5446]+0x19c)
        require(r["descriptor"]==load_word(im,r[5447]+0x180) and
                r["descriptor"]==load_word(im,r[5445]+0x158),"Request class identity")
        r["manager"] = load_word(im,r[23269]+0x290)
        require(tail(im,r["bridge"]+16)==r[20905] and
                load_word(im,r["bridge"]+20)==r["manager"],"Selection bridge")
    return found


class Sound(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.bind(r["manager"],MAN)
        # Only the allocator tag is needed from the zero-initialized descriptor page.
        page = (r["descriptor"]+28)&~4095
        require(page>=0x100000+len(image) and page+4096<ARENA,"Unexpected class page")
        self.uc.mem_map(page,4096,self.lib.UC_PROT_READ)
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        require(all(any(p<=addr<=p+n-width for p,n in allow) for addr,width in self.writes),
                f"Unplanned sound write in {i}")
        return result


def install(m):
    m.put(TOOLS,u32(TOOLS+32))
    # Stub targets here are tokens for synthetic allocation and free.
    m.put(TOOLS+32+36,u32(m.r[316]))
    m.put(TOOLS+32+56,u32(m.r[318]))
    return {m.r[173]:lambda *_:TOOLS, m.r[318]:lambda *_:0, m.r[21153]:lambda *_:0,
            m.r[316]:lambda *_:INDEX}


def directory(m):
    for length,limit in product((0,1,30,31,32,33,57,64,70),(2,16,64)):
        m.put(REQUEST+8,u32(DATA)+u32(0)+u32(length+2))
        m.put(DATA,b"S"*length+b"\0X")
        m.put(ARG,b"?"*80)
        kept = min(length,limit-1)
        count = m.call(2837,REQUEST,ARG,limit,allow=((REQUEST+12,4),(ARG,limit)))
        require(count==kept and m.word(REQUEST+12)==length+1 and
                m.get(ARG,80)==b"S"*kept+b"\0"+b"?"*(79-kept),"Buffered label bound")
    for size in (0,1,2,3,4,5,16,31,32,127,150,256):
        m.put(REQUEST+100,u32(DATA))
        m.put(DATA+6,h16(size))
        for i in range(size):
            m.put(DATA+8+4*i,u32(7*i+71))
        for idx in range(260):
            require(m.call(23230,REQUEST,idx)==(7*idx+71 if idx<size else 0),"Pointer slot")
    m.put(REQUEST+100,u32(0))
    for k in (0,1,149,MASK):
        require(m.call(23230,REQUEST,k)==0,"Missing pointer table")
    for a,d in product((0,1,65535,0x10000,0x81234567,MASK),(0,37,0x80000000,MASK)):
        state = [a,33,74,d]
        for _ in range(4):
            m.put(DATA,struct.pack("<4I",*state))
            x,b,c,y = state
            t = (x^(x<<15))&MASK
            v = t^(t>>4)^y^(y>>21)
            state = [b,c,y,v]
            require(m.call(19985,DATA,allow=((DATA,16),))==v and
                    m.get(DATA,16)==struct.pack("<4I",*state),"Four-word update")


def requests(m):
    ops = install(m)
    for ids in ([],[0],[7,3],[72,82,55],[0,4,0,4],[1,3,6,16,32,100,101],[0,36,82,82,72]):
        m.put(REQUEST+104,u32(len(ids))+u32(DATA))
        for i,k in enumerate(ids):
            m.put(DATA+92*i,h16(k)+bytes(90))
        size = max(ids,default=0)+1
        for failed in (True,False):
            m.put(REQUEST+132,u32(ARG)+h16(0))
            m.put(INDEX,b"?"*(2*size+1))
            stubs = {**ops,m.r[316]:lambda *_:0} if failed else ops
            out = m.call(5446,REQUEST,allow=((REQUEST+132,6),(INDEX,2*size)),stubs=stubs)
            require(out==int(not failed) and m.events[1][2]==ARG and
                    m.events[-1][2:4]==(2*size,16) and m.word(REQUEST+132)==(0 if failed else INDEX)
                    and m.get(REQUEST+136,2)==h16(size),"Index allocation")
            for k in range(size+2):
                matches = [i for i,key in enumerate(ids) if key==k]
                goal = 0 if not matches else DATA+92*(matches[0] if failed else matches[-1])
                require(m.call(23452,REQUEST,k)==goal,"Indexed or first request")
            require(m.get(INDEX+2*size,1)==b"?","Overlong index")
    for count,packed,extra in product(range(6),(False,True),(False,True)):
        m.put(REQUEST+100,u32(ARG if packed else 0)+u32(count)+u32(DATA))
        m.put(REQUEST+116,u32(2)+u32(91)+u32(92)+u32(TOOLS+0x300 if extra else 0)+u32(INDEX))
        if not extra:
            m.put(REQUEST+116,u32(0))
        m.put(TOOLS+0x300,u32(SLOT)+u32(0))
        for i in range(count):
            m.put(DATA+i*92+88,u32(BANK+i if i%2==0 else 0))
        writes = [(REQUEST+100,12)]+[(DATA+i*92+88,4) for i in range(count)]
        m.call(5445,REQUEST,allow=writes+([] if packed else [(REQUEST+116,8),(REQUEST+128,4)]),stubs=ops)
        expected = [SLOT] if extra and not packed else []
        expected += [BANK+i for i in range(0,count,2)]
        require(m.get(REQUEST+100,12)==bytes(12) and m.word(REQUEST+132)==INDEX and
                [e[1] for e in m.events if e[0]==m.r[21153]]==expected and
                m.events[-1][2]==(ARG if packed else DATA),"Released request dependencies")
        m.put(BANK+100,u32(2)+u32(GROUPS)+u32(count)+u32(SAMPLES)+u32(2)+u32(ARG))
        for i in range(count):
            m.put(SAMPLES+84*i,u32(0 if i%2 else SLOT+i))
        m.call(3450,BANK,allow=[(BANK+100,24)]+[(SAMPLES+84*i,4) for i in range(count)],stubs=ops)
        require(m.get(BANK+100,24)==bytes(24) and [e[2] for e in m.events if e[0]==m.r[318]]
                ==[GROUPS,SAMPLES,ARG] and [e[1] for e in m.events if e[0]==m.r[21153]]
                ==[SLOT+i for i in range(0,count,2)],"Released bank dependencies")


def selection(m):
    m.put(BANK+112,u32(SAMPLES))
    for i in (*range(256),400,1023):
        row = SAMPLES+84*i
        require(m.call(23266,BANK,i)==row and m.call(23268,BANK,row)==i,"Sound row stride")
    for count in range(12):
        m.put(BANK+100,u32(count)+u32(GROUPS))
        for i in range(count):
            m.put(GROUPS+12*i,u32(0x80040010+i%9)+bytes(8))
        for key in (*range(15,29),MASK,0x10010):
            expect = GROUPS+(key-16)*12 if 16<=key<16+min(count,9) else 0
            require(m.call(23267,BANK,key)==expect,"First matching bank key")
    for pos,dist,filter_on in product((0,1,7,15),range(17),(0,1,2,3)):
        m.put(LAST,bytes(128))
        m.put(LAST+128,u32(LAST+8*pos))
        for k in range(15):
            off = LAST+8*((pos-1-k)%16)
            if k==dist:
                m.put(off,u32(BANK)+h16(31)+h16(101+k))
            else:
                m.put(off,u32(BANK+1 if k%2 else BANK)+h16(30 if not k%2 else 31)+h16(95))
        if dist:
            high = LAST+8*((pos-1)%16)
            if filter_on==1:
                m.put(high,u32(0))
            if filter_on==2:
                m.put(high,u32(BANK)+h16(31)+h16(88))
        want = (101+dist if dist<15 else MASK)
        if dist and filter_on in (1,2):
            want = MASK if filter_on==1 else 88
        require(m.call(24457,MAN,BANK,31)==want,"Recent sample ring")

    def sample(i,w=0,pair=0,link=0,first=0):
        data = bytearray(84)
        for a,b in ((10,pair),(12,w),(19,link),(21,2),(22,6),(32,5),(33,8)):
            data[a] = b
        if w:
            data[70:74] = h16(first)+h16(first+w-1)
        m.put(SAMPLES+84*i,data)

    def run(code,vel,expected,key=19,draw=None,stop=None):
        hits = []

        def callback(g,p,ctx,*_):
            require(ctx==ARG and p>=SAMPLES and (p-SAMPLES)%84==0,"Callback row and context")
            hits.append((p-SAMPLES)//84)
            return int(stop!=len(hits))

        stubs = {m.r["bridge"]:callback}
        if draw is not None:
            stubs[m.r[19985]] = lambda *_:draw
        got = m.call(23269,BANK,m.r["bridge"],ARG,key,stack=[code,vel],stubs=stubs)
        require(hits==expected and got==len(expected)-int(stop is not None),"Bank iteration and acceptance")
        return hits

    m.put(BANK+100,u32(1)+u32(GROUPS)+u32(4)+u32(SAMPLES))
    for link in (0,1,5):
        m.put(GROUPS,u32(19+(4<<17))+u32(SAMPLES)+u32(0))
        sample(0,link=link)
        sample(1,pair=1,link=1)
        sample(2,link=2)
        sample(3,pair=1,link=2)
        found = ([0,1] if link==1 else [0])+[2,3]
        for a,b in product((1,2,3,6,7,255,256),(0,4,5,6,8,9,255)):
            run(a,b,found if (2<=a<=6 or a==255) and 5<=b<=8 else [])
        for k in range(1,len(found)+1):
            run(3,6,found[:k],stop=k)
        run(3,6,[],key=20)
    for i,w in enumerate((2,3,4)):
        sample(i,w,first=(0,2,5)[i])
    m.put(LAST+128,u32(LAST))
    for skip in (None,-1,0,1,2):
        enable = skip is not None
        m.put(GROUPS,u32(19+(3<<17)+(enable<<31))+u32(SAMPLES)+u32(9))
        m.put(LAST+120,u32(BANK if skip in (0,1,2) else 0)+h16(19)+h16(skip if skip in (0,1,2) else 0))
        candidates = [v for v in [0]*2+[1]*3+[2]*4 if v!=skip]
        for draw in (*range(28),MASK):
            run(3,6,[candidates[draw%len(candidates)]],draw=draw)
    m.put(GROUPS,u32(19+(1<<17)+(1<<31))+u32(SAMPLES)+u32(2))
    m.put(LAST+120,u32(BANK)+h16(19)+h16(0))
    run(3,6,[])


def queue(m):
    kept = (0x28,0x2c)
    reset = (0,4,8,16,20,24,28,32,36,52,56,60)
    stubs = {m.r[v]:lambda *_:0 for v in (316,318,21152,21153)}
    for old,more in product((0,BANK),(0,REQUEST)):
        m.put(SLOT,bytes([0x51])*64)
        m.put(SLOT+52,u32(old)+u32(more))
        m.call(20975,SLOT,stubs=stubs,allow=((SLOT,64),))
        require([x[1] for x in m.events]==[x for x in (old,more) if x] and
                all(m.word(SLOT+p)==0 for p in reset) and all(m.get(SLOT+p,1)==b"\0" for p in (12,48))
                and all(m.word(SLOT+p)==0x51515151 for p in kept),"Reset slot and release order")
    m.put(ARG,bytes(range(20)))
    for i,full,wrap,req in product(range(64),(False,True),(False,True),(0,REQUEST)):
        here = RING+64*i
        nxt = RING+64*((i+1)%64)
        read = nxt if full else here
        m.put(QUEUE+48,u32(read)+u32(here)+u32(read))
        m.put(here,b"?"*64)
        m.put(here+52,u32(BANK)+u32(DATA))
        slot = m.get(here,64)
        tail = [137,431]
        if not wrap:
            tail = [ARG,0x129,0x106,56,*tail]
        m.call(21007 if wrap else 20811,MAN,req,72,913,stack=tail,stubs=stubs,
               allow=() if full else ((QUEUE+52,4),(here,64)))
        events = [(m.r[316],MAN+0x8fd8),(m.r[318],MAN+0x8fd8)]
        require(m.word(QUEUE+48)==read and m.word(QUEUE+52)==(here if full else nxt),"Ring cursor")
        if full:
            require(m.get(here,64)==slot,"Full queue clobber")
        else:
            events += [(m.r[21153],BANK),(m.r[21153],DATA)]
            if req:
                events.append((m.r[21152],req))
            require(m.get(here,12)==u32(req)+u32(72)+u32(913) and m.get(here+12,1)==bytes([1 if wrap else 6])
                    and m.word(here+16)==(0 if wrap else 56) and
                    m.get(here+20,20)==(bytes(20) if wrap else bytes(range(20))) and
                    m.get(here+40,8)==u32(137)+u32(431) and m.get(here+48,1)==bytes([0 if wrap else 41])
                    and m.get(here+52,12)==u32(req)+bytes(8),"Request slot fields")
        require([e[:2] for e in m.events]==events,"Retain and release calls")
    for p in (1,62,63):
        for n in (0,1,2,34,63):
            for q in (0,1,2,31):
                m.put(MAN,bytes(0xa000))
                start,end = RING+64*p,RING+64*((p+n)%64)
                other,last = RING2+56*31,RING2+56*((31+q)%32)
                m.put(QUEUE+48,struct.pack("<6I",start,start,end,other,other,last))
                slots = [RING+64*((p+i)%64) for i in range(n)]
                slots2 = [RING2+56*((31+i)%32) for i in range(q)]
                for slot in slots:
                    m.put(slot+12,b"\1")
                    m.put(slot+52,u32(REQUEST)+u32(DATA))
                for slot in slots2:
                    m.put(slot+12,b"\xff")
                    m.put(slot+52,u32(BANK))
                stubs[m.r[20867]] = lambda *_:0
                areas = [(slot,64) for slot in slots]+[(slot,56) for slot in slots2]
                m.call(20835,MAN,allow=areas+[(QUEUE+48,4),(QUEUE+60,4)],stubs=stubs)
                require(m.word(QUEUE+48)==end and m.word(QUEUE+60)==last and
                        all(m.get(k,size)==bytes(size) for k,size in areas),"Drained slot cleanup")
                require([e[2] for e in m.events if e[0]==m.r[20867]]==slots and
                        [e[1] for e in m.events if e[0]==m.r[21153]]==
                        [REQUEST,DATA]*n+[BANK]*q,"Drained slot disposition")


def consume(m):
    m.put(MAN,bytes(0xa000))
    m.put(SLOT,u32(REQUEST)+u32(72)+u32(345)+u32(1)+bytes(36)+u32(REQUEST))
    m.put(REQUEST+100,u32(DATA)+u32(3)+u32(DATA))
    m.put(REQUEST+132,bytes(6))
    m.put(BANK+100,u32(1)+u32(GROUPS)+u32(1)+u32(SAMPLES))
    m.put(GROUPS,u32(19+(1<<17))+u32(SAMPLES)+u32(0))
    data = bytearray(84)
    data[21:23],data[32:34] = bytes([64,72]),bytes([120,127])
    m.put(SAMPLES,data)
    got = []

    def prospect(g,p,ctx,*_):
        require(p==SAMPLES and g.get(ctx,8)==u32(SLOT)+u32(REQUEST),"Dispatch context")
        got.append((g.word(ctx+8),g.word(ctx+12),*g.get(ctx+16,2)))
        return 1

    stubs = {m.r["bridge"]:prospect,m.r[20840]:lambda *_:0}
    p = RING+63*64
    for field,delta,sticky,depth in product((16,17),(0,1,2,3,4,5),(0,1),range(4)):
        got.clear()
        m.put(QUEUE+48,u32(p)+u32(p)+u32(RING))
        m.put(p,u32(0 if delta==4 else REQUEST+(delta==1))+u32(MASK if delta==4 else 72+(delta==2))+
              u32(MASK if delta==4 else 345+(delta==3))+u32(4 if delta==5 else 6)+u32(field)+u32(41))
        m.put(p+48,u32(sticky))
        m.put(QUEUE+16,u32(depth))
        for i in range(3):
            row = DATA+92*i
            m.put(row,h16(72+i)+bytes([72,211])+u32(0)+u32(1)+bytes(80))
            m.put(row+28,h16(72+(i+1)%3)+h16(19))
            m.put(row+88,u32(BANK))
        m.call(20867,MAN,SLOT,stubs=stubs)
        def value(i,k):
            return 41 if delta in (0,4) and field==k and (not i or sticky) else 255
        require(got==[(DATA+92*(i%3),72,value(i,16),value(i,17))
                      for i in range(depth+1)],"Override or chain limit")
    m.put(QUEUE+48,bytes(12))
    for mode,next_id,selector,velocity in product(range(5),(65535,72,75),(63,64,72,73,255),(119,120,128)):
        got.clear()
        m.put(DATA+2,bytes([selector,velocity]))
        m.put(DATA+8,u32(mode))
        m.put(DATA+28,h16(next_id))
        m.call(20867,MAN,SLOT,stubs=stubs)
        actions = [e for e in m.events if e[0]==m.r[20840]]
        require(len(got)==int(mode==1 and selector in (64,72,255) and velocity>=120)
                and len(actions)==int(mode in (2,3)),"Selection or release mode")
        if actions:
            require(actions[0][1:]==(MAN,REQUEST,DATA,345),"Stop parameters")


def stop(m):
    v = MAN+24
    m.put(MAN,bytes(0xa000))
    m.put(QUEUE+8,u32(1))
    m.put(DATA,bytes(92))
    for code,other,extra,active,phase,mask in product(range(3),(0,4),(0,1),(0,1),range(6),range(4)):
        m.put(v+4,bytes([active,phase]))
        m.put(v+8,u32(REQUEST)+u32(25)+u32(8)+u32(1)+u32(3)+u32(4)+u32(5))
        m.put(DATA+12,h16(code)+h16(3 if mask==0 else 65535 if mask==1 else 2)+h16(4)+h16(5))
        live = phase!=2 if active else phase in (1,5)
        applies = live and mask<2 and (code!=0 or not other) and (code==1 or not extra)
        m.call(20840,MAN,REQUEST+other,DATA,8+extra,stack=[0],allow=((v+5,1),) if applies else ())
        require(m.get(v+5,1)==bytes([2 if applies else phase]),"Voice filter")
    m.put(DATA+12,bytes([0,0])+h16(65535)*3)
    for command,token,active,bits in product((0,1,2),(0,1),(0,1),range(4)):
        m.put(v+4,bytes([1,1]))
        m.put(v+0xfc,u32(active))
        m.put(v+0x22c,u32(token))
        m.put(v+0x270,u32(bits))
        m.put(v+0x210,u32(0))
        deferred = command==1 and token and active
        m.call(20840,MAN,0,DATA,MASK,stack=[command],allow=((v+5,1),(v+0x270,4)))
        require(m.word(v+0x270)==(bits|int(bool(deferred))) and
                m.get(v+5,1)==bytes([2 if command<2 and not deferred else 1]),"Deferred and direct stop")


def survey(images):
    rs = lookup(images)
    counts = []
    for reg,r in rs.items():
        m = Sound(images[reg],reg,r)
        for test in (directory,requests,selection,queue,consume,stop):
            test(m)
        counts.append(m.summary)
    require(counts[0]==counts[1]==counts[2] and set(counts[0])==set(CHECK),"Unequal audio checks")
    return {i:(*(rs[g][i] for g in REGIONS),counts[0][i]) for i in CHECK}
