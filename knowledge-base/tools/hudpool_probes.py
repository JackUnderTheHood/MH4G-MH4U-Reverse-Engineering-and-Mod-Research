"""Rebuild HUD pools and follow text from a new owner into native CPU records."""
from itertools import product
import struct
from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from region_fixture import MASK,f32,measure,const,zero
from replay_native import ARENA,u32,h16
from typeset_probes import (Typeset,lookup as text_lookup,defaults,draw_setup,words,
                            DRAW,CTRL,TARGET,ARGS,STREAM,BUFF,CONST,FALLBACK,GLYPH,HANDLE,GEOMETRY,CTX)

STARTS = (18853,18854,18857,18915,18918,18922,18927,18929,18932,18936,18938,18940,18943,18944,18951,18958,
          18967,18970,19176,19177,19178,19180,19181,19182,19186,19188,19190,19191,19194)


def lookup(images):
    starts = text_lookup(images)
    extra = recover(images,{19177:(0,0x3a8),19180:(0,0x1a4),21520:(0,0x60),3907:(0,0x80),18915:(0,0xe4),18950:(0,0x1c0)})
    for reg,r in starts.items():
        im = images[reg]
        r.update(extra[reg])
        targets(im,r,((21520,0x24,19194),(21520,0x2c,19191),(21520,0x54,19177),
                      (19191,0x10,18857),(3907,0x2c,19188),(19180,0x2c,18932),
                      (19180,0x38,18929),(19180,0xa0,18918),(19180,0xe8,18921),
                      (19177,0x10,19178),(19177,0xec,18951),(19177,0x19c,18970),
                      (19177,0x26c,18938),(19177,0x290,18853),(19177,0x3d8,19190),
                      (19177,0x4c0,19182),(19177,0x4dc,19176),(19177,0x4fc,19186),
                      (19177,0x590,19181),(19177,0x650,18967),(19178,0x24,18929),
                      (19178,0x84,18958),(19178,0x19c,18854),(18915,0x14,18927),
                      (18915,0xd4,18944),(19190,0x44,18918),(19190,0xb0,18936),
                      (19190,0xc4,18921),(18936,0x38,18944),(18918,0x74,18944),
                      (18929,0xc,18921),(18929,0x34,12433),(18929,0x78,21153),
                      (18853,0x58,12316),(18853,0x78,12314),(18853,0x94,173),
                      (18853,0xc4,12434),(18950,0x17c,18943),(18950,0x1e8,18922),
                      (18950,0x170,18923),(19181,0x364,18912),(19186,0x230,18950)))
        r[18940] = load_word(im,r[18932]+0x10c)
        for key,i,p in (("allocator",18970,0x40),("pool_tag",18970,0x44),
                        ("global_pool",18970,0x48),("surface_pool",18853,0x1d8),
                        ("prototype",18853,0x1d0),("priority",18918,0x94),
                        ("leaf_key",18927,0x1b8)):
            r[key] = load_word(im,r[i]+p)
        require(r["allocator"]==load_word(im,r[18958]+0x30) and
                r["sine"]+0x8020==load_word(im,r[18918]+0x88) and
                r["fixed"]==load_word(im,r[19181]+0x378),"Shared startup state")
    return starts



MAN = ARENA+0x140000
HEAP = MAN+0x10000
LIMIT = MAN+0x70000
TAG = MAN+0x400
SCRIPT = MAN+0x1000
INPUT = MAN+0x1800
HOST = MAN+0x2000
SERVICE = MAN+0x3000
VT = SERVICE+0x100
SIG = SERVICE+0x300
EXT = MAN+0x5000
BODY = MAN+0x6000
SIZES = (0x50,0x24,0x68,0x88,0x30,0x80,0x30,0x18)
POOLS = tuple(MAN+0x64+i*20 for i in range(8))
REGION = ((MAN,0x10000),(HEAP,LIMIT-HEAP),(CTX,512))
DRAWING = REGION+((CTRL,0x2000),(DRAW,0x7000),(STREAM,0x1000),
                  *((FALLBACK+k,4) for k in (0x304,0x404,0x484)))


