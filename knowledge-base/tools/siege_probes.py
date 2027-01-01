"""Separate a session room from the player slot used to look up a hunter."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from bounded_cpu import Batch
from entry_checks import recover,targets
from geometry_probes import ACTOR,STATE,GEOMETRY,f32
from hitzone_probes import half
from native_index import require
from quest_probes import lookup as quests
from replay_native import ARENA,h16,u32,RETURN
from roster_probes import HUNTER,PLAYER,PLAYERS,SESSION,put,byte
from stock_flow import REGIONS,BASE,decode_arm,TEXT_END

SHELL = ARENA+0x100000
PACKET = ARENA+0x104000
OWNER = ARENA+0x110000
RESOURCE = ARENA+0x130000
FLAGS = ARENA+0x140000


def lookup(images):
    rows = quests(images)
    extra = recover(images,{13945:(0x30,0xA4),12949:(0,0x8C),17051:(0,0x20),16506:(0,0x24),
                           19110:(0,0x2C),22458:(0,0xD0)})
    for reg,row in rows.items():
        im = images[reg]
        row.update(extra[reg])
        targets(im,row,((13945,0x3C,1067),(13945,0x7C,1494),(13945,0x94,19091),(13945,0xA8,24315),
                (13945,0xF8,21760),(13945,0x120,21760),(13945,0x148,21760),
                (13945,0x1B8,3637),(1494,0x1C,13823),(1494,48,13822),(1494,68,13960),
                (1494,0x78,1493),(1494,0x128,1493),(19091,0x3C,24319),
                (12949,0x48,12873),(12949,0x128,12873),(12949,0x164,12873),
                (12873,0x508,"allocate"),(12873,0x51C,22458),(12873,0x180,12557),
                (22458,8,17055),(22458,0x2C,17053),(17055,8,14247),(17055,0x3C,19948),
                (17055,0x44,21064),(14247,4,12263),(19948,4,19949),(21064,4,19949),(21064,0x3C,21203)))
        require(load_word(im,row[12873]+28+4*22)==row[12873]+0x500,"Shell case")
        # Locate the only direct call. The session writes use different registers in the two layouts.
        writes = []
        end = TEXT_END[REGIONS.index(reg)]
        at = 0
        while True:
            at = im.find(bytes([0xEB]),at+1,end-BASE)
            if at<0:
                break
            pc = BASE+at-3
            if at%4==3 and decode_arm(pc,load_word(im,pc))==(row[13945],True):
                writes.append(pc-12)
        row["start"], = writes
    return rows


class Shell(Batch):
    def __init__(self,image,reg,row):
        super().__init__(image,reg)
        self.row = row
        self.session = None
        self.region = reg
        def literal(i,k):
            return load_word(image,row[i]+k)
        self.literal = literal
        root = literal(13945,0x250)
        require(all(literal(i,k)==root for i,k in ((12949,0x170),(19110,0x2C),(17051,0x20),
            (16506,36),(19091,0x98),(24319,0x60),(24315,0x88))),"Shared session root")
        for p,x in ((root,SESSION),(literal(13945,0x25C),PLAYERS),(literal(13945,0x258),FLAGS),
                    (literal(13945,0x260),FLAGS),(literal(1494,0x134),OWNER),
                    (literal(12873,0xB94),GEOMETRY),(literal(21064,0x50),GEOMETRY)):
            self.bind(p,x)
        vec = literal(22458,0xD4)
        require(vec==literal(17055,0xCC)==literal(14247,0x9C) and
                BASE+len(image)<=vec-256 and vec+512<=0x1200000,"Constructor vectors")
        lo = (vec-256)&~4095
        self.uc.mem_map(lo,((vec+512+4095)&~4095)-lo,self.lib.UC_PROT_READ)
        put(self,HUNTER+0xE30,PLAYER)
        put(self,ACTOR+0xE28,STATE)
        put(self,PLAYERS+0xAA8,4)
        byte(self,PLAYER+0x33,2)
        byte(self,SESSION+0x2F,2)
        self.launches = []
        self.ok = True
        self.stubs_for_service = {row["allocate"]:self.allocate,row[12557]:self.register}
        self.link = 0xD480 if reg=="jpn" else 0xDC88
        self.indicator = 0xD52B if reg=="jpn" else 0xDD33
        self.number = 0xAD4C if reg=="jpn" else 0xAD50
        self.table = literal(13945,0x254)
        put(self,OWNER+self.link,RESOURCE)
        put(self,RESOURCE+100,RESOURCE+256)
        put(self,RESOURCE+256,512)

    def allocate(self,m,size,align,*args):
        require((size,align)==(656,16),"Shell allocation")
        p = SHELL+1024*len(self.launches)
        self.put(p,b"\xAA"*660)
        return p if self.ok else 0

    def register(self,m,manager,group,shell,_):
        require(manager==GEOMETRY and group==18 and self.get(shell+656,4)==b"\xAA"*4,"Registration")
        self.launches.append(shell)
        return 0

    def call(self,i,*args,stubs=None):
        return self.run(i,self.row[i],*args,stubs=self.stubs_for_service if stubs is None else stubs)

    def _visit(self,uc,pc,size,arg):
        super()._visit(uc,pc,size,arg)
        if self.session:
            if pc==self.row["start"]:
                for i,value in self.session:
                    uc.reg_write(self.regs[i],value)
            elif pc==self.row["start"]+52:
                uc.reg_write(self.a.UC_ARM_REG_PC,RETURN)

    def publish(self):
        jp = self.region=="jpn"
        self.session = [(6,RESOURCE+768),(4 if jp else 5,OWNER),
                        (8 if jp else 7,OWNER+0xAD1A),(10 if jp else 9,self.literal(13945,0x250))]
        try:
            self.run("publish",self.row["start"])
        finally:
            self.session = None
        return self.word(SESSION+0xC90)

def initialize(m):
    for fill in (0,0xAA,0xFF):
        for i in (12263,14247,19949,19948,21064,17055,22458):
            m.put(SHELL,bytes([fill])*660)
            m.put(PACKET,u32(HUNTER)+bytes([0,4,0,9,1]))
            require(m.call(i,SHELL,PACKET)==SHELL and not m.events and
                    m.get(SHELL+656,4)==bytes([fill])*4,"Constructor destination")
            if i in (12263,14247,17055,22458):
                require(m.get(SHELL+20,4)==f32(1) and m.word(SHELL+24)==0,"Common base")
            if i in (14247,17055,22458):
                require(m.word(SHELL+52)==0xFFFFFFFF and
                        m.get(SHELL+56,4)==h16(4)+h16(3) and m.get(SHELL+96,12)==f32(1)*3,
                        "Spatial defaults")
            if i in (19949,19948,21064):
                require(m.get(SHELL+4,5)==bytes([0,0,255,0,0]) and
                        m.get(SHELL+20,4)==f32(1) and m.word(SHELL+12)==0,"Shared contact base")
            if i in (19948,17055,22458):
                p = SHELL+(0 if i==19948 else 0x168)
                require(m.get(p+52,2)==h16(65535) and m.get(p+124,1)==bytes([255]) and
                        not any(m.get(p+0x88,14)),"Embedded event defaults")
            if i in (21064,17055,22458):
                p = SHELL+(0 if i==21064 else 0x200)
                require(m.get(p+64,42)==bytes([0,fill])+h16(65535)*20,"Embedded target history")
            if i==17055:
                require(m.get(SHELL+0x134,7)==bytes(5)+bytes([255,255]) and
                        m.get(SHELL+0xFC,2)==bytes([1,0]),"Carrier defaults")
            if i==22458:
                require(m.word(SHELL)==m.literal(22458,0xD0) and m.get(SHELL+0xFD,1)==bytes([4]) and
                        m.get(SHELL+0x130,2)==bytes([9,3]),"Specific carrier defaults")
        m.put(PACKET,bytes([fill])*44)
        m.call(21203,GEOMETRY,PACKET)
        require(m.get(PACKET,44)==bytes([0,fill])+h16(65535)*20+bytes([fill])*2,"Cursor and twenty IDs")
    for source,tag in product((0,HUNTER),(0,1,2,3,255,256)):
        m.call(17053,SHELL,source,tag)
        require(m.get(SHELL+0x134,6)==u32(source)+bytes([tag&255])*2,"Owner and two tags")


def launch(m):
    for slot,area in product(range(4),(0,1,2,3,4,8,11,255)):
        m.put(PLAYERS+0xA98,bytes(16))
        put(m,PLAYERS+0xA98+4*slot,HUNTER)
        byte(m,PLAYER+9,area)
        put(m,SESSION+0xC90,area)
        require(m.call(19091,PLAYERS)==HUNTER,"Player identity independent of area")
        for k in range(5):
            require(m.call(19110,PLAYERS,k)==(HUNTER if k==slot else 0),"Roster index")
        m.launches.clear()
        m.call(12949,GEOMETRY,HUNTER,4,0)
        require(m.launches==[SHELL] and m.get(SHELL+0x130,1)==bytes([area]) and
                m.word(SHELL+0x134)==HUNTER and m.get(SHELL+0x138,2)==bytes(2),
                "Room byte from hunter through request and constructor")
        byte(m,STATE+0x14C,area)
        for which in (area,area+1,slot):
            put(m,SESSION+0xC90,which)
            require(m.call(17051,SHELL)==int(area==which) and m.call(16506,ACTOR)==int(area==which),
                    "Shell and monster equality")
    byte(m,PLAYER+9,11)
    for stage,code,ok in product(range(23),(0,1,2,3,4,8,9,10,11,255),(0,1)):
        m.ok = ok
        m.launches.clear()
        put(m,SESSION+0xC8C,stage|0x100)
        m.call(12949,GEOMETRY,HUNTER,code,2)
        subtype,count = (code,1) if code else {6:(0,1),10:(5,2),19:(5,2),12:(6,3),
                                     14:(7,1),21:(7,1)}.get(stage,(0,0))
        require(len(m.launches)==count*ok and len(m.events)==count*(1+ok),"Dispatch counts")
        for index,p in enumerate(m.launches):
            require(m.get(p+0xFD,2)==bytes([subtype,22]) and m.get(p+0x130,1)==bytes([11])
                    and m.get(p+0x26C,1)==bytes([2 if code==10 else index]),"Stage fan-out")
    for key,ok in product((22,60,61,255,0xFFFFFFFF),(0,1)):
        m.launches.clear()
        m.ok = ok
        result = m.call(12873,GEOMETRY,key,PACKET)
        require(result==(SHELL if ok and key==22 else 0) and len(m.events)==(1+ok if key==22 else 0),
                "Factory dispatch and null returns")
    m.ok = True

def intros(m):
    # Exercise each dispatched code and a changing native bit bank.
    flagbase = FLAGS+(0xCA0C if m.region=="jpn" else 0xCA10)
    for fill in (0,255):
        m.put(flagbase,bytes([fill])*320)
        for k in range(112):
            result = m.call(1493,FLAGS,k)
            mapped = 1<=k<=64 or 101<=k<=109
            require(result==int(bool(fill and mapped)) and (m.row[21760] in m.trace)==mapped,
                    "Mapped and missing intro codes")
        special = (701,715,801,821,901,904,1001,1015,1024)
        for stage,k in product((1,16,17,18,19,20),(1,555,1000,1002,1003,11001,60004,65535,*special)):
            high = k in (1,11001,60004,65535)
            selected = k==1002 or (not fill and (17<=stage<=19 or k in special))
            require(m.call(1494,FLAGS,stage,k)==int(not high and selected),"Intro and room filter")
    m.put(flagbase,bytes(320))


def distribution(m,stage,slot):
    p = m.word(m.table+12*stage+4*slot)
    values = []
    if p:
        for k in range(64):
            amount,area = struct.unpack("<bB",m.get(p+2*k,2))
            if amount==-1:
                return values
            require(amount>=0,"Signed room weight")
            values.extend([area]*amount)
        raise ValueError("Room selector has no terminator")
    return values


def rooms(m):
    m.put(PLAYERS+0xA98,bytes(16))
    put(m,PLAYERS+0xA9C,HUNTER)
    byte(m,PLAYER+9,77)
    put(m,OWNER+m.number,555)
    half(m,RESOURCE+768+32,555)
    for i in range(4):
        byte(m,PLAYER+0x33,i)
        for selector in range(4):
            byte(m,SESSION+0x2F,selector)
            require(m.call(19091,PLAYERS)==(HUNTER if i==selector else 0),"Session player selector")
    byte(m,PLAYER+0x33,2)
    byte(m,SESSION+0x2F,2)
    cases = 0
    for stage,mode,skill in product(range(23),range(3),(0,26)):
        byte(m,RESOURCE+256+140,mode)
        byte(m,RESOURCE+768+36,stage)
        byte(m,PLAYER+0x2F8,skill)
        bonus = distribution(m,stage,1)
        key = 2 if mode==2 else int(bool(skill))
        choices = distribution(m,stage,key) if mode==2 or mode==1 and stage not in (17,18,19) else []
        for seed in (1,2,13,411,65535):
            half(m,SESSION+32,seed)
            value = m.call(13945,OWNER)
            used = int.from_bytes(m.get(SESSION+32,2),"little")
            expected = choices[used%len(choices)] if choices else 0
            require(value==expected and (m.row[3637] in m.trace)==bool(choices)
                    and m.get(OWNER+m.indicator,1)==bytes([int(bool(bonus and bonus[0]==value))]),
                    "Room lookup and secondary marker")
            if choices:
                cases += 1
    require(cases>0,"Missing room selections")
    byte(m,RESOURCE+256+140,2)
    byte(m,RESOURCE+768+36,6)
    bank = FLAGS+(0xCA0C if m.region=="jpn" else 0xCA10)
    for number,bit in ((2607,1410),(2619,1412),(1009,1413)):
        put(m,OWNER+m.number,number)
        for select in (0,1):
            put(m,bank+4*(bit//32),select<<(bit%32))
            require(m.call(13945,OWNER)==1-select,"Mode two special quest veto")
        put(m,bank+4*(bit//32),0)
    put(m,OWNER+m.number,555)
    for stage in range(23):
        byte(m,RESOURCE+768+36,stage)
        for flag in (0,1):
            byte(m,SESSION+0xD72,flag)
            byte(m,SESSION+0xD74,13)
            for mode in range(3):
                byte(m,RESOURCE+256+140,mode)
                half(m,SESSION+32,61)
                value = m.call(13945,OWNER)
                half(m,SESSION+32,61)
                require(m.publish()==value and m.word(SESSION+0xC8C)==stage
                        and m.get(OWNER+0xAD1A,2)==bytes([stage,value]) and
                        (not flag or value==13),"Bounded publication of the selected area")
    put(m,OWNER+m.link,0)
    byte(m,SESSION+0xD72,0)
    require(m.call(13945,OWNER)==0,"Null resource")


def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Shell(images[reg],reg,rows[reg])
        initialize(m)
        launch(m)
        intros(m)
        rooms(m)
        for i,n in ((19110,160),(16506,96),("publish",138)):
            require(m.summary.pop(i)==n,"Related and internal calls")
        require(prior is None or m.summary==prior,"Region test count")
        prior = m.summary
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
