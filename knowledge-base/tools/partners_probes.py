"""Recover partner scans, attachment changes, action prefaces and peer selection.
Use only region-local call targets, fresh scratch actors and a bounded CPU.
"""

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
STARTS = (13462,13492,13745,13795,14642,14653,14654,14655,14662,14683,14706,14712,15862,15916,
          15983,16077,16094,16287,16469,16529)


def f32(*values):
    return struct.pack("<"+"f"*len(values),*values)


def lookup(images):
    sizes = {13462:0x70,13492:0xbc,14642:0x27c,14653:0x58,14654:0x128,14655:0xb8,
             14662:0x1f4,14683:0x3d4,14706:0x114,14712:0x4c,15854:0xf4,15862:0xa4,15916:0xec,15983:0x18,
             16077:0x14,16094:0x134,16287:0x84,16469:0x58,16529:0xb4}
    found = recover(images,{i:(0,n) for i,n in sizes.items()})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((13462,0x14,13795),(14642,0x18c,15936),(14642,0x1a8,13578),
                      (14642,0x1e8,16498),(14642,0x200,15862),(14642,0x29c,16499),
                      (14653,0x2c,16499),(14654,0xd8,16529),(14655,0x34,15842),
                      (14655,0x7c,15983),(14655,0xa0,16287),(14662,0xbc,16077),
                      (14662,0x110,15842),(14662,0x150,16529),(14662,0x174,15842),
                      (14662,0x1bc,15983),(14662,0x2e4,14655),(14662,0x314,14654),
                      (14662,0x340,16287),(14683,0x44,13578),(14683,0x6c,16499),
                      (14683,0x100,16499),(14683,0x150,14653),(14683,0x198,14715),
                      (14683,0x1f8,15950),(14683,0x224,16130),(14683,0x2d8,16498),
                      (14683,0x308,16498),(14683,0x370,19237),(14683,0x444,19202),
                      (14683,0x458,13743),(14706,0x80,16498),(14706,0x9c,16498),
                      (14706,0xb8,16498),(14706,0xd4,16498),(14706,0xe0,14712),
                      (15854,0x40,13480),(15862,0x54,13480),(15862,0xd4,13480),(15862,0xe8,13480),(15862,0x10c,13480),
                      (15862,0x138,13480),(15916,0x58,13745),(15916,0xa0,5404),(15916,0xd0,5404),
                      (16094,0x28,13462),(16094,0x48,13492),(16287,0x10,16044),(16469,0x28,16094),
                      (16469,0x50,15864)))
        for a,p,b in ((14642,0x27c,15916),(14662,0x358,14654),(15936,0x18,13480),
                      (14683,0x53c,19237)):
            require(tail(im,r[a]+p)==r[b],"Partner branch")
        for i,p,k in ((13462,0x70,"quest"),(13492,0xbc,"saved"),(14642,0x2c8,"vector"),
                      (14642,0x2d4,"roster"),(13480,0x14,"species"),(16044,0x2c,"scales")):
            r[k] = load_word(im,r[i]+p)
        require(r["roster"]==load_word(im,r[14683]+0x3d8)==load_word(im,r[15936]+0x20)==load_word(im,r[16094]+0x134)==
                load_word(im,r[15862]+0x20c) and r["quest"]==load_word(im,r[15916]+0xec),
                "Partner globals")
        for i,p,choices in ((15862,0xa4,(0x11c,0x1f8,0x1f8,0x128,0x11c,0x1f0,0x14c)),
                            (14662,0x1f4,(0x32c,0x22c,0x32c,0x488,0x32c,0x32c,0x57c,0x634,0x32c,
                                          0x32c,0x69c,0x810,0x32c,0x868)),
                            (14706,0x114,(0xabc,0x158,0x408,0xabc,0x450,0xabc,0x49c,0x4ac,0xabc,
                                          0xabc,0x888,0x9c4,0xabc,0xabc,0xabc,0xabc,0xa20))):
            require(all(load_word(im,r[i]+p+j*4)==r[i]+d for j,d in enumerate(choices)),
                    "Action tables")
    return found