class Pool(Typeset):
    def __init__(self,im,region,r):
        super().__init__(im,region,r)
        defaults(self)
        self.globals(allocator=SERVICE,priority=0x1200,leaf_key=0x800)
        self.data(r["pool_tag"],32)
        self.data(r["surface_pool"],32)
        self.data(r["prototype"],6*132)
        self.bind(r["pool_tag"]+28,177)
        self.bind(r["surface_pool"]+28,178)
        for j in range(6):
            self.uc.mem_write(r["prototype"]+132*j,bytes([0x20+j])*132)
        # Only the following service boundaries are modeled. The pool math and links run in ARM.
        self.getmem,self.getraw,self.free = (r[24717]+p for p in (4,8,12))
        self.put(SERVICE,u32(VT))
        self.put(VT+0x24,u32(self.getmem))
        self.put(VT+0x20,u32(self.getraw))
        self.put(VT+0x38,u32(self.free))
        self.services = {
            r[173]:const(SERVICE),self.getmem:self.alloc,self.getraw:self.alloc,self.free:zero,
            r[12316]:self.surface,r[12314]:self.init_surface,r[12433]:zero,
            r[21153]:zero,r[11710]:zero,r[11687]:zero}
        self.start()

    def start(self):
        self.pos = HEAP
        self.log = []
        self.put(MAN,bytes(0x2000))
        self.put(HEAP,bytes(LIMIT-HEAP))
        draw_setup(self)

    def alloc(self,t,src,size,align,tag):
        require(src==SERVICE and size<LIMIT-HEAP and align==16,"Allocator argument")
        p = self.pos
        self.pos += (size+31)&~15
        require(self.pos<=LIMIT,"Bounded synthetic arena")
        self.log.append((p,size,tag))
        return p

    def surface(self,t,size,align,*args):
        return self.alloc(t,SERVICE,size,align,88)

    def init_surface(self,t,dst,size,c,d):
        self.put(dst+16,u32(self.alloc(t,SERVICE,size,16,89)))
        return dst

    def run_entry(self,k,*args,**kw):
        return self.call(k,*args,allow=REGION,stubs=self.services,**kw)

    def create(self,counts=(2,3,14,2,3,1,18,2,1,2),source=0):
        self.start()
        require(self.run_entry(19191,MAN)==MAN and self.get(MAN+0x104,28)==words(*POOLS[1:]),
                "Embedded pool pointer table")
        self.put(MAN+0x128,words(source,*counts))
        self.run_entry(19177,MAN)

    def address(self,idx,item=0):
        return self.word(self.word(POOLS[idx]+16)+4*item)


def setup(m,k=0):
    m.put(TAG,words(0x123,0x987))
    m.run_entry(19180,MAN,k,TAG)
    owner = m.run_entry(19188,MAN,k)
    require(owner!=0 and m.get(owner,8)==m.get(TAG,8) and m.word(owner+20)==MAN+0x104,
            "Owner allocation")
    node = m.run_entry(18915,owner,TAG)
    require(node and m.word(owner+8)==node,"Attach to owner")
    m.put(HANDLE,words(owner,node))
    return owner,node


def support(m,k,*args,**kw):
    ret = m.call(k,*args,allow=DRAWING,stubs=m.services,**kw)
    require(m.summary.pop(k)==1,"Previously counted entry")
    return ret


def values(m):
    for count,align,width in product((0,1,2,3,6),(4,8,16),(7,12,36,104)):
        m.start()
        m.run_entry(18951,MAN,width,count,align)
        stride = (width+align-1)&-align
        start = m.word(MAN)
        if count==0:
            require(m.get(MAN,20)==bytes(20) and not m.log,"Empty pool")
            continue
        end = start+stride*count
        require(m.log==[(HEAP,(4+stride)*count,177)] and
                m.get(MAN,20)==words(HEAP,stride,count,0,end)
                and m.get(end,4*count)==words(*(start+i*stride for i in range(count))),
                "Pool setup")
        m.run_entry(18951,MAN,width,0,align)
        require(m.get(MAN,20)==bytes(20)
                and any(e[0]==m.free and e[2]==HEAP for e in m.events),"Clear old backing")
    for mode,size,align in product((0,1,2),(0x40,0x198),(4,16)):
        m.start()
        m.bind(m.r["allocator"],SERVICE if mode==1 else 0)
        m.services[m.getmem] = lambda t,src,n,a,k:HEAP+16
        entry = 19194 if mode==2 else 18970
        require(m.run_entry(entry,size,align)==HEAP+16 and
                m.events[-1]==(m.getmem,SERVICE,size,align,177) and
                len(m.events_of(173))==int(mode!=1),"Pool choice")
        if entry==18970:
            m.run_entry(18958,HEAP+16)
            require(m.events[-1][:3]==(m.free,SERVICE,HEAP+16) and
                    len(m.events_of(173))==int(mode!=1),"Release service")
        m.services[m.getmem] = m.alloc
    m.bind(m.r["allocator"],SERVICE)
    for k in (0,1,2,255,256,513):
        m.run_entry(18938,MAN,HEAP,k)
        require(m.word(MAN+36)==HEAP and m.get(MAN+68,1)==bytes([k&255]),"Owner list binding")


