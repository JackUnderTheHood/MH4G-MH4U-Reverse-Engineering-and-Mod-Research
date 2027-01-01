"""Exercise departure conditions, score thresholds and actor arbitration on three stock programs."""
from __future__ import annotations

import itertools
import struct

from actor_probes import jump, load_word
from entry_checks import recover, targets
from native_index import require
from replay_native import Replay, ARENA, h16, u32
from scoring_probes import O, S, PEER, HUNTERS, primary, MAN, zero, yes, f32
from selection_probes import floats
from stock_flow import REGIONS

REC = ARENA+0xA0000
REC2 = ARENA+0xA1000
MAP = ARENA+0xA2000
AREA = ARENA+0xA3000
TABLE = ARENA+0xA4000
LIMIT = ARENA+0xA5000
ALT = ARENA+0xA6000
CTX = ARENA+0xA7000
DRAWS = CTX
PS = PEER+0x1000


def lookup(images):
    found = recover(images,{24179:(0,0x8C),15865:(0,0x408),16519:(44,0x2C0),3637:(0,72),16120:(0,0x1B4),16126:(0,0x1E4),16176:(0,0x124),
             16179:(0,0x8C),16207:(0,0x74),16314:(0,100),16362:(0,0x388),
             16368:(0,0x1D0),16378:(0,0x2FC),16477:(0,80),16486:(0,0x94),
             13539:(0,0x4C),13567:(0,0x1E8),16426:(0,0xA0),16183:(0x48,0x1E4)})
    for reg,row in found.items():
        image = images[reg]
        targets(image,row,[(15865,0x2E0,19237),(15865,0x2F0,19237),(16519,0xD8,3637),(16519,0x3D0,16368),(16519,0x3E0,3637),
            (16120,0x18C,3637),(16126,0xC8,16176),(16126,0x124,13539),
            (16176,0xD4,13539),(16179,0x40,16176),(16183,0xA8,16426),(16183,0xD0,16426),
            (16183,0x140,16426),(16183,0x1B0,16426),(16362,0x70,16486),(16362,0x80,16486),
            (16362,0x1E0,16176),(16362,0x2A8,16176),(13567,0x20,24179),(16368,0x14C,16426),(16368,0x17C,16426),
            (16378,0x3C,16314),(16378,0xCC,13535),(16378,0x204,13535),
            (16426,0x48,13539),(16426,0x78,13567)])
        require(len({jump(image,row[k]+off) for k,off in ((16120,0x2C),(16126,0xFC),(16176,0x28),
                (16362,0x40),(16378,0x10C),(16426,0x2C))})==1,"Parameter getter")
        require([load_word(image,row[16183]+44+4*i)-row[16183] for i in range(7)]==
                [0x48,0x80,0xB8,0x1C0,0x154,0x1E4,0x58],"Route switch")
    return found


def setup(image,reg,row):
    m = Replay(image,reg)
    def call(i,off):
        return jump(image,row[i]+off)
    def lit(i,off):
        return load_word(image,row[i]+off)
    def invoke(i,*args,stubs=None,stack=()):
        return m.run(i,row[i],O,*args,stubs={**hooks,**(stubs or {})},stack=stack)
    def request():
        return tuple(m.get(S+0x1F1,4))
    def clear():
        m.put(S+0x1F1,bytes([0,0,35,42]))
        m.put(S+0x1F8,bytes(8))
        m.put(S+0x7E70,b"\0")
    def reset():
        m.put(S,bytes(0x8000))
        m.put(O+0xE28,u32(S))
        m.put(REC,bytes(0x8000))
        m.put(S+0x14B,b"\5\1")
        m.put(S+0x1C0,b"\1")
        m.put(PEER+0xE28,u32(PS))
        m.put(PS,bytes(0x8000))
        m.put(PS+0x140,b"\1")
        m.put(PS+0x14C,b"\1")
        m.put(PS+0x1C0,b"\2")
        m.put(CTX+0xC8C,u32(5))
        m.put(REC+0x30,u32(MAP))
        m.put(MAP,b"\5\0\0\0"+u32(TABLE)+b"\xff")
        for k in range(6):
            m.put(TABLE+k*4,u32(TABLE+0x100+16*k))
            m.put(TABLE+0x100+16*k,bytes(int(i!=k) for i in range(6)))
        clear()
    def get_record(cpu,_,key,*args):
        return REC if key==cpu.get(S+0x1C0,1)[0] else REC2
    hooks = {call(16120,0x2C):get_record,call(16120,0xF8):lambda cpu,_,k,*args:PEER if k==1 else 0,
             call(16120,0x7C):lambda cpu,_,k,*args:k,call(13567,32):lambda *_:6}
    m.bind(lit(16126,0x1E4),MAN)
    m.bind(lit(16477,80),CTX)
    require(lit(16120,0x1CC)==lit(16477,80),"Draw bank and scene share one context")
    require(lit(16426,0xA8)==lit(16477,80)==lit(13567,0x1EC)==lit(16368,0x1D0),"Scene manager")
    return m,invoke,call,lit,request,clear,reset


