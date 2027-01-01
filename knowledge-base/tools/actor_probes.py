"""Derive hunter helper addresses again and test their real CPU paths on synthetic actors."""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path
import struct

import native_index as ni
from native_index import ROOT, STRUCTURE, records, require, address
from replay_native import Replay, ARENA, u32, h16
from stock_flow import BASE, REGIONS, TEXT_END, decode_arm

HERE = ROOT/"objects"
ACTOR = ARENA+0x1000
BODY = ARENA+0x13000
WORK = ARENA+0x18000
SESSION = ARENA+0x21000
STATE = ARENA+0x24000
SPANS = {19436:36,19490:40,19523:164,19524:168,19526:292,19651:192,
         19673:184,19736:52,19885:360,20083:684,24314:120,24315:136,24318:96,24319:96}


def load_word(image,pc):
    return struct.unpack_from("<I",image,pc-BASE)[0]


def jump(image,pc):
    pair = decode_arm(pc,load_word(image,pc))
    require(pair and pair[1],"Expected a direct call at "+address(pc))
    return pair[0]


def lookup(inputs):
    """Find the executable stretches between direct calls. No previous pair table is read."""
    jp = inputs["jpn"]
    starts = {k:{} for k in REGIONS}
    spans = {**SPANS,20232:172,20233:180,24316:104,19609:76,19849:92,19850:96}
    twins = {}
    for row in ni.lines(STRUCTURE,"inventory"):
        idx = int(row[0][4:])
        if idx not in spans:
            continue
        pc,n = int(row[2],16),spans[idx]
        if idx in (19609,19849):
            pc += {19609:716,19849:336}[idx]-44
        parts = []
        offset = 0
        for i in range(0,n,4):
            w = load_word(jp,pc+i)
            if w&0x0F000000 == 0x0B000000:
                if i > offset:
                    parts.append((offset,jp[pc-BASE+offset:pc-BASE+i]))
                offset = i+4
        if offset < n:
            parts.append((offset,jp[pc-BASE+offset:pc-BASE+n]))
        at,needle = max(parts,key=lambda pair:len(pair[1]))
        require(len(needle)>=16,"Very short search span")
        for side,reg in enumerate(REGIONS):
            im = inputs[reg]
            matches = set()
            i = im.find(needle,at,TEXT_END[side]-BASE)
            while i>=0:
                pos = i-at
                if (pos%4 == 0 and pos+n<=TEXT_END[side]-BASE
                        and all(im[pos+k:pos+k+len(s)] == s for k,s in parts)):
                    matches.add(pos+BASE)
                i = im.find(needle,i+1,TEXT_END[side]-BASE)
            if idx == 24316:
                require(len(matches) == 2,"Expected two copies of the same selector")
                twins[reg] = matches
                continue
            require(len(matches) == 1 and (reg != "jpn" or pc in matches),f"Non-unique {idx} in {reg}")
            starts[reg][idx] = matches.pop()
    for reg in REGIONS:
        t = starts[reg]
        im = inputs[reg]
        t[19306] = jump(im,t.pop(20232)+104)
        t[24316] = jump(im,t.pop(19609)+44)
        require({t[19306],t[24316]} == twins[reg] and t[19306] == jump(im,t.pop(20233)+140),
                "Caller split changed")
        t[19525] = jump(im,t.pop(19849)+44)
        require(t[19525] == jump(im,t.pop(19850)+2424) == t[19526]-8,"Default stamina route changed")
        require(set(t)-{19306,24316,19525}==set(SPANS),"Missing actor helper")
        t[13972] = jump(im,t[19523]+32)
        t[13976] = jump(im,t[19885]+44)
        t[14012] = jump(im,t[19885]+96)
        for a,site,b in ((19885,68,13972),(19885,20,24319),(19885,144,24318),(19885,236,24315),
                         (19526,40,13972),(19526,20,24319),(19523,12,24319),
                         (19524,108,24315),(19524,56,24318),(19526,168,24318),
                         (19490,8,19673),(19673,28,24318),(19651,52,24318),(19736,12,24318)):
            require(jump(im,t[a]+site)==t[b],f"Actor edge changed at {a} + {site}")
        tail = decode_arm(t[19524]+164,load_word(im,t[19524]+164))
        require(tail and tail[0] == t[19526] and not tail[1],"Cost path lost its tail jump")
    return starts


