"""Regional shared item grid, capacity checks and numeric labels. All state is synthetic."""
import struct
from itertools import product
from actor_probes import load_word
from ammo_hud_probes import Ammo,lookup as ammo
from battle_hud_probes import lookup as frame
from binding_probes import tail
from entry_checks import targets
from native_index import require,STRUCTURE,lines
from region_fixture import measure,f32,const,zero
from replay_native import ARENA,u32,h16
from stock_flow import REGIONS,TEXT_END,BASE
from weapon_hud_probes import ACT,BODY,WORK,ITEMS,NODES,HANDS,TABLE,FLAGS,TRIGGER,PANEL,TICK,VIEW
from weapon_hud_probes import byte,word,mask,node,handle

STARTS = (11133,11148,11715,11721,11727,13792,13793,13802,13803,13819,13820,13842,
          13906,13936,13937,20088,20099,21526,21529,21587,25608,26106)
GRID = ARENA+0xe0000
QUEST = ARENA+0xf0000
INPUT = ARENA+0x100000
STAGE = ARENA+0x110000
LIST = ARENA+0x120000
PAIRS = ARENA+0x130000
STORE = ARENA+0x140000


def ordered(im,limit,r,jp,first,entries):
    """Locate senders from a known local-actor query with multiple different followers."""
    def call(p):
        v = load_word(im,p)
        return p+8+(((v&0xffffff)^0x800000)-0x800000)*4 if v>>24==235 else 0
    found = []
    off = 0
    while True:
        end = im.find(b"\xeb",off,limit-BASE)
        if end<0:
            break
        off = end+1
        a = BASE+end-3-first
        if a>=BASE and a%4==0 and a+entries[-1][0]+4<=limit and call(a+first)==r[19092] and all(
                call(a+shift)==r[i] for shift,i in entries):
            found.append(a)
    require(len(found)==1 and (jp is None or jp==found[0]),"Ambiguous item grid sender")
    return found[0]


def lookup(images):
    rows = ammo(images)
    party = frame(images)
    jp = {int(x[0][4:]):int(x[2],16) for x in lines(STRUCTURE,"inventory") if x[0] in ("J12-13792","J12-13793")}
    for reg,limit in zip(REGIONS,TEXT_END):
        r,im = rows[reg],images[reg]
        for k in (19092,18957,18947):
            if k in party[reg]:
                require(r.setdefault(k,party[reg][k])==party[reg][k],"Battle and inventory anchors")
        is_jp = reg=="jpn"
        def sel(a,b):
            return a if is_jp else b
        def val(i,a,b=None):
            return load_word(im,r[i]+(a if b is None else sel(a,b)))
        r[13793] = ordered(im,limit,r,jp[13793] if is_jp else None,sel(68,64),
                          [(sel(108,96),18957),(sel(0x188,0x164),11718),(sel(0x558,0x49c),18912)])
        targets(im,r,[(13793,sel(a,b),i) for a,b,i in (
            (0x7c,0x70,11148),(0xe4,0xc4,26106),(0x140,0x11c,13819),(0x158,0x134,13936),
            (0x174,0x150,13802),(0x1b0,0x18c,11721),(0x1c4,0x1a0,13802),(0x264,0x238,21587),
            (0x344,0x30c,13820),(0x38c,0x32c,13937),(0x3a0,0x340,13803),(0x3ac,0x34c,13803),
            (0x3c8,0x360,11145),(0x454,0x37c,11133),(0x4f8,0x440,25608),(0x59c,0x4dc,11721),
            (0x5d0,0x50c,11715),(0x5f4,0x530,25608),(0x650,0x58c,18912),(0x6a8,0x5d8,25608),
            (0x6d4,0x604,21529),(0x75c,0x684,21526),(0x7a0,0x6c4,4329),(0x9e8,0x8e8,18947))])
        r[13792] = ordered(im,limit,r,jp[13792] if is_jp else None,sel(24,20),
                          [(sel(0x170,0x154),11721)])
        targets(im,r,[(13792,sel(a,b),i) for a,b,i in (
            (0x2c,0x28,13976),(0xbc,0xb8,21158),(0xd0,0xcc,4672),(0x19c,0x180,3643),
            (0x1dc,0x1c0,13842),(0x214,0x1f8,19908),(0x220,0x204,4672),(0x294,0x274,13906),
            (0x2ac,0x28c,4672),(0x2c8,0x2ac,20087),(0x2ec,0x2d8,20088))])
        targets(im,r,[(13842,sel(a,b),i) for a,b,i in ((48,44,11466),(68,64,21562),(92,88,18878),(112,108,18870))])
        targets(im,r,[(13906,32,3643),(13906,112,2497),(13906,sel(212,188),2582),(13906,sel(244,220),2497),
                      (20088,136,20099),(20087,136,20099),(11133,36,18892),(11148,76,18892),
                      (21526,40,11727),(25608,32,21080),(19908,0x28,19362),(19908,0x80,21772),
                      (19908,0x1d8,19555),(19908,0x1f0,19443)])
        r.update(store=val(19908,0x454),keys=val(13792,0x318,0x300),sound=val(13792,0x31c,0x304),session=val(13906,268,244),
                 game=val(13906,272,248)+4,events=val(13906,276,252),colors2=val(21529,64),
                 table=val(11148,96),grid=sel(0xd75e,0xdf66),cx=sel(0xd7ff,0xe007),flags=sel(0xad60,0xad64),
                 phase=val(13792,0x320,0x308),actors=val(13792,0x310,0x2f8))
        require(val(19908,0x460)==r["session"] and val(19908,0x46c)==r["game"]
                and r["actors"]==val(13793,0x35c,0x3f8) and r["keys"]==val(20088,148)==val(20087,148)
                and r["session"]==val(13792,0x32c,0x310) and r["game"]==val(13793,0x364,0x400)
                and val(11721,248)==r["types"]==val(11715,124) and val(11727,12)==r["colors"]
                and val(11133,48)==r["errors"] and val(11148,100)==r["message"]
                and tail(im,r[20099]+108)==r[4672],"Inventory pointers and menu controls")
    return rows