def residence(f,row):
    m,invoke,call,lit,request,clear,reset = f
    for seed in (0,1,2,77,192,1000,15000,32768,65535):
        for lane in (0,1,3):
            m.put(DRAWS+32,h16(seed)*4)
            out = m.run(3637,row[3637],DRAWS,lane)
            expect = (176*(seed or 1))%65363
            require(out==expect and m.get(DRAWS+32,8)==h16(seed)*lane+h16(expect)+h16(seed)*(3-lane),
                    "Shared draw lane")
    for incoming,mode,gate,conditional in itertools.product((-1,0,1,3600),(0,1),(0,1),(0,32)):
        reset()
        m.put(S+0x7A34,floats(incoming))
        m.put(S+0x53A,bytes([gate]))
        m.put(S+0x7E80,bytes([conditional]))
        m.put(S+0x34C,bytes([mode]))
        invoke(16314)
        want = 720 if incoming>0 else 3600 if gate or conditional else 2700
        require(m.get(S+0x1FC,4)==floats(want),"Recheck delay")
    for scene,room,active,foreign,group in itertools.product((0,1),(1,3),(0,1),(0,1),(7,11,12,14)):
        reset()
        m.put(REC+0x3C,u32(MAP if scene else 0))
        m.put(TABLE,struct.pack("<Bx3hBx3h",1,31,-9,77,255,41,19,-17))
        m.put(S+0x14C,bytes([room]))
        m.put(S+0x378,floats(300))
        m.put(PS+0x14C,bytes([room+foreign]))
        m.put(PS+0x1B4,u32(active))
        m.put(PS+0x1CA,bytes([group]))
        m.put(DRAWS+34,h16(1))
        invoke(16120)
        a,b,c = (31,-9,77) if room==1 else (41,19,-17)
        if not scene:
            a,b,c = 0,0,18000
        elif active and group==7:
            a /= 2
        require(m.get(S+0x36C,16)==floats(c,a,b,0) and m.get(S+0x799E,2)==h16(176),"Scene values")
    for limit,amount,gate in itertools.product((-1,0,1,14400),(5399,5400,5401,5871.162),(0,1,2)):
        reset()
        m.put(S+0x36C,floats(limit,5400,0,amount))
        m.put(S+0x34C,bytes([gate]))
        success = limit<=0 or gate==0 and amount>5400
        require(invoke(16207)==success and request()==((1,0,2,255) if success else (0,0,35,42)),
                "Reason two strict boundary")
    for index in range(256):
        require(invoke(13535,index)==int(index in (*range(112,116),*range(119,123))),"Special class")


def peer_cases(f,row):
    m,invoke,call,lit,request,clear,reset = f
    levels = ((10,20,40,60,100),(40,40,60,100,100),(60,80,100,100,100))
    for level,timer in itertools.product(range(3),(-1,0,1,720,721,1440,1441,2160,2161,2880,2881,3600,4000)):
        reset()
        m.put(REC+9,b"\2")
        m.put(REC2+9,bytes([level+1]))
        m.put(S+0x34C,b"\1")
        m.put(S+0x7A34,floats(timer))
        bucket = max(0,min(4,int(f32(f32(3600-timer)*f32(1/720)))))
        cap = levels[level][bucket] if timer>0 else (0,15,30)[level]
        for draw in sorted({0,1,99,100,65535,0xFFFFFFFE,max(0,cap-1),cap,cap+1,cap+100}):
            clear()
            value = invoke(16378,draw)
            expected = draw%100<cap
            require(value==expected and request()==((1,0,0,255) if expected else (0,0,35,42)) and
                    m.get(S+0x7E70,1)==bytes([int(expected and timer>0)]),"Peer table or draw residue")
    for event,gate,flag,draw in itertools.product((0,1),(0,1,2),(0,1,2,4,8,16),(0,59,60,99)):
        reset()
        m.put(REC+9,b"\1")
        m.put(REC2+9,b"\3")
        m.put(S+0x34C,bytes([gate]))
        m.put(S+0x7A34,floats(3600))
        m.put(S+0x7A38,h16(flag))
        m.put(S+0x1FC,floats(event))
        expected = bool(not event and (gate!=1 or flag&14 or draw<60))
        require(invoke(16378,draw)==expected and m.get(S+0x1FC,4)==floats(1 if event else 720),
                "Reason zero gate or forced request")

    for kind,both,active,area,action in itertools.product(
            (2,3,0x51,0x54,0x55,0x56,0x57,0x68,0x7B),(0,1),(0,1),(1,2),(7,11,12,14)):
        reset()
        m.put(S+0x7A34,floats(3600))
        m.put(S+0x34C,b"\1")
        m.put(REC+9,b"\1")
        m.put(REC2+9,b"\3")
        m.put(PS+0x1C0,bytes([kind]))
        m.put(PS+0x140,bytes([active]))
        m.put(PS+0x14C,bytes([area]))
        m.put(PS+0x1CA,bytes([action]))
        m.put(REC+0x5C,u32(LIMIT))
        m.put(LIMIT,h16(4)+h16(3)+h16(0))
        m.put(S+0x1B4,u32(1))
        m.put(PS+0x1B4,u32(both))
        cap = (60 if kind==2 else 40 if both else 10) if active and area==1 and action==7 else 10
        require(invoke(16378,30)==(30<cap),"Peer filter and exception flags")


