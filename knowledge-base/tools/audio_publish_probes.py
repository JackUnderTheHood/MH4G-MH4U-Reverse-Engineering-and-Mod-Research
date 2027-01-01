"""Audio command publication and pause controls with fixed guest time and synthetic voices."""
import struct
from itertools import product
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32
from sound_probes import MAN,RING,RING2,QUEUE,REQUEST,BANK,DATA,ARG,lookup as original
from weapon_hud_probes import byte,word

STARTS = (20810,20812,20831,20832,20859,20866,20873,20946,20955,20956,20958,20961,20962,
          20974,20999,21011,21016)
TICK = ARENA+0x110000
CONTROL = ARENA+0x120000
VOICE = MAN+24
SECOND = MAN+0x5b98
VT = ARENA+0x130000


def lookup(images):
    base = original(images)
    rows = recover(images,{20810:(0,0x74),4664:(0,0x8c),20831:(0,0x4c),20873:(0,0x1e8),
                           20945:(0,0x3dc),20946:(0,0x3b8),729:(0,0x70),21016:(0,0x264)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        r.update(base[reg])
        targets(im,r,[(4664,76,20812),(729,104,20974),(20810,48,316),(20810,128,318),(20810,140,20975),(20810,160,21153),
                      (20810,180,21152),(20812,68,20859),(20974,68,20811),(20859,52,316),
                      (20859,160,318),(20859,220,21153),(20859,236,21152),(20831,32,9903),
                      (20831,44,20873),(20831,56,9920),(20873,24,316),(20873,124,318),
                      (20873,140,6829),(20873,244,419),(20873,260,20835),(20873,332,20962),
                      (20873,392,20961),(20873,404,20987),(20873,536,20817),(20873,584,20961),
                      (20873,616,20824),(20873,640,20889),(20873,656,318)])
        targets(im,r,[(20946,n,k) for n,k in (
            (56,316),(120,20999),(148,21011),(192,20832),(204,20866),(232,316),(248,318),
            (284,316),(300,318),(316,316),(448,318),(464,316),(612,318),(744,20958),(904,20958),
            (980,20853),(1024,20914))])
        targets(im,r,[(20945,36,20832),(20945,44,20866),(20945,140,20959),(20945,272,20820),
                      (20945,1444,19985),(21016,24,20011),(21016,36,20011),(21016,44,20832),
                      (21016,52,20866),(21016,88,20978),(21016,120,21153),(21016,208,386),
                      (21016,244,5102),(21016,320,21153),(21016,344,173),(21016,416,21153),
                      (21016,444,21153),(21016,524,9968),(21016,536,6985),(21016,548,6999),
                      (21016,592,21153),(21016,616,59),(21016,632,21153),(21016,656,59),
                      (21016,672,20013),(21016,708,20013),(21016,732,59),(21016,792,59),(21016,812,59)])
        for i in (20832,20866):
            targets(im,r,[(i,20,316),(i,36,316),(i,132,21153)])
        targets(im,r,[(20832,152,21153),(20999,64,20961),(20999,168,20961),(21011,144,20962),
                      (21011,312,20962),(20961,92,9992),(20961,212,419),(20962,28,20956),
                      (20962,68,9930),(20962,96,20955),(20962,144,9992),(20962,264,419),
                      (20955,240,20890),(20956,284,9971),(20835,140,20839),(20835,164,20841)])
        require(tail(im,r[20956]+88)==r[9971] and all(tail(im,r[i]+n)==r[318] for i,n in (
                (20810,116),(20859,148),(20832,228),(20866,220),(20946,1060),(20999,260),(21011,352))),
                "Queue and voice continuations")
        r.update(tick=val(20946,0x3b8),axis=val(20958,420),owner=val(20831,76))
        r.update(wave=val(20945,0x5c4),heap=val(21016,0x34c)+84,random=val(20945,0x5cc))
        r[166] = tail(im,r[21016]+0x338)
        require(r["owner"]==val(20958,424),"Voice listener and worker manager")
    return rows


class Publish(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(owner=MAN,tick=TICK,heap=CONTROL)
        for p,n in ((r["axis"],272),(r["wave"],16384),(r["random"],32)):
            if p>=self.after:
                self.data(p,n)
        self.service = self.stubs_for(316,318,21152,21153)
        self.commit = {**self.service,**self.stubs_for(20853,20914)}
        self.clear()
        self.uclock = {r[20873]+156,r[20961]+120,r[20962]+172}
        self.interrupts = []
        self.uc.hook_add(self.lib.UC_HOOK_INTR,self.ticks)

    def ticks(self,uc,code,user):
        pc = self.trace[-1]
        require(pc in self.uclock and code==2 and self.word(pc)==(0xef<<24)|40,"Only the guest tick query")
        self.interrupts.append(pc)
        uc.reg_write(self.regs[0],123456)
        uc.reg_write(self.regs[1],0)

    def clear(self):
        self.put(MAN,bytes(0xb000))
        self.put(TICK,bytes(0x100))
        self.put(TICK+44,f32(50))
        self.put(TICK+92,f32(1.25))
        self.bases()

    def bases(self,k=0,l=0):
        self.put(QUEUE+48,u32(RING+64*k)*3+u32(RING2+56*l)*3)



def reservations(m):
    m.clear()
    m.put(ARG,bytes(range(20)))
    for type2 in (False,True):
        cap,stride,start,cursor,gate = (32,56,RING2,QUEUE+60,MAN+0x8fe4) if type2 else (64,64,RING,QUEUE+48,MAN+0x8fd8)
        methods = (20812,20859) if type2 else (20810,20974)
        for pos,full,op in product(range(cap),range(2),methods):
            p = start+stride*pos
            nxt = start+stride*((pos+1)%cap)
            head = nxt if full else p
            m.put(cursor,u32(head)+u32(p)+u32(head))
            m.put(p,bytes(stride))
            word(m,p+52,REQUEST)
            if not type2:
                word(m,p+56,DATA)
            args = {20810:(72,ARG,42),20974:(0x12a,),20812:(0x12a,),20859:(ARG,203,0x104,42,6,7)}[op]
            m.call(op,MAN,BANK,25,99,stack=args,stubs=m.service,allow=() if full else ((cursor+4,4),(p,stride)))
            require(m.get(cursor,12)==u32(head)+u32(p if full else nxt)+u32(head),"Read, reservation and publish")
            expect = [(m.r[316],gate),(m.r[318],gate)]
            if not full:
                expect.append((m.r[21153],REQUEST))
                if not type2:
                    expect.append((m.r[21153],DATA))
                expect.append((m.r[21152],BANK))
                if op==20810:
                    require(m.get(p,20)==b"".join(map(u32,(99,25,72,2,42))) and
                            m.get(p+20,20)==bytes(range(20)) and m.get(p+52,8)==u32(0)+u32(BANK),
                            "Kind two holds the secondary reference")
                else:
                    require(m.get(p,12)==u32(BANK)+u32(25)+u32(99) and m.word(p+52)==BANK,
                            "Ordinary command and single link")
                    if op==20859:
                        require(m.get(p+12,8)==u32(4)+u32(42) and m.get(p+20,20)==bytes(range(20))
                                and m.get(p+40,12)==u32(6)+u32(7)+u32(203),"Long form parameters")
                    else:
                        require(m.get(p+12,8)==u32(3)+bytes(4) and m.get(p+20,32)==
                                bytes(28)+u32(42),"Kind three parameters")
            require([v[:2] for v in m.events]==expect,"Lock, release and retain sequence")


def wait_group(m,count):
    word(m,CONTROL+20,0)
    def stop(cpu,a,b,c,d):
        if len(cpu.events_of(9920))>=count:
            byte(m,CONTROL+20,1)
    return {m.r[9903]:zero,m.r[9920]:stop,m.r[20889]:zero,m.r[6829]:const(1),m.r[419]:const(7)}


def publish(m):
    m.clear()
    for p,q in product(range(64),(0,31)):
        m.bases(p,q)
        first,second = RING+64*p,RING2+56*q
        a,b = RING+64*((p+1)%64),RING2+56*((q+1)%32)
        m.call(20974,MAN,REQUEST,81,91,stack=(0,),stubs=m.service,allow=((first,64),(QUEUE+52,4)))
        m.call(20812,MAN,BANK,82,92,stack=(0,),stubs=m.service,allow=((second,56),(QUEUE+64,4)))
        pending = struct.pack("<6I",first,a,first,second,b,second)
        require(m.get(QUEUE+48,24)==pending,"Both producers wait for publication")
        m.call(20873,MAN,stubs={**m.service,**wait_group(m,1)},allow=((QUEUE+824,8),(QUEUE+48,4),(QUEUE+60,4)))
        require(m.get(QUEUE+48,24)==pending and not m.events_of(21153),"Pre-publication pass")
        m.call(20946,MAN,stubs=m.commit,allow=((QUEUE+56,4),(QUEUE+68,4),(QUEUE+816,8)))
        require(m.get(QUEUE+48,24)==struct.pack("<6I",first,a,a,second,b,b)
                and [e[0]-MAN for e in m.events_of(316)]==[0x93d8,0x8ff0,0x8ffc,0x8fd8,0x8fe4]
                and [e[0]-MAN for e in m.events_of(318)]==[0x8ff0,0x8ffc,0x8fd8,0x8fe4,0x93d8],
                "Publication and validation locks")
        require(m.get(QUEUE+816,4)==f32(25),"Tick scale")
        m.call(20873,MAN,stubs={**m.service,**wait_group(m,1)},
               allow=((QUEUE+824,8),(first,64),(second,56),(QUEUE+48,4),(QUEUE+60,4)))
        require(m.get(QUEUE+48,24)==u32(a)*3+u32(b)*3 and
                m.word(QUEUE+824)==m.word(QUEUE+820) and m.word(QUEUE+828)==7 and
                [e[0] for e in m.events_of(21153)]==[REQUEST,BANK],"Matched release and advancement")
        require(m.r[20841] in m.trace and m.get(first,64)==bytes(64) and m.get(second,56)==bytes(56),
                "Both empty-voice paths complete")
    for result,n in product(range(2),range(4)):
        m.clear()
        stubs = {**m.service,**wait_group(m,n),m.r[6829]:const(result)}
        if not n:
            byte(m,CONTROL+20,1)
        m.interrupts.clear()
        m.call(20831,CONTROL,stubs=stubs,allow=((QUEUE+824,8),(QUEUE+48,4),(QUEUE+60,4)))
        require([len(m.events_of(i)) for i in (9903,9920)]==[n,n] and
                len(m.events_of(20889))==len(m.interrupts)==result*n and m.get(CONTROL+20,1)==bytes([1]),
                "Worker stop byte and conditional service passes")


def purge(m):
    for op,start,cap,stride,cursor in ((20832,RING,64,64,QUEUE+48),(20866,RING2,32,56,QUEUE+60)):
        for count in range(cap):
            m.clear()
            last = start+stride*(cap-1)
            nxt = start+stride*((cap-1+count)%cap)
            m.put(cursor,u32(last)+u32(nxt)+u32(start))
            expected = []
            for i in range(count):
                p = start+stride*((cap-1+i)%cap)
                word(m,p+52,REQUEST+i)
                expected.append(REQUEST+i)
                if cap==64:
                    word(m,p+56,BANK+i)
                    expected.append(BANK+i)
                m.put(p+40,b"survives")
            m.call(op,MAN,stubs=m.service,allow=((cursor,12),(start,cap*stride)))
            require(m.get(cursor,12)==u32(nxt)*3 and [e[0] for e in m.events_of(21153)]==expected,
                    "Release up to the reservation, including unpublished commands")
            for i in range(count):
                p = start+stride*((cap-1+i)%cap)
                require(m.get(p,stride)==bytes(40)+b"survives"+bytes(stride-48),"Cleared references and spare payload")
    for flag,session,force in product((0,1,2),range(2),range(2)):
        m.clear()
        byte(m,QUEUE+836,flag)
        byte(m,TICK+87,session)
        word(m,TICK+80,force)
        word(m,QUEUE+52,RING+64)
        word(m,QUEUE+64,RING2+56)
        word(m,RING+52,REQUEST)
        word(m,RING2+52,BANK)
        m.call(20946,MAN,stubs=m.commit,allow=((QUEUE+816,22),(QUEUE+48,24),(RING,64),(RING2,56)))
        other = int(bool(session and not force))
        purge_now = flag==1 or other==1
        require(m.get(QUEUE+837,1)==bytes([other]) and (m.r[20999] in m.trace)==bool(other)
                and (m.r[20832] in m.trace)==purge_now and (m.r[20866] in m.trace)==purge_now,
                "Independent suspension inputs")
        require([e[0] for e in m.events_of(21153)]==([REQUEST,BANK] if purge_now else [])
                and m.word(QUEUE+56)==RING+(64 if purge_now or not flag else 0)
                and m.word(QUEUE+68)==RING2+(56 if purge_now or not flag else 0),
                "A noncanonical two can block publication without flushing")
        word(m,TICK+80,1)
        m.call(20946,MAN,stubs=m.commit,allow=((QUEUE+816,22),(QUEUE+48,24),(RING,64),(RING2,56)))
        require((m.r[21011] in m.trace)==bool(other) and not m.get(QUEUE+837,1)[0],
                "Exit only a previously entered secondary suspension")
    for ring,kind,typ,state in product((RING,RING2),(1,2),(1,2),range(8)):
        m.clear()
        cursor = QUEUE+48 if ring==RING else QUEUE+60
        word(m,cursor+4,ring+(64 if ring==RING else 56))
        byte(m,ring+12,kind)
        word(m,ring+16,typ)
        word(m,ring+32,REQUEST)
        word(m,REQUEST+4,8+state)
        m.call(20946,MAN,stubs=m.commit,allow=((QUEUE+56,4),(QUEUE+68,4),(QUEUE+816,8),(ring+32,4)))
        remove = kind==1 and typ==2 and state not in (1,2)
        require(m.word(ring+32)==(0 if remove else REQUEST),"Only one parameter class is filtered")


def gains(m):
    for n,group,style in product(range(3),range(2),range(3)):
        m.clear()
        word(m,VOICE+0x20c,n)
        word(m,VOICE+0x88,group)
        word(m,VOICE+0x120,style<<3)
        m.put(VOICE+0xac,f32(0.5))
        m.put(VOICE+0xb8,f32(3))
        m.put(VOICE+0x12c,f32(2,4,6,8))
        word(m,VOICE+0x204,REQUEST)
        word(m,VOICE+0x208,BANK)
        m.call(20956,VOICE,stubs=m.stubs_for(9971),allow=((VOICE+0x13c,96),))
        require([e[:2] for e in m.events_of(9971)]==[(p,VOICE+0x13c+48*i) for i,p in enumerate((REQUEST,BANK)[:n])],
                "Apply only counted and present output handles")
        require(m.get(VOICE+0x13c,16)==(f32(1,2,3,4) if group else f32(0.5,0,0,0)),
                "One gain or four scaled channels")
        if not group:
            require(m.get(VOICE+0x170,4)==f32(0.5),"Separate second gain")
        require(m.get(VOICE+0x14c,4)==f32(3 if not style else 0)
                and m.get(VOICE+0x15c,4)==f32(3 if style==1 else 0),"Option target")
    for n in range(3):
        m.clear()
        word(m,VOICE+0x20c,4+n)
        m.put(VOICE+0xac,f32(0.25))
        word(m,VOICE+0x204,REQUEST)
        word(m,VOICE+0x208,BANK)
        m.call(20956,VOICE,stubs=m.stubs_for(9971),allow=((VOICE+0x13c,96),))
        require([e[0] for e in m.events_of(9971)]==[REQUEST] and m.get(VOICE+0x13c,8)==f32(0.25,0.25),
                "Dedicated first handle path")
    for n,enable,opt in product(range(3),range(2),range(8)):
        m.clear()
        word(m,VOICE+0x20c,n)
        word(m,VOICE+0xfc,(enable<<4)|(opt<<5))
        m.put(VOICE+0x104,f32(0.5,0.25,7.75))
        word(m,VOICE+0x204,REQUEST)
        word(m,VOICE+0x208,BANK)
        for i in range(2):
            p = VOICE+0x19c+48*i
            byte(m,p+4,1-enable)
            word(m,p+44,DATA)
        for j in range(2):
            m.call(20955,VOICE,stubs=m.stubs_for(20890),allow=((VOICE+0x19c,96),))
            expected = [(VOICE+0x19c+48*i,VOICE+0x1a0+48*i) for i in range(n)] if not j else []
            require([e[:2] for e in m.events_of(20890)]==expected,"No parameter reapplication after clean state")
            for i in range(n):
                p = VOICE+0x19c+48*i
                require(m.get(p,1)==bytes(1) and m.get(p+4,1)==bytes([enable]),"Applied and clean")
                if enable:
                    require(m.get(p+8,16)==u32(opt)+u32(7)+f32(0.5,0.25),"Converted settings")


def suspend(m):
    for a,b,mask in product(range(2),range(2),(0,3,4,8,12,13)):
        m.clear()
        word(m,QUEUE+8,1)
        word(m,QUEUE+12,1)
        m.put(QUEUE+836,bytes([a,b]))
        for p in (VOICE,SECOND):
            word(m,p+164,mask)
        m.call(20999,MAN,stubs={**m.service,m.r[20961]:zero},allow=((VOICE+164,4),(SECOND+164,4)))
        require([v[0] for v in m.events_of(20961)]==[VOICE,SECOND] and
                all(m.word(p+164)==(mask|4*a|8*b) for p in (VOICE,SECOND)),"Two suspension causes")
        for p in (VOICE,SECOND):
            word(m,p+164,mask)
            byte(m,p+4,1)
            byte(m,p+0x244,55)
        m.call(21011,MAN,stubs={**m.service,m.r[20962]:zero},
               allow=((VOICE+164,4),(SECOND+164,4),(SECOND+0x244,1)))
        retained = mask&~(4*(1-a)|8*(1-b))
        require(all(m.word(p+164)==retained for p in (VOICE,SECOND)) and
                [v[0] for v in m.events_of(20962)]==([] if retained else [VOICE,SECOND]) and
                m.get(SECOND+0x244,1)==bytes([55 if retained else 0]),"Resume only on the final cleared bit")
    for n,links in product(range(3),range(4)):
        m.clear()
        word(m,VOICE+0x20c,n)
        byte(m,VOICE+4,1)
        word(m,VOICE+0xf0,999)
        word(m,VOICE+0x204,REQUEST if links&1 else 0)
        word(m,VOICE+0x208,BANK if links&2 else 0)
        expected = [p for i,p in enumerate((REQUEST,BANK)[:n]) if links>>i&1]
        stubs = {**m.stubs_for(9992,9930,9971,20890),m.r[419]:const(75)}
        m.call(20961,VOICE,stubs=stubs,allow=((VOICE,0x280),))
        require(m.get(VOICE+4,1)==bytes([2]) and m.word(VOICE+244)==75
                and [e[:2] for e in m.events_of(9992)]==[(p,2) for p in expected],"Hold live outputs")
        stubs[m.r[419]] = const(88)
        m.call(20962,VOICE,stubs=stubs,allow=((VOICE,0x280),))
        require(m.get(VOICE+4,1)==bytes([1]) and m.word(VOICE+240)==1012 and
                [e[:2] for e in m.events_of(9992)]==[(p,0) for p in expected] and
                [e[0] for e in m.events_of(9930)]==expected,"Resume, refresh and correct the saved clock")


def spatial(m):
    m.clear()
    for i,local,state,slot in product(range(4),range(2),range(8),(0,7)):
        p = MAN+0x9110+i*144
        m.put(p,f32(1+i,2,3))
        word(m,VOICE+0xec,i)
        byte(m,VOICE+0xa8,2)
        word(m,VOICE+0x68,BANK)
        word(m,VOICE+0x6c,slot)
        word(m,BANK,VT)
        word(m,BANK+4,8+state)
        word(m,VT+84,m.r[20853])
        m.put(VOICE+0x38,f32(11,2,3,0))
        m.put(VOICE+0x48,f32(2,3,4,0) if local else bytes(16))
        m.put(DATA,f32(1,0,0,0,0,2,0,0,0,0,3,0,6,7,8,0))
        m.call(20958,VOICE,stubs={m.r[20853]:const(DATA)},allow=((VOICE+56,16),(VOICE+104,4),(VOICE+160,4)))
        ok = state in (1,2)
        expect = ((8,13,20) if local else (6,7,8)) if ok else (11,2,3)
        distance = sum((a-b)**2 for a,b in zip(expect,(1+i,2,3)))**0.5
        require(m.get(VOICE+56,12)==f32(*expect) and m.get(VOICE+160,4)==f32(distance)
                and m.word(VOICE+104)==(BANK if ok else 0) and
                [e[:2] for e in m.events_of(20853)]==([(BANK,slot)] if ok else []),
                "Owner transform, listener and distance")
    for active in (0,1):
        m.clear()
        byte(m,VOICE+168,active)
        m.put(VOICE+56,f32(3,4,12,0))
        m.put(VOICE+160,f32(4))
        m.call(20958,VOICE,allow=((VOICE+160,4),))
        require(m.get(VOICE+160,4)==f32(13 if active else 4),"Distance is optional without a binding")


def setup(m):
    m.budget = 500000
    m.seconds = 8
    for start in (0,31):
        m.clear()
        m.bases(start,start)
        word(m,QUEUE+52,RING+64*(start+1))
        word(m,QUEUE+64,RING2+56*((start+1)%32))
        word(m,RING+start*64+52,REQUEST)
        word(m,RING2+start*56+52,DATA)
        m.put(ARG,bytes(0xc800))
        word(m,QUEUE+0x348,ARG)
        # This is a prefix observation. It cannot add a passing entry to STARTS.
        try:
            m.call(20945,MAN,stubs={**m.service,**m.stubs_for(20959,20820),m.r[19985]:const(17)},
                   allow=((MAN,0xa000),(ARG,0xc800)))
        except ValueError as exc:
            require("did not return within bounds" in str(exc) and len(m.trace)==m.budget and
                    m.halted is None and m.trace[-1]==m.r[20945]+0x578 and
                    all(MAN<=p<=MAN+0xa000-s or ARG<=p<=ARG+0xc800-s for p,s in m.writes),
                    "Only the measured instruction limit may stop this prefix")
        else:
            raise ValueError("Review the initialization coverage before adding a new entry")
        require([e[0] for e in m.events_of(21153)]==[REQUEST,DATA] and m.get(QUEUE+176,28)==f32(*([1]*7)),
                "Flush both rings and set unit gains")
        require([e[0] for e in m.events_of(20959)]==[VOICE+i*976 for i in range(24)]
                and [e[0] for e in m.events_of(20820)]==[SECOND+i*936 for i in range(8)],
                "First and second voice pools")
        require(not m.events_of(19985) and m.get(ARG+0xc000,2048)==bytes(2048),
                "No evidence for the later random tail")
    m.budget = 15000
    m.seconds = 1.5


def teardown(m):
    page = m.r['owner']&~4095
    require(page>=m.end,'Synthetic manager data only')
    if page<m.after:
        m.uc.mem_protect(page,4096,m.lib.UC_PROT_READ|m.lib.UC_PROT_WRITE)
    for retain in range(2):
        m.clear()
        m.bind(m.r["owner"],MAN)
        m.put(CONTROL,u32(VT))
        m.put(VT+12,u32(m.r[20853])*3)
        word(m,VT+56,m.r[20914])
        for start,count,size in ((VOICE,24,976),(SECOND,8,936)):
            for i in range(count):
                p = start+i*size
                word(m,p,VT)
                word(m,p+0x1fc,(DATA+size+i) if retain else 0)
        word(m,MAN+0x9474,0x55)
        word(m,MAN+0x9348,0x66)
        links = (0x99e4,0x99e8,0x9b98,0x99ec)
        for a in links:
            word(m,MAN+a,BANK+a if retain else 0)
        stop = {**m.service,**m.stubs_for(20011,5102,9968,6985,6999,20853,20914,20978,166),
                m.r[173]:const(CONTROL),m.r[20013]:lambda *args:None,m.r[59]&~1:lambda *args:None}
        m.call(21016,MAN,stubs=stop,allow=((MAN,0xa000),(m.r["owner"],4)))
        require([v[0] for v in m.events_of(20978)]==[VOICE+976*i for i in range(24)] and
                [v[1] for v in m.events_of(20914)]==[0x55,0x66],"Close channels and release manager handles")
        require(m.r[20832] in m.trace and m.r[20866] in m.trace and
                m.word(m.r["owner"])==0 and len(m.events_of(21153))==36*retain and
                all(m.word(MAN+n)==0 for n in links),"Clear linked resources and global identity")
        require([v[3:] for v in m.events if v[0]==(m.r[59]&~1)]==[(120,4),(212,2),(24,4),(936,8),(976,24)],
                "Ordered array disposal requests")
    m.bind(m.r["owner"],MAN)


def survey(images):
    return measure(images,lookup,STARTS,Publish,(reservations,publish,purge,gains,suspend,spatial,setup,teardown))
