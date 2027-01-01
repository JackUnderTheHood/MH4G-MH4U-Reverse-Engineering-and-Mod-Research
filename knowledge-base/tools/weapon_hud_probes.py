"""Wystone and weapon panels through the numeric control. No screen or GPU is assumed."""
from itertools import product
import struct
from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (4535,18891,19425,19644,19720,20094,20135,20177,20194,20307,21073,21080,24511,24515,25567)
ACT = ARENA+0x10000
BODY = ARENA+0x20000
WORK = ARENA+0x30000
CAM = ARENA+0x40000
VIEW = ARENA+0x50000
ITEMS = ARENA+0x60000
NODES = ARENA+0x70000
HANDS = ARENA+0x80000
TABLE = ARENA+0x90000
FLAGS = ARENA+0xa0000
TRIGGER = ARENA+0xb0000
PANEL = ARENA+0xc0000
TICK = ARENA+0xd0000


def lookup(images):
    rows = recover(images,{20111:(0xb0,0x700),20177:(0,0x338),20307:(0,0x1dc),20094:(0,0x3b8)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(20111,0x1d0,20177),(20111,0x2dc,24314),
                      (20177,0x40c,20207),(20177,0x418,24314),(20177,0x434,24515),(20177,0x444,20129),
                      (20177,0x450,24511),(20177,0x468,20135),(20177,0x478,18921),(20177,0x4c0,19644),
                      (20177,0x4d4,19720),(20177,0x51c,20094),(20177,0x1280,20094),(20177,0x300,18947),
                      (24511,8,24515),(20135,24,18921),(19720,12,19448),(19720,76,19425),(19720,112,4535)])
        targets(im,r,[(20094,o,i) for o,i in ((36,24314),(0x98,24703),(0x238,20194),(0x258,20194),
                (0x2ec,20194),(0x374,24314),(0x3e8,20205),(0x458,19265),(0x480,19426),(0x4f4,20307),
                (0x508,19618),(0x5a8,20205),(0x5b4,20307),(0x5e8,20212),(0x628,20211),
                (0x814,20260),(0x87c,20326))])
        targets(im,r,[(20307,o,i) for o,i in ((72,19644),(88,19720),(108,18921),(124,18921),(140,18936),
                (0x120,20207),(0x134,18957),(0x15c,25567),(0x178,21080),(0x198,18891),(0x1b4,18912),
                (0x1d0,18947))])
        targets(im,r,[(20194,52,18921),(20194,68,18936),(20194,160,18947),(21080,52,21073),
                      (21080,116,21073)])
        for k,n in dict(hud=0x338,widgets=0x358,layout=0x708,camera=0x710).items():
            r[k] = val(20177,n)
        r.update(window=val(20135,104),profile=val(20307,0x294),types=val(19720,160),cells=val(20194,0x23c),
                 tick=val(20094,0x3c8),status=val(20094,0x3bc))
        require(val(20111,0x7c8)==r["hud"]==val(20307,0x278)==val(20135,108)==val(20094,0x3e0)
                and val(20307,0x264)==r["widgets"]==val(20194,0x238)==val(20094,0x890)
                and r["layout"]==val(20307,0x26c),"Shared panel and placement inputs")
    return rows


def byte(m,p,x):
    m.put(p,bytes([x&255]))


def word(m,p,x):
    m.put(p,u32(x&0xffffffff))


def mask(m,p,v):
    m.put(p,h16(v&65535))


def handle(i):
    return HANDS+32*i


def node(i):
    return NODES+128*i


def style_bit(m,v):
    def mask_value(cpu,a,b,c,d):
        require(a==ACT and b==1,"Inventory mask request")
        cpu.uc.reg_write(cpu.regs[1],v>>32)
        return v&0xffffffff
    m.queue[m.r[19448]] = mask_value


