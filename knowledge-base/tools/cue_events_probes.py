"""Game-side sound events and their handoff to two command rings."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16
from sound_probes import MAN as ENGINE,RING,RING2,QUEUE,REQUEST,DATA
from weapon_hud_probes import BODY,VIEW,ITEMS,TABLE,byte,word,mask

STARTS = (4388,4417,4433,4443,4467,4482,4516,4626,20843,20844,20848,20850,20858,20882,20888,20900,21008,20918,20917,23387,23389)
ACT = ARENA+0x78000
MAN = ARENA+0x100000
SAVED = ARENA+0x110000
STATE = ARENA+0x130000
PHASE = ARENA+0x150000
PENDING = MAN+0xd0
ACTIVE = MAN+0x9d0


def lookup(images):
    rows = recover(images,{4388:(0,0x2d8),4433:(0,0xb0),4443:(0,0x12c),20843:(0,100)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        r.update(manager=val(4388,0x328))
        targets(im,r,[(4388,n,k) for n,k in (
            (0x1dc,4443),(0x2c4,4580),(0x2e0,21157),(0x59c,4490),(0x5fc,20974),
            (0x688,20844),(0xa54,21153),(0xa94,21157),(0xb24,20843),(0xb38,4482),(0xb50,4482),
            (0xb74,23452),(0xb90,20843),(0xc44,23452),(0xd8c,20843),(0xdd8,21007),
            (0xe20,4417),(0xe88,20900),(0xf00,20888),(0xf0c,4626),(0xf8c,4448),(0xffc,20882),
            (0x1178,20918),(0x1384,4467),(0x1394,4616),(0x13a0,4626),(0x1470,20882),(0x1790,4467),
            (0x17a0,4616),(0x17ac,4626),(0x1848,21152))])
        targets(im,r,[(4482,96,20843),(4482,0x2ac,20843),(4482,0x2bc,4359),
                      (4433,76,20843),(4433,112,20974),(4433,132,21153),
                      (4443,48,1467),(4443,272,20997),(4417,92,4516),(4417,144,4516),(4417,184,4516),
                      (4467,32,23452),(4467,68,20843),(4467,92,20843),(4467,164,24702),
                      (4467,192,24702),(4467,224,20918),(4467,312,20850),
                      (4626,156,20858),(4626,192,16005),(4626,232,20858),(4626,280,20858),(4626,432,20848),
                      (20843,24,23452),(20844,68,20859),(20848,52,20811),(20850,76,20811),
                      (20858,136,20811),(20888,52,20811),(20900,52,20811),(20974,68,20811)])
        targets(im,r,[(21007,68,20811),(20811,56,316),(20811,140,318),(20811,188,21152),
                      (20811,168,21153),(4448,24,21153),(20859,52,316),(20859,160,318)])
        targets(im,r,[(4388,0x1428,20843),(4388,0x14d8,24319),(4388,0x15d0,20858),
                      (4388,0x1668,20918),(4388,0x16a0,21008),(21008,0xa4,20811),
                      (20918,80,20917),(20917,116,24692),(20918,180,23387),(20918,192,23389),
                      (20918,220,24700),(4616,28,23452)])
        r["response"] = tail(im,r[23387]+60)
        require(tail(im,r[23389]+60)==r["response"],"Shared direction and distance interpolation")
        r.update(scene=val(4388,0x34c),session=val(4388,0x31c),clock=val(4443,304),branch=val(4443,312),
                 flag=val(4443,300))
        require(r["manager"]==val(4388,0x328)==val(4433,176)==val(4443,320)==val(4467,336)
                and r["session"]==val(4443,308)==val(4626,0x1c0),"Event service globals")
    return rows


class Cue(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(manager=ENGINE,session=SAVED,scene=STATE,clock=PHASE,branch=0,flag=0)
        self.res = self.stubs_for(316,318,21152,21153)
        self.dispatch = {**self.res,**self.stubs_for(21157,4580,4443)}
        self.clear()

    def clear(self):
        self.put(MAN,bytes(0x2000))
        self.put(SAVED,bytes(0x1000))
        self.put(STATE,bytes(0xe000))
        self.put(ENGINE,bytes(0xa000))
        self.put(QUEUE+48,u32(RING)*3+u32(RING2)*3)
        self.put(REQUEST,bytes(0x1000))
        self.put(DATA,bytes(256))
        word(self,REQUEST+104,1)
        word(self,REQUEST+108,DATA)
        mask(self,DATA,72)
        word(self,DATA+56,0xffffffff)
        byte(self,MAN+203,1)
        byte(self,MAN+18,2)
        byte(self,STATE+0xda48,0)
        byte(self,SAVED+90,1)


def rows(m):
    m.clear()
    word(m,DATA+68,0x75310eca)
    m.put(DATA+72,bytes((72,0,128,255)))
    m.put(DATA+76,struct.pack("<4h",-87,109,0,-1))
    params = [10,12,14,0,1,3,5,7,72,0,128,255,-87,109,0,-1]
    for i,k,link in product(range(18),(71,72),(0,REQUEST)):
        expected = params[i] if i<len(params) and link and k==72 else 0
        require(m.call(20843,ENGINE,link,k,i)==expected&0xffffffff,"Attribute width, miss and bounds")
    for v in (0,2,3):
        word(m,QUEUE+0x310,v)
        require(m.call(20882,ENGINE)==v,"Listener index from the audio service")


def filters(m):
    m.clear()
    for i in range(63):
        old = (i%9)-4
        p = MAN+32+20*(i%4)
        m.put(p,bytes(20))
        mask(m,p,1)
        mask(m,p+2,old)
        v = (i//9)-3+0.5
        m.singles(v)
        m.call(4516,MAN,i%4,REQUEST,333,stack=(VIEW,),allow=((p,20),))
        require(m.get(p+2,2)==h16((old if old>v else int(v))&65535)
                and m.word(p+16)==(0 if old>v else REQUEST),"Signed selection and truncation")
    for helper in range(10):
        m.put(MAN+32,bytes(100))
        m.singles(15)
        m.call(4417,MAN,helper,REQUEST,39,stack=(ACT,),allow=((MAN+32,100),))
        active = [i for i in range(5) if m.get(MAN+32+20*i,1)[0]]
        require(active=={1:[1],2:[3],3:[2],4:[4],5:[1,3],6:[1,2]}.get(helper,[]),
                "Dispatch to one or two comparison records")
    for key,source in product((0,1,2,3,5),range(2)):
        m.put(PENDING,bytes(36))
        byte(m,PENDING+2,7)
        word(m,PENDING+16,72)
        word(m,PENDING+24,ACT)
        word(m,PENDING+32,REQUEST)
        mask(m,DATA+82,key)
        actual = m.call(4482,MAN,PENDING,stubs={m.r[4359]:const(source)})
        expect = 0 if (source and key==2 or not source and key==3) else 1072 if source and key==1 else 72
        require(actual==expect,"Actor-dependent alternate ID and suppressed branch")

def pending(m,i=0,key=72,token=555,mode=0,actor=0):
    p = PENDING+36*i
    byte(m,p,1)
    byte(m,p+2,mode)
    word(m,p+16,key)
    word(m,p+20,token)
    word(m,p+24,actor)
    word(m,p+32,REQUEST)


def play(m):
    m.call(4388,MAN,stubs=m.dispatch,allow=((MAN,0x2000),(ENGINE,0x9300)))


def acceptance(m):
    for value in (1,19):
        m.clear()
        byte(m,MAN+203,0)
        m.put(PENDING,bytes([value])*2304)
        m.put(ACTIVE,bytes([value])*1024)
        byte(m,MAN+204,99)
        play(m)
        require(not m.events and m.get(MAN+203,2)==bytes([1,0]) and
                m.get(PENDING,2304)==(bytes(20)+u32(0xfffffffe)+bytes(7)+bytes([value])+bytes(4))*64 and
                m.get(ACTIVE,1024)==(bytes(3)+bytes([value])+bytes(8)+u32(0xfffffffe))*64,
                "Initialization is separate from release")
    for attr,token,index in product(range(3),(555,0xfffffffe),(0,9,255)):
        m.clear()
        pending(m,token=token)
        byte(m,MAN+204,index)
        word(m,DATA+68,attr<<16)
        play(m)
        auto = attr==2 or (not attr and token==0xfffffffe)
        want = index if auto else 0xffffffff if attr==1 else token
        require(m.word(ACTIVE+12)==m.word(RING+8)==want and
                m.get(MAN+204,1)[0]==(index+auto)&255,"Explicit, all-ones and wrapping cue tokens")
    for bits,stop,held in product((None,*range(16)),range(2),range(2)):
        m.clear()
        pending(m,actor=ACT if bits is not None else 0)
        word(m,ACT+4,bits or 0)
        byte(m,PENDING+1,held)
        byte(m,MAN+18,2-stop)
        play(m)
        ok = bits is None or bits&7 in (1,2)
        consume = not (ok and held)
        accept = ok and consume and not stop
        require(m.word(QUEUE+52)==RING+64*accept and m.word(ACTIVE+4)==REQUEST*accept
                and m.word(PENDING+32)==(0 if consume else REQUEST)
                and len(m.events_of(21152))==2*accept and len(m.events_of(21153))==consume,
                "Owner state before hold, then event suppression")
    for full,token in product(range(2),(None,555,556)):
        m.clear()
        pending(m)
        if token:
            pending(m,1,token=token)
        if full:
            word(m,QUEUE+48,RING+64)
        play(m)
        emitted = 0 if full else 1+bool(token)
        unique = 1+int(token==556)
        require(m.word(QUEUE+52)==RING+64*emitted and m.word(QUEUE+56)==RING
                and len(m.events_of(21152))==unique+emitted and len(m.events_of(21153))==1+bool(token),
                "Reservation, publication, retention and release")
        for j in range(2):
            k = 555 if not j else token
            stamp = u32(REQUEST)+u32(72)+u32(k or 0)
            require(m.get(RING+64*j,16)==(stamp+u32(1) if j<emitted else bytes(16))
                    and m.get(ACTIVE+16*j,16)==(u32(1)+stamp if j<unique else bytes(16)),
                    "Active deduplication can outlive a failed sound reservation")


def submit(m):
    for (entry,param),payload,flag,full in product(((20848,10),(20850,16),(20888,25),(20900,33),(20844,0)),
                                                  (7,0x61433715),(0,1,354),range(2)):
        m.clear()
        target,base,n = (RING,QUEUE+48,64) if param else (RING2,QUEUE+60,56)
        if full:
            word(m,base,target+n)
        m.call(entry,ENGINE,REQUEST,72,555,stack=(payload,flag),stubs=m.res,allow=((ENGINE,0x9300),))
        require(m.word(base+4)==target+n*(1-full) and m.word(base+8)==target
                and len(m.events_of(21152))==1-full,"Reserve one row or refuse")
        if full:
            require(not any(m.get(target,56)),"Refusal kept row unchanged")
            continue
        require(m.word(target+16)==param and m.word(target+52)==REQUEST
                and m.word(target+12)==(6 if param else 1),"Primary parameter or secondary event")
        if param:
            require(m.word(target+20)==payload and m.get(target+48,1)[0]==flag&255,"First value and low byte")
            if param!=16:
                require(m.word(target+24)==flag,"Extra stack word copied by the short wrappers")
        else:
            require(m.word(target+40)==payload and m.word(target+44)==flag,"Two values in secondary event")
    for gain,convert in product((-100,-96,-95,-20,0,1,3),range(2)):
        m.clear()
        m.singles(gain)
        m.call(20858,ENGINE,REQUEST,72,555,stack=(73,convert),stubs=m.res,allow=((ENGINE,0x9300),))
        wanted = gain if not convert else 0 if gain<=-96 else 10**(gain/20)
        require(m.word(RING+16)==2 and abs(struct.unpack('<f',m.get(RING+20,4))[0]-wanted)<0.000001
                and m.get(RING+48,1)==bytes([73]),"Gain threshold, conversion mode and tag")

def stop(m):
    for attr,token,match in product(range(2),(555,556),range(2)):
        m.clear()
        byte(m,DATA+73,attr)
        for j in (0,63):
            p = ACTIVE+16*j
            byte(m,p,1)
            word(m,p+4,REQUEST)
            word(m,p+8,72)
            word(m,p+12,555)
        if not match:
            byte(m,ACTIVE,0)
        m.call(4433,MAN,token,stubs=m.res,allow=((MAN,0x2000),(ENGINE,0x9300)))
        cleared = token==555 and not attr
        require(m.word(QUEUE+52)==RING+64*(1+match)*cleared and len(m.events_of(21153))==(1+match)*cleared
                and m.word(ACTIVE+16*63+4)==(0 if cleared else REQUEST)
                and m.word(ACTIVE+4)==(0 if cleared and match else REQUEST),"Conditional stop by token")
        if cleared:
            require(m.word(RING+12)==3 and m.word(RING+8)==555,"Primary stop command")
    for state,skip,tick,value in product((1,2),(0,1),(0,1),(64,65)):
        m.clear()
        byte(m,MAN+18,state)
        byte(m,PHASE+28,value)
        m.globals(flag=skip,branch=0)
        got = m.call(4443,MAN,stubs={m.r[1467]:const(tick)})
        require(got==int(state!=1 and not skip and (not tick or value>=65)),"Clock and suppression switch")
    for level,route in product((0,1,4,5),(11,12,13)):
        m.clear()
        m.globals(flag=0,branch=STATE)
        byte(m,STATE+0x9788,33)
        byte(m,STATE+0x9250,level)
        got = m.call(4443,MAN,stubs=m.stubs_for(1467))
        require(got==int(level not in (4,5)),"Second suppression branch")
        byte(m,STATE+0x9788,40)
        byte(m,STATE+0x9338,1)
        byte(m,ACTIVE,1)
        byte(m,ACTIVE+1,route)
        word(m,ACTIVE+4,REQUEST)
        word(m,ACTIVE+8,72)
        word(m,ACTIVE+12,555)
        args = []
        def observe(cpu,a,b,c,d):
            args.append((a,b,c,d,m.stack(),m.stack(1)))
            return 0
        got = m.call(4443,MAN,stubs={m.r[1467]:zero,m.r[20997]:observe})
        require(not got and args==([(ENGINE,REQUEST,72,555,500,0)] if route==12 else []),
                "Conditional request with duration argument 500")
    m.globals(flag=0,branch=0)

def priority(m):
    def distance(cpu,a,b,c,d):
        require((a,b,c,d)==(ENGINE,0,VIEW,ACT) and m.stack()==0x3f800000,"Listener projection input")
        m.singles(0.5)
        return 0
    for start,gain,x,y in product((0,22,255),(-100,-96,-20,0,6,10,11),(0,7,200),(0,3,128)):
        m.clear()
        byte(m,DATA+20,start)
        m.put(DATA+36,f32(0))
        byte(m,DATA+74,x)
        byte(m,DATA+75,y)
        m.singles(gain)
        got = m.call(4467,MAN,REQUEST,72,555,stack=(ACT,VIEW,0x3f800000),stubs={**m.res,m.r[20918]:distance},
                     allow=((ENGINE,0x9300),))
        scale = 0 if gain<=-96 else 1 if gain>=10 else 10**(gain/20)
        want = max(0,min(255,start+int(x*0.5*scale-y)))
        require(got==want and m.word(QUEUE+52)==RING+64*bool(x or y),"Priority calculation")
        if x or y:
            require(m.word(RING+16)==16 and m.word(RING+20)==want,"Clamped priority sent")

def variation(m):
    for who,state,k,mode,size in product((0,28,124),(13,14,21,22),(72,200,299,700,799,800),
                                         (0,8,11),(0.25,0.5,0.75,1,1.25,2,3)):
        m.clear()
        linked = mode==11 and state!=13
        pending(m,key=k,actor=ACT,mode=mode)
        byte(m,ACT+0x138,int(linked))
        word(m,ACT+0x134,ITEMS)
        for obj in (ACT,ITEMS):
            word(m,obj+0xe28,BODY)
        byte(m,BODY+0x1c0,who)
        word(m,SAVED+0xc8c,state)
        m.call(4626,MAN,PENDING,stubs={**m.res,m.r[16005]:lambda *args:m.singles(size) or 0},
               allow=((ENGINE,0x9300),))
        changes = []
        eligible = (mode==8 or linked) and who<124
        if eligible and state in (14,21) and who==28:
            changes.append((2,-1))
        adjust = eligible and k//100 not in (2,7)
        if adjust:
            if size<=0.5 or size>=2:
                changes.append((2,-1.5 if size<=0.5 else 1.5))
            if size!=1 and who:
                delta = min(1,(1-size)*2) if size<1 else -min(1,size-1)
                changes.append((10,int(300*delta)))
        require(len(m.events_of(16005))==int(adjust) and m.word(QUEUE+52)==RING+64*len(changes),
                "Actor reference, scene, species and ID gates")
        for j,(param,value) in enumerate(changes):
            rec = RING+64*j
            require(m.word(rec+4)==k and m.word(rec+8)==555 and m.word(rec+16)==param,
                    "Parameter order and target")
            if param==2:
                require(abs(struct.unpack('<f',m.get(rec+20,4))[0]-10**(value/20))<0.000001,"Gain change")
            else:
                require(m.word(rec+20)==value&0xffffffff,"Signed adjustment, class 28")

def located(m,dist,alt=0,option=0,feed=None):
    m.clear()
    m.put(ACT,bytes(0x280))
    word(m,ACT+4,1)
    word(m,ACT+0xe30,BODY)
    byte(m,BODY+0x33,0)
    word(m,ACT,VIEW)
    word(m,VIEW+0x54,m.r[1467])
    word(m,ACT+0x228,TABLE)
    byte(m,TABLE,255)
    mask(m,DATA,425)
    mask(m,DATA+28,65535)
    m.put(ACT+0xe0,f32(dist,0,0))
    m.put(ITEMS+48,f32(5,4,3))
    if feed:
        feed(m)
    else:
        pending(m,key=425,token=ACT,mode=7,actor=ACT)
        byte(m,PENDING+3,2)
        mask(m,PENDING+28,option)
    m.call(4388,MAN,stubs={**m.dispatch,m.r[4359]:const(alt),m.r[1467]:const(ITEMS)},allow=((MAN,0x2000),(ENGINE,0x9300)))

    close = abs(dist)<12000
    require(m.word(QUEUE+52)==RING+128*close and m.word(QUEUE+56)==RING
            and len(m.events_of(21153))==1 and m.word(ACTIVE+4)==(REQUEST if close else 0),
            "Actor position gate and reservation")
    if close:
        require(m.word(RING+12)==6 and m.word(RING+16)==2 and m.get(RING+20,4)==f32(1)
                and m.get(RING+64,32)==u32(REQUEST)+u32(425)+u32(ACT)+u32(1)+u32(2)+f32(5,4,3)
                and m.word(RING+96)==ACT and m.word(RING+100)==option
                and m.get(ACTIVE,16)==u32(0x701)+u32(REQUEST)+u32(425)+u32(ACT),
                "Relative gain then attachment command and one active row")


def position(m):
    for d,selector in product((-12000,-11999,0,11999,12000,12001),range(2)):
        located(m,d,selector)
    for link,which in product((0,ACT),(0,3,12)):
        m.clear()
        word(m,ACT,VIEW)
        word(m,VIEW+0x54,m.r[1467])
        m.put(ITEMS+48,f32(2,4,-3))
        m.call(21008,ENGINE,REQUEST,72,555,stack=(link,which,12,15),allow=((ENGINE,0x9300),),
               stubs={**m.res,m.r[1467]:const(ITEMS)})
        require(m.word(RING+12)==1 and m.word(RING+16)==2 and
                m.get(RING+20,12)==(f32(2,4,-3) if link else bytes(12))
                and m.get(RING+32,16)==u32(link)+u32(which)+u32(12)+u32(15),
                "Position provider, option and two extra arguments")
        require([(a,b) for a,b,c,d in m.events_of(1467)]==([(ACT,which)] if link else []),
                "Owner virtual method at +0x54")

def listener(m):
    m.clear()
    matrix = f32(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
    m.put(TABLE,matrix)
    for y,(x,z,angle) in product((-50,0,19),((0,0,1024),(0,1,3072),(0,-1,1024),(1,0,2048),(-1,0,0),
                                          (1,1,2560),(1,-1,1536),(-1,-1,512),(-1,1,3584))):
        m.put(ACT,f32(x,y,z))
        require(m.call(20917,ENGINE,TABLE,ACT)==angle,"Direction code under the identity view")
    for listener,log,handle in product((0,1,2,3,4,255),range(2),(0,0xffffffff)):
        m.call(20918,ENGINE,0,handle,ACT,stack=(listener,log))
        require(m.bits()==f32(int(listener<4 and not log)) and (m.r[20917] in m.trace)==(listener<4),
                "Listener bounds and unity without a response table")

    def sample(d,high,off):
        if d>=8:
            return off+6+high
        if d<=4:
            return off+high+d*(0.5 if high else 1)
        return off+4-high+(d-4)*(1 if high else 0.5)
    m.put(VIEW,bytes(192))
    word(m,VIEW+100,1)
    word(m,VIEW+108,ITEMS)
    word(m,VIEW+116,TABLE)
    word(m,VIEW+120,1)
    m.put(ITEMS,bytes(8))
    for j in range(2):
        word(m,TABLE+4*j,BODY+64*j)
        off = j*10
        m.put(BODY+64*j,u32(1)+u32(1)+f32(8,off,off+1,off+6,off+7,0.5,off+4,0.5,off+3))
    mask(m,ITEMS+2,0)
    mask(m,ITEMS+4,1)
    for (entry,off),angle,d in product(((23387,10),(23389,0)),(0,1024,2047,2048,4095),range(11)):
        m.singles(d)
        m.call(entry,VIEW,0,angle)
        require(m.bits()==f32(sample(d,int(angle>=2048),off)) and m.r["response"] in m.trace,
                "Two curve selectors, split at direction 2048")

    for (entry,sel),loaded,idx,code in product(((23387,4),(23389,2)),range(2),(0,1),(0xffff,0,1)):
        word(m,VIEW+120,loaded)
        mask(m,ITEMS+sel,code)
        m.singles(3)
        m.call(entry,VIEW,idx,2047)
        expect = code*10+3 if loaded and not idx and code!=65535 else 1
        require(m.bits()==f32(expect),"Missing buffer, count bound and disabled selector")
    word(m,VIEW+120,1)
    mask(m,ITEMS+2,0)
    mask(m,ITEMS+4,1)
    word(m,ENGINE+0x99e4,VIEW)
    m.put(QUEUE+0x120,matrix)
    for mode,x in product((0,1,2),(-5,-4,-1,0,1,4,5)):
        m.put(ACT,f32(x,0,0))
        m.call(20918,ENGINE,mode,0,ACT,stack=(0,0))
        wanted = 0 if mode==2 else sample(abs(x),int(x>0),10*mode)
        require(m.bits()==f32(wanted),"Listener distance and direction reach the curve")

def from_actor(m):
    def send(guest):
        word(guest,ACT+0xdf4,REQUEST)
        guest.call(19598,ACT,0,stubs=guest.stubs_for(21443,21152),allow=((PENDING,36),))
        require(guest.get(PENDING,36)==bytes([1,0,7,2])+bytes(12)+u32(425)+u32(ACT)*2+u32(0)+u32(REQUEST),
                "Actor queue hands off a mode-two row without editing it")
    for d in (11999,12000):
        located(m,d,feed=send)


def survey(images):
    import wystone_init_probes
    table = measure(images,lookup,STARTS,Cue,(rows,filters,acceptance,submit,stop,priority,variation,position,listener))
    stones = wystone_init_probes.lookup(images)
    for reg,r in lookup(images).items():
        common = set(stones[reg])&set(r)
        require(all(stones[reg][i]==r[i] for i in common),"Check shared cue edges before linking probes")
        m = Cue(images[reg],reg,{**r,**stones[reg]})
        m.globals(sound=MAN,effects=PHASE)
        for n in (0xb0,0xb4):
            at = load_word(images[reg],m.r[21504]+n)
            if at>=m.after:
                m.data(at,12)
        require(ACT!=REQUEST and m.r["session"]==load_word(images[reg],m.r[4361]+40),"Handoff bases")
        from_actor(m)
        require(m.summary=={19598:2,4388:2},"Additional handoff tests stay separate from entry totals")
    return table