class Pair(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.after = 0x100000+len(image)
        self.pages = set()
        self.stage = QUEST+(0xd480 if region=="jpn" else 0xdc88)
        self.mask = QUEST+(0xad60 if region=="jpn" else 0xad64)
        self.data(r["vector"],12)
        self.data(r["saved"],0x4000)
        self.uc.mem_write(r["vector"],f32(1,2,3))
        self.bind(r["quest"],QUEST)
        self.bind(r["roster"],ROSTER)
        self.bind(r["species"],SPEC)
        self.bind(r["scales"],SCALE)
        self.put(OWNER+0x8d88,u32(CHILD))
        for who,st in ((OWNER,STATE),(PEER,DATA),(LATE,SECOND)):
            self.put(who+0xe28,u32(st))
            self.put(who,u32(VT))
        for key in (0,0x19,0x5e):
            self.put(SPEC+key*4,u32(SPEC+0x800))
        self.put(SPEC+0x800,u32(PARAM))
        self.put(PARAM+0x48,u32(PARAM+0x100))
        self.put(PARAM+0x64,u32(777))
        self.put(PARAM+0x100,f32(*range(1,13)))
        self.put(VT+0x40,u32(r[13578]))
        self.put(VT+0x48,u32(r[13578]))
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)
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


def peers(m):
    for j in range(5):
        m.put(QUEST+0xac90+j*16,u32(10+j))
        m.put(ROSTER+0x1388+j*2,h16(20+j))
    for i in range(8):
        require(m.call(13795,QUEST+i*4)==QUEST+i*4+0xac90,"Quest keys")
        require(m.call(13462,ROSTER,10+i)==(20+i if i<5 else 65535),"Peer key")
    m.put(STATE+0x1c4,h16(11))
    m.put(DATA+0x1c4,h16(21))
    m.put(SECOND+0x1c4,h16(21))
    saved = m.r["saved"]
    for seat,copy,which in product((0,7,31,32),(0,2,127,128),range(4)):
        m.put(ROSTER+0x18,bytes(136))
        m.put(ROSTER+0x18+4*seat,u32(PEER))
        if seat<31:
            m.put(ROSTER+0x94,u32(LATE))
        m.uc.mem_write(saved,bytes(0x4000))
        if copy<128:
            m.uc.mem_write(saved+copy*128,bytes([1]))
            m.uc.mem_write(saved+copy*128+24,h16(21))
        m.put(OUT,u32(MASK)*2)
        ret = m.call(13492,ROSTER,21,OUT if which&1 else 0,OUT+4 if which&2 else 0,allow=((OUT,8),))
        expected = 1 if seat<32 else 2 if copy<128 else 0
        a = PEER if expected==1 else 0
        b = saved+128*copy if expected==2 else 0
        require(ret==expected and m.word(OUT)==(a if which&1 else MASK) and
                m.word(OUT+4)==(b if which&2 else MASK) and m.call(16094,OWNER)==a,
                "Roster first, saved only, absent")
    m.put(ROSTER+0x18,bytes(136))
    m.put(ROSTER+0x18,u32(PEER))
    for typ,sub in ((0,0),(11,7),(11,8),(11,9),(11,10),(12,1),(12,255),(14,0),(14,1),(15,0)):
        m.put(DATA+0x1ca,[typ,sub])
        for strict,same,distance,other in product((0,1),(0,1),(0,4999,5000,5001),(0,1)):
            m.put(DATA+0x14c,[other])
            m.put(DATA+0x198,f32(distance,99999,0))
            ok = typ not in (11,12,14) or not strict and (
                typ==11 and sub in (8,9) or typ==14 and sub==1)
            want = ok and not (same and other) and distance<=5000
            require(m.call(16094,OWNER,1,strict,same)==(PEER if want else 0),"Peer filters")
    m.put(DATA+0x1ca,[0,0])
    for prior,stored,k in product((0,3,4),(0,1),(0,2,255)):
        m.put(STATE+0x278,[prior])
        m.put(DATA+0x1c2,[k])
        m.put(ROSTER+0x18,u32(PEER if stored else 0))
        m.call(16469,OWNER,stubs={m.r[15864]:zero})
        expect = [(m.r[15864],OWNER,3,2,k)] if prior!=3 and stored else []
        require(m.events==expect and m.trace.count(m.r[16094])==int(prior!=3),"Association gate")
    m.put(ROSTER+0x18,bytes(136))
    m.put(STATE,bytes(0x8000))
    m.put(DATA,bytes(0x8000))