def reason_cases(f,row):
    m,invoke,call,lit,request,clear,reset = f
    for scene,a,b in itertools.product((5,13),(0,1),(0,1)):
        reset()
        m.put(CTX+0xC8C,u32(scene))
        m.put(S+0x203,bytes([a,0,b]))
        value = invoke(16477)
        require(value==(2 if scene==13 and a else 1 if scene==13 and b else 0) and
                request()==(int(scene==13 and a),0,35,42),"Old reason preservation")

    for flag,target,allowed in itertools.product((0,1),(1,2),(0,1)):
        reset()
        m.put(S+0x7AC8,bytes([flag,target]))
        m.put(REC+0x34,u32(LIMIT))
        m.put(LIMIT,b"\5\0\0\0"+u32(LIMIT+32)+b"\xff")
        m.put(LIMIT+32,bytes([2 if allowed else 3,255]))
        expected = bool(flag and target!=1 and allowed)
        require(invoke(16179)==expected and request()==((1,0,6,2) if expected else (0,0,35,42)),
                "Reason six list and destination")
    for a,b,prior,valid in itertools.product((1,2,3),(1,2,3),(0,1),(0,1)):
        reset()
        m.put(MAN+0xAA8,u32(2))
        for k,area in enumerate((2,3)):
            m.put(HUNTERS[k]+0xE30,u32(HUNTERS[k]+0x1000))
            m.put(HUNTERS[k]+0x1009,bytes([1 if k and prior else area]))
            m.put(HUNTERS[k]+0x1371,bytes([0 if valid else 8]))
        m.put(TABLE+0x112,bytes([a,b]))
        value = invoke(16126,stubs={call(16126,0x44):primary,call(16126,0x6C):zero,call(16126,0x80):yes})
        answer = 0 if not valid else 1 if prior else 2
        require(value==answer and request()==((1,0,9,2 if a<=b else 3) if answer==2 else (0,0,35,42)),
                "Reason nine candidate order or same-area veto")

    for level in (0,1,5,6,10,11):
        reset()
        m.put(S+0x520,h16(level))
        m.put(LIMIT,h16(5)+h16(21)+h16(10)+h16(70)+h16(65535))
        require(invoke(16486,LIMIT)==(21 if level<=5 else 70 if level<=10 else 0),"Rate breakpoints")
    for draw,gate,earlier,peer,delay in itertools.product((0,24,25,54,55,99,124),(0,1),(0,1),(0,1,2),(0,1)):
        reset()
        m.put(S+0x374,floats(100,99 if earlier else 100))
        m.put(S+0x34C,bytes([gate]))
        m.put(S+0x1F8,floats(delay))
        m.put(LIMIT,h16(10)+h16(25)+h16(65535))
        m.put(LIMIT+16,h16(10)+h16(55)+h16(65535))
        m.put(PS+0x14C,b"\2")
        m.put(ALT,b"\1")
        m.put(ALT+10,b"\4")
        def direct(cpu,manager,index,output,_):
            cpu.put(output,u32(PEER))
            return int(peer==1)
        value = invoke(16362,3,draw,LIMIT,stack=(LIMIT+16,),
             stubs={call(16362,0x138):lambda *_:1 if peer else 65535,call(16362,0x184):direct,
                    call(16362,0x258):lambda *_:ALT if peer==2 else 0})
        screen = bool(delay or (gate and earlier))
        admitted = not screen and draw%100<(25 if peer else 55)
        result = (1,0,4 if peer else 3,(3,2,4)[peer]) if admitted else (0,0,35,42)
        require(value==int(admitted) and request()==result and
                m.get(S+0x1F8,4)==floats(delay if screen or admitted else 1800),
                "Reasons three and four, recheck interval")


