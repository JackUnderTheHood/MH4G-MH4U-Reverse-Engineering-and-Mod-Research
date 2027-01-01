"""Check local monster event selection and state serialization. Stop at the service boundary."""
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
OUT = ARENA+0xb0000
ROSTER = ARENA+0xc0000
HUNTERS = ARENA+0xd0000
HUNT = ARENA+0xe0000
SERVICE = ARENA+0xf0000

STARTS = (2552,2560,2582,4497,13450,13470,13486,13550,13560,15805,15880,16014,16015,
          16113,16315,16523,24661,24665,24667,24671)


def lookup(images):
    starts = recover(images,{15880:(0x84,0x448),16014:(0x32c,0x3d4),16015:(0,0x348),
                             17430:(0x32c,0x180),2582:(0xb0,0x90),2560:(0,0xd8)})
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((17430,0x360,24671),(17430,0x370,24671),(17430,0x37c,24671),
                      (15880,0x1c,3643),(15880,0x98,16014),(15880,0xb8,16015),
                      (15880,0xd8,24665),(15880,0x140,24661),(15880,0x1d8,24667),
                      (15880,0x2ec,13470),(15880,0x3d4,13450),(15880,0xe8,16113),
                      (15880,0x404,16113),(16113,0x2c,13486),(16014,0x24,4497),
                      (16014,0x34,16113),(16014,0x280,16523),(16014,0x2a0,15805),
                      (16014,0x2e8,13578),(16014,0x2f8,15831),(16014,0x3fc,16099),
                      (16014,0x6ec,13470),(16015,0x1c,4497),(16015,0x2c,16113),
                      (16015,0xcc,13560),(16015,0x354,13550),(16015,0x448,2552),
                      (16015,0x4a4,13470),
                      (2560,0x6c,13745),(2560,0x98,20591),(2560,0xcc,20591),
                      (2582,0xec,20591),(2582,0x100,13745),(2582,0x134,20591)))
        for a,b,i in ((0x420,0x2f4,16184),(0x4bc,0x318,15838),(0x620,0x3ac,16422),
                      (0x654,0x3e0,16194),(0x66c,0x3f8,16315)):
            targets(im,r,((16014,a,i),(16015,b,i)))
        targets(im,r,((16194,8,16221),))
        require(tail(im,r[13450]+0x34)==r[2560] and tail(im,r[13470]+0x34)==r[2582],
                "Distinct record routes")
        for name,i,p in (("manager",15880,0x4d0),("system",15880,0x4cc),("queue",13470,0x38),
                         ("active",2560,0xd8),("provider",2560,0xdc),("quest",2560,0xe4)):
            r[name] = load_word(im,r[i]+p)
        for name,checks in (("manager",((16113,0x3c),(16014,0x328),(16015,0x34c))),
                             ("queue",((13450,0x38),(16015,0x4c4))),
                             ("system",((2552,0x6c),(2560,0xe0),(2582,0x148))),
                             ("active",((2582,0x140),)),("provider",((2582,0x144),)),
                             ("quest",((2582,0x14c),))):
            require(all(r[name]==load_word(im,r[k]+p) for k,p in checks),"Service globals")
        require(tuple(load_word(im,r[15880]+0x58+4*i)-r[15880] for i in range(11))==
                (0x9c,0x84,0xa4,0xc4,0x12c,0x1c4,0x284,0x2f8,0x9c,0x36c,0x3e0),"Selector vector")
        r["code"] = 0xad60 if reg=="jpn" else 0xad64
    return starts


