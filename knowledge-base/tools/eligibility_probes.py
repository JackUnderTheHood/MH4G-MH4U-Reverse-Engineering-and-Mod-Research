"""Check defensive gates, event ownership and the native contact collection boundaries."""
from itertools import product

from actor_probes import load_word
from entry_checks import recover, targets
from geometry_probes import Geometry, shape, unpack, lookup as geometry_lookup
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, BASE, u32, h16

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
SERVICE = BASE+0x54

STARTS = (1099,1168,4321,17034,17038,19894,19910,19947,21058,21068,21195,21204)
GEOMETRY = ((11111,11108,11109),(11106,11101,11102),(11107,11104,11105))


def lookup(images):
    starts = recover(images,{17034:(0,0x64),17038:(0,0x13c),19894:(0,0x318),19910:(0x5c,0x88),
                              21204:(0,0x3b4)})
    other = geometry_lookup(images)
    for reg,r in starts.items():
        im = images[reg]
        targets(im,r,((17038,0x58,19947),(19947,0x38,21195),(19910,8,19343),(19910,0xd4,19869),
                      (19910,0x70,21068),(21068,12,1099),(21068,20,1168),
                      (19894,0x90,24318),(19894,0x110,4321),(19894,0x2ec,19309),
                      (21204,0x8c,21196),(21204,0xc8,21197),(21204,0x268,21058),
                      (21204,0x2c8,13582),(21204,0x2f8,14595),(21204,0x3fc,21441),(21204,0x414,4666)))
        targets(im,r,tuple((21204,0x114+a*0x7c+b*0x20,key)
                           for a,row in enumerate(GEOMETRY) for b,key in enumerate(row)))
        r[19948] = load_word(im,r[19910]+0xec)
        r["padding"] = load_word(im,r[19910]+0xf0)
        targets(im,r,((19948,4,19949),))
        for k,i,off in (("actor_tag",19910,0xe4),("zero",19949,0x58),("identity",1099,0x5c),("base",21068,0x74),
                        ("queue",19947,0x204),("global",19894,0x318),("tag",19948,0xcc),
                        ("trigger",21204,0x3b8),("vector",21204,0x3c0),("unit",21204,0x3c4),
                        ("system",21204,0x4d8),("sound",21204,0x4dc),("amount",21204,0x4e0)):
            r[k] = load_word(im,r[i]+off)
        require(r["queue"]==load_word(im,r[21058]+20) and r["vector"]==r["base"] and
                r["unit"]==r["base"]+16,"Shared contact globals")
        r["geometry"] = other[reg]
        require(all(r[k]==other[reg][k] for k in (21196,21197,*sum(GEOMETRY,()))),
                "Geometry disagreement")
    return starts


ANIM = STATE+0x4bc
SERIAL = SYS+0x2030
EVENTS = OWNER+0xa5f8
BANK = OWNER+0xa2a0



class Contact(Fixture):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.image = im
        for key,n in (("zero",16),("identity",64),("base",48)):
            self.data(r[key],n)
        self.globals(queue=SYS,system=OUT,sound=OUT+128,trigger=OUT+256)
        self.uc.mem_write(r["unit"],f32(1,1,1,0))
        self.put(OWNER,u32(VT))
        self.put(VT+0x14c,u32(SERVICE))
        self.put(VT+0xd0,u32(SERVICE+4))
        self.put(OWNER+0xe28,u32(CHILD))
        self.put(OWNER+0xe30,u32(PEER))
        self.put(OWNER+0xa29c,u32(STATE))
        self.put(STATE+176,u32(0))
        self.put(PEER+0x354,f32(150))
        self.put(PEER+0x1c0,bytes([11,128]))

    def guard(self,angle,flags=0,kind=0,mark=16,action=0,valid=0,ready=0,callback=0,check=0):
        self.put(STATE+240,u32(mark))
        self.put(ANIM,h16(flags)+bytes([action,0])+u32(0)+h16(valid&65535))
        self.put(PEER+49,bytes([kind]))
        self.put(PEER+0x2fc,h16(ready)+bytes(38))
        return self.call(19894,OWNER,(0x4000-angle)&65535,
                         stubs={SERVICE:const(callback),SERVICE+4:const(PARAM),self.r[19309]:const(check)})


