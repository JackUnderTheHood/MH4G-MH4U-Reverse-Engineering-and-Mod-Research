"""Follow one accepted event through the native resolver and its adjustment helper."""
from __future__ import annotations

from itertools import product
import struct

from damage_math import contribution,fold,merge,ordinary_critical,hp_writes,total
from entry_checks import recover,targets
from geometry_probes import GEOMETRY,HIT,ACTOR,STATE,DEFENSE,OUT,LEFT,RIGHT,OFFENSE,points,f32,shape
from hitzone_probes import Hit,ZONE,EXTRA,QUEST,PARAM,half,adjust,select,narrow,lookup as inputs
from native_index import require
from replay_native import ARENA,STACK,h16,u32
from roster_probes import HUNTER,PLAYER,BASE,PEER,SOURCE,byte,put,single
from stock_flow import REGIONS,decode_arm
import family_probes

INFO = ARENA+0x150000
WEIGHTS = BASE+0x290


def lookup(images):
    species = family_probes.lookup(images)
    rows = inputs(images)
    commits = recover(images,{15953:(0,0x2D8),21208:(0,0x760),16295:(0,0xBC)})
    for reg,row in rows.items():
        row.update(commits[reg])
        tables = family_probes.exercise(images[reg],reg,species[reg])[1]
        row["first"] = tables[14281]
        row["second"] = tables[14305]
        targets(images[reg],row,((21208,0x728,21199),(21199,0xF8,19459),(21199,0x1344,21191),(21199,0x179C,19795),(21199,0x1818,19801),
             (21199,0x3140,16270),(16270,0x14,16057),
             (21199,0xBD8,16191),(15953,0x4A8,16194),(15953,0x69C,15936),(15953,0x690,16044),
             (15953,0x70C,16345),(15953,0x720,15902),(15953,0x73C,16068),
             (15953,0x750,16098),(15953,0x79C,14173),(15953,0x7CC,15803),
             (15953,0x6E8,16393),(15953,0x4E0,16131),(15953,0x514,16131),(15953,0x860,16520),
             (21199,0x1600,21194),
             (21199,0x19D8,21205),(21199,0x1D20,21202),(21199,0x1AE4,16091),(16091,0x130,16281),(16091,0x6C,19110),(15953,0x93C,16251),(15953,0x8F4,16251),(15953,0x91C,15909)))
    return rows