def surfaces(m):
    for a,b,c in product((0,1,3),(0,1,2),(0,1,2)):
        m.start()
        m.put(MAN,bytes([0xa5])*52)
        m.run_entry(18857,MAN)
        require(m.get(MAN,24)==bytes(24) and m.get(MAN+36,12)==bytes(12),"Reset references")
        m.run_entry(18853,MAN,a,b,c)
        require(m.get(MAN+36,16)==words(a,b,c,80),"Stream lengths")
        for index,width,amount in ((0,80,a+b),(8,64,c),(16,132,b)):
            pair = [m.word(MAN+index+i*4) for i in range(2)]
            require(all(bool(p)==bool(amount) for p in pair),"Paired allocation")
            if amount:
                require(pair[0]!=pair[1] and all((m.word(p+16),width*amount) in
                        [(ptr,n) for ptr,n,tag in m.log] for p in pair),"Distinct backing")
                if index==16:
                    require(all(m.get(m.word(p+16),132*amount)==bytes([0x23])*132*amount
                                for p in pair),"Prototype selection")
        m.run_entry(18854,MAN)
        require(m.get(MAN,24)==bytes(24) and m.get(MAN+36,12)==bytes(12) and
                len(m.events_of(12433))==2*(bool(a+b)+bool(b)+bool(c)),"Release paired references")


def stream(m):
    for k,count in product((0,1),(1,2,3,5)):
        m.create()
        owner,node = setup(m,k)
        require(m.run_entry(19188,MAN,2)==m.run_entry(19188,MAN,MASK)==0,"Controller bound")
        for n in (count,1,count):
            keys = [i%2 for i in range(n)]
            m.put(GLYPH,b"".join(h16(65+i) for i in keys)+h16(0))
            draw_setup(m)
            m.put(owner+64,h16(0))
            require(support(m,18859,HANDLE,GLYPH,n,GEOMETRY,
                            stack=(GEOMETRY+12,GEOMETRY+20,CTX))==1 and not m.events,
                    "Request to generated children")
            root = m.word(node+20)
            link = m.word(root+32)
            glyphs = []
            for i in range(n):
                p = m.word(link+8)
                glyphs.append(p)
                require(p==m.address(2,i) and m.word(p+88)==128+256*i and
                        m.get(p+40,8)==f32(1,1),"Native ordinal and scale")
                link = m.word(link+20)
            require(link==0,"Exact chain length")
            support(m,18923,owner,DRAW,ARGS,node)
            require(all(m.r[j] in m.trace for j in (18933,18971,18972,18953,18968)) and
                    (m.word(owner+64)&65535)==m.word(DRAW+56)==n and
                    m.get(ARGS+28,8)==words(n,0),"Full span walk")
            for i,key in enumerate(keys):
                t = BUFF+80*i
                require(m.get(t,8)==m.get(glyphs[i]+16,8) and m.get(t+24,8)==f32(9+7*key,20)
                        and m.get(STREAM+32*i+20,8)==words(1,i),"Independent CPU slot")
            require(m.get(BUFF+80*n,80)==bytes(80),"Guard record")
        m.run_entry(18932,owner)
        require(m.word(owner+8)==0 and not any(m.word(p+12) for p in POOLS[1:]),
                "Recursive child retirement")
        m.run_entry(18929,owner)
        require(m.get(owner+8,12)==bytes(12) and m.word(MAN+0x120)==m.word(MAN+0x124)==0,
                "Detach owner")
        m.run_entry(19178,MAN)
        require(all(m.get(p,20)==bytes(20) for p in POOLS) and
                m.word(MAN+0x154)==m.word(MAN+0x18c)==0,"Pool teardown")