def alerts(m):
    for flag in (0,1<<30,1<<31,MASK):
        m.put(m.mask,u32(flag))
        enabled = bool(flag&1<<30)
        require(m.call(13745,QUEST)==enabled,"Regional bit 30")
        for before,after,large in product(range(4),range(4),(0,1)):
            m.put(STATE+0x1b4,u32(large))
            m.put(STATE+0x34b,[0x17,before])
            m.put(STATE+0x204,[0])
            m.put(STATE+0x350,f32(8))
            allow = ((STATE+0x34b,2),(STATE+0x350,4),(STATE+0x204,1))
            m.call(15916,OWNER,after,allow=allow if before!=after else (),stubs={m.r[5404]:zero})
            one = before!=after and after==1
            cue = {(0,2):1000,(2,0):1001}.get((before,after)) if large else 0
            require(m.get(STATE+0x34b,2)==bytes([0 if one else 0x17,after]) and
                    m.get(STATE+0x350,4)==f32(8 if before==after else 0) and
                    m.get(STATE+0x204,1)==bytes([int(bool(one and large and enabled))]) and
                    [e[1:4] for e in m.events]==([(OWNER+0xc78,cue,MASK)] if cue else []),
                    "Alert publication")
    m.put(m.mask,u32(0))
    for phase,prior in product(range(8),range(7)):
        m.put(STATE,bytes(0x8000))
        m.put(STATE+0x1c8,[prior])
        m.put(STATE+0x624,f32(120))
        m.put(STATE+0xb02,[3])
        m.call(15862,OWNER,phase,allow=((STATE+0x960,16),(STATE+0xb02,1),(STATE+0x1c8,1),
                                       (STATE+0x19c,4),(STATE+0x214,4),(STATE+0x1a8,4)))
        off = {1:3,2:3,5:6,6:9}.get(phase,0)
        require(m.get(STATE+0x960,16)==f32(off+1,off+2,off+3,0) and
                m.get(STATE+0xb02,1)==bytes(1) and m.get(STATE+0x1c8,1)==bytes([phase]) and
                m.word(STATE+0x214)==(777 if phase==3 and prior!=3 else 0) and
                m.word(STATE+0x1a8)==(0xc000 if phase==5 and prior!=5 else 0) and
                m.get(STATE+0x19c,4)==f32(120 if phase in (0,4) and prior!=phase else 0),
                "Phase vector")
    m.put(STATE,bytes(0x8000))

