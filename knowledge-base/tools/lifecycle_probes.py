"""Bounded CPU checks for roster setup, peer handover and object retirement."""

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, STACK, u32, h16
from stock_flow import REGIONS

ROSTER = ARENA+0x1000
QUEST = ARENA+0x10000
OWNER = ARENA+0x20000
STATE = ARENA+0x30000
CHILD = ARENA+0x40000
PEER = ARENA+0x50000
DATA = ARENA+0x60000
LATE = ARENA+0x70000
SECOND = ARENA+0x80000
VT = ARENA+0x90000
SCALE = ARENA+0xa0000
SPEC = ARENA+0xb0000
PARAM = ARENA+0xc0000
OUT = ARENA+0xd0000
LINK = ARENA+0xe0000
MASK = 0xffffffff
SYS = ARENA+0xf0000
HUNTERS = ARENA+0x100000
NETWORK = ARENA+0x110000
POOL = ARENA+0x120000
GROUPS = ARENA+0x130000
ALLOC = ARENA+0x140000
BUCKET = ARENA+0x150000
STARTS = (1100,2708,3621,3643,3677,4730,5416,5527,11429,11442,12552,13404,13427,13469,13513,
          13546,13794,15849,15867,15941,15957,16033,16106,16226,16285,16492,16493,16495,16512,
          16541,19210,19246,19258,21067,21069,22045,22069,22075)


def f32(*values):
    return struct.pack("<"+"f"*len(values),*values)


def lookup(images):
    sizes = {13513:0x9c,13546:0x138,15867:0x28,15941:0x8c,15957:0x54,16033:0x18,16106:0x4c,
             16226:0xa0,16492:0x84,16493:0x144,16495:0x30,16512:0x470,16541:0x7c,
             22069:0xec,22075:0x20,11429:0x3c,3677:0x54,12552:0xf0,4730:0x70,19258:0x5c,
             19210:0x6c,22045:0x8c,13427:0x4c,16285:0xa8,13404:0x6c}
    found = recover(images,{i:(0,n) for i,n in sizes.items()})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((13513,0x14,13585),(13513,0x34,13794),(13513,0x40,16401),(13513,0x80,16495),
                      (13546,0x24,15867),(13546,0x64,16285),(13546,0xbc,13469),(13546,0xc4,15867),
                      (13546,0xdc,13545),(13546,0x108,15957),(13546,0x114,16226),(13546,0x120,13587),
                      (16492,0x18,2708),(16492,0x38,21153),(16492,0x50,15941),(16492,0x78,21022),
                      (16493,0x80,16106),(16493,0xa0,13438),(16493,0xbc,16496),(16493,0xdc,15849),
                      (16493,0x120,15926),(16493,0x134,15849),(16495,0x1c,15926),(16106,0x20,13480),
                      (15941,0x24,22075),(16226,0x30,11429),(16226,0x3c,11442),(16226,0x74,11429),
                      (16226,0x80,11442),(16512,0x44,16550),(16512,0x70,4718),(16512,0x150,16033),
                      (16512,0x388,3677),(16512,0x3a8,3677),(16512,0x3c8,3677),(16512,0x42c,16112),
                      (16512,0x438,16182),(16512,0x45c,22069),(16512,0x500,21067),(16512,0x51c,16550),
                      (16541,0x14,15941),(16541,0x4c,21153),(16541,0x60,4730),(16541,0xb8,21069),
                      (21069,0xc,1100),(22069,0xc0,15823),(12552,0x24,316),(12552,0x4c,318),
                      (12552,0xd0,12547),(12552,0xe4,318),(4730,0x20,21153),(4730,0x34,21153),
                      (4730,0x4c,173),(22045,0x50,173),(22045,0x70,21153),(19258,0x28,21153),
                      (19258,0x40,5527),(19258,0x4c,5416),(5416,0x28,21153),(5527,0x30,21153),
                      (5527,0x58,21153),(5527,0x78,21153),(16285,0x34,19110),(16285,0x44,19269),
                      (16285,0x5c,13404),(13404,0x10,3643),(13404,0x24,13745),(13404,0x38,3621),
                      (13427,0x20,3643),(13427,0x78,13465),(13427,0x13c,2582),(13427,0x19c,2582),
                      (13427,0x1fc,2582)))
        for a,p,b in ((16512,0x510,19210),(16541,0xc8,19258),
                      (22075,0x20,12552),(4730,0x70,22045),(13469,0x28,13427)):
            require(tail(im,r[a]+p)==r[b],"Retirement tail branch")
        for a,p,b in ((16492,0x84,19246),(3621,0x28,2636),(3621,0x44,2507),(19258,0x5c,16594)):
            r[b] = tail(im,r[a]+p)
        for i,p,k in ((13513,0x9c,"quest"),(16493,0x144,"roster"),(13480,0x14,"species"),
                      (13546,0x138,"saved"),(16512,0x52c,"vector"),(16512,0x47c,"system"),
                      (16512,0x488,"records"),(16492,0x88,"world"),(22075,0x28,"groups"),
                      (16226,0xa0,"pool"),(12552,0xf0,"lock"),(16285,0xa8,"hunters"),(13427,0x20c,"net")):
            r[k] = load_word(im,r[i]+p)
        require(r["roster"]==load_word(im,r[16106]+0x4c)==load_word(im,r[16285]+0xac)
                and r["system"]==load_word(im,r[13427]+0x208)==load_word(im,r[13404]+0x6c)==
                load_word(im,r[19110]+0x2c) and r["net"]==load_word(im,r[3621]+0x48)
                and r["quest"]==load_word(im,r[13404]+0x70),"Manager globals")
        for p in (0x7c,0x94,0xac):
            pc = r[16541]+p
            word = load_word(im,pc)
            off = (word&0xffffff)*4+((word>>23)&2)
            if off&(1<<25):
                off -= 1<<26
            require(word>>25==125 and pc+8+off==r.setdefault(59,pc+8+off),"Mixed-mode iterator")
        r["callbacks"] = [load_word(im,r[16541]+p) for p in (0xd4,0xdc,0xe0)]
        require(all(load_word(im,r[13427]+0x4c+j*4)==r[13427]+off for j,off in enumerate(
                (0x7c,0x68,0x84,0x7c,0x7c,0x148,0x1a8))),"Event jump table")
    return found