def f32(v):
    return struct.pack("<f",v)


def scalar(m,p):
    return struct.unpack("<f",m.get(p,4))[0]


class Hunter(Replay):
    def __init__(self,image,region,starts):
        super().__init__(image,region)
        self.starts = starts
        self.region = region
        self.gate = STATE+(0xAD4C if region=="jpn" else 0xAD50)
        self.adjacent = STATE+(0xAD50 if region=="jpn" else 0xAD4C)
        self.put(ACTOR+0xE30,u32(BODY))
        self.put(ACTOR+0xA29C,u32(WORK))
        self.put(ACTOR+0x14,f32(2))
        # An inline decoy has different HP, stamina and skill values.
        self.put(ACTOR+0xE38+0x2FC,b"\xff"*40)
        self.put(ACTOR+0xE38+0x34C,h16(999))
        self.put(ACTOR+0xE38+0x354,f32(909))
        sessions = self.word(starts[24319]+96)
        managers = self.word(starts[19526]+292)
        require(sessions == self.word(starts[24315]+136) and managers == self.word(starts[19523]+164),
                "Expected shared globals")
        require(self.word(starts[19885]+752)==managers and self.word(starts[14012]+108)==managers-4,
                "Inconsistent manager root")
        self.bind(sessions,SESSION)
        self.bind(managers,STATE)
        self.status()

    def status(self,admit=True,value=0):
        self.put(SESSION+43,bytes([0]))
        self.put(SESSION+47,bytes([0 if admit else 1]))
        self.put(BODY+48,bytes(4))
        self.put(self.gate,u32(value))
        self.put(self.adjacent,u32(0 if value==100 else 100))

    def play(self,i,key=0):
        return self.run(f"J12-{i:05}",self.starts[i],ACTOR,key)

    def skill(self,*ids):
        require(len(ids)<=20,"Too many keys")
        self.put(BODY+0x2FC,b"".join(map(h16,ids))+bytes(40-len(ids)*2))

    def stamina(self,amount,cap=600,spare=7):
        self.put(BODY+0x354,f32(amount)+f32(cap)+bytes(8)+f32(spare))

    def check(self,amount,cap=600,spare=7):
        require(self.get(BODY+0x354,20)==f32(amount)+f32(cap)+bytes(8)+f32(spare),
                f"Stamina {amount}/{cap}/{spare} expected in {self.region}, got "+
                str([scalar(self,BODY+i) for i in (0x354,0x358,0x364)]))

    def charge(self,v):
        self.uc.reg_write(self.a.UC_ARM_REG_S0,int.from_bytes(f32(v),"little"))


