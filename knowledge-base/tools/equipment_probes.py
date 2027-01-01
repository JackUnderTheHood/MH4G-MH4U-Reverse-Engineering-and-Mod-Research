"""Exercise the native item, sharpness and equipment branches using invented records."""
from __future__ import annotations

import itertools
from actor_probes import ACTOR, BODY, WORK, SESSION, Hunter, lookup, jump, h16, u32, REGIONS
from native_index import require
from stock_flow import decode_arm
from replay_native import ARENA
from entry_checks import recover, targets

EQUIP = BODY+0x1C0
SERVICE = ARENA+0x61000
COMPACT = ARENA+0x62000
VTABLE = ARENA+0x63000
ARMOR = ARENA+0x64000


def locate(images):
    anchors = lookup(images)
    starts = recover(images,{19884:(0,400),19366:(0,344),4210:(0,152),4309:(0,144),4288:(0,64)})
    for reg,im in images.items():
        t = starts[reg]
        targets(im,t,((19884,316,4210),(19366,236,4210),(19366,56,4309),(19366,24,4235),
                      (4210,16,4235),(4210,36,4258),(4210,56,4258),(4210,80,4235),(4210,128,4265),
                      (4309,16,4235),(4309,36,4258),(4309,56,4258),(4309,80,4235),(4309,132,4265),
                      (4258,240,4288),(4258,16,4235),(4265,72,4235)))
        for i,n,j in ((19884,16,24319),(19884,36,24314),(19884,72,24318),(19366,208,24314)):
            require(jump(im,t[i]+n)==anchors[reg][j],"Lost hunter caller")
    return starts,anchors


def fixture(m,t):
    common = m.word(t[4210]+152)
    rows = m.word(t[4210]+156)
    stock = m.word(t[4265]+236)
    armor = m.word(t[4288]+64)
    manager = m.word(t[19366]+344)
    require(m.word(t[4309]+144)==common and m.word(t[4258]+292)==stock
            and m.word(t[19884]+516)==manager,"Inconsistent table reference")
    m.bind(manager,SERVICE)
    m.put(ACTOR,u32(VTABLE))
    m.bind(stock+4*(20-7),COMPACT)
    m.bind(armor+4,ARMOR)
    # These fixture words reside in the private CPU copy, outside executable text.
    m.bind(common+6*2,9+(3<<16))
    for idx in (7,9):
        for pos in range(0,8,2):
            m.bind(rows+idx*14+pos*2, (pos+1)*70+((pos+2)*70<<16))
    return rows


def equipment(m,t,rows):
    def run(i,r1=EQUIP):
        return m.run(f"J12-{i:05}",t[i],SERVICE,r1)

    for kind in (1,6,7,11,20,21):
        require(run(4235,kind)==(kind in (7,20)),"Equipment kind group")
    for idx in (0,1,2):
        m.put(EQUIP,b"\1\0"+h16(idx))
        require(run(4288)==ARMOR+40*idx,"Armor row")
        for mask in (0,32,64,128,192):
            m.put(ARMOR+idx*40+6,bytes([mask]))
            require(run(4258)==bool(mask&192),"Armor relic bits")
        require(run(4210)==0 and run(4309)==0,"Unexpected armor sharpness")
    for idx in (0,1,2):
        m.put(EQUIP,b"\x14\0"+h16(idx)+bytes(8)+h16(0x8102))
        item = COMPACT+idx*24
        require(run(4265)==item,"Equipped compact definition")
        m.put(item+2,b"\x07\x05")
        for mask in (0,64,128,192):
            m.put(item+22,bytes([mask]))
            relic = bool(mask&128)
            require(run(4258)==relic and run(4210)==rows+14*(9 if relic else 7)
                    and run(4309)==(3 if relic else 5),"Sharpness row and cap selectors")
    m.put(EQUIP,b"\x14\0"+h16(0)+bytes(8)+h16(2))
    m.put(COMPACT+22,b"\0")