class Signals(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(manager=ROSTER,system=SYS,provider=SERVICE,queue=OUT,quest=QUEST,active=1)
        self.put(SERVICE+0x64,u32(CHILD))
        self.put(OWNER,u32(VT))
        self.put(OWNER+0xe28,u32(STATE))
        self.put(PEER+0xe28,u32(HUNT))
        self.put(VT+0x138,u32(r[17430]))
        self.put(VT+0x140,u32(r[24671]))
        self.put(PARAM+4,u32(SPEC))
        self.put(OWNER+0x8d88,u32(DATA))
        self.put(SYS+0x5d,[1])
        self.put(SYS+0x2f,[33])
        self.put(STATE+0x1c2,[19])
        self.put(STATE+0x1c4,h16(0x7639))
        self.put(STATE+0x7989,[25])
        self.prefix = h16(0x7639)+bytes([25,19])

    def collect(self,idx,*args,**opts):
        self.payload = []
        def take(t,target,p,size,mask):
            require(target==CHILD and t.stack(1)==6,"Controlled service endpoint")
            self.payload.append((t.get(p,size),mask,t.stack()))
        stubs = {self.r[20591]:take,self.r[16221]:const(PARAM),
                 self.r[24671]:zero,self.r[17430]:zero}
        self.call(idx,*args,stubs=stubs,**opts)
        return self.payload


def small(m):
    for tag in (0,1,2,128,255):
        m.put(DATA,bytes([tag])*200)
        for i,n in ((24665,6),(24661,10),(24667,8),(24671,6)):
            m.put(OUT,bytes([tag^255])*24)
            m.call(i,OUT+4,DATA,allow=((OUT+4,n),))
            require(m.get(OUT+4,n)==(bytes([tag])*6 if i==24671 else bytes(n)),"Small span")
        for n in (0,1,2,3,4,7,8,31,32,33,108,148):
            m.put(OUT,bytes([255])*164)
            m.call(4497,OUT+4,n,MASK,allow=((OUT+4,n),))
            require(m.get(OUT,164)==bytes([255])*4+bytes(n)+bytes([255])*(160-n)
                    and m.r[4497]+4 in m.trace,"Length and zero prefix")
        m.put(STATE+0x530,[tag])
        require(m.call(15805,OWNER)==(tag==2) and m.call(16523,OWNER)==(tag==1),"Mode predicates")
        for k in range(8):
            m.put(STATE+0x42f+k*6,[tag^k])
            require(m.call(16315,OWNER,k)==tag^k,"Second counter lane")
        m.put(ROSTER+0x32c,h16(257*tag))
        m.put(ROSTER+0x334,h16(257*tag))
        require(m.call(13550,ROSTER)==257*tag and
                m.call(13560,ROSTER,allow=((ROSTER+0x334,2),))==(257*tag|(0xffff0000 if tag>=128 else 0)) and
                m.get(ROSTER+0x334,2)==bytes(2),"Halfword access and signed consumption")
        m.put(OUT,bytes([254])*24)
        m.call(13486,0,tag,OUT,tag*65537,stack=(0x100+tag,tag^255),allow=((OUT,4),))
        require(m.get(OUT,4)==h16(tag)+bytes([tag,tag^255]),"Short header narrowing")
        m.call(16113,OWNER,tag,OUT,allow=((OUT,4),))
        require(m.get(OUT,4)==m.prefix,"Owner prefix")
    for mode,a,b in product((0,1,2),(0,1),(0,1)):
        m.put(SYS+0x2b,[mode])
        m.put(SYS+0x2e,[33+a,33])
        m.put(OUT+0x87b8,u32(17)+u32(17+b))
        require(m.call(2552,OUT)==(not (a if mode==1 else b)),"Identity branch")


def routes(m):
    for flag,provided,mode,key,blocked in product((0,1),(0,1),(0,1,2,3,4,5,6),(4,5,10,11,14,15,16,17,18),(0,1)):
        m.globals(active=flag)
        m.put(SERVICE+0x64,u32(CHILD*provided))
        m.put(SYS+0x2b,[mode])
        m.put(QUEST+m.r["code"],u32(blocked<<30))
        for i,j in ((13450,2560),(13470,2582)):
            m.put(DATA,bytes([255])*4+bytes(range(12)))
            ok = flag and provided and (mode==2 or (mode in (1,3,5) and not blocked))
            body = bytes([0,161 if mode==2 and ok else 33,key,0x34])+bytes(range(12))
            out = m.collect(i,ROSTER,33,256+key,0x1234,stack=(DATA,12),allow=((DATA,4),))
            option = 4 if j==2560 else 272 if key in (5,6,7,8,9,10,15,17) else 16
            want = [(body,128 if mode==2 else 256,option)] if ok else []
            require(out==want and m.get(DATA,16)==body and m.r[j] in m.trace,"Conditional forwarding")
            m.put(DATA,bytes([0,33,key,52])+bytes(range(12)))
            out = m.collect(j,OUT,DATA,16,allow=((DATA+1,1),))
            require(out==want and m.get(DATA,16)==body,"Raw body route")


def short_forms(m):
    m.globals(active=1)
    m.put(SERVICE+0x64,u32(CHILD))
    m.put(SYS+0x2b,[1])
    m.put(QUEST+m.r["code"],u32(0))
    m.put(STATE+0x7e19,[17])
    m.put(STATE+0x414,[29,19,23])
    m.put(STATE+0x1bc,f32(1.25))
    m.put(STATE+0x5e1,[42])
    m.put(STATE+0x7987,[253])
    m.put(STATE+0x5e4,f32(202))
    m.put(STATE+0x7ab8,h16(0x8162))
    m.put(STATE+0x1da,[21])
    m.put(STATE+0x198,f32(2,4,8))
    m.put(STATE+0x1ac,u32(27))
    for k in range(4):
        m.put(DATA+0x50+12*k,u32(k+7)+u32(k+17)+u32(k+27))
    for op,tag,active,key in product((0,3,4,5,6,7,8,9,10,11,255),range(6),(0,1),(17,65535)):
        m.put(SYS+0x5d,[active])
        m.put(STATE+0x1c0,[98 if tag&1 else 23])
        m.put(STATE+0x1c4,h16(key))
        m.put(STATE+0x7e54,f32(4))
        m.put(STATE+0x7992,[255 if tag&1 else 8])
        allowed = ((STATE+0x7e54,4),(STATE+0x7992,1))
        out = m.collect(15880,OWNER,op,tag,allow=allowed)
        val = (0,42,65533,3,0x8162,0)[tag]
        opts = {3:bytes([17,0]),4:h16(125)+bytes([tag,29,19,23]),
                5:bytes([tag,0])+h16(val) if 1<=tag<=4 else None,6:bytes([tag,0]),7:bytes([tag,21]),
                9:f32(2,8,4)+u32(27),
                10:struct.pack("<4I4H4B",*range(17,21),*range(7,11),*range(27,31)) if tag&1 else None}
        payload = opts.get(op) if active and key!=65535 else None
        record = bytes([0,33,5,op])+h16(key)+bytes([25,19])
        want = [(record+payload,256,4 if op==9 else 272)] if payload else []
        counter = (255 if tag&1 else 8)+int(bool(payload and op==6))
        require(out==want and m.get(STATE+0x7992,1)[0]==counter%256 and
                m.get(STATE+0x7e54,4)==f32(0 if payload and op in (6,7) else 4),"Selector forms")
    m.put(SYS+0x5d,[1])
    m.put(STATE+0x1c4,h16(0x7639))


def tagged(m,case,raw,mode):
    # Distinct byte patterns expose wrong indices, narrowing and padding.
    m.put(STATE,bytes((i*29+i//256+case)%256 for i in range(0x8000)))
    for base,data in ((0x1c0,[raw]),(0x1c2,[19]),(0x1c4,h16(0x7639)),(0x7989,[25]),(0x530,[mode]),
                      (0x5dc,f32(-1.75 if case%2 else 1.75)),(0x5e4,f32(200+case)),
                      (0x7ac0,f32(-5 if case%3 else 9)),(0x78b8,f32(case-3)),
                      (0x34c,[7,case%3,(case//2)%3,(case//3)%3]),(0x51c,[case%5]),
                      (0x1ee,[case%2,(case+1)%2]),(0x1f2,[case&2,case%3]),
                      (0x559,[16 if case%2 else 0]),(0x7e80,[case%4]),(0xb4f,[case%2]),
                      (0x34a,[case%2]),(0x7e70,[case&4]),(0x53a,[case&2]),(0xbbc,[case&1]),
                      (0x78bf,[case&2]),(0x797f,[case%6]),(0x7e54,f32(12))):
        m.put(STATE+base,data)
    for i in range(8):
        m.put(SPEC+6+10*i,h16(((case+i)%4-1)&65535) if case<10 else h16(i==7 and case==10))
    m.put(ROSTER+0x32c,h16(0x9163)+h16(0x8736))
    m.put(ROSTER+0x334,h16(0xced5))
    m.put(SYS+0x2e,[33 if case%4==2 else 21,33])
    m.put(ROSTER+0x18+4*7,u32(PEER if case%4 else 0))
    m.put(HUNT+0x140,[case%3])
    m.put(HUNT+0x1c4,h16(0x1234))
    m.put(STATE+0x278,[(3,8,0,3)[case%4],3,2,1,7 if case<8 else 255,19])
    return m.get(STATE,0x8000)


def packed(m,s):
    result = bytearray(m.prefix)
    extra = bytearray()
    for i in range(8):
        k = 0x42e+6*i
        for j,p in enumerate((result,extra)):
            if j and (len(extra)>=4 or m.get(SPEC+6+10*i,2) in (h16(0),h16(65535))):
                continue
            x = int.from_bytes(s[k+2+2*j:k+4+2*j],"little")
            p.extend(h16((x&4095)|((s[k+j]&15)<<12)))
    return result+extra.ljust(4,b"\x00")


def common_mask(s):
    return (0x20000*bool(s[0xbbc]) | 0x40000*bool(s[0x78bf]) | 64*bool(s[0x7e80]&2) |
            0x80000*bool(s[0x559]&16) | 0x200000*(s[0x1f3]==1))


def expect_full(m,s,case):
    buf = packed(m,s)
    buf.extend(s[0x198:0x1a4]+s[0x180:0x184]+s[0x624:0x628])
    for p in (0x218,0x228):
        buf.extend(s[p:p+12])
    for p in (0x1a8,0x1ac,0x1b0,0x7998,0x288,0x28a):
        buf.extend(s[p:p+2])
    buf.extend([s[0x1c9],s[0x7996],0,0])
    buf.extend(s[0x3e8:0x3ec])
    buf.extend([s[0x202],s[0x14c],s[0x201],s[0x7995]])
    buf.extend(s[0x7a40:0x7a42]+s[0x520:0x522])
    mask = common_mask(s) | (s[0x34d]==1) | 2*(s[0x530]==1) | 0x10000*(s[0x530]==2)
    mask |= 0x4000*(s[0x34e]==1) | 0x8000*(s[0x34f]==1) | (4*s[0x51c] if s[0x51c]<4 else 0)
    mask |= 16*(case%2==0) | 1024 | 32*(case%3==0) | 128*(s[0x1ee]==1) | 256*(s[0x1ef]==1)
    mask |= 4096*bool(s[0x1f2]) | 8192*bool(s[0xb4f]) | 512*(s[0x34a]==0)
    mask |= 2048*bool(s[0x7e70]) | 0x100000*bool(s[0x53a])
    buf.extend(u32(mask))
    buf.extend([s[0x34c],s[0x5e1],s[0x7a70],s[0x7aae]])
    buf.extend(s[0x278:0x27c]+s[0x27e:0x280])
    k = s[0x27c]
    if s[0x278]==8:
        k |= s[0xb4e]<<8
    elif s[0x278]==3:
        k = 0x1234 if k==7 and case%4 and case%3 else 65535
    buf.extend(h16(k)+h16(s[0x27d])+bytes(2)+s[0x280:0x288])
    buf.extend(bytes(20))
    buf.extend([s[0x7e81],s[0x7993],s[0x5f5],case>3])
    require(len(buf)==148,"Full length")
    return bytes(buf)


def expect_short(m,s,case,arg):
    buf = packed(m,s)
    buf.extend(s[0x198:0x1a4]+s[0x180:0x184])
    for p in (0x1a8,0x1ac,0x1b0):
        buf.extend(s[p:p+2])
    buf.extend([s[0x1da],s[0x14c],s[0x7e81],s[0x5e1],s[0x7a70],s[0x7aae],s[0x34a],0])
    buf.extend(s[0x7ad8:0x7ada]+u32(common_mask(s)))
    for p in (0x7960,0x7976,0x795c,0x7a76,0x7a7e,0x7a8a,0x7a96,0x7aa2,0x520,0x7ab2):
        if s[0x1c0] in (24,110) and p in (0x7976,0x7a76):
            buf.extend(h16(0x9163 if p==0x7976 else 0x36))
        else:
            buf.extend(s[p:p+2])
    buf.extend(h16(65535 if case%2 else 1)+h16(200+case)+s[0x7970:0x7974]+s[0x799e:0x79a0])
    buf.extend(h16(0xced5) if s[0x1c0] in (83,111) else s[0x528:0x52a])
    buf.extend(s[0x532:0x534]+s[0x7aea:0x7aec]+s[0x3e8:0x3ec]+s[0x7a40:0x7a42]+s[0xb15:0xb17])
    buf.extend([arg==1 or case%4==2 or s[0x797f]==5,case>3])
    buf.extend(s[0x7af6:0x7af8])
    require(len(buf)==108,"Compact length")
    return bytes(buf)


def large_forms(m):
    m.put(SYS+0x2b,[1])
    m.put(QUEST+m.r["code"],u32(0))
    for case,op,dispatch,arg in product(range(12),(1,2),(0,1),(0,1,2)):
        raw = (1,23,24,25,82,83,84,109,110,111,112,254)[case]
        s = tagged(m,case,raw,case%4)
        entry = 16014 if op==1 else 16015
        calls = (15880,OWNER,op,arg) if dispatch else (entry,OWNER,33,5,op)
        seq = () if dispatch else (arg,)
        data = expect_full(m,s,case) if op==1 else expect_short(m,s,case,arg)
        out = m.collect(*calls,stack=seq,allow=((STATE+0x7e54,4),(ROSTER+0x334,2)))
        expected = bytes([0,33,5,op])+data
        require(out==[(expected,256,272)] and m.get(STATE+0x7e54,4)==f32(0) and
                m.get(ROSTER+0x334,2)==h16(0 if op==2 and raw in (83,111) else 0xced5) and
                len(m.events_of(24671))==1 and len(m.events_of(17430))==(op==1),"State payload")


def survey(images):
    return measure(images,lookup,STARTS,Signals,(small,routes,short_forms,large_forms))