def scan(m):
    r = m.r
    for key,group,code in product((0x19,0x1a,0x5f,0x60), (0,11,12,14,15),(0,255)):
        m.put(DATA+0x1c0,[key])
        m.put(DATA+0x1ca,[group,code])
        m.put(CHILD+0x50,u32(MASK))
        good = key in (0x1a,0x5f) and group not in (11,14) and (group,code)!=(12,255)
        ret = m.call(14653,OWNER,PEER,allow=((CHILD+0x50,4),))
        require(ret==good and m.word(CHILD+0x50)==(PEER if good else 0),"Reject invalid link")
    require(not m.call(14653,OWNER,0,allow=((CHILD+0x50,4),)),"Null partner")
    m.put(SECOND+0x1c0,[0x5f])
    m.put(PARAM+0x74,f32(100))
    for first,sub,phase,peer_flag in product((0x1a,0x5e,0x5f,0),(0,1,2),(0,1,2),(0,1)):
        m.put(ROSTER+0x18,bytes(128))
        m.put(DATA+0x1c0,[first])
        m.put(DATA+0x1ca,[11 if sub==1 else 0,0])
        m.put(DATA+0x34c,[peer_flag])
        m.put(SECOND+0x34c,[peer_flag])
        m.put(ROSTER+0x18+8,u32(PEER))
        m.put(ROSTER+0x94,u32(LATE if sub!=2 else 0))
        m.put(STATE,bytes(0x8000))
        m.put(CHILD,bytes(0x80))
        m.put(STATE+0x1c0,[0x19])
        m.put(STATE+0x1ca,[12 if phase else 0,1])
        m.put(STATE+0x7989,[int(phase==2)])
        m.put(STATE+0x7eec,[77])
        m.put(CHILD+0x78,[7])
        m.put(STATE+0x50,u32(MASK))
        m.put(CHILD+0x50,u32(MASK))
        m.put(PARAM+0x64,u32(777))
        m.call(14642,OWNER,allow=((CHILD,0x7a),(STATE+0x1c8,2),(STATE+0x7a14,4),
                                  (PARAM+0x64,4),(STATE+0x960,16),(STATE+0xb02,1),(STATE+0x19c,4),
                                  (STATE+0x7eec,1),(STATE+0x349,4),(STATE+0x350,4)))
        matched = first in (0x1a,0x5f)
        expect = (0 if sub==1 else PEER) if matched else (LATE if sub!=2 else 0)
        alerted = phase==2 and peer_flag and expect
        require(m.trace.count(r[13578])==(3 if matched else 32) and
                m.word(CHILD+0x50)==expect and m.word(STATE+0x50)==MASK and
                m.get(STATE+0x7eec,1)==bytes([0 if phase else 77]) and
                m.get(CHILD+0x79,1)==bytes([int(phase==2)]) and
                m.get(CHILD+0x54,4)==f32(3600 if phase==2 else 0) and
                m.get(STATE+0x349,4)==bytes([7,0,0,1] if alerted else [0]*4) and
                m.get(CHILD+0x10,16)==f32(1,2,3,0) and m.get(PARAM+0x64,4)==f32(1170),
                "First raw match and chained alert")
        require(all(r[14642]+p in m.trace for p in (0x24,0x28,0x2c,0x188,0x1a8)) and
                r[14642]+0x2a not in m.trace,"Instruction crossing a legacy split")
        for height in (89,90,91):
            m.put(STATE+0x180,f32(height))
            require(m.call(15854,OWNER)==int(not phase or height>=90),
                    "Availability and native target conditions")
    m.put(STATE,bytes(0x8000))
    m.put(DATA,bytes(0x8000))
    m.put(CHILD,bytes(0x80))


def attachment(m):
    r = m.r
    for x in (0,1,2,3,4,5,6,255):
        m.put(STATE+0x78e7,[x])
        m.call(15983,OWNER,allow=((STATE+0x78e7,1),))
        require(m.get(STATE+0x78e7,1)==bytes(1),"Attachment clear")
        m.put(OUT,f32(1,2,3,4))
        m.scalar(2.5)
        m.call(16529,OWNER,PEER,200,OUT,stack=(x,),stubs={r[13578]:zero},
               allow=((STATE+0x180,4),(STATE+0x78e7,29),(OWNER+0x3a,2)))
        require(m.get(STATE+0x78e7,29)==bytes([x])+u32(PEER)+u32(200)+f32(1,2,3,0,2.5) and
                len(m.events)==int(x==4) and (x!=4 or m.get(OWNER+0x3a,2)==h16(1)),"Link package")
    m.put(STATE,bytes(0x8000))
    for n,rate in product((-1,0,1,2,7,129,130),(0,0.5,1,2)):
        m.put(SCALE+32+12,f32(rate))
        m.put(STATE+0x416,[1])
        m.call(16287,OWNER,n&MASK,allow=((STATE+0x7a40,4),))
        expected = n if n<=0 else max(1,int(rate*n))
        require(m.get(STATE+0x7a40,4)==h16(expected&65535)*2,"Scaled duration pair")
    for flag,exists,a,b in product((0,1),(0,1),(0.5,1,1.25),(0.75,1,2)):
        m.put(STATE,bytes(0x8000))
        m.put(STATE+0x1bc,f32(a))
        m.put(DATA+0x1bc,f32(b))
        m.put(CHILD+0x50,u32(PEER if exists else 0))
        m.call(14654,OWNER,flag,allow=((STATE+0x180,4),(STATE+0x1a8,12),
                                     (STATE+0x78e7,29),(STATE+0x1c9,1)) if exists else ())
        require(m.get(STATE+0x1c9,1)==bytes([exists]) and
                m.trace.count(r[16529])==int(exists and not flag),"Link flag")
        if exists and not flag:
            require(m.get(STATE+0x78e7,29)==bytes([3])+u32(PEER)+u32(200)+
                    f32(0,120*(b-a),180*(b-a),0,1),"Scale difference")
    for mode,enabled,exists in product(range(7),(0,1),(0,1)):
        m.put(STATE,bytes(0x8000))
        m.put(STATE+0x1c9,[3])
        m.put(STATE+0x78e7,[mode])
        m.put(STATE+0x1a8,u32(7)+u32(65530)+u32(8))
        m.put(DATA+0x1ac,u32(8))
        m.put(DATA+0x624,f32(700))
        m.put(CHILD+0x50,u32(PEER if exists else 0))
        m.call(14655,OWNER,enabled,allow=((STATE+0x1c9,1),(STATE+0x1a8,12),(STATE+0x78e7,1),
                                         (STATE+0x624,4),(STATE+0x7a40,4)) if exists else ())
        add = exists and not enabled and 1<=mode<=5
        require(m.get(STATE+0x1c9,1)==bytes([2 if exists else 3]) and
                m.get(STATE+0x78e7,1)==bytes([0 if exists and not enabled else mode]) and
                m.word(STATE+0x1ac)==(2 if add else 65530) and
                m.get(STATE+0x624,4)==f32(700 if exists else 0) and
                m.word(STATE+0x7a40)==(MASK if exists else 0),"Detach and wrap")
    m.put(STATE,bytes(0x8000))
    m.put(DATA,bytes(0x8000))

