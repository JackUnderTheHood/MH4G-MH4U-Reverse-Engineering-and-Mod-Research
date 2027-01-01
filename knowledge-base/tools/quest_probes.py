"""Check how the three stock programs set, test, copy and clear the current quest."""
from __future__ import annotations

import itertools
import struct

from actor_probes import load_word, jump
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, u32, h16
from stock_flow import REGIONS, decode_arm

OWNER = ARENA + 0x1000
MEMBER = ARENA + 0x18000
SESSION = ARENA + 0x1A000
INTRO = ARENA + 0x1E000
RESULT = ARENA + 0x20000
CLOCK = ARENA + 0x25000
ROSTER = ARENA + 0x30000
MISC = ARENA + 0x40000


def lookup(images):
    starts = recover(images,{1458:(0,192),13760:(0,68),13836:(8,48),13908:(36,84),
                             13957:(104,208),14060:(12,24),20069:(0,32)})
    for reg,row in starts.items():
        # Independently locate a caller, and the function immediately after a reset wrapper.
        row[13759] = row.pop(13760)-(96 if reg=="jpn" else 92)
        targets(images[reg],row,[(13759,24,13786),(20069,356,14064)])
        targets(images[reg],row,[(1458,208,1461),(1458,220,1478),(1458,0x244,1471),
                                 (1461,44,13814),(1461,236,13775),(1461,120,1471),
                                 (1471,52,13823),(1471,72,13822),(1471,92,13960),(1471,140,14045),
                                 (1478,24,13823),(1478,44,13822),(1478,64,13960),(1478,100,14007),
                                 (14007,52,1066),(14007,76,1075),(13957,252,13578),(13957,92,13843)])
        tail = row[1471]+188
        pair = decode_arm(tail,load_word(images[reg],tail))
        require(pair and not pair[1],"Expected a tail transfer for the bit test")
        row[21760] = pair[0]
        del row[20069]
    return starts