def gates(m):
    for code,flags in product((0,1,10,11,12,13),(0,128,255)):
        m.put(OUT,bytes([code,flags]))
        result = m.call(4321,0,OUT,128)
        require(result==(int(bool(flags&128)) if code in (11,12) else MASK),"Flag class")
    for i in range(256):
        require(m.guard(0x4000,action=i)==int(i not in (25,26,27,28,29,58,65)),"Rejected action byte")
    for kind,a in product(range(17),(0,0xe38,0xe39,0x4000,0x71c7,0x71c8,0x8e39,0x8e3a,0xf1c6,0xf1c7,65535)):
        accepted = ((kind in (1,4,15) and 0xe39<=a<=0x71c7) or
                    (kind in (0,3,9,14) and not 0x8e3a<=a<=0xf1c6))
        require(m.guard(a,kind=kind)==int(accepted),"Facing gate boundaries")
    for flag,selector,pos,guard in product((0,32,64,96,256),(0,12,101),(149.5,150,161),(0,1)):
        m.put(PEER+0x354,f32(pos))
        m.put(PEER+0x1c0,bytes([11,128*guard]))
        ok = bool(flag&64 and guard and pos>=150 and (not flag&32 or selector) and not flag&256)
        require(m.guard(0,flags=flag,kind=4,ready=selector)==ok,"Conditional guard requirements")
    m.put(PEER+0x354,f32(150))
    for flag,valid,callback in product((0,2,16,256,1024),(-1,0,1),(0,1)):
        require(m.guard(0x4000,mark=flag,valid=valid,callback=callback)
                ==int(valid>=0 and bool(flag&16 or callback)),"State flag and callback")
    for row,selector in product((0,2,7,8,25,36,102,103,104),(0,257)):
        m.put(PEER+0x371,bytes([6])+h16(row))
        result = m.guard(0x4000,mark=0,ready=selector,callback=1)
        require(result==int(row in (0,8,104)),"Skip callback for listed status")
    m.put(PEER+0x371,bytes(3))
    for selector,reported,sub in product((0,257),(0,5,6,133),(0,1,2)):
        m.put(STATE+256,u32(SPEC))
        m.put(SPEC,bytes([reported,0])+h16(sub)+bytes(18)+b"\xff")
        m.put(PARAM,h16(5)+h16(0))
        expected = selector and ((reported&127==5 and not sub) or (reported==133 and sub==2))
        require(m.guard(0x4000,mark=0,ready=selector)==int(bool(expected)),"Alternative row")
    for kind,opening,result in product((0,9,14),(-1,0,1,16),(0,1)):
        m.put(SPEC,bytes([5])+bytes(15)+h16(opening&65535)+h16(8)+h16(3)+b"\xff")
        hit = m.guard(0x4000,kind=kind,mark=0,ready=257,check=result)
        require(hit==int(kind==0 or opening<=0 or result)
                and len(m.events_of(19309))==int(kind!=0),"Conditional window")
        if kind:
            require(m.events_of(19309)[0][:3]==(OWNER,6,0)
                    and m.bits()==f32(opening-3) and m.bits(1)==f32(8),"Window arguments")
    m.put(STATE+256,u32(0))


def construction(m):
    for entry,size in ((1099,200),(1168,48),(21068,0x124),(19910,0xa2a0+0xa10)):
        for marker in (33,119):
            if entry==19910:
                p = OWNER
                m.put(p,bytes([marker])*(size+1))
                m.put(p+0xe30,u32(PEER))
                m.put(PEER+48,bytes([77]))
                m.call(entry,p,stubs={m.r[19343]:const(p),m.r[19869]:zero},
                       allow=((p,4),(BANK-4,0xa14),(PEER+48,1)))
                require(m.word(p)==m.r["actor_tag"] and m.word(BANK-4)==BANK and not m.get(PEER+48,1)[0]
                        and m.trace.count(m.r[19948])==2 and m.trace.count(m.r["padding"])==10,
                        "Player event and vector arrays")
                for q in (EVENTS,EVENTS+152):
                    require(m.word(q)==m.r["tag"] and m.get(q+52,2)==h16(65535)
                            and m.get(q+124,1)==b"\xff","Initialized event")
                require(m.get(EVENTS+304,1)==bytes([marker]) and m.get(p+size,1)==bytes([marker]),
                        "Construction bounds")
                p = BANK+0x6c8
            else:
                p = OUT
                m.put(p,bytes([marker])*(size+1))
                require(m.call(entry,p,allow=((p,size),))==p and m.get(p+size,1)==bytes([marker]),"Child bounds")
            if entry in (1099,21068,19910):
                q = p if entry==1099 else p+8
                require(m.word(q+4)==m.word(q+28)==MASK and m.get(q+72,2)==bytes([0,1])
                        and m.get(q+76,16)==u32(m.r["identity"])*4,"Transform defaults")
            if entry==1168:
                require(m.get(p,48)==bytes([marker])*46+bytes([0,marker]),"Small reset")
            if entry in (21068,19910):
                require(m.get(p+0xd0+46,1)==bytes(1) and m.get(p+0x104,2)==bytes([255,0])
                        and m.get(p+0x114,16)==f32(0,0,0,48),"Contact side defaults")