def notify(m):
    r = m.r
    mocked = {r[13578]:zero}
    for tag in range(8):
        m.put(LINK,u32(VT)+u32(tag))
        m.put(CHILD+0x48,u32(LINK))
        m.call(14712,OWNER,stubs=mocked,allow=((CHILD+0x48,4),))
        require(not m.word(CHILD+0x48) and len(m.events)==int(tag in (1,2)),"Release tag")
    for tag,prior in product(range(8),(0,1,0x80,MASK)):
        m.put(STATE+0x420,u32(prior))
        m.call(16077,OWNER,tag,allow=((STATE+0x420,4),))
        require(m.word(STATE+0x420)==prior&~tag,"Clear mask")
    for tag,linked,current in product(range(8),(0,1),(0,1,5,6)):
        m.put(CHILD,bytes(0x80))
        m.put(STATE,bytes(0x8000))
        m.put(PEER+4,u32(tag))
        m.put(STATE+0x50,u32(MASK))
        m.put(CHILD+0x50,u32(PEER))
        m.put(STATE+0x1c9,[linked])
        m.put(STATE+0x78e7,[current])
        m.put(STATE+0x420,u32(0x180))
        m.put(STATE+0x1ac,u32(65532))
        m.put(DATA+0x1ac,u32(7))
        m.call(14662,OWNER,0,0,allow=((CHILD,0x69),(STATE+0x420,4),(STATE+0x42c,2),
                                     (STATE+0x180,4),(STATE+0x1a8,12),(STATE+0x78e7,29)))
        valid = tag in (1,2)
        was = 1<=current<=5
        attach = valid and linked and not was
        detach = valid and not linked and was
        require(m.word(CHILD+0x50)==(PEER if valid else 0) and m.word(STATE+0x50)==MASK and
                m.word(STATE+0x420)==0x100 and m.get(STATE+0x42c,2)==h16(0x4000) and
                m.word(STATE+0x1ac)==(0 if attach else 3 if detach else 65532) and
                m.get(STATE+0x78e7,1)==bytes([3 if attach else 0 if detach else current]),
                "Seltas checks")
        if attach:
            require(m.get(STATE+0x78f0,16)==f32(0,0,80,0),"Notification vector")
    cases = ((7,0x51),(7,0x52),(16,4),(16,5),(7,0x50),(0,0),(16,6))
    for tag,mode,(g,k),step in product(range(8),range(4),cases,(-1,0,5,6)):
        m.put(CHILD,bytes(0x80))
        m.put(STATE,bytes(0x8000))
        m.put(PEER+4,u32(tag))
        m.put(STATE,u32(MASK))
        m.put(CHILD,u32(PEER))
        m.put(CHILD+0x48,u32(LINK))
        m.put(LINK,u32(VT)+u32(1))
        m.put(STATE+0x1c9,[1+mode*2,g,k])
        m.put(STATE+0x7a14,u32(6))
        m.call(14706,OWNER,16 if step>=0 else 0,max(0,step),stubs=mocked,
               allow=((CHILD,0x4c),(STATE+0x1c9,1),(STATE+0x7a14,4),(STATE+0x41d,1)))
        skip = (g,k) in cases[:4]
        now = 3 if step==0 else 0 if step==6 else mode
        require(m.word(CHILD)==(PEER if tag in (1,2) else 0) and m.word(STATE)==MASK and
                m.word(CHILD+0x48)==(LINK if skip else 0) and len(m.events)==int(not skip) and
                m.get(CHILD+0x1b,1)==bytes([now]) and m.get(STATE+0x1c9,1)==bytes([1+2*now]) and
                m.word(STATE+0x7a14)==(6 if step==6 else 4) and
                m.get(STATE+0x41d,1)==bytes([128 if step in (5,6) else 0]),"Queen checks")