def initialize(m,img,t):
    fn = t[19366]
    helper = jump(img,fn+304)
    last = jump(img,t[19884]+400)
    m.put(VTABLE+0x114,u32(last))
    for kind,level,key in itertools.product((1,20),(0,3,5,6,7),(0,1,0x14,0x15)):
        m.put(EQUIP,bytes([kind]))
        m.put(COMPACT+3,bytes([level]))
        m.skill(key)
        m.put(WORK+0x293,b"\xCE"*5)
        m.put(WORK+0x51C,h16(999))
        m.run("J12-19366",fn,ACTOR,stubs={helper:lambda *_:0,last:lambda *_:0})
        cap = min(450,150+50*(level+int(key in (1,0x14)))) if kind==20 else 150
        tier = (cap-1)//70 if kind==20 else 0
        require(m.get(WORK+0x293,5)==bytes([tier])+h16(cap)*2,"Initial tier and cap")
        require(m.get(WORK+0x51C,2)==h16(255) and [row[0] for row in m.events]==[helper,last]
                and m.events[0][1:4]==(ACTOR,255,255) and m.events[1][1]==ACTOR,"Initialization callbacks")


def steps(m,img,t):
    fn = t[19884]
    notification = jump(img,fn+400)
    warning = jump(img,fn+432)
    roll = jump(img,fn+124)
    require(notification==jump(img,fn+460)==decode_arm(fn+500,m.word(fn+500))[0]
            and warning==jump(img,m.starts[19885]+512),"Sharpness notifications")
    require(m.word(fn+512)==m.word(m.starts[24319]+96),"Unexpected session for single-unit roll")
    m.put(EQUIP,b"\x14")
    m.put(COMPACT+22,b"\0")
    m.put(COMPACT+2,b"\x07")
    for key,mode,old,delta,rng in itertools.chain(
        itertools.product((0,0x60,0x10E,0x61),(0,1),(140,450),(-5,-2,-1,0,1,5),(0,1)),
        ((0,0,old,delta,0) for old in (0,5,449,450,460) for delta in (-700,-1,0,1,700,32767))):
        m.status()
        m.skill(key)
        before = max(0,(old-1)//70)
        m.put(WORK+0x293,bytes([before])+h16(old)+h16(450))
        m.run("J12-19884",fn,ACTOR,delta&0xFFFFFFFF,mode,
              stubs={notification:lambda *_:0,warning:lambda *_:0,roll:lambda *_:rng})
        step = delta
        expected = []
        if mode==0 and delta<0:
            if key in (0x60,0x10E):
                if step==-1:
                    expected.append(roll)
                step = 0 if step==-1 and rng else min(-1,-(abs(step)//2))
            elif key==0x61:
                step *= 2
        raw = (old+step+32768)%65536-32768
        full = step>0 and raw>=450
        current = 450 if full else max(0,raw)
        tier = max(0,(current-1)//70)
        require(m.get(WORK+0x293,5)==bytes([tier])+h16(current)+h16(450),
                f"Tier {old}/{delta}/{step}/{mode}/{key}/{rng}")
        require(all(e[1:3]==(SESSION,1) for e in m.events if e[0]==roll),"Single-unit roll context")
        codes = []
        if tier!=before:
            expected.append(notification)
            codes.append(0x27 if tier<before else 0x28)
            if tier<before:
                expected.append(warning)
        if full:
            expected.append(notification)
            codes.append(0x29)
        require([e[0] for e in m.events]==expected and
                [e[1:] for e in m.events if e[0]==notification]==[(ACTOR,1,k,0) for k in codes],
                "Tier and cap notification order")
    m.skill()
    for kind,local in ((4,True),(10,True),(14,False)):
        m.status(local)
        m.put(BODY+49,bytes([kind]))
        m.put(WORK+0x293,bytes([2])+h16(180)+h16(450))
        m.run("J12-19884",fn,ACTOR,1,0)
        require(m.get(WORK+0x293,5)==bytes([2])+h16(180)+h16(450),"Ignored sharpness update")

    # Invent an inconsistent row to verify the caller's precondition.
    m.status()
    m.put(WORK+0x293,bytes([6])+h16(489)+h16(600))
    m.run("J12-19884",fn,ACTOR,2,1,stubs={notification:lambda *_:0})
    require(m.get(WORK+0x293,5)==bytes([7])+h16(491)+h16(600),"Tier outside the normal row")
    require([e[3] for e in m.events]==[0x28],"Unexpected sentinel notification")


def survey(images):
    starts,anchors = locate(images)
    counts = {}
    for reg,img in images.items():
        m = Hunter(img,reg,anchors[reg])
        t = starts[reg]
        rows = fixture(m,t)
        equipment(m,t,rows)
        initialize(m,img,t)
        steps(m,img,t)
        require(not counts or counts==dict(m.summary),"Inconsistent equipment launch totals")
        counts = dict(m.summary)
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[f"J12-{i:05}"]) for i in starts["jpn"]}
