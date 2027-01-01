"""Compare family departure order, response routing and contribution gates in stock code."""

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, STACK, u32, h16
from stock_flow import REGIONS

QUEST = ARENA+0x10000
OWNER = ARENA+0x20000
STATE = ARENA+0x30000
CHILD = ARENA+0x40000
PEER = ARENA+0x50000
DATA = ARENA+0x60000
VT = ARENA+0x90000
PARAM = ARENA+0xc0000
OUT = ARENA+0xd0000
MASK = 0xffffffff
SYS = ARENA+0xf0000
STARTS = (1467,1748,3586,13970,14108,14117,14165,14175,14176,14277,14596,15796,15905,15930,
          16042,16051,16069,16080,16096,16097,16161,16273,16371,16396,16414,16427,16443,16471,17155)


def f32(*values):
    return struct.pack("<"+"f"*len(values),*values)


def lookup(images):
    sizes = {14277:0x150,14596:0x184,15796:0x138,15930:0x78,16273:0xa0,16096:0x30,16051:0x1c4,
             16042:0x78,14117:0x6c,16332:0xe0,16161:0x98,16396:0x84,1467:0x44}
    found = recover(images,{i:(0,n) for i,n in sizes.items()})
    for reg,r in found.items():
        im = images[reg]
        for i,p,j in ((16096,0x14c,16396),(16096,0x154,16161),(16096,0x178,16427),
                      (16096,0x18c,16332),(16096,0x1a0,16371),(1467,0x44,17155),(16042,0x78,16118)):
            require(tail(im,r[i]+p)==r.setdefault(j,tail(im,r[i]+p)),"Unexpected branch")
        r[16097] = r[16096]+0x1ac
        for i in (16371,16427,16097):
            require(tail(im,r[i]+8)==r[16332]+0xc,"Common continuation")
        targets(im,r,((14277,0x74,16477),(14277,0x90,16179),(14277,0xf8,16471),(14277,0x114,16303),
                      (14277,0x16c,15807),(14277,0x180,16126),(14277,0x250,16443),(14277,0x2a4,16362),
                      (14277,0x2bc,16378),(14277,0x2d0,16207),(14596,0x48,16477),(14596,0x64,15807),
                      (14596,0x94,16471),(14596,0xc4,16303),(14596,0x108,16443),(14596,0x128,16362),
                      (14596,0x140,16378),(14596,0x164,16207),(16443,0x34,13970),(16471,0x34,13970),
                      (15796,0xc,15981),(15796,0x34,1467),(15796,0x58,16042),(15796,0x78,14175),
                      (15796,0xa0,14165),(15796,0xbc,14108),(15796,0xdc,14176),(15796,0xec,15953),
                      (1467,0x20,3586),(14175,4,14117),(14165,4,14117),(14108,4,14117),(14176,4,14117),
                      (15930,0x34,10206),(15930,0x58,15905),(16273,0x4c,16414),(16273,0x60,16051),
                      (16051,0x1ac,16339),(16096,0x80,16131),(16096,0xac,16038),(16096,0xf8,16080),
                      (16096,0x104,16184),(16096,0x128,16209),(16042,0x28,16499),(16042,0x38,16069),
                      (16042,0x68,16239),(16161,0x48,16499),(16396,0x48,16499),(16332,0x58,16499)))
        r[1748] = tail(im,r[14176]+0x14)
        targets(im,r,((1748,0x18,23201),))
        for i,p,k in ((16471,0x48,"system"),(16471,0x4c,"quest"),(1467,0x64,"actor"),
                      (15796,0x138,"guard"),(15796,0x13c,"records")):
            r[k] = load_word(im,r[i]+p)
        require(r["system"]==load_word(im,r[16443]+0x48)==load_word(im,r[1467]+0x60)==
                load_word(im,r[3586]+0x18)+16 and r["quest"]==load_word(im,r[16443]+0x4c)==
                load_word(im,r[14277]+0x2e8)==load_word(im,r[16069]+0x40),"Session and quest bases")
        dest = (0x7c,)*11+(0xc8,)*5+(0xf4,0x13c,0x158)
        require(all(load_word(im,r[16096]+0x30+4*i)==r[16096]+v for i,v in enumerate(dest)),
                "Response routing")
        r["rath"] = [load_word(im,r[14277]+j) for j in range(0x2ec,0x30c,4)]
        r["naja"] = load_word(im,r[14596]+0x184)
    return found