class Resolve(Hit):
    def __init__(self,image,reg,row):
        super().__init__(image,reg,row)
        self.bind(self.literal(21191,0x9C4 if reg=="jpn" else 0xA78),INFO)
        put(self,INFO+0xC90,1)
        self.bind(self.literal(16091,0x2C4),INFO+0x1000)
        require(self.literal(21191,0x9C4 if reg=="jpn" else 0xA78)==self.literal(19110,0x2C),"Shared room and session owner")
        put(self,EXTRA+80,INFO+0x3000)
        half(self,INFO+0x3000,77)
        put(self,INFO+0x1A98,HUNTER)
        byte(self,INFO+47,1)
        self.bind(self.literal(15953,0x1294),INFO+0x5000)
        self.bind(self.literal(16044,44),INFO+0x8000)
        self.snap = {}
        pc = row[15953]+0x1CC8
        self.tail,branch_link = decode_arm(pc,self.word(pc))
        require(not branch_link,"Expected reaction tail transfer")
        self.hp_stores = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.store,begin=STATE+0x3E8,end=STATE+0x3EB)
        self.captures = {row[i]+k:(i,k) for i,seq in ((21199,(0x1AC,0x248,0x1544,0x1618,0x1720,
             0x1A44,0x1A64,0x1A90,0x2204,0x2218)),(15955,(0,0x44,0x50))) for k in seq}
        self.event()

    def store(self,uc,kind,p,n,value,arg):
        require(p==STATE+0x3E8 and n==4,"Unexpected HP width")
        self.hp_stores.append((uc.reg_read(self.a.UC_ARM_REG_PC),value-0x100000000 if value&0x80000000 else value))

    def _visit(self,uc,pc,size,arg):
        if pc in self.captures:
            sp = uc.reg_read(self.a.UC_ARM_REG_SP)
            self.snap[self.captures[pc]] = (tuple(uc.reg_read(r) for r in self.regs),
                       tuple(self.getv(i) for i in (0,17,26,16,20,19,25,18)),sp,self.get(sp,0x100))
        super()._visit(uc,pc,size,arg)

    def event(self,power=100,flags=1,zones=(45,60,50,30,20,10,40,5),slot=0,col=0):
        self.reset()
        self.hp_stores.clear()
        self.put(INFO+0x4000,bytes(80))
        self.set_actor()
        self.put(HIT+0x34,h16(17))
        half(self,HIT+0x38,power)
        put(self,HIT+0x30,flags)
        put(self,HIT+12,HUNTER)
        byte(self,HIT+0x66,1)
        put(self,STATE+0x3E8,1000)
        put(self,STATE+0x3EC,1000)
        put(self,STATE+0x460+4*col,ZONE)
        self.put(ZONE,bytes(zones))
        self.put(DEFENSE+6,h16(col)+h16(slot))
        self.put(OFFENSE,bytes(96))
        self.put(OUT,points(2,3,4))
        self.put(LEFT,points(1,1,1))
        self.put(RIGHT,points(3,3,3))
        self.put(WEIGHTS,bytes((100,0,0,3))+h16(1000)*2)
        put(self,PARAM+4,INFO+0x4000)

    def set_actor(self,key=1,quest=0):
        require(key in (1,7),"Unexpected test species")
        byte(self,STATE+0x1C0,key)
        put(self,ACTOR,self.row["first" if key==1 else "second"])
        d = 0 if self.reg=="jpn" else 4
        put(self,QUEST+0xAD4C+d,quest)
        put(self,QUEST+0xAD50-d,0 if quest==821 else 821)
        byte(self,STATE+0x1D9,1)
        half(self,STATE+0x7A40,-1)
        for k in range(8):
            self.put(STATE+0x42E+6*k,h16(0)+h16(500)*2)

    def commit(self,reaction=False):
        self.hp_stores.clear()
        hooks = {self.tail:lambda *_:0} if reaction else {}
        return self.call(15953,ACTOR,stubs=hooks)

    def resolve(self):
        self.snap.clear()
        return self.call(21199,GEOMETRY,HIT,ACTOR,OUT,stack=(LEFT,RIGHT,DEFENSE,OFFENSE))

def element_factor(kind):
    if kind==7:
        return 1.2
    if kind in (8,16,17):
        return 1.35
    if kind in (11,12):
        return 1.3
    return 1.25 if 7<=kind<=20 else 1


