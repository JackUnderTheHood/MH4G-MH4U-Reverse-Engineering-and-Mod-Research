"""Quest setup, Wystone clocks and player status reset on an isolated actor."""
import struct
from itertools import product
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import Fixture,measure,f32,const,zero
from replay_native import ARENA,u32,h16
from weapon_hud_probes import ACT,BODY,WORK,TABLE,ITEMS,PANEL,CAM,VIEW,byte,word,mask

STARTS = (3919,4361,4373,4658,5513,19458,19534,19598,19642,19729,19761,19790,19800,19869,20278)
SAVED = ARENA+0x110000
SOUND = ARENA+0x130000
VT = ARENA+0x140000
RESOURCES = ARENA+0x150000


def lookup(images):
    rows = recover(images,{19642:(0,0x31c),19761:(0,0x300),19869:(0x424,0xb24),19598:(0,0xa8),
                           19649:(0,0x128),19800:(0x54,0x74),19729:(0,0x10c),20278:(0x224,0x27c),
                           4391:(0,0x74)})
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(19642,n,k) for n,k in (
            (128,19338),(140,24319),(192,4497),(0x40c,4326),(0x41c,19274),(0x428,24319),
            (0x494,19366),(0x4f4,19373),(0x500,19761),(0x550,4497),(0x6a8,24315),
            (0x6c0,11204),(0x6cc,3637),(0x730,3637),(0x77c,24318),(0x7ac,4279),(0x820,4320))])
        targets(im,r,[(19761,n,k) for n,k in (
            (16,19534),(220,19648),(0x164,19771),(0x434,19458),(0x450,24319),(0x470,24315),
            (0x490,19097),(0x4a8,19097),(0x538,19413),(0x608,19729),(0x610,19453))])
        targets(im,r,[(19869,n,k) for n,k in (
            (56,19254),(100,19254),(0x18c,4497),(0x20c,24667),(0x440,299),(0x964,4497),
            (0xaf8,299),(0xd6c,4497))])
        targets(im,r,[(19729,16,19766),(19458,8,24319),(19800,152,3919),(19800,180,3919),(3919,56,12406),
                      (19598,20,21504),(19598,112,21443),(19598,156,4391)])
        targets(im,r,[(19729,n,4335) for n in (36,76,128,176,228)])
        targets(im,r,[(19729,n,19219) for n in (60,112,160,212)])
        targets(im,r,[(20278,0x264,21526),(20278,0x2a0,21526),(20278,0x390,19750),(20278,0x508,19790),
                      (20278,164,18947),(20278,188,18947),(4391,40,4373),(4391,60,4361),(4391,100,4658)])
        r[5513] = tail(im,r[4373]+160)
        r[21152] = tail(im,r[4658]+120)
        r[21067] = tail(im,r[19869]+0xf48)
        require(tail(im,r[19729]+0x10c)==r[19219] and tail(im,r[19761]+0x644)==r[19800]
                and tail(im,r[19800]+80)==r[3919] and tail(im,r[19649]+0x170)==r[19598],
                "Reset, refresh and activation continuations")
        r.update(session=val(19642,0x31c),equipment=val(19642,0x864),sheets=val(19761,0x654),
                 sound=val(19598,0xb4),effects=val(19598,0xac),axis=val(19642,0x868))
        r.update(wave=val(20278,0x4e0),hud=val(20278,0x4cc),glyphs=val(20278,0x4d8))
        require(r["session"]==val(4361,40) and r["equipment"]==val(19729,276) and r["axis"]==val(19869,0x420)==val(19761,0x65c)
                and val(19458,0x2b0)==0xa29c,"Setup service and status bases")
    return rows


