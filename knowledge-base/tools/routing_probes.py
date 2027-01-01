"""Check action publication, program priority, weighted rows and reaction thresholds."""
from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, STACK, u32, h16

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
CHILD = ARENA+0x50000
PARAM = ARENA+0x60000
SYS = ARENA+0x70000
VT = ARENA+0x80000
SPEC = ARENA+0x90000
QUEST = ARENA+0xa0000
HUNTERS = ARENA+0xd0000
STARTS = (4486,15799,15838,15875,15890,15925,16118,16128,16195,16222,16238,16239,
          16264,16265,16316,16409,16416,16465,16489)


def lookup(images):
    spans = {15799:0x5e4,16238:0x1a8,16409:0x368,16465:0xb8,16489:0xe0,16222:0xd4,
             16264:0xb8,16128:0x250,16316:0x11c,16416:0x108,15875:0xe8,16265:0xa0}
    starts = recover(images,{i:(0,n) for i,n in spans.items()})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((15799,0xd4,16316),(15799,0xfc,16316),(15799,0x1ac,16248),
                      (15799,0x1ec,3637),(15799,0x2a0,15880),(15799,0x3f8,16221),
                      (15799,0x458,16466),(15799,0x488,16221),(15799,0x4e8,16466),
                      (15799,0x55c,15875),(15799,0x7b4,16222),(15799,0x7cc,16222),
                      (15799,0x7e0,15981),(15799,0x7f4,16021),(15799,0x800,16416),
                      (16222,0x18,16221),(16222,0x80,4486),(15875,8,16221),
                      (16416,0x8c,16339),(16416,0xd0,10206),(16416,0xec,10206),
                      (16238,0x84,16118),(16238,0xe0,19237),(16238,0x130,16068),
                      (16238,0x150,16292),(16238,0x160,16519),(16238,0x180,16118),
                      (16409,0x64,16292),(16409,0x74,15838),(16409,0x188,16184),
                      (16409,0x19c,16265),(16409,0x1a8,16239),(16409,0x1dc,16465),
                      (16409,0x228,16489),(16409,0x31c,15890),(16409,0x358,16292),
                      (16465,0x74,19110),(16465,0x8c,15948),(16489,0x6c,13535),
                      (16489,0x9c,19110),(16489,0xb4,15948),(16316,0x48,16221),
                      (16316,0xcc,16221),(16265,8,15936),(16265,0x14,16195),
                      (16265,0x40,15925),(16265,0x4c,16316),(16195,4,16221),
                      (16264,0x54,16221),(16264,0x88,16080),(16264,0xec,16080),
                      (16128,0x2c,16221),(16128,0x64,13743),(16128,0x10c,16221),
                      (16128,0x1b4,16080),(16128,0x1dc,16381),(16128,0x1f0,16221)))
        for i,p,j,d in ((15925,12,16264,32),(16264,0xb8,16316,0),(16264,0x108,16316,0),
                        (16264,0x128,16316,0),(16265,0xa0,16128,0),(16239,4,16409,0)):
            require(tail(im,r[i]+p)==r[j]+d,"Continuation identity")
        for name,i,p in (("system",15799,0x5e4),("tuning",15799,0x5f4),("quest",16128,0x254),
                         ("players",16465,0xb8),("manager",16489,0xec)):
            r[name] = load_word(im,r[i]+p)
        require(r["players"]==load_word(im,r[16489]+0xe0) and
                r["tuning"]==load_word(im,r[15875]+0xe8),"Global slot identity")
    return starts