def owners(m):
    for initial in (0,0xa5):
        m.create()
        owner = m.address(0)
        m.put(owner,bytes([initial])*0x50)
        m.run_entry(18918,owner)
        require(m.get(owner+8,12)==bytes(12) and m.get(owner+28,8)==bytes(8) and
                m.word(owner+0x18)==0x1200 and m.word(owner+64)>>31,"Owner initial state")
        m.put(owner+0x14,u32(MAN+0x104))
        for x,y in product((0,3,31),(0,17,239)):
            m.run_entry(18936,owner,x,y)
            require(m.word(owner+24)>>19==(x<<8)+y,"Packed priority")
        for value in (0,1,7,8,9,31,127,128):
            m.put(owner+64,u32(value<<24|0x1234))
            m.run_entry(18944,owner)
            require(m.word(owner+64)>>31 and m.get(owner+66,1)==b"\x03" and
                    m.word(owner+64)&65535==0x1234,"Dirty flag and lanes")
        m.put(owner+8,u32(0))
        m.put(owner+12,bytes(8))
        m.put(TAG,words(800,1200))
        m.run_entry(18927,owner,TAG,SIG,SIG+4)
        a,b = m.word(SIG),m.word(SIG+4)
        require((a,b)==(m.address(1),m.address(1,1)) and m.word(a+8)==m.address(5)
                and m.word(b+8)==m.address(4) and m.get(a+16,2)==bytes((2,1))
                and m.get(b+16,2)==bytes((1,1)) and m.word(m.address(5))==m.address(4),
                "Text and group pairing")
        for p in (a,b):
            m.run_entry(18940,p,owner)
        require(not any(m.word(p+12) for p in POOLS[1:]),"Release callback")


def anchors(m):
    for width,height,mode in product((4,6),(-2,10),range(10)):
        m.put(SIG,f32(13,29,width,height,2,3)+u32(mode)+bytes(20))
        m.run_entry(18967,SIG)
        w,h = 2*width,3*height
        x,y = divmod(min(mode,8),3)
        a,b = 13-w*(2-x)/2,29-h*(2-y)/2
        require(m.get(SIG+32,16)==f32(a,b,a+w,b+h),"Anchored bounds")


def notifications(m):
    for entry,kind,lane in product((18922,18943),(0,1,3),(0,1)):
        m.create()
        owner,node = setup(m)
        support(m,18859,HANDLE,GLYPH,1,GEOMETRY,
                stack=(GEOMETRY+12,GEOMETRY+20,CTX))
        link = m.word(m.word(node+20)+32)
        if kind==1:
            link = m.word(node+20)
        elif kind==3:
            link = node
        support(m,18947,owner,link)
        companion = m.word(owner+12)
        require(companion and m.get(companion+18,1)==bytes([3]),"Initial lanes")
        for remaining in (3^(1<<lane),0):
            m.put(ARGS+36,u32(lane if remaining else 1-lane))
            if entry==18943:
                m.run_entry(18943,owner,ARGS)
            else:
                m.call(18922,owner,DRAW,ARGS,allow=DRAWING,stubs=m.services)
                visit = 18953 if not kind else 18972 if kind==1 else None
                require([k for k in (18953,18972) if m.r[k] in m.trace]==
                        ([] if visit is None else [visit]),"Pending record dispatch")
            require(m.get(companion+18,1)==bytes([remaining]) and
                    m.word(owner+12)==m.word(link+12)==(companion if remaining else 0),
                    "Two-lane retirement")


def selection(m):
    for mode,priority in product((0,1,3,31),(0,2,15)):
        m.create()
        m.put(MAN+0x15c,u32(priority))
        m.put(SCRIPT,words(2,0,24,25,0)+f32(12,13,14,.5)+u32(mode<<8|7))
        m.run_entry(19190,MAN,SCRIPT,INPUT)
        owner = m.address(0)
        require(m.word(INPUT)==owner and m.word(INPUT+28)==1 and m.word(m.word(MAN+0x154))==owner
                and m.get(owner,8)==words(24,25) and m.get(owner+40,12)==f32(12,13,14)
                and m.get(owner+63,1)==bytes([127]) and (m.word(owner+68)>>14)&15==priority
                and bool(m.word(owner+68)&1024)==bool(mode&1),"Owner commands")
        for j,layer in enumerate((1,2,2,3,1)):
            index = m.address(1,j)
            m.put(index+16,words(layer<<8))
            m.run_entry(19182,MAN,index,INPUT)
            require(m.word(INPUT+24)==layer and m.word(INPUT+4*layer)==index,
                    "Layer cursor")
        a,b,c,d,e = [m.address(1,j) for j in range(5)]
        require(m.word(owner+8)==a and m.word(a+32)==b and m.word(b+20)==c and
                m.word(c+32)==d and m.word(a+20)==e and m.word(INPUT+8)==m.word(INPUT+12)==0,
                "Ordered layer stack")