def ownership(m):
    for n in (1,59998,59999,60000,65535):
        m.put(SERIAL,h16(n))
        expected = n+1 if n<59999 else 0
        require(m.call(21195,SYS,allow=((SERIAL,2),))==expected and m.get(SERIAL,2)==h16(expected),
                "Event serial wrap")
    # Use one blank synthetic source. Only the live destination and owner are examined.
    m.put(PARAM,bytes(64))
    m.put(SERIAL,h16(70))
    m.put(OUT,bytes(160))
    m.put(SPEC,u32(QUEST))
    m.put(OWNER+0x134,u32(STATE))
    m.put(OWNER+0xe28,u32(CHILD))
    m.put(OWNER+0xe30,u32(PEER))
    m.put(PEER+9,bytes([11]))
    m.put(CHILD+0x14c,bytes([21]))
    m.put(OWNER+0x130,bytes([31]))
    m.put(CHILD+39,bytes([41]))
    for kind in range(9):
        m.put(OUT,bytes([11])*152)
        m.call(19947,OUT,kind,OWNER,PARAM,stack=(QUEST,15,19),allow=((OUT,152),(SERIAL,2)))
        key = (11,21,31,41,0,0,0,3,0)[kind]
        require(m.get(OUT+7,2)==bytes([key,15]) and m.word(OUT+12)==OWNER and
                m.get(OUT+16,1)==bytes([kind]) and m.get(OUT+52,2)==h16(71+kind)
                and m.get(OUT+102,2)==bytes([19,kind]) and m.word(OUT+104)==OWNER
                and m.word(OUT+128)==QUEST and m.get(OUT+5,1)==bytes([1]),"Live event owner and key")
    for a,b in product(range(4),range(4)):
        m.put(OWNER+0x138,bytes([a,b]))
        m.put(OUT,bytes(152))
        x = m.call(17038,OWNER,OUT,PARAM,SPEC,stack=(0,15,19),allow=((OUT,152),(SERIAL,2)))
        order = (0,1,3,2)
        require(x==1 and m.get(OUT+103,1)==bytes([order[a]]) and m.get(OUT+124,1)==bytes([order[b]])
                and m.word(OUT+104)==(OWNER if a==3 else STATE) and m.word(OUT+12)==OWNER
                and m.word(OUT+128)==QUEST,"Source and effective owner")
    for ref,table in ((0,SPEC),(PARAM,0),(0,0)):
        require(m.call(17038,OWNER,OUT,ref,table,stack=(0,15,19))==0,"Missing input")
    for tick in (-1,0,.125,1,3):
        m.put(OUT+256,f32(1,3,5,7))
        m.put(PARAM,f32(-2,1,-1,11))
        m.put(SPEC,f32(2,-4,8,17))
        m.singles(tick)
        m.call(17034,OUT,PARAM,SPEC,allow=((OUT+256,12),))
        require(m.get(OUT+256,16)==f32(1-2*tick+tick*tick,3+tick-2*tick*tick,5-tick+4*tick*tick,7),
                "Three-component integration")


