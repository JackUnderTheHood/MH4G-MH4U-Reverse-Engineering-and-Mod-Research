"""Exercise candidate timers, threshold selection and program calls without a live actor."""
from __future__ import annotations

import itertools
import struct

from actor_probes import load_word, jump
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, u32, h16
from stock_flow import BASE, REGIONS

O = ARENA+0x1000
S = ARENA+0x5000
P = ARENA+0x11000
Q = ARENA+0x13000
ACTOR = ARENA+0x14000
BODY = ARENA+0x18000
CELLS = ARENA+0x24000
SCRIPT = ARENA+0x27000
NEXT = SCRIPT+0x100


def floats(*values):
    return struct.pack("<"+"f"*len(values),*values)


def lookup(images):
    starts = recover(images,{15949:(0,0x310),16380:(0,0x1A0),16519:(44,0x2C0),
                             16381:(0,32),15948:(0,104),16505:(0,60),15841:(0,0xC8),
                             16142:(0,0x68),16363:(0,0xE4),15912:(0,0x6C),
                             16530:(0,0xB8),16339:(0,0x54),16499:(0,0x30),
                             16430:(0,40),16382:(0,76)})
    for reg,table in starts.items():
        image = images[reg]
        targets(image,table,[(15949,0x110,16530),(15949,0x124,16339),
                             (15949,0x4B4,15912),(15949,0x514,15912),(15949,0x4C0,16381),
                             (15949,0x6D8,15841),(15841,60,16499),
                             (16519,0x77C,16505),(16519,0x106C,16380),
                             (16382,0x2C,16519)])
        def at(i,off):
            return jump(image,table[i]+off)
        require(at(15949,0x40)==at(16363,0x44)==at(16363,0x9C),"Timer targets")
        require(at(16380,0x90)==at(16519,0x1738),"Program commit targets")
    return starts


