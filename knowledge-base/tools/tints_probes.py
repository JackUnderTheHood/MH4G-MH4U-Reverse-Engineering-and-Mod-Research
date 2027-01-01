"""Trace color sources to the concrete effect owner and the selected output buffers."""
from itertools import product

from actor_probes import load_word
from entry_checks import targets
from generator_probes import lookup as classes
from native_index import require
from particles_probes import (Particle,lookup as particles,words,OWNER,STATE,DATA,PEER,PARAM,SPEC,
                              OUT,CHILD,VT,ARENA,f32,u32,h16,near,single)
from keyframes_probes import SYS
from region_fixture import measure

TINT = ARENA+0xc0000
SESSION = ARENA+0xc4000
BASE = ARENA+0xc8000
OTHER = ARENA+0xd0000

STARTS = (5549,5798,5818,5820,5846,5880,5884,5935,6299,6309,18602,18818,21144,21145,21146,22241,23234)


def lookup(images):
    rows = particles(images)
    family = classes(images)
    for reg,r in rows.items():
        source = family[reg]
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        r["model"] = source["table",6310]
        r["effect"] = source["vtable"]
        r[6309],r[6299],r[22241] = val("model",32),val("model",96),val("effect",140)
        require(r[6296]==val("model",92),"Model initializer")
        targets(im,r,((6309,8,5935),(6309,0x7c,5818),(5935,12,5549),(5935,0x1c,5548),
                      (5935,0x2d0,23234),(5549,0x11c,18818),(5818,0x1c,5805),
                      (6299,8,5820),(6299,0x2c,6300),(6299,0x44,5798),(6299,0xd4,6307),
                      (5820,0x74,5880),(5880,0x1c,21145),(5880,0x4c,5846),(5880,0x64,5798),
                      (5798,16,21144),(5846,0x22c,21146),(5846,0x2ac,5884),(22241,0x194,18602),(22241,0x364,1467),(1467,0x20,3586),
                      (5884,0x8c,5914)))
        require(val(5549,0x1b0)==r["clock"] and val(5935,0x404)==r["black"]
                and val(5935,0x410)==r["integers"],"Generator services")
        r["global"],r["check"],r["palette"] = val(1467,0x60),val(22241,0x400),val(22241,0x3fc)
        require(val(3586,0x18)+16==r["global"] and
                [val(18818,12+4*k)-r[18818] for k in range(5)]==[64,32,40,48,56],"Session and type switch")
    return rows


class Colors(Particle):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(**{"global":SESSION,"check":TINT})
        self.data(r["palette"],1024)
        self.put(OWNER,u32(r["model"]))
        self.put(PEER,u32(r["effect"]))
        self.put(OWNER+0x2c,u32(BASE))
        self.put(CHILD,f32(1,0,0,0,0,1,0,0,0,0,1,0,1,3,5,1))
        self.put(CHILD+224,f32(2,3,4,0))
        self.put(PEER+0x23c,f32(1))

RAMP = ((2,0,.25,.5),(6,.5,.75,1),(14,1,0,.25),(-1,.25,1,.125))
TIMES = (-3,0,1,2,3,4,5,6,7,10,12,14,15,32)


def rgb(t):
    for row,next_row in zip(RAMP,RAMP[1:]):
        a,b = row[0],next_row[0]
        if a<=t<=b:
            return tuple(x+(t-a)*(y-x)/(b-a) for x,y in zip(row[1:],next_row[1:]))
    return RAMP[-1][1:]


def alpha(a,b):
    k = single(1/255)
    return int(single(255*single(single(a*k)*single(b*k))))