def route_cases(f,row):
    m,invoke,call,lit,request,clear,reset = f
    reset()
    for scene in (0,5,6,13):
        result = invoke(13539,MAP,scene)
        expect = TABLE if scene==5 else lit(13539,76) if scene==13 else 0
        require(result==expect,"Scene-to-graph lookup")
    for area,limit in itertools.product((1,2,3,255),(0,1,2)):
        reset()
        m.put(REC+0x34,u32(LIMIT))
        m.put(LIMIT,b"\5\0\0\0"+u32(LIMIT+32)+b"\xff")
        m.put(LIMIT+32,bytes([1,2,3,255]))
        m.put(TABLE+0x112,bytes([255 if limit==0 else limit]))
        allowed = area in (1,3) or area==2 and limit>0
        require(invoke(16176,5,area)==allowed,"Destination admission")
    for route,choice in itertools.product((0,1,2,255),(0,1,2,3)):
        reset()
        # Nodes 2 and 3 are one hop away and equally close to node 5.
        m.put(TABLE+0x110,bytes([255,0,1,1,255,route]))
        m.put(S+0x799E,h16(choice))
        raw = m.run(13567,row[13567],0,TABLE,1,5,stubs={call(13567,32):lambda *_:6},stack=(choice,1))
        via = invoke(16426,1,5)
        expect = 255 if route==255 else 5 if route<=1 else 2+choice%2
        require(raw==expect and via==(5 if expect==255 else expect),"Hop selection and direct fallback")
    for mode,operand,prior,active in itertools.product((0,1,2,3,4,5,6,7),(1,5,253),(0,1),(0,1)):
        reset()
        m.put(TABLE+0x110,bytes([255,0,1,1,255,2]))
        m.put(LIMIT,bytes([mode,operand]))
        m.put(S+0x1F1,bytes([active,prior,2,5]))
        hooks = {call(16183,0x118):yes,call(16183,0x164):zero,
                 call(16183,0x180):zero,call(16183,0x1CC):lambda *_:3}
        invoke(16183,LIMIT,stubs=hooks)
        end = 5 if operand==253 else operand
        via = 2 if end==5 else 1
        a,b = {0:(255,255),1:(via,end),2:(via,via),3:(3,3),4:(3,3),
               5:(254,254),6:(end,end),7:(255,255)}[mode]
        flag = int(bool(prior or active and b!=255 and a not in (1,255)))
        require(m.get(S+0x201,2)==bytes([a,b]) and m.get(S+0x1F2,1)==bytes([flag]),
                "Area operand or transition bit")

    for handled,sample in itertools.product((0,1),(0,121,65535)):
        reset()
        m.put(S+0x1B4,u32(512))
        m.put(S+0x1F1,bytes([1,1,6,2]))
        m.put(S+0x7A66,b"\1")
        m.put(O,u32(ALT))
        entry = row[16179]
        m.put(ALT+0x108,u32(entry))
        def dispatch(cpu,actor,number,*_):
            require(actor==O and number==sample,"Decision argument")
            return handled
        invoke(16368,sample,stubs={entry:dispatch})
        require(request()==((1,1,6,2) if handled else (0,0,0,255)) and
                m.get(S+0x7A66,1)==bytes([0]),"Decision follow-up")


def joined(f,row,image):
    m,invoke,call,lit,request,clear,reset = f
    m.bind(lit(16519,0x338),ARENA+0xB0000)
    require(m.word(call(16519,0x77C)+60)==lit(16519,0x33C)==lit(16477,80),"Interpreter context")
    accept = jump(image,call(16519,0x77C)+52)
    vec = lit(16519,0x344)
    require(0x100000+len(image)<=vec<0x02000000 and vec%4096<=4084,"Unexpected default vector")
    m.uc.mem_map(vec&~4095,4096,m.lib.UC_PROT_READ)
    program = ARENA+0xC0000
    for seed,block in itertools.product(range(1,11),(0,1)):
        reset()
        m.put(S+0x1B4,u32(512))
        m.put(S+0x1F2,bytes([block]))
        m.put(REC+9,b"\1")
        m.put(REC2+9,b"\3")
        m.put(S+0x34C,b"\1")
        m.put(S+0x7A34,floats(3600))
        m.put(O,u32(ALT))
        m.put(ALT+0x108,u32(row[16378]))
        m.put(S+0xB04,u32(program)+u32(program+128))
        m.put(program,u32(program+96))
        m.put(program+96,u32(program+128))
        m.put(program+128,bytes([0,7,18,255]))
        m.put(CTX+34,h16(seed))
        invoke(16519,0,0,stubs={accept:zero,call(16519,0x370):zero})
        first = (176*seed)%65363
        ok = first%100<60
        want = (0,1,35,42) if block else (1,0,0,255) if ok else (0,0,0,255)
        require(m.trace.count(row[3637])==2-block and m.trace.count(row[16378])==1-block and
                m.get(CTX+34,2)==h16(first if block else 176*first%65363) and request()==want and
                m.events[-1]==(accept,O,7,18,0),"Interpreter draw or dispatch")
    require(m.summary.pop(16519)==20,"Integrated launches")