class Stone(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(session=SAVED,sheets=ITEMS,equipment=RESOURCES,sound=SOUND,effects=PANEL,glyphs=VIEW)
        word(self,ACT,VT)
        word(self,ACT+0xe30,BODY)
        word(self,ACT+0xa29c,WORK)
        word(self,VT+0x140,r[19254])
        if r["axis"]>=self.after:
            self.data(r["axis"],0x120)
        self.clock = r["hud"]+0x1b4
        if self.clock>=self.after:
            self.data(self.clock,8)
        if r["wave"]>=self.after:
            self.data(r["wave"],0x4000)
        self.clear()
        self.prepare = self.stubs_for(19254,299,4497,24667)
        self.phase = {**self.stubs_for(19648,19771,24319,24315,19097,19413,19729,19453,3919),r[19254]:zero}
        self.setup = {**self.phase,**self.stubs_for(19338,4497,4326,19274,19366,19373,11204,
                                                   3637,24318,4279,4320)}

    def clear(self):
        self.put(BODY,bytes(0x9600))
        self.put(WORK,bytes(0xc00))
        self.put(SAVED,bytes(0x1000))


def restart(m):
    for v in (1,0xff,0x55):
        m.clear()
        m.put(BODY+0x236,bytes([v])*186)
        m.put(WORK+0x290,bytes([v])*12)
        m.put(WORK+0x2c0,bytes([v])*28)
        m.call(19869,ACT,stubs=m.prepare,allow=((ACT+0xd64,4),(ACT+0xacd4,12),(BODY,0x9600),(WORK,0xc00)))
        require(len(m.events_of(19254))==8 and m.get(BODY+0x236,186)==bytes(184)+bytes([v])*2,
                "Clear exactly 46 complete rows")
        require(m.get(WORK+0x290,8)==bytes(8) and m.get(WORK+0x2c0,28)==bytes(28)
                and m.get(WORK+0x7c8,5)==u32(ACT)+bytes(1),"Tier, stone pair and embedded owner")


def initialize(m):
    for who,(first,last),level,local in product(range(4),((0,0),(1,4),(4,1),(2,3),(0,2),(4,4),(5,1),(1,6)),
                                                (1,2,0),range(2)):
        m.clear()
        byte(m,BODY+0x33,who)
        word(m,BODY+44,CAM)
        word(m,SAVED+0xc90,0x11a)
        word(m,CAM+0x180,0)
        m.put(SAVED+0xdd0,bytes([0xfe])*24)
        mask(m,SAVED+0xdd0+2*who,level)
        m.put(SAVED+0xdd8+4*who,h16(first)+h16(last))
        m.put(SAVED+0xd42,b"abcd")
        m.put(SAVED+0xdc0+4*who,b"wxyz")
        types = (0x4d4,*range(0x4d5,0x4da),0x6bd,*range(0x714,0x71a),0xa8,0x790,0x4d5)
        rejected = set(range(0x4d5,0x4d9))|set(range(0x715,0x719))
        rows = [h16(k)+h16(i+1) for i,k in enumerate((types*3)[:40])]
        m.put(BODY+0x236,b"".join(rows)+bytes([0x44])*26)
        m.put(WORK+0x584,bytes([0xee])*8)
        stubs = {**m.setup,m.r[24319]:const(local)}
        m.call(19642,ACT,stubs=stubs,allow=((BODY,0x9400),(WORK,0xb00),(CAM+0x180,4)))
        require(m.get(WORK+0x2c0,8)==b"".join(h16(v) for v in (first,last,level,level)),
                "Types use separate slots, both levels use the player entry")
        for n,row in enumerate(rows):
            expected = bytes(4) if int.from_bytes(row[:2],"little") in rejected else row
            require(m.get(BODY+0x236+4*n,4)==expected,"Remove the old stone identifiers")
        expected = [h16((0x4d4 if level==1 else 0x714)+k)+h16(99)
                    if k in (first,last) else bytes(4) for k in range(1,5)]
        expected += [h16(0x790)+h16(1),h16(87)+h16(99),b"DD"]
        require(m.get(BODY+0x2d6,26)==b"".join(expected),"Rows 40 through 45 and guard")
        require(m.get(WORK+0x584,5)==h16(44)+bytes(3) and m.get(BODY+0x2f8,4)==(b"abcd" if local else b"wxyz"),
                "Initial selection, consumed ID and local or indexed copy")
        require(m.get(BODY+9,1)==bytes([26]) and m.get(CAM+0x180,4)==(b"abcd" if local else bytes(4)),
                "Area copy and local settings mirror")
        require(len(m.events_of(19366))==1 and m.events_of(19453)[0][0]==ACT and m.events_of(19254)[0][:2]==(ACT,0),
                "Sharpness setup and nested status reset")


def timers(m):
    for a,b,t,mode in product((0,1,2,3,4,5,6),range(6),(-1,0,1),(0,1)):
        m.clear()
        m.put(WORK+0x2c0,h16(a)+h16(b)+u32(0x110022))
        m.put(WORK+0x2c8,f32(t,-t,3,4,177))
        m.put(WORK+0x800,bytes([0x11])*0x12a)
        word(m,WORK+0x1f8,0xffffffff)
        m.put(BODY+0x36c,b"abcd")
        m.call(19761,ACT,mode,stubs={**m.phase,m.r[24319]:const(1)},
               allow=((BODY,0x9300),(WORK,0xb00)))
        cooldown = (0,5400,5400,6600,7800,3600,0)
        require(m.get(WORK+0x2c8,20)==f32(0,0,cooldown[a] if t>0 else 3,cooldown[b] if t<0 else 4,177)
                and m.get(WORK+0x2c0,8)==h16(a)+h16(b)+u32(0x110022) and not m.word(WORK+0x1f8),
                "Only a previously positive active timer replaces its cooldown")
        require(m.get(WORK+0x800,4)==bytes(4) and m.get(WORK+0x804,29)==bytes(29)
                and m.get(WORK+0x824,232)==bytes(232) and m.get(WORK+0x90c,29)==bytes(29),
                "Reset two status arrays and both byte companions before the positive test")
        require(m.get(BODY+0x36c,4)==(bytes(4) if mode else b"abcd")
                and m.events_of(19254)[0][:2]==(ACT,mode),"Reset mode forwarded to virtual slot")
    for kind,mode in product((9,13,14),(0,1)):
        m.clear()
        byte(m,BODY+49,kind)
        m.put(WORK+0x5c,f32(14))
        m.put(WORK+0x940,f32(11))
        m.put(BODY+0x36c,h16(75))
        m.call(19761,ACT,mode,stubs=m.phase,allow=((BODY,0x9300),(WORK,0xb00)))
        require(m.get(WORK+0x5c,4)==f32(14 if kind==9 else 0) and
                m.get(WORK+0x940,4)==f32(0 if kind==13 else 11) and
                bool(m.events_of(19729))==(kind==13) and bool(m.events_of(3919))==(kind==14),
                "Distinct weapon branches after reset")
    for bit,value,kind in product(range(29),(-1,0,1),(0,2,3)):
        m.clear()
        byte(m,WORK+0x804+bit,kind)
        m.put(WORK+0x824+4*bit,f32(value))
        word(m,WORK+0x800,0x44444444)
        m.call(19458,ACT,stubs={m.r[24319]:const(1)},allow=((WORK+0x800,4),))
        expect = sum(1<<j for j,k in enumerate((*range(5),*range(7,26),27,28)) if k==bit)
        if kind==2:
            expect |= {15:1<<28,22:1<<26,23:1<<27}.get(bit,0)
        require(m.word(WORK+0x800)==(expect if value>0 else 0),"Positive mask and three special type bits")
    for val in (0,1):
        word(m,WORK+0x800,val)
        m.call(19458,ACT,stubs=m.stubs_for(24319))
        require(m.word(WORK+0x800)==val,"Skipped update does not clear the mask")


def panel(m):
    for pattern in range(128):
        m.clear()
        m.put(WORK+0x318,bytes([0x33])*36)
        for i in range(7):
            p = BODY+0x7de8+i*792
            word(m,p+0x9c,(VIEW+i) if pattern>>i&1 else 0)
            byte(m,p+0x61,7)
        m.call(19534,ACT,allow=((BODY,0x9400),(WORK,0xb00)))
        require(m.word(WORK+0x31c)==65535 and m.get(WORK+0x328,8)==bytes(8)
                and m.get(WORK+0x319,1)==bytes(1),"Reset work selector and two channels")
        for i in range(7):
            p = BODY+0x7de8+i*792
            require(m.get(p+0x61,1)==bytes([1 if pattern>>i&1 else 7]),"Only occupied records")
    for pattern in range(32):
        m.clear()
        offsets = (0x70,0xe0,0x8c,0xa8,0xc4)
        def visible(cpu,a,b,c,d):
            require(a==RESOURCES,"Data service for appearance")
            return pattern>>offsets.index(b-BODY)&1
        m.call(19729,ACT,stubs={**m.stubs_for(19766,19219),m.r[4335]:visible})
        require(m.events_of(19766)[0][:3]==(ACT,0,1) and [e[1]-BODY for e in m.events_of(4335)]==list(offsets)
                and [e[:3] for e in m.events_of(19219)]==[(p,1,2)
                for j,p in enumerate((ACT,BODY+0x3178,BODY+0x700,BODY+0x1528,BODY+0x2350)) if pattern>>j&1],
                "Independent presentation refreshes in body order")
    for kind,n,flags in product(range(16),(-1,0,29,30,45,46,71,72,73),(7,15)):
        layer = BODY+0x5bf8
        byte(m,BODY+49,kind)
        mask(m,BODY+0x36c,n)
        word(m,layer+264,flags)
        m.call(19800,ACT,stubs=m.stubs_for(3919),allow=((layer+264,4),))
        valid = kind in (7,11,14)
        expect = [(layer,int(n<46),0)] if valid and n>=30 else []
        require(m.word(layer+264)==(15 if valid and n>=72 else 7)
                and [e[:3] for e in m.events_of(3919)]==expect,"Three thresholds and one state bit")
    for avail,bound,prior,current,last in product(range(2),range(2),(-1,0,1),(0,1),range(2)):
        layer = BODY+0x5bf8
        word(m,layer+0x10b0,VIEW if bound else 0)
        byte(m,layer+0x10b4,avail)
        byte(m,layer+0x10b5,prior)
        word(m,VIEW+108,TABLE)
        word(m,TABLE+16,ITEMS)
        word(m,ITEMS+4,PANEL)
        word(m,ITEMS+8,PANEL+4)
        word(m,PANEL,111)
        word(m,PANEL+4,222)
        m.put(VIEW+76,f32(15))
        m.call(3919,layer,current,last,stubs=m.stubs_for(12406),allow=((layer+0x10b5,1),(VIEW+76,4)))
        active = avail and bound and prior!=current
        require(m.get(layer+0x10b5,1)==bytes([(current if active else prior)&255])
                and m.get(VIEW+76,4)==f32((111*(1+current) if last else 0) if active else 15)
                and [e[:3] for e in m.events_of(12406)]==([(VIEW,0,current)] if active else []),
                "Only new live bindings reach the selector and update position")


def announce(m):
    m.clear()
    for n,tag in product((0,1,2,7),(0,1,3,255)):
        byte(m,BODY+9,tag)
        def effect(cpu,a,b,c,d):
            require(a==PANEL and m.get(b+6,4)==h16(1)+h16(118) and m.word(b+12)==0x2001
                    and m.word(b+16)==1<<n and m.get(b+88,3)==bytes([1,1,0])
                    and m.word(b+92)==ACT and not m.word(b+96),"Attached effect and index mask")
        def audio(cpu,a,b,c,d):
            require((a,b,c,d)==(SOUND,0,425,ACT) and [cpu.stack(k) for k in range(3)]==[0,tag,0xfffffffe],
                    "Parallel sound request and actor tag")
        m.call(19598,ACT,n,stubs={m.r[21443]:effect,m.r[4391]:audio})
        require(m.r[21504] in m.trace and [v[0] for v in m.events]==[m.r[21443],m.r[4391]],
                "Request order and native constructor")

def channel(m):
    m.clear()
    for i in range(11):
        word(m,ACT+0xdf4+4*i,VIEW+16*i)
    for i in (*range(16),255,0xffffffff):
        expect = VIEW+16*i if i<11 else 0
        require(m.call(5513,ACT+0xd90,i)==expect and m.call(4373,SOUND,ACT,i)==expect
                and not m.call(4373,SOUND,0,i),"Eleven owner links and null receiver")
    for room,requested in product((0,1,19,254,255,256),(0,1,19,254,255,256)):
        word(m,SAVED+0xc90,room)
        require(m.call(4361,SOUND,requested)==int(room==requested or requested==255),
                "Exact room or a requested wildcard")
    for count,bound in product(range(65),range(2)):
        q = SOUND+0xd0
        m.put(q,(bytes([1])+bytes([0x52])*35)*count+bytes((64-count)*36))
        prior = m.get(q,64*36)
        p = q+36*count
        m.call(4658,SOUND,7,VIEW if bound else 0,425,stack=(ACT,ACT+4,0xfffe),
               stubs=m.stubs_for(21152),allow=((q,64*36),))
        expected = bytearray(prior)
        if count<64 and bound:
            expected[36*count:36*(count+1)] = bytes([1,0,7,2])+bytes(12)+u32(425)+u32(ACT)+u32(ACT+4)+u32(65534)+u32(VIEW)
            require(all(p<=addr<p+36 for addr,size in m.writes),"One row selected")
        require(m.get(q,64*36)==expected and [e[0] for e in m.events_of(21152)]==
                ([VIEW] if count<64 and bound else []),"Retain only after insertion")
    for tag,bound in product((3,4,255),range(2)):
        word(m,ACT+0xdf4,VIEW if bound else 0)
        word(m,SAVED+0xc90,3)
        byte(m,BODY+9,tag)
        q = SOUND+0xd0
        m.put(q,bytes(64*36))
        m.call(19598,ACT,0,stubs=m.stubs_for(21443,21152),allow=((q,36),))
        expected = bytes([1,0,7,2])+bytes(12)+u32(425)+u32(ACT)*2+u32(0)+u32(VIEW)
        require(m.get(q,36)==(expected if bound and tag!=4 else bytes(36)) and len(m.events_of(21443))==1,
                "Area and channel gate only affect the later request")


def gauge(m):
    m.clear()
    active = (0,6600,4800,4200,3900,4800,0,0)
    reuse = (0,5400,5400,6600,7800,3600,0,0)
    for i,t in product((0,1),range(8)):
        mask(m,WORK+0x2c0+2*i,t)
        m.call(19790,ACT,i)
        require(m.bits()==f32(reuse[t]),"Separate cooldown denominator")
    for i in range(4):
        word(m,CAM+8*i,TABLE+i)
        word(m,CAM+8*i+4,ITEMS+16*i)
        word(m,ITEMS+16*i+8,PANEL+128*i)
    def update(item,mode,qty,extra):
        m.put(PANEL,bytes(512))
        m.call(20278,mode,CAM,CAM+8,CAM+16,stack=(CAM+24 if extra else 0,item,qty,ACT),
               stubs=m.stubs_for(18947,21526),allow=((PANEL,512),(m.clock,8)))
        return [bool(m.word(PANEL+128*k+88)&128) for k in range(4)]
    def set_timers(slot,on,cold,highlight):
        for i in range(2):
            m.put(WORK+0x2c8+4*i,f32(on if i==slot else 51))
            m.put(WORK+0x2d0+4*i,f32(cold if i==slot else 53))
            m.bind(m.clock+4*i,struct.unpack("<I",f32(highlight if i==slot else 54))[0])
    for i,t,level in product((0,1),range(1,6),(0,1,2,3)):
        m.put(WORK+0x2c0,bytes(8))
        mask(m,WORK+0x2c0+2*i,t)
        mask(m,WORK+0x2c4+2*i,level)
        for item in (*range(0x4d4,0x4da),*range(0x714,0x71a),0x6bd):
            set_timers(i,active[t]/2,0,0)
            result = update(item,0,1,1)
            fits = (item==0x6bd if t==5 else
                    (item==0x4d4+t and level==1 or item==0x714+t and level==2))
            require(len(m.events_of(21526))==2*int(fits) and result[2:]==[fits,fits],
                    "Type and level gate. A distinct identifier tests type five")
    for i,t,mode,extra in product((0,1),range(1,6),range(8),range(2)):
        m.put(WORK+0x2c0,bytes(8))
        mask(m,WORK+0x2c0+2*i,t)
        mask(m,WORK+0x2c4+2*i,1)
        item = 0x6bd if t==5 else 0x4d4+t
        h = (26,24,24,20,20,28,28,26)[mode]
        for on,cold in ((active[t]/2,reuse[t]),(active[t]*1.5,0),(0,reuse[t]/2)):
            set_timers(i,on,cold,0)
            result = update(item,mode,1,extra)
            f = on/active[t] if on else cold/reuse[t]
            p = PANEL+256
            require(m.get(p+36,4)==f32(2.5+(h-2)*f) and m.get(p+60,4)==f32((2+22*f)/512)
                    and result[2:]==[True,bool(extra and on)],"Fractional height, sampling span and optional complement")
            require((m.r[19750] in m.trace)==bool(on) and (m.r[19790] in m.trace)==(not on)
                    and m.get(m.clock+4*i,4)==f32(0 if on else 25),"One denominator or the other")
            if on and extra:
                require(m.get(p+128+36,4)==f32(h-(2.5+(h-2)*f))
                        and m.get(p+128+60,4)==f32((24-(2+22*f))/512),"Complement geometry")
        if not mode and not extra:
            for qty,hint in product((0,1,99),(-1,0,5,17,25)):
                set_timers(i,0,0,hint)
                result = update(item,mode,qty,extra)
                require(result[1:]==[hint<=0 and not qty,hint>0,False],"Idle indicator or highlight")
                set_timers(i,0,reuse[t],hint)
                result = update(item,mode,qty,extra)
                require(result[1:]==[True,True,False] and m.get(m.clock+4*i,4)==f32(hint if hint>0 else 25),
                        "A positive cooldown can start a single pulse")
    m.put(WORK+0x2c0,h16(4)*2+h16(1)*2+f32(1950,0,0,7800))
    result = update(0x4d8,0,1,0)
    require(len(m.events_of(21526))==2 and m.r[19750] in m.trace and m.r[19790] in m.trace
            and m.get(PANEL+256+60,4)==f32(24/512),"Deliberate duplicate reaches both updates")


def survey(images):
    return measure(images,lookup,STARTS,Stone,(restart,initialize,timers,panel,announce,channel,gauge))