class Response(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.after = 0x100000+len(image)
        self.pages = set()
        self.flag = QUEST+(0xad60 if region=="jpn" else 0xad64)
        self.ident = QUEST+(0xad4c if region=="jpn" else 0xad50)
        self.mode = QUEST+(0xad28 if region=="jpn" else 0xad2a)
        self.row = QUEST+(0xd9a4 if region=="jpn" else 0xe1ac)
        for key,val in (("quest",QUEST),("guard",DATA),("records",PARAM),("actor",PEER),("system",SYS)):
            if r[key]>=self.after:
                self.data(r[key],4)
            self.bind(r[key],val)
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(OWNER+0x8d88,u32(CHILD))
        self.put(VT+0x10c,u32(r[14277]))
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def reset(self):
        for base,size in ((STATE,0x8000),(PEER,0xa000),(CHILD,256),(SYS,0x1000),
                          (DATA,256),(PARAM,0x1000),(QUEST,0x10000)):
            self.put(base,bytes(size))

    def data(self,addr,length):
        lo = addr&~4095
        hi = (addr+length+4095)&~4095
        require(self.after<=lo<hi<ARENA,"Synthetic data outside the image only")
        for page in range(lo,hi,4096):
            if page not in self.pages:
                bits = self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE
                self.uc.mem_map(page,4096,bits)
                self.pages.add(page)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        lost = [(p,n) for p,n in self.writes if not any(a<=p<=a+b-n for a,b in allow)]
        require(not lost,f"Unplanned state write in {i}: {lost[:2]}")
        return result



def zero(*args):
    return 0


def const(n):
    return lambda *args:n


def quest(m):
    m.reset()
    for flags,seat in product((0,1,0x10000,0x40000000,0x40010000,0xbffeffff),
                              (0,1,9,10,32,255,65535,MASK)):
        m.put(m.flag,u32(flags))
        allowed = flags&0x40010000
        p = m.row+7*(seat%10)
        require(m.call(13970,QUEST,seat)==(p if allowed else 0),"Ten-row selector")
        if seat>65535:
            continue
        m.put(p,[17,42,9])
        m.put(STATE+0x1c4,h16(seat))
        for sys in (12,13,0x10d):
            m.put(SYS+0xc8c,u32(sys))
            for i,b in ((16443,17),(16471,42)):
                require(m.call(i,OWNER)==(b if allowed and (sys&255)==13 else 0),
                        "Selected row byte")


def turn(m):
    m.reset()
    m.put(STATE+0x198,f32(-6,7,8))
    m.put(STATE+0x218,f32(2,-5,6))
    def angle(t,*args):
        val = struct.pack("<II",t.uc.reg_read(t.a.UC_ARM_REG_S0),t.uc.reg_read(t.a.UC_ARM_REG_S1))
        require(val==f32(8,-2),"Planar difference")
        return (dest-133)&65535
    for src,d,scale,step in product((0,0x7fff,0xffff),(-115,-1,0,1,114,115,32767,32768,32769),
                                    (0,0.5,1,2),(0,1,115,32768,65537)):
        m.put(OWNER+0x14,f32(scale))
        dest = (src+d)&65535
        limit = int(step*scale)&65535
        delta = (d+32768)%65536-32768
        want = (src+min(limit,max(-limit,delta)))&65535
        require(m.call(15905,OWNER,dest,src,step)==want,"Scaled modular step")
        m.put(STATE+0x1ac,u32(0xdead0000|src))
        equal = m.call(15930,OWNER,step,133,stubs={m.r[10206]:angle},allow=((STATE+0x1ac,4),))
        require(equal==(dest==want) and m.word(STATE+0x1ac)==want,"Facing update")


def departure(m):
    m.reset()
    r = m.r
    m.put(m.flag,u32(0x10000))
    m.put(SYS+0xc8c,u32(13))
    m.put(STATE+0x1c4,h16(19))
    route = {1:(5,8),2:(7,4),3:(8,5),5:(8,6),15:(9,8),17:(5,4),18:(5,4)}
    for entry in (14277,14596):
        first = entry==14277
        def evaluate(st,raw,flag,policy,area,custom,answers):
            m.put(STATE+0x14b,[st,area])
            m.put(STATE+0x1c0,[raw])
            m.put(CHILD+(0x80 if first else 0),[flag])
            m.put(m.ident,u32(policy))
            m.put(m.row+7*9,[37,custom])
            expected = []
            def ask(i,*a):
                expected.append((r[i],OWNER,*a))
                return answers.get(i,0)
            def forecast():
                if first:
                    if (st not in route and st!=13) or (flag==1 and st==18 and area==5):
                        return False
                elif st not in (13,3 if raw==23 else 4):
                    return False
                x = ask(16477)
                if x in (1,2):
                    return x==2
                if first and ask(16179):
                    return True
                blocked = 0 if first else ask(15807)
                code,area_id = (custom,37) if st==13 else (route[st] if first else {3:(8,5),4:(6,7)}[st])
                x = ask(16303,code) if code!=255 and (first or not flag) else 0
                if x==2:
                    return True
                if first and 1<=raw<=4 and policy!=0x335 and not ask(15807):
                    y = ask(16126)
                    if y in (1,2):
                        return y==2
                if x!=1 and not blocked:
                    if first:
                        idx = 0 if raw in (5,6) else {3:1,5:2,17:3,18:4}.get(st,5 if raw in (1,3) else 6)
                        p = 0 if st==13 and idx else r["rath"][idx]
                        q = r["rath"][7]
                    else:
                        q = r["naja"]
                        p = q-6
                    if ask(16362,area_id,0x201,p,q):
                        return True
                return bool(ask(16378,0x201) or ((first or not flag) and ask(16207)))
            want = forecast()
            fifth = []
            def handoff(t,*a):
                fifth.append(t.word(t.uc.reg_read(t.a.UC_ARM_REG_SP)))
                return answers.get(16362,0)
            stubs = {r[i]:const(answers.get(i,0)) for i in (16477,16179,15807,16303,16126,16378,16207)}
            stubs[r[16362]] = handoff
            got = m.call(entry,OWNER,0x201,stubs=stubs)
            events = [(*e,*fifth) if e[0]==r[16362] else e for e in m.events]
            require(got==want and len(events)==len(expected) and
                    all(e[:len(a)]==a for a,e in zip(expected,events)),"Departure order or data selection")
        for st,raw,flag in product((*range(20),255),((0,1,2,3,4,5,6,7) if first else (22,23,24)),(0,1,2)):
            evaluate(st,raw,flag,0,5,255,{})
        for st,raw in (((18,2),(13,1),(13,6),(2,4)) if first else ((3,23),(4,24),(13,23))):
            for flag,policy in product((0,1),(0x334,0x335)):
                for i in (16477,16179,15807,16303,16126,16362,16378,16207):
                    for result in (0,1,2,3):
                        evaluate(st,raw,flag,policy,4,39,{i:result})
                for other in (16126,16378,16207):
                    evaluate(st,raw,flag,policy,4,39,{16303:1,other:2})


def reject(m):
    m.reset()
    r = m.r
    for mode,global_bit,x,y,local,actor in product((1,2,3),(0,128),(0,0x80),(0,4),(0,1,2),(0,1)):
        m.put(SYS+0x2b,[mode])
        m.put(SYS+0xd72,[global_bit])
        m.put(DATA+0x20,[x,y])
        m.put(PEER+0x984c,[local&1])
        m.put(PEER+0x982f,[local&2])
        m.bind(r["actor"],PEER*actor)
        require(m.call(17155,PEER)==bool(local) and m.call(3586,CHILD)==bool(global_bit),
                "Independent gate bits")
        want = bool((local and actor) if mode==2 else (global_bit or x or y))
        require(m.call(1467,DATA)==want,"Gate mode")
    m.reset()
    for mode,val in product((0,1,2,3),(MASK,0,1,0x7fffffff,0x80000000)):
        m.put(m.mode,[mode])
        m.put(QUEST+0x803c,u32(val))
        ok = mode==2 or (mode==1 and (not val or val>=0x80000000))
        require(m.call(16069,OWNER)==ok,"Signed session gate")
        for tag,b,g in product((0,1,2),(0,7),(0,11)):
            m.put(STATE+0x79a0,[tag])
            m.put(STATE+0x1d9,[b])
            m.put(STATE+0x1ca,[g])
            m.put(STATE+0x78b8,f32(12))
            expect = ok and tag!=1 and b and not g
            m.call(16042,OWNER,stubs={r[i]:zero for i in (14277,16239,16118)},
                   allow=((STATE+0x78b8,4),))
            seq = [r[14277],r[16239],r[16118]] if expect else []
            require([v[0] for v in m.events]==seq and all(v[1]==OWNER for v in m.events) and
                    (not seq or m.events[2][2]==0) and m.get(STATE+0x78b8,4)==f32(0 if expect else 12),
                    "Reset order")


def record(m):
    m.reset()
    r = m.r
    m.put(PARAM+0x3f4,u32(0)+u32(OUT)+u32(CHILD)+u32(PEER))
    for ptr,k in ((OUT,18),(CHILD,19),(PEER,19)):
        m.put(ptr+0x4d,[k])
        m.put(ptr+0xa8,[5])
    a,b = 0x234589,0x814692
    fields = {14165:a,14108:b}
    for count,key,area,kind,index,present in product((2,3,4),(0,19),(5,7),(5,6),(MASK,0,4),(0,1)):
        m.put(PARAM+0x454,u32(count))
        m.put(CHILD+0xb1,[kind])
        m.put(CHILD+0x188,u32(DATA*present)+u32(a)+u32(b))
        yes = count>2 and key==19 and area==5
        found = m.call(14117,PARAM,area,key)
        require(found==CHILD*yes,"First area and key match")
        valid = present and index!=MASK
        stubs = {r[23201]:const(index)}
        require(m.call(1748,CHILD,stubs=stubs)==valid and len(m.events)==present and
                (not present or m.events[0][1]==DATA),"Child service result")
        for i,result in {**fields,14175:kind==6,14176:valid}.items():
            require(m.call(i,PARAM,area,key,stubs=stubs)==yes*result,"Selected record value")
    m.put(STATE+0x14c,[5])
    for locked,busy,key,kind,index in product((0,1),(0,1),(0,19,31),(5,6),(0,MASK)):
        m.put(DATA+0x20,[locked])
        m.put(STATE+0x79b8,[busy])
        m.put(STATE+0x5f3,[key])
        m.put(CHILD+0xb1,[kind])
        m.put(STATE+0xaa8,bytes([99]*6))
        m.put(STATE+0x54c,bytes(range(8)))
        m.put(STATE+0x7e71,[9])
        ok = not (locked or busy)
        seen = ok and key==19 and kind==6
        result = (bytes([1,99,index!=MASK,a&255])+h16(b&65535)) if seen else bytes([0,99,99,0,99,99])
        stubs = {r[15981]:zero,r[15953]:const(0xfe07),r[23201]:const(index)}
        ret = m.call(15796,OWNER,stubs=stubs,allow=((STATE+0xaa8,6),(STATE+0x54c,8),(STATE+0x7e71,1)))
        require(ret==0xfe07*ok and m.get(STATE+0xaa8,6)==result and
                m.get(STATE+0x54c,8)==(bytes(8) if ok else bytes(range(8))) and
                m.get(STATE+0x7e71,1)[0]==9*(not ok) and [v[0] for v in m.events]==
                [r[15981]]+[r[23201]]*seen+[r[15953]]*ok,"Contribution gate, publication and cleanup")


def special(m):
    m.reset()
    excluded = {*range(0xa1,0xaf),0xbd,0xbe,0xc1,0xc2,0xc5,0xc6,*range(0xda,0xe0)}
    def test(masks,key,value,amount,accept):
        m.put(STATE+0x78bd,[key])
        m.put(OUT+10,h16(masks))
        m.put(STATE+0x4fa,h16(65530))
        m.put(STATE+0x504,[0x83,0xa0,0xb1])
        on = accept and bool(masks&{0:512,1:1024}.get(key,1536))
        v = m.call(16273,OWNER,OUT,amount,value,allow=((STATE+0x4fa,2),(STATE+0x504,1),(STATE+0x506,1)))
        last = value&255 if on and value!=255 else 0xb1
        require(v==on and m.get(STATE+0x4fa,2)==h16((65530+amount*on)&65535) and
                m.get(STATE+0x504,3)==bytes([0x83,0xa0,last]) and
                ((STATE+0x504,1) in m.writes)==on,"High-bit mask and byte store")
    for group,code in product((9,10),range(256)):
        m.put(STATE+0x1ca,[group,code])
        a = group==10 and 0x9a<=code<=0xa0
        b = group==10 and code in excluded
        require(m.call(16414,OWNER)==a and m.call(16051,OWNER)==b,"Action exclusion groups")
        test(1536,2,31,10,not (a or b))
    m.put(STATE+0x1ca,[0,0])
    for program in (0,13):
        m.put(STATE+0xb0c,[program])
        require(m.call(16051,OWNER)==(program==13),"Resolved program gate")
        for mask,key,v,n in product((0,512,1024,1536,0xf9ff,65535),(0,1,2,255),(0,255,0x1ff),(0,9,MASK)):
            test(mask,key,v,n,not program)


def banks(m):
    m.reset()
    r = m.r
    for bank,part,category in product((MASK,0,1),(0,3,7),range(11)):
        m.put(STATE+0x4c4,bytes([255]*32))
        stubs = {r[16131]:const(bank),r[16038]:const(9)}
        m.call(16096,OWNER,part,category,0x7ff8,stack=(22,71),stubs=stubs,allow=((STATE+0x4c4,32),))
        expected = bytearray([255]*32)
        if bank!=MASK:
            struct.pack_into("<H",expected,16*bank+2*part,8)
            require(m.events[1]==(r[16038],OWNER,0xffff800e,71,4 if not bank else 8),"Signed input")
        require(m.get(STATE+0x4c4,32)==expected and len(m.events)==1+(bank!=MASK) and
                m.events[0][:3]==(r[16131],OWNER,category),"Channel selection")
    for cat,delta in product((*range(11,16),19,255,MASK),(0,42,MASK)):
        m.put(STATE+0x4e4,bytes(10))
        m.put(STATE+0x7ab8,[21])
        m.call(16096,OWNER,7,cat,99,stack=(delta,92),allow=((STATE+0x4e4,10),(STATE+0x7ab8,1)))
        expected = b"".join(h16(delta&65535 if cat==i else 0) for i in range(11,16))
        require(m.get(STATE+0x4e4,10)==expected and
                m.get(STATE+0x7ab8,1)[0]==(7 if cat==15 else 21),"Stack channels")
    for bits,flag,mode in product((0,0x20),(0,17),range(5)):
        m.put(STATE+0x7e80,[bits])
        m.put(STATE+0x53a,[flag])
        m.put(STATE+0x51c,[mode])
        m.put(STATE+0x4ee,h16(12))
        require(m.call(16080,OWNER)==(not bits and mode in (2,3)),"Preliminary mode test")
        m.call(16096,OWNER,3,16,25,stack=(16,17),allow=((STATE+0x4ee,2),))
        require(m.get(STATE+0x4ee,2)==h16(12+16*bool(bits or flag)) and r[16080] in m.trace and
                (r[16209] in m.trace)==(not bits),"Accepted category 16")


def responses(m):
    m.reset()
    r = m.r
    pairs = {16097:(1,4),16371:(4,32),16332:(2,16),16427:(8,128)}
    excluded = (0x51,0x54,0x55,0x56,0x57,0x68,0x7b)
    for raw,group,key in ([(x,2,0) for x in (*excluded,0x53,0x58,1)]+
                          [(1,11,1),(1,14,0),(1,12,255),(1,12,254)]):
        m.put(STATE+0x1c0,[raw])
        m.put(STATE+0x1ca,[group,key])
        blocked = raw in excluded or group in (11,14) or (group,key)==(12,255)
        for d,timer in product((-1,149,150,151),(-1,7100,7201,15000)):
            direct = 16161 if d<150 else 16396
            for i in (direct,16096):
                m.put(STATE+0x7ac0,f32(timer))
                m.put(STATE+0x7e19,[1])
                m.call(i,OWNER,2,17,0,stack=(d&MASK,9),allow=((STATE+0x7ac0,4),(STATE+0x7e19,1)))
                want = timer if blocked else (14400 if d>=150 else max(timer,7200))
                bit = 0 if blocked else (64 if d>=150 else 8)
                require(r[direct] in m.trace and m.get(STATE+0x7ac0,4)==f32(want) and
                        m.get(STATE+0x7e19,1)[0]==(1|bit),"Assignment versus lower bound")
        for d,timer,stop in product((149,150,179,180,199,200),(-1,0,1),(0,1,2)):
            m.put(STATE+0x1b4,u32((stop==1)<<30))
            m.put(STATE+0x7e80,[32*(stop==2)])
            direct = 16097 if d<150 else 16371 if d<180 else 16332 if d<200 else 16427
            a,b = (0,0) if blocked or stop else pairs[direct]
            for i in ((16096,) if direct==16332 else (direct,16096)):
                m.put(STATE+0x418,h16(9))
                m.put(STATE+0x7e19,[1])
                m.put(STATE+0x7a34,f32(timer)+h16(256))
                m.put(STATE+0x1fc,f32(12))
                m.call(i,OWNER,3,18,91,stack=(d,11),
                       allow=((STATE+0x418,2),(STATE+0x7e19,1),(STATE+0x7a34,6),(STATE+0x1fc,4)))
                reset = a and timer<=0
                require(r[direct] in m.trace and r[16332]+12 in m.trace and
                        m.get(STATE+0x418,2)==h16(11 if i==16096 else 9) and
                        m.get(STATE+0x7a34,6)==f32(3600 if reset else timer)+h16(256|a) and
                        m.get(STATE+0x7e19,1)[0]==(1|b) and m.get(STATE+0x1fc,4)==f32(0 if reset else 12),
                        "Common category 18 continuation")


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Response(images[reg],reg,r)
        for test in (quest,turn,departure,reject,record,special,banks,responses):
            test(m)
        require(set(m.summary)==set(STARTS) and min(m.summary.values())>=2,"Decision coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Decision case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in STARTS}