def callback(m):
    m.put(SPEC,f32(*[x for row in RAMP for x in row]))
    for t in TIMES:
        m.singles(t)
        m.call(18602,SPEC,OUT,OUT+4,OUT+8,allow=((OUT,12),))
        require(m.get(OUT,12)==f32(*rgb(t)),"Linear RGB or negative fallback")
    source = ((192,240,14,128),(5,99,255,255),(0,127,64,3),(120,44,199,99))
    rows = ((255,127,100,127),(64,210,239,130),(16,100,222,1))
    for j,row in enumerate(rows):
        m.uc.mem_write(m.r["palette"]+4*(j+7),bytes(row))
    m.put(PEER+0x258,u32(SPEC))
    m.put(PEER+0x268,bytes(rows[0]+rows[1]))
    bias = (150,20,3,255)
    m.put(PEER+0x260,bytes(bias))
    for mode,on,gain,gate,n in product((0,1,2,3,4,5,15),(0,1,255),(.5,1.,1.5),range(5),(1,3)):
        j = (n+mode+gate+on)%3
        t = TIMES[(mode*2+int(2*gain)+3*n+gate+on)%len(TIMES)]
        alpha_flag = (gate+n+on)%3
        m.put(OWNER+0x3c,u32(mode<<24|0xc0c0c0c0))
        m.put(PEER+0x23a,bytes([j+7]))
        m.put(PEER+0x23c,f32(gain))
        m.put(PEER+0x230,f32(t))
        m.put(PEER+0x228,u32(8 if gate==1 else 0))
        m.put(PEER+0x24e,bytes([on if mode==3 else 1,on if mode==4 else 1,0,
                                 alpha_flag if mode==1 else 0,alpha_flag if mode==3 else 0,
                                 alpha_flag if mode==4 else 0]))
        m.put(PEER+0x258,u32(SPEC if on else 0))
        m.put(PEER+0x264,u32(0))
        m.put(SESSION+0xd72,bytes([int(gate==2)]))
        m.put(TINT+32,bytes([255 if gate==3 else 0,2 if gate==4 else 0]))
        original = bytes(x for row in source for x in row)
        m.put(OUT,original)
        m.call(22241,PEER,OWNER,OUT,n,allow=((OUT,4*n),(PEER+0x264,4)))
        expected = bytearray(original)
        for i in range(n):
            v,a = source[i][:3],source[i][3]
            if mode==2 and on:
                v = tuple(int(255*x) for x in rgb(t))
            if mode==1 or mode in (3,4) and on:
                tint = rows[j if mode==1 else mode-3]
                v = [int(single(x*y*single(1/255))) for x,y in zip(v,tint)] if mode==1 else tint[:3]
                if alpha_flag==1:
                    a = alpha(a,tint[3])
            if gate==0:
                v = [min(255,(int(x*gain)&255)+add) for x,add in zip(v,bias)]
            expected[4*i:4*i+4] = bytes((*v,a))
        require(m.get(OUT,16)==expected and m.get(PEER+0x264,4)==(bytes(rows[j]) if mode==1 else bytes(4)),
                "Slot, count, override, alpha and final RGB pass")
    m.put(SESSION+0xd72,bytes(1))
    m.put(TINT+32,bytes(2))
    m.put(PEER+0x228,bytes(80))
    m.put(PEER+0x23c,f32(1))
    m.put(OWNER+0x3c,u32(0))
    m.put(SPEC,bytes(128))

