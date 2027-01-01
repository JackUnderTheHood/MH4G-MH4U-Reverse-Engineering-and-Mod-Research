"""Replay the large and small quest placement tables through the same actor consumer."""
from __future__ import annotations

import itertools

from actor_probes import jump, load_word
from entry_checks import recover, targets
from native_index import require
from bounded_cpu import Batch
from replay_native import ARENA, STACK, u32, h16
from scoring_probes import O, S, zero
from selection_probes import floats
from stock_flow import REGIONS, BASE, TEXT_END, decode_arm

QUEST = ARENA+0x20000
SESSION = ARENA+0x40000
CTX = ARENA+0x50000
RESOURCE = ARENA+0x58000
PACKET = ARENA+0x59000
TABLE = ARENA+0x60000
DATA = ARENA+0x70000
META = ARENA+0x100000
DEST = ARENA+0x130000
OWN = {1073,13437,13476,13505,13508,13553,13555,13742,13772,13834,14053,14054,15943,16188,16328,16401}


def callsites(image,end,dest):
    # In a little-endian A32 BL the last byte includes the condition and link type.
    return [a for p in range(3,end-BASE,4) if image[p]==235
            and ((a:=BASE+p-3)+8+4*(load_word(image,a)&0xFFFFFF)-dest)%0x4000000==0]


def lookup(images):
    import quest_probes
    q = quest_probes.lookup(images)
    found = recover(images,{14054:(0x68,0x188),14053:(0xD8,28),15943:(0,0x22C),
                13553:(0,0x1C8),13555:(0,0x278),13437:(0,0xE4),13505:(0,0xE4),
                13834:(0,0xB8),13508:(0,0x74),16328:(0,0xE4)})
    import native_index as ni
    addr = next(int(x[2],16) for x in ni.lines(ni.STRUCTURE,"inventory") if x[0]=="J12-16188")
    probe = images["jpn"][addr-BASE:addr-BASE+36]
    for reg,row in found.items():
        image = images[reg]
        jp = reg=="jpn"
        twins = []
        p = -1
        while (p:=image.find(probe,p+1))>=0:
            pc = p+BASE+60
            if not p%4 and decode_arm(pc,load_word(image,pc))==(row[13505],False):
                twins.append(p+BASE)
        require(len(twins)==1,"Placement wrapper ambiguity")
        row[16188] = twins[0]
        for k in (1066,1075):
            row[k] = q[reg][k]
        targets(image,row,((14054,0x2C,1073),(14054,0x8C,1075),(14054,0xD4,13555),(14054,0x1D0,13484),
                (14053,0x68 if jp else 0x64,1066),(14053,0x88 if jp else 0x84,1075),
                (14053,0x160 if jp else 0x168,13883),(14053,0x3E0 if jp else 0x3D0,13585),
                (14053,0x45C if jp else 0x44C,16401),(13553,0x28,13508),(13553,0x38,13834),
                (13553,0xDC,13585),(13555,0x90,13437),(13555,0xF8,13437),
                (13555,0x16C,13895),(13555,0x21C,13895),(13555,0x24C,13742),
                (13437,0x10,13476),(13437,0x8C,13742),(15943,0x13C,13895),
                (15943,0xF4,16328),(16328,0x90,13772),(16328,0xD8,13505),
                (13505,32,13772),(16188,36,13480),(16328,0x3C,13480)))
        end = TEXT_END[REGIONS.index(reg)]
        small,large = [callsites(image,end,row[k]) for k in (14054,14053)]
        require(len(small)==2 and len(large)==3 and small[0]-large[-1]==72 and
                max(large)-min(large)<=268 and jump(image,small[0]-32)==row[13883] and
                jump(image,small[0]-112)==row[16401],"Quest caller cluster")
        pc = row[16188]+60
        require(decode_arm(pc,load_word(image,pc))==(row[13505],False),"Indexed placement tail")
    return found