def selectors(m):
    for mode,local,actor,kind in itertools.product((0,2),(0,1,255),(0,1,255),(0,3)):
        m.put(SESSION+43,bytes([mode]))
        m.put(SESSION+47,bytes([local]))
        m.put(BODY+48,bytes([kind,0,0,actor]))
        want = actor==0 and kind!=3 if mode==2 else actor==local and local!=255
        require(m.play(24319)==want,"Eligibility")
    m.status()
    for k in (99,100,101):
        m.status(value=k)
        require(m.run("J12-13972",m.starts[13972],STATE)==int(k==100),"Regional gate displacement")
    m.status()
    for v in (0,1,3,0x17,0xFF):
        for i in range(5):
            m.put(BODY+0x2F8,bytes(4))
            m.skill()
            m.put(BODY+0x2F8+i,bytes([v]))
            require(m.play(24315,v)==(v!=0 and i<4),"Four byte selectors")
    m.put(BODY+0x2F8,bytes(4))
    for idx in range(21):
        m.skill()
        m.put(BODY+0x324,bytes(21))
        m.put(BODY+0x2FC+2*idx,h16(0xA1B2))
        require(m.play(24318,0xA1B2)==(idx<20) and m.play(24318,0)==0,"Halfword selector")
        m.put(BODY+0x324,bytes(21))
        m.put(BODY+0x324+idx,b"\x6A")
        for fn in (19306,24316):
            require(m.play(fn,0x6A)==(0xB2 if idx<20 else 0),"Indexed selector")
    m.skill(0xAB01,0xCD02)
    m.put(BODY+0x324,b"\x17\x17"+bytes(18))
    for fn in (19306,24316):
        require(m.play(fn,0x17)==1,"First match")
    for mode in (0,1,2):
        for kind in range(17):
            m.put(BODY+49,bytes([kind]))
            expected = ({4,5,6,15},{4,5,6,10,15},{10})[mode]
            require(m.play(24314,mode)==int(kind in expected),"Weapon classification")
    m.status()


def stamina(m):
    for actual,limit in itertools.product((-1,0,1,149.75,150,150.25,300),(-1,0,1,150,300)):
        m.stamina(actual)
        require(m.play(19436,limit&0xFFFFFFFF)==int(actual>=limit),"Signed threshold")
        m.check(actual)
    for allow,mode in ((True,0),(False,0),(True,100),(True,101)):
        m.status(allow,mode)
        for delta in (-600,-151,-150,-1,0,1,449,450,451,700):
            m.stamina(240,450)
            m.play(19523,delta&0xFFFFFFFF)
            if not allow or mode==100:
                m.check(240,450)
            else:
                limit = min(900,max(150,450+delta))
                m.check(min(240,limit),limit,21600 if 450+delta>900 else 7)
    m.status()
    # Exact upper boundary and one above differ in the secondary write.
    for cap in (899,900):
        m.stamina(450,cap)
        m.play(19523,1)
        m.check(450,900,21600 if cap==900 else 7)
    for admit,check,shield,flag in ((True,0,0,0),(False,0,0,0),(True,100,0,0),
                                   (True,0,0x220,0),(True,0,0x838,0),(True,0,0,0x10000000)):
        m.status(admit,check)
        for keys in ((),(0x25,),(0x24,),(0x24,0x25)):
            m.skill(*keys)
            m.put(WORK+0x1F4,u32(flag))
            if shield:
                m.put(WORK+shield,f32(1))
            for fn,mode in ((19526,0),(19526,1),(19525,1)):
                for delta in (-550,-12,0,12,400):
                    m.stamina(240)
                    m.charge(delta)
                    m.play(fn,mode)
                    cost = delta*(2 if not mode or fn==19525 else 1)
                    if not admit or check==100 or (shield and cost<0):
                        cost = 0
                    if cost<0 and flag:
                        cost *= 0.5 if 0x25 in keys else 0.25 if 0x24 in keys else 1
                    m.check(min(600,max(0,240+cost)))
            if shield:
                m.put(WORK+shield,f32(0))
    m.status()
    m.put(WORK+0x1F4,u32(0))
    for flag,keys,small in itertools.product((0,0x40,0x80,0xC0),((),(0x6F,),(0x110,),(0x70,),(0x70,0x6F)),(0,0x17)):
        m.put(WORK+0x1F8,u32(flag))
        m.skill(*keys)
        m.put(BODY+0x2F8,u32(small))
        m.stamina(240)
        m.play(19524)
        cost = 3 if flag&128 else 2 if flag&64 else 1
        cost *= 0.5 if set(keys)&{0x6F,0x110} else 1
        cost *= 0.5 if small else 1
        cost *= 1.2 if 0x70 in keys else 1
        require(abs(scalar(m,BODY+0x354)-(240-2*cost))<0.00002,"Cost multipliers")
    m.put(WORK+0x1F8,u32(0))
    m.put(BODY+0x2F8,u32(0))