class Chest(Ammo):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(store=STORE,keys=INPUT,sound=STAGE,session=QUEST,game=GRID,events=LIST,actors=LIST+0x40)
        self.cells = GRID+r["grid"]
        self.x = GRID+r["cx"]
        self.y = self.x+1
        self.dirty = self.y+1
        self.base1 = self.y+16
        self.base2 = self.y+24
        self.ctrl = {**self.stubs_for(4672,21158,19908,2497,2582,11466,21562,18878,18870),
                     r[19092]:const(ACT)}
        self.view = {**self.ctrl,**self.stubs_for(18892,18957,18912,18947,11181,11162,4329)}
        if r["table"]>=self.after:
            self.data(r["table"],32)
        for i in range(6):
            self.bind(r["table"]+4*i,VIEW+4*i)
        self.bind(r["errors"]+20,FLAGS+0x100)
        self.empty()

    def empty(self):
        self.put(GRID,bytes(0x10000))
        self.put(INPUT,bytes(0x400))
        self.put(QUEST,bytes(0x100))
        self.put(WORK,bytes(0x1000))
        self.put(BODY,bytes(0x900))
        self.put(NODES,bytes(0x3000))
        byte(self,QUEST+47,3)
        self.ctrl[self.r[19092]] = const(ACT)
        self.view[self.r[19092]] = const(ACT)

    def cursor(self,i,block,have):
        self.put(self.x,bytes((i%8,i//8)))
        for base,mask1 in ((self.base1,block),(self.base2,have)):
            self.put(base,(mask1<<i).to_bytes(8,"little"))

    def row(self,i,item,n):
        self.put(BODY+0x236+4*i,h16(item)+h16(n&65535))

    def frame(self,active=True):
        byte(self,self.dirty,int(active))
        self.call(13793,GRID,stubs=self.view,allow=((self.dirty,1),(self.y+52,2),(NODES,0x3000)))

def slots(m):
    m.empty()
    for i,lock,have in product(range(40),(0,1),(0,1)):
        m.cursor(i,lock,have)
        require(m.call(13802,GRID,i%8,i//8)==m.call(13803,GRID)==m.cells+4*i,
                "Explicit and selected cell pointers agree")
        for direct,current,expected in ((13819,13820,lock),(13936,13937,have)):
            require(m.call(current,GRID)==m.call(direct,GRID,i)==expected and not m.call(direct,GRID,i^1),
                    "Independent first and second masks, adjacent position protected")
    for n in (0,1,8,39,40,41,42):
        m.put(TABLE,bytes(164))
        for i in range(n):
            q = LIST+i*64
            word(m,q+20,q+64 if i+1<n else 0)
        m.call(26106,TABLE,LIST if n else 0,allow=((TABLE,164),))
        require(m.word(TABLE+160)==min(n,40) and [m.word(TABLE+4*j) for j in range(min(n,40))]
                ==[LIST+64*j for j in range(min(n,40))],"Sibling list ends at forty")
    m.put(TABLE,bytes(164))
    for p,nxt,child in ((LIST,LIST+64,LIST+128),(LIST+64,0,0),(LIST+128,0,0)):
        word(m,p+20,nxt)
        word(m,p+32,child)
    m.call(26106,TABLE,LIST,allow=((TABLE,164),))
    require(m.get(TABLE,12)==u32(LIST)+u32(LIST+128)+u32(LIST+64),"Visit child before next sibling")


def capacity(m):
    m.empty()
    for item,expanded,pos,qty,spare in product((1,87,88,124,126),(0,1),(0,7,8,31,32,39,40,45),(1,7,100),(0,1)):
        for i in range(46):
            m.row(i,2,1)
        m.row(pos,item,qty)
        if spare:
            m.row(23,0,0)
        d = m.item(item)
        match = d[0]==1 or (d[0]==4 and item not in (124,125))
        lo,hi = (0 if match else 8),(40 if expanded else 32)
        picked = lo<=pos<hi
        rows = m.call(11721,0,ACT,item,expanded)
        count = m.call(11715,0,ACT,item,expanded)
        flagged = d[2]&64
        expected = (255 if flagged else d[3]-qty) if picked else (d[3] if spare and lo<=23<hi else -1)
        require(rows==expected&0xffffffff and count==((255 if flagged else qty) if pos<(46 if expanded else 32) else 0),
                "Capacity and held amount use different bounds and item classes")
    m.empty()

def cursor(m):
    m.empty()
    r = m.r
    stubs = m.ctrl
    for bitfield,held,idx,wrap in product((0,4,8,12),(0,4,8,12),range(8),(0,1)):
        word(m,INPUT+0x348,bitfield)
        word(m,INPUT+0x35c,held)
        byte(m,m.x,idx)
        flags = bitfield|held
        step = -1 if flags&4 else 1 if flags&8 else 0
        after = (idx+step)%8 if wrap else min(7,max(0,idx+step))
        moved = m.call(20088,m.x,8,wrap,stubs=stubs,allow=((m.x,1),))
        require(m.get(m.x,1)==bytes([after]) and moved==int(idx!=after) and
                [e[:2] for e in m.events_of(4672)]==([(STAGE,4)] if moved else []),"Column edge, repeat, wrap and cue")
    cues = {0:12,1:11,2:1,3:2,4:27,5:4,6:7,11:3,12:6,17:21}
    for key,present in product(range(20),(0,1)):
        m.bind(r["sound"],present*STAGE)
        m.call(20099,key,stubs=stubs)
        require([e[:2] for e in m.events_of(4672)]==([(STAGE,cues[key])] if present and key in cues else []),
                "No cue for unused codes or absent object")
    m.empty()
    for i,flags in product((0,7,18,32,39),range(16)):
        m.cursor(i,0,1)
        byte(m,m.dirty,0)
        word(m,INPUT+0x348,flags)
        dx = -1 if flags&4 else 1 if flags&8 else 0
        dy = -1 if flags&1 else 1 if flags&2 else 0
        accept = m.call(13792,GRID,stubs=stubs,allow=((m.x,3),))
        require(accept==1 and m.get(m.x,3)==bytes(((i%8+dx)%8,(i//8+dy)%5,int(bool(dx or dy))))
                and len(m.events_of(4672))==bool(dx)+bool(dy),"Two cursor helpers and a combined refresh bit")


def route(m):
    m.empty()
    r = m.r
    write = ((m.x,3),(m.cells,160),(m.y+4,12),(GRID+0xad20,1),(WORK+0xe8,4))
    word(m,INPUT+0x348,48)
    for session,phase,hold,actor in product((100,101),(2,3,4,5,6,7),range(4),(0,ACT)):
        m.ctrl[r[19092]] = const(actor)
        word(m,GRID+r["phase"],session)
        byte(m,GRID+0xad20,3)
        shift = 0 if m.region=="jpn" else 2
        byte(m,GRID+0xad24-shift,3 if phase>3 else 5)
        byte(m,GRID+0xad22+shift,phase)
        m.put(m.y+4,b"".join(f32(int(i==hold)) for i in (1,2,3)))
        result = m.call(13792,GRID,stubs=m.ctrl,allow=write)
        admitted = actor and phase not in (4,5,6,7)
        special = admitted and not hold and session==101
        require(result==int(bool(admitted and hold)) and m.get(GRID+0xad20,1)==bytes([4 if special else 3])
                and len(m.events_of(21158))==int(bool(special)) and len(m.events_of(4672))==int(bool(admitted and not hold)),
                "Cancellation takes priority, with its own phase transition")
    m.empty()
    word(m,INPUT+0x348,16)
    m.row(12,88,94)
    for i,used,visible,qty,connected,bypass in product((0,15,31,32,39),(0,1),(0,1),(0,5,6),(0,1),(0,1)):
        m.cursor(i,used,visible)
        addr = m.cells+4*i
        item = 88 if qty else 0
        src = h16(item)+h16(qty)
        m.put(addr,src)
        byte(m,QUEST+93,connected)
        word(m,GRID+r["flags"],bypass<<30)
        word(m,WORK+0xe8,0x1008)
        byte(m,m.dirty,0)
        m.put(m.y+4,bytes(12))
        take = not used and visible and qty==5
        pending = take and connected and not bypass
        local = take and not pending
        require(m.call(13792,GRID,stubs=m.ctrl,allow=write)==1,"Selection return")
        require(m.get(addr,4)==(bytes(4) if local else src) and m.get(m.dirty,1)==bytes([int(take)])
                and m.word(WORK+0xe8)==(8 if local else 0x1008)
                and m.get(m.y+4,12)==f32(1800 if pending else 0,0,30 if local else 0),
                "Cell retention and separate local and deferred timers")
        cue = 9 if local else 3 if not used and visible and qty==6 else None
        require([x[1] for x in m.events_of(4672)]==([] if cue is None else [cue]) and
                [x[:3] for x in m.events_of(19908)]==([(ACT,item,5)] if local else []) and
                len(m.events_of(2582))==int(bool(pending)),"Pouch, refusal and deferred service requests")
    m.empty()

def services(m):
    r = m.r
    m.empty()
    word(m,VIEW+0x1ac,ACT)
    for present,mode in product((0,1),(0,1,2)):
        word(m,m.y+0x84,present*TABLE)
        m.call(13842,GRID,mode,stubs=m.ctrl)
        require([e[0] for e in m.events]==([r[i] for i in (11466,21562,18878,18870)] if present else [])
                and [e[:3] for e in m.events_of(18878)]==([(TABLE,ACT,mode)] if present else []),
                "Optional animation order")
    for connected,override,mode in product((0,1),(0,1),(0,1,2)):
        byte(m,QUEST+93,connected)
        word(m,GRID+r["flags"],override<<30)
        m.call(13906,GRID,mode,3,17,stubs=m.ctrl)
        send = connected and not override
        require(len(m.events_of(2497))==len(m.events_of(2582))==int(send)
                and (not send or m.events_of(2582)[0][2]==24),"Session gate applies before both service calls")
    word(m,TABLE,ITEMS)
    word(m,TABLE+4,HANDS)
    for key in (0,1,5,6,255):
        seen = []
        def capture(cpu,a,b,c,d):
            seen.append((a,b,c,d,cpu.stack(),cpu.stack(1)))
            return 1
        stub = {r[18892]:capture}
        m.call(11148,TABLE,key,28,stubs=stub)
        expected = [(r["message"],HANDS,ITEMS,VIEW+4*key,28,1)] if key<6 else []
        require(seen==expected,"Six message selectors")
        seen.clear()
        m.call(11133,TABLE,key,stubs=stub)
        require(seen==[(r["message"],HANDS,ITEMS,FLAGS+0x100,key,1)],"Second item text path")
    for raw in (None,"","37"," 5","\u00e9","\U0001f600"):
        if raw is not None:
            m.put(TABLE,raw.encode()+b"\0")
        m.put(FLAGS,b"x"*144)
        dest = (raw or "").encode("utf-16-le")+bytes(2)
        require(m.call(25608,FLAGS,TABLE if raw is not None else 0,allow=((FLAGS,136),))==FLAGS and
                m.get(FLAGS,len(dest)+8)==u32(len(raw or ""))+u32(len(dest)//2-1)+dest,
                "Separate scalar and UTF-16 counts or empty descriptor")
    m.empty()


def art(m):
    r = m.r
    for key in range(16):
        m.call(21529,TABLE,VIEW,key,allow=((TABLE,4),))
        require(m.get(TABLE,4)==m.get(r["colors2"]+3*(key if key<10 else 0),3)+bytes([255]),
                "Small color map and fallback")
    for i in range(135):
        require(m.call(11727,VIEW,i)==0xc000+i,"Palette word")
        desc = m.item(i)
        row,col = divmod(desc[4],10)
        for target in (21526,21587):
            large = target==21526
            p = node(15)
            m.put(p,bytes(128))
            word(m,TABLE,0xff123456)
            m.call(target,VIEW,p,i if large else desc[4],TABLE,allow=((p+32,8),(p+48,16)))
            u = 24/256 if large else 16/256
            v = (208+24*row)/512 if large else 16*row/512
            color = m.ammo(i) if large else 0xff123456
            require(m.get(p+32,8)==f32(col*u,v) and m.get(p+48,16)==u32(color)*4,
                    "Two icon pitches and four corners")

def bind(m,i):
    p = PAIRS+8*i
    word(m,m.y+0x48+4*i,p)
    word(m,p,ITEMS+4*i)
    word(m,p+4,handle(i))
    word(m,handle(i)+8,node(i))


def grid(m):
    m.empty()
    for j in range(15):
        bind(m,j)
    root = LIST+0x200
    word(m,handle(0)+32,root)
    for i in range(40):
        p = root+64*i
        word(m,p+8,node(i+32))
        word(m,p+20,p+64 if i<39 else 0)
    word(m,m.base2,0xffffffff)
    word(m,m.base2+4,255)
    for i in range(40):
        m.put(m.cells+4*i,h16(88)+h16(4))
    m.row(9,88,96)
    m.frame(False)
    require(not m.writes and not m.events,"No refresh without a dirty byte")
    for i in range(40):
        x,y = i%8,i//8
        m.put(m.x,bytes([x,y]))
        m.frame()
        require(m.get(node(1),8)==f32(-23-22*x,72-22*y) and len(m.events_of(18947))>=40,
                "Grid cursor position")
        require(all(m.word(node(k+32)+88)&128 for k in range(40)),
                "All forty eligible items acquired visibility")
    m.empty()


def labels(m):
    m.empty()
    for j in range(2,15):
        bind(m,j)
    texts = []
    def text(cpu,a,b,c,d):
        texts.append((a,m.get(c,2*d).decode("utf-16-le")))
    m.view[m.r[18912]] = text
    for lock,present,quantity,held in product((0,1),(0,1),(1,5,10),(0,5,98,None)):
        m.cursor(39,lock,present)
        m.put(m.cells+156,h16(88)+h16(quantity))
        for j in range(46):
            m.row(j,2 if held is None else 0,1)
        if held:
            m.row(12,88,held)
        texts.clear()
        m.frame()
        on = present and not lock
        amount = held or 0
        expected = [(handle(6),f"{quantity:2d}"),(handle(8),f"{amount:2d}")] if on else []
        status = (31 if held is None else 32 if 99-held<quantity else 30) if on else 30
        require(texts==expected and m.get(m.y+52,2)==h16(status) and m.get(m.dirty,1)==bytes(1),
                "Two counts, capacity state and completed refresh")
    m.empty()


def transfer(m):
    r = m.r
    m.empty()
    history = STORE+(0x58 if m.region=="jpn" else 0x5c)+0xf220
    stubs = {**m.ctrl,**m.stubs_for(19443,19555)}
    del stubs[r[19908]]
    for item,where,qty,pending in product((8,88),(None,12),(1,2,3),(0,1)):
        m.empty()
        m.cursor(39,0,1)
        byte(m,QUEST+93,pending)
        word(m,INPUT+0x348,16)
        src = m.cells+156
        m.put(src,h16(item)+h16(qty))
        cap = m.item(item)[3]
        if where is not None:
            m.row(where,item,cap-2)
        m.put(history,bytes(24))
        bag = BODY+0x236
        m.call(13792,GRID,stubs=stubs,allow=((m.dirty,1),(src,4),(m.y+4,12),(WORK+0xe8,4),
            (bag,160),(history,24),(WORK+0x584,2)))
        go = not pending and (where is None or qty<=2)
        slot = where if where is not None else 0 if item==88 else 8
        before = cap-2 if where is not None else 0
        require(m.trace.count(r[19908])==m.trace.count(r[21772])==int(go)
                and m.word(src)==(0 if go else item+(qty<<16))
                and m.word(bag+4*slot)==((item if before or go else 0)+((before+go*qty)<<16))
                and m.word(history+4*(item>>5))==go*(1<<(item&31)),"Selected cell to the actual two-bank writer")
    m.empty()


def survey(images):
    return measure(images,lookup,STARTS,Chest,(slots,capacity,cursor,route,services,art,grid,labels,transfer))