def helpers(m):
    for key,flags in product(range(256),(0,1,4,8,16,65536,131072)):
        byte(m,PLAYER+0x1C0,key)
        put(m,HIT+64,flags)
        m.call(19801,HUNTER,HIT)
        expected = (1.15 if key==7 else 1.5 if key==16 else 1.2) if flags&0x30007 and 7<=key<=20 else 1
        require(m.getv(0)==single(expected),"Secondary factor")
        if not flags:
            m.call(19795,HUNTER)
            require(m.getv(0)==single(element_factor(key)),"Element factor")
    m.event()
    for x in (0,1,2,3,17,23,24,25,26,27,31):
        put(m,PLAYER+0x478,1<<x)
        require(m.call(16281,ACTOR,HUNTER)==(x==25),"Hunter bit")
    for actor,prior in product((0,1),(0,SOURCE)):
        put(m,STATE+0x1B4,actor)
        half(m,STATE+0x1C4,1234)
        m.put(BASE+0x98A,b"\xCC"*32)
        put(m,BASE+0x98C,prior)
        before = m.get(BASE+0x98A,32)
        m.call(19459,HUNTER,ACTOR,DEFENSE,OUT)
        if prior and not actor:
            require(m.get(BASE+0x98A,32)==before,"Preserve earlier contact")
        else:
            require(m.get(BASE+0x98A,2)==h16(1234) and m.get(BASE+0x98C,8)==u32(ACTOR)+u32(DEFENSE)
                    and m.get(BASE+0x998,16)==m.get(OUT,12)+bytes(4),"Copy new contact")
    m.event()
    for kind,turn,bias in product((0,1,2,3,7),(0,1,16384,65535,0x12223),(0,1,13,255)):
        for k,p in zip((0,1,2,3,7),(PLAYER+0x24,PEER+0x1AC,SOURCE+0x114,PEER+0x1C,SOURCE+0xE54)):
            put(m,p,turn if kind==k else turn+3)
        byte(m,HIT+16,kind)
        byte(m,HIT+59,bias)
        put(m,HIT+12,HUNTER if kind==0 else SOURCE)
        require(m.call(21202,GEOMETRY,HIT,LEFT,RIGHT)==(turn+bias*256)&65535,"Contact direction")
    for kind in (0,1,3,8):
        for z,x in ((0,1),(1,0),(-1,0),(0,-1)):
            byte(m,HIT+16,kind)
            byte(m,HIT+59,0)
            half(m,HIT+54,16)
            m.put(LEFT,points(0,0,0))
            m.put(RIGHT,points(x,12,z))
            require(m.call(21202,GEOMETRY,HIT,LEFT,RIGHT)=={(0,1):16384,(1,0):0,
                    (-1,0):32768,(0,-1):49152}[z,x],"Direction from two points")
    m.event()
    for i in range(8):
        p = INFO+0x4000+10*i
        byte(m,p+8,200+i)
        require(m.call(16191,ACTOR,i)==200+i and m.call(16194,ACTOR,i)==p+2,"Part definition")
    m.put(INFO+0x4000,bytes(80))
    for i in range(32):
        byte(m,STATE+0x1C0,i)
        require(m.call(15936,ACTOR)==EXTRA,"Definition without the instance override")
    m.event()
    for group,action in product((0,9,10,11),range(256)):
        byte(m,STATE+0x1CA,group)
        byte(m,STATE+0x1CB,action)
        skip = group==10 and action in (148,150,152,195)
        require(m.call(16057,ACTOR)==skip,"Four excluded actions")
        if group==10:
            half(m,STATE+0x4F8,300)
            byte(m,STATE+0x506,255)
            m.call(16270,ACTOR,DEFENSE,5,17)
            require(m.get(STATE+0x4F8,2)==h16(300 if skip else 305)
                    and m.get(STATE+0x506,1)==bytes([255 if skip else 17]),"Additional accumulator")
    m.event()

    values = []
    def collect(cpu,owner,*_):
        require(owner==HUNTER,"Feedback receiver")
        values.append((cpu.trace[-1],cpu.getv(0)))
        return 0
    taps = (m.row[19942]+24,m.row[15975]+16)
    put(m,HUNTER,INFO+0x8000)
    put(m,INFO+0x80A4,taps[0])
    put(m,INFO+0x80A8,taps[1])
    for category,stage,mode,selector,owner in product((0,33,34,35,36,37),range(6),(0,512),(0,1),(0,HUNTER)):
        byte(m,HIT+58,category)
        byte(m,HIT+6,stage)
        half(m,HIT+54,mode)
        byte(m,HIT+101,7)
        byte(m,HIT+103,selector)
        put(m,HIT+104,owner)
        put(m,HIT+48,8)
        values.clear()
        m.call(21194,GEOMETRY,HIT,stubs=dict.fromkeys(taps,collect))
        expected = []
        if not selector and owner:
            expected = [(taps[0],0),(taps[1],0)]
            if 34<=category<=36:
                expected.append((taps[1],7))
            if stage==3:
                expected.append((taps[0 if mode else 1],7))
            elif stage==4:
                expected.append((taps[0],10.5))
        require(values==expected,"Two output slots")
    put(m,HUNTER,0)
    m.event()