class Placement(Batch):
    """Mapped program pages are read-only. Supply a fresh session and watch service boundaries."""

    def __init__(self,image,reg,row):
        super().__init__(image,reg)
        self.row,self.image,self.jp = row,image,reg=="jpn"
        self.quest_at = 0xD480 if self.jp else 0xDC88
        self.flags = 0xAD60 if self.jp else 0xAD64
        self.which = 0xAD4C if self.jp else 0xAD50
        self.map_at = 0xD9C4 if self.jp else 0xE1CC
        self.pool = self.lit(13555,0x278)
        self.roster = self.lit(14054,0x1F0)
        self.session = self.lit(13555,0x27C)
        self.scene = self.lit(13505,0xE8)
        require(self.roster==self.lit(14053,0x4BC if self.jp else 0x4A8)==
                self.lit(13553,0x1D0)==self.lit(15943,0x230) and
                self.session==self.lit(13553,0x1C8)==self.lit(15943,0x22C)==self.lit(13505,0xE4)
                ==self.lit(13437,0xE4) and self.scene==self.lit(13772,0x60 if self.jp else 0x58)
                ==self.lit(13437,0xEC) and self.lit(13834,0xB0)==0xAD0C and
                self.lit(13834,0xB4)==10000,"Manager roots and spawn key fence")
        for ptr in (self.pool,self.roster,self.session,self.scene,self.lit(13480,20),
                    self.lit(13476,0x88),self.lit(13508,0x74)):
            length = 0x4000 if ptr==self.pool else 4
            require(self.end<=ptr<=0x1180000-length,"Data outside the supplied guest")
            for page in range(ptr&~4095,(ptr+length+4095)&~4095,4096):
                if not any(start<=page<=end for start,end,_ in self.uc.mem_regions()):
                    self.uc.mem_map(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.bind(self.roster,SESSION)
        self.bind(self.session,QUEST)
        self.bind(self.scene,CTX)
        self.bind(self.lit(13480,20),TABLE)
        self.bind(self.lit(13476,0x88),CTX)
        self.bind(self.lit(13508,0x74),0)
        self.cleanup = self.call(14053,0x470 if self.jp else 0x460)
        self.reset()
        self.recorded = None
        self.service = {row[13895]:zero,self.call(13476,0x38):zero,row[13484]:zero,
                        self.call(13555,0x1F4):zero,self.call(15943,0x184):zero,
                        self.call(15943,0x1A0):zero,self.call(15943,0x1E8):zero,
                        self.call(15943,0x1F8):zero,self.cleanup:zero}

    def call(self,i,n):
        return jump(self.image,self.row[i]+n)

    def lit(self,i,n):
        return load_word(self.image,self.row[i]+n)

    def reset(self):
        self.put(O+0xE28,u32(S))
        self.put(S,bytes(0x8200))
        self.put(QUEST,bytes(0x10000))
        self.put(CTX+0xC8C,u32(1))
        self.put(QUEST+self.quest_at,u32(RESOURCE))
        self.put(RESOURCE+100,u32(DATA))
        self.put(QUEST+self.which,u32(0x4E2))
        for n in range(5):
            self.put(QUEST+0xAC90+n*16,u32(0xFFFFFFFF))
        self.put(QUEST+0xAD0C,bytes(4))
        self.clear_pool()

    def clear_pool(self):
        self.uc.mem_write(self.pool,bytes(16384))

    def invoke(self,i,*args,admit=False,stack=()):
        self.recorded = None
        def factory(cpu,r0,key,packet,identity):
            require(r0==SESSION and STACK-256<=packet<=STACK-32 and
                    self.recorded is None,"Factory input")
            self.recorded = (key,self.get(packet,32),identity,packet-STACK)
            return O if admit else 0
        self.budget = 300000 if i==14054 else 15000
        return self.run(i,self.row[i],*args,stack=stack,stubs={**self.service,self.row[13585]:factory})

    def enter(self,kind,key,packet):
        require(len(packet)==32,"Wrong placement size")
        # Two sentinel bytes ask a side service to select another parameter.
        side = self.call(15943,0xA0)
        if packet[7] in (20,21):
            self.service[side] = zero
        self.put(PACKET,packet)
        self.put(S+0x1C0,bytes([kind,0,0,0])+h16(key))
        self.put(S+0x198,b"\xBB"*32)
        try:
            self.invoke(15943,O,PACKET)
        finally:
            self.service.pop(side,None)
        require(self.get(S+0x14C,1)==packet[1:2] and self.get(S+0x1A8,12)==packet[20:] and
                self.get(S+0x797E,2)==packet[3:4]+packet[2:3] and self.get(S+0x79BA,1)==packet[:1],
                "Actor placement")
        return self.get(S+0x198,12)


def fixture(kind,room,style=0,index=0):
    xyz = floats(100+index,-3.125,33.5+index)
    return u32(kind)+u32(0x56)+bytes([8,room,style,2,3,4,5,6])+xyz+u32(4)+u32(5)+u32(6)


def large(m):
    row = DATA+0x1000
    for wave,lane,kind,admit in itertools.product(range(3),range(2),(12,13,14,15,16,17),(0,1)):
        m.reset()
        m.put(DATA+0x28,u32(0x80))
        m.put(DATA+0x34,bytes(range(40)))
        m.put(QUEST+0xAD0E,bytes([wave]))
        for g in range(wave):
            m.put(DATA+0x80+4*g,u32(0x100+g*128))
            m.put(DATA+0x100+g*128,fixture(23,3)+u32(0xFFFFFFFF))
        m.put(QUEST+m.flags+4+12,u32(1)+h16(kind))
        src = fixture(kind,4)
        m.put(row,src)
        m.invoke(14053,QUEST,row,lane,admit=admit)
        k,packet,tag,off = m.recorded
        number = 10*wave+lane
        slot = wave+lane
        dest = QUEST+0xAC90+16*slot
        require((k,tag,off)==(kind,number,-104 if m.jp else -96) and
                packet==bytes([number+50 if 13<=kind<=16 else 8])+src[9:],"Large packet")
        if admit:
            require(m.word(dest)==number and m.get(dest+4,3)==h16(kind)+b"\x56" and
                    m.word(dest+8)==row and not m.word(dest+12) and
                    m.get(QUEST+0xACE0+slot*8,8)==bytes(range(slot*8,slot*8+8)) and
                    m.get(S+0x7980,1)==b"\1" and m.invoke(13834,QUEST,tag)==dest,"Large registration")
            require(m.enter(kind,tag,packet)==src[16:28],"Large transfer")
        else:
            require(m.word(dest)==0xFFFFFFFF and not m.word(dest+4) and not m.word(dest+8)
                    and not m.word(dest+12) and m.events[-1][0]==m.cleanup,"Rejected large row")


def phase(m,rows,which):
    m.reset()
    m.put(DATA+0x2C,u32(0x40))
    m.put(DATA+0x40+4*which,u32(0xA0))
    m.put(DATA+0xA0,u32(0x200)+u32(0x300)+u32(0))
    m.put(DATA+0x200,b"".join(rows[:1])+u32(0xFFFFFFFF))
    m.put(DATA+0x300,b"".join(rows[1:])+u32(0xFFFFFFFF))
    m.put(QUEST+0xAD0C,bytes([which]))
    m.put(QUEST+m.flags+4+24,u32(1)+h16(51))
    return [DATA+0x200]+[DATA+0x300+40*i for i in range(len(rows)-1)]


def small(m):
    for which,style,mode in itertools.product(range(3),range(1,7),(0,1)):
        rows = [fixture(51,4,style,1),fixture(52,2,1,3)]
        ptrs = phase(m,rows,which)
        m.invoke(14054,QUEST,which,mode)
        require(m.word(QUEST+0x9858+4*which)==2 and m.events[-1][0]==m.row[13484],
                "Small row count")
        for i,(pos,src) in enumerate(zip(ptrs,rows)):
            kind = 51+i
            tag = 10000+100*which+i
            loc = QUEST+0x8058+which*2048+i*16
            r = m.pool+128*i
            typ = src[10]
            require(m.word(loc)==tag and m.get(loc+4,3)==h16(kind)+b"\x56" and
                    m.word(loc+8)==pos and m.word(loc+12)==r and m.get(r+13,1)==bytes([2 if not i else 255])
                    and m.get(r+24,2)==h16(tag) and m.invoke(13834,QUEST,tag)==loc,"Registered slot")
            require(m.get(r+8,1)==bytes([1 if typ==3 else 5 if typ==4 else 0]) and
                    m.get(r+14,1)==bytes([5 if which and not mode else 0]),"Small entry states")
            m.invoke(13553,SESSION,r,admit=mode)
            k,packet,identity,off = m.recorded
            require((k,identity,off)==(kind,tag,-56) and packet[:6]==src[8:14] and
                    packet[7:]==src[15:] and m.get(r+76,1)==bytes([mode]),"Scheduled payload")
            require(m.enter(kind,tag,packet)==src[16:28],"Small transfer")
            m.put(QUEST+0xAD0C,b"\3")
            require(not m.invoke(13834,QUEST,tag),"Closed phase")
            m.put(QUEST+0xAD0C,bytes([which]))


def endpoints(m):
    for which in (0,1,2,3,127,128,255):
        m.put(QUEST+0xAD0C,bytes([which]))
        require(m.invoke(13742,QUEST)==(which if which<128 else 0xFFFFFF00+which),"Signed phase")
        m.invoke(16401,O,which)
        require(m.get(S+0x7980,1)==bytes([which]),"Published subindex")
    for mode,old in itertools.product((0,1,2),(0,1,5,255)):
        m.reset()
        p = PACKET+128
        m.put(p,bytes([old])*128)
        m.invoke(13476,SESSION,p)
        require(not m.word(p+4) and not m.get(p,1)[0] and not m.get(p+76,1)[0]
                and m.get(p+1,1)==bytes([old]),"Partial row reset")
        m.put(QUEST+0xAD0C,bytes([mode]))
        m.invoke(13437,SESSION,p,51,6)
        require(m.get(p,4)==bytes([1,old,51,0]) and m.get(p+10,4)==b"\6\xff\xfe\xff"
                and m.get(p+24,4)==h16(61000+old)+b"\xff\xff" and m.get(p+33,1)==bytes([mode])
                and m.get(p+44,12)==floats(1)+b"\xff"*8,"Initial spawn record")
        m.put(p+48,u32(300))
        m.invoke(13508,SESSION,p,mode)
        require(m.word(p+48)==(0xFFFFFFFF if mode==1 else 300) and m.get(p+21,1)==b"\xff",
                "Queue reset mode")
    for i,style in itertools.product((0,1,127),(1,3,4)):
        m.reset()
        for j in range(i):
            m.uc.mem_write(m.pool+j*128,b"\1")
        m.put(PACKET,fixture(51,3,style)[8:])
        ptr = m.invoke(13555,SESSION,51,PACKET,10071,stack=(0,))
        require(ptr==m.pool+128*i,"Pool capacity")
        if ptr:
            require(m.get(ptr+24,2)==h16(10071) and m.get(ptr+10,1)==b"\3","Row identity")
    for n in range(3):
        m.reset()
        m.put(DATA+44,u32(0x40))
        m.put(DATA+64+4*n,u32(0x100+16*n))
        require(m.invoke(1073,RESOURCE,n)==DATA+0x100+16*n,"Nested phase offset")
    m.reset()
    m.put(QUEST+0xAD0C,b"\1")
    m.put(QUEST+0xAC90,u32(9999))
    m.put(QUEST+0x8858,u32(10000))
    m.put(QUEST+0x985C,u32(1))
    for k,p in [(9998,0),(9999,QUEST+0xAC90),(10000,QUEST+0x8858),(10001,0)]:
        require(m.invoke(13834,QUEST,k)==p,"Key boundary")


def indexed(m):
    m.reset()
    for scene,area,code in itertools.product((1,13),(0,1,2,5,6),(0,1,2)):
        m.put(CTX+0xC8C,u32(scene))
        m.put(QUEST+m.map_at+4*area,bytes([9+area]))
        m.put(QUEST+m.map_at+4*area-5,bytes([code]))
        expect = area if not area or scene!=13 else 9 if area>=6 or area!=1 and code==1 else 9+area
        require(m.invoke(13772,QUEST,area)==expect,"Scene thirteen room remap")
    m.reset()
    table = META+0x100
    areas = META+0x200
    values = META+0x300
    defaults = META+0x400
    m.put(TABLE+12,u32(TABLE+512))
    m.put(TABLE+512,u32(META))
    m.put(S+0x1C0,b"\3")
    m.put(S+0x14B,b"\1")
    m.put(META+0x40,u32(table)+u32(defaults))
    m.put(table,b"\1\0\0\0"+u32(areas)+b"\xff")
    m.put(areas,b"\2\3\0\0"+u32(values)+bytes(8)+b"\xff")
    m.put(values,floats(*range(9)))
    m.put(defaults+8,u32(defaults+16))
    m.put(defaults+16,b"\1\0\0\0"+u32(defaults+64)+b"\xff")
    m.put(defaults+64,b"\2\2\0\xff")
    for scene,room in itertools.product((1,2),(2,4)):
        m.put(CTX+0xC8C,u32(scene))
        for i in range(3):
            expect = floats(3*i,3*i+1,3*i+2,0) if (scene,room)==(1,2) else bytes(16)
            for entry,args in ((13505,(SESSION,META)),(16188,(O,))):
                m.put(DEST,b"\xcc"*16)
                m.invoke(entry,*args,room*256+i,DEST)
                require(m.get(DEST,16)==expect,"Indexed coordinates and fourth lane")
    m.put(CTX+0xC8C,u32(1))
    for scene,room in itertools.product((1,2),(2,4)):
        m.put(S+0x14B,bytes([scene]))
        m.put(DEST,b"\xcc"*16)
        valid = scene==1 and room==2
        require(m.invoke(16328,O,room,DEST)==int(valid) and
                m.get(DEST,12)==(floats(6,7,8) if valid else b"\xcc"*12),"Default slot pair")
        for style in (0,7):
            packet = fixture(3,room,style)[8:]
            got = m.enter(3,3,packet)
            require(got==(floats(6,7,8) if valid and style==7 else packet[8:20]),"Mode seven override")


def exercise(image,reg,row):
    m = Placement(image,reg,row)
    for f in (large,small,endpoints,indexed):
        f(m)
    require(set(m.summary)==OWN,"Placement entry coverage")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Placement call counts")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
