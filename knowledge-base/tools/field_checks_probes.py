"""Resolve ambiguous field anchors through their actual callers and guarded synthetic records."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,Fixture,f32,const
from replay_native import ARENA,u32,h16

STARTS = (2478,2479,3445,11220,11425,11433,11435,11436,11438,11440,11443,11667,11668,12247,17087,17281,21792,21807,21808,21809,23983)
OWNER = ARENA+0x10000
TOWN = ARENA+0x40000
DESK = TOWN+0x10660
WORK = ARENA+0x80000
SERVICE = ARENA+0xb0000


def lookup(images):
    fixed = {2478:76,2479:76,3445:40,11220:328,11425:120,11438:64,11440:156,11443:104,12247:464,12387:224,11433:520,11435:52,11436:104,17087:324,17281:528,21792:332,21807:60,23983:32,21785:60}
    spans = {i:(0,length)for i,length in fixed.items()}
    spans.update({12248:(0x6b8,276),12250:(0x970,92),17349:(316,272),17310:(1056,56),11441:(504,64),17377:(3152,28)})
    rows = recover(images,spans)
    pad = recover(images,{13656:(0x510,64)})
    for reg,r in rows.items():
        im = images[reg]
        r["char"] = 88 if reg=="jpn" else 92
        adjust = 0 if reg=="jpn" else 4
        r[13656] = pad[reg][13656]+adjust
        targets(im,r,[(13656,0x518-adjust,23983),(17310,0x444,17281),(11441,0x214,11433),
                      (17349,0x148,21809),(17349,0x164,21809),(17349,0x228,21808),(17349,0x244,21808)])
        require(r[17087]==tail(im,r[17377]+0xc6c),"Arena argument owner")
        for i in (21808,21809):
            require(tail(im,r[i]+84)==r[21792],"Shared inventory continuation")
        targets(im,r,[(17281,n,j)for n,j in ((20,24664),(204,17099),(228,4414),(444,17099),
                      (468,4414),(492,17099),(516,18572))])
        targets(im,r,[(17087,n,j)for n,j in ((52,4497),(100,17143),(128,21839),(200,17902),
                      (212,18171),(260,17822),(292,17680),(304,18144))])
        r[17401] = tail(im,r[17087]+324)
        targets(im,r,[(11433,n,j)for n,j in ((32,13772),(64,2478),(100,2479),(140,3637),
                      (148,4503),(252,3637),(264,4503),(348,3445))])
        targets(im,r,[(21792,n,j)for n,j in ((44,4216),(64,21732),(80,18227),(104,21732),
                      (116,17163),(140,17536),(156,21848),(184,424),(216,21954),(244,17613),
                      (280,4239))])
        targets(im,r,[(12247,0x38,19964),(12247,0x58,19966),(12247,0x64,11668),
                      (12247,0xf0,11667),(12247,0x1c0,12255),(12248,0x6c4,11668),(12250,0x980,11668)])
        targets(im,r,[(12387,212,10275),(11435,4,11425),(11425,72,11220),(11440,76,3637),(11440,88,4503)])
        r[4319] = tail(im,r[21792]+332)
        def val(i,n):
            return load_word(im,r[i]+n)
        require(val(17087,328)==6496 and val(17087,332)==0x9788,"Counter layout")
        r.update(session=val(17087,340),map=val(11433,520),pair=val(17087,344),
                 rows=val(17087,348),actor=val(17087,336),line=val(17281,528),
                 voice=val(17281,532),permit=val(17281,536),
                 manager=val(21792,344),roster=val(21792,352))
        r.update(origin=val(11220,336),rotation=val(11220,352))
        require(r["session"]==val(11433,524)==val(11440,156),"Gather and desk session pointers")
    return rows


class Member(Fixture):
    def __init__(self,*args):
        super().__init__(*args)
        self.control = Fixture(*args)
        self.globals(session=SERVICE,map=WORK,actor=WORK+16,voice=WORK+32,permit=WORK+64,
                     manager=WORK+192,roster=WORK+256)
        for key,val in (("origin",17),("rotation",31)):
            p = self.r[key]
            if p>=self.after:
                self.data(p,12)
            for i in range(3):
                self.bind(p+4*i,val+i)

def byte(m,p,v):
    m.put(p,bytes([v]))


def sample(m):
    head = OWNER+0xbc
    m.put(head,u32(0xeeeeeeee))
    m.put(head+4,b"".join(struct.pack("<HHH",i,31-i,2*i)for i in range(32)))
    for i in range(32):
        m.put(OWNER+0x180,u32(i))
        for previous in range(32):
            p = m.call(23983,head,previous)
            n = (i-previous)%32
            require(p==OWNER+192+6*n and m.get(p,6)==struct.pack("<HHH",n,31-n,2*n),"Pad history")
    m.put(OWNER+0x180,u32(0))
    require(m.call(23983,head,33)==head-2,"Only one wrap")


def capacity(m):
    member = OWNER+m.r["char"]
    for mask in (0,64,128,192,1,0xffffff3f,0xffffffff):
        m.put(member+0xf21c,u32(~mask&0xffffffff))
        m.put(member+0xf220,u32(mask))
        m.put(member+0xf224,u32(~mask&0xffffffff))
        bonus = (mask&192).bit_count()
        require(m.call(21807,OWNER,member)==1100+200*bonus,"Equipment capacity")
        m.control.put(member+0xf21c,m.get(member+0xf21c,12))
        require(m.control.call(21785,OWNER,member)==1200+100*bonus,"Item capacity")
        require(m.call(21807,0,member)==1100+200*bonus,"Second argument is the base")
        require(m.call(21807,member,member+4)==1500-200*bonus,"Offset control")
    for i,slot,kind,flags,mode in product((21808,21809),(0,1499),(0,10,11,12,13),
                                         (0,7,8,16,32,48,255),(0,1,0xffffffff)):
        rec = member+0x173e+28*slot
        m.put(rec-4,u32(0xfefefefe)+bytes([kind,flags])+bytes([0xa7])*30)
        r = m.call(i,OWNER,slot,mode,allow=((rec+1,1),),stubs={m.r[21792]:const(91)})
        accept = kind==11 or i==21808 and kind==12
        if not accept:
            require(not m.writes and not m.events and r==OWNER,"Unrelated kind")
            continue
        if i==21808:
            after = flags&~8 if mode else flags|8
        else:
            after = flags&~16 if mode else flags&~32|16
        require(m.writes==[(rec+1,1)] and m.get(rec+1,1)==bytes([after]) and
                r==91 and [e[:4]for e in m.events]==[(m.r[21792],OWNER,rec,0)],"Attachment toggle")


def follow_up(m):
    rec = OWNER+m.r["char"]+0x173e
    manager = WORK+192
    table = m.word(m.r[21792]+364)
    checks = [m.word(table+4*n)for n in range(22)]
    require(len(set(checks))==22 and max(checks)<0x10000 and m.word(table+88)==0xffffffff,
            "Continuation scan")
    for kind,rank,found,amount,scan,skip,busy in product((6,11,12,13),(4,5),(0,1),(62,63),(0,1),(0,1),(0,1)):
        roster = WORK+256
        m.globals(roster=roster)
        byte(m,rec,kind)
        stubs = m.stubs_for(21732,17536,17613,4319)
        stubs.update({m.r[k]:const(v)for k,v in ((4216,rank),(18227,found),(17163,amount),
                      (4239,busy))})
        def refresh(cpu,a,b,c,d):
            cpu.globals(roster=roster if scan else 0)
            return 1-scan
        stubs[m.r[21848]] = refresh
        stubs[m.r[21954]] = lambda _,a,b,c,d:b%2
        m.call(21792,OWNER,rec,skip,stubs=stubs)
        special = kind in (11,12)
        flags = ([799]if special and rank>=5 else [])+([2116]if found else [])
        require([e[0]for e in m.events_of(4216)]==[manager]*special and
                [e[:2]for e in m.events_of(21732)]==[(OWNER,k)for k in flags] and
                [e[:2]for e in m.events_of(18227)]==[(roster,rec)] and
                [e[:2]for e in m.events_of(17163)]==[(roster,2)]*found and
                [e[:2]for e in m.events_of(17536)]==[(roster,2137)]*int(found and amount>=63),
                "Optional inventory flags")
        require([e[:3]for e in m.events_of(21848)]==[(OWNER,rec,0)] and
                [e[:2]for e in m.events_of(21954)]==[(OWNER,k)for k in checks]*scan and
                [e[:2]for e in m.events_of(17613)]==[(roster,k)for k in checks if k%2==0]*scan and
                [e[:2]for e in m.events_of(4239)]==[(manager,kind)]*(1-skip) and
                m.events_of(4319)==[(manager,0,rec,0)]*int(not skip and not busy and kind!=6),
                "Scan and optional final request")


def arena(m):
    steps = m.stubs_for(17143,21839,17902,18171,17822,17680,18144)
    steps[m.r[17401]] = const(83)
    for tag in (0,99,100,101,255):
        m.put(DESK-4,b"Z"*6504)
        m.put(WORK+0xe2c,u32(WORK+0x4000))
        byte(m,WORK+0x402c,tag)
        m.put(TOWN+0x1f568,u32(7))
        span = ((DESK,6496),(TOWN+0x1f568,4),(TOWN+0x9788,1),(TOWN+0x97ab,1),(SERVICE+0x2e50,1))
        r = m.call(17087,TOWN,0x123,WORK,allow=span,stubs=steps)
        data = bytearray(6496)
        struct.pack_into("<II",data,0x154,0x123,WORK)
        data[0x1b3:0x1b5] = bytes([6 if tag==100 else 5,2])
        require(m.get(DESK-4,6504)==b"ZZZZ"+data+b"ZZZZ" and
                m.word(TOWN+0x1f568)==0 and m.get(TOWN+0x9788,1)==bytes([13]) and
                m.get(TOWN+0x97ab,1)==m.get(SERVICE+0x2e50,1)==bytes([1]),"Arena clear and tag")
        require([e[:3]for e in m.events_of(17143)]==[(TOWN,0,0)] and
                [e[:2]for e in m.events_of(21839)]==[(WORK+16,DESK+0x1ae)] and
                [e[0]for e in m.events_of(17902)]==[TOWN] and
                m.events_of(17822)==[(TOWN,m.word(m.r["pair"]),m.word(m.r["rows"]+4*n),1-n)
                                     for n in (0,1)] and
                [e[:2]for e in m.events_of(18144)]==[(TOWN,33)] and
                m.bits()==f32(24) and r==83,"Desk setup and transfer")


def ordinal(m):
    steps = m.stubs_for(24664,4414,18572)
    widths = m.get(m.r["line"],14)[::2]
    require(widths==bytes([4,4,3,4,3,5,3]),"Rank row widths")
    for kind,(x,y),active,allow,ok in product(range(7),((0,0),(2,1),(3,0),(4,0),(5,0),
                                              (6,0),(255,255)),(0,1),(0,2),(0,1)):
        m.put(DESK,bytes(0x300))
        byte(m,DESK+0x1b3,kind)
        m.put(DESK+20,bytes([x,y]))
        n = (x+y*widths[kind])&255
        m.put(DESK+26,h16(0xffff))
        byte(m,DESK+0x2e5,255)
        if n<=6:
            byte(m,DESK+0x2d9+n,active)
        m.put(WORK+104,u32(allow))
        steps[m.r[17099]] = const(ok)
        out = m.call(17281,TOWN,DESK,allow=((DESK+26,2),(DESK+0x2e5,1),(DESK+0x1c0,2)),stubs=steps)
        special = kind in (2,3,4) and n==(4 if kind==3 else 3) and active
        gate = kind in (2,3,4) and n==(5 if kind==3 else 4)
        last = kind<5 and n==(6,4,5,6,5)[kind]
        if not gate:
            path = 204 if special else 492 if last else 444
            require(m.r[17281]+path in m.trace,"Ordinal-specific test site")
        flag_a = not gate and ok
        flag_b = gate and not allow
        expected = 1 if flag_a or flag_b else 3 if special else 0
        require(m.get(DESK+26,2)==h16(n) and (DESK+26,2) in m.writes and
                m.get(DESK+0x2e5,1)==bytes(1) and out==expected,"Rank selection")
        require(m.get(DESK+0x1c0,2)==bytes([flag_a and special,flag_b]) and
                [e[:2]for e in m.events_of(17099)]==[(TOWN,DESK)]*int(not gate) and
                [e[:2]for e in m.events_of(4414)]==[(WORK+32,154)]*int(flag_a) and
                [e[:2]for e in m.events_of(18572)]==[(TOWN,3)]*int(expected==0),
                "Rank route")


MAP = OWNER+0x400
LINK = OWNER+0x800
OUT = OWNER+0xc00
SCENE = WORK+0x2000
GROUP = WORK+0x5000
PICKS = WORK+0x5800


def tables(m):
    m.put(MAP+100,u32(SCENE)+u32(3))
    m.put(MAP+124,u32(0x100))
    m.put(MAP+136,u32(0x200))
    m.put(LINK+100,u32(SCENE))
    m.put(LINK+120,u32(0x400)+u32(5))
    for i,t in ((2478,SCENE+256),(2479,SCENE+512)):
        for room,n in product((0,1,2,3,0xffffffff),(0,3,4)):
            m.put(OUT,u32(11)+u32(12))
            if room<3:
                off = 48+room*48
                m.put(t+room*8,u32(off))
                m.put(t+off+8*n,u32(0x800+n*64)+u32(3+n))
            ok = m.call(i,MAP,room,n,OUT,stack=(OUT+4,),allow=((OUT,8),))
            if room<3:
                require(ok==1 and m.word(OUT)==t+0x800+n*64 and m.word(OUT+4)==3+n,
                        "Two-level resource accessor")
            else:
                require(ok==0 and not m.writes,"Room guard")
    for key in (0,1,2,3,4,5,0xffffffff):
        if key<5:
            m.put(SCENE+1024+8*key,u32(64+12*key))
        require(m.call(3445,LINK,key)==(SCENE+1088+12*key if key<5 else 0),"Reference table")


def resources(m):
    # Keep the two distinct resource views. All three readers run against synthetic directories.
    m.put(OWNER+20,u32(MAP)+u32(LINK))
    m.put(MAP+100,u32(SCENE)+u32(3))
    m.put(MAP+124,u32(0x100))
    m.put(MAP+136,u32(0x200))
    m.put(LINK+100,u32(SCENE))
    m.put(LINK+120,u32(1024)+u32(5))
    m.put(SCENE+1024,b"".join(u32(64+12*k)+u32(3)for k in range(5)))
    for n in range(3):
        m.put(GROUP+28*n,f32(10+n,20,30,40,50)+h16(60+n)+h16(70+n)+bytes([80+n,9,9,9]))
    m.put(WORK+0x6000,u32(WORK+0x6100))
    m.put(WORK+0x6118,u32(m.r[18572]))
    choices = ((1,),(1,1),(3,0,2),(0,5,1,2),(0,0,0))
    for weights,failure,draw,hook in product(choices,range(6),(0,1,3,5,8,16),range(2)):
        room = 3 if failure==1 else 1
        for t,addr,count in ((SCENE+256,GROUP,0 if failure==2 else 3),
                             (SCENE+512,PICKS,0 if failure==3 else len(weights))):
            m.put(t+8,u32(64))
            m.put(t+64+16,u32(addr-t)+u32(count))
        for k,weight in enumerate(weights):
            key = 5 if failure==4 else k
            m.put(PICKS+6*k,bytes([weight,key,252+k,125+k,87+k,66+k]))
        m.put(OUT,bytes(144))
        m.put(OUT+16,u32(WORK+0x6000 if hook else 0))
        m.put(OUT+64,b'Z'*12)
        byte(m,OUT+47,7)
        byte(m,OUT+87,2)
        trials = iter((draw+1,draw))
        stubs = {m.r[13772]:const(room),m.r[3637]:lambda *_:next(trials),m.r[18572]:const(0)}
        if failure==5:
            stubs[m.r[2479]] = const(0)
        fields = ((28,4),(40,4),(48,16),(64,4),(68,8),(76,11))
        r = m.call(11433,OWNER,OUT,allow=tuple((OUT+p,size)for p,size in fields),stubs=stubs)
        total = sum(weights)
        count = 0 if failure in (1,2,3,5) else 2 if total else 1
        require([e[:2]for e in m.events_of(13772)]==[(WORK,7)] and
                [e[:2]for e in m.events_of(3637)]==[(SERVICE,1)]*count,"Two draws or early rejection")
        if failure or total==0:
            require(r==0 and not m.writes and not m.events_of(18572),"Missing group, reference or total")
            continue
        h = (draw+1)%3
        k = next(n for n in range(len(weights))if draw%total<=sum(weights[:n+1]))
        require(m.get(OUT+28,4)==f32(10800) and m.word(OUT+64)==60+h
                and m.get(OUT+68,8)==u32(70+h)+u32(0) and r==1 and m.get(OUT+52,12)==f32(10+h,20,30) and m.get(OUT+76,8)==f32(40,50)
                and m.word(OUT+40)==SCENE+1088+12*k and m.get(OUT+48,4)==struct.pack("<hh",k-4,
                125+k if k<3 else -128) and m.get(OUT+84,3)==bytes([87+k,66+k,80+h]) and
                [e[0]for e in m.events_of(18572)]==[WORK+0x6000]*hook,"Gather geometry and choice")


def reset(m):
    target = WORK+128
    m.put(target,u32(WORK+512))
    m.put(WORK+576,u32(m.r[18572]))
    for first,second in product((0,target),(0,1,2,3,9,None)):
        m.put(OUT,b"Z"*148)
        m.put(OUT+16,u32(first)+u32(0 if second is None else target))
        m.put(target+4,u32(second or 0))
        m.call(11220,OUT,allow=((OUT,148),),stubs=m.stubs_for(18572))
        calls = int(bool(first))+int(second is not None and second&7 in (1,2))
        require([e[0]for e in m.events_of(18572)]==[target]*calls and
                m.get(OUT+8,16)==bytes(16) and m.get(OUT+28,4)==f32(-1) and
                m.get(OUT+44,4)==h16(65535)+h16(0) and m.get(OUT+52,12)==struct.pack("<3I",17,18,19)
                and m.get(OUT+88,8)==f32(1,20) and m.get(OUT+124,12)==struct.pack("<3I",31,32,33)
                and m.get(OUT+87,1)==bytes([255]) and m.get(OUT+4,1)==bytes(1),"Slot reset")


HEAD = OWNER+0x4a1c
FIRST = OWNER+28


def reserve(m):
    for entry,slot,prior in product((11425,11435),(0,1,126,127,128),
                                    (0,32767,32768,0xffff,0xffffffff)):
        m.put(FIRST,bytes(148*128))
        for k in range(slot):
            byte(m,FIRST+148*k+4,1)
        m.put(HEAD,u32(3)+u32(87)+u32(prior))
        want = FIRST+148*slot if slot<128 else 0
        r = m.call(entry,OWNER,allow=((want,148),(HEAD+8,4)))
        require(r==want and m.get(HEAD,8)==u32(3)+u32(87),"Detached reservation")
        if r:
            require(m.get(r+4,1)==bytes([1]) and m.get(r+44,2)==h16(prior&32767) and
                    m.word(HEAD+8)==(prior+1)&0xffffffff and m.get(r+46,1)==bytes([4 if entry==11435 else 0])
                    and m.get(r+48,4)==h16(int(entry==11435))*2,"First free slot and key")
        else:
            require(not m.writes,"Exhausted pool")
    m.put(HEAD,bytes(8))
    for n in range(4):
        p = FIRST+148*n
        prev = p-148 if n else 0
        m.call(11438,OWNER,p,allow=((HEAD,8),(p+8,8),(prev+12,4)))
        require(m.word(HEAD)==p and m.word(HEAD+4)==n+1 and m.word(p+8)==prev and m.word(p+12)==0
                and (not n or m.word(prev+12)==p),"List links")


def mask(m):
    for entry,room,flags,control in product((11436,11443),(0,1,7),(0,1,2,3,7,0x101),(0,1,2)):
        for i in range(4):
            p = FIRST+148*i
            m.put(p+46,bytes([1 if i!=2 else 2,int(i==1)]))
            byte(m,p+86,i+1)
            byte(m,p+120,7)
            byte(m,p+25,3)
            m.put(p+88,f32(4))
        want = bytearray(m.get(FIRST,592))
        m.call(entry,OWNER,room,flags,control,allow=((FIRST,592),))
        for i in range(4):
            p = FIRST+148*i
            v = flags&(i+1)
            applies = i!=2 and room==int(i==1) and (bool(v)if entry==11436 else v==flags)
            hard = applies and control!=0
            if applies:
                want[148*i+120] = control
            if hard:
                want[148*i+25] = 6
                want[148*i+88:148*i+92] = bytes(4)
            require(m.get(p+120,1)==bytes([control if applies else 7]) and
                    m.get(p+25,1)==bytes([6 if hard else 3]) and m.get(p+88,4)==f32(0 if hard else 4),
                    "Any versus all")
        require(m.get(FIRST,592)==want,"Adjacent gather fields")


def choose(m):
    for weights in ((),(0,),(1,1),(3,0,2),(0,5,1,2)):
        m.put(OUT,b"".join(u32(v)for v in (*weights,255)))
        for draw in range(18):
            want = 0
            if sum(weights):
                k = next(i for i in range(len(weights))if draw%sum(weights)<sum(weights[:i+1]))
                want = OUT+4*k
            result = m.call(11440,OWNER,OUT,stubs={m.r[3637]:const(draw)})
            require(result==want and [e[:2]for e in m.events_of(3637)]==
                    [(SERVICE,0)]*int(bool(sum(weights))),"Strict selector")
    require(m.call(11440,OWNER,0)==0,"Absent choices")


def matrices(m):
    size_control(m.control)
    m.put(SCENE,f32(*range(48)))
    m.put(OWNER+300,f32(51,52,53,54))
    m.put(MAP,f32(*range(16)))
    calls = m.stubs_for(19964,19966)
    def finish(cpu,a,b,c,d):
        require(cpu.stack()==0x3f800000 and cpu.stack(1)==cpu.stack(2)==0 and
                cpu.stack(3)!=0 and cpu.get(cpu.stack(3),1)==bytes(1),"Submit stack")
        return 117
    calls[m.r[12255]] = finish
    for lo in range(16):
        m.put(OWNER+0x420,u32(SCENE+lo))
        require(m.call(11668,OWNER)==SCENE and m.call(11667,OWNER)==SCENE+128,"Tagged pointer")
        m.put(OUT+216,b"Z"*144)
        result = m.call(12247,OUT,OWNER,13,21,stack=(0x3f800000,MAP,0x40000000),
                        allow=((OUT+108,4),(OUT+216,144)),stubs=calls)
        require(m.events_of(19964)==[(OUT+360,MAP,MAP+32,MAP+16)] and
                m.events_of(19966)[0][0]==OUT+424 and m.events_of(12255)==[(OUT,OWNER,13,21)]
                and m.get(OUT+108,4)==f32(2) and m.get(OUT+216,144)==
                f32(*range(16),*range(32,48),51,52,53,54) and result==117,
                "View, projection and extra vector")


def size_control(m):
    for x,y,flag,initial in product((32,65,2049),(20,33,2050),(0x6752,0x675a,0x6040),(0,0xffffffff)):
        m.put(OUT,bytes(140))
        m.put(OUT+24,u32(WORK))
        m.put(OUT+32,u32(0x20000300)+u32(3))
        m.put(OUT+84,u32(initial)*2)
        m.call(12387,OUT,3,flag,1,stack=(x,y,12288,0),stubs={m.r[10275]:const(WORK)},
               allow=((OUT+84,20),))
        dim = initial&~0x07ff07ff | (x&2047)<<16 | y&2047
        ctl = initial&~0x70100030 | {0x6752:0,0x675a:32,0x6040:0x20100000}[flag]
        require(m.word(OUT+84)==dim and m.word(OUT+88)==ctl and m.word(OUT+92)==2<<16,
                "Packed dimensions and adjacent control")


def survey(images):
    return measure(images,lookup,STARTS,Member,
                   (sample,capacity,follow_up,arena,ordinal,tables,resources,reset,reserve,mask,choose,matrices))