def strip(m):
    for src,d,age in product((0,1),(0,1),(0,99,0xffffffff)):
        m.clear(0,src,d,0x427,time=age)
        old = [(3.,4.,5.,0.),(-1.,6.,0.,0.)]
        m.put(STATE+32,f32(*old[0],*old[1]))
        m.call(21145,STATE,0xfe019,allow=((STATE+12,4),(STATE+20,4),(STATE+32+16*(1-d),16)))
        old[1-d] = old[1-src]
        flags = ((1-src)<<25)|((1-d)<<24)|0xe019
        require(m.word(STATE+12)==flags and m.word(STATE+20)==(age+1)&0xffffffff and
                all(m.v(STATE+32+16*i)==row for i,row in enumerate(old)),"Bank inversion, copy and age")
        m.put(OUT,f32(6,8,10,4))
        m.call(21146,STATE,OUT,allow=((STATE+32,32),))
        require(m.get(STATE+32,32)==2*f32(6,8,10,0),"Duplicate triple")
    for kind in range(16):
        m.clear(opt=0x84000080)
        m.put(STATE+0x4c,u32(OTHER))
        m.put(OTHER,words(SPEC,kind))
        m.put(SPEC+64,u32(m.r[5914]))
        m.call(21144,STATE,stubs=m.stubs_for(5914),allow=((STATE+12,4),(STATE+0x4c,4)))
        clear = (kind&7) in (1,2)
        require(m.word(STATE+12)==0x81000080 and m.word(STATE+0x4c)==(0 if clear else OTHER)
                and [e[0] for e in m.events_of(5914)]==([OTHER] if clear else []),"Optional release service")
    m.put(SPEC,bytes(128))
    for length,waiting in product(range(1,5),range(4)):
        for removed in range(length):
            live = [STATE+j*512 for j in range(length)]
            free = [OTHER+j*512 for j in range(waiting)]
            for group,off in ((live,168),(free,176)):
                m.put(OWNER+off,words(group[0],group[-1]) if group else bytes(8))
                for j,p in enumerate(group):
                    m.put(p,words(group[j-1] if j else 0,(group+[0])[j+1],j,0x4000003)+bytes(64))
            s = live.pop(removed)
            free.append(s)
            ret = m.call(5798,OWNER,s,allow=((OWNER+168,16),(s+12,4),*((p,8) for p in live+free)))
            require(ret==(live+[0])[removed] and m.word(s+12)==3,"Next old live node and cleared active flag")
            for group,off in ((live,168),(free,176)):
                expected = words(group[0],group[-1]) if group else bytes(8)
                require(m.get(OWNER+off,8)==expected,"Chain ends")
                for j,p in enumerate(group):
                    require(m.get(p,8)==words(group[j-1] if j else 0,(group+[0])[j+1]),"Both links")
    m.put(OWNER+168,bytes(16))

def move(m):
    m.put(OWNER+0xe8,u32(SPEC))
    for start,delta,delay in product((0.,1.,5.),(-2.,0.,1.),(0,1,255)):
        m.put(SPEC,f32(0,delta,2,3))
        m.put(VT+144,u32(17|delay<<16)+f32(1,start))
        ok = m.call(5884,OWNER,VT+128,OUT,OUT+16,stack=(0,0),stubs=m.stubs_for(5914),
                    allow=((VT+144,4),(VT+152,4)))
        f = start+delta
        result = start if f<0 else min(f,5)
        expected = (1 if f>5 else 17)|((delay if f<0 else max(0,delay-1))<<16)
        require(ok==int(f<0) and m.get(VT+152,4)==f32(result) and m.word(VT+144)==expected
                and len(m.events_of(5914))==int(f>=0 and delay==0),"Negative exit, bound and delay")
    m.put(OWNER+0xe8,u32(0))
    m.put(SPEC,bytes(128))
    for path,flag,force,start in product((5846,5880,5820),(0,1),(0,1),(2,-5,0)):
        m.clear(0,1,0,time=7)
        m.put(STATE+32,f32(8,9,10,11,13,14,15,16))
        m.put(OWNER+168,words(STATE,STATE))
        m.put(OWNER+12,u32(4))
        m.put(OWNER+0xd4,u32(0x10000))
        m.put(OWNER+0xc8,u32(0x30009))
        m.put(VT+144,bytes(16)+f32(start,2,3,0)+words(flag<<24))
        args = (STATE,VT+128,force) if path==5846 else ()
        ret = m.call(path,OWNER,*args,allow=((STATE+12,4),(STATE+20,4),(STATE+32,32),(OWNER+202,2)))
        opt = (2<<24 if path==5846 else (1<<24)|1) | (flag<<7) | ((force<<11) if args else 0)
        require(m.get(STATE+32,32)==2*f32(1+2*start,9,17,0) and m.word(STATE+12)==opt
                and m.word(STATE+20)==7+int(not args) and (path==5880 or ret==1) and
                m.word(OWNER+0xc8)==(9 if path==5820 else 0x30009),"World position and dispatch")
    for enabled,nodes in product((0,1),(0,1)):
        m.put(OWNER+12,u32(4*enabled))
        m.put(OWNER+168,words(STATE*nodes,STATE*nodes))
        m.put(OWNER+0xc8,u32(0x50010))
        ok = m.call(5820,OWNER,allow=((STATE,64),(OWNER+202,2)))
        require(ok==enabled*nodes and m.word(OWNER+0xc8)==16,"Admission and count reset")
    m.put(VT+144,bytes(64))
    m.put(OWNER+168,bytes(16))
    m.put(OWNER+0xc8,bytes(8))
    m.put(OWNER+12,u32(0))

