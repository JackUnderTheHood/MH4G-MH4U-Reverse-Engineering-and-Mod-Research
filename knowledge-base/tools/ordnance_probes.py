"""Follow independent shell, child, timer and effect dispatch with synthetic inputs."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,Fixture,f32,zero,const
from replay_native import ARENA,h16,u32
from siege_probes import lookup as siege

ACT = ARENA+0x10000
CTX = ARENA+0x30000
ARM = ARENA+0x40000
REQ = ARENA+0x50000
PART = ARENA+0x60000
MORE = PART+0x2000
MAN = ARENA+0x70000
LINK = ARENA+0x80000
SND = ARENA+0x90000
TBL = ARENA+0xa0000
VT = ARENA+0xb0000
MARK = 0x09101b7c

STARTS = (4262,4294,12894,12900,12940,17036,17044,17045,17052,17054,19402,21441,21449,21504,
          22405,22406,22410,22411,22412,22419,22420,22465,22468,22469,22470,22471,22472,22848,22854)


def lookup(images):
    rows = siege(images)
    scans = recover(images,{12894:(0,84),22848:(0,88),17045:(0,20)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(scans[reg])
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,((12894,0x34,4294),(12894,0x48,12940),(22848,4,19910),
                      (12940,0xc0,12873),(12940,0x108,22854),(12940,0x120,12873),
                      (12873,0x42c,22422),(12873,0x440,22420),(12873,0x534,22467),(12873,0x548,22465),
                      (12873,0x560,22474),(12873,0x574,22472),(22420,12,17055),(22420,0x4c,17053),
                      (22420,0xdc,22405),(22420,0x10c,3677),(22465,12,17055),(22465,0x48,17053),
                      (22472,12,17055),(22472,0x54,17053),(22472,0x154,22411)))
        r[4262] = tail(im,r[22854]+16)
        for k,at in ((17,0x424),(23,0x52c),(24,0x558)):
            require(val(12873,28+4*k)==r[12873]+at,"Factory selector")
        r["parent"],r["other"],r["child"] = val(22420,0x148),val(22465,0xec),val(22472,0x170)
        require(val(22472,0x168)==r["parent"] and len({r["parent"],r["child"],r["other"]})==3,
                "Parent and child tables")
        r[22406],r[22419] = val("parent",88),val("parent",96)
        r[22469],r[22470],r[22471] = (val("child",n) for n in (88,92,96))
        r[17054] = tail(im,r[22419]+0x134)
        targets(im,r,((22406,0x18,19259),(22406,0x20,19256),(22406,0x58,21471),
                      (22406,0x98,12557),(22406,0x10c,19093),(22406,0x158,21153),
                      (22406,0x174,17052),(22406,0x390,19440),(22406,0x3ac,19441),
                      (22406,0x1bc,3557),(22406,0x704,22408),(17052,0x2c,17038),
                      (22406,0x180,22410),(22410,0x30,19718),(22410,0x74,19547),(22410,0x168,4293),(22410,0x130,24315),(22406,0x1dc,19402),(22406,0x1ec,19942),
                      (22469,0x28,22468),(22468,0x28,17052),(22468,0x68,22410),(22468,0x74,19402),
                      (22468,0x8c,19942),(22470,0x7c,17036),(22470,0xbc,17044),(22471,0x74,12900),
                      (22419,0x58,22854),(22419,0x94,12900),(22419,0xc4,12900),(22419,0xf4,12900),
                      (22419,0x124,22413),(22419,0xa0,22412),(12900,0x44,12873),(22412,20,21504),(22412,0x84,21449),
                      (22412,0xf0,21441),(22412,0x14c,21441),(22412,0x12c,4663),(22412,0x160,4666),
                      (21441,0x40,21409),(21441,0x60,21484),(19402,0x1c,4352),(19402,0x2c,19542),
                      (4262,0x28,4258),(4294,0x24,4258),(22405,0x1c,24318),(22405,0x204,24315),
                      (22405,0x294,19629)))
        require(tail(im,r[22470]+0xd4)==r[22468] and tail(im,r[22471]+0x84)==r[17054],
                "Child update and exit")
        for name,i,n in (("items",12894,0x54),("system",12873,0xb94),("effects",22412,0x190),
                         ("sound",22412,0x194),("objects",22419,0x13c),("geo",22420,0x154),
                         ("origin",21504,0xb0),("level",21441,0x6c),("summary",12940,0x12c),
                         ("site",22406,0x560)):
            r[name] = val(i,n)
        require(val(22854,20)==val(19402,0x34)==r["items"] and val(22471,0x88)==r["objects"] and
                val(17055,0xcc)==val(22465,0xf4)==r["origin"],"Shared services")
    return rows


def words(*args):
    return b"".join(u32(n&0xffffffff) for n in args)


def bf(v):
    return struct.unpack("<I",f32(v))[0]


def byte(m,p,n):
    m.put(p,bytes([n&255]))


class Child(Fixture):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(items=LINK,system=MAN,effects=MAN,sound=SND,objects=MAN,level=LINK,geo=LINK)
        self.data(r["origin"]-256,768)
        for j,x in enumerate((0,0,0,0,1,1,1,0)):
            self.bind(r["origin"]+4*j,bf(x))
        self.put(ACT,words(VT))
        self.put(ACT+0xe30,u32(CTX))
        self.put(ACT+0xa29c,u32(ARM))
        self.put(ACT+0xe28,u32(CTX+0x3000))
        self.put(CTX+16,f32(1,3,5,0))
        self.put(ARM+0xbc,h16(0x1234))
        byte(self,CTX+9,6)
        self.base = self.stubs_for(3677,24315,24318,19629)
        self.calls = {**self.base,r[12557]:const(1)}
        self.calls.update({r[i]:const(PART) for i in (22422,22467,22474)})
        self.collide = {**self.stubs_for(17052,22410,4352),r[19542]:const(0x9234)}

    def reset(self,size=768):
        self.put(PART-8,b"start..." + bytes(size)+b"...end!!")
        return ((PART,size),)


def selector(m):
    r = m.r
    for i,k,variant in product((4262,4294),(0,9,11,12,13,16),(0,1,2,3)):
        # Supply artificial lookups for the accepted alternate item branch.
        m.put(REQ,words(k,0,0,1|1<<24,0,0,0))
        if i==4294:
            at = m.word(r[i]+{11:0xec,12:0xf0,16:0xf4}.get(k,0xec))+5
            m.bind(at,0xff8f3703)
            target = (3,55,0xffffff8f,0xffffffff)[variant]
        else:
            at = m.word(r[i]+(0xc0 if k==16 else 0xbc))+(6 if k==16 else 8)
            m.bind(at,0x54321abc)
            target = 188
        ok = k in (11,12,16)
        result = m.call(i,LINK,REQ,variant,stubs={r[4258]:const(1)})
        require(result==(target if ok else 0) and len(m.events)==int(ok),"Alternate selector")
    for sub in (0,1,2,3):
        m.put(CTX+0x1c0,words(11,0,0,1<<24,3,4,5))
        m.bind(m.word(r[4294]+0xec)+5,0x08070605)
        stubs = {r[4258]:const(1),r[12940]:const(MARK)}
        ret = m.call(12894,MAN,ACT,7,sub+8,stubs=stubs)
        require(ret==MARK and m.events_of(12940)==[(MAN,ACT,5+sub,7)],"Only two mode bits")
        p = m.events_of(4258)[0][1]
        require(m.get(p,28)==m.get(CTX+0x1c0,28),"Stack copy of the item")
    for k in (0,11,12,16):
        m.put(CTX+0x1c0,words(k,0,0,1))
        ret = m.call(22854,ACT,stubs={r[4258]:const(1)})
        require(ret==(188 if k else 0) and r[4262] in m.trace,"Tail transfer to class lookup")
    for n in (0,1,9,255):
        m.put(ARM+0x164,bytes([n])*8)
        m.put(ACT+0xace0,b"!")
        m.put(ACT+0xacf4,f32(n+1))
        ret = m.call(22848,ACT,stubs={r[19910]:const(ACT)},allow=((ACT,4),(ACT+0xace0,1),
                     (ACT+0xacf4,4),(CTX+49,1),(ARM+0x164,8)))
        p = m.word(r[22848]+0x60)
        require(ret==ACT and m.word(ACT)==m.word(r[22848]+88) and m.get(CTX+49,1)==bytes([9]) and
                m.get(ARM+0x164,8)==words(p,p-16) and not any(m.get(ACT+0xace0,1)+m.get(ACT+0xacf4,4)),
                "Player options and paired references")

def requests(m):
    r = m.r
    m.bind(r["objects"]+4,0x0300fe01)
    for j in range(5):
        m.bind(r["objects"]+10+2*j,7+j)
    m.bind(r["objects"]+8,0x0007fe04)
    for k,mode,mask in product(range(11),(0,2),(0,1,5,10,31)):
        m.bind(r["summary"]+4*k,TBL)
        selected = [(j,j+2) for j in range(5) if mask>>j&1]
        m.put(TBL,bytes([2+j if mask>>j&1 else 18 for j in range(5)]))
        captured = []
        def observe(cpu,man,kind,p,d):
            require((man,kind,cpu.word(p))==(MAN,17,ACT),"Shell request route")
            captured.append((cpu.get(p+4,4),cpu.get(p+8,3)))
            return MARK
        m.call(12940,MAN,ACT,k,mode,stubs={r[12873]:observe})
        base = 7+{5:1,6:2,7:3,8:4,9:4}.get(k,0)
        expect = [(h16((base*s)&65535)+bytes([v,4-j]),h16(k)+bytes([mode]))
                  for j,v in selected for s in [(4,3,0,-2,1)[j]]]
        require(captured==expect,"Five candidate slots, skip values, signed steps and class range")
    for level,k in product((0,1,2,3,7),(0,1,2,9)):
        byte(m,ARM+0x174,level)
        m.call(12940,MAN,ACT,k,1,stubs={r[22854]:const(0x12903),r[12873]:const(MARK)})
        a,b,p,_ = m.events_of(12873)[0]
        require((a,b)==(MAN,17) and m.get(p,11)==words(ACT)+h16(0)+bytes([15 if level>=2 else 16,0])+
                h16(0x2903)+bytes([1]),"Mode one bypasses the five slots")

def options(m):
    r = m.r
    groups = ((),(108,),(109,),(273,),(110,),(107,),(274,),(2,),(122,),(123,),(124,),(125,),
              (275,),(108,109,110),(109,110),(110,107,122,123,124,125))
    for skills,state,tag in product(groups,(0,0x4000),(0,1,2,3)):
        m.put(ARM+0x1f4,u32(state))
        byte(m,PART+0x284,tag)
        m.put(PART+0x274,words(-1))
        hooks = {**m.base,r[24318]:lambda _,a,b,*args:int(b in skills)}
        m.call(22405,PART,ACT,stubs=hooks,allow=((PART+0x274,4),))
        value = 256 if 108 in skills else 1 if 109 in skills or 273 in skills else 512 if 110 in skills else 0
        if 107 in skills or 274 in skills:
            value |= 2048
        if state:
            value |= 1024
        if 125 in skills or 275 in skills:
            value |= 4096
        for key,opt,test in ((122,8,0),(123,16,2),(124,32,1)):
            if (key in skills or 2 in skills) and tag==test:
                value |= opt
        require(m.word(PART+0x274)==value,"Ordered tests and class-specific options")
    m.put(ARM+0x1f4,u32(0))
    for state,flags in product((0,5,6,30,40),range(16)):
        tests = (0x2000,0x10000000,0x200000,0x8000000)
        hooks = {**m.base,r[24315]:lambda _,a,b,*args:int(b==state),
                 r[19629]:lambda _,a,b,*args:flags>>tests.index(b)&1}
        m.call(22405,PART,ACT,stubs=hooks,allow=((PART+0x274,4),))
        expect = {40:4096,5:8192,6:64,30:2}.get(state,0)
        if flags&1:
            expect |= 0x8000 if flags&2 else 0x4000
        if flags&4:
            expect |= 0x20000 if flags&8 else 0x10000
        require(m.word(PART+0x274)==expect,"Paired actor and state predicates")


def construct(m):
    r = m.r
    for i,c in ((22420,17),(22465,23),(22472,24)):
        n = 712 if c==23 else 768
        table = {17:r["parent"],23:r["other"],24:r["child"]}[c]
        alloc = {17:22422,23:22467,24:22474}[c]
        for direct,sub,seq in product((False,True),range(7),range(4)):
            m.put(ARM+0x174,u32(6))
            m.put(CTX+0x380,f32(2.5))
            m.put(ARM+0x519,b"Z")
            m.put(MORE+0x26c,words(1,7,9,19))
            m.put(REQ,words(ACT,0x1278|sub<<16|seq<<24,0x011234)+bytes(16))
            if c==24:
                m.put(REQ,words(ACT,MORE)+f32(3,9,27,0)+bytes([sub,seq]))
            arg = (PART,REQ) if direct else (MAN,c,REQ)
            ret = m.call(i if direct else 12873,*arg,allow=m.reset(n),stubs=m.calls)
            require(ret==PART and m.word(PART)==table and m.word(PART+0x134)==ACT and
                    m.get(PART+0xfd,1)==bytes([0x12 if c==23 else sub]) and
                    m.get(PART+0x130,1)==bytes([sub if c==23 else 6]),"Distinct constructor paths")
            if not direct:
                require([x[0] for x in m.events_of(alloc)]==[n] and
                        m.events_of(12557)[0][:3]==(MAN,18,PART) and m.get(PART+254,1)==bytes([c])
                        and r[i] in m.trace,"Allocation and actual selector stored by factory")
            if c==17:
                require(m.word(PART+0x114)==0x1278 and m.get(PART+0xf4,1)==bytes([seq]) and
                        m.get(PART+0x286,2)==h16((0x1234*(1+2*seq))&65535) and
                        m.get(PART+0x26c,4)==f32(2.5) and m.get(PART+0x270,4)==b"Z\x024\x12" and
                        m.get(PART+0x28e,1)==bytes([1]) and m.get(PART+0x2e8,16)==f32(1,3,5,0),
                        "Parent request transfer")
            elif c==23:
                require(m.get(PART+0x138,2)==b"xx" and m.get(PART+0x274,3)==bytes([seq,0x34,0x12]) and
                        m.get(PART+0x2a0,4)==words(-1),"Different role for the same request bytes")
            else:
                off = -300 if sub in (1,2) and not seq&1 else 0
                require(m.get(PART+0x2f9,2)==bytes([seq&1,seq>>1]) and
                        m.get(PART+0x26c,16)==words(1,7,9,19) and m.get(PART+0x120,16)==f32(3,9,27,0) and
                        m.get(PART+0x100,16)==f32(3,9+off,27,0),"Child copy and optional height change")
    for x in (1,4,7):
        m.put(PART+0x26c,words(3,x,x+1,-5))
        m.call(22411,PART,REQ,allow=((REQ,16),))
        require(m.get(REQ,16)==words(3,x,x+1,-5),"Four-word inheritance")
    require(m.summary.pop(12873)==84,"Factory controls kept separate from the three constructors")

def transfer(m):
    r = m.r
    for i in range(5):
        captured = []
        def receive(cpu,a,b,c,d):
            captured.append((a,b,c,d,cpu.stack(),cpu.stack(1),cpu.stack(2)))
            return MARK
        m.call(17052,PART,TBL,TBL+512,i+1,stack=(11,13),stubs={r[17038]:receive})
        require(captured==[(PART,PART+360,TBL,TBL+512,i+1,11,13)],"Embedded destination and arguments")
    for base in (0,100,0x3456):
        m.call(19402,ACT,stubs={r[4352]:const(base),r[19542]:const(MARK)})
        require(m.events_of(4352)==[(LINK,ACT,18,0)] and m.events_of(19542)[0][:2]==(ACT,base),
                "Two-step event input")
    for mode,parent,extra,buff in product((0,29),(0,1),(0,5,11),(-2,0,4,236)):
        m.reset()
        m.put(PART+0x134,u32(ACT))
        m.put(PART+0x26c,f32(2))
        byte(m,PART+0x1a2,mode)
        byte(m,PART+0x270,parent)
        m.put(PART+0x1a0,h16(buff&65535))
        m.bind(m.word(r[22410]+0x440),bf(1))
        hooks = {**m.stubs_for(19718,4293,24315)}
        def fill(cpu,owner,p,q,t):
            require((owner,t)==(ACT,1),"Owner contribution")
            cpu.uc.mem_write(p,bytes(8))
            cpu.uc.mem_write(q,bytes(4))
            return 0
        hooks[r[19547]] = fill
        byte(m,PART+0x274,extra)
        m.call(22410,PART,stubs=hooks,allow=((PART+0x1a0,32),))
        factor = (1.5 if parent else 1)*(1.1 if extra&8 else 1)
        expected = buff if mode or buff<=0 else min(255,max(1,int(buff*2*factor)))
        require(m.get(PART+0x1a0,2)==h16(expected&65535) and len(m.events_of(19547))==int(not mode),
                "Early subtype exclusion and bounded positive field")
    for i,sub,option,state in product((22468,22469),range(8),(0,1),(0,0x100000,0x200000,0x400000)):
        permit = m.reset()
        m.put(ARM+0x1f8,u32(state))
        m.put(PART+0x134,u32(ACT))
        byte(m,PART+0xfd,sub)
        byte(m,PART+0x2f9,option)
        m.put(PART+0x1e8,u32(3))
        m.put(PART+0x110,words(12,14,16))
        t = m.word(r[22468]+0xb4)
        m.bind(t+20+sub*4,MARK)
        m.call(i,PART,stubs=m.collide,allow=permit)
        require(m.events_of(17052)[0]==(PART,t+48,t,sub) and m.word(PART+0x198)==0x20001 and
                m.word(PART+0x1ac)==int(bool(state&0x300000)) and
                m.word(PART+0x1e8)==(MARK if 2<=sub<=6 and option else 3) and
                m.get(PART+0x1f0,4)==h16(0x9234)+h16(0x1234),"Collision postprocessing")
        if i==22469:
            require(m.get(PART+0xf1,1)==bytes([1]) and not any(m.get(PART+0x110,12)),"Child start")
    m.put(ARM+0x1f8,u32(0))

def parent(m):
    r = m.r
    m.globals(site=LINK)
    kind = m.word(r[22406]+0x554)
    for stage,mode,flags in product(range(4),(0,17,71,73),(0,0x200000)):
        m.reset()
        m.put(ARM+0x1f8,u32(flags))
        m.put(PART+0x134,u32(ACT))
        m.put(PART+0x26c,f32(2))
        byte(m,PART+0xfd,2)
        m.bind(kind+64,0xffff0003)
        m.put(MORE,words(VT)+bytes(3400))
        m.put(VT+88,u32(r[4258]))
        hooks = {**m.collide,**m.stubs_for(21153,12557,19440,19441,4258),
                 r[19259]:const(MORE if stage else 0),r[19256]:const(MORE if stage>=2 else 0),
                 r[21471]:const(LINK if stage==3 else 0),r[19093]:const(mode)}
        m.call(22406,PART,allow=((PART,768),(MORE,3404)),stubs=hooks)
        require(m.get(PART+0xf1,1)==bytes([2 if stage<2 else 3 if stage==2 else 1]) and
                m.word(PART+0x160)==(MORE if stage>=2 else 0) and
                len(m.events_of(17052))==len(m.events_of(12557))==int(stage==3),"Resource gates")
        if stage==3:
            require(m.word(MORE+0x108)==(16 if mode else 9) and m.get(MORE+0xd2c,1)==bytes([1]) and
                    m.word(PART+0x198)==0x20001 and m.word(PART+0x1ac)==int(bool(flags)) and
                    m.get(PART+0x1f0,4)==h16(0x9234)+h16(0x1234),"Parent class and seed")
    m.put(ARM+0x1f8,u32(0))


def timers(m):
    r = m.r
    for flag in range(8):
        byte(m,PART+0x131,flag)
        require(m.call(17045,PART)==(0x1000040 if flag&2 else 64),"Contact option")
    for step,v in product((0.,.5,2.,8.),(-1.,0.,.5,1.,2.,20.)):
        m.put(PART+20,f32(step))
        m.put(REQ,f32(v))
        m.call(17036,PART,REQ,allow=((REQ,4),))
        require(m.get(REQ,4)==f32(step+v),"Increasing clock")
        m.put(REQ,f32(v))
        result = m.call(17044,PART,REQ,allow=((REQ,4),))
        require(m.get(REQ,4)==f32(max(0,v-step)) and result==int(v<=step),"Decreasing clock")
    for tag,high,left,age,bias in product((0,255),(1,3),(0,1,2),(0,3,4),(0,1)):
        allow = m.reset()
        m.put(PART+20,f32(1))
        m.put(PART+0x13c,f32(age))
        byte(m,PART+0x16e,tag)
        byte(m,PART+0x2fa,bias)
        m.put(PART+0x2a0,f32(left))
        table = m.word(r[22470]+0xdc)
        m.bind(table,4)
        m.bind(table+4,high)
        m.call(22470,PART,allow=allow,stubs=m.stubs_for(22468))
        repeat = tag==0 and high>1
        used = 8 if repeat else left
        require(m.get(PART+0x13c,4)==f32(age+1) and m.get(PART+0xf1,1)==bytes([2 if age>=4 else 0])
                and m.get(PART+0xf3,1)==bytes([int(repeat)]) and
                m.get(PART+0x2a0,4)==f32(used if age>=4 else max(0,used-1)) and
                len(m.events)==int(used==1 and age<4),"Age, upper limit, delay and collision refresh")

def effects(m):
    r = m.r
    tests = ((0x800000,5),(0x200,3),(6,1),(0x1040,2),(8,4))
    for bits in range(32):
        mask = sum(k for j,(k,_) in enumerate(tests) if bits>>j&1)
        require(m.call(21449,MAN,mask)==next((v for k,v in tests if k&mask),0),"Option priority")
    for tag,override,success in product((0,5,6,255),(0,256),(0,1)):
        m.put(REQ,bytes([123])*112)
        m.call(21504,REQ,allow=((REQ,96),))
        require(m.word(REQ)==m.word(r[21504]+0xa8) and m.get(REQ+4,1)==b"\xff" and
                m.get(REQ+12,12)==words(0,-1,-1) and m.get(REQ+40,48)==f32(*([0]*8+[1,1,1,0])) and
                m.get(REQ+88,2)==b"\x03\x00","Typed request defaults")
        m.put(LINK+0xc90,u32(5))
        byte(m,REQ+4,tag)
        m.put(REQ+12,words(override|4))
        ok = tag in (5,255) or bool(override)
        ret = m.call(21441,MAN,REQ,stubs={r[21409]:const(LINK*success),r[21484]:zero})
        require(ret==(LINK if ok and success else 0) and len(m.events_of(21409))==int(ok) and
                [q[:4] for q in m.events_of(21484)]==([(MAN,LINK,override|4,0)] if ok and success else []),
                "Mismatch, override, resolution and activation")
    for j,mask,extra in product(range(4),(0,2,8,64,512,0x800000),(0,1)):
        m.reset()
        m.put(PART+0x134,words(ACT))
        byte(m,PART+0x130,5)
        m.put(PART+0x100,f32(1,2,3))
        m.put(PART+0x2c0,words(mask))
        m.put(PART+0x2b0,words(extra))
        hooks = m.stubs_for(21441,4663,4666)
        m.call(22412,PART,j,stubs=hooks)
        require(len(m.events)==(2 if j<3 else 0),"Selected audiovisual branches")
        if j==3:
            continue
        p = m.events_of(21441)[0][1]
        term = next((v for k,v in tests if k&mask),0)
        require(m.get(p+6,4)==h16(1 if not j else 12)+h16((126,10,11)[j]) and m.word(p+12)==256
                and m.word(p+16)==(0xffffffff if not j else 3 if extra else 1) and m.word(p+24)==term
                and m.get(p+40,16)==f32(1,2,3,0),"Parent exit effect request")
        if j:
            require(m.events_of(4663)==[(SND,5,59 if term in (1,2,5) else 58,ACT)],"Effect group sound")
        else:
            require(m.events_of(4666)==[(SND,211,PART+256,5)],"First exit sound")

def following(m):
    r = m.r
    for i,flags,sub in product((12900,22471),range(4),range(7)):
        m.reset()
        m.put(PART+0x134,u32(ACT))
        m.put(PART+256,f32(1,2,3))
        byte(m,PART+0xfd,sub)
        m.put(PART+0x2f9,bytes([flags&1,flags>>1]))
        if i==12900:
            m.call(i,MAN,ACT,PART,sub+256,stack=(PART+256,flags+256),stubs=m.stubs_for(12873))
            expected = sub
        else:
            m.call(i,PART,allow=((PART,768),),stubs=m.stubs_for(12873))
            require(m.get(PART+0xf1,1)==bytes([3]),"Child exit state")
            expected = (sub+1) if sub in (2,3,4) or sub==5 and not flags&2 else None
        require(len(m.events)==int(expected is not None),"Continuation gate")
        if expected is not None:
            a,b,p,_ = m.events_of(12873)[0]
            require((a,b)==(MAN,24) and m.get(p,26)==words(ACT,PART)+f32(1,2,3,0)+bytes([expected,flags]),
                    "Type 24 child request")
    for gate,seen,down,source,flags in product((0,1,2),(0,1),(-1,0,2),range(4),range(4)):
        permit = m.reset()
        m.put(PART+0x134,u32(ACT))
        m.put(PART+256,f32(1,2,3))
        byte(m,PART+0xfd,16 if flags&2 else 15)
        m.put(PART+0x2c0,words(8 if flags&1 else 0))
        m.put(PART+0x28d,bytes([seen,gate]))
        m.put(PART+0x144,f32(down))
        hooks = {**m.stubs_for(22413,22412,12873),r[22854]:const(source)}
        m.call(22419,PART,stubs=hooks,allow=permit)
        ready = gate==1 and not seen
        want = ready and down<0 and source<3
        require(len(m.events_of(22413))==int(ready and down>=0) and len(m.events_of(12873))==
                len(m.events_of(22412))==int(want) and m.get(PART+0xf1,1)==bytes([3]),"Exit split")
        if want:
            a,b,p,_ = m.events_of(12873)[0]
            require((a,b)==(MAN,24) and m.get(p+24,2)==bytes([source,flags]) and
                    m.events_of(22412)[0][:2]==(PART,source),"Follow-up after type 17")
    for tag in (0,1,3,255):
        m.put(PART,bytes([tag])*512)
        m.call(17054,PART,allow=((PART+0xf1,1),(PART+0xfc,1),(PART+0x16d,2)))
        require(m.get(PART+0xf1,1)==bytes([3]) and m.get(PART+0xfc,1)==bytes(1) and
                m.get(PART+0x16d,2)==b"\x00\xff","Retirement flags")

def chain(m):
    r = m.r
    for tag,level,bit,refuse in product(range(4),(1,2),(0,1),(0,1)):
        allow = m.reset()
        byte(m,ARM+0x174,level)
        m.put(CTX+0x1c0,words(11,0,0,1|1<<24,0,0,0))
        m.bind(m.word(r[4262]+0xbc)+8,tag)
        m.bind(m.word(r[4294]+0xec)+5,0x08070605)
        hooks = {**m.calls,r[4258]:const(1),r[22422]:const(0 if refuse else PART)}
        ret = m.call(12894,MAN,ACT,1,7,stubs=hooks,allow=allow)
        require(ret==(0 if refuse else PART) and len(m.events_of(12557))==1-refuse and
                r[12940] in m.trace and r[12873] in m.trace and r[22465] not in m.trace and
                (r[22420] in m.trace)==(not refuse),"Selected allocation or refusal")
        if refuse:
            require(not m.writes,"No constructor writes on failure")
            continue
        require(m.word(PART)==r["parent"] and m.get(PART+253,2)==bytes([15 if level==2 else 16,17])
                and m.get(PART+626,2)==h16(tag),"Actual parent type and item selection")
        m.put(PART+0x144,f32(-1))
        m.put(PART+0x2c0,words(8*bit))
        m.put(PART+256,f32(11,23,35,0))
        m.put(MORE,bytes(768))
        hooks.update({r[22474]:const(MORE),**m.stubs_for(21441,4663,4666)})
        m.call(22419,PART,stubs=hooks,allow=allow+((MORE,768),))
        require(len(m.events_of(12557))==int(tag<3) and (r[22472] in m.trace)==(tag<3)
                and r[22465] not in m.trace,"Actual type 24 route")
        if tag==3:
            continue
        require(m.word(MORE)==r["child"] and m.get(MORE+253,2)==bytes([tag,24]) and
                m.get(MORE+0x26c,16)==m.get(PART+0x26c,16) and m.get(MORE+0x2f9,2)==bytes([bit,level==1]),
                "Child identity and inherited state")
        m.call(22469,MORE,allow=((MORE,768),),stubs=m.collide)
        require(m.events_of(17052)[0][3]==tag and m.word(MORE+0x198)==0x20001,"Child collision")


def survey(images):
    return measure(images,lookup,STARTS,Child,(selector,requests,options,construct,transfer,parent,timers,
                                               effects,following,chain))
