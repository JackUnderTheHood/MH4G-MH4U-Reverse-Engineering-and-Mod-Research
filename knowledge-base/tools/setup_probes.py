"""Follow monster preparation to the eight active hitzones and two part counters."""
from __future__ import annotations

from itertools import product
import struct

from damage_math import fold
from entry_checks import recover,targets
from geometry_probes import ACTOR,STATE,DEFENSE,f32
from hitzone_probes import EXTRA,PARAM,ZONE,QUEST,half,Hit,lookup as base
from native_index import require
from replay_native import h16,u32,ARENA,STACK
from roster_probes import byte,put
from stock_flow import BASE,REGIONS,decode_arm,TEXT_END

DATA = ARENA+0x110000
ALT = DATA+0x2000
PART = DATA+0x3000
RATES = DATA+0x4000


def lookup(images):
    rows = base(images)
    core = recover(images,{1067:(0,0x3C),16182:(0,0x15C),14273:(0,0x11C),15495:(0,0x168),
             16139:(0,0x3C),16200:(0,0x30),16410:(0,0xA8)})
    for reg,row in rows.items():
        row.update(core[reg])
        targets(images[reg],row,((16182,12,15936),(16182,0x28,15960),(16182,0x38,16189),
           (16182,0x48,16204),(16182,0x50,16062),(16182,0x5C,16432),(16182,0x64,16203),
           (16182,0x7C,15847),(16182,0x12C,16410),(15960,0x2C,13480),(16189,0x1C,13480),
           (16204,8,15936),(16062,0x14,16221),(16432,0x24,13480),(16203,0x40,16044),
           (16203,0x4C,15936),(16203,0x98,16044),(16203,0xA8,16194),
           (14273,0x34,16422),(14273,0x10C,15806),(16139,0x10,16221),(16200,12,16221),
           (15495,0x6C,16138),(15495,0x120,15945),(15495,0x13C,16272),(15945,0x44,15799),
           *((14273,0x4C+16*i,16139) for i in range(7)),*((14273,0xBC+12*i,16200) for i in range(7))))
        def tail(pc):
            dest = decode_arm(pc,int.from_bytes(images[reg][pc-BASE:pc-BASE+4],"little"))
            return dest[0] if dest and not dest[1] else None
        image = images[reg]
        def sources():
            at = -1
            mark = rows["jpn"][1067]-BASE
            # Follow return branches to the first quest directory reader.
            while True:
                at = image.find(images["jpn"][mark+12:mark+16],at+1,TEXT_END[REGIONS.index(reg)]-BASE)
                if at<0:
                    return
                if at>=24 and at%4==0 and tail(BASE+at-4)==row[1067]:
                    yield BASE+at-24
        row[13774], = sources()
        if reg!="jpn":
            require(tail(row[16432]+0x50)==row[16138],"Western scaling transfer")
            targets(image,row,((16138,0x4C,13814),*((16138,k,13774) for k in (0x5C,0x70,0xA0,0xB4))))
    return rows


class Setup(Hit):
    def __init__(self,image,reg,row):
        super().__init__(image,reg,row)
        self.bind(self.literal(16044,44),RATES)
        if reg!="jpn":
            require(self.literal(16138,0xEC)==self.literal(16038,248) and self.literal(16138,0xF0)==0xAD50,
                    "Western quest source")
        self.bind(self.literal(15945,0x4C),DATA)
        byte(self,DATA+47,250)
        require(self.literal(16138,0x38 if reg=="jpn" else 0xE4)==self.literal(16044,44),
                "Shared multipliers")
        put(self,ACTOR+0x8D88,DATA+256)
        half(self,ACTOR+0x244,0)
        put(self,EXTRA,0xABC001)
        put(self,EXTRA+24,DEFENSE)
        put(self,EXTRA+28,DATA+512)
        put(self,EXTRA+40,0x76543210)
        self.profile()

    def profile(self):
        self.reset()
        byte(self,STATE+0x1C0,1)
        self.quest(12001,2)
        put(self,PARAM,510)
        put(self,PARAM+4,PART)
        put(self,PARAM+12,ZONE)
        put(self,PARAM+16,ALT)
        self.put(PART,b"".join(struct.pack("<HHBBhBB",251+i,2,126,127,100-i,3,0) for i in range(8)))
        self.put(STATE+0x414,bytes([1,2,3]))
        self.put(STATE+0x42E,b"\xCA"*48)
        for k in range(4):
            self.put(RATES+32*k,f32(0.625*(k+1))+f32(2)+f32(0.125)+f32(0.375*(k+1)))

    def table(self):
        return struct.unpack("<8I",self.get(STATE+0x460,32))

    def parts(self):
        return tuple(struct.iter_unpack("<BBhh",self.get(STATE+0x42E,48)))

    def quest(self,number,rank):
        d = 0 if self.reg=="jpn" else 4
        put(self,QUEST+0xAD4C+d,number)
        put(self,QUEST+0xAD50-d,0 if number>9999 else 10000)
        put(self,QUEST+self.hat,DATA+1024)
        put(self,DATA+1024+100,DATA+1536)
        put(self,DATA+1536,256)
        byte(self,DATA+1792+34,rank&255)

