"""Native assignment, armor and weapon refresh, model switches and material parameters.
Only synthetic fixtures are written. Model callbacks end at the CPU boundary.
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

MAN = ARENA+0x1000
PLAYER = ARENA+0x10000
BODY = ARENA+0x20000
BANK = ARENA+0x30000
BANK2 = ARENA+0x34000
OWNER = ARENA+0x40000
MODEL = ARENA+0x50000
ITEM = ARENA+0x51000
OUT = ITEM+0x80
VT = ITEM+0x100
ROW = ARENA+0x58000
ARRAY = ARENA+0x5a000
PART = ARENA+0x5b000
MAT = ARENA+0x60000
NODE = ARENA+0x70000
UV = ARENA+0x80000
OTHER = (11,12,16)
MASK = 0xffffffff
CHECK = (1512,4212,4213,4227,4239,4260,4264,4335,12413,12841,12852,16553,16576,19093,
         19216,19225,19240,19270,19278,19298,19316,19318,19322,19329,21789,24044)


def lookup(images):
    sizes = {4227:0x70,4260:0x9c,4264:0x20,4335:0x2c,12413:0x30,12841:0x44,
             12852:0x3c,16553:0x68,16576:0x40,19093:0x1c,19216:0xbc,19225:0x80,19240:0x48,
             19278:0xb4,19298:0x1fc,19316:0x13c,19318:0xe0,19322:0x48,19329:0x17c,21789:0x24,
             24044:0x74,4254:0x4c,4288:0x40,4332:0x124}
    found = recover(images,{**{i:(0,n) for i,n in sizes.items()},19270:(0x24,0x110)})
    for reg,r in found.items():
        im = images[reg]
        d = 0 if reg=="jpn" else 0x18
        targets(im,r,((4227,0x18,4239),(4260,0x18,4239),(4260,0x30,4265),(4264,8,4239),
                      (4254,0x14,4239),(4254,0x28,4265),(4288,0xc,4239),(4332,0x80,4288),
                      (4335,8,4258),(4258,0xf0,4288),(12413,0xc,24044),(12841,0x14,4264),
                      (12841,0x2c,4212),(4212,4,4239),(19216,0x80,1512),(19225,0x34,1512),
                      (19225,0x54,12413),(19240,0x20,1512),(19270,0xd0,16576),(19270,0x154,16576),
                      (19270,0x188,16576),(19270,0x1c8,19278),(19270,0x1d0,19329),(19270,0x1ec,12852),
                      (19270,0x2bc+d,4254),(19270,0x2e0+d,4227),(19270,0x368+d,19216),
                      (19270,0x380+d,4335),(19270,0x39c+d,19219),(19270,0x3c4+d,4332),
                      (19270,0x468+d,19216),(19270,0x4b4+d,19225),(19270,0x4d0+d,19216),
                      (19278,0xac,19216),(19316,0x44,4254),(19316,0x68,4227),(19316,0x100,4332),
                      (19316,0x118,19298),(19316,0x130,19216),(19318,0x18,4213),(19318,0x28,12841),
                      (19318,0x4c,4501),(19318,0x90,4260),(19322,0x14,12841),(19322,0x28,4501),
                      (19329,0x28,12852),(19329,0x3c,12852),(19329,0xe0,19093),(19329,0xf8,19093)))
        for a,b,c in ((16576,0x3c,16553),(4265,0x40,4288),(19270,0x4f4+d,19240),
                      (19329,0x178,19278),(19329,0x188,19278)):
            require(tail(im,r[a]+b)==r[c],"Model branch")
        for k in range(21):
            index = (0x70 if not k else 0x68 if k<=6 else 0x60)
            route = (0x13c if not k else 0x70+k*12 if k<=6 else 0xf8 if k in OTHER else 0xc4)
            require(load_word(im,r[4239]+12+4*k)==r[4239]+index and
                    load_word(im,r[21789]+0x28+4*k)==r[21789]+route,"Category tables")
        for k in range(5):
            require(load_word(im,r[19270]+d+0x258+k*4)==r[19270]+d+0x26c+k*8,"Active slot")
        r["active"] = load_word(im,r[19329]+0x18c)
        r["other"] = load_word(im,r[19329]+0x19c)
        r["items"] = load_word(im,r[19318]+0xe0)
        r["models"] = load_word(im,r[4288]+0x40)
        require(r["active"]==load_word(im,r[19270]+0x504+d)==load_word(im,r[19318]+0xe4)==
                load_word(im,r[19322]+0x48) and
                r["items"]==load_word(im,r[19270]+0x508+d)==load_word(im,r[12841]+0x44)==
                load_word(im,r[19316]+0x13c),"Manager identity")
    return found

class Wardrobe(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.west = region!="jpn"
        page = (r["active"]+0xa68)&~4095
        require(page>=0x100000+len(image) and page+4096<ARENA,"Unexpected manager page")
        self.uc.mem_map(page,4096,self.lib.UC_PROT_READ)
        self.bind(r["active"]+0xa68,BANK)
        self.bind(r["other"],BANK2)
        self.bind(r["items"],MAN)
        for k in range(1,7):
            self.bind(r["models"]+4*k,ROW)
        self.put(PLAYER+0xe30,u32(BODY))
        self.put(MAN+0xa68,u32(BANK))
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        require(all(any(p<=addr<=p+n-width for p,n in allow) for addr,width in self.writes),
                f"Unplanned equipment write in {i}")
        return result


def record(kind,ident=2,swatch=0xb5a1,mode=0,flag=0):
    return struct.pack("<BBHH10sHH8s",kind,0xbb,ident,swatch,bytes(range(10)),flag,mode,b"boundary")


def assignment(m):
    out = OWNER+0x104
    box = OWNER+0x173e
    for old,kind,index in product(range(21),(*range(22),255),(0,17,259)):
        m.put(box+28*5,[old])
        m.put(box+28*index,[kind])
        before = [5,3,4,7,11,13,19]
        m.put(out,struct.pack("<7H",*before))
        m.put(OUT,[0xfb])
        good = 1<=kind<=20
        tag = 0
        if good:
            before[kind if kind<=6 else 0] = index
            if kind>6 and (old in OTHER)!=(kind in OTHER):
                tag = 2 if kind in OTHER else 1
        ret = m.call(21789,MAN,OWNER,index,OUT,allow=((out,14),(OUT,1)))
        require(ret==good and m.get(OUT,1)==bytes([tag]) and
                m.get(out,14)==struct.pack("<7H",*before),"Assignment or handoff")
    caps = (0,972,956,956,964,987,18,246,247,247,216,185,157,227,198,221,206,229,185,160,125)
    for k in range(256):
        armor = 1<=k<=6
        bucket = 0 if armor else 1 if 7<=k<=20 else 255
        bound = caps[k] if k<len(caps) else 0
        require(m.call(4239,MAN,k)==bucket and m.call(4212,MAN,k)==armor and
                m.call(4213,MAN,k)==(k-1)&255 and m.call(4264,MAN,k)==bound,"Category")
        for ident in sorted({0,1,max(0,bound-1),bound,bound+1,65535}):
            m.put(ITEM,record(k,ident))
            m.call(12841,MAN,ITEM,allow=((ITEM+2,2),))
            expect = ident if ident<bound else int(not armor)
            require(m.get(ITEM,28)==record(k,expect),"Record ID normalization")


def pending(m):
    for k,sex,skin,available in product(range(1,8),(0,1,2),(*range(7),255),(False,True)):
        m.put(ITEM,record(k))
        m.put(ROW+80,h16(83 if available else 0)+h16(91 if available else 0))
        expect = (65535 if k>6 else (91 if sex else 83) if available else
                  (60,61,62,63,70,71)[skin if skin<6 else 0] if k in (1,2,4) else 0)
        require(m.call(4260,MAN,ITEM,sex,skin)==expect,"Model variant")
    for k,sex,same,bad in product(range(1,7),range(4),(0,1),(0,1)):
        i = k-1
        m.put(BODY+0x34,[sex,2])
        m.put(ITEM,record(k,65535 if bad else 2))
        m.put(ROW,h16(110)+h16(111))
        m.put(ROW+80,h16(115)+h16(116))
        model = (110 if bad else 115)+(sex&1)
        m.put(BODY+0x118,bytes([0x92])*196)
        m.put(BODY+0x1f8+4*i,u32(model if same else 0xa555))
        m.put(BODY+0x214,b"\xdd"*28+h16(0x8080)+h16(0xabff if same else 0x8000))
        allowed = [(BODY+0x118+28*i,28),(BODY+0x230,2),(ITEM+2,2)]
        dirty = 0xabff if same else 0x8000
        after = 0xdddddddd
        if k!=6:
            allowed.append((BODY+0x232,2))
            if same:
                dirty &= ~(1<<i)
            else:
                after = model
                dirty |= 1<<i
                allowed.append((BODY+0x214+4*i,4))
        m.call(19318,PLAYER,ITEM,allow=allowed)
        require(m.get(BODY+0x118+28*i,28)==m.get(ITEM,28)==record(k,0 if bad else 2) and
                m.word(BODY+0x214+4*i)==after and m.word(BODY+0x230)==dirty<<16|0x8080|1<<i and
                (m.r[4260] in m.trace)==(k!=6),"Armor pending")
    for k,opt,bad in product(range(7,21),(0,1,2,255),(0,1)):
        m.put(ITEM,record(k,65535 if bad else 2))
        m.put(BODY+0x234,u32(0xabcdffff))
        m.call(19322,PLAYER,ITEM,opt,allow=((BODY+0x1dc,28),(BODY+0x234,2),(ITEM+2,2)))
        require(m.get(BODY+0x1dc,28)==m.get(ITEM,28)==record(k,1 if bad else 2) and
                m.word(BODY+0x234)==0xabcd0000+(1 if opt else 2),"Weapon pending")

def rgba(word):
    return bytes((((word>>11)*2106)>>8,(((word>>5)&63)*1040)>>8,((word&31)*2106)>>8,255))


def prime(m,model,channels):
    m.put(model+0xf4,u32(ARRAY)+u32(len(channels)))
    m.put(VT+0x20,u32(m.r[4213]))
    for i,channel in enumerate(channels):
        mat = MAT+i*0x180
        m.put(ARRAY+i*4,u32(mat))
        m.put(mat,u32(VT))
        m.put(mat+0x18,u32(0xc0000000|(channel<<22)))
        m.put(mat+0xf0,u32(0x14+(i%4)))


def colors(m):
    for k,mode in product((*range(22),255),range(8)):
        m.put(ITEM,record(k,mode=mode<<13))
        m.put(OUT,h16(0xeeee))
        want = 1 if mode&2 else 2 if mode&1 else 3 if mode&4 else 0
        ok = 1<=k<=5
        require(m.call(4227,MAN,ITEM,OUT,allow=((OUT,2),))==(want if ok else 0) and
                m.get(OUT,2)==h16(0xb5a1 if ok else 0),"Swatch and priority")
    for k,flags,state in product(range(1,7),(0,1,2,3,0xffff),(0,0x20,0x40,0x80,0xc0)):
        m.put(ITEM,record(k,flag=flags))
        m.put(ROW+80+6,[state])
        require(m.call(4335,MAN,ITEM)==bool(k<6 and state&0xc0 and flags&2),"Relic option")
    anchors = []
    for phase in range(8):
        m.put(BODY+0x54,struct.pack("<f",phase*16))
        m.call(19298,OUT,PLAYER,allow=((OUT,4),))
        anchors.append(m.get(OUT,4))
    require(len(set(anchors))==8,"Palette diversity")
    for tick in range(256):
        m.put(BODY+0x54,struct.pack("<f",tick+0.75))
        m.call(19298,OUT,PLAYER,allow=((OUT,4),))
        i,t = (tick>>4)&7,tick&15
        expected = bytes(a*(16-t)//16+b*t//16 for a,b in zip(anchors[i][:3],anchors[(i+1)%8]))+b"\xff"
        require(m.get(OUT,4)==expected,"Palette interpolation or wrap")
    prime(m,MODEL,[3,2,3,4,1,255,0])
    for i in range(7):
        require(m.call(1512,MODEL,i)==MAT+0x180*i,"Material index")
    seen = []

    def receive(cpu,mat,p,*_):
        seen.append((mat,struct.unpack("<4f",cpu.get(p,16))))

    def check(actual,indices):
        require([x for x,y in seen]==[MAT+0x180*i for i in indices] and
                all(abs(f-b/255)<1e-7 for _,values in seen for f,b in zip(values,actual)),"Material parameters")

    stop = {m.r[4213]:receive}
    for channel in (0,1,2,3,4,7,255,256):
        m.put(OUT,[5,80,253,18])
        seen.clear()
        m.call(19216,MODEL,OUT,channel,stubs=stop)
        check([5,80,253,18],[i for i,c in enumerate((3,2,3,4,1,255,0)) if c==channel])
    m.put(BODY+0x40,u32(0x110905e3))
    m.put(BODY+0x54,struct.pack("<f",32))
    m.put(ROW+80+0x13,[2])
    color = m.get(m.word(m.r[4332]+0x128)+6,3)+b"\xff"
    for state,sex,ident,mode,word in product(range(8),(0,1),(0,2),range(8),(0,0xffff,0xabc7,0x6e81)):
        m.put(MODEL+4,u32(0xa08|state))
        m.put(BODY+0x34,[sex])
        m.put(ROW+80,h16(55)+h16(0))
        m.put(ITEM,record(1,ident,word,mode<<13))
        seen.clear()
        m.call(19316,PLAYER,ITEM,MODEL,stubs=stop)
        result = (u32(0x110905e3) if not ident or sex else rgba(word) if mode&3 else
                  anchors[2] if mode&4 else color)
        check(result,[0,2] if state in (1,2) else [])
        require((m.r[19298] in m.trace)==bool(state in (1,2) and ident and not sex and mode==4),
                "Rainbow route")
    for count in (0,1,7):
        m.put(MODEL+0xf8,u32(count))
        m.call(19240,MODEL,allow=[(MAT+0x180*i+0xf0,4) for i in range(count)])
        require(all(m.word(MAT+0x180*i+0xf0)==0x14+(1 if i<count else i%4)
                    for i in range(7)),"Material mode")


def transforms(m):
    prime(m,MODEL,[0,2,0,3])
    for count,tag,first in product((0,1,2,3),(0x109,0x10a),(1,2)):
        m.put(MAT+0x18,u32(0xc0800000|count))
        m.put(MAT+0x30,u32(NODE))
        for i,(kind,key) in enumerate(((first,0x109),(1,0x10a),(1,0x109))):
            m.put(NODE+12*i,u32((key<<20)|kind)+u32((UV+i*64)|13))
        result = next((UV+64*i for i in range(count) if (1,tag)==
                       ((first,0x109),(1,0x10a),(1,0x109))[i]),0)
        require(m.call(24044,MAT,0xa2310000|tag)==result,"Tagged row lookup")
    for exists in (0,1):
        m.put(MAT+0x18,u32(exists))
        m.put(NODE,u32(0x10900001)+u32(UV+3))
        m.put(OUT,struct.pack("<ff",0.5,-0.25))
        m.put(UV,bytes(32))
        m.call(12413,MAT,OUT,allow=((UV+12,4),(UV+28,4)) if exists else ())
        require(m.get(UV+12,4)+m.get(UV+28,4)==(m.get(OUT,8) if exists else bytes(8)),
                "Material offsets")
    for channel,exists in product((0,1,2),(0,1)):
        m.put(MAT+0x18,u32(exists))
        m.put(UV,bytes(32))
        m.uc.reg_write(m.a.UC_ARM_REG_S0,0x3f400000)
        m.uc.reg_write(m.a.UC_ARM_REG_S1,0xbf000000)
        result = m.call(19225,MODEL,channel,allow=((UV+12,4),(UV+28,4)) if exists and not channel else ())
        require(result==(channel in (0,2)) and (m.r[12413] in m.trace)==bool(result) and
                m.get(UV+12,4)+m.get(UV+28,4)==(struct.pack("<ff",0.75,-0.5)
                if exists and channel==0 else bytes(8)),"Channel hit versus parameter write")

def attachments(m):
    for i in range(3):
        p = PART+i*168
        m.put(p+0x94,u32((i-1 if i else 255)<<8)+u32(4))
        m.put(p+0xa0,u32(MODEL))
    m.put(MODEL+0x224,u32(PART))
    ptr = PART+2*168
    flags = [(PART+i*168+0x98,4) for i in range(3)]
    for ok in (False,True):
        m.call(16553,MODEL if ok else MAN,ptr,allow=flags if ok else ())
        require(all(m.word(p)==(0x10004 if ok else 4) for p,_ in flags),"Owner and parent chain")
    for owner,state in product((0,MODEL),range(8)):
        for p,_ in flags:
            m.put(p,u32(4))
        m.put(ptr+0xa0,u32(owner))
        m.put(MODEL+4,u32(0x8000|state))
        m.put(MODEL+0x238,u32(1))
        ready = owner and state in (1,2)
        m.call(16576,ptr,ITEM,allow=[(ptr+0x88,4)]+(flags+[(MODEL+0x238,4)] if ready else []))
        require(m.word(ptr+0x88)==ITEM and m.word(MODEL+0x238)==(0x1000001 if ready else 1) and
                all(m.word(p)==(0x10004 if ready else 4) for p,_ in flags),"Attachment and refresh")
    for who,i in product((0,1,3),range(7)):
        m.put(BODY+0x33,[who])
        m.put(BANK+0x128+440*who+i*4,u32(0xb000+100*who+i))
        m.put(BANK2+0x230+672*who+i*4,u32(0xd000+100*who+i))
        require(m.call(12852,MAN,PLAYER,i)==0xb000+100*who+i and
                m.call(19093,BANK2,who,i)==0xd000+100*who+i,"Model bank stride")
    require(m.call(12852,MAN,0,2)==MASK and m.call(12852,OWNER,PLAYER,2)==MASK,"Missing owner or bank")
    target = BODY+0x4dc8
    field = target+0x120
    m.put(target+0xf8,u32(0))
    for pick,hide in product(range(16),range(3)):
        m.put(BODY+0x3a,[pick])
        m.put(field,u32(0xaaa55555))
        m.call(19278,PLAYER,hide,allow=((field,4),))
        keep = 1<<(7+pick) if 1<=pick<=12 and hide!=1 else 0
        require(m.word(field)==(0xaaa55555&~0xfff00)|keep and
                (m.r[19216] in m.trace)==bool(pick),"Single detail bit and optional channel")
    face = BODY+0x3fa0
    for src,sex,a,b in product((0,1),(0,1),(0,1,2,10,MASK),(0,1,6,20,MASK)):
        m.put(BODY+0x30,[src,0,0,1,sex])
        m.put(BODY+0x3a,[8])
        m.put(BANK+0x128+440+16,u32(a)+u32(b))
        m.put(BANK2+0x230+672+16,u32(a)+u32(b))
        m.put(face+0x108,u32(0xabc00))
        m.put(target+0x108,u32(0xee80))
        m.put(field,u32(0))
        x = (0x007f03ff if not a else m.word(m.word(m.r[19329]+0x190+sex*4)+4*a)) if MASK not in (a,b) else 0xffff7fff
        if x&0x8000:
            x = m.word(m.word(m.r[19329]+0x198)+112*((x&32767)-1)+4*b)
        m.call(19329,PLAYER,allow=((face+0x108,4),(target+0x108,4),(field,4)))
        require(m.word(face+0x108)==0xabc00|(x&1023) and
                m.word(target+0x108)==0xee80|((x>>16)&127) and
                m.word(field)==(1<<15 if x&0x200000 else 0) and
                m.r[12852 if src else 19093] in m.trace,"Slot visibility masks")

def models(m):
    m.put(VT+0x58,u32(m.r[4213]))
    m.put(VT+0x48,u32(m.r[4212]))
    m.put(BODY+0x39,[0x17,0])
    m.put(BANK+0x128+16,u32(0)+u32(0))
    m.put(PLAYER+0xd84,u32(0x180))
    m.put(ROW+80,h16(23)+h16(24))
    m.put(ROW+80+6,[0])
    m.put(PLAYER+0x228,u32(ITEM+32))
    m.put(ITEM+32,[255])
    seen = []

    def dispatch(cpu,obj,p,channel,_):
        seen.append((obj,channel,cpu.get(p,4)))

    stubs = {m.r[x]:(lambda *_:0) for x in (4213,4212)}
    stubs[m.r[19216]] = dispatch
    m.put(BODY+0x4dc8+0xf8,u32(0))
    direct = [(BODY+0x3c,4),(BODY+0x44,8)]
    for i in (7,8,255,MASK):
        m.call(19270,PLAYER,i,ITEM,0)
    for i,kind,sex,flag in product(range(7),(1,2,3,4),(0,1),(0,1)):
        for key in ((0x235,0x236,0x237,0x238,0x245,0x246,0x247) if i==1 else (3,)):
            obj = BODY+0x700+0xe28*(i-1) if i else PLAYER
            m.put(obj,u32(VT))
            m.put(obj+0x220,u32(0))
            m.put(obj+0x108,u32(0xa4))
            m.put(obj+0xf8,u32(0))
            m.put(BODY+0x30,[kind,0,0,0,sex])
            m.put(BANK+0x128+4,u32(key))
            if i<5:
                m.put(BODY+0x70+28*i,record(i+1,mode=0x8000))
            for p,n in direct:
                m.put(p,bytes(n))
            allowed = direct+[(obj+0x15c,4)]
            if i:
                allowed.extend(((obj+0xd40,4),(obj+0xc4b,1),(obj+0xd64,4)))
            else:
                allowed.append((BODY+0x93d4,1))
            if i<5:
                allowed.append((obj+0xd84,4))
            if i in (4,5,6):
                allowed.extend(((BODY+0x40a8,4),(BODY+0x4ed0,4),(BODY+0x4ee8,4)))
            swap = (i==1 and (key==0x238 or (key==0x236 and not sex) or
                              (m.west and key==0x246 and sex==1)))
            if swap:
                allowed.append((obj+0x108,4))
            seen.clear()
            m.call(19270,PLAYER,i,ITEM,flag,stubs=stubs,allow=allowed)
            require(m.events[0][:3]==(m.r[4213],obj,ITEM) and len(m.events)==(3 if i in (0,6) else 4) and
                    m.word(obj+0x15c)==(2,2,1,0,4,4,4)[i] and m.word(obj+0x108)==(
                        0xa2 if swap else 0x3ff if i==5 else 0xff if i==6 else 0xa4)
                    and (m.r[19240] in m.trace)==(kind in (2,4)) and
                    (m.r[19225] in m.trace)==(i==6) and m.r[19298] not in m.trace,"Slot setup")
            require(seen==[(obj,3 if i<5 else 1 if i==5 else 2,
                            rgba(0xb5a1) if i<5 else u32(0xff0e1e39) if i==5 else u32(MASK))]+(
                            [] if i>=6 else [(obj,2,u32(MASK))]),"Slot parameters")
            if i:
                require(m.events[1][:4]==(m.r[4212],obj,PLAYER,MASK) and m.word(obj+0xd40)==PLAYER and
                        m.get(obj+0xc4b,1)==bytes([1-flag]) and m.word(obj+0xd64)==8+4*flag,
                        "Additional model")
            if i<5:
                require(m.word(obj+0xd84)==0x180 and m.r[4227] in m.trace,"Active dye")
            require(m.word(BODY+0x3c)==0xff0e1e39 and m.word(BODY+0x44)==m.word(BODY+0x48)==MASK,
                    "Model color defaults")


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Wardrobe(images[reg],reg,r)
        for test in (assignment,pending,colors,transforms,attachments,models):
            test(m)
        require(set(m.summary)==set(CHECK) and min(m.summary.values())>=2,"Apparel coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Apparel case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in CHECK}