def reactions(m):
    m.status()
    for base,keys,flag in itertools.product((0,1,10,11,12,20,21,22,40,50,244,245,246,255),
            ((),(0x62,),(0x63,),(0x64,),(0x64,0x63),(0x64,0x63,0x62)),(0,0x1000,0x2000)):
        m.put(WORK+0x4BF,bytes([base]))
        m.put(WORK+0xF0,u32(flag))
        m.skill(*keys)
        want = base
        if 0x62 in keys:
            want = max(1,base-20)
        elif 0x63 in keys:
            want = max(1,base-10)
        elif 0x64 in keys:
            want = min(255,base+10)
        if flag&0x2000:
            want = max(1,want-10)
        require(m.play(19673)==want and m.get(WORK+0x4BF,1)==bytes([base]),"Adjusted impact")
    m.skill()
    m.put(WORK+0xF0,u32(0))
    for kind in range(17):
        for tier in ((-1,0,1) if kind in (0,14) else (1,)):
            pair = (40,50) if kind in (3,9) else (15,21) if kind in (1,4,5,6,15) else ()
            if kind in (0,14):
                pair = (40,50) if tier>0 else (15,40)
            m.put(BODY+49,bytes([kind]))
            m.put(BODY+0x36E,h16(tier & 65535))
            for impact in (0,14,15,20,21,39,40,49,50,255):
                m.put(WORK+0x4BF,bytes([impact]))
                require(m.play(19490)==sum(impact>=t for t in pair),f"Grade {kind}/{tier}/{impact}")
    m.status()
    for mode,code,keys in itertools.product((0,1,2),(0,0x6BF,0x6C0,0x6C1),
            ((),(0xD1,),(0xD2,),(0x10F,),(0xD1,0xD2))):
        m.put(WORK+0x586,h16(code))
        m.put(BODY+0x39C,f32(1.25))
        m.skill(*keys)
        m.play(19651,mode)
        want = 1.25
        if code!=0x6C0 and (set(keys)&{0xD1,0x10F} or (mode and 0xD2 in keys)):
            want = 1.8 if mode else 1.7
        require(m.get(BODY+0x39C,4)==f32(want),"Item rate")
    for key in (0,0xC,0xD,0x71,0x72,0x73,0x172):
        m.skill(key)
        require(m.play(19736)==(key in (0xD,0x72)),"Skill pair")
    m.skill()