def check_contact(m,parts,slot=0,factor=1,crit=0,old=0,extra=0):
    """Check contact before the later HP update, including the original observer stack layout."""
    require(not m.events and not m.hp_stores,"Unsubstituted resolver without HP writes")
    require(m.get(HIT+0x8C,9)==u32(DEFENSE)+u32(ACTOR)+b"\1" and m.get(HIT+32,12)==m.get(OUT,12)
            and m.get(STATE+0x480,1)==b"\1" and m.get(STATE+0x484,2)==h16(17)
            and m.get(BASE+0x98C,8)==u32(ACTOR)+u32(DEFENSE),"Two contact records")
    require(m.snap[21199,0x248][0][0]==ZONE and m.get(HIT+0x4C,1)==bytes([crit]),"Zone and critical")
    actual = m.snap[21199,0x1A44][1][1:]
    require(actual==tuple(parts),"Inputs at the merge")
    physical,_,amount = merge(*parts)
    require(m.snap[21199,0x1A64][1][3]==physical,"Rounded physical")
    add = contribution(amount,factor)
    require(m.snap[15955,0][0][:4]==(ACTOR,slot,amount,0),"Forwarded amount")
    r,_,sp,raw = m.snap[15955,0x44]
    require(r[4:9]==(add,STATE+0x4B0,slot,0,ACTOR) and sp==STACK-0x118
            and struct.unpack_from("<I",raw)[0]==HIT and struct.unpack_from("<I",raw,20)[0]==m.row[21199]+0x2218,
            "Pre-store observer inputs")
    require(m.get(STATE+0x4B4+2*slot,2)==h16((old+add)&65535) and m.snap[15955,0x50][0][4]==add
            and m.get(STATE+0x354,4)==f32(77) and m.word(STATE+0x290)&1
            and m.word(STATE+0x298)==min(40000,extra+min(2000,50+20*add)),"Contribution and separate score")
    return add