def queen(m):
    # A failed current-action check has a different outcome from a rejected object tag.
    m.put(OWNER+0x14,f32(1))
    m.put(ROSTER+0x18,bytes(128))
    m.put(ROSTER+0x28,u32(PEER))
    m.put(ROSTER+0x94,u32(LATE))
    m.put(PEER+0x8d88,u32(OUT))
    m.put(LATE+0x8d88,u32(OUT+128))
    for key,skip,enabled,prior in product((0x19,0x5e,0x1a),(0,1),(0,1),(0,1)):
        m.put(STATE,bytes(0x8000))
        m.put(STATE,u32(MASK))
        m.put(STATE+0x1c0,[0x1a])
        m.put(CHILD,bytes(0x60))
        m.put(CHILD,u32(PEER if prior else 0))
        m.put(OUT,bytes(256))
        for k,(who,state) in enumerate(((PEER,DATA),(LATE,SECOND))):
            m.put(who+4,u32(1))
            m.put(state+0x1c0,[0x5e if k else key])
            m.put(state+0x1c9,[enabled,0 if k or not skip else 11,0])
        m.call(14683,OWNER,allow=((CHILD,0x40),(STATE+0x1c9,1),(OWNER+0xca8,4),
                                  (STATE+0x42c,2),(OUT+0x50,4),(OUT+0xd0,4)))
        early = not skip and key!=0x1a
        dst = PEER if prior or early else LATE
        expect = 0 if prior else 5 if early else 32
        require(m.word(STATE)==MASK and m.word(CHILD)==dst and m.trace.count(m.r[13578])==expect and
                m.trace.count(m.r[14653])==int(not prior) and
                m.word(OUT+0x50)==(OWNER if not prior and early else 0) and
                m.word(OUT+0xd0)==(OWNER if not prior and not early else 0) and
                m.get(STATE+0x1c9,1)==bytes([int(bool(enabled and not (prior and skip)))]),
                "Queen scan and reverse link")
    m.put(m.stage,u32(OUT+0x200))
    m.put(OUT+0x264,u32(OUT+0x300))
    m.put(DATA+0x1c9,bytes(3))
    for code,mode,delta in product((0,1,2,3,255),(1,2),(-2,-1,0,1)):
        m.put(OUT+0x38b,[code])
        m.put(CHILD,bytes(0x60))
        m.put(CHILD,u32(PEER))
        m.put(STATE+0x1c9,[mode*2])
        threshold = 900 if mode==2 else 2400 if code in (2,3) else 3000
        m.put(CHILD+0x1c,f32(threshold+delta))
        m.put(CHILD+0x28,f32(100))
        m.call(14683,OWNER,allow=((CHILD,0x40),(STATE+0x1c9,1),(OWNER+0xca8,4),(STATE+0x42c,2)))
        next_mode = mode+int(delta>=-1)
        require(m.get(STATE+0x1c9,1)==bytes([next_mode*2]) and
                m.get(CHILD+0x1c,4)==f32(0 if next_mode!=mode else threshold+delta+1),
                "Queen stage increment")


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Pair(images[reg],reg,r)
        for test in (peers,alerts,scan,attachment,notify,queen):
            test(m)
        require(set(m.summary)==set(STARTS)|{15854} and m.summary[15854]==216 and
                min(m.summary.values())>=2,"Partner coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Partner case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in STARTS}