def health(m,image):
    m.status()
    m.skill()
    jp = m.region=="jpn"
    phase,extra = (0xAD22,0xD529) if jp else (0xAD24,0xDD31)
    flags,enabled,alert = (0xAD60,0xDA5C,0xDA18) if jp else (0xAD64,0xE264,0xE220)
    require(m.word(m.starts[14012]+104)==m.gate-STATE and m.word(m.starts[14012]+112)==flags,
            "Wrong manager literals")
    yes = ({3,4,5,6,7},{3,4,7},{3,4},{5,6},{5},{4,5,6,7},{4,5,6,7},set())
    for mode,kind,stop in itertools.product(range(8),(0,2,3,4,5,6,7,8,255),(0,1)):
        m.put(STATE+phase,bytes([kind]))
        m.put(STATE+extra,bytes([stop]))
        want = kind in yes[mode] and not (mode==2 and stop)
        require(m.run("J12-13976",m.starts[13976],STATE,mode)==want,"Phase filter")
    m.put(STATE+phase,b"\0")
    for quest,count,mask,on in itertools.product((0,1002,1450),(14,15,255),(0,1<<30),(0,1)):
        m.status(value=quest)
        m.put(STATE+0xAD20,bytes([count]))
        m.put(STATE+flags,u32(mask))
        m.put(STATE+enabled,bytes([on]))
        want = (quest==1002 and 15<=count<128) or (quest==1450 and mask and on)
        require(m.run("J12-14012",m.starts[14012],STATE)==want,"Compound flag")
    start = m.starts[19885]
    low = jump(image,start+512)
    init = jump(image,start+380)
    sink = jump(image,start+452)
    require(init==jump(image,start+636) and sink==jump(image,start+712),"Event helper split")
    bus = ARENA+0x46000
    m.bind(m.word(start+768),bus)
    events = []

    def post(cpu,manager,payload,*_):
        require(manager==bus and cpu.get(payload+8,2)==h16(0x83) and cpu.word(payload+0x5C)==ACTOR,
                "Event payload")
        events.append(cpu.word(payload+16))

    def apply(hp,change,ceiling,trail,expected,below,event=0):
        m.put(BODY+0x34C,h16(hp)+h16(ceiling))
        m.put(BODY+0x35C,h16(trail))
        events.clear()
        m.run("J12-19885",start,ACTOR,change&0xFFFFFFFF,
              stubs={low:lambda *_:0,init:lambda _,p,*args:p,sink:post})
        require(m.get(BODY+0x34C,4)==h16(expected)+h16(ceiling),"HP update")
        require(m.get(BODY+0x35C,2)==h16(max(expected,trail)),"Companion floor")
        calls = [row[1:4] for row in m.events if row[0]==low]
        require(calls==([(STATE+alert,1,1)] if below else []),"Low HP handoff")
        require(events==([event] if event else []),"Event variant")

    m.put(STATE+0xAD20,b"\x0F")
    m.put(STATE+flags,u32(1<<30))
    m.put(STATE+enabled,b"\1")
    for allow,kind,quest,code in ((True,0,0,0),(False,0,0,0),(True,3,0,0),(True,0,100,0),
                                  (True,0,1002,0),(True,0,1450,0),(True,0,0,8),(True,0,0,9)):
        m.put(BODY+0x371,bytes([code]))
        m.put(STATE+phase,bytes([kind]))
        m.status(allow,quest)
        for delta in (-140,-100,-31,-30,-1,0,1,50,60,32767):
            take = allow and code!=8 and (delta>=0 or not (kind or quest))
            before = (100+delta+32768)%65536-32768 if take else 100
            apply(100,delta,150,110,min(150,max(0,before)),before<70)
    m.status()
    m.put(BODY+0x371,b"\0")
    m.put(WORK+0x1F4,u32(0))
    for keys in ((0xD,),(0x77,),(0x78,)):
        m.skill(*keys)
        for old,step in ((100,49),(100,50),(100,51),(150,1)):
            apply(old,step,150,120,min(old+step,150),False,4 if old<150<=old+step and keys!=(0x78,) else 0)
    for key,skip,cost in itertools.product((0x24,0x25),(0,0x10000000),(9,10,11,100)):
        m.skill(key)
        m.put(WORK+0x1F4,u32(skip))
        m.put(WORK+0x2F0,bytes(8)+h16(170))
        active = not skip and cost<100
        trigger = active and cost>10
        apply(100,-cost,150,120,100-cost,cost>30,1 if trigger else 0)
        count = 0 if trigger else 170+cost if active else 170
        require(m.get(WORK+0x2F0,10)==f32(5400 if trigger else 0)+f32(0)+h16(count),"Negative threshold")
    m.put(WORK+0x1F4,u32(0))
    for key,food in ((0x78,0),(4,0),(0,0x2C),(0,0)):
        m.skill(0x24,key)
        m.put(BODY+0x2F8,u32(food))
        m.put(WORK+0x2F8,h16(170))
        apply(100,-100,150,120,0,True,1 if key or food else 0)