def clocks(f,row):
    m,invoke,call,lit,request,clear,reset = f
    m.bind(lit(15865,0x8F0),MAN)
    stubs = {call(15865,k):zero for k in (0x14,0x40,0x48,0x50,0x58,0x2D0,0x3D4,0x4B4,
                                            0x5F4,0x600,0x64C,0x768,0x828,0x854)}
    stubs.update({call(15865,0x60):lambda *_:REC2,call(15865,0x1F4):primary,call(15865,0x204):yes})
    for dt,gate,slow,old,mask in itertools.product((0.25,1,2.5),(0,1,2),(0,1,2),
                                                  (0,1,53999,54000),(0,1,3,4)):
        reset()
        m.put(O+20,floats(dt))
        m.put(S+0x34C,bytes([gate]))
        m.put(S+0x554,bytes([int(slow==1)]))
        m.put(S+0x7E80,bytes([int(slow==2)]))
        m.put(S+0x36C,floats(old,120,200,old))
        m.put(S+0x1F8,floats(2,5))
        m.put(REC2+0x84,floats(1.5))
        for j,actor in enumerate(HUNTERS):
            m.put(actor+0xE30,u32(actor+0x1000))
            m.put(actor+0x1009,bytes([2 if mask==4 else 1]))
            m.put(actor+0x1478,u32((1<<25) if mask==4 or (1<<j)&mask else 0))
        invoke(15865,stubs=stubs)
        left = old-(dt*(2.5 if mask in (1,3) else 1) if gate==1 and old>0 else 0)
        accum = f32(old+f32((f32(0.6) if slow else 1)*dt)) if old<54000 else old
        require(m.get(S+0x36C,16)==floats(left,120,200,accum) and
                m.get(S+0x1F8,8)==floats(max(2-dt,0),5-dt),"Two clocks and expiry limits")


def counts(f,row):
    m,invoke,call,lit,request,clear,reset = f
    reset()
    require(lit(24179,0x8C)==lit(16477,80),"Scene provider")
    source = lit(24179,0x90)
    sizes = m.get(source,22)
    for scene in range(256):
        if scene!=13:
            m.put(CTX+0xC8C,u32(scene+0x8000))
            require(m.run(24179,row[24179],O)==(sizes[scene] if scene<22 else 0),"Fixed room count")
    m.put(CTX+0xC8C,u32(13))
    for at,code in itertools.product(range(7),(0,1,2,3)):
        m.put(O+0x71C,bytes(7*4))
        m.put(O+0x71C+at*4,bytes([code]))
        expect = at+2 if code==1 else at+1 if code==2 else 7
        require(m.run(24179,row[24179],O)==expect,"Dynamic scene extent")
    reset()
    for a,b in itertools.product((-1,1,2,3,4),repeat=2):
        m.put(TABLE+0x110,bytes([255,0,1,1,255,2]))
        m.put(TABLE+0x125,bytes([a&255]))
        m.put(TABLE+0x135,bytes([b&255]))
        require(invoke(16426,1,5)==(2 if a<=b else 3),"Signed neighbor comparison")


def exercise(image,reg,row):
    f = setup(image,reg,row)
    for check in (residence,peer_cases,reason_cases,route_cases,counts,clocks):
        check(f,row)
    joined(f,row,image)
    require(set(f[0].summary)==set(row)-{16519,19237},"Missing departure probe")
    return f[0].summary


def survey(images):
    starts = lookup(images)
    counts = [exercise(images[r],r,starts[r]) for r in REGIONS]
    require(counts[0]==counts[1]==counts[2],"Departure invocation counts")
    return {i:(*(starts[r][i] for r in REGIONS),n) for i,n in counts[0].items()}