def arithmetic(m):
    for affinity,seed in product((-100,-35,-1,0,1,35,100),(0,1,34,35,36,99,100,101,134,135,65535)):
        m.event(100,1)
        m.call(19942,HIT,affinity&65535,seed)
        m.resolve()
        crit,factor = ordinary_critical(affinity,seed)
        check_contact(m,(100,1,0.5,1,factor,1,0),crit=crit)
    for power,zone,receive in product((0,1,10,100),(0,1,44,45,46,60,100),(0.5,0.7,1)):
        m.event(power,1,(0,0,zone,0,0,0,0,0))
        m.put(STATE+0x400,f32(receive))
        m.resolve()
        check_contact(m,(power,1,fold(zone,0.01),1,1,1,0),factor=receive)
        require(m.get(HIT+6,1)==bytes([2]),"Shot feedback selector")
    for tag,mode,power in product((0,1,0x8000,0x10000), (0,2), (0,1,100)):
        m.event(power,tag)
        put(m,HIT+60,mode)
        m.resolve()
        expected = {0:1,1:0.5,0x8000:fold(60,0.01),0x10000:fold(45 if mode else 60,0.01)}[tag]
        check_contact(m,(power,1,expected,1,1,1,0))
    for tier,weights,skill,penalty in product(range(7),((100,0),(0,100),(60,40),(50,50)),(0,10),(0,1)):
        m.event(80,32)
        m.put(WEIGHTS,bytes(weights)+(b"\0"+bytes([tier])))
        m.put(STATE+0x7ABC,f32(penalty))
        half(m,PLAYER+0x2FC,skill)
        put(m,HIT+64,16)
        half(m,HIT+72,100)
        m.resolve()
        ratio,chosen = select(*weights,45,60,15*penalty,skill,0)
        def scale(off):
            return struct.unpack("<f",m.get(m.literal(21199,off)+4*tier,4))[0]
        phase = struct.unpack("<f",m.get(m.literal(21199,0x978)+24*tier+8,4))[0]
        weighted = fold(fold(scale(0x974),phase),ratio)
        check_contact(m,(80,1,weighted,1,1,1,fold(30,scale(0x97C))))
        feedback = 4 if weighted>=single(0.66) else 3 if weighted>=single(0.45) else 2 if weighted>=0.25 else 0
        require(m.get(HIT+6,1)==bytes([feedback]),"Sharpness-weighted feedback")
    for mask,mode in product((16,32,512,64,128,0x2F0,0x8010,0x200010),range(7)):
        m.event(10,1)
        put(m,HIT+64,mask)
        half(m,HIT+72,90)
        byte(m,STATE+0x7ACC,mode)
        m.resolve()
        expected = 0
        for key,value in zip((16,32,512,64,128),(30,20,10,40,5)):
            if mask&key and not mask&0x208000:
                expected = single(expected+fold(adjust(value,key,mode)*90,0.01))
        check_contact(m,(10,1,0.5,1,1,1,expected))
    for kind,affinity in product(range(6,22),(-100,0,100)):
        m.event(20,1)
        byte(m,PLAYER+0x1C0,kind)
        m.call(19942,HIT,affinity&65535,0)
        put(m,HIT+64,16)
        half(m,HIT+72,100)
        half(m,PLAYER+0x2FC,261)
        m.resolve()
        crit,factor = ordinary_critical(affinity,0)
        expected = fold(30,element_factor(kind)) if affinity>0 else 30
        check_contact(m,(20,1,0.5,1,factor,1,expected),crit=crit)
    for flags,category,amount in ((1,29,-10),(0,29,-10),(0x800001,0,0),(0x401,0,5)):
        m.event(10,flags)
        byte(m,HIT+58,category)
        m.resolve()
        require(m.snap[15955,0][0][2]==amount&0xFFFFFFFF and m.get(STATE+0x4B4,2)==h16(amount&65535)
                and ((21199,0x1A44) in m.snap)==(flags==0x401),"Signed and skipped paths")
    m.event()