class Lifecycle(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.after = 0x100000+len(image)
        self.pages = set()
        self.slots = QUEST+(0xad64 if region=="jpn" else 0xad68)
        self.data(r["saved"],0x4000)
        self.data(r["vector"],12)
        self.bind(r["lock"],0)
        self.uc.mem_write(r["vector"],f32(1,2,3))
        for key,val in (("quest",QUEST),("roster",ROSTER),("species",SPEC),("system",SYS),
                        ("records",PARAM),("world",LINK),("groups",GROUPS),("pool",POOL),
                        ("hunters",HUNTERS),("net",NETWORK)):
            self.bind(r[key],val)
        for p,i in ((4,318),(0x38,316),(0x40,13585),(0x4c,15926),(0x50,16496),
                    (0x64,13438),(0xd4,21022)):
            self.put(VT+p,u32(r[i]))
        self.put(ALLOC,u32(VT))
        self.put(SPEC+0x18*4,u32(SPEC+0x800))
        self.reset()
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def reset(self):
        self.put(OWNER,bytes(0x10000))
        self.put(STATE,bytes(0x8000))
        for who,st in ((OWNER,STATE),(PEER,DATA),(LATE,SECOND)):
            self.put(who+0xe28,u32(st))
            self.put(who,u32(VT))
        self.put(STATE+0x1c0,[0x18])

    def events_of(self,*ids):
        return [v for v in self.events if v[0] in {self.r[i] for i in ids}]

    def data(self,addr,length):
        lo = addr&~4095
        hi = (addr+length+4095)&~4095
        require(self.after<=lo<hi<ARENA,"Synthetic data outside the image only")
        for page in range(lo,hi,4096):
            if page not in self.pages:
                bits = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
                self.uc.mem_map(page,4096,bits)
                self.pages.add(page)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        lost = [(p,n) for p,n in self.writes if not any(a<=p<=a+b-n for a,b in allow)]
        require(not lost,f"Unplanned state write in {i}: {lost[:2]}")
        return result

    def scalar(self,value):
        self.uc.reg_write(self.a.UC_ARM_REG_S0,struct.unpack("<I",f32(value))[0])


def zero(*args):
    return 0


def const(n):
    return lambda *args:n


def place(m):
    r = m.r
    m.put(PARAM,[9,0,255])
    for s,flag,wider in product(range(4),range(4),(0,1)):
        m.reset()
        m.put(m.slots,bytes(48))
        m.put(m.slots+12*s,u32(flag)+h16(0x81+256*wider))
        m.put(m.slots+12*(s+1),u32(1)+h16(0x81))
        first = s if flag&1 and not wider else s+1
        expect = first if first<3 else MASK
        require(m.call(13794,QUEST,0x81)==expect and
                m.call(13794,QUEST,0x181)==(s if flag&1 and wider and s<3 else MASK),"Quest rows")
        start = [0,1,254,255][s]
        m.put(STATE+0x143,[start])
        m.put(STATE+0x210,u32(0xf123))
        m.scalar(2.5)
        m.uc.reg_write(m.a.UC_ARM_REG_S1,0x40d00000)
        ret = m.call(13513,ROSTER,0x181,42,33,stack=(PARAM,),stubs={r[13585]:const(OWNER),r[15926]:zero},
                     allow=((OWNER+0x15c,4),(STATE,0x8000)))
        require(ret==OWNER and m.events[0]==(r[13585],ROSTER,0x181,42,33) and
                m.events[1][:3]==(r[15926],OWNER,5) and m.get(STATE+0x7980,1)==bytes([expect&255])
                and m.get(STATE+0x414,3)==bytes([9,0,255]) and m.word(OWNER+0x15c)==0xf123 and
                m.get(STATE+0x1bc,4)==f32(2.5) and m.get(STATE+0x53c,4)==f32(6.5) and
                m.get(STATE+0x142,2)==bytes([5,(start+1)&255]) and m.get(STATE+0x1dd,1)==b"\1",
                "Construction handoff")
    m.put(OWNER+0xe28,u32(0))
    for who in (0,OWNER):
        require(m.call(13513,ROSTER,stubs={r[13585]:const(who)})==who,"Null construction path")
    m.reset()
    for phase in (0,1,5,255):
        m.put(STATE+0x142,[phase])
        m.put(STATE+0x210,u32(phase+2))
        m.call(16495,OWNER,stubs={r[15926]:zero},allow=((OWNER+0x15c,4),))
        require(m.word(OWNER+0x15c)==phase+2 and m.events[0][:3]==(r[15926],OWNER,phase),"Direct setup")


def advance(m):
    r = m.r
    m.reset()
    for row,index in product(range(4),(0,1,255)):
        m.put(SPEC+0x800,u32(PARAM if row else 0))
        m.put(PARAM+0x20,u32(SCALE if row>1 else 0))
        m.put(SCALE+index*4,u32(OUT if row==3 else 0))
        m.put(STATE+0x28e,[index])
        require(m.call(16106,OWNER)==(OUT if row==3 else 0),"Indirect lookup")
    for phase,ready,row,spawn,tag in product((0,1,2,255),(0,1),(0,1),(0,1),(0,1,2,3,9)):
        m.reset()
        m.put(STATE+0x2ad8,u32(PEER))
        m.put(PEER+4,u32(tag))
        m.put(STATE+0x142,[5,phase])
        m.put(STATE+0x1c6,[12])
        m.put(STATE+0x1dd,[spawn])
        m.put(STATE+0x210,u32(155))
        m.put(STATE+0x1a8,f32(1,2,3))
        m.put(ROSTER+0x1378,[255,ready])
        m.put(SCALE,u32(OUT if row else 0))
        rebuild = phase==1 and ready
        handoff = rebuild and row
        refresh = phase==0 or rebuild and spawn
        m.call(16493,OWNER,stubs={r[i]:zero for i in (15926,13438,16496)},
               allow=((ROSTER+0x1378,1),(STATE,0x3000),(OWNER+0x15c,4),(OWNER+0x8d20,12)))
        events = ([(r[15926],OWNER)] if not phase else [(r[13438],ROSTER)]*handoff+
                  [(r[16496],OWNER)]*rebuild)
        require([e[:2] for e in m.events]==events and (not handoff or m.events[0][2:4]==(OWNER,255)) and
                m.get(ROSTER+0x1378,1)==bytes([0 if handoff else 255]) and
                m.get(STATE+0x1c6,1)==bytes([rebuild]) and m.get(STATE+0x143,1)==bytes([phase or 1]) and
                m.get(STATE+0x55a,1)==m.get(STATE+0x5ec,1)==bytes([refresh]) and
                m.word(STATE+0x2ad8)==(PEER if tag&7 in (1,2) else 0) and
                m.word(OWNER+0x15c)==(155 if not phase else 0) and
                m.get(OWNER+0x8d20,12)==(f32(1,2,3) if rebuild else bytes(12)),"Stage split")
    for start in (0,1,255):
        m.put(STATE+0x5ec,[start])
        m.call(15849,OWNER,allow=((STATE+0x5ec,1),))
        require(m.get(STATE+0x5ec,1)==b"\1","Refresh request")


def select(m):
    m.reset()
    r = m.r
    for flag in (0,1,2,255):
        m.put(SYS+0x5d,[flag])
        require(m.call(3643,SYS)==int(bool(flag)),"Session selector")
    m.put(SYS+0x2f,[255])
    for use,kind,seat in product((0,1),range(7),(0,1,0xffff,MASK)):
        m.put(SYS+0x5d,[use])
        m.put(SYS+0x2b,[kind])
        special = kind in (1,3,5)
        actual = m.call(3621,SYS,seat,stubs={r[2507]:const(19),r[2636]:const(21)})
        e = [(r[2507 if special else 2636],NETWORK,seat&65535 if special else seat)] if use else []
        require(actual==((19 if special else 21) if use else int(seat==MASK)) and
                [v[:3] for v in m.events]==e,"Seat routes")
    m.put(SYS+0x2f,[1])
    m.put(SYS+0x2b,[1])
    for use,quest,answer,seat in product((0,1),(0,1),(0,1),(0,1,0xff)):
        m.put(SYS+0x5d,[use])
        m.put(m.slots-4,u32(quest<<30))
        want = not (quest or answer) if use else seat!=1
        require(m.call(13404,ROSTER,seat,stubs={r[2507]:const(answer)})==want and
                len(m.events)==int(use and not quest) and (not m.events or m.events[0][2]==
                (65535 if seat==255 else seat)),"Peer rejection")
    m.put(SYS+0x5d,[0])
    for j in range(4):
        m.put(HUNTERS+0xa98+4*j,u32(PEER))
    m.put(PEER+0xe30,u32(DATA))
    m.put(STATE+0x14c,[13])
    for cur,seat,fail in product((0,1,2,3,4,255),range(4),range(6)):
        m.put(SYS+0x2f,[seat])
        m.put(STATE+0x1da,[cur])
        m.put(SYS+0x5a,[int(fail==1)])
        m.put(DATA,[int(fail!=2)])
        m.put(DATA+0x93d4,[2 if fail==3 else 1])
        m.put(DATA+9,[13+int(fail==4)])
        m.put(HUNTERS+0xa98+4*seat,u32(0 if fail==5 else PEER))
        first = cur+1 if cur<3 else 0
        order = [(first+j)%4 for j in range(3)]
        expected = seat if not fail and seat in order else 255
        require(m.call(16285,OWNER)==expected and
                m.trace.count(r[19110])==(3 if expected==255 else 1+order.index(expected)),
                "Exactly three chances")
        m.put(HUNTERS+0xa98+4*seat,u32(PEER))
    m.put(SYS+0x5a,[0])
    m.put(DATA,[1])
    m.put(DATA+9,[13])
    m.put(DATA+0x93d4,[1])


def publish(m):
    r = m.r
    m.put(SYS+0x2f,[253])
    for flag,mode in product((0,1),range(9)):
        m.put(SYS+0x5d,[flag])
        m.put(ROSTER+0x1388+6,h16(0x5a12))
        m.put(ROSTER+0x1ec,[23])
        m.put(ROSTER+0x1ee,h16(0x3412))
        packets = []
        def keep(t,net,buf,size,_):
            packets.append((net,t.get(buf,size)))
        m.call(13427,ROSTER,ROSTER,mode,3,stubs={r[2582]:keep,r[13465]:zero})
        expected = int(flag and mode in (2,5,6))
        require(len(packets)==expected and len(m.events_of(13465))==int(flag and mode==1),
                "Selected event path")
        if packets:
            net,raw = packets[0]
            require(net==NETWORK and len(raw)==32 and raw[:4]==bytes([0,253,9,mode]),
                    "Event header")
            if mode in (5,6):
                payload = h16(0x5a12)+bytes([3]) if mode==5 else h16(3)+h16(0x3412)+bytes([23])
                require(raw[4:]==payload.ljust(28,b"\0"),"Roster event payload")
    for flag,seat in product((0,1),(0,3,255)):
        m.put(SYS+0x5d,[flag])
        m.put(OUT+0x18,h16(0x1923))
        m.put(OUT+0x4d,[seat,9,0])
        m.call(13469,ROSTER,OUT,stubs={r[2582]:zero},allow=((ROSTER+0x53c,4),(OUT+0x4f,1)))
        require(m.get(ROSTER+0x53c,1)==bytes([seat]) and m.get(ROSTER+0x53e,2)==h16(0x1923) and
                m.get(OUT+0x4d,3)==bytes([seat,9,1]) and len(m.events)==flag,"Saved seat publication")
    m.put(SYS+0x5d,[0])


HANDLES = (0x7a48,0x1bb0,0x2a78)
CLEAR = (0xc0d,0xca5,0xd3c,0xd3d)


def unlink(m):
    r = m.r
    pool_head = POOL+0x4a1c
    nodes = [OUT+64*i for i in range(3)]
    def chain():
        m.put(pool_head,u32(OUT)+u32(3))
        for j,p in enumerate(nodes):
            m.put(p+4,u32(1)+u32(nodes[j+1] if j<2 else 0)+u32(nodes[j-1] if j else 0)+bytes(8))
            m.put(p+0x2c,h16([0xfffe,7,7][j]))
    chain()
    for key,expected in ((0,0),(MASK,0),(65534,0),(MASK-1,OUT),(7,OUT+64),(8,0)):
        require(m.call(11429,POOL,key)==expected,"Sign and first occurrence")
    for active,which,tag in product((0,1),range(3),range(4)):
        chain()
        p = nodes[which]
        m.put(p+4,[active])
        m.put(p+16,u32(PEER)+u32(LATE))
        m.put(PEER+4,u32(8|tag))
        m.put(LATE+4,u32(2))
        m.call(11442,POOL,p,stubs={r[13585]:zero},allow=((pool_head,8),(OUT,192)))
        rest = [v for v in nodes if not active or v!=p]
        visits = ([PEER]*(tag in (1,2))+[LATE]) if active else []
        require([v[1] for v in m.events]==visits and m.word(pool_head)==rest[0] and
                m.word(pool_head+4)==len(rest) and (not active or m.get(p+4,20)==bytes(20)) and
                all(m.word(v+8)==n and m.word(v+12)==b for v,n,b in
                    zip(rest,rest[1:]+[0],[0]+rest)),"Both directions after unlink")
    for slots in ((7,7,7),(MASK,MASK,MASK),(65535,65534,7),(0x10007,0x10008,7),(8,9,10)):
        chain()
        for off,value in zip(HANDLES,slots):
            m.put(STATE+off,u32(value))
        m.call(16226,OWNER,allow=((pool_head,8),(OUT,192),*((STATE+k,4) for k in HANDLES)))
        n = min(2,sum((x&65535)==7 for x in slots))+int(65534 in slots)
        require(all(m.word(STATE+k)==MASK for k in HANDLES) and m.word(pool_head+4)==3-n and
                m.trace.count(r[11429])==sum(x!=MASK for x in slots) and m.trace.count(r[11442])==n,
                "Full-word sentinel and halfword lookup")
    for value in (0,1,255):
        for off in CLEAR:
            m.put(STATE+off,[value])
        m.call(15957,OWNER,allow=tuple((STATE+k,1) for k in CLEAR))
        require(all(m.get(STATE+k,1)==b"\0" for k in CLEAR),"Twin entries")
    m.put(pool_head,bytes(8))


def retire(m):
    r = m.r
    saved = r["saved"]
    m.put(SYS+0x5a,bytes(4))
    m.put(HUNTERS+0xa98,u32(PEER)*4)
    m.put(PEER+0xe30,u32(DATA))
    m.put(DATA,[1])
    m.put(DATA+9,[13])
    m.put(DATA+0x93d4,[1])
    for active,phase in product((0,1,255),(0,1,2,254,255)):
        m.put(STATE+0x140,[active,0,0,phase])
        require(m.call(15867,OWNER)==(not active or phase>=2),"Cleanup exclusion")
    for idx,phase,mode in product((0,31,32),(0,1,2),range(8)):
        m.reset()
        m.put(ROSTER+0x18,bytes(132))
        m.put(ROSTER+0x18+idx*4,u32(OWNER))
        m.put(STATE+0x140,[int(mode!=1),0,0,phase])
        m.put(STATE+0x1b4,u32(0 if mode==0 else 8))
        m.put(STATE+0x797f,[4 if mode==2 else 5])
        m.put(STATE+0x1d9,[2 if mode==3 else 1])
        m.put(STATE+0x1da,[0])
        m.put(STATE+0x14c,[13])
        m.put(STATE+0x1c4,h16(0x103))
        m.put(SYS+0x2f,[0 if mode==4 else 2])
        m.uc.mem_write(saved,bytes(0x4000))
        for j in ((0,127) if mode==5 else (127,)):
            m.uc.mem_write(saved+128*j,b"\1")
            m.uc.mem_write(saved+128*j+24,h16(0x103))
        m.uc.mem_write(saved+128,b"\1")
        m.uc.mem_write(saved+128+24,h16(3))
        target = saved+(0 if mode==5 else 127*128)
        entry = idx<32 and phase<2 and mode not in (1,2)
        write = entry and mode>=5
        swap = entry and mode==7
        for state in (STATE,DATA):
            for off in CLEAR:
                m.put(state+off,[11])
            for off in HANDLES:
                m.put(state+off,u32(2))
        m.put(DATA+0x143,[1])
        def reassociate(t,*args):
            if swap:
                t.put(ROSTER+0x18+idx*4,u32(PEER))
        m.call(13546,ROSTER,stubs={r[13545]:reassociate,r[21022]:zero,r[13587]:zero},
               allow=((ROSTER+0x53c,4),(target+0x4d,3),(STATE,0x8000),(DATA,0x8000)))
        state,actor = (DATA,PEER) if swap else (STATE,OWNER)
        visits = [(r[13545],ROSTER),(r[13587],ROSTER)] if entry else []
        if entry and (swap or phase):
            visits.insert(1,(r[21022],actor))
        require([v[:2] for v in m.events]==visits and (not entry or m.events[-1][2]==actor) and
                m.get(target+0x4d,3)==(bytes([2,0,1]) if write else bytes(3)) and
                all(m.get(state+k,1)==bytes([0 if entry else 11]) for k in CLEAR) and
                all(m.word(state+k)==(MASK if entry else 2) for k in HANDLES) and
                (not swap or m.word(STATE+0x7a48)==2),"Roster sweep and slot reread")


def groups(m):
    r = m.r
    for mode,flags,links in product((0,1,2),(0,1,63,126,127),range(4)):
        m.put(GROUPS+0x10,[mode&1])
        m.bind(r["lock"],mode>>1)
        slot = GROUPS+0x20+flags*24
        m.put(slot,u32(CHILD)*2)
        m.put(CHILD+4,u32(0x12340002|(flags<<3)))
        m.put(CHILD+12,u32(PEER if links&1 else 0)+u32(LATE if links&2 else 0))
        m.put(PEER+16,u32(CHILD))
        m.put(LATE+12,u32(CHILD))
        ok = flags!=127
        ret = m.call(12552,GROUPS,CHILD,stubs={r[j]:zero for j in (316,318,12547)},
                     allow=((slot,8),(CHILD+4,16),(PEER+16,4),(LATE+12,4)))
        calls = [r[316]]*bool(mode)+[r[12547]]*ok+[r[318]]*bool(mode)
        require(ret==ok and [v[0] for v in m.events]==calls and (not ok or
                m.get(CHILD+12,8)==bytes(8) and m.word(CHILD+4)==0x123403fa and
                m.word(LATE+12 if links&2 else slot)==(PEER if links&1 else 0) and
                m.word(PEER+16 if links&1 else slot+4)==(LATE if links&2 else 0)),"Group unlink")
    m.bind(r["lock"],0)
    m.put(GROUPS+0x10,[0])
    for mask in range(128):
        m.put(CHILD+4,u32(0xf8000001|mask<<3))
        m.call(22075,CHILD,stubs={r[12552]:zero})
        require([e[:3] for e in m.events]==[(r[12552],GROUPS,CHILD)]*(mask!=127),"Group bits")
    m.reset()
    for tag,nodes in product(range(8),range(4)):
        m.put(STATE+0x2ad8,u32(PEER))
        m.put(PEER+4,u32(tag|0x2000))
        children = [STATE+0xd48+j*0xec8 for j in range(2)]
        for j,p in enumerate(children):
            m.put(p+4,u32(2 if nodes>>j&1 else 0x3f9))
        m.call(15941,OWNER,stubs={r[12547]:zero,r[13585]:zero},
               allow=((STATE,0x3000),(GROUPS+0x20,8)))
        require([e[2] for e in m.events_of(12547)]==[v for j,v in enumerate(children) if nodes>>j&1]
                and [e[1] for e in m.events_of(13585)]==[PEER]*(tag in (1,2))
                and not m.word(STATE+0x2ad8),"Both children before the linked peer")


def inactive(m):
    m.reset()
    r = m.r
    for tag,held in product(range(8),(0,1)):
        bits = 0x80008000|held<<13|tag
        want = 0x80008003 if not held and tag in (1,2) else bits
        for i in (2708,19246):
            m.put(OWNER+4,u32(bits))
            m.call(i,OWNER,stubs={r[13438]:zero},allow=((OWNER+4,4),))
            require(m.word(OWNER+4)==want and [v[1] for v in m.events]==[OWNER]*(i==2708),
                    "Owner tag and unconditional virtual call")
        for flag,pointer in product((0,1),(0,1)):
            m.put(STATE+0x7b00,u32(VT)+u32(bits))
            m.put(STATE+0x140,[4])
            m.put(STATE+0x7afc,u32(PARAM if pointer else 0))
            m.put(STATE+0x1b4,u32(flag))
            m.put(STATE+0xd4c,u32(0x3f8))
            m.put(STATE+0x1c14,u32(0x3f8))
            m.put(OWNER+4,u32(bits))
            def world(t,manager,who,*args):
                require(manager==LINK and who==OWNER and not t.get(STATE+0x140,1)[0],"Callback order")
            m.call(16492,OWNER,stubs={r[13438]:zero,r[21153]:zero,r[21022]:world},
                   allow=((OWNER+4,4),(STATE+0x140,1),(STATE+0x7afc,12)))
            require(m.word(OWNER+4)==m.word(STATE+0x7b04)==want and not m.word(STATE+0x7afc)
                    and not m.get(STATE+0x140,1)[0] and [e[1] for e in m.events]==
                    [STATE+0x7b00]+[PARAM]*pointer+[LINK]*flag,"Activity and detach order")


def initialize(m):
    r = m.r
    m.reset()
    for mask in (0,1,2,0x8421,0xffff,0x10003):
        m.put(STATE+0x3d8,h16(0xf5ff))
        m.call(16033,OWNER,mask,allow=((STATE+0x3d8,2),))
        require(m.get(STATE+0x3d8,2)==h16(0xf5ff&~mask),"Halfword mask clear")
    for byte in (0,1,2,255):
        m.put(OUT,bytes([byte])*48)
        m.call(3677,0,OUT,allow=((OUT,48),))
        require(m.get(OUT,48)==bytes(6)+bytes([byte])*2+bytes(12)+bytes([byte])*4+
                f32(0,1,0,0,0,0),"Sparse record reset")
        m.put(OUT+0x105,[17])
        m.call(21067,OUT,PEER,0x100+byte,allow=((OUT+0x100,5),))
        require(m.get(OUT+0x100,6)==u32(PEER)+bytes([byte,17]),"Pointer and option byte")
        m.put(STATE+0x1b8,f32(2,3))
        m.put(STATE+0x198,f32(2,-3,4))
        m.put(STATE+0x14c,[byte])
        m.put(OUT+4,u32(MASK))
        m.call(22069,OUT,OWNER,allow=((OUT,0xec8),))
        require(m.word(OUT+4)==MASK-0x800 and m.word(OUT+0xe6c)==OWNER and
                m.word(OUT+0xe68)==MASK and m.get(OUT+0xe43,2)==bytes([byte,255]) and
                m.get(OUT+0xea0,16)==f32(2,47,4,0) and m.get(OUT+0x60,16)==f32(6,6,6,0),
                "Auxiliary transform")
        m.put(OWNER+0xd00,f32(10,20,30,40,1,-3,byte))
        m.call(19210,OWNER,stubs={r[15926]:zero,r[16496]:zero},allow=((OWNER+0x40,16),))
        require(m.get(OWNER+0x40,16)==f32(11,17,30+byte,0) and
                [e[:2] for e in m.events]==[(r[15926],OWNER),(r[16496],OWNER)],"Owner transform")
    m.put(SYS+0xc8c,u32(0x101)+u32(0x203))
    for species in (0,0x17,0x18,0x19,0x52,0x53,0x54,0x6d,0x6e,0x6f,0x70,255):
        m.reset()
        m.put(STATE,b"\xcc"*0x8000)
        m.put(STATE+0x1c0,[species])
        m.put(STATE+0x198,f32(1,2,3))
        m.put(STATE+0x1bc,f32(2))
        m.call(16512,OWNER,stubs={r[j]:zero for j in (16550,4718,16112,16182,15926,16496)},
               allow=((OWNER+0xd64,4),(OWNER+0x40,16),(STATE,0x8000)))
        layers = 4 if species in (0x18,0x53,0x6e,0x6f) else 2
        require(m.events[0][:3]==(r[16550],OWNER,layers) and m.trace.count(r[3677])==12 and
                m.get(STATE+0x142,6)==bytes(5)+b"\xcc" and m.get(STATE+0x14b,2)==bytes([1,3]) and
                m.get(STATE+0x3d8,2)==bytes(2) and not m.word(STATE+0x2ad8) and
                m.get(STATE+0x1c4,4)==h16(65535)+bytes(2) and m.get(STATE+0x7eec,1)==b"\1" and
                m.get(STATE+0x78e7,5)==bytes(5) and m.get(STATE+0x560,17)==f32(1,2,3,0)+b"\0" and
                m.get(STATE+0xa80,5)==u32(OWNER)+b"\1" and m.word(STATE+0x3e8)==MASK and
                all(m.word(STATE+p)==MASK for p in HANDLES) and
                all(m.get(STATE+k+0x1c,4)==f32(1) for k in
                    (0x5f0,0xac8,*(0x630+48*j for j in range(10)))),"Initialization footprint")


def teardown(m):
    r = m.r
    m.reset()
    stubs = {r[i]:zero for i in (13585,21153,316,318,16594)}
    stubs[r[173]] = const(ALLOC)
    for level in (0,1,2):
        for i in (1100,21069):
            m.put(OUT,b"\x55"*0x110)
            p = OUT+(8 if i==21069 else 0)
            ret = m.call(i,OUT,stubs=stubs,allow=((OUT,0x64),))
            require(ret==OUT and m.word(p+4)==MASK and m.word(p+0x1c)==MASK and
                    m.get(p+0x48,2)==bytes([0,1]) and len({m.word(p+k) for k in range(0x4c,0x5c,4)})==1
                    and (i==1100 or m.get(OUT+4,4)==b"\x55"*4),"Embedded reset")
        base = STATE+0x7b00
        for i in (22045,4730):
            m.put(base,bytes(0x300))
            m.put(base+0x64,u32(3)+u32(OUT)+u32(PARAM if level else 0))
            m.put(OUT,u32(PEER)+u32(0)+u32(LATE))
            m.put(base+0x9c,u32(PARAM+4 if level else 0))
            m.put(base+0xa8,u32(PARAM+8 if level==2 else 0))
            m.put(base+0x2c8,u32(CHILD if level else 0))
            ret = m.call(i,base,stubs=stubs,allow=((base,0x300),))
            refs = ([PARAM+4*j for j in range(1,level+1)] if i==4730 else [])+[PARAM]*bool(level)
            require(ret==base and [e[1] for e in m.events_of(21153)]==refs and
                    [e[1] for e in m.events_of(318)]==[PEER,LATE] and
                    [e[2] for e in m.events_of(316)]==[CHILD]*(i==4730 and bool(level))+[OUT]
                    and not m.word(base+0x6c),"Nested cleanup")
        for i in (5527,5416,19258):
            m.reset()
            m.put(PEER+4,u32(0x2000+level))
            m.put(LATE+4,u32(0x2003))
            a = OWNER+0xd90
            b = OWNER+0xc78
            m.put(b+4,u32(PEER))
            m.put(b+0x74,u32(0)+u32(PEER)+u32(LATE)+u32(PEER))
            who = {5527:a,5416:b,19258:OWNER}[i]
            refs = []
            for step,p,offs in ((19258,OWNER,range(0xd80,0xd90,4)),
                                 (5527,a,(*range(0x2c,0x40,4),*range(0x64,0x94,4))),
                                 (5416,b,(8,12))):
                for off in offs:
                    if level==2 or level and off%8==0:
                        m.put(p+off,u32(p+off))
                        if i in (step,19258):
                            refs.append(p+off)
            m.call(i,who,stubs=stubs,allow=((OWNER,0xe28),(PEER+4,4)))
            require([e[1] for e in m.events_of(21153)]==refs and all(not m.word(p) for p in refs) and
                    len(m.events_of(13585))==3*int(i!=5527 and level!=0) and
                    (i==5527 or m.get(b+0x74,16)==bytes(16) and m.word(PEER+4)==(level or 0x2000)) and
                    (i!=19258 or m.events[-1][:2]==(r[16594],OWNER)),"Nested resource arrays")
        m.reset()
        st = OWNER+0xe30
        m.put(OWNER+0xe28,u32(st))
        m.put(st+0x57c,u32(MASK)*3)
        m.put(st+0xd40,u32(CHILD if level else 0))
        m.put(st+0xd4c,u32(0x3f8))
        m.put(st+0x1c14,u32(0x3f8))
        m.call(16541,OWNER,stubs={**stubs,**{pc:zero for pc in r["callbacks"]}},allow=((OWNER,0x9000),))
        require(m.get(st+0x57c,12)==bytes(12) and not m.word(st+0xd40) and
                [e[1] for e in m.events_of(21153)]==[CHILD]*bool(level) and
                m.events[-1][:2]==(r[16594],OWNER),"Return to enclosing owner")
        for pc,(off,stride,n) in zip(r["callbacks"],((0x2ae0,0xcb8,6),(0xd48,0xec8,2),(0xc08,0x98,2))):
            require([v[1] for v in m.events if v[0]==pc]==[st+off+j*stride for j in reversed(range(n))],
                    "Reverse iteration order")


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Lifecycle(images[reg],reg,r)
        for test in (place,advance,select,publish,unlink,retire,groups,inactive,initialize,teardown):
            test(m)
        require(set(m.summary)==set(STARTS) and min(m.summary.values())>=2,"Lifecycle coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Lifecycle case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in STARTS}