def options(m):
    for code in (*range(10),31,255,0xffffffff):
        want = {1:14,2:10,3:6,4:9}.get(code,8)
        require(m.call(18818,code)==want,"Selector to output mode")
    for flags in (0,1,0x10000,0x400000,0x410000):
        m.put(DATA,u32(flags))
        ret = m.call(5818,OWNER,stubs=m.stubs_for(5805))
        require(ret==int(bool(flags&65536)) and
                [e[0] for e in m.events_of(5805)]==([OWNER] if flags&0x10000 and flags&0x400000 else []),
                "Model enable and optional bind")
    raw = {22:17,23:17,12:12,26:4,2:8,5:1,7:3,13:18,27:26,31:2,15:18}
    for main,env,extra,bit in product((0,0x20000),(0,0x100,0x200,0x300),(0,1),range(32)):
        m.put(PEER+240,u32(env))
        m.put(DATA,words(main,1<<bit))
        m.put(DATA+20,u32(extra<<16))
        v = 0x1000 if env&512 else 0
        if bit in raw:
            v |= 1<<raw[bit]
        if main:
            v |= 32
        else:
            if bit in (4,29,30):
                v |= 1 | {4:0,29:1<<24,30:1<<25}[bit]
            if bit==14:
                v |= 1<<21
            if bit==28:
                v |= (1<<21)|1
            elif extra and not env&256:
                v |= {10:2048,11:1024,3:0x100000}.get(bit,512)
        require(m.call(23234,PEER,DATA)==v,"Owner gate and one-bit mapping")
    m.put(PEER+240,u32(0))
    m.put(DATA,bytes(128))

def configure(m):
    for code,mode,clock,owner,shared in product((0,1,2,3,4,6),(0,3,4,15),(0,1),(0,128),(0,0x8000000)):
        m.put(OWNER+0x3c,u32(0x8f000042))
        m.put(PEER+0xf0,u32(owner))
        m.put(BASE+8,u32(shared))
        m.put(DATA,words(code<<8|17,234,345))
        m.put(DATA+0x18,u32(mode))
        m.put(SYS+0x138,bytes([clock]))
        m.call(5549,OWNER,allow=((OWNER+12,4),(OWNER+60,6),(OWNER+76,4),(OWNER+0x80,12),(OWNER+0x98,4)))
        expected = mode<<24 | int(bool(clock or shared))<<30 | 0x42
        require(m.word(OWNER+0x3c)==expected and m.word(OWNER+0x84)==shared and m.word(OWNER+0x88)==234
                and m.word(OWNER+0x98)==(0 if owner else 345)
                and m.get(OWNER+64,2)==bytes([17,{1:14,2:10,3:6,4:9}.get(code,8)]),"Independent generator flags")
    m.put(BASE,bytes(256))
    m.put(PEER+0xf0,u32(0))
    m.put(SYS+0x138,bytes(1))
    m.put(DATA,bytes(0x200))
    for seed,kind,entry in product((0,2,4095),(0,1,2,3),(5935,6309)):
        m.put(OWNER+0x3c,u32(0))
        m.put(OWNER+0x44,u32(seed))
        for j,off in enumerate((64,136,144,152)):
            m.put(BASE+off,f32(j,2))
        m.put(DATA,u32((kind&1)<<16))
        m.put(DATA+24,u32(kind<<16|kind))
        m.put(DATA+32,f32(2,3))
        m.put(DATA+64,words(23,11,0x127acdde,0x80785634))
        m.put(OWNER+0x168,bytes(48))
        m.put(CHILD+0x110,u32(0x400 if kind==3 else 0))
        m.call(entry,OWNER,allow=((OWNER,448),))
        expected = f32(*[j+2*m.draw(seed,j+1) for j in range(4)])
        require(m.word(OWNER+68)==seed+4 and m.get(OWNER+240,4)+m.get(OWNER+344,12)==expected
                and m.get(OWNER+384,8)==f32(2,3) and m.word(OWNER+392)==DATA+32 and
                m.word(OWNER+184)==(0x4000 if kind==3 else 0),"Four shared samples, scale and mirror")
        require(bool(m.word(OWNER+228)&1024)==bool(kind&1),"Derived mode")
        if entry==5935:
            require(m.get(OWNER+360,16)==m.get(m.r["black"],4)*4 and
                    m.word(OWNER+376)==0 and m.get(OWNER+396,1)==b"\0","Shared reset")
        else:
            require(m.get(OWNER+360,8)==m.get(DATA+72,8) and m.get(OWNER+396,1)==bytes([23])
                    and m.word(OWNER+376)==DATA+72 and m.get(OWNER+66,1)==bytes([55 if kind&1 else 5]),
                    "Model override after shared defaults")
    m.put(CHILD+0x110,u32(0))
    m.put(BASE,bytes(256))
    m.put(DATA,bytes(0x200))