def commits(m):
    for key,quest,hp in product((1,7),(0,820,821,822),(18,50,51,1000)):
        m.event()
        m.set_actor(key,quest)
        put(m,STATE+0x3E8,hp)
        m.resolve()
        check_contact(m,(100,1,0.5,1,1,1,0))
        restore = hp<=50 and key==1 and quest==821
        stop = hp<=50 and not restore
        m.commit(stop)
        expected = list(hp_writes(hp,-50,1000,1000,0))+([1] if restore else [])
        require([v for _,v in m.hp_stores]==expected and m.word(STATE+0x3E8)==expected[-1] and
                m.get(STATE+0x426,2)==h16(int(stop)) and
                m.word(m.word(ACTOR)+0x148) in m.trace and len(m.events)==int(stop),"Outer HP setter")
    for slot,blocked,modify in product(range(8),(0,1),(0,1)):
        m.event(slot=slot,col=(slot+3)%8)
        if slot!=5:
            put(m,STATE+0x460,ZONE+64)
        byte(m,STATE+0x41D,blocked<<slot)
        byte(m,STATE+0x7E71,modify)
        m.resolve()
        check_contact(m,(100,1,0.5,1,1,1,0),slot)
        m.commit()
        expected = [500]*8
        if not blocked:
            expected[slot] -= 66 if modify else 50
        require(m.word(STATE+0x3E8)==950 and
                all(m.get(STATE+0x430+k*6,2)==h16(v) for k,v in enumerate(expected)) and
                m.get(STATE+0x4B4+2*slot,2)==h16(50),"Separate part and HP amounts")
    for mask in (0,1,2,3):
        m.event()
        for i,(hp,n) in enumerate(((13,0),(12,1),(13,0),(16,1),(13,0))):
            half(m,DEFENSE+8,n)
            half(m,HIT+0x38,hp*2)
            half(m,HIT+52,i+1)
            m.resolve()
            require(m.snap[15955,68][0][4]==hp and m.word(STATE+0x3E8)==1000,"Accumulated hit")
        amounts = struct.unpack("<8h",m.get(STATE+0x4B4,16))
        require(amounts==(39,28,0,0,0,0,0,0) and m.get(STATE+0x484,10)==struct.pack("<5H",1,2,3,4,5),
                "Five contributions on one synthetic actor")
        byte(m,STATE+0x1D9,mask&1)
        byte(m,STATE+0x1CA,14 if mask&2 else 0)
        m.commit()
        require(m.word(STATE+0x3E8)==1000-(total(amounts) if mask==1 else 0)
                and len(m.hp_stores)==(3 if mask==1 else 0),"Aggregate or early return")
    m.put(INFO+0x800C,f32(1.5))
    for count,threshold,slot in product((0,13,14),(49,50,51),(0,7)):
        start = STATE+0x42E+slot*6
        for setting in range(4):
            m.event(slot=slot)
            half(m,INFO+0x4000+10*slot,201)
            byte(m,start,count)
            half(m,start+2,threshold)
            put(m,QUEST+0xAD60,(setting&1)*2048)
            put(m,QUEST+0xAD64,(setting>>1)*2048)
            m.resolve()
            m.commit(True)
            allow = not setting&(1 if m.reg=="jpn" else 2)
            next_count = min(count+1,14) if threshold<=50 and allow else count
            require(m.get(start,1)==bytes([next_count]) and m.word(STATE+0x3E8)==950 and
                    m.get(start+2,2)==h16(301 if threshold<=50 else 1) and
                    m.get(STATE+0x428,2)==h16(1<<slot if threshold<=50 else 0) and
                    (m.row[16393] in m.trace)==(threshold<=50),"Threshold reload and quest gate")
    for o in (0xAD60,0xAD64):
        put(m,QUEST+o,0)
    m.event()

def partitions(m):
    m.event()
    for i in range(3):
        byte(m,STATE+0x414+i,7-i)
        require(m.call(16044,ACTOR,i)==INFO+0x8000+32*(7-i),"Definition scale index")
    for group,k in product((0,9,10,11),range(256)):
        byte(m,STATE+0x1CA,group)
        byte(m,STATE+0x1CB,k)
        require(m.call(16345,ACTOR)==(group==10 and k==105),"Special action")
        require(m.call(15902,ACTOR)==(group==10 and k in (123,125,126,127,128,129,131,132,133,134)),
                "Other action exclusions")
    for n in range(256):
        put(m,STATE+0x5F8,n)
        byte(m,STATE+0x557,n)
        require(m.call(16098,ACTOR)==bool(n&64) and m.call(15803,ACTOR)==bool(n),"Two separate exclusions")
    m.event()
    zones = INFO+0x6000
    m.put(zones,bytes([1,2,3,4,5,6,255]))
    for key,status,control,all_zones,match in product((1,24,83,110,111),range(6),(0,8192),(0,1),(-1,0,1,2,3,4)):
        put(m,EXTRA+56,zones if match>=0 else 0)
        byte(m,STATE+0x1C0,key)
        byte(m,STATE+0x1C8,status)
        put(m,STATE+0x5F8,control)
        m.put(STATE+0x14B,bytes([int(match!=1)*4,int(match!=2)*5]))
        byte(m,STATE+0x5F5,int(match!=3)*6)
        expected = bool(key==1 and status in (0,3,4) and control and (all_zones or match not in (0,4)))
        require(m.call(16068,ACTOR,all_zones)==expected,"Scene, room and selector exception")
    put(m,EXTRA+56,0)
    for selectors,(first,second) in product(((126,127),(126,255),(255,127),(255,255)),
                                            ((11,17),(17,11),(0,2),(9,0),(49,50),(50,49))):
        m.event()
        put(m,PARAM+8,zones)
        m.put(zones,bytes([126,127]))
        m.put(INFO+0x4000,h16(200)+h16(3)+bytes(selectors))
        half(m,STATE+0x4C4,first)
        half(m,STATE+0x4D4,second)
        half(m,STATE+0x432,50)
        m.commit(True)
        values = [v for k,v in zip(selectors,(first,second)) if k!=255]
        decrement = max(values) if values and all(values) else 0
        require(m.get(STATE+0x432,2)==h16(max(1,50-decrement)) and not m.hp_stores and
                m.get(STATE+0x42B,1)==bytes([0 if decrement>=50 else 255]),"Two selective contributions")
    for remaining in (49,50,51):
        m.event()
        put(m,PARAM+8,zones)
        m.put(zones,bytes([126,127]))
        m.put(INFO+0x4000,h16(200)+h16(3)+bytes([126,127]))
        half(m,STATE+0x432,remaining)
        m.resolve()
        m.commit(True)
        require(m.word(STATE+0x3E8)==950 and
                m.get(STATE+0x426,2)==h16(14 if remaining<=50 else 0) and
                m.get(STATE+0x42F,1)==bytes([int(remaining<=50)]) and
                m.get(STATE+0x432,2)==h16(0 if remaining<=50 else 1),
                "Secondary part transition and reaction request")
    m.event()

