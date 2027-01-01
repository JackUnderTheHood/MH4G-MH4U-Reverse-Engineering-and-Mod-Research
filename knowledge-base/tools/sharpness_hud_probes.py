"""Tier animations and the adjoining weapon gauge in the original battle HUD."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,f32,const,zero
from replay_native import ARENA,u32,h16
from weapon_hud_probes import (Weapon,ACT,BODY,WORK,CAM,VIEW,ITEMS,TABLE,HANDS,NODES,TICK,TRIGGER,
                                byte,word,mask,node,handle,lookup as weapons)

STARTS = (19356,19519,19618,19621,19791,20129,20262)
AUDIO = ARENA+0x100000


def lookup(images):
    rows = weapons(images)
    source = recover(images,{19884:(0,400)})
    for reg,r in rows.items():
        r[19884] = source[reg][19884]
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(19884,16,24319),(19884,36,24314),(19884,72,24318),(19884,316,4210),
                      (19884,400,19330),(19884,432,21158),(19884,460,19330)])
        r["scene"] = val(19884,520)
        require(r["profile"]==val(20129,0x350),"Shared animation profile")
        targets(im,r,[(20177,0xb14,24515),(20177,0xb24,20129),(20177,0xb38,20135),
                      (20177,0xb74,18870),(20177,0xb80,18884),(20177,0xb8c,18872),
                      (20177,0xba0,18872),(20177,0xbb4,20262),(20177,0xc74,18947),
                      (20262,176,20207),(20262,252,18947)])
        targets(im,r,[(20129,o,j)for o,j in ((44,24511),(68,19621),(128,19356),(140,19644),
                      (152,19791),(164,19644),(196,20094),(284,18921),(300,18936),
                      (348,19618),(396,19519),(520,4366),(600,18884),(612,18872),
                      (728,18869),(740,18872),(780,18947))])
        targets(im,r,[(19356,12,24314),(19356,44,4321),(19618,12,24314),(19519,12,24314),
                      (4366,20,4373),(4366,52,4655)])
        r[21152] = tail(im,r[4655]+100)
        r.update(slots=val(20177,0xf10),colors=val(20177,0xf1c),
                 choices=val(20262,0x140),sound=val(20129,0x340),track=val(20129,0x344),
                 system=val(19356,60))
        require(r["widgets"]==val(20262,0x118) and r["hud"]==val(20262,0x12c)==val(20129,0x31c)
                and r["layout"]==val(20262,0x128) and r["camera"]==val(20129,0x324)
                and r["window"]==val(20129,0x32c) and r["tick"]==val(20129,0x338)==val(20177,0xf18),
                "Shared roots for the two HUD consumers")
    return rows

class Gauge(Weapon):
    def __init__(self,*args):
        super().__init__(*args)
        self.ring = self.r["window"]
        self.globals(sound=AUDIO)
        self.pair(self.ring+28,10)
        for i in range(3):
            self.pair(self.base+0x25c+8*(11+i),11+i)
        self.channels = self.stubs_for(18947,18869,18870,18872,18884,18936,18921,20207,20094,4366)

def thresholds(m):
    for v,w in product((-32768,-1,12,32767),(0,-400,100)):
        mask(m,WORK+228,v)
        mask(m,WORK+230,w)
        for i,expected in enumerate((v,w)):
            require(m.call(19621,ACT,i)==expected&0xffffffff,"Two signed panel percentages")
    for kind in range(16):
        byte(m,BODY+49,kind)
        ranged = kind in (4,5,6,15)
        for flags in range(8):
            word(m,WORK+232,flags)
            require(m.call(19519,ACT)==int(ranged and flags&4!=0),"Ranged cue mask")
        for tag,flags in product((10,11,12,13),(0,64,128)):
            m.put(BODY+448,bytes([tag,flags]))
            require(m.call(19356,ACT)==int(ranged and tag in (11,12) and flags==64),
                    "Ranged group and equipment mask")
        for cls,i in product((3,4,5),range(64)):
            byte(m,BODY+0x371,cls)
            mask(m,BODY+0x372,i)
            codes = (1,2,3,42,43,45,46) if ranged else (21,22,30,40,41,51) if kind==9 else ()
            require(m.call(19618,ACT)==int(cls==4 and i in codes),"Panel restart actions")
            require(m.call(19791,ACT)==int(cls==4 and i in (26,37,38,39,40,41,44)),
                    "Independent alternate action list")

def palette(m):
    m.reset()
    r = m.r
    require(m.get(r["colors"],7)==bytes((2,1,0,0,0,0,0))
            and struct.unpack("<6I",m.get(r["choices"],24))==(1,11,1,12,1,13),
            "Seven tier selectors and three actual node numbers")
    for p in (0,1,2,3,255):
        m.bind(m.hud+168,p)
        for sel,available,active in product(range(4),range(2),range(8)):
            for j in range(3):
                word(m,node(11+j)+88,0x8a if j&1 else 10)
                word(m,handle(11+j)+12,TRIGGER+32*j if active>>j&1 else 0)
            m.put(TRIGGER,bytes(96))
            m.bind(m.base+16,ITEMS+4 if available else 0)
            def position(cpu,a,b,c,d):
                out = -20 if p==1 else -34 if p==2 else 0
                require((a,b,c,d)==(ITEMS+4,3,20,11) and m.get(cpu.stack(),16)==f32(-41+out,-2,0,0)
                        and m.get(cpu.stack(1),16)==f32(out,0,0,0),"Wystone count and text displacement")
            m.call(20262,sel,stubs={**m.channels,r[20207]:position},allow=((NODES,2048),(TRIGGER,96)))
            require(len(m.events_of(20207))==available,"Optional layout")
            refresh = []
            for j in range(3):
                require(m.word(node(11+j)+88)==10+128*(sel==j),"Only one icon matches")
                if active>>j&1:
                    require(m.get(TRIGGER+32*j+18,1)==bytes([3]),"Mark linked node")
                else:
                    refresh.append(handle(11+j))
            require([b for a,b,c,d in m.events_of(18947)]==refresh,"Request update only for unlinked nodes")
    m.bind(m.base+16,ITEMS+4)


def set_camera(m,tag):
    byte(m,CAM+0x1050,tag)
    byte(m,CAM+0x1054,1)
    byte(m,CAM+0x1055,1)


def controls(m):
    m.reset()
    m.bind(m.r["track"]+4,0)
    for tag,capability,action,percent in product((0,1,2,3,255),range(2),(1,26,27,40),(-25,0,25,60,100,150)):
        set_camera(m,tag)
        mask(m,BODY+0x372,action)
        m.put(BODY+448,bytes([11,64*capability]))
        mask(m,WORK+228,percent)
        mask(m,WORK+230,100-percent)
        m.bind(m.hud+644,0)
        m.put(node(10)+16,f32(99))
        calls = []
        def weapon(cpu,a,b,c,d):
            calls.append((a,b,c,d,cpu.stack()))
        m.call(20129,stubs={**m.channels,m.r[20094]:weapon},allow=((m.hud+644,5),(node(10)+16,4)))
        track = tag in (0,2)
        adjust = tag==1 or (tag==0 and capability)
        flags = [track,0,track,track,adjust]
        require([b for a,b,c,d in m.events_of(18921)]==flags and
                [e[:3] for e in m.events_of(18936)]==[(ITEMS+16+4*j,1,18) for j in range(5)],"Five independent panel states and ordering")
        amount = 100-percent if tag==1 else percent
        require(abs(struct.unpack("<f",m.get(node(10)+16,4))[0]-(0.8*amount-40 if adjust else 99))<0.00003
                and m.get(m.hud+644,4)==f32(20 if track else 0),"Signed percentage and adjoining counter")
        require(calls==([(ACT,0,0xffffffce,1,3 if action==27 else 2)] if tag==0 else [])
                and (m.r[19791] in m.trace)==(tag==0 and action!=27),"Action gate and lower weapon rows")

def signal(m):
    m.reset()
    m.bind(m.r["track"]+4,0)
    set_camera(m,2)
    for live,flags,action,armed,first,second,time in product(range(2),(0,4),(1,10),range(2),
                                                          (0,1),(0,3),(0,0.5,5,20)):
        m.put(AUDIO,bytes(0x1000))
        word(m,ACT+0xdf4+5*4,ITEMS if live else 0)
        word(m,WORK+232,flags)
        byte(m,WORK+0x514,first)
        byte(m,WORK+0x516,second)
        mask(m,BODY+0x372,action)
        m.bind(m.hud+644,int.from_bytes(f32(time),"little"))
        m.bind(m.hud+648,armed)
        m.put(TICK+92,f32(1))
        stubs = {k:v for k,v in m.channels.items() if k!=m.r[4366]}
        m.call(20129,stubs={**stubs,m.r[21152]:zero},allow=((m.hud+644,5),(AUDIO+208,36)))
        reset = action==1 or not (first or second)
        elapsed = time if not reset else 20
        tick = bool(flags and elapsed>0)
        next_value = max(0,elapsed-1) if tick else 20 if elapsed>0 else 0
        cue_request = tick and (reset or not armed)
        held = 1 if tick else 0 if elapsed>0 else armed
        require(m.get(m.hud+644,5)==f32(next_value)+bytes([held]) and (m.r[4366] in m.trace)==cue_request,
                "One cue on a fresh armed interval")
        require((m.word(AUDIO+208+32),m.word(AUDIO+208+16))==((ITEMS,21) if cue_request and live else (0,0))
                and len(m.events_of(21152))==int(cue_request and live),"Selection five and cue 21")

def handoff(m):
    m.globals(scene=VIEW+0x400)
    m.put(TICK+92,f32(0.75))
    limits = (40,100,180,300,370,400,450)
    for i,limit in enumerate(limits):
        m.bind(m.r["slots"]+4*i,TRIGGER+128*i)
        mask(m,TABLE+2*i,limit)

    def tier(x):
        return sum(limit<x for limit in limits)

    def select(cpu,a,b,c,d):
        require(b==BODY+448,"Use the equipped record")
        return TABLE

    for amount,change,kind,started,stones in product((0,40,41,100,181,301,371,401,450),(-50,0,1,60,500),
                                                    (1,9),range(2),range(3)):
        byte(m,BODY+49,kind)
        previous = tier(amount)
        byte(m,WORK+0x293,previous)
        mask(m,WORK+0x294,amount)
        mask(m,WORK+0x296,450)
        m.call(19884,ACT,change&0xffffffff,1,stubs={m.r[24319]:const(1),m.r[4210]:select,
               **m.stubs_for(19330,21158,24318)},allow=((WORK+0x293,5),))
        next_value = max(0,min(450,amount+change))
        color = tier(next_value)
        require(m.get(WORK+0x293,5)==bytes([color])+h16(next_value)+h16(450)
                and not m.events_of(24318),"Update in explicit, unmodified mode")
        messages = [39] if color<previous else [40] if color>previous else []
        if change>0 and next_value==450:
            messages.append(41)
        require(m.events_of(19330)==[(ACT,1,msg,0) for msg in messages]
                and len(m.events_of(21158))==int(color<previous),"Downgrade, upgrade and cap notices")
        m.put(WORK+0x2c0,h16(int(stones>0))+h16(2*int(stones>1)))
        for i in range(7):
            curve = TRIGGER+128*i
            m.put(curve,bytes(128))
            word(m,curve+4,curve+64)
            m.put(curve+64+20,u32(24)+u32(0xffffffff)+u32(0))
            m.put(curve+24,f32(0,24,6,8,2))
            word(m,curve+44,started<<16)
        clocks = {m.r[k] for k in (18870,18884,18872)}
        keep = {p:v for p,v in m.channels.items() if p not in clocks}
        def numeric(cpu,a,b,c,d):
            require((a,b,c,d,cpu.stack())==(ACT,(103,83,69)[stones],99,0,int(color==0)),"Numeric row")
        m.call(20177,stubs={**keep,m.r[20094]:numeric},
               allow=((m.hud+168,3),(m.hud+644,4),(NODES,128*14),(TRIGGER+128*color+8,40)))
        require(len(m.events_of(20094))==int(kind==9) and m.r[20129] not in m.trace,"Lower row request")
        expected = ([18870,18884,18872] if not started else [])+[18872]
        changed = TRIGGER+128*color
        require([p for p in m.trace if p in clocks]==[m.r[k] for k in expected]
                and m.get(changed+32,12)==(f32(8,9.5,2) if started else f32(0,0.75,1))
                and m.word(changed+44)&0x10000,"Initialize a stopped tier or tick an active one")
        target = max(2-color,0)
        require([m.word(node(11+j)+88)&128 for j in range(3)]==[128*(j==target) for j in range(3)],
                "The same work tier selects one of three small icons")

def track(m):
    m.reset()
    m.globals(profile=VIEW+0x800)
    word(m,VIEW+0x900,0x1234)
    word(m,TRIGGER,ITEMS+300)
    byte(m,WORK+0x514,1)
    mask(m,BODY+0x372,10)
    for tag,count,present,active in product((0,1,2,3),(0,5,20),range(2),range(2)):
        set_camera(m,tag)
        m.bind(m.r["track"]+4,TRIGGER if present else 0)
        m.bind(m.hud+644,int.from_bytes(f32(count),"little"))
        word(m,handle(8)+12,0)
        word(m,node(8)+36,0x80+active)
        events = []
        def clock(cpu,a,b,c,d):
            if active:
                require(a==TRIGGER and cpu.bits()==f32(20-count),"Animation time on the active control")
            else:
                require((a,b,c,d,cpu.stack())==(TRIGGER,0x1234,ITEMS+300,1,2) and
                        cpu.bits()+cpu.bits(1)==f32(20-count,1),"Attach and start a track")
            events.append(1)
        word(m,WORK+232,4)
        m.bind(m.hud+648,1)
        m.put(TICK+92,f32(0))
        m.call(20129,stubs={**m.channels,m.r[18884 if active else 18869]:clock},
               allow=((m.hud+644,5),(node(10)+16,4),(node(8)+36,4)))
        selected = present and tag in (0,2)
        require(len(events)==int(selected) and m.word(node(8)+36)==128+int(active or selected)
                and [e[0]for e in m.events_of(18872)]==([TRIGGER] if selected else []),
                "The indicator animation is optional")

def survey(images):
    table = measure(images,lookup,STARTS,Gauge,(thresholds,palette,controls,signal,track))
    for reg,r in lookup(images).items():
        m = Gauge(images[reg],reg,r)
        handoff(m)
        require(m.summary=={19884:540,20177:540},"Count producer and panel calls separately")
    return table