def hud(m,image):
    context = ARENA+0x60000
    m.put(context,u32(ACTOR))
    start = m.starts[20083]
    table = m.word(start+720)
    require(m.word(start+704)==0x34E,"Maximum must come from the actor body")
    lo = table & ~4095
    hi = (table+0x2B4+4095)&~4095
    require(BASE+len(image)<=lo<hi<ARENA-4096,"Expected a separate BSS page")
    m.uc.mem_map(lo,hi-lo,m.lib.UC_PROT_READ)
    m.bind(table+4,0)
    m.bind(table+8,0)
    panes = []
    for index,slot in enumerate((0x2A0,0x2A8,0x2B0,0x278,0x280,0x288,0x290)):
        node = context+(index+1)*0x200
        m.bind(table+slot-4,0)
        m.bind(table+slot,node)
        m.put(node+8,u32(node+0x40)+u32(node+0x100))
        panes.append(node)
    pair = jump(image,start+580)
    draw = jump(image,start+592)
    require(pair==jump(image,start+664) and draw==decode_arm(start+684,m.word(start+684))[0],
            "Gauge submission changed")
    for limit,cap in itertools.product((-1,0,50,70,99,100,101,150,180),(-1,0,300,600,900)):
        m.stamina(210,cap)
        m.put(BODY+0x34C,h16(40)+h16(limit&65535))
        m.put(BODY+0x35C,h16(63))
        for node in panes:
            m.put(node+0x40,bytes(0x100))
        m.run("J12-20083",start,context,stubs={pair:lambda *_:0,draw:lambda *_:0})
        active = min(limit,cap)>0
        require([e[0] for e in m.events]==([pair,draw]*2 if active else []),"Gauge handoff")
        scale = min(1.5,max(0.7,limit/100))
        expected = (-4-222*cap/600,cap/600,210/600,-4-222*scale,scale,63*scale/limit,
                    40*scale/limit) if active else [0]*7
        for i,(node,val) in enumerate(zip(panes,expected)):
            field = node+0x40+(0x10 if i in (0,3) else 0x28)
            require(abs(scalar(m,field)-val)<0.0001 and m.get(node+0x112,1)==bytes([3 if active else 0]),
                    f"Pane {i} in {m.region} expected {val}, got {scalar(m,field)}")


def survey(images):
    starts = lookup(images)
    rows = {}
    common = {}
    for reg in REGIONS:
        m = Hunter(images[reg],reg,starts[reg])
        selectors(m)
        stamina(m)
        reactions(m)
        health(m,images[reg])
        hud(m,images[reg])
        counts = dict(m.summary)
        require(not common or common==counts,"Inconsistent replay totals")
        common = counts
    for i in sorted(starts["jpn"]):
        key = f"J12-{i:05}"
        rows[key] = (*(starts[reg][i] for reg in REGIONS),common[key])
    require(len(common)==len(rows),"Probe coverage mismatch")
    return rows


def proposals(images=None):
    rows = {r["native_id"]:(*(int(r[k],16) for k in REGIONS),int(r["per_region"]))
            for r in records(HERE/"hunter-replay.tsv")}
    if images is not None:
        actual = survey(images)
        require(rows==actual,"Recovered hunter entries or launch counts changed")
        rows = actual
    inventory = {r[0]:int(r[2],16) for r in ni.lines(STRUCTURE,"inventory") if r[0] in rows}
    require(len(rows)==len(SPANS)+6 and all(inventory[k]==v[0] and v[3]>0 for k,v in rows.items()),
            "Missing or misplaced hunter probe")
    for j,end in enumerate(TEXT_END):
        values = {v[j] for v in rows.values()}
        require(len(values)==len(rows) and all(BASE<=v<end and v%4==0 for v in values),
                "Entry collides or lies outside ARM text")
    return {jp:((jp,us,eu),"actor") for jp,us,eu,n in rows.values()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,help="Replay all cases using three local stock programs")
    a = p.parse_args()
    if a.config:
        from verify_ports import images
        found = proposals(images(a.config))
    else:
        found = proposals()
    print(json.dumps({"entries":len(found),"replayed":bool(a.config),
                      "per_region":sum(int(r["per_region"]) for r in records(HERE/"hunter-replay.tsv"))}))


if __name__ == "__main__":
    main()