def integrated(m):
    for x in (1,2,3):
        m.event(124)
        m.snap.clear()
        put(m,STATE+0x3E8,18)
        put(m,HIT+0x80,OFFENSE)
        put(m,STATE+0x574,DEFENSE)
        half(m,OFFENSE+40,65535)
        half(m,DEFENSE+44,65535)
        m.put(GEOMETRY+0x24,shape(1,x))
        m.put(GEOMETRY+0x2034,shape(1,0))
        result = m.call(21208,GEOMETRY,HIT,ACTOR)
        hit = x<=2
        require(result==(0 if hit else 0xFFFFFFFF) and not m.events and not m.hp_stores
                and m.word(STATE+0x4B4)==(62 if hit else 0) and m.word(HIT+0x90)==(ACTOR if hit else 0)
                and ((15955,68) in m.snap)==hit,"Full contact up to the ledger")
        if hit:
            r,_,_,raw = m.snap[15955,68]
            require(r[4:9]==(62,STATE+0x4B0,0,0,ACTOR) and struct.unpack_from("<I",raw)[0]==HIT
                    and struct.unpack_from("<I",raw,20)[0]==m.row[21199]+0x2218,"Observed inside pair")
        m.commit(hit)
        require([v for _,v in m.hp_stores]==([-44,0,0] if hit else []) and
                m.get(STATE+0x426,2)==h16(int(hit)) and m.word(STATE+0x3E8)==(0 if hit else 18),
                "Overkill, upper and lower bounds")
        m.call(16295,ACTOR)
        require(not any(m.get(STATE+0x4B4,16)) and m.get(STATE+0x484,2)==h16(17 if hit else 0),
                "Separate cleanup and identity")
    m.event()
    for k in range(2):
        half(m,HIT+52,17+k)
        m.resolve()
        check_contact(m,(100,1,0.5,1,1,1,0),old=k*50,extra=k*1050)
    require(m.get(STATE+0x484,4)==h16(17)+h16(18),"Two event identities")


def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Resolve(images[reg],reg,rows[reg])
        helpers(m)
        arithmetic(m)
        commits(m)
        partitions(m)
        integrated(m)
        for i,n in ((15953,170),(21199,566),(19942,125),(21208,3),(16295,3)):
            require(m.summary.pop(i)==n,"Shared resolver sample count")
        require(prior is None or prior==m.summary,"Resolver sample count")
        prior = m.summary
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
