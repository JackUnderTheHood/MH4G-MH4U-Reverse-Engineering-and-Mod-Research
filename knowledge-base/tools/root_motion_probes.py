"""Root movement and layer controls with synthetic actors in the three retail ARM images."""
from itertools import product
import struct
import math
from actor_probes import jump,load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16

STARTS = (5524,16554,16556,19208,19213,19242,19247,19250,19251,19252,19253,19254)
ACT = ARENA+0x10000
MAIN = ACT+0x240
SECOND = MAIN+0x130
VT = ARENA+0x20000
CTX = ARENA+0x30000
OUT = ARENA+0x40000
INPUT = ARENA+0x50000


def lookup(images):
    rows = recover(images,{19247:(0,0x4f0),19250:(0,0x2c),19251:(0,0x4c),19253:(0,0x58),
                           19254:(0,0xf4),19208:(0,0x240)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,((19247,0x6c,19213),(19247,0x2bc,16549),(19247,0x3dc,19242),(19247,0x418,24185),
                      (16549,64,16551),(16549,0x110,16565),(19247,0x454,19213),(19213,0x94,14245),(19242,0x6c,16554),(19242,0x80,16554),
                      (19242,0xfc,10203),(19242,0x108,10202),(16554,0xb8,24697),(16554,0xc8,18981),
                      (16554,0xe0,18981),(19250,16,16556),(16556,40,21153),(19251,24,16354),
                      (16354,0x40,16221),(19254,0x84,16550),(19208,0xcc,16554),(19208,0xe0,16554)))
        r[21152] = jump(im,r[16556]+60)
        r[5524] = tail(im,r[19254]+0xf4)
        r[19252] = r[19251]+64
        require(tail(im,r[19252]+12)==r[19208] and tail(im,r[19253]+88)==r[19213],
                "Two tail targets")
        r["default"] = val(19254,0xf8)
        require(val(19253,92)==val(19208,0x254)==r["default"],"Common position input")
        for name,i,n in (("pos",16554,0x348),("rot",16554,0x350),("type",5524,0x70),
                         ("mode0",19208,0x264),("mode1",19208,0x258),("mode2",19208,0x260)):
            r[name] = val(i,n)
    return rows

def vec(m,p,n=4):
    return struct.unpack("<"+"f"*n,m.get(p,4*n))


def same(a,b):
    return len(a)==len(b) and all(abs(x-y)<=0.00002 for x,y in zip(a,b))


def one(m,n=0):
    return struct.unpack("<f",m.bits(n))[0]


class RootMotion(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        for name,content in (("default",f32(2,3,4)),("pos",f32(3,4,5)),("rot",f32(0,0,0,1)),
                             ("type",u32(0)+u32(991)),("mode1",f32(20,21)),
                             ("mode0",f32(10,11)),("mode2",f32(30,31))):
            a = r[name]
            if a>=self.after:
                self.data(a,len(content))
            for off in range(0,len(content),4):
                self.bind(a+off,struct.unpack_from("<I",content,off)[0])
        for off,k in ((76,21152),(80,21153),(112,16550),(128,16354),(132,16221)):
            self.put(VT+off,u32(r[k]))
        self.start()

    def start(self,n=1):
        self.put(ACT,bytes(0x1000))
        self.put(ACT,u32(VT))
        self.put(ACT+0xe28,u32(CTX))
        self.put(ACT+0x234,u32(n))
        self.put(ACT+0x14,f32(1))
        self.put(ACT+0x60,f32(1,1,1,1))
        self.put(ACT+0xd38,f32(1))
        for p in (MAIN,SECOND):
            self.put(p+4,h16(90))
            self.put(p+0x48,f32(1,6,5,20))
            self.put(p+0x5c,f32(1))
            self.put(p+0xe4,f32(1))
            self.put(p+0xf4,f32(1))
        return ((ACT,0x1000),)

def init(m):
    r = m.r
    for actor,tag,parent in product((0,ACT),(0,1),(0,CTX)):
        m.put(VT+20,u32(r[21153]))
        m.put(ACT,u32(VT))
        m.put(INPUT,u32(0)+u32(991 if tag else 333)+bytes(8)+u32(parent))
        m.put(CTX+4,u32(991))
        m.put(OUT,bytes([77])*160)
        m.call(5524,OUT,actor,stubs={r[21153]:const(INPUT)},allow=((OUT+64,4),(OUT+150,1)))
        expected = int(bool(tag or parent)) if actor else 77
        require(m.word(OUT+64)==actor and m.get(OUT+150,1)==bytes([expected]),"Owner and ancestor tag")
    for fill in (0,1,255):
        m.put(ACT,bytes([fill])*4096)
        m.put(ACT,u32(VT))
        m.put(VT+20,u32(r[21153]))
        m.call(19254,ACT,allow=((ACT,4096),),stubs={r[16550]:zero,r[21153]:const(INPUT)})
        require(all(m.get(ACT+o,16)==f32(2,3,4,0) for o in (0xd00,0xd10,0xd70))
                and m.get(ACT+0xd48,4)==u32(65535) and m.get(ACT+0xd30,12)==f32(0,0,1)
                and m.get(ACT+0xd4c,20)==f32(0,0,1,1,0) and m.word(ACT+0xdd0)==ACT
                and not any(m.get(ACT+0xd20,13)+m.get(ACT+0xd60,12)),"Motion root defaults")
    for flip in (0,1):
        for values in ((0,0,0),(1,16384,65535),(32768,98304,49152)):
            allow = m.start()
            m.put(ACT+0xd20,struct.pack("<III",*values))
            def capture(cpu,a,b,c,d):
                cpu.angles = vec(cpu,b)
                return 0
            hooks = {r[16354]:const(flip),r[14245]:capture}
            m.call(19213,ACT,stubs=hooks)
            x,y,z = (v*math.tau/65536 for v in values)
            require(same(m.angles,(x,y,z+math.pi*flip,0)),"Full-word angles and optional half turn")
            m.call(19253,ACT,stubs=hooks,allow=allow)
            require(not any(m.get(ACT+0xd20,12)) and same(m.angles,(0,0,math.pi*flip,0)) and
                    vec(m,ACT+64)==vec(m,ACT+0xd00)==(2,3,4,0),"Reset position and recompute orientation")

def sample(m):
    r = m.r
    for which,skip,pending,mode,gain,sign in product((0,1,2),(0,1),(0,1),(0,256,0x40000),(0,0.5,1),(1,-1)):
        m.start(which)
        for j,p in enumerate((MAIN,SECOND)):
            addr = INPUT+128*j
            a,q = ((2,4,6,0),(0,0,0,1)) if not j else ((6,2,-2,0),(0,sign,0,0))
            m.put(addr,u32(1)+bytes(12)+f32(*a))
            m.put(addr+48,u32(2)+bytes(12)+f32(*q))
            m.put(p+0xd8,u32(addr))
            m.put(p+0xe8,u32(addr+48))
        if skip:
            m.put(MAIN+4,h16(65535))
        if pending:
            m.put(SECOND+6,h16(2))
        m.put(SECOND+12,u32(mode))
        m.put(SECOND+72,f32(gain))
        m.put(SECOND+228,f32(0.5))
        m.put(OUT,bytes([111])*32)
        m.singles(4)
        m.call(16554,ACT,OUT,OUT+16,allow=((OUT,32),))
        has = which>0 and not skip
        next_layer = which==2 and not pending
        a,q = ((2,4,6),(0,0,0,1)) if has else ((3,4,5),(0,0,0,1))
        if next_layer:
            b = (-6 if mode==256 else 6,2,-2)
            c = -sign if mode==256 else sign
            if not has:
                a,q = b,(0,c,0,0)
            else:
                w = gain*0.5
                a = tuple(old*(1 if mode&0x40000 else 1-w)+new*w for old,new in zip(a,b))
                size = math.hypot(gain,1-gain)
                q = (0,c*gain/size,0,(1-gain)/size)
        require(same(vec(m,OUT),(*a,0)) and same(vec(m,OUT+16),q),"First valid layer, mirror and weighted blend")
    for mode,at in product((0,2048),(-1,0.5,2.75,5,7)):
        m.start()
        m.put(MAIN+12,u32(mode))
        m.put(MAIN+84,f32(5))
        seen = []
        def clock(cpu,a,b,c,d):
            seen.append(one(cpu))
            cpu.singles(0,0,0,1)
            return 0
        m.singles(at)
        m.call(16554,ACT,0,0,stubs={r[18981]:clock})
        v = min(max(0,at),5)
        require(seen==[math.floor(v) if mode else v]*2,"Clip and optional round before both reads")
    for mode,w,mirror in product((0,0x40000),(0,0.25,0.75,1),(0,1)):
        m.start(2)
        m.put(SECOND+12,u32(mode))
        m.put(SECOND+72,f32(w))
        for i,p in enumerate((MAIN,SECOND)):
            addr = INPUT+i*48
            m.put(p+0xe8,u32(addr))
            m.put(addr,u32(1)+bytes(12)+f32(*((0,0,0,1) if not i else (0,0.6,0,-0.8))))
        m.put(OUT,bytes([9])*32)
        m.singles(1)
        m.call(16554,ACT,OUT if mirror else 0,0 if mirror else OUT+16,allow=((OUT,32),))
        norm = math.hypot(0.6*w,1-0.2*w)
        expect = (0,-0.6*w/norm,0,(1-0.2*w)/norm)
        require((same(vec(m,OUT+16),expect) and m.get(OUT,16)==bytes([9])*16) if not mirror else
                (vec(m,OUT)==(0,0,0,0) and m.get(OUT+16,16)==bytes([9])*16),"Signed quaternion and output opt-outs")


def move(m):
    r = m.r
    for turn,axis,start,step,weight in product(range(4),range(3),(0,1,3,12),(1,2),(0,0.25,1)):
        allow = m.start()
        m.put(ACT+0xd20+axis*4,u32(0x10000+turn*16384))
        m.put(MAIN+0x50,f32(start,8))
        m.put(ACT+0xd00,f32(8,16,32))
        m.put(ACT+0xd70,f32(4,-8,0))
        m.put(ACT+0x60,f32(0.5,2,1))
        m.put(ACT+0x14,f32(step))
        pairs = []
        def values(cpu,p,b,c,d):
            t = one(cpu)
            pairs.append((p,t))
            if p==MAIN+0xd8:
                cpu.singles(t,3*t,2*t,0)
            else:
                cpu.singles(0,0,0,1)
            return 0
        m.singles(weight,1-weight)
        m.call(19242,ACT,allow=allow,stubs={r[18981]:values})
        lo,hi = (min(max(0,start-step),8),min(max(start,step),8))
        require(pairs==[(MAIN+off,t) for t in (lo,hi) for off in (0xd8,0xe8)],"Two clamped root samples")
        a,b = (hi-lo)*(1-weight),step*weight
        xyz = [(a+4*b)*0.5,2*(3*a-8*b),2*a]
        j,k = (axis+1)%3,(axis+2)%3
        for i in range(turn):
            xyz[j],xyz[k] = -xyz[k],xyz[j]
        expected = [v+b for v,b in zip(xyz,(8,16,32))]
        require(same(vec(m,ACT+64),(*expected,0)) and same(vec(m,ACT+0xd00,3),expected),
                "Rotation, root sum and actor copy")

def replace(m):
    r = m.r
    for keep,old,kind,layer in product((0,INPUT),(0,OUT),(0,1,15),range(3)):
        allow = m.start(2)
        dest = ACT+0xc04+4*kind
        m.put(dest,u32(old))
        for i,p in enumerate((MAIN,SECOND)):
            m.put(p+4,h16(0xa000|(kind if layer==i else kind^1)<<8|41)+h16(9))
        m.call(16556,ACT,keep,kind,allow=allow,stubs=m.stubs_for(21152,21153))
        require(m.word(dest)==keep and [e[:2] for e in m.events]==
                [(r[k],p) for k,p in ((21153,old),(21152,keep)) if p] and
                all(m.get(p+6,2)==h16(2 if layer==i else 9) for i,p in enumerate((MAIN,SECOND))),
                "Release, retain and invalidate by motion bank")
        m.put(ACT+0xc40,u32(old))
        m.put(ACT+4,u32(0x47))
        m.call(19250,ACT,allow=allow,stubs=m.stubs_for(21153))
        require(not m.word(ACT+0xc40) and m.word(ACT+4)==0x847 and m.get(ACT+0xd2c,1)==bytes([1]),
                "Clear bank fifteen and arm actor bit eleven")


def change(m):
    r = m.r
    def submit(cpu,a,b,c,d):
        cpu.args = (a,b,c,d)
        cpu.floats = tuple(one(cpu,j) for j in range(3))
        return passed
    stubs = {r[16550]:submit,r[16221]:const(371)}
    for layer,delay,scale,flags,passed in product((0,1),(-1,0,1,2,4),(0,2,4),
                                                  (0,1,8,16,24,32,33,40),(0,1)):
        allow = m.start(2)
        m.put(MAIN+6,h16(2))
        m.put(ACT+0xd48,u32(33))
        m.put(ACT+0xd60,u32(65))
        m.put(ACT+0xd70,f32(1,2,3,4))
        m.singles(delay,5,scale)
        m.call(19208,ACT,layer,42,flags,stubs=stubs,allow=allow)
        extra = delay+2 if delay>0 else delay
        expected = extra/scale if scale and not layer else extra
        require(m.args==(ACT,layer,42,65536 if expected!=0 else 0) and same(m.floats,(expected,5,scale))
                and one_at(m,ACT+0xd68)==(extra if not layer else 0),"Delay before scaling and call arguments")
        p = MAIN+0x130*layer
        pair = (20,21) if flags&8 else (30,31) if flags&16 else (10,11)
        require(vec(m,p+108,2)==(pair if passed else (0,0)) and
                m.word(p+12)==(0x2084 if flags&32 and passed else 0),"Successful layer flags and input pair")
        accept = passed and not layer
        require(m.word(ACT+0xd48)==(371 if accept else 33) and
                m.word(ACT+0xd60)==((flags if flags&1 else flags|32768) if accept else 65)
                and vec(m,ACT+0xd4c,5)==((5,5,0,0,20) if accept else (0,0,0,0,0))
                and vec(m,ACT+0xd70)==(1,2,3,4),"Primary-only changes after admission")
    passed = 1
    for before,delay in product((0,0.5,2,20),(0,0.5)):
        allow = m.start(1)
        m.put(ACT+0xf0,u32(INPUT))
        m.put(MAIN+0x50,f32(before,8))
        m.put(ACT+0xd70,f32(1,8,-1,3))
        m.singles(delay,1,1)
        def curve(cpu,a,b,c,d):
            t = one(cpu)
            cpu.singles(*((t,2*t,3*t,0) if a==MAIN+0xd8 else (0,0,0,1)))
            return 0
        m.call(19208,ACT,0,41,1,stubs={**stubs,r[18981]:curve},allow=allow)
        expected = (0,0,0,0) if before==20 else (1,2,3,0)
        require(vec(m,ACT+0xd70)==expected and m.trace.count(r[16554])==2,"One-time-unit root sample")
    for passed,rate in product((0,1),(1,2,4)):
        for i in (19251,19252):
            allow = m.start(2)
            m.put(CTX+0x404,f32(rate))
            m.put(CTX+0x40c,f32(2))
            m.singles(4,3,7)
            m.call(i,ACT,42,1,stubs=stubs,allow=allow)
            require(m.args==(ACT,1,42,65536) and m.floats==(6,3,rate*2 if i==19251 else 7)
                    and vec(m,ACT+0xd70)==(2,3,4,0),"Direct and scaled secondary route")


def one_at(m,p):
    return vec(m,p,1)[0]

def tick(m):
    r = m.r
    base = {r[16354]:zero,r[14245]:zero,r[21152]:zero,r[21153]:zero}
    for block,live in product((0,1,2,3,8,10),(0,1)):
        allow = m.start()
        m.put(ACT+4,u32(0x85e))
        m.put(ACT+0xd2c,bytes([live]))
        m.put(ACT+0xd20,struct.pack("<III",0x10034,0x21003,0xfffe0000))
        m.put(ACT+0xd00,f32(5,7,13,9))
        m.put(ACT+0xd10,f32(1,3,-2))
        m.put(ACT+0xd64,u32(block))
        m.call(19247,ACT,stubs=base,allow=allow)
        run = not block&8
        post = run and not block&2
        require(m.word(ACT+4)==0x5e+2048*live and
                len(m.events_of(14245))==int(run) and (r[16549] in m.trace)==run
                and [e[0] for e in m.events[-2:]]==([r[21152],r[21153]] if post else
                    [r[16354],r[14245]] if run else []),"Distinct early and late exits")
        require(vec(m,ACT+64)==((6,10,11,0) if post else (5,7,13,0) if run else (0,0,0,0)) and
                (not run or m.get(ACT+0xd20,12)==struct.pack("<III",52,4099,0)),"Narrow after the early exit")
    for lock,hold,delay,flags,n,scale in product((0,0.5,2),(0,1,3),(0,0.5,1,2),
                                               (0,2,0x8000,0x8002),(1,2),(1,2)):
        allow = m.start(n)
        m.put(ACT+0xd60,u32(flags))
        m.put(ACT+0xd30,f32(lock,hold,1))
        m.put(ACT+0xd58,f32(9))
        m.put(MAIN+0x5c,f32(scale,0.5))
        m.put(MAIN+0x44,f32(delay))
        m.put(MAIN+0x40,f32(1))
        m.put(MAIN+0x0c,u32(32))
        m.put(SECOND+0x0c,u32(35))
        m.call(19247,ACT,stubs={**base,r[19242]:zero},allow=allow)
        active = not hold and delay>0 and flags&32768
        partial = active and delay<1
        paused = bool(hold or active and delay>1)
        require(vec(m,ACT+0xd30,2)==(max(lock-1,0),max(0,hold-1)) and
                vec(m,ACT+0xd4c,4)==(5,6,scale*(1-delay) if partial else 9,scale),"Clock copies and timers")
        require(m.word(MAIN+12)==32+int(bool(lock))+16*paused and
                m.word(SECOND+12)==(35+16*paused if n==2 else 35),"Low bit on main only and hold on each active layer")
        require(len(m.events_of(19242))==int(bool(active and not flags&2)),"Correction can be suppressed independently")
        for p in (MAIN,SECOND)[:n]:
            expect = (6+scale*(1-delay),)*2 if partial else (6,5)
            require(vec(m,p+76,2)==expect,"Partial step refreshes both clocks of every active layer")
    for factor in (-0.5,0,0.5,1,2):
        allow = m.start()
        m.put(ACT+0xd00,f32(8,2,4,99))
        m.put(ACT+0xd10,f32(3,-1,1))
        m.put(ACT+0xd38,f32(factor))
        def dispatch(cpu,a,b,c,d):
            require(vec(cpu,a+64)==(8,2,4,0),"Current root copied before dispatch")
            cpu.put(a+64,f32(12,-2,6,0))
            return 0
        m.call(19247,ACT,stubs={**base,r[16549]:dispatch},allow=allow)
        root = (8+4*factor,2-4*factor,4+2*factor)
        require(vec(m,ACT+0xd00,3)==root and one_at(m,ACT+0xd38)==1 and
                vec(m,ACT+64)==(root[0]+3,root[1]-1,root[2]+1,0),"Unclamped one-shot factor then offset")

def yaw(m):
    r = m.r
    for wanted,mask,order,delta in product((0,8192,-8192),(0,1),(0,4),(-4,-3,-2,-1,0,1,2,3,4)):
        allow = m.start()
        m.put(ACT+0x38,u32(0xa0000+order))
        m.put(ACT+0xd64,u32(mask))
        target = wanted+(1 if wanted<0 else 0)
        m.put(ACT+0xd24,u32((target-delta)&65535))
        theta = wanted*math.pi/65536
        def dispatch(cpu,a,b,c,d):
            cpu.put(a+80,f32(0,math.sin(theta),0,math.cos(theta)))
            return 0
        stubs = {r[16354]:zero,r[16549]:dispatch,r[21152]:zero,r[21153]:zero}
        m.call(19247,ACT,stubs=stubs,allow=allow)
        changed = mask and order==4 and abs(delta)>2
        expected = (target if changed else target-delta)&65535
        require(m.word(ACT+0xd24)==expected and m.get(ACT+0xd44,1)==bytes([changed])
                and m.trace.count(r[19213])==1+changed,"Main yaw threshold and signed truncation")

def integrated(m):
    r = m.r
    for before,step,rate,hold,delay in product((3,10),(0.5,1,2),(0.5,1,2),(0,1),(0,0.25,1,3)):
        allow = m.start()
        m.put(ACT+0xf0,u32(INPUT))
        m.put(ACT+0x14,f32(step))
        m.put(ACT+0xd60,u32(0x8002))
        m.put(ACT+0xd34,f32(hold))
        m.put(MAIN+0xc,u32(4))
        m.put(MAIN+0x44,f32(delay))
        m.put(MAIN+0x4c,f32(before,-3,90,0,rate,0,-17,-18))
        m.call(19247,ACT,stubs=m.stubs_for(16354,21152,21153),allow=allow)
        require(all(t in m.trace for t in (r[16549],r[16565],r[16551]+0x794)),"Active layer tail")
        partial = not hold and delay>0 and delay<step
        stopped = hold or delay>step
        a = before+(step-delay)*rate if partial else before
        b = a if stopped else a+step*rate
        require(vec(m,MAIN+76,2)==(b,a) and vec(m,ACT+0xd4c,2)==(-3,before),"Clocks before and after dispatch")
    for delay,step,span,mix in product((0.25,0.75,1,2),(0,0.5,1,2),(0.5,1,2),(0,0.5,1)):
        allow = m.start()
        m.put(ACT+0x14,f32(step))
        m.put(ACT+0xd60,u32(0x8000))
        m.put(MAIN+0x40,f32(span,delay))
        m.put(MAIN+0x60,f32(mix))
        weights = []
        def capture(cpu,a,b,c,d):
            weights.append((one(cpu),one(cpu,1)))
            return 0
        m.call(19247,ACT,stubs={**m.stubs_for(16354,21152,21153),r[19242]:capture},allow=allow)
        ratio = min(1,delay/min(step,span)) if step else 0
        require(weights==([(ratio*mix,ratio*(1-mix))] if step else []),"Scaled weights at root correction")


def survey(images):
    return measure(images,lookup,STARTS,RootMotion,(init,sample,move,replace,change,tick,yaw,integrated))