def integrated(m):
    m.put(DATA+0x48,words(0x80ffffff,0x7ffeeddd))
    m.put(DATA+0x20,f32(1,0))
    m.put(PEER+0x228,u32(8))
    m.put(PEER+0x24e,bytes([1,1]))
    m.put(PEER+0x252,bytes([1,0]))
    m.put(VT+128,bytes(64))
    allowed = ((STATE,0x120),(OWNER+68,8),(SPEC,16),(SPEC+32,4),(VT+4,4),(VT+128,64))
    for mode,abort in product((0,3,4),(0,1)):
        m.put(OWNER+8,bytes(12))
        m.put(OWNER+0x3c,u32(0))
        m.put(OWNER+0xa8,bytes(16))
        m.put(OWNER+0xc8,u32(5))
        m.put(OWNER+0xd4,u32(0))
        m.put(DATA+0x18,words(mode))
        m.put(PEER+0x268,words(0x80665544,0x80443322))
        m.call(6309,OWNER,allow=((OWNER,448),))
        require(m.word(OWNER+60)==mode<<24,"Tint request")
        m.clear()
        m.call(6296,OWNER,STATE,SPEC,allow=allowed)
        start = {3:alpha(128,128)<<24|0x665544,4:0x80443322}.get(mode,0x80ffffff)
        require(m.word(STATE+260)==0x80ffffff and m.get(STATE+240,8)==words(start,start)
                and sum(p==STATE+240 for p,n in m.writes)==1+int(mode!=0),"Birth tint and base isolation")
        m.put(OWNER+0xa8,words(STATE,STATE))
        m.put(OWNER+12,u32(4))
        m.put(PEER+0x268,words(0x40ffff00,0x300000ff))
        if abort:
            m.put(STATE+16,u32(0x100))
            m.put(STATE+64,f32(1,1,-2))
        ret = m.call(6299,OWNER,allow=((STATE,256),(OWNER+202,2),(OWNER+168,16)))
        last = 0x80ffffff if abort or not mode else (alpha(128,64)<<24|0xffff00 if mode==3 else 0x800000ff)
        require(ret==1 and m.word(STATE+260)==0x80ffffff and m.get(STATE+240,8)==words(last,start)
                and m.word(OWNER+200)==0x10005 and m.word(OWNER+168)==(0 if abort else STATE)
                and m.word(OWNER+176)==(STATE if abort else 0),"Selected tint after update and removal on failed scalar")
    require(m.summary.pop(6296)==6,"Initializer already measured in model controls")
    for active in (0,4):
        m.put(OWNER+12,u32(active))
        m.put(OWNER+168,bytes(8))
        require(m.call(6299,OWNER,allow=((OWNER+202,2),))==0 and m.word(OWNER+200)==5,
                "Empty update returns zero and clears the count")


def survey(images):
    return measure(images,lookup,STARTS,Colors,(callback,strip,move,options,configure,integrated))