def scaled(reg,hp,scale,number,rank):
    first = int(fold(hp,scale))
    if reg=="jpn" or number>9999:
        return first
    multiplier = 0.8 if 1<=rank<=6 else 0.9 if 7<=rank<=11 else 1
    return int(fold(first,multiplier))


def ceilings(m):
    for k in (0,4,20,124,252,256):
        m.quest(10000,8)
        put(m,DATA+1536,k)
        require(m.call(1067,DATA+1024)==DATA+1536+k and m.call(13774,QUEST)==DATA+1536+k,
                "Live first directory")
        put(m,QUEST+m.hat,0)
        require(m.call(13774,QUEST)==0,"Null quest resource")
    m.profile()
    for number,rank,hp in product((0,821,9999,10000,12001,0xFFFFFFFF),
                                   (-128,-1,0,1,5,6,7,10,11,12,127),(51,510,5251)):
        m.quest(number,rank)
        put(m,PARAM,hp)
        expected = scaled(m.reg,hp,1.25,number,rank)
        m.call(16138,ACTOR,hp)
        require(m.word(STATE+0x3EC)==expected and (m.row[13774] in m.trace)==
                bool(m.reg!="jpn" and number<=9999),"Regional HP scale")
        for mode in (0,1,2):
            put(m,STATE+0x3EC,0)
            put(m,STATE+0x3E8,240)
            m.call(16432,ACTOR,mode)
            require(m.word(STATE+0x3EC)==(expected if mode==1 else hp) and m.word(STATE+0x3E8)==240
                    and (m.row[16138] in m.trace)==bool(m.reg!="jpn" and mode==1),"Maximum HP source")
    m.profile()
    for mask in range(256):
        byte(m,STATE+0x797E,mask)
        byte(m,STATE+0x41A,0)
        half(m,STATE+0x42C,25)
        put(m,STATE+0x3EC,153)
        m.put(STATE+0x1B8,f32(1))
        byte(m,DATA+256,127)
        actions = []
        def observe(cpu,actor,group,code,reason):
            actions.append((actor,group,code,reason,cpu.word(cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP))))
            return 0
        m.call(15495,ACTOR,stubs={m.row[15799]:observe})
        hp = 25 if mask&4 else 153
        kind = 4 if mask in (4,6) else 2 if mask in (1,3,11,19) else 1
        scale = (2.5 if mask&2 else 1)*(0.5 if mask&4 else 1)
        require(m.word(STATE+0x3EC)==hp*(2 if mask&32 else 1) and m.get(DATA+256,1)==bytes(1)
                and m.get(STATE+0x1B8,4)==f32(scale) and m.word(STATE+0x7A14)==kind
                and m.get(STATE+0x41A,1)==bytes([2 if mask&1 else 0])
                and m.get(STATE+0x42C,2)==h16(25 if mask&16 else 0x8019) and
                actions==([(ACTOR,13,0,1,0xFFFFFFFA)] if mask==11 else []),"One family adjustment")
    for group in (1,10,11,12):
        byte(m,STATE+0x1CA,group)
        byte(m,STATE+0x41A,0)
        m.call(16272,ACTOR)
        m.call(15945,ACTOR,13,51,stubs={m.row[15799]:observe})
        require(m.get(STATE+0x41A,1)==bytes([2]) and len(m.events)==int(group!=11)
                and (group==11 or actions[-1]==(ACTOR,13,51,1,0xFFFFFFFA)),"Gate and request")
    m.profile()

