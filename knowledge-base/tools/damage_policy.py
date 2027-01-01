"""Compare stock CPU contacts with the six v1.2.8 damage observers in isolated ARM guests."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

from damage_math import ordinary_critical
from linked_model import Guest,HEAP,FRAME,profiles
from native_index import require
from replay_native import u32,h16
import resolver_probes as rp
from resolver_probes import ACTOR,HIT,GEOMETRY,STATE,DEFENSE,OFFENSE,ZONE,HUNTER,PLAYER,half,byte,put,shape
from verify_ports import images

CONTACT = FRAME+24
OUT = HEAP+0x1A000
SHELL,MON,MONSTER,OWNER,SHOOTER,SESSION,ROSTER = (HEAP+i*0x2000 for i in range(1,8))
EVENT = SHELL+0x168
READ = {1:"5Read8EmRh",2:"6Read16EmRt",4:"6Read32EmRm"}
KEYS = {
    "jpn":(0xBCFD98,0xBD49E0,0x90B7E4,0xBD1E04),
    "usa":(0xBE9DC0,0xBEEA08,0x921F80,0xBEBE2C),
    "eur":(0xBE9E10,0xBEEA58,0x921FB8,0xBEBE7C),
}
GAME = (0xF976B8,0xF98F08,0x106C3F4,0xE4F8F8,0xE47C08,0xE4D628,0xE4CDD8,0xE4D8C8,0xE4D158)
WEST = (0xFB6B7C,0xFB83E8,0x108BB8C,0xE6FEFC,0xE6815C,0xE6DC2C,0xE6D3DC,0xE6DECC,0xE6D75C)
POINT = struct.pack("<3f",2,-7,9)
TAKE = "_ZN13SharedAdapter10TakeDamageERNS_11DamageEventE"


class Display(Guest):
    """Use original contact, ledger and dequeue routines. Reads see only the local fixtures."""
    def __init__(self,receipt,data):
        super().__init__(receipt,data)
        self.keys = KEYS[self.region]
        self.game = GAME if self.region=="jpn" else WEST
        for p in self.game[:3]:
            self.page(p)
        self.deny = self.toggle = None
        self.generation = self.state("captureGeneration",4)
        self.head = self.state("pendingHead",4)
        self.depth = self.state("pendingCount",4)
        self.pending = self.state("pending",3072)
        self.mode8 = self.find(lambda n:n.endswith("L16ReadMode8ContactEmmm"))
        self.column = self.find(lambda n:n.endswith("L7HitZoneEmmb"))
        self.layout = self.find(lambda n:"IndependentOverlay6Layout" in n)
        self.take_pc = self.find(TAKE)
        for size,label in READ.items():
            pc = self.find("_ZN18CTRPluginFramework7Process"+label,False)
            self.delegate(pc,lambda m,addr,dst,*_,size=size:m.read_fixture(addr,dst,size))
        for k in ("Lock","Unlock"):
            self.delegate(self.find("LightLock_"+k,False),lambda *_:0)
        self.put(self.generation,u32(1))
        for name in ("HunterBarrels","SiegeDamage","GreatDesertSiege","Hitzone","Critical","ElementHitzone"):
            self.feature(name,True)

    def read_fixture(self,p,out,n):
        if self.deny==p:
            return 0
        self.put(out,self.get(p,n))
        if self.toggle==p:
            self.put(self.generation,u32(3))
        return 1

    def state(self,key,n):
        return self.find(lambda s:s.endswith("L"+str(len(key))+key+"E"),size=n)

    def feature(self,name,enabled):
        self.put(self.state("read"+name,1),bytes([enabled]))

    def take(self):
        if not self.run(self.take_pc,OUT):
            return None
        return struct.unpack("<IIBBBB5I",self.get(OUT,32))

    def replay(self,contact,r,save):
        frame = CONTACT if contact else FRAME
        name = "SharedDamageContactPolicy" if contact else "SharedDamageReplayPolicy"
        self.put(frame,bytes(8)+struct.pack("<13I",*r[:13])+bytes(8)+save)
        self.run(self.find(name),frame,0)
        require(self.word(frame+64)==self.keys[0 if contact else 2]+4,"Continuation address")
        return self.word(frame+8+(12 if contact else 4))


class Trace(rp.Resolve):
    def _visit(self,uc,pc,size,arg):
        if pc in self.captures and self.captures[pc] in ((21199,0x1AC),(15955,68)):
            self.memory[pc] = {p:self.get(p,n) for p,n in (
                (HIT,0x100),(ACTOR,0xF00),(STATE,0x600),(HUNTER,0x110),(ZONE,10))}
        super()._visit(uc,pc,size,arg)

def strike(v,flags=1,power=124,columns=(45,60,50,30,20,10,40,5),affinity=0,seed=0,mode=0):
    v.memory = {}
    v.snap.clear()
    v.event(power,flags,columns)
    put(v,STATE+0x3E8,18)
    put(v,HIT+60,mode)
    put(v,HIT+0x80,OFFENSE)
    put(v,STATE+0x574,DEFENSE)
    half(v,OFFENSE+40,65535)
    half(v,DEFENSE+44,65535)
    if affinity:
        v.call(19942,HIT,affinity&65535,seed)
    v.put(GEOMETRY+0x24,shape(1,1))
    v.put(GEOMETRY+0x2034,shape(1,0))
    result = v.call(21208,GEOMETRY,HIT,ACTOR)
    return result

def transfer(m,v):
    for contact,k in ((True,(21199,0x1AC)),(False,(15955,68))):
        pc = v.row[k[0]]+k[1]
        require(pc==m.keys[0 if contact else 2],"Regional hook placement")
        for p,data in v.memory[pc].items():
            m.put(p,data)
        r,_,_,save = v.snap[k]
        expected = STATE if contact else m.word(r[0]+4,2)
        require(m.replay(contact,r,save)==expected,"Displaced load")
    return m.take()

def emitter(m,subtype=2,area=1,seat=1,primary=True,kind="siege",mode=0):
    session,roster,local,hunter,monster,siege,barrel,_,_ = m.game
    m.put(SHELL,bytes(0x400))
    m.put(ROSTER+0xA98,bytes(16))
    m.put(EVENT+32,POINT)
    put(m,session,SESSION)
    put(m,roster,ROSTER)
    put(m,local,OWNER if primary else 0)
    put(m,OWNER,hunter)
    put(m,OWNER+0xE30,SHOOTER)
    put(m,ROSTER+0xA98+seat*4,OWNER)
    byte(m,SHOOTER+9,area)
    byte(m,SHOOTER+0x33,seat)
    byte(m,SESSION+0x2F,seat)
    byte(m,SESSION+90,mode)
    put(m,SESSION+0xC8C,6)
    put(m,SESSION+0xC90,area)
    put(m,MON,monster)
    put(m,MON+0xE28,MONSTER)
    byte(m,MONSTER+0x1C0,46)
    put(m,SHELL,barrel if kind=="barrel" else siege)
    obj = 3 if kind=="barrel" else 22
    put(m,SHELL+0xFC,obj<<16|subtype<<8)
    byte(m,SHELL+0x130,area)
    put(m,SHELL+0x134,OWNER if kind=="siege" else 0)
    byte(m,SHELL+0x138,0 if kind=="siege" else 3)
    byte(m,SHELL+0x139,3 if kind=="stage" else 0)
    put(m,EVENT+12,SHELL)
    byte(m,EVENT+16,2)
    put(m,EVENT+0x30,1)
    half(m,EVENT+0x34,44)
    half(m,EVENT+0x38,70)
    put(m,EVENT+0x3C,0x2001)
    byte(m,EVENT+0x66,8)
    byte(m,EVENT+0x67,0 if kind=="siege" else 2)
    put(m,EVENT+0x68,OWNER if kind=="siege" else SHELL)
    byte(m,EVENT+0x7C,2 if kind=="stage" else 0)
    put(m,EVENT+0x90,MON)
    byte(m,EVENT+0x94,1)
    return obj<<24 | subtype<<16 | 44


def mode8(m):
    m.run(m.mode8,OUT,EVENT,MON,MONSTER)
    return m.word(OUT),m.word(OUT+4),m.get(OUT+8,16)


def queue(m,*,kind=1,amount=17,contact=True,change=None,slot=0,delta=0,caller=True):
    """Replay two stack-relative participants in a single synthetic pairing."""
    if contact:
        byte(m,EVENT+0x66,kind)
        saved = bytearray(256)
        struct.pack_into("<II",saved,0xD0,EVENT,MON)
        struct.pack_into("<I",saved,0xFC,m.keys[1])
        r = [0]*13
        r[4],r[7] = EVENT,MON
        require(m.replay(True,r,bytes(saved))==MONSTER,"Captured victim state")
    if change:
        change()
    saved = bytearray(256)
    struct.pack_into("<I",saved,0,EVENT)
    struct.pack_into("<I",saved,20,m.keys[3] if caller else m.keys[3]+4)
    struct.pack_into("<I",saved,100,ZONE)
    base = MONSTER+0x4B0
    r = [base+2*slot+delta,0,0,0,amount,base,slot,0,MON]+[0]*4
    require(m.replay(False,r,bytes(saved))==0,"Zero test ledger")


def layout(m,age=0,lane=0,kind=0):
    m.run(m.layout,OUT+64,OUT,lane,age,stack=(0,0,kind))
    return struct.unpack("<III5f",m.get(OUT+64,32))


def palette(m,hit):
    n,amount,color,_,_,x,y,glow = layout(m)
    value,zone,style = hit[:3]
    small = style in (0,10,11) and (zone==255 or zone<45)
    rgb = 0xFFFFFF if small else 0x00D7FF
    if style in (1,4,5,6,7,8,9):
        rgb = 0x328CFF
    rgb = {2:0xFF8BD0,3:0x5AE870,11:0xFF8AB5,12:0xFFD683}.get(style,rgb)
    require(n==hit[6] and amount==value and color==0xFF000000|rgb and x==y==(1 if small else 1.25)
            and glow=={10:1,11:-1}.get(style,0),"Initial label appearance")
    return color


def check_emitter(m,out):
    zones = (37,44,45,61,36,19,32,50)
    m.put(ZONE,bytes(zones))
    for kind,subtype in product(("siege","stage","barrel"),range(256)):
        identity = emitter(m,subtype,kind=kind)
        good = (subtype<12 and subtype!=1) if kind=="siege" else (
            subtype in (8,9) if kind=="stage" else subtype in (0,1,2,12,16))
        got = mode8(m)
        require(got==((0 if kind=="stage" else SHOOTER,identity,POINT+u32(1)) if good else (0,0,bytes(16))),
                "Mode 8 source family")
        out[kind] += good
        if good or subtype<17:
            queue(m,kind=8)
            hit = m.take()
            require(bool(hit)==good,"Mode 8 join")
            if hit:
                require(hit[:6]==(17,45 if kind=="siege" and subtype in (2,11) else 255,4,0,0,0)
                        and hit[6] and hit[-1]==1,"Mode 8 identity")
                palette(m,hit)
    for subtype,area,seat,primary in product((0,2,3,4,11),(0,1,2,3,4,13,22),range(4),(0,1)):
        identity = emitter(m,subtype,area,seat,primary)
        owner,key,_ = mode8(m)
        expected = primary or (2<=subtype<=4 and seat==area)
        require((owner,key)==((SHOOTER,identity) if expected else (0,0)),"Primary or fallback test")
        if primary:
            out["primary_owner"] += 1
        elif 2<=subtype<=4:
            out["fallback_match" if expected else "fallback_miss"] += 1
    for primary in (False,True):
        emitter(m,primary=primary)
        require(mode8(m)[0]==SHOOTER,"Positive fallback control")
        for p in (EVENT+12,EVENT+16,SHELL,SHELL+252,EVENT+60,EVENT+56,EVENT+0x67,EVENT+0x7C,EVENT+0x68,
                  SHELL+0x134,SHELL+0x138,SHELL+0x139,SESSION+90,SHELL+0x130,OWNER+0xE30,SHOOTER+9,
                  MON+0xE28,EVENT+0x90,EVENT+0x94,EVENT+52,EVENT+32,EVENT+36,EVENT+40):
            m.deny = p
            require(mode8(m)[1]==0,"Missing common mode 8 input")
        m.deny = None
        for p,value in ((EVENT+32,0x7FC00000),(EVENT+36,0xFF800000),(EVENT+40,0x7F800000),
                        (EVENT+56,0x8000),(EVENT+56,0),(EVENT+60,0x2003)):
            old = m.get(p,4)
            put(m,p,value)
            require(mode8(m)[1]==0,"Bad coordinate, flags or power")
            m.put(p,old)
        for p in (EVENT+32,EVENT+52,EVENT+0x94):
            old = m.get(p,4)
            queue(m,kind=8,change=lambda:put(m,p,0))
            m.put(p,old)
            require(m.take() is None,"Retired or mismatched contact")
        emitter(m,mode=1,primary=primary)
        require(mode8(m)[1]==0,"Session mode")
    emitter(m,primary=False)
    for p in (SESSION+0xC8C,SESSION+0xC90,MON,MONSTER+0x1C0,ROSTER+0xA9C):
        m.deny = p
        require(mode8(m)[1]==0,"Missing fallback input")
    m.deny = None
    for primary,seat,member,selection in product((0,1),range(4),range(4),range(4)):
        emitter(m,2,seat,seat,primary)
        byte(m,SESSION+0x2F,selection)
        byte(m,SHOOTER+0x33,member)
        require(mode8(m)[0]==SHOOTER,"Roster, selection and membership are distinct inputs")
        if selection!=member:
            out["mismatched_primary" if primary else "mismatched_fallback"] += 1
        byte(m,SHELL+0x130,seat+1)
        require(mode8(m)[1]==0,"Contradictory shell area")
    emitter(m,primary=False)
    m.feature("GreatDesertSiege",False)
    require(mode8(m)[1]==0,"Feature switch")
    m.feature("GreatDesertSiege",True)


def check_capacity(m,out):
    emitter(m)
    put(m,SHELL,0)
    m.put(ZONE,bytes([40,32,45,26,11,60,40,10]))
    for key in (dict(amount=0),dict(amount=0xFFFFFFFF),dict(amount=32768),dict(slot=8),
                dict(delta=2),dict(caller=False)):
        queue(m,**key)
        require(m.take() is None,"Ledger gate")
    queue(m,contact=False)
    require(m.take()[5]==1,"Wrong caller left this key untouched")
    queue(m,contact=False)
    hit = m.take()
    require(hit[:7]==(17,45,0,0,0,0,0) and not hit[-1],"Unjoined positive hunter contribution")
    queue(m,amount=32767,slot=7)
    hit = m.take()
    require(hit[:6]==(32767,45,0,0,0,1) and hit[6] and hit[-1],"Last allowed amount and slot")
    m.deny = ZONE+2
    queue(m)
    require(m.take()[1]==255,"Missing hitzone")
    m.deny = None
    m.toggle = ZONE+2
    queue(m)
    require(m.take() is None,"Stale generation")
    m.toggle = None
    require(m.word(m.generation)==3,"Toggle visited")
    put(m,m.generation,4)
    queue(m)
    require(m.take() is None,"Inactive capture")
    put(m,m.generation,5)
    head = m.word(m.head)
    for i in range(129):
        queue(m,amount=i+1,contact=False)
    require(m.word(m.depth)==128,"Queue capacity")
    layer = OUT+0x100
    room = m.find("_ZN18IndependentOverlay5Layer7HasRoomEm")
    admit = m.find("_ZN18IndependentOverlay5Layer5AdmitERKN13SharedAdapter11DamageEventEm")
    clear = m.find("_ZN18IndependentOverlay5Layer5ClearEv")
    now = 0xFFFFFF00
    for amount in range(1,65):
        require(m.run(room,layer,now) and m.take()[0]==amount and m.run(admit,layer,OUT,now),"First label pool")
    require(not m.run(room,layer,now) and not m.run(admit,layer,OUT,now) and m.word(m.depth)==64,
            "Two different capacities")
    for i in range(64):
        queue(m,amount=130+i,contact=False)
    require(m.word(m.depth)==128 and not m.run(room,layer,(now+1099)&0xFFFFFFFF) and
            m.run(room,layer,(now+1100)&0xFFFFFFFF),"Wrap and age limit")
    for value in (0,32768):
        put(m,OUT,value)
        require(not m.run(admit,layer,OUT,0),"Reject invalid label")
    for i in range(2):
        for j in range(64):
            require(m.take()[0]==65+j+65*i and m.run(admit,layer,OUT,1000),"Second label pool")
        require(not m.run(room,layer,1000),"Full layer")
        m.run(clear,layer)
        require(m.run(room,layer,1000),"Explicit clear")
    require(m.take() is None and m.word(m.head)==(head+192)%128,"FIFO across wrap")
    out.update(attempted=193,dequeued=192)
    for style,zone in product(range(13),(0,44,45,46,100,255)):
        m.put(OUT,struct.pack("<IIB",177,zone,style)+bytes(23))
        palette(m,(177,zone,style,0,0,0,0))
    for lane,age in product(range(64),(0,549,550,769,770,935,1099)):
        m.put(OUT,struct.pack("<IIB",12345,44,10)+bytes(23))
        n,value,rgba,x,y,sx,sy,g = layout(m,age,lane)
        alpha = (255*(1100-age)+165)//330 if age>=770 else 255
        require(value==12345 and rgba>>24==alpha and sx==sy==1 and abs(g-max(0,1-age/550))<1e-6
                and x==200-(0,38,-38,76,-76,114,-114,152)[lane%4+4*(lane//32)]
                and abs(y-(120-(-10,-34,14,-58,38,-82,62,-106)[lane//4%8]-max(0,age-770)*24/330))<2e-5,
                "Fixed label, alpha and highlight")
        out["fixed_layouts"] += 1


def check_transfer(m,v,out):
    require(v.row[21208]+0x72C==m.keys[1] and v.row[21199]+0x2218==m.keys[3],"Two caller addresses")
    out["overkill"] = 0
    for flags,mode in ((1,0),(0,0),(32,0),(33,0),(0x8000,0),(0x10000,2),(0x10000,0),(0x8001,0),(0x10001,2)):
        for z,(affinity,seed) in product((44,45,46,50,100,110,150,160),((0,0),(-35,34),(35,34),(35,35))):
            column = {1:2,32:0,33:0,0x8000:1,0x8001:1,0x10000:0 if mode else 1,0x10001:0}.get(flags)
            row = [37,42,58,30,20,10,40,5]
            if column is not None:
                row[column] = z
            result = strike(v,flags,124,tuple(row),affinity,seed,mode)
            require(not result and not v.events and not v.hp_stores,"Stock contact")
            crit,_ = ordinary_critical(affinity,seed)
            r,_,sp,raw = v.snap[15955,68]
            require(v.snap[21199,0x1AC][2]==sp+24 and v.get(HIT+0x4C,1)==bytes([crit]),"Shared frame")
            if column in (0,1):
                require(raw[148]==column,"Physical column")
            hit = transfer(m,v)
            zone = 255 if z>100 or column is None else z
            require(hit[:6]==(r[4],zone,{0:0,1:11,2:10}[crit],0,0,1) and hit[6] and hit[-1] and
                    struct.pack("<3I",*hit[7:10])==v.memory[m.keys[0]][HIT][32:44],"Same source and impact")
            color = palette(m,hit)
            if flags==1 and z==45 and not crit:
                require(color==0xFF00D7FF,"Shot boundary")
                out["shot_boundary"] += 1
            if flags==1 and z==50 and affinity==0:
                v.commit(True)
                require(hit[0]==62 and [n for _,n in v.hp_stores]==[-44,0,0],"Contribution versus HP")
                out["overkill"] += 1
            out["stock_contacts"] += 1
            out["above_limit"] += z>100 and column is not None


def check_styles(m,out):
    m.put(ZONE,bytes((44,50,36,18,29,40,51,62)))
    for vt,kind,subtype,style in (
            (7,28,2,5),(7,28,3,1),(7,28,6,0),(8,11,6,1),(8,11,7,0),(6,3,222,1),
            (6,3,223,5),(6,3,228,5),(6,3,229,0),(6,3,237,1),(6,3,238,5),(6,3,239,0),
            (6,3,14,4),(6,3,15,4),(5,22,9,4),(5,22,8,0)):
        for i,mask in enumerate((16,32,512,64,128,48,0,0x8010,0x200010,0x20000010)):
            emitter(m)
            put(m,SHELL,m.game[vt])
            put(m,SHELL+252,kind<<16|subtype<<8)
            put(m,EVENT+64,mask)
            byte(m,EVENT+76,2)
            queue(m)
            hit = m.take()
            s = (i+5 if i<5 else 1) if style==5 else style or 10
            zone = 36 if not style else (18+11*i if style==5 and i<5 else 255)
            require(hit[:3]==(17,zone,s) and hit[5]==(not style) and hit[6],"Explosion or ordinary styling")
            palette(m,hit)
            out["style_cases"] += 1
    emitter(m)
    byte(m,EVENT+0x66,2)
    put(m,EVENT+0x30,33)
    put(m,OUT+100,ZONE)
    byte(m,OUT+148,1)
    for kind,cut_only,channel in product((1,2,4,8),(0,1),(0,1,2)):
        byte(m,EVENT+0x66,kind)
        byte(m,OUT+148,channel)
        expected = 36 if not cut_only and kind not in (1,4) else (44,50,255)[channel]
        require(m.run(m.column,OUT,EVENT,cut_only)==expected,"Mixed flags by reader")
    for name in ("Critical","Hitzone"):
        emitter(m)
        byte(m,EVENT+0x4C,2)
        m.feature(name,False)
        queue(m)
        hit = m.take()
        require(hit[1:3]==((36,0) if name=="Critical" else (255,10)),"Independent capture switches")
        m.feature(name,True)



def check_adjustment(v,out):
    """Keep the adjustment nonzero. Include a negative sum before the unsigned conversion."""
    for slot,extra,affinity,seed in product((0,1),(0,15),(-70,-20,0,35),(0,24,25,44,45,59,60,79,80,99,100,199)):
        v.memory = {}
        v.event(100,1)
        v.call(19942,HIT,affinity&65535,seed)
        byte(v,rp.BASE+0xA1F,1)
        byte(v,rp.BASE+0xA20,slot)
        half(v,PLAYER+0x2FC,82 if extra else 0)
        v.resolve()
        roll = seed%100
        threshold = (45,25)[slot]+extra
        code = 1 if roll<threshold else 2 if roll<((threshold+affinity)&65535) else 0
        if not affinity:
            code = 0
        require(not v.events and v.get(HIT+76,1)==bytes([code]) and
                v.snap[21199,0x1A44][1][5]==(1,0.75,1.25)[code],"Adjustment branch")
        out["adjusted_critical"] += 1

def survey(programs,guests):
    rows = rp.lookup(programs)
    results = {}
    for pin,blob in guests:
        m = Display(pin,blob)
        v = Trace(programs[m.region],m.region,rows[m.region])
        out = Counter()
        check_adjustment(v,out)
        check_transfer(m,v,out)
        check_emitter(m,out)
        check_capacity(m,out)
        check_styles(m,out)
        out["linked_calls"] = m.calls
        results[m.region+"-"+m.build] = dict(out)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),"Profile differences")
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
