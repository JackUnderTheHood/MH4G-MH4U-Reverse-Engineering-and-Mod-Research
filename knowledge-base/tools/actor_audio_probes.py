"""Actor request banks, companion links, release and finite fades."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16
from weapon_hud_probes import ACT,BODY,WORK,VIEW,ITEMS,TABLE,byte,word,mask

STARTS = (698,729,4362,4366,4372,4374,4448,4490,4506,4590,4654,4655,4656,4657,4659,4660,4662,4663,
          4664,4665,4666,4667,4668,20827,20878,20883,20885,20909,20912,24449,24453,24456)
MAN = ARENA+0x100000
ENGINE = ARENA+0x110000
CLOCK = ARENA+0x120000
INPUT = ARENA+0x130000
SAVED = ARENA+0x140000
PEND = MAN+0xd0
ACTIVE = MAN+0x9d0
CHANNEL = MAN+0x169c


def lookup(images):
    rows = recover(images,{4366:(0,60),4654:(0,132),4655:(0,100),4656:(0,136),4657:(0,112),
                           4659:(0,260),4662:(0,108),4663:(0,116),4665:(0,300),4666:(0,92),
                           4667:(0,40),4668:(0,64),4664:(0,140),20827:(0,200),4661:(0x38,132)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(4665,n,k) for n,k in (
            (32,4374),(48,4660),(72,4362),(128,4659),(140,4372),(204,20878),(220,20909),
            (236,20912),(252,20885),(284,20883))])
        targets(im,r,[(4362,36,20836),(4362,60,20871),(4362,68,4590),(4362,104,4506),(4362,152,4448),
                      (4372,20,4664),(4664,36,4490),(4661,60,4490),(4664,76,20812),(4448,24,21153),
                      (4506,24,21153),(4659,52,20827),(4659,112,21153),(4659,180,4448),(4659,244,20827)])
        targets(im,r,[(4366,20,4373),(4366,52,4655),(4662,40,5513),(4662,60,4361),(4662,96,4656),
                      (4663,40,4373),(4663,60,4361),(4663,100,4656),(4666,40,4361),(4666,80,4654),
                      (4667,32,4655),(4668,52,4656),(20827,44,316)])
        targets(im,r,[(i,52,24702) for i in (20878,20883,20885,20909,20912)])
        r[729],r[698] = val(4659,264),val(4659,268)
        targets(im,r,[(729,20,24456),(729,48,24453),(729,60,24449),(729,72,24456),(729,104,20974),
                      (698,8,24453),(698,20,24449),(698,32,24456),(698,64,20974)])
        r[318] = tail(im,r[20827]+200)
        r[21152] = tail(im,r[4654]+132)
        require(tail(im,r[4373]+160)==r[5513] and
                all(tail(im,r[i]+n)==r[21152] for i,n in ((4655,100),(4656,136),(4657,112))),
                "Actor table and pending ownership edges")
        r.update(manager=val(729,112),engine=val(4665,312),tick=val(4665,300),session=val(4361,40),lock=val(20827,208))
        require(r["engine"]==val(4664,140)==val(4362,172)==val(4659,260)==val(729,116)==val(698,72),"Sound service")
    return rows


class Audio(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(manager=MAN,engine=ENGINE,tick=CLOCK,session=SAVED,lock=0)
        self.clear()
        self.resources = self.stubs_for(21152,21153)

    def clear(self):
        self.put(MAN,bytes(0x2400))
        self.put(ENGINE,bytes(0x9100))
        self.put(SAVED,bytes(0x1000))
        self.put(ACT,bytes(0x1400))
        self.put(CLOCK,bytes(128))


def insert(m):
    m.clear()
    xyz = f32(5,6,-7)
    m.put(INPUT,xyz)
    for i in (4654,4655,4656,4657):
        args = {4654:(INPUT,13),4655:(13,),4656:(42,INPUT,13),4657:(13,0x123456)}[i]
        for count in range(65):
            m.put(PEND,(bytes([1])+bytes([0x11])*35)*count+bytes([0,0x18,0x18,0x18]+[0x55]*32)*(64-count))
            for bound in (False,True):
                link = BODY if bound else 0
                place = PEND+36*count
                prior = m.get(PEND,2304)
                m.call(i,MAN,0x106,link,197,stack=args,stubs=m.resources,allow=((PEND,2304),))
                if not bound or count==64:
                    require(not m.events and not m.writes,"Null link or full bank")
                    continue
                row = bytearray(prior[count*36:count*36+36])
                row[:4] = bytes([1,0,6,{4654:1,4655:0,4656:1,4657:2}[i]])
                if i in (4654,4656):
                    row[4:16] = xyz
                row[16:20] = u32(197)
                if i==4656:
                    row[20:24] = u32(42)
                row[24:28] = u32(13)
                if i==4657:
                    row[28:30] = h16(0x3456)
                row[32:36] = u32(BODY)
                require(all(place<=p<=place+36-n for p,n in m.writes) and m.get(place,36)==row and
                        [e[0] for e in m.events_of(21152)]==[BODY],"One row and one retain for this overload")


def submit(m):
    m.clear()
    xyz = f32(1,-3,7)
    m.put(INPUT,xyz)
    word(m,SAVED+0xc90,3)
    for i in range(11):
        word(m,ACT+0xdf4+4*i,BODY+12*i)
    for routine,route,mode in ((4366,0,0),(4662,8,1),(4663,7,1),(4666,3,1),(4667,0,0),(4668,12,1)):
        for area,valid in product((3,4,255),range(2)):
            m.put(PEND,bytes(48))
            link = BODY if valid else 0
            word(m,MAN+160,link)
            word(m,MAN+176,link)
            word(m,ACT+0xdf4,link)
            owner = ACT if valid else 0
            args,stack = {
                4366:((0,77,owner),()),
                4662:((77,owner,INPUT),(area,)),
                4663:((0,77,owner),(INPUT,area)),
                4666:((77,INPUT,area),()),
                4667:((77,),()),
                4668:((link,77,ACT),(INPUT,))}[routine]
            m.call(routine,MAN,*args,stack=stack,stubs=m.resources,allow=((PEND,36),))
            passed = valid and (routine in (4366,4667,4668) or area!=4)
            require(m.get(PEND,4)==(bytes((1,0,route,mode)) if passed else bytes(4))
                    and m.word(PEND+16)==(77 if passed else 0) and m.word(PEND+32)==(BODY if passed else 0),
                    "Area, owner and route inputs")
            if passed:
                require(m.get(PEND+4,12)==(xyz if mode else bytes(12)) and
                        m.word(PEND+20)==(ACT if routine in (4662,4663,4668) else 0) and
                        m.word(PEND+24)==(ACT if routine in (4662,4663) else 0),"Actor and vector payload")
            else:
                require(not m.writes and not m.events,"No partial rows on a missed gate")

    word(m,ACT+0xdf4,0)
    for i in (0,1,2,5,10,11):
        m.put(PEND,bytes(36))
        m.call(4366,MAN,i,72,ACT,stubs=m.resources,allow=((PEND,36),))
        want = BODY+12*i if 0<i<11 else 0
        require(m.word(PEND+32)==want and m.word(PEND+16)==(72 if want else 0),
                "Resolve the actual actor index, including the two historical weapon offsets")


def walk(m):
    m.clear()
    word(m,MAN+0x88,TABLE)
    word(m,MAN+0x8c,TABLE+4)
    word(m,ENGINE+0x9008,4)
    arg = WORK+40
    for i in range(4):
        p = ENGINE+24+976*i
        byte(m,p+4,i)
        word(m,p+12,10+i)
        word(m,p+16,20+i)
        word(m,p+0x290,TABLE+4*i)
        word(m,arg,p)
        for op,val in ((24449,10+i),(24453,20+i),(24456,TABLE+4*i)):
            require(m.call(op,arg)==val,"Dereference the caller handle once")
        for method in (698,729):
            m.call(method,arg,stubs=m.stubs_for(20974))
            expect = [(ENGINE,TABLE+4*i,10+i,20+i)] if method==698 or i>=2 else []
            require(m.events_of(20974)==expect,"Two exceptions for selective cleanup")
    word(m,ENGINE+0x9008,4)
    for lock,resource,id1,id2 in product((0,1,2),(0,TABLE,TABLE+4,TABLE+12),(0xffffffff,11,12),
                                        (0xffffffff,21,22)):
        byte(m,ENGINE+16,lock&1)
        m.bind(m.r["lock"],lock>>1)
        selected = []
        def visit(cpu,a,b,c,d):
            selected.append((cpu.word(a),b))
        m.call(20827,ENGINE,resource,id1,id2,stack=(m.r[698],ACT),
               stubs={**m.stubs_for(316,318),m.r[698]:visit})
        expect = [(ENGINE+24+976*i,ACT) for i in (1,2,3) if resource in (0,TABLE+4*i)
                  and id1 in (0xffffffff,10+i) and id2 in (0xffffffff,20+i)]
        require(selected==expect and [v[1] for v in m.events if v[0]!=m.r[698]]==
                ([ENGINE+4,ENGINE+4] if lock else []),"Resource and ID filters with conditional locking")
    m.bind(m.r["lock"],0)
    byte(m,ENGINE+16,0)


def release(m):
    m.clear()
    pend_empty = bytes(20)+u32(0xfffffffe)+bytes(7)+b"p"+bytes(4)
    active_empty = bytes(3)+b"a"+bytes(8)+u32(0xfffffffe)
    for i,p,size,test in ((4448,PEND,36,pend_empty),(4506,ACTIVE,16,active_empty)):
        for link in (0,VIEW):
            m.put(p,(b"a" if size==16 else b"p")*size)
            word(m,p+(4 if size==16 else 32),link)
            m.call(i,MAN,p,stubs=m.resources,allow=((p,size),))
            require(m.get(p,size)==test and [r[0] for r in m.events_of(21153)]==([VIEW] if link else []),
                    "Release by link and restore sentinels")
    for both,subset,manager in product(range(2),range(2),range(4)):
        m.clear()
        old = bytes([1,0,0,97])+u32(BODY)+u32(20)+u32(21)
        second = bytes([1,1,0,97])+u32(ACT)+u32(40)+u32(41)
        m.put(ACTIVE,old)
        m.put(ACTIVE+63*16,second)
        byte(m,MAN+0x9c,manager)
        byte(m,MAN+0xdd0,99)
        m.put(PEND+36*42,b"p"*32+u32(VIEW))
        word(m,ENGINE+0x9008,3)
        word(m,MAN+0x88,TABLE)
        word(m,MAN+0x8c,TABLE+4)
        for i in range(3):
            p = ENGINE+24+976*i
            byte(m,p+4,1)
            word(m,p+0x290,TABLE+4*i)
        m.call(4362 if both else 4659,MAN,subset,
               stubs={**m.resources,**m.stubs_for(20974,20836,20871)},allow=((MAN,0x1890),))
        require(m.get(PEND+36*42,36)==pend_empty and m.get(ACTIVE,16)==
                (old if subset and not both else active_empty) and m.get(ACTIVE+16*63,16)==active_empty,
                "Selective release skips the active link with a zero route byte")
        require([r[0] for r in m.events_of(21153)]==([ACT,VIEW] if subset and not both else [BODY,ACT,VIEW]),
                "Release in active then pending order")
        if not both:
            require(m.get(MAN+0x9c,1)==bytes([3 if manager==2 else manager]) and
                    m.get(MAN+0xdd0,1)==bytes(1) and [e[1] for e in m.events_of(20974)]==
                    [TABLE+4*i for i in ((2,) if subset else (0,1,2))],"Voice iterator and final flags")
        else:
            require(m.get(MAN+0x9c,1)==bytes([manager]) and m.get(MAN+0xdd0,1)==bytes([99]) and
                    len(m.events_of(20836))==len(m.events_of(20871))==1,"Full cleanup has different service calls")


def tracks(m):
    m.clear()
    clear = bytes(5)+b"---"+u32(0xffffffff)+bytes(4)+h16(65535)+b"--"
    for i in range(9):
        word(m,MAN+0x1674+4*i,TABLE+4*i)
    for i in (*range(11),255,0xffffffff):
        require(m.call(4490,MAN,i)==(TABLE+4*i if i<9 else 0),"Nine link table")
    for shape in range(32):
        m.put(CHANNEL,b"-"*100)
        for j in range(5):
            byte(m,CHANNEL+20*j,1 if shape>>j&1 else 2)
        require(m.call(4374,MAN)==int(bool(shape)),"Any byte equal to one")
        m.call(4590,MAN,allow=((CHANNEL,100),))
        require(m.get(CHANNEL,100)==clear*5,"Initialize all five tracks, preserve padding")
    for index,flag,slot in product(range(5),(0,1,2),(0,3,8,9)):
        here = CHANNEL+20*index
        m.put(here,b"-"*20)
        byte(m,here,flag)
        byte(m,here+4,slot)
        word(m,here+8,102)
        prior = m.get(here,20)
        m.call(4664,MAN,index,stubs=m.stubs_for(20812),allow=((here,20),))
        expected = [(ENGINE,TABLE+4*slot,102,0xffffffff)] if flag and slot<9 else []
        require(m.events_of(20812)==expected and m.get(here,20)==(clear if flag else prior),
                "A nonzero first byte triggers cleanup even without a resolved link")
    for pattern in range(32):
        m.put(CHANNEL,b"-"*100)
        for i in range(5):
            byte(m,CHANNEL+20*i,1 if pattern>>i&1 else 0)
            byte(m,CHANNEL+20*i+4,i)
        m.call(4372,MAN,stubs=m.stubs_for(20812),allow=((CHANNEL,100),))
        require([e[1] for e in m.events_of(20812)]==[TABLE+4*i for i in range(5) if pattern>>i&1],
                "Only the five active tracks in index order")
    for j in range(64):
        byte(m,ACTIVE+16*j,2)
        require(m.call(4660,MAN)==1,"Any active bank flag")
        byte(m,ACTIVE+16*j,0)
        require(m.call(4660,MAN)==0,"All bank flags clear")


def fade(m):
    m.clear()
    steps = (20878,20883,20885,20909,20912)
    bound = struct.unpack("<f",u32(0x3fff65fe))[0]
    for (i,op),log,v in product(enumerate(steps),range(2),(-128,-96,-95,-6,0,0.5,1,2,6,20)):
        p = ENGINE+0x90b4+4*i
        m.singles(v)
        m.call(op,ENGINE,log,allow=((p,4),))
        result = struct.unpack("<f",m.get(p,4))[0]
        expected = max(0,min(bound,(0 if v<=-96 else 10**(v/20)) if log else v))
        require(abs(result-expected)<0.000002,"Linear and log level limits")
    for a,b in product((0,1,4,7,14),(0,1,3,7,14)):
        m.clear()
        m.put(MAN+20,f32(0,8)+bytes([a,b]))
        m.put(CLOCK+92,f32(2))
        m.put(MAN+18,bytes([1]))
        for count in range(1,5):
            status = m.call(4665,MAN,stubs=m.stubs_for(20827,20812),
                            allow=((MAN,0x1a00),(ENGINE+0x90b4,20)))
            x = min(bound,(1-count/4)*a/7)
            y = min(bound,(1-count/4)*b/7)
            expected = (y,x,y,y,y)
            actual = struct.unpack("<5f",m.get(ENGINE+0x90b4,20))
            require(status==0 and m.get(MAN+20,4)==f32(count*2) and
                    max(abs(l-r) for l,r in zip(expected,actual))<0.000002 and
                    bool(m.events_of(20827))==(count==4),"Finite fade and crossing")
    for track,busy in product((0,1,2),(0,1,2)):
        m.clear()
        m.put(MAN+20,f32(8,8))
        byte(m,MAN+18,1)
        byte(m,CHANNEL+80,track)
        byte(m,ACTIVE+16*63,busy)
        result = m.call(4665,MAN,stubs=m.stubs_for(4362),allow=((MAN+18,1),))
        complete = track!=1 and not busy
        require(result==int(complete) and bool(m.events_of(4362))==complete
                and m.get(MAN+18,1)==bytes([int(not complete)]),"Completion requires two independent idle tests")


def survey(images):
    return measure(images,lookup,STARTS,Audio,(insert,submit,walk,release,tracks,fade))
