"""From two HUD gating policies and carried rows to the item-bar quantity decision."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,f32,const,zero
from replay_native import ARENA,u32,h16
from weapon_hud_probes import (Weapon,ACT,BODY,WORK,VIEW,ITEMS,TABLE,HANDS,NODES,TICK,TRIGGER,
                                byte,word,mask,node,handle,lookup as weapons)

STARTS = (759,11717,19353,19555,20082,20174,20246,20298,20323)
QUEST = ARENA+0x110000
PARTY = ARENA+0x120000
MARKER = ARENA+0x130000
ROWS = BODY+0x236
OPTIONS = {0xbd,0xbe,0xbf,0xc0,0xc1,0xc2,0xc3,0x313,0x314,0x315,0x36d}
STONES = {0x4d5,0x4d6,0x4d7,0x4d8,0x715,0x716,0x717,0x718,0x6bd}


def lookup(images):
    rows = weapons(images)
    for reg,r in rows.items():
        im = images[reg]
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(20111,0x5c8,20174)])
        targets(im,r,[(20174,n,i) for n,i in ((64,20323),(112,18921),(164,18921),(180,18936),
               (0x130,18884),(0x13c,18872),(0x15c,19353),(0x174,19353),(0x23c,18947),(0x2c0,11717),
               (0x2ec,24318),(0x304,24318),(0x384,20082),(0x3e8,19555),(0x400,19555),
               (0x510,21526),(0x550,11717),(0x5b0,19661),(0x610,20278),(0x654,21526),(0x684,11717),
               (0x6d4,19661),(0x71c,20278),(0x764,11145),(0x7a8,11162),(0x7c0,18891),(0x7dc,18912),
               (0x83c,11722),(0x86c,11715),(0x884,11721),(0x8bc,20323),(0x970,21080),(0x9ac,18912))])
        targets(im,r,[(20323,32,20298),(20323,60,20246),(20323,80,759),(20323,92,759),
                      (20323,104,19092),(19092,60,24319),(20246,28,3558),(20298,64,20115),
                      (19555,20,24314),(19555,248,24318),(20082,84,11717),(20082,128,24318)])
        r.update(bar=val(20174,0x3bc),labels=val(20174,0x3c0),tracks=val(20174,0x3c8),
                 arrows=val(20174,0x3cc),catalog=val(20174,0x3d0),color=val(20174,0x9d4),
                 party=val(20323,176),quest=val(20246,72),rules=val(20298,96))
        require(val(759,8)==r["hud"]==val(20246,68) and val(11717,24)==r["types"]==val(20174,0x3d4)
                and r["profile"]==val(20174,0x9c4) and tail(im,r[20174]+0x924)==r[11162],
                "HUD, item definitions, profile and infinity label")
    return rows

def row(m,j,item,count):
    m.put(ROWS+4*j,h16(item)+h16(count&65535))


class Bar(Weapon):
    def __init__(self,*args):
        super().__init__(*args)
        r = self.r
        self.globals(catalog=VIEW+0x800,quest=QUEST,party=PARTY)
        word(self,PARTY+0xaa8,1)
        word(self,PARTY+0xa98,ACT)
        self.block = r["bar"]
        for p,size in ((self.block,0x300),(r["tracks"],36)):
            if p+size>self.after:
                self.data(max(self.after,p),p+size-max(self.after,p))
        for j in range(5):
            self.bind(self.block+4*j,ITEMS+4*j)
        self.pair(self.block+20,30)
        self.pair(self.block+156,31)
        for j in range(62):
            self.pair(self.block+180+8*j,32+j)
        self.main = self.stubs_for(20323,18921,18936,18884,18872,18947,21526,19661,20278,
                                   11145,11162,18891,18912,11715,11721,24318)

    def record(self,i):
        return self.get(self.r["types"]+20*i,4)

def controls(m):
    r = m.r
    choices = list(struct.iter_unpack("<BBB",m.get(r["rules"],54)))
    require([i for i,_,_ in choices]==list(range(18)),"Eighteen selector inputs")
    for i in (0,1,255):
        require(m.call(759,i)==m.hud,"Direct HUD getter")
    for expected,states in product(range(15),((0,0),(1,0),(0,1),(1,3),(3,1))):
        keys = [i for i,_,j in choices if j==expected]
        results = dict(zip(keys,states))
        def decide(cpu,a,b,c,d):
            return results[a]
        m.put(TABLE,bytes([12])*8)
        m.call(20298,expected,TABLE,TABLE+5,stubs={r[20115]:decide},allow=((TABLE,4),(TABLE+5,1)))
        keep = [i for i in keys if results[i]]
        chosen = keep[-1] if keep else 0
        require(m.word(TABLE)==(results[chosen] if keep else 0) and m.get(TABLE+5,1)==bytes([chosen])
                and [a for a,b,c,d in m.events_of(20115)]==keys,"Last positive selector result")
    for who,flag,mode,second in product((0,ACT),(0,1,2),(0,1,2),(0,1)):
        word(m,WORK+0xe8,flag)
        byte(m,QUEST+100+12,mode)
        byte(m,QUEST+100+11,second)
        require(m.call(20246,who)==int(mode!=1 or flag&1!=0),"Default or supplied actor")
    require([i for i,_,j in choices if j==6]==[7,8],"Two inputs for item control")
    for a,b,own,flags,marker,mode in product(range(5),range(5),range(2),range(2),range(2),range(2)):
        byte(m,QUEST+112,mode)
        word(m,WORK+0xe8,flags)
        m.bind(m.hud+0x1ab,marker)
        def pick(cpu,x,y,z,w):
            return a if x==7 else b
        value = m.call(20323,stubs={r[20115]:pick,r[24319]:const(own)})
        first = (b or a) in (1,2,3)
        hidden = (own and flags or marker) if first else (not mode or flags)
        require(value==int(not hidden) and (r[20246] in m.trace)!=first,"Two gating policies")
    m.bind(m.hud+0x1ab,0)

def indexes(m):
    for key,v in product((0,1,14,15,31,32,46,47,48,0xffffffff),(0,1<<14,1<<15,0x80008001)):
        word(m,BODY+0x3cc,v)
        require(m.call(19353,ACT,key)==int(bool(v & (1<<(key%32)))),"Index aliases every 32 positions")
    m.reset()
    for item in range(0x791):
        for bit in (8,255):
            require(m.call(11717,0,item,bit)==m.record(item)[2]&bit,"Raw item properties")
    examples = {*OPTIONS,*STONES,0,1,8,87,124,0xbc,0xc4,0x312,0x316,0x358,0x36c,0x36e,0x790}
    for item,qty,strict,active in product(sorted(examples),(-1,0,2),range(2),(0,264,271)):
        row(m,11,item,qty)
        kind,_,flags,_ = m.record(item)
        can = (bool(flags&8) and kind!=1) or (active and item in OPTIONS)
        match = qty>0 and (not strict or item not in (0,0x790)) and can
        def check(cpu,a,b,c,d):
            return int(b==active)
        require(m.call(20082,ACT,11,strict,stubs={m.r[24318]:check})==int(match),
                "Visible selection, positive quantity and item properties")


def walk(m):
    m.reset()
    for kind,start,back,item,count,tag in product((0,4,10),(8,9,44,45),range(2),
            (0,8,87,0xbd,0x4d5,0x718,0x790),(-1,0,2),(0,264,271)):
        byte(m,BODY+49,kind)
        m.put(ROWS,bytes(4*46))
        base = 8 if kind==0 else 0
        target = 45 if back and start==base else start-1 if back else base if start==45 else start+1
        row(m,target,item,count)
        row(m,23,8,1)
        group,_,flags,_ = m.record(item)
        allowed = count>0 or item in STONES
        shown = item and (flags&8 and group!=1 or tag and item in OPTIONS)
        found = m.call(19555,ACT,start,back,stubs={m.r[24318]:lambda cpu,a,b,c,d:int(b==tag)})
        require(found==(target if allowed and shown else 23),"Directional neighbor and wrap edge")
    for kind in range(16):
        byte(m,BODY+49,kind)
        m.put(ROWS,bytes(184))
        row(m,4,8,1)
        for back in (0,1):
            expect = 4 if kind in (4,5,6,10,15) else 0
            require(m.call(19555,ACT,30,back,stubs=m.main)==expect,"Forty-six or 38 attempts")

def quantity(m):
    m.reset()
    r = m.r
    m.bind(r["color"],0x12345678)
    stubs = {p:v for p,v in m.main.items() if p not in (r[11715],r[11721])}
    for item,count,other,gate in product((0,1,8,87,0x4d5,0x790),(0,1,2,9,10,11),(-1,0,3),range(2)):
        m.put(ROWS,bytes(184))
        mask(m,WORK+0x584,15)
        row(m,15,item,count)
        if other>=0:
            row(m,8,item,other)
        m.put(MARKER,bytes([int(item==0x790),0,0,3]))
        shown = []
        word(m,node(31)+56,0)
        def text(cpu,a,b,c,d):
            if a==handle(31):
                shown.append(m.get(c,2*d).decode("utf-16-le"))
        m.call(20174,ACT,MARKER,stubs={**stubs,r[18912]:text,r[20323]:const(gate)},allow=((NODES,0x8000),))
        special = item in (0,0x790)
        unlimited = not special and m.record(item)[2]&64!=0
        amount = other if other>=0 else count
        room = m.record(item)[3]-amount
        numeric = not special and not unlimited and amount!=0 and room!=-1 and (room or amount!=1)
        require((r[20174]+0x83c in m.trace)==(not special) and
                (r[11722] in m.trace)==(not special),"Only ordinary IDs reach the Q12 quantity site")
        require(shown==([str(amount)] if numeric else []) and
                m.word(node(31)+56)==(0x12345678 if unlimited or numeric and room==0 else 0xffe6e6e6 if numeric else 0),
                "First matching count, room, color and decimal text")
        requests = [e[:3] for e in m.events_of(11162)]
        want = [(m.block+20,0,86)] if item==0x790 else [(m.block+156,0,88)] if unlimited else []
        require(requests==want and [e[:2]for e in m.events_of(18921)]==
                [(ITEMS,1-gate),(ITEMS+12,1-gate),(ITEMS+16,int(not gate and (unlimited or bool(numeric))))],"Labels and visibility are separate decisions")

def strip(m):
    m.reset()
    r = m.r
    mask(m,WORK+0x584,12)
    for j in (6,7,8):
        m.bind(r["tracks"]+4*j,TRIGGER+8*j)
    for n,phase,active,flags in product(range(1,9),(0,1,9,10),range(2),range(4)):
        byte(m,MARKER+1,phase)
        byte(m,WORK+0x588,active)
        word(m,BODY+0x3cc,flags<<14)
        m.put(ROWS,bytes(184))
        for j in range(n):
            row(m,12+j,8+j,2)
        for i in (50,51):
            m.put(node(32+i)+64,bytes(16))
        def seek(cpu,a,b,c,d):
            selected = 8 if phase==0 else 6 if active else 7
            t = 0 if phase==0 else phase if active else 10-phase
            require(a==TRIGGER+selected*8 and cpu.bits()==f32(t),"Choose a track and a position")
        m.call(20174,ACT,MARKER,stubs={**m.main,r[18884]:seek},allow=((NODES,0x8000),))
        neighbors = [0,n+7 if n>1 else 0,9 if n>2 else 0,n+6 if n>3 else 0,10 if n>4 else 0]
        require([e[2] for e in m.events_of(21526)]==((neighbors if phase else [])+[8]) and
                m.trace.count(r[19555])==(min(4,n-1) if phase else 0)
                and len(m.events_of(18884))==1,"Optional five-cell bank and selected icon")
        highlight = 1 if flags&2 else 0 if flags&1 else -1
        for j in range(2):
            color = 0xff008be9 if j==highlight else 0xffffffff
            require(m.get(node(82+j)+64,16)==(u32(color)*4 if phase==10 else bytes(16)),
                    "Four corners only at the fully advanced phase")


def survey(images):
    return measure(images,lookup,STARTS,Bar,(controls,indexes,walk,quantity,strip))