class Routing(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(system=SYS,tuning=DATA,quest=QUEST,players=HUNTERS,manager=SPEC)
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(VT+0xb8,u32(r[16238]))
        self.put(VT+0x14c,u32(r[16238]))
        self.params = {r[16221]:const(PARAM)}

    def clear(self):
        for p in (STATE,PEER,PARAM,DATA,CHILD):
            self.put(p,bytes(0x8000))


def weights(m):
    m.clear()
    for value in (0,1,9,255,0x8000,65535):
        for total in (1,2,5,6,7,1024,32767):
            require((m.call(4486,value,total),m.uc.reg_read(m.regs[1]))==divmod(value,total),
                    "Quotient and remainder")
    for rows in ((),((0,75),),((2,125),(3,50)),((1,25),(0,50),(1,75)),
                 ((32767,60),(1,20)),((1,-50),)):
        m.put(DATA,b"".join(struct.pack("<hh",*row) for row in rows)+h16(65535))
        m.put(CHILD+0x18,u32(DATA))
        m.put(CHILD+0x20,u32(DATA))
        total = sum(x for x,y in rows)
        for source,root,branch in product((*range(12),65535),range(4),(0,1)):
            m.put(STATE+0x1d2,h16(source))
            m.put(PARAM+0x70,u32(CHILD if root>=2 else 0))
            m.put(CHILD+(0x20 if branch else 0x18),u32(DATA if root==3 else 0))
            ok = root==3 and 0<total<=32767
            result = 1
            if ok:
                index = source%total
                for weight,value in rows:
                    index -= weight
                    if index<0:
                        result = value/100
                        break
            m.call(16222,OWNER,branch,stubs={m.r[16221]:const(PARAM if root else 0)})
            require(m.bits()==f32(result) and (m.r[4486] in m.trace)==ok,"Weighted percentage")


def aim(m):
    m.clear()
    r = m.r
    m.put(STATE+0x198,f32(8,2,3))
    for dist,group,program,gate in product((0,1,0.000001),(0,9,10,11,12,13),(0,13),(0,1)):
        m.put(STATE+0x218,f32(8+3*dist,2+2*dist,3+4*dist))
        m.put(STATE+0x1ca,[group])
        m.put(STATE+0xb0c,[program])
        m.put(STATE+0x77ac,bytes([51]*8))
        calls = []
        def direction(t,*args):
            calls.append((t.bits(),t.bits(1)))
            return 300*len(calls)
        on = dist==1 and not gate and not program and group not in (10,11,12)
        m.call(16416,OWNER,gate,stubs={r[10206]:direction},allow=((STATE+0x77ac,8),))
        require(calls==[(f32(-2),f32(5)),(f32(3),f32(4))]*on and
                m.get(STATE+0x77ac,8)==u32(300*on)+u32(600*on),"Pitch and yaw service arguments")


def modes(m):
    m.clear()
    m.put(PARAM+0x70,u32(DATA))
    m.put(DATA+8,u32(7))
    for mode,flags,extra,src,modifier in product(range(4),(0,1,0x80001,0x80000),(0,32),
                                                 (0,CHILD),(0,1,2)):
        m.put(PARAM+0x30,u32(src))
        m.put(CHILD,h16(65529))
        m.put(STATE+0x1b4,u32(flags))
        m.put(STATE+0x559,[6])
        m.put(STATE+0x524,f32(0.5))
        m.put(STATE+0x7904,u32(extra))
        m.put(STATE+0x53a,[modifier==1])
        m.put(STATE+0x7e80,[32*(modifier==2)])
        out = mode if flags==1 else 0
        t = 0.5 if out!=2 else (-7 if src else 7200)+420*bool(extra and modifier)
        m.call(16316,OWNER,mode,stubs=m.params,
               allow=((STATE+0x51c,1),(STATE+0x559,1),(STATE+0x524,4)))
        require(m.get(STATE+0x51c,1)[0]==out and m.get(STATE+0x559,1)[0]==6+(out==2)
                and m.get(STATE+0x524,4)==f32(t),"Mode constraints")
    for enabled,counter,amount in product((0,1),(0,1,30,31,255),(17,201)):
        m.put(PARAM+0x40,u32(CHILD*enabled))
        m.put(CHILD,h16(20))
        m.put(CHILD+8,h16(4)+h16(110))
        m.put(STATE+0x416,[3])
        m.put(DATA+3*32+20,f32(1.5))
        m.put(STATE+0x7e80,[0xb1])
        m.put(STATE+0x7a80,h16(amount))
        m.put(STATE+0x7a7e,h16(11))
        m.put(STATE+0x7a88,[counter])
        m.call(15875,OWNER,stubs=m.params,
               allow=((STATE+0x7a7e,4),(STATE+0x7a88,1),(STATE+0x7e80,1)))
        n = min((counter+1)&255,30) if enabled else counter
        val = min(20+4*n,110) if enabled else amount
        require(m.get(STATE+0x7a88,1)[0]==n and m.get(STATE+0x7e80,1)[0]==0xa1 and
                m.get(STATE+0x7a7e,4)==h16(0 if enabled else 11)+h16(int(val*1.5)),
                "Counter, clamp and factor")


def gauge(m):
    m.clear()
    for group,action in product((9,10,11),(109,110,111)):
        m.put(STATE+0x1ca,[group,action])
        require(m.call(16264,OWNER)==((group,action)==(10,110)),"Short action predicate")
    for enabled,flags,delta,previous,mode in product((0,1),(0,1,0x80001),(-30,-10,0,10),(0,15,25),(1,2)):
        m.put(PARAM+0x30,u32(CHILD*enabled))
        m.put(STATE+0x1b4,u32(flags))
        m.put(STATE+0x51e,h16(20)+h16(previous))
        m.put(STATE+0x51c,[mode])
        require(m.call(16195,OWNER,stubs=m.params)==CHILD*enabled,"Gauge parameter slot")
        m.call(15925,OWNER,delta&MASK,stubs=m.params,allow=((STATE+0x520,2),(STATE+0x51c,1),(STATE+0x559,1)))
        update = flags==1 and enabled
        want = min(max(20,previous),max(0,previous+delta)) if update else previous
        result = mode
        if update:
            if previous+delta<=0:
                result = mode if mode==2 else 1
            elif delta>0:
                result = 3 if mode==2 else 0
        require(m.r[16264]+32 in m.trace and m.r[16264] not in m.trace and
                m.get(STATE+0x520,2)==h16(want) and m.get(STATE+0x51c,1)[0]==result,
                "Interior gauge helper")


def threshold(m):
    m.clear()
    r = m.r
    m.put(STATE+0x3ec,u32(100))
    m.put(STATE+0xb04,u32(PEER))
    m.put(PARAM+0x28,u32(CHILD))
    m.put(PARAM+0x70,u32(DATA))
    m.put(PARAM+0x78,u32(CHILD+4))
    m.put(CHILD,h16(800))
    m.put(CHILD+4,h16(22))
    m.put(DATA+12,f32(0.5))
    m.put(CHILD+16,f32(*(i+1 for i in range(10))))
    for hp in (100,95,85,75,65,55,45,35,25,15,5,0):
        m.put(STATE+0x3e8,u32(hp))
        for old,add,boost,option in product((0,780),(-20,15),(0,1),range(5)):
            m.put(STATE+0x528,h16(old))
            m.put(STATE+0x532,h16(22))
            m.put(STATE+0x7904,u32(64*boost))
            m.put(STATE+0x53a,[1])
            m.put(STATE+0x3d8,h16(1))
            m.put(PEER+17*4,u32(DATA if option==1 else 0))
            m.put(STATE+0x52c,f32(1 if option==2 else 0))
            m.put(STATE+0x530,[1 if option==3 else 0])
            m.put(STATE+0x539,[1 if option==4 else 0])
            score = int(add*(1+min(9,(100-hp)//10))+0.0001)
            want = old if option==4 else max(0,min(800,old+int(score/(2 if boost else 1))))
            bits = 1 if want<800 or option>=2 else 17 if option==1 else 5
            m.call(16128,OWNER,add&MASK,stubs=m.params,allow=((STATE+0x528,2),(STATE+0x3d8,2)))
            require(m.get(STATE+0x528,2)==h16(want) and m.get(STATE+0x3d8,2)==h16(bits),
                    "HP band, truncation and request bit")
    for raw,quest in product((47,48,49,50),(5,6)):
        m.put(STATE+0x539,[0])
        m.put(STATE+0x1c0,[raw])
        m.put(STATE+0x528,h16(1000))
        m.call(16128,OWNER,0,stubs={**m.params,r[13743]:const(quest)},allow=((STATE+0x528,2),(STATE+0x3d8,2)))
        require(m.get(STATE+0x528,2)==h16(650 if raw in (48,49) and quest>=6 else 800),
                "Conditional cap")
    m.clear()
    m.put(PARAM+0x30,u32(CHILD))
    m.put(CHILD+4,u32(PEER))
    m.put(STATE+0x417,[3])
    m.put(PEER+28,h16(123))
    m.put(SPEC+0xb4,u32(DATA))
    m.put(DATA+0x28,u32(PEER))
    m.put(PEER,h16(1000))
    for has,cap,amount in product((0,1),(0,1),(479,480,799,800)):
        m.put(PARAM+0x30,u32(CHILD*has))
        m.put(DATA+0x28,u32(PEER*cap))
        m.put(STATE+0x528,h16(amount))
        m.put(STATE+0x51c,[2])
        m.call(16265,OWNER,stubs={**m.params,r[15936]:const(SPEC),r[15925]:zero,r[16128]:zero},
               allow=((STATE+0x51c,1),(STATE+0x559,1)))
        require(m.events_of(15925)[0][:2]==(OWNER,123 if has else 500) and
                m.get(STATE+0x51c,1)[0]==0 and [v[:2] for v in m.events_of(16128)]==
                [(OWNER,600)]*(amount>=(800 if cap else 480)),"Optional mode recovery")


def normal(m):
    m.clear()
    r = m.r
    for bits,mask in product((0,1,17,255),(0,1,16,48,256)):
        m.put(STATE+0x559,[bits])
        require(m.call(15838,OWNER,mask)==bool(bits&mask),"Request mask")
        m.call(15890,OWNER,mask,allow=((STATE+0x559,1),))
        require(m.get(STATE+0x559,1)[0]==bits&~mask,"Remove requested bits")
    for sel in (0,1,2):
        m.put(STATE+0x1dc,[9])
        m.put(STATE+0x1ed,[8])
        m.call(16118,OWNER,sel,allow=((STATE+0x1dc,1),(STATE+0x1ed,1)))
        require(m.get(STATE+0x1dc,1)[0]==(9 if sel else 0) and
                m.get(STATE+0x1ed,1)[0]==(0 if sel else 8),"Lane selection")
    m.put(OWNER+0x14,f32(0.75))
    m.put(STATE+0xb04,u32(DATA))
    m.put(DATA+0x30,u32(CHILD))
    for scene,program,timer,occupied,done in product(range(4),(5,12,13,1,2,10,18),(-1,0,0.25,2),(0,1),(0,1)):
        effective = program if program in (5,12,13) else 13
        m.put(STATE+0x14c,[scene==0])
        m.put(STATE+0x1b4,u32(scene!=1))
        m.put(STATE+0x78b8,f32(scene==2))
        m.put(STATE+0xb08,u32(PEER*occupied))
        m.put(STATE+0xb0c,[program])
        m.put(STATE+0xb10,f32(timer))
        m.put(STATE+0xb50,[13])
        m.put(STATE+0xb5c,[1])
        m.put(STATE+0xb60,[13])
        m.put(STATE+0xba0,[13])
        m.put(STATE+0x1dc,[8])
        def step(t,owner,lane,p,*args):
            require((owner,lane)==(OWNER,0) and STACK-256<=p<STACK and not t.get(p,1)[0],
                    "Initial continuation byte")
            t.put(p,[done])
            return CHILD
        early = scene==3 and effective!=13
        interpret = not early and occupied and timer<=0
        commit = interpret and effective!=12
        clear = early or (interpret and not done)
        stubs = {r[16519]:step,r[16068]:const(1),r[16292]:zero}
        result = m.call(16238,OWNER,stubs=stubs,allow=((STATE+0xb08,4),(STATE+0xb10,4),(STATE+0x1dc,1)))
        want = max(0,timer-0.75) if not early and occupied and timer>0 else timer
        require(result==(interpret and not done) and m.get(STATE+0x1dc,1)[0]==(0 if clear else 8)
                and m.get(STATE+0xb10,4)==f32(want) and m.word(STATE+0xb08)==(CHILD if interpret else PEER*occupied)
                and m.events_of(16292)==[(OWNER,12,0,0)]*commit and len(m.events_of(16519))==int(interpret),
                "Normal cursor and timer")


def hunters(m):
    m.clear()
    r = m.r
    m.put(HUNTERS+0xaa8,u32(2))
    def get(t,manager,index,*args):
        require(manager==HUNTERS and index in (0,1),"Hunter manager and slot")
        return 0 if not index else PEER
    for name,gate,mode,virtual,match in product((16465,16489),range(3),(0,1,2),(0,1),(0,1)):
        m.put(STATE+0x53a,[gate==1,gate!=2])
        m.put(STATE+0x7e80,[32*(gate==1)])
        m.put(STATE+0x7ae0,f32(gate==2))
        m.put(STATE+0x1c0,[0x70])
        m.put(STATE+0x34c,[mode])
        live = gate!=1 and (name==16465 or gate!=2)
        search = live and virtual and gate!=2
        walk = search and mode==1
        stubs = {r[19110]:get,r[15948]:const(match),r[16238]:const(virtual)}
        got = m.call(name,OWNER,stubs=stubs)
        require(got==bool(walk and match) and
                len(m.events_of(19110))==2*walk and len(m.events_of(15948))==int(walk),"Hunter gates")
    for raw in (0x6f,0x70,0x74,0x76,0x77,0x7a,0x7b):
        m.put(STATE+0x7ae0,f32(0))
        m.put(STATE+0x1c0,[raw])
        m.put(STATE+0x34c,[1])
        require(m.call(16489,OWNER,stubs={r[16238]:const(1),r[19110]:get,r[15948]:const(1)})==
                (raw in (0x70,0x71,0x72,0x73,0x77,0x78,0x79,0x7a)),"Raw peer gate")


def priority(m):
    m.clear()
    r = m.r
    table = [(13,13),(20,20),(8,8),(14,14),(9,9),(16,16),(21,21),(19,19),(0,0)]
    for entry,mode in ((16409,0),(16409,1),(16409,2),(16239,1)):
        for start,paired in product(range(len(table)+1),(0,1)):
            m.put(STATE+0xb04,u32(DATA)+u32(PEER))
            m.put(STATE+0xb0c,[31,32])
            m.put(STATE+0xbc0,u32(PEER)+bytes([29,30]))
            m.put(STATE+0xb10,f32(12))
            m.put(STATE+0xbfc,u32(12))
            m.put(STATE+0x78b8,f32(7))
            m.put(STATE+0x559,[17])
            m.put(STATE+0x5dc,f32(12))
            m.put(STATE+0x1ca,[16])
            m.put(STATE+0x51c,[3])
            m.put(STATE+0xbbc,[1])
            m.put(DATA,bytes(0x80))
            for num,slot in table[start:]:
                m.put(DATA+4*slot,u32(CHILD))
            m.put(DATA+60,u32(CHILD*paired))
            events = []
            if start<len(table) and mode!=2:
                events.append((OWNER,table[start][0],0,0))
            if mode!=0 and paired:
                events.append((OWNER,15,0,1))
            stubs = {r[16292]:zero,r[16465]:const(1),r[16489]:const(1)}
            m.call(entry,OWNER,mode,stubs=stubs,allow=((STATE+0xb08,0xfc),(STATE+0x1ee,1),
                                                        (STATE+0x34d,2),(STATE+0x559,1)))
            require(m.events_of(16292)==events and m.get(STATE+0xbbc,1)[0]==(mode==2 or start!=7)
                    and m.get(STATE+0x559,1)[0]==(17 if start<=1 or mode==2 else 1)
                    and m.word(STATE+0xb08)==(PEER if mode==2 or start<len(table) else 0) and
                    m.get(STATE+0xb0c,2)==(bytes([31,32]) if m.word(STATE+0xb08) else bytes(2)) and
                    m.word(STATE+0xbc0)==(PEER if not mode or paired else 0) and
                    m.get(STATE+0xbc4,2)==(bytes([29,30]) if not mode or paired else bytes([15,0])) and
                    m.get(STATE+0xb10,4)==f32(12 if mode==2 else 0) and
                    m.word(STATE+0xbfc)==(0 if mode else 12),"Program order and lane resets")
    m.clear()
    m.put(STATE+0xb04,u32(DATA))
    m.put(DATA+36,u32(CHILD))
    m.put(STATE+0x51c,[3])
    m.put(STATE+0x7e80,[32])
    def recover_mode(t,*args):
        t.put(STATE+0x51c,[0])
    m.call(16409,OWNER,0,stubs={r[16265]:recover_mode,r[16465]:zero,r[16489]:zero},
           allow=((STATE+0xb08,0xfc),(STATE+0x34d,2)))
    require(len(m.events_of(16265))==1 and r[16239] in m.trace and m.trace.count(r[16409])==2,
            "Recovery re-entry")


def publish(m):
    m.clear()
    r = m.r
    m.put(STATE+0x1b4,u32(9))
    m.put(STATE+0x14c,[4])
    m.put(STATE+0x198,f32(0,0,0))
    m.put(STATE+0x218,f32(0,0,0))
    def change(t,a,b,c,d):
        require(a==OWNER and STACK-128<=b<c<STACK,"Mutable action parameters")
        if replace and t.get(c,1)[0]==9:
            t.put(b,[4])
            t.put(c,[18])
    base = {**m.params,**m.stubs_for(16248,15880,15981,16021),r[3637]:const(0x5812),r[16238]:change}
    for mode,current,gate,old,replace in product(range(6),(5,11),(0,1,2),(0,1),(0,1)):
        for group,action in ((3,9),(14,41),(12,255)):
            m.put(STATE+0x1ca,bytes([current,8,7,6,old,5]))
            m.put(STATE+0x1d9,[gate])
            m.put(STATE+0x1d2,h16(0x1357))
            m.put(STATE+0x144,[5,5,5])
            m.put(STATE+0x554,bytes([8]*5))
            m.put(STATE+0x559,[2])
            m.put(STATE+0x28d,[0])
            m.put(STATE+0x79a4,bytes(5))
            m.put(STATE+0x7995,bytes(5))
            m.put(STATE+0x3d8,h16(10))
            m.call(15799,OWNER,group,action,mode,stack=(0x5938,),stubs=base,allow=((STATE,0x8000),))
            reject = current==11 and mode!=1 and group==3
            reject2 = mode in (0,5) and not gate
            if reject or reject2:
                require(not m.events and m.get(STATE+0x1ca,6)==bytes([current,8,7,6,old,5 if reject else 0])
                        and len(m.writes)==int(not reject),"Two different early exits")
                continue
            virtual = mode==1 or (gate==1 and mode!=3)
            repeated = virtual and replace and action==9
            final = (4,18) if repeated else (group,action)
            seed = 0x1357 if mode in (3,4) else 0x5812
            pair = [7,6] if old else [current,8]
            require(m.get(STATE+0x1ca,6)==bytes([*final,*pair,mode==2,0]) and
                    m.get(STATE+0x1d2,2)==h16(seed) and len(m.events_of(16238))==virtual+repeated and
                    len(m.events_of(16248))==2*(mode not in (2,3,4)) and
                    m.events_of(16021)==[(OWNER,*final,0x5938)] and len(m.events_of(15981))==1 and
                    m.get(STATE+0x144,3)==bytes(3) and m.get(STATE+0x554,5)==bytes(5) and
                    m.get(STATE+0x559,1)[0]==2*(mode==2) and m.get(STATE+0x28d,1)[0]==3*(mode!=2)
                    and m.get(STATE+0x79a4,5)==f32(3600)+bytes([4]) and
                    m.get(STATE+0x3d8,2)==h16(0 if mode==4 else 10),"Publication and transition fields")
            if mode in (0,5):
                require(m.get(STATE+0x7995,2)==bytes(final) and m.get(STATE+0x7998,2)==h16(seed)
                        and m.events_of(15880)[0][:2]==(OWNER,1),"Event pair")
    m.clear()
    m.put(STATE+0x1d9,[2])
    m.put(STATE+0x416,[2])
    m.put(DATA+2*32+0x1c,f32(1))
    base[r[16466]] = zero
    exceptions = {4:{0x1f,0x23,0x28,0x36,0x3b,0x41,0x65,0x7f,0x85},
                  1:{0x1d,0x1e,0x21,0x22,0x26,0x27,0x34,0x35,0x39,0x3a,0x3f,0x40,0x63,0x64,
                     0x7d,0x7e,0x83,0x84,0x8f},
                  8:{0x10,0x11,0x12},16:{0x20,0x24,0x29,0x37,0x3c,0x42,0x66,0x80,0x86}}
    for group,action in product((10,11),range(256)):
        m.put(STATE+0x1ca,[2,7])
        m.put(STATE+0x7e80,[0x3d])
        m.call(15799,OWNER,group,action,3,stack=(0,),stubs=base,allow=((STATE,0x8000),))
        keep = 32+sum(mask for mask,ids in exceptions.items() if group==(11 if mask==8 else 10) and action in ids)
        require(m.get(STATE+0x7e80,1)[0]==keep and len(m.events_of(16466))==2-bool(keep&4)-bool(keep&1),
                "Action exceptions and status retirement")

    m.clear()
    m.put(PARAM+0x70,u32(CHILD))
    m.put(CHILD+0x18,u32(DATA))
    m.put(CHILD+0x20,u32(DATA+16))
    m.put(DATA,struct.pack("<hhhhh",1,25,2,125,-1))
    m.put(DATA+16,struct.pack("<hhhhh",1,50,2,150,-1))
    for group,seed,flag,condition in product((2,4,6,7),range(7),(0,16),(0,1,2)):
        m.put(STATE+0x1d2,h16(seed))
        m.put(STATE+0x7904,u32(flag))
        m.put(STATE+0x53a,[condition==1])
        m.put(STATE+0x7e80,[32*(condition==2)])
        m.call(15799,OWNER,group,9,3,stack=(0,),stubs=base,allow=((STATE,0x8000),))
        active = bool(flag and condition and group!=6)
        scale = 1
        if active:
            scale = (0.25 if group==7 else 0.50)+int(bool(seed%3))
        require((r[16222] in m.trace)==active and m.get(STATE+0x7908,4)==f32(scale),
                "Stored scale from the selected row")


def survey(images):
    return measure(images,lookup,STARTS,Routing,(weights,aim,modes,gauge,threshold,normal,hunters,priority,publish))