def exercise(image,reg,row):
    m = Replay(image,reg)

    def invoke(i,*args,stubs=None):
        return m.run(i,row[i],*args,stubs=stubs)

    def call(i,pos):
        return jump(image,row[i]+pos)

    def ptr(i,pos):
        return load_word(image,row[i]+pos)

    def reset():
        m.put(O,bytes(0x1000))
        m.put(O+0xE28,u32(S))
        m.put(S,bytes(0x8100))
        m.put(P,bytes(0x2400))
        m.put(S+0xB04,u32(P))

    def stub(*_):
        return 0

    # Exercise the actual parameter getter with a distinct word after the tested halfword.
    getter = call(16142,0x3C)
    m.bind(load_word(image,getter+20),CELLS)
    m.put(CELLS+4,u32(CELLS+0x400))
    m.put(CELLS+0x400,u32(CELLS+0x500))
    m.put(CELLS+0x550,u32(CELLS+0x600))
    for lane,seed in itertools.product(range(4),(-2,0,3,2700,3600)):
        reset()
        m.put(S+0x1C0,b"\1")
        m.put(CELLS+0x600,struct.pack("<hH",seed,121))
        m.put(S+0x290,b"\x80\x5a")
        invoke(16142,O,lane)
        expect = [0]*4
        expect[lane] = seed
        require(m.get(S+0x354,16)==floats(*expect) and m.get(S+0x290,2)==bytes([128|(1<<lane),90]),
                "Seed, width or primary bit")

    for species,amount,bits in itertools.product((0x58,0x59,0x5A),(0,0.5,1,8),(0,0xFF)):
        reset()
        timers = (-1,0,0.5,1,2,4)
        m.put(S+0x1C0,bytes([species]))
        m.put(S+0x290,bytes([bits,49,bits,50]))
        m.put(S+0x354,floats(*timers))
        m.put(O+20,floats(amount))
        invoke(16363,O)
        expected = list(timers)
        masks = [bits,49,bits,50]
        if species!=0x59:
            for k,v in enumerate(timers):
                expected[k] = max(0,v-amount)
                if not expected[k]:
                    masks[0 if k<4 else 2] &= ~(1<<(k%4))
        require(m.get(S+0x354,24)==floats(*expected) and m.get(S+0x290,4)==bytes(masks),
                "Timer expiration or skipped species")

    for bit in range(64):
        reset()
        v = [20000 if bit>>k & 1 else (-1 if k&1 else 19999) for k in range(6)]
        m.put(S+0x330,struct.pack("<6i",*v))
        invoke(15912,O)
        require(m.get(S+0x330,24)==struct.pack("<6i",*(0 if x>=20000 else x for x in v)),
                "Signed threshold reset")
    for skip,state,area,blocked in itertools.product((0,1),(7,8),(1,2),(0,1)):
        reset()
        m.put(ACTOR+0xE30,u32(BODY))
        m.put(BODY+9,bytes([area]))
        m.put(BODY+0x33,b"\x03")
        m.put(BODY+0x371,bytes([state]))
        m.put(S+0x14C,b"\1")
        result = invoke(15948,O,ACTOR,skip,stubs={call(15948,32):lambda *_:blocked})
        require(result==int(not blocked and (state!=8 or skip) and area==1) and m.events[0][2]==3,
                "Hunter condition, identity or area")

    for group,action in itertools.product(range(10,16),(0,255)):
        reset()
        m.put(S+0x1CA,bytes([group,action]))
        require(invoke(16499,O)==int(group in (11,14) or (group,action)==(12,255)),
                "Action exclusion")
    special = {30,34,39,53,58,64,100,126,132,143}
    for action in range(256):
        reset()
        m.put(S+0x1CA,bytes([10,action]))
        require(invoke(16530,O,1)==int(action in special),"Mode one ID")
    for mode,flag,other in itertools.product((0,1,2),(0,1,2),(0,1)):
        reset()
        m.put(S+0x7E80,bytes([flag]))
        m.put(S+0x554,bytes([other]))
        require(invoke(16530,O,mode)==int(mode<2 and bool(other or (mode==0 and flag&1))),
                "Request mode path")
    for group,tbl,entry in itertools.product(range(23),(0,P),(0,Q)):
        reset()
        m.put(S+0xB04,u32(tbl))
        m.put(P+4*group,u32(entry))
        require(invoke(16381,O,group)==int(bool(tbl and entry)),"Directory test")
    for group,shadow,depth,answer in ((0,4,0,0),(11,2,0,11),(2,5,0,5),(18,7,0,7),
                                      (10,6,0,6),(1,12,1,12),(1,12,2,12),(1,12,6,12)):
        reset()
        m.put(S+0xB0C,bytes([group]))
        m.put(S+(0xBA0 if group==10 else 0xB50),bytes([shadow]))
        m.put(S+0xB5C,bytes([depth]))
        for k in range(depth):
            m.put(S+0xB60+8*k,bytes([shadow if k==0 else 1]))
        require(invoke(16339,O)==answer,"Program lookup through a saved frame")
    for group,old_mode,blocked in itertools.product((3,5,7),(0,1),(0,1)):
        reset()
        m.put(P+group*4,u32(Q))
        m.put(Q+8,u32(NEXT))
        m.put(S+0xB08,u32(SCRIPT)+bytes([2,9]))
        m.put(S+0x1D9,bytes([old_mode]))
        m.put(S+0x1DC,b"\x22")
        m.put(S+0x1CA,bytes([11 if blocked else 6]))
        invoke(15841,O,group,2)
        require(m.get(S+0xB94,2)==bytes([2,9]) and m.word(S+0xB98)==SCRIPT and
                m.get(S+0xB08,6)==u32(NEXT)+bytes([group,2]) and m.get(S+0x3E2,1)==b"\1" and
                m.get(S+0x1DC,1)==b"\1" and m.get(S+0xB9C,1)==bytes([34 if old_mode and not blocked else 0]),
                "Saved program or selection")

    # Compare two eligible masks before the search. Replace only the receiver, not the selection.
    primary = call(15949,0x1CC)
    secondary = call(15949,0x348)
    for a,b,eligible,ok in itertools.product((0,5,10,15),(0,1,2,3),(3,12,15),(0,1)):
        psel,qsel = a&eligible,b&3
        if not (psel or qsel) or psel and not (ok or qsel):
            continue
        reset()
        m.put(S+0x1D9,b"\1")
        m.put(S+0x330,struct.pack("<6i",*(20000 if (a|(b<<4))>>k&1 else 19999 for k in range(6))))
        m.put(S+0x290,bytes([eligible,0,3]))
        invoke(15949,O,stubs={primary:lambda *_:ok,secondary:lambda *_:1})
        actual = [(e[0],e[2]) for e in m.events]
        expected = ([(primary,psel)] if psel else [])+([(secondary,qsel)] if not (psel and ok) else [])
        require(actual==expected and m.get(S+0x34D,1)==b"\1","Candidate intersection or order")

    for bit,available in itertools.product(range(1,64),(0,1)):
        reset()
        m.put(S+0x1D9,b"\1")
        values = [20000+k*5000 if bit>>k & 1 else 100 for k in range(6)]
        m.put(S+0x330,struct.pack("<6i",*values))
        if available:
            m.put(P+12,u32(Q))
            m.put(Q,u32(NEXT))
        invoke(15949,O)
        selected = (bit&15 if bit&15 and (available or bit<16) else bit>>4)
        want = (selected&-selected).bit_length()-1
        require(m.get(S+0x3E0,1)==bytes([want]) and m.get(S+0x34E,1)==bytes([available])
                and m.word(S+0xB08)==(NEXT if available else 0) and
                m.get(S+0x330,24)==struct.pack("<6i",*(0 if x>=20000 else x for x in values)),
                "Threshold order, clear, secondary override or missing program 3")

    for flag,value,step in itertools.product((0,2),(0,0.5,1,2),(0,0.5,1)):
        reset()
        m.put(O+20,floats(step))
        m.put(S+0x1D9,b"\1")
        m.put(S+0x3D8,h16(flag))
        m.put(S+0x3DC,floats(value))
        m.put(S+0x3E1,b"\x02")
        m.put(P+28,u32(Q))
        m.put(Q+8,u32(NEXT))
        invoke(15949,O)
        left = max(0,value-step) if flag else value
        fire = bool(flag and not left)
        require(m.get(S+0x3DC,4)==floats(left) and m.word(S+0xB08)==(NEXT if fire else 0) and
                m.get(S+0x3D8,2)==h16(0 if fire else flag) and m.get(S+0x3E0,1)==b"\xff",
                "Expired timer and program 7")

    for other,depth,present in itertools.product((0,1),range(7),(0,1)):
        reset()
        counter,base,cursor = (0xBC8,0xBCC,0xBC0) if other else (0xB5C,0xB60,0xB08)
        m.put(S+counter,bytes([depth]))
        m.put(S+cursor,u32(SCRIPT)+bytes([5,9]))
        m.put(S+0xB90,h16(13))
        m.put(P+4,u32(Q if present else 0))
        m.put(Q+8,u32(NEXT))
        invoke(16380,O,2,SCRIPT+2,other)
        top = S+base+8*min(depth,5)
        require(m.get(top,2)==bytes([5,9]) and m.word(top+4)==SCRIPT+2 and
                m.get(S+counter,1)==bytes([min(depth+1,6)]) and
                m.get(S+cursor,6)==(u32(NEXT)+bytes([1,2]) if present else u32(SCRIPT)+bytes([5,9])) and
                m.get(S+0xB90,4)==(h16(13)+h16(0) if other else h16(2)+h16(13)),
                "Program-one frame, counter or failed directory")

    m.bind(ptr(16505,60),CELLS)
    m.put(CELLS+47,b"\xfe")
    accept = call(16505,52)
    def event(cpu,owner,group,number,reason):
        require(owner==O and cpu.word(cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP))==0xFFFFFFFE,
                "Signed action argument")
    for group,number,reason in ((1,0,4),(7,18,0),(12,255,2)):
        reset()
        invoke(16505,O,group,number,reason,stubs={accept:event})
        require(m.events==[(accept,O,group,number,reason)],"Action wrapper")

    defaults = ptr(16519,0x344)
    if defaults>=BASE+len(image):
        require(defaults<0x02000000,"Unexpected default vector")
        m.uc.mem_map(defaults&~4095,4096,m.lib.UC_PROT_READ)
    m.uc.mem_write(defaults,bytes(12))
    delegates = {call(16519,k):stub for k in (0xD8,0x31C,0x750,0x768)}
    delegates[accept] = event
    for alternate,link in itertools.product((0,1),(0,0x14,0x20)):
        if alternate and link==0x20:
            continue
        reset()
        m.put(S+0x278,b"\x07")
        m.put(P,u32(Q)+u32(Q+32))
        m.put(Q,u32(NEXT+128)+u32(NEXT))
        m.put(Q+36,u32(NEXT))
        off = 0xBC0 if alternate else 0xB08
        m.put(S+off,u32(SCRIPT)+bytes([0,4]))
        cmd = bytes([0,7,18,255])
        m.put(SCRIPT,bytes([link,1])+cmd if link else cmd)
        m.put(NEXT,cmd)
        result = invoke(16519,O,alternate,0,stubs=delegates)
        end = NEXT+3 if link else SCRIPT+3
        require(result==end and m.word(S+off)==end,"Interpreter cursor")
        require(m.events[-1]==(call(16519,0x750) if alternate else accept,O,7,18,0),
                "Action destination")
        if link==0x14:
            slot = 0xBCC if alternate else 0xB60
            require(row[16380] in m.trace and m.word(S+slot+4)==SCRIPT+2 and
                    m.get(S+off+4,2)==bytes([1,1]),"Program one call")
        if link==0x20:
            require(m.word(S+0xB24)==SCRIPT+2 and m.get(S+0xB17,2)==bytes([1,4])
                    and m.get(S+off+4,2)==bytes([0,1]),"Program zero call")
    for group,tbl,entry,cell in itertools.product((0,5,22),(0,P),(0,Q),(0,NEXT)):
        reset()
        m.put(S+0xB04,u32(tbl))
        m.put(P+4*group,u32(entry))
        m.put(Q,u32(SCRIPT)+u32(cell))
        require(invoke(16430,O,group,1)==int(bool(tbl and entry and cell)),"Directory member")
    scheduler = call(16382,0x40)
    for cursor,end in itertools.product((0,SCRIPT),(0,NEXT)):
        reset()
        m.put(S+0xBC0,u32(cursor))
        def interpret(cpu,owner,alt,slot,_):
            require(owner==O and alt==1 and cpu.get(slot,1)==b"\0","Alternate scheduler input")
            return end
        def after(cpu,owner,alt,*_):
            require(owner==O and alt==1 and cpu.word(S+0xBC0)==end,"Alternate scheduler follow-up")
            return 7
        result = invoke(16382,O,stubs={row[16519]:interpret,scheduler:after})
        require([a for a,*_ in m.events]==([row[16519],scheduler] if cursor else [])
                and result==0,"Alternate scheduler guard")
    require(set(m.summary)==row.keys(),"Missing selection probe")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Selection replay count changed")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