def templates(m):
    for mode in (0,1,2,3):
        m.create()
        owner = m.address(0)
        m.put(INPUT,u32(owner))
        for j,entry in enumerate((19176,19186,19181)):
            m.put(SCRIPT,words(j,1,200+j,400+j,0)+f32(3,4,5,16,16,1,1)+bytes(128))
            m.put(SCRIPT+0x58,bytes((mode,mode)))
            if entry==19181:
                m.put(SCRIPT+28,u32(0))
                m.put(SCRIPT+0x78,u32(0x10000000))
            m.run_entry(entry,MAN,SCRIPT,INPUT)
            k = m.address(1,j)
            role = (0,4,2)[j]
            dst = m.address((2,3,5)[j])
            require(m.get(k,12)==words(200+j,400+j,dst) and m.get(k+16,2)==bytes([role,1]),
                    "Typed layout node")
            if j<2:
                require(m.get(dst+16,12)==f32(3,4,5) and m.word(dst+88)>>8==(0 if j==0 else 14),
                        "Ordinal retention")
            else:
                require(m.word(dst)==m.address(4) and m.word(m.address(1,3)+8)==m.address(4)
                        and m.word(dst+92)>>28&1,"Text header partner")


def resource(m):
    lengths = (108,56,40,124,48,136)
    for flag,labels in product((0,16),(0,1,2)):
        m.start()
        m.run_entry(19191,MAN)
        m.put(MAN+0x128,words(EXT,0,0,4,0,0,0,4,0,0,0))
        m.put(MAN+0x15c,u32(flag))
        m.put(EXT+100,u32(BODY))
        m.put(BODY,words(0,0,1,0,1+labels,1,1,labels,1,0,SCRIPT))
        ptr = SCRIPT
        order = [2,0,1,5,4]+[3]*labels
        for i,tag in enumerate(order):
            m.put(ptr,bytes(lengths[tag]))
            m.put(ptr,words(tag,int(tag!=2),i+17,0))
            if tag==3:
                m.put(ptr+20,words(GLYPH,7,2)+f32(16,16))
                m.put(ptr+60,f32(100,100))
            ptr += lengths[tag]
        m.put(ptr,u32(255))
        m.put(GLYPH,h16(65)+h16(66)+h16(0))
        m.run_entry(19177,MAN)
        active = 2*labels if flag else 0
        require([m.word(p+12) for p in POOLS]==[1,4+2*labels+active,1+active,1,1+labels,labels,1,0]
                and m.word(MAN+0x164)==1+labels and m.word(MAN+0x178)==12+2*labels and
                m.word(m.address(3)+0x58)>>8==5 and m.word(m.address(3)+0x78)>>8==0,
                "Six loaded node types and additional capacity")
        if labels:
            require(m.word(m.address(5)+0x70)==(2 if flag else 0) and
                    m.word(m.address(5)+0x6c)==2,"Optional text expansion")


def lifetime(m):
    for k in (0,1):
        m.create()
        owner,node = setup(m,k)
        counts = [m.word(p+12) for p in POOLS]
        m.run_entry(19180,MAN,2,TAG)
        require(counts==[m.word(p+12) for p in POOLS] and m.word(owner+8)==node,
                "Rejected replacement")
        m.put(TAG,words(20,21))
        m.run_entry(19180,MAN,k,TAG)
        require(m.get(owner,20)==words(20,21,0,0,0) and m.r[18940] in m.trace
                and [m.word(p+12) for p in POOLS]==[1,0,0,0,0,0,0,0],"Slot replacement")
        m.run_entry(19177,MAN)
        require(not any(m.word(p+12) for p in POOLS) and m.word(MAN+0x154)
                and m.get(MAN+0x160,40)==words(2,3,14,2,3,1,41,2,1,2),"Fresh bank")
        m.run_entry(19178,MAN)
        require(not m.word(MAN+0x154) and m.word(MAN+0x160)==2,"Retired count survives")
        # Do not run a second teardown with a null directory and a positive count.
        require(m.run_entry(19191,MAN)==MAN and m.word(MAN+0x160)==0,"Fresh initialization")
        m.run_entry(19178,MAN)
        require(not m.events,"Clean retirement")


def survey(images):
    return measure(images,lookup,STARTS,Pool,(values,surfaces,stream,owners,anchors,
                   notifications,selection,templates,resource,lifetime))
