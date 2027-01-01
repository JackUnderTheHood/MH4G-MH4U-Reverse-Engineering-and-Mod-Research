"""Separate the ammo control from weapon slots, typed item gates and the unsigned message pair."""
from itertools import product
import struct
from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover,targets
from native_index import require
from region_fixture import measure,f32,const,zero
from replay_native import u32,h16
from weapon_hud_probes import (
    Weapon,ACT,BODY,WORK,ITEMS,NODES,HANDS,TABLE,FLAGS,TRIGGER,PANEL,TICK,VIEW,
    byte,word,mask,node,handle,lookup as weapons,
)

STARTS = (4293,4534,11145,11718,19313,19334,19367,19444,19448,19660,20110,20142,20211,20212,20260,20261)


def lookup(images):
    rows = weapons(images)
    local = recover(images,{20142:(0,0x548),20261:(0,0x160)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(local[reg])
        def val(i,n):
            return load_word(im,r[i]+n)
        targets(im,r,[(20142,n,i) for n,i in ((0x154,19620),(0x168,19660),(0x1a0,18957),(0x370,19425),
                (0x3d0,19644),(0x460,11145),(0x4b4,19620),(0x4e4,11722),(0x50c,11162),(0x548,19620),
                (0x578,21080),(0x59c,18891),(0x5b8,18912),(0x5d8,18947),(0x5e4,20110),(0x870,4321),
                (0x934,11718))])
        targets(im,r,[(20177,0x8d0,19660),(20177,0x868,11718),(20110,104,19444),(20110,132,19448),
                      (20110,168,4321),(20110,208,19367),(20110,288,4293),(19367,32,4535),
                      (11145,36,18892),(19444,52,4321),(19444,88,4294),(19448,16,24314),
                      (19448,56,4293),(19448,96,19313),(19448,136,4534),(19448,160,4534),
                      (19448,184,4534),(19448,212,19334),(19448,256,4294),(19448,276,4534),
                      (4293,56,4258),(19313,20,24318),(19334,20,24318),(20260,64,21080),(20260,140,18912),
                      (20261,76,25567),(20261,124,21080),(20261,192,11181),(20261,208,11181),(20261,224,11162)])
        r.update(controls=val(20142,0x828),labels=val(20142,0x830),highlight=val(20142,0x834),
                 colors=val(11718,32),manager=val(20110,0x1a4),errors=val(11145,48),
                 message=val(11145,52),modes=val(19444,156),ordinary=val(4293,248))
        require(val(20142,0x82c)==r["types"]==val(11718,28) and val(19448,304)==val(19444,152)==r["manager"]
                and val(20260,152)==val(20211,84)==val(20212,156)==r["widgets"]
                and r[4534]+16==r[4535] and tail(im,r[20211]+76)==r[20261],"Cross-panel table and mask links")
    return rows

GEAR = BODY+0x1c0
KNOWN = (11,12,16)


def put_gear(m,kind,row=0,flags=0,cls=4):
    byte(m,BODY+49,cls)
    m.put(GEAR,bytes([kind,flags])+h16(row)+bytes(24))


def pair_result(m,i,*args,**kw):
    lo = m.call(i,*args,**kw)
    return lo+(m.uc.reg_read(m.regs[1])<<32)


def bit(v):
    return 1<<v


class Ammo(Weapon):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        for k,size in (("controls",768),("colors",1024),("errors",32),("message",32)):
            if r[k]+size>self.after:
                self.data(max(self.after,r[k]),r[k]+size-max(self.after,r[k]))
        self.bind(r["manager"],VIEW)
        self.bind(r["errors"]+16,FLAGS+0xc0)
        self.bind(r["labels"],VIEW)
        self.bind(r["highlight"],0x12345678)
        for i in range(256):
            self.bind(r["colors"]+i*4,0xc000+i)
        self.standard = {r[4258]:zero}
        self.ordinary = {k:self.word(r["ordinary"]+4*(k-7)) for k in KNOWN}
        self.coats = [self.word(r["modes"]+12*j) for j in range(28)]

    def item(self,k,n=6):
        return self.get(self.r["types"]+20*k,n)

    def row(self,k,i):
        return self.ordinary[k]+40*i

    def ammo(self,k):
        return self.word(self.r["colors"]+4*self.item(k)[5])

def selectors(m):
    m.reset()
    for j in range(64):
        require(pair_result(m,4534,0,j)==bit(j),"Single-bit mask across two registers")
        for key in (j,j^32,64,255):
            require(m.call(19367,ACT,199,bit(j)&0xffffffff,bit(j)>>32,stack=(key,))==int(j==key),
                    "Stack index limited to the 64-bit pair")
    cases = ((19313,129,(7,56,8,448,64,3584,512,28672,4096,1<<20,1<<38)),
             (19334,140,(4,8,16,2,32,128,256)))
    for target,first,bits in cases:
        for n,value in enumerate(bits):
            for idx in (0,19,20):
                mask(m,BODY+0x2fc+2*idx,first+n)
                require(pair_result(m,target,ACT)==(value if idx<20 else 0),"Only the twenty tested keys")
                mask(m,BODY+0x2fc+2*idx,0)
    for choice in product(range(4),repeat=4):
        keys = []
        out = 0
        for j,v in enumerate(choice):
            if v&1:
                keys.append(130+2*j)
            if v&2:
                keys.append(131+2*j)
            if v:
                out |= (1 if v&2 else 7)<<(3+3*j)
        m.put(BODY+0x2fc,b"".join(h16(k) for k in keys).ljust(40,b"\0"))
        require(pair_result(m,19313,ACT)==out,"Narrow selector takes priority over the three-bit group")
    m.put(BODY+0x2fc,bytes(40))
    for k,idx,flag in product((10,*KNOWN,17),range(8),(0,1)):
        put_gear(m,k,idx)
        mask(m,GEAR+(12 if k==16 else 14),idx if k==16 else idx<<8)
        addr = m.r[4293]
        if k not in KNOWN:
            val = 0
        elif flag:
            base = m.word(addr+{11:236,12:240,16:244}[k])
            size = 4 if k==16 else 8
            val = int.from_bytes(m.get(base+idx*size,size),"little")
        else:
            val = int.from_bytes(m.get(m.row(k,idx)+32,8),"little")
        require(pair_result(m,4293,VIEW,GEAR,stubs={m.r[4258]:const(flag)})==val,
                "Three equipment tags, alternate records and a normal field pair")


def combinations(m):
    m.reset()
    for k,idx,kind,mode,aux in product(KNOWN,range(8),(3,4,5,6,10,15),(0,1),(0,1)):
        put_gear(m,k,idx,0,kind)
        for i,a in enumerate((129,139,140)):
            mask(m,BODY+0x2fc+2*i,aux*a)
        raw = int.from_bytes(m.get(m.row(k,idx)+32,8),"little")
        selected = set(m.get(m.row(k,idx)+22,5))-{255}
        require(all(v<64 for v in selected),"Bounded selector indices in the exercised rows")
        if kind==3:
            value = 0
        elif kind==10:
            value = raw|(aux<<2)
        else:
            value = sum(bit(v) for v in selected) if mode else raw|((7|bit(38))*aux)
            if kind!=15:
                value &= ~(7<<35)
        require(pair_result(m,19448,ACT,mode,stubs=m.standard)==value,"Context, kind and alternate mask")
    for k,idx,mode,block in product((11,12),range(10),(0,1),(0,1)):
        put_gear(m,k,idx,8*block)
        slots = [v for v in m.get(m.row(k,idx)+22,5) if v<28]
        require(k!=11 or all(v<28 or v==255 for v in m.get(m.row(k,idx)+22,5)),"Within lookup table controls")
        for wanted in (0,1,15,20):
            answer = next((m.r["modes"]+12*n for n in slots if m.coats[n]==wanted),0)
            expect = answer if k==11 and (not block or mode) else 0
            require(m.call(19444,ACT,wanted,mode,stubs=m.standard)==expect,
                    "Five rows, first match and masked equipment")
    m.reset()

def qualifying(m):
    m.reset()
    for row,kind,blocked,key in product((0,2,6),(3,4,5,6,10,15),(0,1),(*range(17),18,20,35,36,37,255)):
        put_gear(m,11,row,8*blocked,kind)
        slots = set(m.get(m.row(11,row)+22,5))-{255}
        if kind in (4,15):
            passes = key in ((35,36,37) if blocked else slots)
        elif kind in (5,6):
            passes = not blocked and key in {m.coats[v] for v in slots}
        elif kind==10:
            mapping = {2:9,3:10,4:11,5:15,7:12,8:14}
            raw = m.word(m.row(11,row)+32)
            passes = key in mapping and bool(raw&bit(mapping[key]))
        else:
            passes = False
        require(m.call(20110,ACT,key,stubs=m.standard)==int(passes),"Kind-specific row admission")
    for i,k in product(range(46),(1,87,88,124,126,133)):
        mask(m,BODY+0x236+4*i,k)
        require(m.call(19660,ACT,i)==k,"Item selection on the native stride")
    require(m.call(19660,ACT,255)==0,"No selection")
    for i in range(135):
        require(m.call(11718,VIEW,i)==0xc000+m.item(i)[5],"Item palette index")
    for i in (1,87,126):
        m.put(TABLE,u32(123)+u32(654))
        def bind(cpu,a,b,c,d):
            require((a,b,c,d)==(m.r["message"],654,123,FLAGS+0xc0) and (cpu.stack(),cpu.stack(1))==(i,1),
                    "Item message input and fixed flag")
            return i
        require(m.call(11145,TABLE,i,stubs={m.r[18892]:bind})==i,"Forward request status")
    m.reset()


def prepare(m):
    r = m.r
    m.reset()
    put_gear(m,11,6)
    for j in range(6):
        p = r["controls"]+(20 if j in (3,4) else 180)+8*j
        m.pair(p,20+j)
        word(m,handle(20+j)+20,handle(30+j))
        m.put(TABLE+8*j,u32(2 if j in (3,4) else 1)+u32(j))
    return {**m.standard,**m.stubs_for(18947,18957),r[18892]:const(1),r[11162]:const(1),r[18912]:zero}


def select(m,stubs,slot,check=0,actor=ACT):
    m.call(20142,actor,TABLE,slot,stack=(check,),stubs=stubs,
           allow=((node(20),768),(TRIGGER,256)))

def amount(m):
    d = prepare(m)
    r = m.r
    observed = []
    def checkpoint(uc,pc,size,user):
        observed.append((uc.reg_read(m.a.UC_ARM_REG_R10),uc.reg_read(m.regs[0])))
    pc = r[20142]+0x54c
    tag = m.uc.hook_add(m.lib.UC_HOOK_CODE,checkpoint,begin=pc,end=pc)
    try:
        for index,qty,k,link in product((0,5,45),(-2,0,1,7,35,98,99,100),(1,87,88,100,124,126),(0,1)):
            word(m,handle(34)+12,link*TRIGGER)
            byte(m,TRIGGER+18,0)
            m.put(BODY+0x236+index*4,h16(k)+h16(qty&65535))
            m.put(WORK+0x52a,h16(42))
            word(m,node(24)+56,0x87654321)
            observed.clear()
            select(m,d,index)
            val = 30 if k==87 else qty
            desc = m.item(k)
            active = bool(val and desc[0] in (1,4))
            amount = active and k!=124
            symbol = bool(amount and desc[2]&64)
            numeric = amount and not symbol
            require(len(m.events_of(18892))==int(active) and
                    [e[:3] for e in m.events_of(11162)]==([(m.r["controls"]+52,0,88)] if symbol else [])
                    and m.trace.count(r[19620])==1+int(amount)+int(numeric),
                    "Blank, fixed count, message, or direct number")
            events = m.events_of(18912)
            require(len(events)==int(numeric) and
                    observed==([(index,val&0xffffffff)] if numeric else []),"Selected index and signed quantity at return")
            if numeric:
                a,b,c,n = events[0]
                require((a,b,n)==(handle(24),ITEMS+160,len(str(val))) and
                        m.get(c,2*n+2)==(str(val)+"\0").encode("utf-16-le") and r[20142]+0x5b8 in m.trace,
                        "Return register to the selected text handle")
            if amount:
                color = 0x12345678 if val>=desc[3] else 0xff3ed7f3
                require(m.word(node(24)+56)==color,"Threshold and quantity share an item, not a source byte")
            if active and k!=124:
                require(m.word(node(22)+64)==m.ammo(k) and m.word(node(22)+88)&128,
                        "The colored icon survives even when a message replaces digits")
            require(m.get(TRIGGER+18,1)==bytes([3*link]),"Prelinked number update")
        select(m,d,255)
        require(not m.events_of(18912),"No selection cannot publish a number")
        select(m,d,1,actor=0)
        require(not m.events,"Null actor before selection")
    finally:
        m.uc.hook_del(tag)
    word(m,handle(34)+12,0)
    m.reset()


def indicators(m):
    d = prepare(m)
    mask(m,BODY+0x236,88)
    mask(m,BODY+0x238,35)
    byte(m,BODY+0x371,0)
    for kind,match,slot,status,use in product((4,5,10,15),(0,1),(0,1),(0,1),(0,1)):
        byte(m,BODY+49,kind)
        byte(m,WORK+0x51a,1 if match else 0)
        mask(m,WORK+0x51c,1-slot)
        byte(m,WORK+0x57d,1-slot)
        byte(m,WORK+0x526,status)
        mask(m,WORK+0x530,status)
        select(m,d,0,use)
        if kind==10:
            expected = slot
        else:
            expected = match
        if use:
            expected = status if kind==5 else status and expected
        require(bool(m.word(node(21)+88)&128)==bool(expected),"Alternate indicator input")
    put_gear(m,12,3,8,15)
    mask(m,BODY+0x236,116)
    for count in (0,1):
        byte(m,WORK+0x516,count)
        select(m,d,0,1)
        require(m.word(node(20)+88)==128 and m.word(node(21)+88)==128*count and
                m.word(node(25)+64)==0xff17ff2d,"Separate eligibility and special indicator")
    word(m,TABLE+44,65)
    for k in (88,89):
        mask(m,BODY+0x236,k)
        byte(m,WORK+0x51a,255)
        byte(m,BODY+0x371,4)
        for blocked in (0,1):
            word(m,WORK+0xec,blocked<<20)
            word(m,node(25)+64,17)
            select(m,d,0)
            require(m.word(node(25)+64)==17 and m.word(node(21)+88)==128*(1-blocked),
                    "Skip optional member and compare forced highlight with the priority veto")
    m.reset()


def numbers(m):
    m.reset()
    r = m.r
    base = m.base
    stubs = {**m.stubs_for(11181,11162,18912,18947)}
    m.pair(base+0x94,27)
    for val in (-2,0,9,35,99,100,1000):
        m.call(20260,val&0xffffffff,stubs=stubs)
        (a,b,c,n), = m.events_of(18912)
        txt = str(val)[:3]
        require((a,b,n)==(handle(27),ITEMS+172,len(txt)) and m.get(c,2*n+2)==(txt+"\0").encode("utf-16-le"),
                "Signed number and four-byte narrow format buffer")
    for key,x,y in product((117,118,119,120,151,155),(0,7,77,111),(0,2,35,978)):
        a,b = {118:(2,2),119:(3,3),155:(1,2)}.get(key,(1,1))
        m.call(20261,TABLE,x,y,key,stubs=stubs)
        expected = (str(x).zfill(a),str(y).zfill(b))
        require([(i,m.get(p,n*2)) for i,p,n,_ in m.events_of(11181)]==
                [(i,text.encode("utf-16-le")) for i,text in enumerate(expected)]
                and [e[:3] for e in m.events_of(11162)]==[(TABLE,3,key)],"Two replacements before a bank request")
    for flag,a,b in product((0,1,2),(0,1),(0,1)):
        pair = base+(140 if flag else 132)
        m.bind(pair,a*ITEMS)
        m.bind(pair+4,b*HANDS)
        m.call(20211,12,3,flag,stubs=stubs)
        require([e[:3] for e in m.events_of(11162)]==([(pair,3,151)] if a and b else []),
                "Pair and both halves required")
    for active,relative,bound in product((0,1),(0,1),(0,1)):
        m.pair(base+0x234,28)
        m.pair(base+0x6b4,29)
        if not active:
            m.bind(base+0x238,0)
        if not relative:
            m.bind(base+0x6b4,0)
        m.put(node(28),f32(90,91))
        m.put(node(29)+16,f32(0.5,-3))
        word(m,handle(28)+12,bound*TRIGGER)
        byte(m,TRIGGER+18,0)
        m.put(TABLE,h16(65533)+h16(50))
        m.call(20212,TABLE,stubs=stubs,allow=((node(28),8),(TRIGGER+18,1)))
        dest = f32(-3-0.5*relative,50+3*relative) if active else f32(90,91)
        require(m.get(node(28),8)==dest and m.get(TRIGGER+18,1)==bytes([3*bound*active])
                and len(m.events_of(18947))==int(active and not bound),"Signed coordinates relative to the optional node")


def survey(images):
    return measure(images,lookup,STARTS,Ammo,(selectors,combinations,qualifying,amount,indicators,numbers))