def bodies(m):
    for active,mode in product((0,1),(0,1,2)):
        m.profile()
        if active:
            put(m,STATE+0x57C,DATA+4096)
            put(m,DATA+4096+100,DATA+4352)
            put(m,STATE+0x580,DATA+4864)
            put(m,DATA+4864+100+12,ALT)
            put(m,DATA+4864+100+4,PART+256)
            m.put(PART+256,struct.pack("<HHBBhBB",71,1,255,255,38,1,0)*8)
        table = DATA+4352 if active else DEFENSE
        start = ALT if active else ZONE
        require(m.call(15960,ACTOR)==table and m.call(16189,ACTOR)==DATA+512,"Separate lists")
        m.call(16204,ACTOR)
        require(m.word(STATE+0x420)==0x76543210,"Actor feature word")
        m.call(16062,ACTOR)
        require(m.table()==tuple(start+10*i for i in range(8)),"Eight zone pointers")
        m.call(16203,ACTOR)
        expect = tuple((0,0,int(1.5*(251+i)),int(1.5*(38 if active else 100-i))) for i in range(8))
        require(m.parts()==expect,"Independent sources in part initialization")
        m.put(STATE+0x420,bytes(96))
        m.put(STATE+0x574,bytes(8))
        m.call(16182,ACTOR,mode)
        require(m.word(STATE+0x1B4)==0xABC001 and m.word(STATE+0x420)==0x76543210
                and m.word(STATE+0x574)==table and m.word(STATE+0x578)==DATA+512
                and m.word(STATE+0x3EC)==(637 if mode==1 else 510) and
                m.parts()==expect and m.table()==tuple(start+10*i for i in range(8)) and
                not m.events,"Whole setup with a missing script root")
    m.profile()
    m.call(16062,ACTOR)
    for dst,src,exists in product(range(8),range(8),(0,1)):
        put(m,PARAM+16,ALT if exists else 0)
        m.call(16139,ACTOR,dst,src)
        require(m.table()[dst]==(ALT+src*10 if exists else ZONE+dst*10),"Select alternate zone")
        m.call(16200,ACTOR,dst)
        require(m.table()==tuple(ZONE+10*i for i in range(8)),"Restore ordinary zone")
    for key,count,alternate in product((1,4,5,6,7),(0,1,2,3,14,255),(0,1)):
        m.profile()
        byte(m,STATE+0x1C0,key)
        m.put(STATE+0x460,b"".join(u32(ALT+40+4*i) for i in range(8)))
        for i in range(8):
            byte(m,STATE+0x42E+6*i,(count+i-6)&255)
            require(m.call(16422,ACTOR,i)==(count+i-6)&255,"Part count")
        put(m,PARAM+16,ALT if alternate else 0)
        expected = list(m.table())
        if key in (5,6) and (count<2 or alternate):
            expected[:7] = [(ZONE if count<2 else ALT)+10*i for i in range(7)]
        m.call(14273,ACTOR)
        require(tuple(expected)==m.table() and (m.row[16422] in m.trace)==(key in (5,6)),
                "Family update with action code zero")
    for k in (0,1,255,256,32768,65535):
        half(m,ACTOR+0x244,k)
        require(m.call(15806,ACTOR)==k,"Motion selector")
    half(m,ACTOR+0x244,0)
    m.profile()


def resets(m):
    for mode,populated,flag,ready in product((0,1,2,3),(0,1),(0,1),(0,1)):
        byte(m,STATE+0x1D9,ready)
        byte(m,STATE+0x1EE,8)
        put(m,STATE+0xB10,91)
        put(m,STATE+0xBA8,27)
        put(m,STATE+0xBB0,0x11223344)
        byte(m,STATE+0xBB4,flag)
        put(m,STATE+0xBB8,populated)
        put(m,STATE+0xBFC,5)
        m.call(16410,ACTOR,mode)
        clear = mode!=2 and (mode==1 or bool(populated and not flag))
        require(m.get(STATE+0x1EE,1)==bytes([0 if ready and mode!=2 else 8]) and
                m.word(STATE+0xB10)==(91 if mode==2 else 0) and m.word(STATE+0xBA8)==(27 if mode==2 else 0)
                and m.word(STATE+0xBB0)==(0 if clear else 0x11223344)
                and m.word(STATE+0xBB8)==(0 if clear else populated)
                and m.get(STATE+0xBB4,1)==bytes([flag if mode==2 else 0]) and
                m.word(STATE+0xBFC)==(5 if not mode else 0),"Command-side reset masks")


def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Setup(images[reg],reg,rows[reg])
        ceilings(m)
        bodies(m)
        resets(m)
        require(m.summary.pop(16182)==6 and (prior is None or m.summary==prior),"Setup cases")
        prior = m.summary
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