def collection(m):
    for cursor,n in product((0,1,18,19,20,21,255),(0,11,65535)):
        row = bytearray([111]*44)
        row[0] = cursor
        m.put(ROSTER+64,bytes(row))
        m.call(21058,ROSTER,n,allow=((ROSTER+64,42),))
        index = cursor if cursor<20 else 0
        row[0] = (index+1)%20
        row[2+2*index:4+2*index] = h16(n)
        require(m.get(ROSTER+64,44)==row,"Twenty-slot contact history")
    g = Geometry(m.image,m.region,m.r["geometry"])
    g.writes = []
    g.uc.hook_add(g.lib.UC_HOOK_MEM_WRITE,lambda *args:Fixture.visit_write(g,*args))
    g.bind(m.r["queue"],SYS)
    for name,target in (("system",CHILD),("sound",CHILD+128),("trigger",CHILD+256)):
        g.bind(m.r[name],target)
    g.put(PARAM,bytes(40)+h16(65535))
    g.put(SPEC,bytes(44)+h16(65535))
    stubs = {**g.capture,**m.stubs_for(13582,14595,21441,4666)}
    def check(a=1,b=1,x=1,slot=0,body=0,mask=0,index=0,cue=0,shift=0):
        left,right = shape(a,0),shape(b,x)
        g.put(OUT,bytes(152))
        g.put(OUT+6,bytes([13,7,31]))
        g.put(OUT+28,u32(slot))
        g.put(OUT+52,h16(761))
        g.put(OUT+56,h16(345))
        g.put(OUT+64,u32(index<<18))
        g.put(OUT+128,u32(PARAM))
        g.put(OUT+149,bytes([8]))
        g.put(ROSTER,bytes(128))
        g.put(ROSTER+8,bytes([mask]))
        g.put(ROSTER+28,u32(body))
        g.put(ROSTER+52,h16(65529))
        g.put(ROSTER+60,u32(SPEC))
        g.put(SPEC+10,h16(0x2000 if cue else 0))
        g.put(SYS+0x2034+32*slot,left)
        g.put(SYS+0x24+32*body,right)
        require(shift in (0,1,2,3),"Pair position")
        if shift&1:
            g.put(OUT+28,u32(slot-1))
            g.put(SYS+0x2034+32*(slot-1),shape(a,12))
            g.put(PARAM+40,bytes(40)+h16(65535))
        if shift&2:
            g.put(ROSTER+28,u32(body-1))
            g.put(SYS+0x24+32*(body-1),shape(b,25))
            g.put(SPEC+44,bytes(44)+h16(65535))
        stubs[m.r[13582]] = lambda m,owner,code,*args:int(code==cue)
        expected = x<2 or (x==2 and (a,b) not in ((2,1),(2,2)))
        if a==b==3:
            expected = x in (.5,1)
        expected = expected and slot<64 and body<256
        pc = m.r[GEOMETRY[a-1][b-1]]
        if expected:
            g.put(STATE,unpack(left))
            g.put(PEER,unpack(right))
            require(g.run("pair",pc,STATE,PEER,QUEST,stubs=g.capture)==1,"Control hit")
            pos = g.get(QUEST,12)
        g.writes.clear()
        g.run(21204,m.r[21204],SYS,OUT,ROSTER,stubs=stubs)
        permitted = [(OUT+6,1),(OUT+32,12),(OUT+149,1),(ROSTER+6,1),(ROSTER+26,2),(ROSTER+32,12),
                     (ROSTER+52,2),(ROSTER+64,1),(ROSTER+66,2),*((q,n) for n,q in g.scratch.items())]
        require(all(any(p<=addr<=p+length-n for p,length in permitted) for addr,n in g.writes),
                "Unplanned collection write")
        require(g.get(ROSTER+6,1)==bytes([expected]),"Contact result")
        if expected:
            special = bool(mask&48)
            inc = m.get(m.r["amount"]+index,1)[0] if special else 345
            require(pc in g.trace and g.get(ROSTER+32,12)==pos and g.get(ROSTER+64,4)==h16(1)+h16(761)
                    and g.get(ROSTER+52,2)==h16((65529+inc)&65535),"Hit coordinates, history and sum")
            require(g.get(OUT+149,1)==bytes([8+special]) and g.get(ROSTER+26,2)==h16(31 if special else 0)
                    and g.get(OUT+32,12)==(pos if special or cue else bytes(12)),"Special return fields")
            calls = [p for p,*_ in g.events]
            require((m.r[21441] in calls)==(m.r[4666] in calls)==bool(cue)
                    and g.get(OUT+6,1)==bytes([0 if cue else 13]),"Paired notification")
            if cue:
                count = 1 if cue==0x5d else 2
                require([b for p,a,b,*_ in g.events if p==m.r[13582]]==[0x5d,0x78][:count]
                        and (m.r[14595] in calls)==(cue in (0x5d,0x78)),"Notification predicate")
        else:
            require(not any(p<q+n and p+k>q for p,k in g.writes for q,n in ((ROSTER,128),(OUT,152))),
                    "Miss footprint")
    for a,b,x in product((1,2,3),(1,2,3),(0,.5,1,1.5,1.999,2,2.001,4)):
        check(a,b,x)
    for mask,index,cue in product((0,8,16,32,48,64),range(8),(0,1)):
        check(mask=mask,index=index,cue=cue,slot=63,body=255)
    check(slot=64)
    check(body=256)
    for cue in (0x5d,0x78):
        check(cue=cue)
    for shift in (0,1,2,3):
        g.put(PARAM+40,h16(65535))
        g.put(SPEC+44,h16(65535))
        check(slot=9,body=13,shift=shift)
    m.summary[21204] += g.summary[21204]


def survey(images):
    return measure(images,lookup,STARTS,Contact,(gates,ownership,collection,construction))
