"""Frame-level battle HUD decisions and two simultaneous status rotations."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,f32,const,zero
from replay_native import ARENA,u32,h16
from battle_hud_probes import (lookup as frames,Battle,ACT,BODY,WORK,CAM,QUEST,HUNTERS,CATS,ITEMS,
                               NODES,HANDS,TABLE,FLAGS,TRIGGER,MAN,TICK,WHO,PAIR,byte,word,mask)

STARTS = (634,16806,16843,19545,20102,20153,20173,20184,20264,20375)
CAT = ARENA+0x100000
DETAIL = ARENA+0x110000
ALT = ARENA+0x130000


def lookup(images):
    rows = frames(images)
    parent = recover(images,{20102:(0x34,0x1c8)})
    for reg,r in rows.items():
        r[20102] = parent[reg][20102]
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(20102,n,k) for n,k in (
            (0x94,20375),(0xa0,20085),(0xac,20151),(0xc4,20185),(0xdc,20186),(0xfc,19110),
            (0x114,13808),(0x128,13783),(0x154,11741),(0x17c,11741),(0x198,1467),(0x1c0,20111),
            (0x1dc,18921),(0x200,18921),(0x224,18921),(0x24c,18921),(0x25c,18936),(0x274,18921),
            (0x284,18936),(0x2a0,18936),(0x2ac,18921),(0x2b4,13745),(0x2c8,20319),(0x2d4,20334),
            (0x2e4,20115),(0x300,11741),(0x31c,21308),(0x32c,13972),(0x33c,1467),(0x370,20223),
            (0x384,11129),(0x3b0,19110),(0x3c0,19296),(0x3e4,20184),(0x44c,13734),(0x45c,1826),
            (0x480,20184),(0x494,20191),(0x4a0,13745),(0x4f4,20319),(0x4fc,20334),(0x528,13745),
            (0x540,20319),(0x548,20334),(0x57c,20319))])
        r[20173] = tail(im,r[20102]+0x1b8)
        r["finish"] = tail(im,r[20102]+0x574)
        targets(im,r,[(20173,o,k) for o,k in ((24,18921),(0x98,18936),(0xfc,20269),(0x110,20269),
                (0x124,20269),(0x138,20269),(0x144,20135),(0x150,20264),(0x180,13745),(0x194,20319),
                (0x1a0,20334),(0x1a8,20223))])
        targets(im,r,[(20184,0x2c,19545),(20184,0x84,16806),(20184,0x98,16843),(20184,0x114,20153),
                      (20184,0x188,20153),(20375,4,634),(20375,0x30,11978),(20264,16,11785),
                      (20264,32,21562),(20264,44,18921)])
        r.update(sets=val(20184,0x1b4),subset=val(20184,0x1b8),fraction=val(20102,0x418),
                 row=val(20102,0x594),pool=val(20102,0x438),addon=val(20173,0x1e4),block=val(634,8),
                 profile=val(20264,60),symbol=val(20264,56))
        require(tail(im,r[20173]+0x1c0)==r[11129] and val(20102,0x410)==r["hud"] and
                val(20102,0x414)==r["quest"]==val(20173,0x1ec) and val(20102,0x428)==r["man"]
                and val(20102,0x41c)==r["tick"] and val(20102,0x430)==r["widgets"]
                and val(20102,0x424)==r["hunters"] and val(20102,0x444)==r["cats"]
                and val(20102,0x434)==r["icons"] and val(20102,0x43c)==r["window"],
                "Battle frame singleton identities")
    return rows

class Dispatch(Battle):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(profile=ALT)
        self.gate = QUEST+(0x2f0d if region=="jpn" else 0x2fb1)
        self.hidden = MAN+(0xdd69 if region=="jpn" else 0xe571)
        self.row = r["row"]
        require(self.end<=r["fraction"]<self.after,"Fraction must be in live data")
        self.uc.mem_protect(r["fraction"]&~4095,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        require(r["bank"]==r["pool"] and self.row==self.hud+0x6e0,"Independent status placements")
        for p,n in ((self.row,128),(r["block"],8),(r["addon"],8),(r["widgets"],92)):
            if p+n>self.after:
                self.data(max(self.after,p),p+n-max(self.after,p))
        self.panel = r["block"]
        word(self,CAT+0xe28,ALT)
        word(self,CAT+0x3c78,DETAIL)
        self.base_ctrl = self.stubs_for(18921,18936,20269,20135,20264,13745,20319,20334,20223,11129)
        self.process = {**self.base_ctrl,**self.stubs_for(20085,20151,20186,20191,13808,13783,11741,
                        1467,20111,20115,21308,13972,20184,13734,20375),r["finish"]:zero}

def read_tables(m):
    return tuple(tuple(struct.iter_unpack("<bbBxI",m.get(m.r[k],8*n))) for k,n in (("sets",41),("subset",27)))

def pick(table,start,values):
    for step in range(len(table)):
        if start>=len(table):
            start = 0
        i = start
        if table[i][1]!=2:
            for _ in range(len(table)):
                group,flag,link,test = table[i]
                if values[group] & (test if group<3 else 1<<test):
                    return start
                if flag==0 or link>=len(table):
                    break
                i = link
            else:
                raise ValueError("Cycle in a status table")
        start += 1
    return None


def selectors(m):
    tables = read_tables(m)
    require([len(t) for t in tables]==[41,27] and all(flag in (0,1,2) and group in range(4) and
            (group!=3 or mask<32) and (flag!=1 or link<len(t)) for t in tables for group,flag,link,mask in t),
            "Known groups and secondary indices")
    for t,k in zip(tables,("sets","subset")):
        cases = [(0,0,0,0),(0xffffffff,)*4,(1,0,3,1),(0,0,0,3)]
        cases.extend(tuple((1<<i) if row==group else 0 for row in range(4)) for group in range(4)
                     for i in range(32 if group!=3 else 2))
        for values in cases:
            for start in (0,1,6,12,13,19,21,len(t)-1,len(t),255):
                byte(m,TABLE,start)
                predicted = pick(t,start,values)
                found = m.call(20153,TABLE,len(t),m.r[k],values[0],stack=values[1:],allow=((TABLE,1),))
                require(found==int(predicted is not None) and
                        m.get(TABLE,1)==bytes([start if predicted is None else predicted]),
                        "Skip aliases unless reached from a primary row")
    for size in (-1,0):
        byte(m,TABLE,17)
        require(m.call(20153,TABLE,size&0xffffffff,0,0,stack=(0,0,0))==0 and m.get(TABLE,1)==bytes([17]),
                "Nonpositive count reads no rows")


def partners(m):
    for mode,kind,context,flag,override in product(range(33,51),range(2),(34,35,36),
            (0,0x200,0x400,0x1000,0x2000,0x8000),(0,1,2)):
        byte(m,DETAIL+0x4f6,mode)
        byte(m,DETAIL+0xb47,override)
        mask(m,ALT+0x2dbe,context)
        mask(m,DETAIL+0x7d0,flag)
        if 34<=mode<=49 and mode!=45:
            ready = not kind or context!=35
        else:
            ready = override==1 or flag&0x3400!=0
        require(m.call(16806,CAT,kind)==int(ready),"Partner condition zero")
    for kind,extra,flag in product(range(4),(0,1,2),(0,0x200,0x400,0x1200)):
        byte(m,DETAIL+0x2fe,kind)
        byte(m,DETAIL+0x50e,extra)
        mask(m,DETAIL+0x7d0,flag)
        require(m.call(16843,CAT)==int(bool(flag&512) if kind<=1 else kind==2 and extra==1),
                "Partner condition one")
    for word_value in (0,1,0x1200,0xffffffff):
        word(m,WORK+0x800,word_value)
        require(m.call(19545,ACT)==word_value,"Third hunter word")

def rotate(table,state,words):
    slot,t = state
    if not any(words):
        return slot,255
    if 0<t<128:
        return slot,t-1
    chosen = pick(table,0 if t>=128 else (slot+1)&255,words)
    return (chosen,20) if chosen is not None else (slot,255)


def rotation(m):
    tables = read_tables(m)
    states = ((0,255),(20,128),(2,20),(1,1),(0,0),(22,0),(27,0),(255,0))
    presets = ((0,0,0),(1,0,0),(0,1,0),(0x20,0,0),(0,0,0x80),(0x200,0x2000000,0x10),
               (0x80000000,0x40000,0x100),(0xffffffff,)*3)
    for partner,inputs,phase,first,second in product(range(2),presets,range(4),states,states[:4]):
        for p,v in zip((WORK+0x1f4,WORK+0x1f8,WORK+0x800),inputs):
            word(m,p,v if not partner else 0)
        for p,v in zip((DETAIL+0xc7c,DETAIL+0xc84,DETAIL+0x368),inputs):
            word(m,p,v if partner else 0)
        byte(m,DETAIL+0x4f6,0)
        byte(m,DETAIL+0xb47,phase&1)
        byte(m,DETAIL+0x2fe,2)
        byte(m,DETAIL+0x50e,phase>>1)
        mask(m,DETAIL+0x7d0,0)
        words = (*inputs,phase if partner else 0)
        m.put(TABLE,bytes([*first,0x43,*second]))
        m.call(20184,0 if partner else ACT,CAT if partner else 0,TABLE,TABLE+3,allow=((TABLE,2),(TABLE+3,2)))
        expected = bytes([*rotate(tables[0],first,words),0x43,*rotate(tables[1],second,words)])
        require(m.get(TABLE,5)==expected and (m.r[16843] in m.trace)==bool(partner),
                "Independent signed cooldowns on both lists")
    m.call(20184,0,0,TABLE,TABLE+3)

def helpers(m):
    p = m.panel
    for timer,rest,branch in product((0,1,2,0xffff),(0,1,17),(1,2,3)):
        require(m.call(634)==p,"Countdown singleton")
        m.raw(p,h16(timer)+bytes([0x81,rest]))
        m.call(20375,stubs={m.r[11978]:const(branch)},allow=((p,2),(p+3,1)))
        require(m.get(p,4)==h16(timer-1 if timer and branch==2 else 0)+bytes([0x81,0 if timer else rest])
                and len(m.events_of(11978))==int(bool(timer)),"Preserve the remaining count only for code two")
    for obj in (0,ITEMS):
        def build(cpu,a,b,c,d):
            require(b==m.r["symbol"],"Descriptor passed to the resolver")
            m.slot = a
        def resolve(cpu,a,b,c,d):
            require(a==ALT and b==m.slot,"Use the stack key on the active profile")
            return obj
        m.call(20264,stubs={m.r[11785]:build,m.r[21562]:resolve,m.r[18921]:zero})
        require([e[:2] for e in m.events_of(18921)]==([(obj,0)] if obj else []),"Optional control")


def buttons(m,state):
    cells = []
    for k,n in (("widgets",23),("icons",5),("pool",8),("window",4),("addon",2)):
        for j in range(n):
            p = ITEMS+0x200+8*len(cells)
            cells.append((k,j,p))
            m.bind(m.r[k]+j*4,p if state>>j&1 else 0)
    return cells


def hide(m):
    word(m,QUEST+0xc90,0x122)
    for bits,panels in product((0,1,2,5,8,0x555555,0xffffff),range(2)):
        cells = buttons(m,bits)
        m.call(20173,stubs={**m.base_ctrl,m.r[13745]:const(panels)})
        active = {(k,j):p for k,j,p in cells if bits>>j&1}
        desired = [p for (k,j),p in active.items() if k not in ("window","addon")]
        desired.extend(active["window",j] for j in (0,3,2) if ("window",j) in active)
        desired.extend(p for (k,j),p in active.items() if k=="addon")
        require([e[:2] for e in m.events_of(18921)]==[(p,0) for p in desired] and
                [e[2] for e in m.events_of(18936)]==[v for j,v in ((0,27),(3,27),(2,17)) if bits>>j&1],
                "Disable exactly the assigned widgets and order three windows")
        require([(a,c,d)for a,b,c,d in m.events_of(20269)]==[(i,n,0) for i,n in enumerate((5,5,9,7))]
                and len(m.events_of(20319))==len(m.events_of(20334))==panels and
                m.events_of(11129)[0][0]==34,"Four group requests and a low-byte area tail")

def top(m):
    r = m.r
    m.init()
    for live,enabled,paused,frac,tick,group,partner in product(range(2),range(2),range(2),(0,0.75),
                                                 (0.25,1,2.5),(1,5,15),(0,1,3)):
        m.roster(0,group if live else group-1,partner,(0,0))
        byte(m,m.gate,int(enabled))
        # The other region's configuration byte deliberately disagrees.
        byte(m,QUEST+(0x2fb1 if m.region=="jpn" else 0x2f0d),1-enabled)
        m.put(TICK+92,f32(tick))
        m.bind(r["fraction"],int.from_bytes(f32(frac),"little"))
        m.bind(m.row+88,6)
        m.bind(m.row+84,17)
        m.raw(m.hud+0x1aa,bytes(8))
        mask(m,WORK+0x584,44)
        mask(m,BODY+0x236+4*44,0x790)
        stubs = {**m.process,r[1467]:const(paused),r[20173]:zero}
        stubs.pop(r[13734])
        m.call(20102,stubs=stubs,allow=((r["fraction"],4),(m.row+84,8),(m.hud+0x1aa,8),
               (m.hud+0x1be,1),(m.hud+0x1c5,1)))
        active = live and enabled
        special = r[20102]+0x1c0
        amount = frac+(tick if active else 0)
        require(m.get(r["fraction"],4)==f32(amount%1) and m.word(m.row+88)==6+int(amount)
                and m.word(m.row+84)==(17<<8 if active else 17),"Whole counter and separate previous byte")
        require((special in m.trace)==(active and not paused) and
                len(m.events_of(20111))==int(special in m.trace) and len(m.events_of(20173))==int(live and not enabled),
                "Only the admitted route reaches the stock Q17 call")
        require(m.get(m.hud+0x1aa,1)==bytes([active]) and (r["finish"] in m.trace)==bool(active),
                "Selection and final pass")
        sites = [(p,0,m.hud+24+i*2,m.hud+32+i*2) for i,p in enumerate(WHO) if group>>i&1]
        sites.extend((0,p,m.hud+40+i*2,m.hud+44+i*2) for i,p in enumerate(PAIR) if partner>>i&1)
        require(m.events_of(20184)==(sites if active else []),"Paired status cursors for each eligible actor")

def prior(m):
    m.init()
    byte(m,m.gate,1)
    r = m.r
    m.put(TICK+92,f32(0))
    for present,first,second,block,old,aux in product(range(2),range(2),range(2),range(2),range(3),range(3)):
        byte(m,QUEST+90,1-present)
        byte(m,WORK+0x9dc,first)
        byte(m,WORK+0x9de,second)
        m.raw(m.hud+0x1be,bytes([old]))
        m.raw(m.hud+0x1c5,bytes([aux]))
        m.call(20102,stubs={**m.process,r[11741]:const(block)},allow=((r["fraction"],4),(m.row+84,2),
               (m.hud+0x1aa,8),(m.hud+0x1be,1),(m.hud+0x1c5,1)))
        require(len(m.events_of(13808))==int(old!=0) and len(m.events_of(13783))==int(aux==1),
                "Previous notifications have different tests")
        show = present and not block
        require(m.get(m.hud+0x1be,1)==bytes([show*first]) and m.get(m.hud+0x1c5,1)==bytes([show*second]),
                "Publish the next pair from local work")


def expiry(m):
    m.init()
    r = m.r
    byte(m,m.gate,1)
    m.put(TICK+92,f32(1))
    for permitted,initial,veto,hidden in product(range(2),(0,0.5,1,2),range(3),range(3)):
        byte(m,m.hidden,hidden)
        byte(m,MAN+(0xe571 if m.region=="jpn" else 0xdd69),1 if hidden==0 else 0)
        m.raw(m.row+92,bytes([0x68])*26+bytes([veto]))
        m.raw(m.row+96,f32(initial))
        m.call(20102,stubs={**m.process,r[13745]:const(permitted)},allow=((r["fraction"],4),(m.row+84,34),
               (m.hud+0x1aa,8),(m.hud+0x1be,1),(m.hud+0x1c5,1)))
        advance = permitted and initial>0 and veto!=1
        expired = advance and initial<=1
        want = ([int(hidden!=1)] if advance else [])+([0] if expired else [])
        require(m.get(m.row+96,4)==f32(max(0,initial-1) if advance else initial) and
                all([e[0]for e in m.events_of(k)]==want for k in (20319,20334)),"Both request groups and timer")
        for pos,n in ((92,1),(100,1),(102,2),(106,1),(108,2),(112,1),(114,2)):
            require(m.get(m.row+pos,n)==bytes([0 if expired else 0x68])*n,"Clear three pending pairs on expiry")


def survey(images):
    return measure(images,lookup,STARTS,Dispatch,(selectors,partners,rotation,helpers,hide,top,prior,expiry))