class Weapon(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.hud = r["hud"]
        self.base = r["widgets"]
        self.globals(camera=CAM,profile=VIEW,tick=TICK)
        page = self.hud&~4095
        require(page>=self.end,"Separate HUD data")
        if page<self.after:
            self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        for p,n in ((self.hud,0x800),(r["window"],0x900),(r["layout"],16)):
            if p+n>self.after:
                self.data(max(self.after,p),p+n-max(self.after,p))
        self.bind(self.hud,ACT)
        word(self,ACT+0xe30,BODY)
        word(self,ACT+0xa29c,WORK)
        self.bind(self.base+0x58,ITEMS)
        self.bind(self.base+16,ITEMS+4)
        for j in range(5):
            self.bind(r["window"]+4*j,ITEMS+16+j*4)
        self.pair(r["window"]+20,8)
        self.pair(self.base+108,9)
        self.bind(self.base+68,PANEL)
        self.bind(self.base+72,0)
        self.bind(self.base+84,0)
        for i,off in enumerate((0x244,0x6dc,0x6ec,0x6fc)):
            for j in range(2):
                self.pair(self.base+off+8*j,2*i+j)
        self.queue = self.stubs_for(18921,18936,18947,20207,20129)
        self.reset()

    def pair(self,p,i):
        self.bind(p,ITEMS+64+4*i)
        self.bind(p+4,handle(i))
        word(self,handle(i)+8,node(i))

    def reset(self):
        self.put(CAM,bytes(0x1800))
        self.put(WORK,bytes(0xb00))
        self.put(BODY,bytes(0x900))
        self.put(PANEL,bytes(0x100))
        word(self,PANEL+20,HANDS+0xe00)
        self.put(NODES,bytes(0x8000))
        byte(self,BODY+49,4)
        byte(self,BODY+0x371,4)
        mask(self,BODY+0x372,27)
        mask(self,BODY+0x236,87)
        style_bit(self,1)
        self.bind(self.hud+168,0)
        self.bind(self.r["status"]+0x2dc,0)

    def readout(self):
        def cells(cpu,a,b,c,d):
            self.rows.append((a,b,c,b"".join(cpu.bits(k) for k in range(3))))
        def place(cpu,a,b,c,d):
            self.placed.append((a,b,c,cpu.bits()+cpu.bits(1)))
        self.rows = []
        self.placed = []
        return {**self.queue,self.r[20194]:cells,self.r[20205]:place,self.r[20307]:zero,
                self.r[19618]:zero,self.r[19265]:zero}

def eligibility(m):
    m.reset()
    for i in range(64):
        for v in (1,0xabcdef021357eca0):
            lo = m.call(4535,v&0xffffffff,v>>32,i)
            hi = m.uc.reg_read(m.regs[1])
            require(lo+(hi<<32)==(v<<i)&0xffffffffffffffff,"Paired word shift on the caller domain")
    permitted = (*range(20),*range(21,29),20,37,38,29,30,31,32,34,33,0,255,1,5,2,3,4,7,8,6)
    for i in range(256):
        bit = permitted[i-87] if 87<=i<134 else 255
        require(m.call(19425,ACT,i)==bit,"Item to bit or no match")
    for i in range(86,135):
        kind = m.get(m.r["types"]+20*i,1)
        require((kind==b"\1")== (87<=i<=123),"Separate item type filter")
        for j in (0,1,45,46):
            mask(m,BODY+0x236+4*j,i)
            k = permitted[i-87] if 87<=i<=123 else 12
            for bit in (k,(k+1)%64):
                style_bit(m,1<<bit)
                require(m.call(19720,ACT,stubs=m.queue)==int(j<46 and k==bit and 87<=i<=123),
                        "Forty-six item slots, type one and a matching bit")
            mask(m,BODY+0x236+4*j,0)
    for kind,i in product((3,4,5),range(16,48)):
        byte(m,BODY+0x371,kind)
        mask(m,BODY+0x372,i)
        require(m.call(19644,ACT)==int(kind==4 and 27<=i<=33),"Seven action codes")
    for v,tag in product(range(64),(0,1,255)):
        for j,k in enumerate((0x112b,0x1203,0x15a4,0x1645,0x1054,0x1055)):
            byte(m,CAM+k,int(bool(v&1<<j)))
        byte(m,CAM+0x1050,tag)
        require(m.call(24515,CAM)==int(v==48) and m.call(24511,CAM)==(tag if v==48 else 255),
                "Two required bytes and four vetoes")
    for active,bound in product(range(6),(0,1)):
        for j in range(5):
            m.bind(m.r["window"]+4*j,(ITEMS+16+j*4) if j<active else 0)
        m.bind(m.hud+644,123)
        word(m,node(8)+36,0x93)
        word(m,handle(8)+12,bound*TRIGGER)
        byte(m,TRIGGER+18,0)
        m.call(20135,stubs=m.queue,allow=((node(8)+36,4),(TRIGGER+18,1),(m.hud+644,4)))
        require(m.word(m.hud+644)==0 and m.word(node(8)+36)==0x92 and m.get(TRIGGER+18,1)==bytes([3*bound])
                and len(m.events_of(18947))==1-bound and [e[:2] for e in m.events_of(18921)]==
                [(ITEMS+16+j*4,0) for j in range(active)],"Optional panels, base and timer")
    word(m,handle(8)+12,0)
    m.reset()

def stones(m):
    m.reset()
    r = m.r
    def capture(cpu,a,b,c,d):
        m.params.append((a,b,c,d,cpu.stack()))
    stubs = {**m.queue,r[20094]:capture}
    for kinds,active,cool,t,links in product(((0,0),(0,1),(2,0),(1,2),(4,5),(261,255),(6,7)),
                                           (0,1,2,3),(0,1,2,3),(0,0.5,1,12.25,12.5,13,25,26),(0,1)):
        m.put(WORK+0x2c0,b"".join(h16(i) for i in kinds))
        for j in range(2):
            m.put(WORK+0x2c8+4*j,f32(active&1<<j))
            m.put(WORK+0x2d0+4*j,f32(cool&1<<j))
            m.bind(m.hud+0x1b4+4*j,int.from_bytes(f32(t),"little"))
        for i in range(8):
            m.put(node(i),bytes(128))
            word(m,handle(i)+12,TRIGGER+32*i if links else 0)
            byte(m,TRIGGER+32*i+18,0)
        m.params = []
        m.call(20177,stubs=stubs,allow=((m.hud+168,3),(m.hud+644,4),(NODES,128*9),(TRIGGER,256)))
        ids = [v&255 for v in kinds]
        n = sum(bool(v) for v in ids)
        require(m.params==[(ACT,(152,136,122)[n],99,0,3)] and m.get(m.hud+168,3)==bytes([n,*ids]),
                "Signed low bytes, total and initial row position")
        modified = {0,1}
        for j,v in enumerate(ids):
            on = j<sum(bool(i) for i in ids[:j+1])
            require(m.word(node(j)+36)==int(on),"Running count gates the parent")
            if on:
                modified.update((2+j,4+j,6+j))
            occupied = on and active&1<<j
            wait = on and not occupied and cool&1<<j
            pulse = on and not occupied and not wait and t>0
            show = (bool(occupied or wait or pulse),bool(wait),pulse)
            for i in (0,1,2):
                p = node(2+2*i+j)
                require(m.word(p+88)==128*show[i],"Three independent child flags")
                z = 66+(v if v<128 else v-256)-(2 if v==5 else 1)
                row = int(z/9)
                uv = f32((z-9*row)*14/128,row*18/256) if occupied and i!=1 else bytes(8)
                require(m.get(p+48,8)==uv,"Active tile pair only")
                cut = int((25-t)*20)
                alpha = cut if t>=12.5 else max(480-cut,0)
                rgba = u32(0xffffff|((alpha&255)<<24))*4 if pulse and i==2 else bytes(16)
                require(m.get(p+64,16)==rgba,"White pulse with piecewise alpha")
        require(len(m.events_of(18947))==1+(0 if links else len(modified))
                and all(m.get(TRIGGER+32*i+18,1)==bytes([3 if links and i in modified else 0])
                        for i in range(8)),"One queue path per touched node plus the panel reset")
    m.reset()
    for kind,cmd,have,code in product((4,5,6,15),(0,1),(0,1),(0,1,255,None)):
        byte(m,BODY+49,kind)
        byte(m,BODY+0x371,4*cmd)
        style_bit(m,have)
        stubs.update(m.queue)
        m.put(CAM+0x1054,bytes([int(code is not None)])*2)
        byte(m,CAM+0x1050,code or 0)
        m.params = []
        m.call(20177,stubs=stubs,allow=((m.hud+168,3),(m.hud+644,4),(NODES,128*9),(TRIGGER,256)))
        expect = [] if code in (0,255) else [(ACT,152,99,0,2+int(cmd and have))]
        require(m.params==expect and len(m.events_of(20129))==int(code is not None),
                "Mode-dependent panel route and two distinct styles")
    m.reset()

def encoding(m):
    m.reset()
    for v in (-32768,-99,-3,0,9,10,99,100,32767):
        p = m.r[20307]+0x28c
        txt = f"{v:02d}".encode()
        require(m.get(p,5)==b"%02d\0" and
                m.call(25567,TABLE,p,v&0xffffffff,allow=((TABLE,12),))==TABLE+4 and
                m.get(TABLE,len(txt)+5)==u32(len(txt))+txt+b"\0","Signed decimal through the caller format")
    for c in (1,65,127,128,0x3c0,0x7ff,0x800,0x4e00,0xd7ff,0xf000,65535,65536,0x1f600,0x10ffff):
        raw = chr(c).encode()
        m.put(TABLE,raw+b"\0")
        require(m.call(21073,TABLE,FLAGS,allow=((FLAGS,4),))==TABLE+len(raw) and m.word(FLAGS)==c,
                "One scalar and next byte on well-formed input")
    for raw in (b"\x80",b"\xc0\x80",b"\xf8\x80\x80\x80\x87",b"\xfc\x80\x80\x80\x80\x87"):
        m.put(TABLE,raw+b"\0")
        require(m.call(21073,TABLE,FLAGS,allow=((FLAGS,4),))==TABLE+len(raw) and
                m.word(FLAGS)==(128 if len(raw)==1 else 0 if len(raw)==2 else 7),"Decoder does not validate UTF-8")
    for text,capacity,dest in product(("", "-34","x\u03c0","\u4e00\U0001f600z"),(2,4,6,8,10,12),(0,FLAGS+16)):
        m.put(TABLE,text.encode()+b"\0")
        m.put(FLAGS,b"x"*32)
        written = b""
        n = 0
        for ch in text:
            part = ch.encode("utf-16-le")
            if dest and len(written)+len(part)+2>capacity:
                break
            n += 1
            written += part
        val = m.call(21080,TABLE,0xffffffff,dest,capacity,stack=(FLAGS,),allow=((FLAGS,4),(FLAGS+16,capacity)))
        require(val==len(written)+2 and m.word(FLAGS)==n and
                m.get(FLAGS+16,len(written)+2)==(written+bytes(2) if dest else b"x"*(len(written)+2)),
                "Capacity includes the zero unit, scalar count does not")
    for p in (TABLE,FLAGS):
        m.put(p,b"x"*64)
        m.call(18891,p,allow=((p+16,16),(p+40,16)))
        require(m.get(p,64)==b"x"*16+bytes(16)+b"x"*8+bytes(16)+b"x"*8,"Two option groups initialized")

def numeric(m):
    m.reset()
    r = m.r
    group = HANDS+0xe00
    word(m,handle(9)+20,handle(10))
    def note(cpu,a,b,c,d):
        m.out.append((a,b,m.get(c,2*d+2),d))
    def pos(cpu,a,b,c,d):
        m.pos.append((a,b,c,d,m.get(cpu.stack(),8)))
    stubs = {**m.queue,r[18912]:note,r[18957]:zero,r[20207]:pos}
    del stubs[r[18921]]
    allow = ((PANEL+0x28,40),(group+28,8),(TRIGGER+18,1))
    for kind,mode,ready,have,shown in product((3,4,5,6,15),(0,1,2,3,255),(0,1),(0,1),(0,1)):
        byte(m,BODY+49,kind)
        byte(m,BODY+0x371,4*ready)
        style_bit(m,have)
        stubs[r[19448]] = m.queue[r[19448]]
        word(m,PANEL+68,shown*1024)
        m.put(group+28,u32(PANEL*shown)*2)
        m.pos,m.out = [],[]
        m.call(20307,ACT,mode,stubs=stubs,allow=allow)
        eligible = kind in (4,15)
        go = bool(eligible and ready and have and mode!=255)
        visible = int(go if eligible else shown)
        require(m.word(PANEL+68)&1024==visible*1024 and m.get(group+28,8)==u32(PANEL*visible)*2
                and [e[:3] for e in m.events_of(18936)]==([(PANEL,1,20)] if eligible else [])
                and len(m.out)==int(go) and len(m.pos)==int(go and mode!=1),"Visible-list membership, ordering request and text gate")
    m.reset()
    stubs[r[19448]] = m.queue[r[19448]]
    for actor,ctrl in ((0,PANEL),(ACT,0)):
        m.bind(m.base+68,ctrl)
        m.call(20307,actor,1,stubs=stubs)
        require(not m.events,"Null argument or missing layer")
    m.bind(m.base+68,PANEL)
    for v,mode,count,bound in product((-32768,-1,0,7,10,127,32767),(1,2),(0,1,2),(0,1)):
        m.put(WORK+0x528,h16(6)+h16(v&65535)+h16(8))
        m.bind(m.hud+168,count)
        at = 0x249 if m.region=="jpn" else 0x245
        m.put(VIEW+0x245,b"\2\0\0\0\1")
        byte(m,VIEW+at,6)
        word(m,handle(10)+12,bound*TRIGGER)
        word(m,PANEL+68,0)
        word(m,PANEL+64,0)
        m.put(group+28,bytes(8))
        byte(m,TRIGGER+18,0)
        m.pos,m.out = [],[]
        m.call(20307,ACT,mode,stubs=stubs,allow=allow)
        txt = f"{v:02d}"
        require(m.out==[(handle(9),ITEMS+100,txt.encode("utf-16-le")+bytes(2),len(txt))] and
                len(m.events_of(18947))==1-bound and m.get(TRIGGER+18,1)==bytes([3*bound]),
                "Signed source, not adjacent halfwords, to a real decimal buffer and text request")
        if mode==1:
            require(not m.pos and m.get(PANEL+40,8)==f32(-138,-153)
                    and (m.word(PANEL+68)>>14)&15==6 and m.get(PANEL+66,1)==b"\3","Direct profile placement")
        else:
            require(m.pos==[(PANEL,3,20,11,f32(-45,-3 if count else -2))],"Relative placement request")
    m.reset()

def bars(m):
    m.reset()
    r = m.r
    for i in range(21):
        template = 2,29+i,1,87+2*i,1,88+2*i
        require(struct.unpack("<6I",m.get(r["cells"]+24*i,24))==template,"Three handles per row")
        m.pair(m.base+0x9c+8*(29+i),32+3*i)
        for j in range(2):
            m.pair(m.base+0x25c+8*(87+2*i+j),33+3*i+j)
    for i,state,tint in product(range(21),(0,1,2,255),range(6)):
        parent = node(32+3*i)
        m.singles(9,-2,0.75)
        m.call(20194,i,state,tint,stubs=m.queue,allow=((parent,384),))
        require(m.get(parent,8)==f32(9,-2) and m.get(parent+32,8)==f32(0.75)+u32(int(state!=255))
                and len(m.events_of(18947))==3,"Parent position, scale and visible bit")
        color = (0xffffffff,0xff0000ff,0xff00abff,0xff47f300,0xff0000ff,0xffffffff)[tint]
        for j in range(2):
            p = parent+128+128*j
            require(m.word(p+88)==128*int(j==state) and m.get(p+64,16)==u32(color)*4
                    and m.get(p+16,8)==bytes(8),"Two alternatives and four colors on both")
    for key,first,other,centered,remaining,blocked in product((6,35,36,37,255),(0,2),(0,1),(0,1),(-1,0,1),(0,1)):
        special = key in (35,36,37)
        m.put(WORK+0x514,bytes((first,3,other,2,0,key)))
        mask(m,WORK+0x51e,0 if special else remaining)
        mask(m,WORK+0x520,remaining if special else 0)
        word(m,WORK+0xec,blocked<<20)
        m.call(20094,ACT,136,99,centered,stack=(3,),stubs=m.readout())
        length = 0 if key==255 else 3
        lit = 0 if key==255 else first
        x = (4*((2 if special else length+3)-1)) if centered else 136
        cells = []
        if not special:
            cells.extend((j,int(j<lit),3,f32(x-8*j,99,1)) for j in range(length))
        n = len(cells)
        for j in range(2):
            gap = 0 if special else 8
            cells.append((j+n,int(j<other),4,f32(x-gap-8*(j+n),99,1)))
        cells.extend((j,255,3,f32(0,0,1)) for j in range(len(cells),21))
        enough = other if special else first
        send = key!=255 and remaining>0 and enough and not blocked
        label = (1 if blocked else 0 if key!=255 and remaining>0 and not enough else 255)
        require(m.rows==cells and m.placed[0][0]==label and
                [e[:2] for e in m.events_of(20307)]==[(ACT,centered if send else 255)],
                "Two groups, special selectors, empty slot, status priority and numeric request")
    m.reset()

def together(m):
    m.reset()
    r = m.r
    word(m,handle(9)+20,handle(10))
    for j in range(5):
        m.bind(r["window"]+j*4,0)
    m.bind(m.base+16,0)
    group = HANDS+0xe00
    for eligible,stock,kind,n in product((0,1),(0,1),(4,5,6,15),(0,1,2)):
        style_bit(m,eligible)
        byte(m,BODY+49,kind)
        mask(m,WORK+0x2c0,int(n>0))
        mask(m,WORK+0x2c2,int(n>1))
        m.put(WORK+0x514,bytes((stock,3,1,2,0,6)))
        mask(m,WORK+0x51e,1)
        mask(m,WORK+0x52a,9)
        stubs = m.readout()
        for k in (18921,20194,20307):
            del stubs[r[k]]
        stubs.update(m.stubs_for(18957,18912))
        word(m,PANEL+68,0)
        m.put(group+28,bytes(8))
        m.call(20177,stubs=stubs,allow=((m.hud+168,3),(m.hud+644,4),(NODES,0x4000),(TRIGGER,256),
                                      (PANEL+68,12),(group+28,8)))
        on = bool(kind in (4,15) and eligible and stock)
        require(m.trace.count(r[20194])==21 and r[20094] in m.trace and r[20307] in m.trace
                and bool(m.word(PANEL+68)&1024)==on and len(m.events_of(18912))==int(on)
                and m.get(node(32),8)==f32((152,136,122)[n],99)
                and m.word(node(33)+64)==(0xff47f300 if eligible else 0xff00abff),
                "Combined native path through the list operation, color selection and formatted text")
        if on:
            event = m.events_of(18912)[0]
            require(event[3]==2 and m.get(event[2],6)=="09\0".encode("utf-16-le"),"Two-digit payload")


def survey(images):
    return measure(images,lookup,STARTS,Weapon,(eligibility,stones,encoding,numeric,bars,together))