def exercise(image,reg,row):
    m = Replay(image,reg)
    jp = reg=="jpn"
    quest = 0xAD4C if jp else 0xAD50
    field = quest-4
    link = 0xD480 if jp else 0xDC88
    phase = 0xAD22 if jp else 0xAD24
    stage = 0xD522 if jp else 0xDD2A
    root = 0xF9FB1C if jp else 0xFBEFFC
    inner = OWNER+(0xB408 if jp else 0xB40C)
    inline = OWNER+link-0x70

    def invoke(idx,*args,stubs=None):
        return m.run(idx,row[idx],*args,stubs=stubs)

    def lit(idx,pos):
        return load_word(image,row[idx]+pos)

    def call(idx,pos):
        return jump(image,row[idx]+pos)

    def reset():
        m.put(OWNER,bytes(0x11000))
        m.put(MEMBER,bytes(0x100))
        m.put(SESSION,bytes(0x3000))
        m.bind(root,OWNER)

    require(lit(1458,0xCC8)==root==lit(13908,480)+4 and
            lit(1458,0xCC4)==lit(13957,316)==lit(13908,456),"Quest and session root disagreement")
    require(lit(13908,460)==lit(13957,312)==lit(14060,64)==quest and
            lit(13908,488)==link,"Manager displacement disagreement")
    session = lit(1458,0xCC4)
    m.bind(session,SESSION)

    for value,existing in itertools.product((0,100,102,201,11023,0x10066,0xFFFFFFFF),(0,MEMBER)):
        reset()
        m.put(OWNER+quest-4,u32(0xBBBB0063)+u32(7)+u32(0xABABABAB))
        m.put(OWNER+link,u32(existing))
        m.put(MEMBER+0x64,u32(MISC))
        before = bytearray(m.get(OWNER,0x11000))
        expected = existing or inline
        struct.pack_into("<I",before,quest,value)
        struct.pack_into("<I",before,link,expected)
        if not existing:
            struct.pack_into("<I",before,link-0x70+0x64,inner)
        invoke(14064,OWNER,value)
        require(m.get(OWNER,len(before))==before and m.word(expected+0x64)==inner,
                "Unexpected owner, member or word write")
        require(m.word(MEMBER+0x64)==(inner if existing else MISC),"External link drift")

    reset()
    for value in (*range(11020,11042),0,100,102,0x12B0F):
        m.put(OWNER+quest,u32(value))
        m.put(OWNER+field,u32(0x2B0F if value!=0x2B0F else 99))
        require(invoke(13836,OWNER)==int(value in (11023,11024,11038)),"Quest set test")
    for value,code,flag,fallback in itertools.product((100,101,0x10064),(0,18,19,127,255),(0,1),(0,9,254)):
        m.put(OWNER+quest,u32(value))
        m.put(OWNER+field,u32(100 if value!=100 else 1))
        m.put(OWNER+0xAD20,bytes([code]))
        m.put(OWNER+stage,bytes((fallback,flag)))
        special = value==100 and (code<19 or code>=128 or flag)
        want = 1 if special else (fallback-256 if fallback>=128 else fallback)
        require(invoke(14060,OWNER)==want&0xFFFFFFFF,"Signed status read")

    # Intro work is initialized even when the session gate declines the request.
    a,b = call(1458,208),call(1458,220)
    for state,value in itertools.product((0,1,2,255),(0,99,100,102,201,11023,0x10066)):
        reset()
        m.put(OWNER+quest,u32(value))
        m.put(OWNER+field,u32(101))
        m.put(SESSION+0xCB8,bytes([state]))
        m.put(SESSION+0xCBF,b"\x7F")
        m.put(INTRO,b"\xAA"*0x100)
        invoke(1458,INTRO,stubs={a:lambda *_:0,b:lambda *_:1})
        want = [(a,INTRO),(b,INTRO)] if state<2 else []
        require([e[:2] for e in m.events]==want and (not want or m.events[1][2]==value)
                and m.get(SESSION+0xCBF,1)==b"\0" and m.get(INTRO+0x22,1)==b"\xFF",
                "Intro argument or early return")

    # Entry checks for both the native gate and the dependent intro routes.
    status = 0xAD30 if jp else 0xAD32
    bits = 0xCA0C if jp else 0xCA10
    flags = MISC+0x1000
    m.bind(lit(1471,204),flags)
    require(lit(1471,192)==session and lit(1471,196)==root and lit(1471,200)==quest and
            lit(1461,0x248)==root and lit(1461,0x24C)==quest and lit(1478,0x340)==root,
            "Intro roots")
    values = (0,1,2,102,9999,10000,11023,11024,11038,19999,20000,59999,60000,60999,
              61000,62000,62001,65535,65537,0xFFFFFFFF)
    for v in values:
        checks = {13814:v<=9999,13822:60000<=v<61000,13823:v==1 or 10000<=v<=19999,13960:v>62000}
        for idx,ok in checks.items():
            require(invoke(idx,OWNER,v)==int(ok),"Unsigned range check")
    for v in (0,1,2,255):
        m.put(OWNER+status,bytes([v]))
        require(invoke(14045,OWNER)==int(not v),"Manager intro byte")
    for i in (0,1,31,32,63,64,1454,2251,2260,2261):
        for sign in (0,1):
            m.put(flags+bits+4*(i//32),u32((1<<i%32) if sign else ~(1<<i%32)&0xFFFFFFFF))
            require(invoke(21760,flags,i)==sign,"Intro flag selector")
    for v,key,high,bit,state in itertools.product(values,(1454,2251),(0,1),(0,1),(0,1)):
        m.put(SESSION+0xD72,bytes([state]))
        m.put(OWNER+quest,u32(v))
        m.put(OWNER+field,u32(1))
        m.put(OWNER+status,bytes([high]))
        m.put(flags+bits+4*(key//32),u32(bit<<key%32))
        lo = v&0xFFFF
        group = lo==1 or 10000<=lo<=19999 or 60000<=lo<61000 or lo>62000
        selected = lo in (11024,11038) or (key==2251 and high)
        want = 0 if state else int(selected if group else bit)
        require(invoke(1471,INTRO,key)==want,"Unexpected intro veto")

    # Native accessors distinguish the pointer table from the backing bytes.
    origin = MISC+0x20000
    reset()
    m.put(MEMBER+0x64,u32(origin))
    for index in (0,4,200,400,1024):
        m.put(origin+0x28,u32(index))
        require(invoke(1066,MEMBER)==origin+index and invoke(1075,MEMBER,index)==origin+index,
                "Unexpected member basis")
    for active,v in itertools.product((0,MEMBER),(0,1,127,128,255)):
        m.put(OWNER+link,u32(active))
        m.put(origin+0x8C,bytes([v]))
        want = (v-256 if v>127 else v) if active else 0
        require(invoke(13775,OWNER)==want&0xFFFFFFFF,"Signed quest member check")

    def member(selector=0,first=46,second=24):
        m.put(OWNER+link,u32(MEMBER))
        m.put(MEMBER+0x64,u32(origin))
        m.put(OWNER+0xAD0E,bytes([selector]))
        m.put(origin,bytes(0x500))
        m.put(origin+0x28,u32(0x100))
        m.put(origin+0x100+4*selector,u32(0x200))
        m.put(origin+0x200,u32(first))
        m.put(origin+0x228,u32(second))

    for pick,arg,pair in itertools.product((0,1,4,5),range(5),
            ((0x1002E,24),(46,0xFFFFFFFF),(0xFFFFFFFF,46),(0,0x20002))):
        first,second = pair
        member(pick,first,second)
        want = 0 if (pick>=5 or arg>=2 or first==0xFFFFFFFF or pair[arg]==0xFFFFFFFF) else pair[arg]&65535
        require(invoke(14007,OWNER,arg)==want,"Wrong member selector or lane")
    m.put(origin+0x100+16,bytes(4))
    m.put(OWNER+0xAD0E,b"\x04")
    require(invoke(14007,OWNER,0)==0,"Null set offset")
    m.put(OWNER+link,bytes(4))
    require(invoke(14007,OWNER,1)==0,"Null member")

    # Confirm the actual roster reader, including the lower-side caveat.
    for i in (-1,0,1,30,31,32,33):
        m.put(ROSTER+0x18+4*i,u32(RESULT))
        require(invoke(13578,ROSTER,i&0xFFFFFFFF)==(RESULT if i<32 else 0),"Signed roster index")
        m.put(ROSTER+0x18+4*i,u32(0))

    queue = call(1458,0x268)
    require(queue==call(1461,0xE4)==call(1478,0x124) and
            lit(1458,0xCCC)==lit(1461,0x250)==lit(1478,0x344),"Inconsistent submit route")
    m.bind(lit(1458,0xCCC),ROSTER)
    for selector,raw,session_mode,value in itertools.product((0,1,2,3,4,5,6,15,16,17,18,19,20),
                                                            (0,1),(0,1),(102,10000)):
        reset()
        member()
        m.put(SESSION+0xCB8,bytes([session_mode]))
        m.put(SESSION+0xC8C,u32(selector|0x100))
        m.put(SESSION+0xD72,b"\x01")
        m.put(OWNER+quest,u32(value))
        m.put(origin+0x8C,bytes([raw]))
        m.put(INTRO,bytes(0x100))
        invoke(1461,INTRO,stubs={queue:lambda *_:0})
        allowed = selector in (17,18,19) or (not raw and selector in (1,2,3,4,5,15))
        hit = int(bool(session_mode and value<=9999 and allowed))
        require([e[:3] for e in m.events]==[(queue,ROSTER,INTRO+0x3C)]*hit
                and m.get(INTRO+0x15,1)==m.get(INTRO+0x3C,1)==bytes([hit]) and
                bool(m.word(INTRO+0x40))==bool(hit),"Secondary intro selection")

    for value,pick,word in itertools.product(values,(0,5),(0xFFFFFFFF,46)):
        reset()
        member(pick,word,0xFFFFFFFF)
        m.put(SESSION+0xD72,b"\x01")
        m.put(OWNER+quest,u32(value))
        m.put(INTRO,bytes(0x100))
        lo = value&0xFFFF
        allowed = lo==1 or 10000<=lo<=19999 or 60000<=lo<61000 or lo>62000
        hit = int(bool(allowed and pick<5 and word==46))
        got = invoke(1478,INTRO,value,stubs={queue:lambda *_:0})
        require(got==46*hit and [e[:3] for e in m.events]==[(queue,ROSTER,INTRO+0x24)]*hit and
                m.get(INTRO+0x15,2)==bytes([hit])*2,"Member-driven intro")

    # Follow the intact intro chain. Intercept only the final submission.
    for state,bit,code in itertools.product((0,1),(0,1),(102,11023)):
        reset()
        member()
        m.put(SESSION+0xD72,bytes([state]))
        m.put(OWNER+quest,u32(code))
        m.put(OWNER+field,u32(11023 if code==102 else 102))
        m.put(flags+bits,bytes(384))
        m.put(flags+bits+4*(1454//32),u32(bit<<1454%32))
        m.put(INTRO,bytes(0x100))
        invoke(1458,INTRO,stubs={queue:lambda *_:0})
        hit = int(bool(code==11023 or state or not bit))
        require([e[:3] for e in m.events]==[(queue,ROSTER,INTRO+0x24)]*hit and
                m.get(SESSION+0xCBF,1)==m.get(INTRO+0x15,1)==bytes([hit]),
                "Full synthetic intro path")

    notify = call(13957,132)
    require(notify==call(13957,172)==call(13957,212),"Separate threshold consumers")
    end,find = call(13957,92),call(13957,252)
    m.bind(lit(13957,324),ROSTER)
    for value,old,amount in itertools.product((100,102,0x10064),(-1,0,1,2,3,99,100,101,102,299,
                                                                300,301,499,500,501,999),(0,1,2,101,650)):
        reset()
        m.put(OWNER+quest,u32(value))
        m.put(OWNER+field,h16(old&0xFFFF)+h16(0xA1A1))
        m.put(OWNER+0x803C,u32(606))
        invoke(13957,OWNER,amount,stubs={notify:lambda *_:0,end:lambda *_:0,find:lambda *_:0})
        change = value!=100 and old>0
        now = max(0,old-amount) if change else old
        gate = (100 if now<100 else 300 if now<300 else 500 if now<500 else None)
        crossed = change and now>0 and gate is not None and old>=gate
        expect = [(notify,17,gate//10)] if crossed else []
        expired = change and now==0
        if expired:
            expect = [(end,OWNER,2)]
        if change:
            expect += [(find,ROSTER,i) for i in range(32)]
        require(m.get(OWNER+field,8)==h16(now&65535)+h16(0xA1A1)+u32(value)
                and [ev[:3] for ev in m.events]==expect and (not expired or m.events[0][3]==606)
                and m.get(SESSION+0x2E60,1)==bytes([int(expired)]),"Signed counter or events")

    # The end path either writes phase five here or passes that value on the stack.
    gate,send = call(13843,24),call(13843,116)
    final_branch = row[13843]+144
    pair = decode_arm(final_branch,load_word(image,final_branch))
    require(pair and not pair[1] and lit(13843,148)==session and lit(13843,152)+4==root
            and lit(13843,156)==phase+1,"End path gate")
    leave = pair[0]

    def handoff(machine,*args):
        require(machine.word(machine.uc.reg_read(machine.a.UC_ARM_REG_SP))==5 and args[3]==0,
                "End phase on stack")
        return 0

    for is_local,bit,sub in itertools.product((0,1),(0,1),(0,5,6,7)):
        reset()
        m.put(OWNER+quest+20,u32(bit<<30))
        m.put(OWNER+phase,bytes([3,sub]))
        invoke(13843,OWNER,2,606,stubs={gate:lambda *_:is_local,send:handoff,leave:lambda *_:0})
        routed = bool(is_local and not bit and sub!=6)
        require(len(m.events)==2 and m.events[1][:4]==(send if routed else leave,OWNER,2,606)
                and m.get(OWNER+phase,2)==bytes((3 if routed else 5,sub)),"End phase path")

    # Use the stock integer division and derived time fields. The destination comes from a stub.
    m.bind(lit(13908,472),CLOCK)
    for value,state,edge,marker,rate in itertools.product((100,102,0x10066),(0,4,5,7,8),
                                                         (0,1),(0,1,2),(30.0,59.75)):
        reset()
        m.put(CLOCK+0x2C,struct.pack("<f",rate))
        m.put(OWNER+quest,u32(value))
        m.put(OWNER+field,u32(99))
        m.put(OWNER+phase,bytes([state]))
        m.put(OWNER+lit(13908,468),u32(edge<<30))
        m.put(OWNER+lit(13908,484),bytes([marker]))
        m.put(OWNER+0x803C,u32(90)+u32(3670))
        m.put(OWNER+quest+12,u32(2))
        m.put(SESSION+0x48,u32(778))
        m.put(RESULT,b"\xA5"*32)
        invoke(13908,OWNER,stubs={call(13908,16):lambda *_:RESULT})
        count = 3670 if edge else 120*int(rate)-90
        mode = {4:1,5:2,7:1}.get(state,0)
        expect = struct.pack("<IIIHBBB",count,count//int(rate)//60,778,value&65535,mode,edge,int(marker==1) if edge else 0xA5)
        require(m.get(RESULT,32)==expect+b"\xA5"*15 and len(m.events)==1,
                "Snapshot fields or signed quotient")

    # The regional implementations have different lengths. Compare the actual writes and calls.
    byte_count = 244 if jp else 224
    m.bind(lit(13786,328 if jp else 308),MISC)
    require(lit(13786,324 if jp else 304)==quest,"Wrong reset displacement")
    x,y,z = call(13786,byte_count+4),call(13786,byte_count+16),call(13759,16)
    for idx,existing in itertools.product((13759,13786),(0,inline,MEMBER)):
        reset()
        m.put(OWNER+link,u32(existing))
        m.put(OWNER+quest,u32(102))
        m.put(OWNER+field,u32(99))
        m.put(OWNER+phase,bytes((7,1)))
        if existing:
            m.put(existing+0x64,u32(inner))
        more = [0xAD60,0xD488,0xEAA4] if jp else [0xAD64,0xDC90,0xF2AC]
        for pos in more:
            m.put(OWNER+pos,u32(163))
        invoke(idx,OWNER,stubs={x:lambda *_:0,y:lambda *_:0,z:lambda *_:0})
        wrapper = idx==13759
        require([ev[0] for ev in m.events]==([z,x,y] if wrapper else [x,y])
                and not m.word(OWNER+link) and not m.word(OWNER+quest) and m.word(OWNER+field)==99
                and (not existing or not m.word(existing+0x64)),"Manager detach order")
        require(m.get(OWNER+phase,2)==(bytes(2) if wrapper else bytes([7,1])) and
                all(m.word(OWNER+pos)==(0 if wrapper else 163) for pos in more),"Wrapper field reset")
    require(set(m.summary)==row.keys(),"Missing stock quest replay")
    return m.summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Quest count mismatch")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
