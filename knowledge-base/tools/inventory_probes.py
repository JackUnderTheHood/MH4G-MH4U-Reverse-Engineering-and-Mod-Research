"""Resolve carried IDs, item gates and settlement paths on held synthetic records.
External calls use explicit return fixtures where indicated. The trial never opens a game or a player save.
"""

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, STACK, u32, h16
from stock_flow import REGIONS

SYS = ARENA+0x1000
PLAYER = ARENA+0x10000
BODY = ARENA+0x20000
BAG = BODY+0x236
WORK = ARENA+0x30000
SESSION = ARENA+0x40000
STORE = ARENA+0x50000
ROSTER = ARENA+0x60000
MGR = ARENA+0x70000
ACTOR = ARENA+0x80000
TILE = ARENA+0x90000
MASK = 0xffffffff
TYPES = {0x4d5+k:1+k for k in range(4)}
TYPES.update({0x715+k:1+k for k in range(4)})
TYPES[0x6bd] = 5
SELECT = {0xbd,0xbe,0xbf,0xc2,0xc3,0x313,0x314,0x315,0x36d}
STARTS = (1751,11716,11740,14028,14151,19362,19472,19609,19648,19661,19665,19701,19730,
          19746,19759,19771,
          19793,19908,20169,21731,21772,21800,21824,24323,24328,24347)


def lookup(images):
    sizes = {1751:0x24,14151:0x4c,19472:0xac,19701:0x5c,19730:0xc4,19771:0x24,19793:0x4c,
             11740:0x28,19648:0xb4,19759:0x80,20169:0x9c,21731:0x88,21800:0xb8,
             11716:0x58,14028:0x7c,19362:0x70,19609:0x150,19661:0x1a4,19665:0x7c,
             19746:0x94,19908:0xe8,21772:0x274,24323:0x4c,24328:0x40,24347:0x50}
    found = recover(images,{i:(0,n) for i,n in sizes.items()})
    for reg,r in found.items():
        im = images[reg]
        targets(im,r,((11740,0x10,4486),(19609,0xaa0,19648),(19648,0xc,24319),
                      (19759,0x2c,19110),(19759,0x6c,19749),(19609,0xa88,19759),
                      (20169,0x78,19908),(20169,0xa0,21800),(20169,0x10c,11200),
                      (20169,0x130,21812),(20169,0x16c,11716),(20169,0x18c,11206),
                      (20169,0x1b8,21812),(20169,0x1e0,12243),(20169,0x1ec,11799),
                      (20169,0x2b4,11740),(20169,0x2c0,20376),(20169,0x2e0,21824),
                      (21800,0x50,21731),(21800,0x80,21772),(21800,0xac,21772),
                      (14028,0x10,14151),(14028,0x20,1751),
                      (19472,0x14,24315),(19472,0x40,24318),(19472,0x58,24318),(19472,0x80,24318),
                      (19609,0x1c,19092),(19609,0x50,13976),(19609,0x84,24318),(19609,0xc0,19330),
                      (19609,0xdc,19908),(19609,0xe8,24318),(19609,0x118,24318),(19609,0x1bac,19908),
                      (19609,0xad4,19472),(19609,0xae0,19701),(19609,0x6dc,19472),(19609,0x6e8,19701),
                      (19609,0xaec,24316),(19609,0xbbc,19749),(19609,0x1b6c,24319),
                      (19609,0x1b88,13976),(19609,0x1bd8,19730),(19609,0x1c48,20169),
                      (19701,8,24319),(19701,0x1c,24318),(19701,0x34,3637),(19730,0x5c,19771),
                      (19730,0x84,24319),(19793,0x2c,19338),(19793,0x3c,19338),
                      (19661,0x20,19746),(19661,0xa8,24357),(19661,0xbc,24328),(19661,0xd0,24347),
                      (19661,0x10c,24357),(19661,0x140,24349),(19661,0x178,24323),(19661,0x568,24323),
                      (19661,0x748,19665),(19661,0x78c,19665),(19661,0x870,19665),(19661,0xaa4,19362),
                      (19665,0x44,14028),(19908,0x28,19362),(19908,0x80,21772),(19908,0x90,19362),
                      (19908,0xc0,21772),(19908,0xd0,19362),(19908,0x1d8,19555),(19908,0x1f0,19443),
                      (19908,0x208,24314),(19908,0x244,24314),(19908,0x418,13976),(19908,0x440,13881),
                      (21772,0x27c,21719),(24323,0x184,24318),(24323,0x19c,24318)))
        for a,p,b in ((19472,0xac,19885),(19609,0xbd0,19793),(19609,0x1c68,19338),
                      (19701,0x5c,19523),(19793,0x4c,19651)):
            dst = tail(im,r[a]+p)
            require(r.setdefault(b,dst)==dst,"Tail identity")
        for i,ofs,k in ((19609,0x3d8,"crew"),(19609,0x3e0,"session"),(19908,0x450,"items"),
                        (19908,0x454,"store"),(19908,0x460,"sys"),(14028,0xfc,"mgr"),
                        (19609,0x203c,"short"),(19609,0x2040,"long"),(20169,0x2f4,"queue")):
            r[k] = load_word(im,r[i]+ofs)
        require(r["sys"]==load_word(im,r[20169]+0x2fc) and r["store"]==load_word(im,r[20169]+0x2f8)
                and r["crew"]==load_word(im,r[19759]+0x80) and r["sys"]==load_word(im,r[19701]+0x64)==load_word(im,r[19665]+0x7c)==load_word(im,r[19661]+0x33c) and
                r["items"]==load_word(im,r[21772]+0x288)==load_word(im,r[21719]+0x9c) and
                r["session"]==load_word(im,r[19665]+0x80)==load_word(im,r[19661]+0x338)==
                load_word(im,r[19908]+0x46c) and r["mgr"]==load_word(im,r[19661]+0x330),
                "Global identity")
        for i,ofs,offsets in ((20169,0xc0,[0xd8,0xd8,0x148,0x114,0x2c8,0x160]),
                              (19771,0x24,[0xa8,0x38,0x40,0xa8,0x58]),
                              (24328,0x40,[0x60,0x68,0x60,0x68]+[0x60]*4),
                              (19908,0xe8,[0xfc,0x200,0x200,0x200,0x23c]),
                              (24323,0x4c,[0x1ac]*3+[0x1b4]*2+[0x1ac]*2),
                              (24323,0xc4,[0x17c]*3+[0x1ac]*2+[0x17c])):
            require(all(load_word(im,r[i]+ofs+4*k)==r[i]+p for k,p in enumerate(offsets)),
                    "Item dispatch")
    return found

class Items(Batch):
    def __init__(self,image,region,r):
        super().__init__(image,region)
        self.r = r
        self.phase = SESSION+(0xad22 if region=="jpn" else 0xad24)
        self.save = STORE+(0x58 if region=="jpn" else 0x5c)
        self.history = self.save+0xf220
        self.q = r["queue"]
        page = self.q&~4095
        require(0x100000+len(image)<=page<=self.q<=page+4096-0x164 and page+4096<ARENA,
                "Unexpected request page")
        self.uc.mem_map(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        for name,ptr in (("sys",SYS),("session",SESSION),("crew",ROSTER),("store",STORE),("mgr",MGR)):
            self.bind(r[name],ptr)
        self.put(PLAYER+0xe30,u32(BODY))
        self.put(PLAYER+0xa29c,u32(WORK))
        self.writes = []
        self.uc.hook_add(self.lib.UC_HOOK_MEM_WRITE,self.visit_write)

    def visit_write(self,uc,access,loc,size,value,user):
        if not (STACK-0x2000<=loc and loc+size<=STACK+0x100):
            self.writes.append((loc,size))

    def call(self,i,*args,allow=(),**kw):
        self.writes.clear()
        result = self.run(i,self.r[i],*args,**kw)
        require(all(any(p<=addr<=p+n-width for p,n in allow) for addr,width in self.writes),
                f"Unplanned item write in {i}")
        return result

    def action(self,kind,action):
        self.put(BODY+0x371,bytes([kind])+h16(action))

    def record(self,k):
        return self.get(self.r["items"]+20*k,4)

    def reset(self):
        for base in (WORK,BODY,SYS):
            self.put(base,bytes(0x1000))
        self.put(self.history,bytes(256))


def zero(*args):
    return 0


def gates(m):
    m.reset()
    for item in range(0x791):
        ok = item in (0x30f,0x32c,0x32d,0x32e,0x32f,0x330,0x331,0x6c6)
        require(m.call(11716,0,item)==ok,"Carry ID")
    ids = set(range(8,0x18))|set(range(0x1a,0x1e))|{0x1f,0x22,0x35,0xb1,0xb2,0xc0,0xc1,0xc5,
          0xc6,0xc7,0xfd,0x301,0x302,0x303,0x309,0x6b3,0x6c0,0x6c4,0x6c5,0x6c7}
    for skill in (0,0x108,0x10f,0x107):
        m.put(BODY+0x322,h16(skill))
        for item in range(0x791) if skill==0 else sorted(ids|SELECT|{0,1,7,0x18,0x19,0x790}):
            hit = item in ids or item in SELECT and skill in (0x108,0x10f)
            require(m.call(24323,PLAYER,item)==hit,"Item subset")
    m.reset()
    for action,kind in product(range(0x90),(0,2,4,6,7)):
        m.action(kind,action)
        first = kind==0 and 0x72<=action<=0x77 or kind==4 and action in (0x6b,0x6c)
        h = first or kind==6 and action==0x52
        for option in (0,1):
            reject = h or not option and kind==2 and action==0x15
            require(m.call(19746,PLAYER,option)==reject,"Action masks")
        if kind==6 or action in (0x42,0x6c):
            for i,ofs,group in ((24328,0x238,(0x42,0x44,0x46,0x47,0x48,0x49)),
                                (24347,0x240,range(0x6a,0x6f))):
                for amount in (0,0xffff,1):
                    m.put(WORK+ofs,h16(amount))
                    require(m.call(i,PLAYER)==(amount==1 or kind==6 and action in group),"Status gate")
                m.put(WORK+ofs,h16(0))
    m.reset()
    for item in (8,0xac,0xbd,0xc0,0xc2,0x313,0x36d):
        for skill,lock,active in product((0,0x108,0x10f),(0,0x800),(0,0x4000)):
            m.put(BODY+0x2fc,h16(skill))
            m.put(WORK+0x1f4,u32(lock))
            m.put(WORK+0xf0,u32(active))
            ok = not lock and (item not in SELECT or skill!=0) if item!=0xac else not active
            require(m.call(19661,PLAYER,item)==ok,"Eligibility after alternate gate")
    m.reset()
    for j in range(46):
        m.put(BAG,bytes(46*4))
        m.put(BAG+4*j,h16(0x4d6))
        if j<45:
            m.put(BAG+4*45,h16(0x4d6)+h16(1))
        require(m.call(19362,PLAYER,0x4d6)==j and m.call(19362,PLAYER,0x4d7)==65535 and
                not m.call(19661,PLAYER,0x4d6),"First match with zero count")
    for item,number in TYPES.items():
        for first,second in ((0,0),(number,0),(0,number),(number,number)):
            m.put(WORK+0x2c0,h16(first)+h16(second))
            for count in (-1,0,1):
                m.put(BAG,bytes(46*4))
                if count!=-1:
                    m.put(BAG+4*42,h16(item)+h16(count))
                    require(m.call(19362,PLAYER,item)==42,"Special row")
                for a,b in product((0,1,2,4,8,12,15),(0,1,2)):
                    timers = [float((a>>k)&1) for k in range(4)]
                    if b==1:
                        timers[1] = -1.0
                    if b==2:
                        timers[2] = -1.0
                    m.put(WORK+0x2c8,struct.pack("<4f",*timers))
                    slot = 0 if first else 1
                    ok = count>0 and (not (first or second) or
                                      timers[slot]<=0 and timers[slot+2]<=0)
                    require(m.call(19661,PLAYER,item)==ok,"Wystone eligibility")
    m.reset()

def partners(m):
    m.reset()
    m.put(MGR+0x454,u32(3))
    m.put(MGR+0x3f4,u32(0)+u32(ACTOR)+u32(TILE))
    m.put(TILE+0x4e,[0x15])
    for k in range(3):
        m.put(ACTOR+0x4e,[0x15 if k==1 else 0x14])
        m.put(MGR+0x454,u32(1 if k==2 else 3))
        for who in (0,0x14,0x15,0x16):
            selected = 0 if k==2 else ACTOR if who==(0x15 if k else 0x14) else TILE if who==0x15 else 0
            require(m.call(14151,MGR,who)==selected,"First matching actor")
    require(not m.call(14028,SESSION),"Absent actor")
    m.put(MGR+0x454,u32(3))
    m.put(ACTOR+0x4e,[0x15])
    table = {0x35:1,0x36:2,0x37:3,0x38:4,255:1}
    alt = {0x2b:2,0x2c:4,0x2d:3,0x2e:1,0x2f:3,0x30:1,0x31:2,0x32:4,0x33:4}
    for state in range(256):
        m.put(ACTOR+0xb1,[state])
        active = state in (3,4,5,6,7,8,10)
        require(m.call(1751,ACTOR)==active,"Actor state")
        if state in (0,2,3,8,9,10,11,255):
            for code in range(256):
                m.put(ACTOR+0xb2,[code])
                expect = table.get(code,0 if active else alt.get(code,0))
                require(m.call(14028,SESSION)==expect,"Actor token")
    for area,mode,flag,state,lock,item in product((0,0x13,0x113),(2,3),(0,1),(0x38,0x39),
                                                  (0,1,2),(0x6be,0x6bf)):
        m.put(SYS+0xc8c,u32(area))
        m.put(BODY+9,[mode])
        m.put(BODY+0x473,[flag])
        m.put(ACTOR+0xb2,[state])
        m.put(WORK+0x5a0,[lock])
        remote = area!=0 and mode==3 and flag
        ok = (not remote or state==0x38) and (item!=0x6bf or lock!=1)
        require(m.call(19665,PLAYER,item)==ok and m.trace.count(m.r[14028])==int(remote),
                "Paired gate")
    m.reset()

def modify(m):
    m.reset()
    for length in (0,1,2,3,4,8,23,24,31,32):
        for offset in range(length+1):
            m.put(BAG,bytes((length+1)*4))
            m.put(BAG+4*offset,h16(8))
            require(m.call(21731,STORE,8,BAG,length)==(offset if offset<length else MASK),
                    "Bound on paired scan")
    for page in (0,1,2,7,MASK):
        expected = m.save+(0xcaf4 if page==1 else 0xcb14)
        require(m.call(21824,STORE,m.save,page)==expected,"Pouch address")
    for delta,first,limit,stamp in product((-4,-1,0,1,5,23),(0,1,2,4,10,12),(0,4),(0,1)):
        m.reset()
        cap = limit or m.record(8)[3]
        m.put(BAG+4,h16(8)+h16(first))
        used = BAG+4
        qty = first
        item = 8
        if not first:
            status = 0 if delta>0 else 5
            if delta>0:
                used,qty = BAG,min(cap,delta)
        elif delta>0 and first>=cap:
            status,qty = 3,cap
        elif delta+first<=0:
            status,item,qty = 4,0,0
        else:
            status = 1 if first+delta<=cap else 2
            qty = min(first+delta,cap)
        record = stamp and status<4
        ret = m.call(21772,STORE,8,delta&MASK,BAG,stack=(8,stamp,limit),
                     allow=((used,4),(m.history,4)) if status!=5 else ())
        require(ret==status and m.get(used,4)==h16(item)+h16(qty) and
                m.word(m.history)==(1<<8 if record else 0) and
                m.trace.count(m.r[21719])==int(record),"Delta, cap and history")
    for item in (0,0x790):
        require(m.call(21772,STORE,item,1,BAG,stack=(8,1,0))==7,"Excluded IDs")
    for item,number in TYPES.items():
        for count,delta in product((0,1,2,65535),(-1,-7)):
            m.reset()
            expected = bytearray()
            for k in range(4):
                key = 8 if k==1 else item
                m.put(BAG+32+4*k,h16(key)+h16(count))
                take = key==item if number==5 else number==k+1 and 0<count<0x8000
                expected.extend(h16(key)+h16((count-int(take))&65535))
            res = m.call(21772,STORE,item,delta&MASK,BAG,stack=(8,1,0),allow=((BAG+32,16),))
            require(res==1 and m.get(BAG+32,16)==expected and m.r[21719] not in m.trace,
                    "Special debit follows the regular range")
    for size in (24,32):
        for item,where,delta in product((8,0x57,0x7c),(-1,0,7,8,19,31),(1,-1)):
            m.reset()
            bag = BAG if size==32 else m.save+0xcaf4
            m.put(bag,bytes(160))
            split = item!=8
            cap = m.record(item)[3]
            if where!=-1:
                m.put(bag+4*where,h16(item)+h16(1))
            old = bytearray(m.get(bag,160))
            hit = 8<=where<8+size or split and 0<=where<8
            if hit:
                index = where
                if delta<0:
                    code = 4
                    old[index*4:index*4+4] = bytes(4)
                else:
                    code = 3 if cap==1 else 1
                    old[index*4+2:index*4+4] = h16(min(2,cap))
            elif delta<0:
                code = 5
            else:
                code,index = 0,0 if split and where<0 else 8
                old[index*4:index*4+4] = h16(item)+h16(1)
            bit = m.history+4*(item>>5)
            allow = [(bit,4)] if code<4 else []
            if code!=5:
                allow.append((bag+4*index,4))
            if size==32:
                m.put(BODY+0x31,[0])
                helpers = {m.r[19443]:zero,m.r[19555]:zero}
                if code==0:
                    allow.append((WORK+0x584,2))
                got = m.call(19908,PLAYER,item,delta&MASK,stubs=helpers,allow=allow)
                require(m.trace.count(m.r[19362])==1+m.trace.count(m.r[21772]),"Re-query")
            else:
                got = m.call(21800,STORE,m.save,item,delta&MASK,stack=(1,),allow=allow)
            require(got==code and m.get(bag,160)==old and
                    m.word(bit)==(1<<(item&31) if code<4 else 0),"Paired bags")
    # If an ID exists in both banks, the two callers do not prefer the same bank.
    for size in (24,32):
        m.reset()
        bag = BAG if size==32 else m.save+0xcaf4
        m.put(bag,bytes(184))
        for loc in (0,8):
            m.put(bag+loc*4,h16(0x57)+h16(1))
        pos = 0 if size==32 else 8
        if size==32:
            code = m.call(19908,PLAYER,0x57,MASK,allow=((bag,4),))
        else:
            code = m.call(21800,STORE,m.save,0x57,MASK,stack=(1,),allow=((bag+32,4),))
        require(code==4 and m.word(bag+pos*4)==0 and m.word(bag+(8-pos)*4)==0x10057,
                "Duplicate bank precedence")


def requests(m):
    for slots,unit in product((0,1,7,8,9,24,32,40,41,79),(0,1,5,8,9)):
        expected = (slots+unit-1)//unit if unit else 1
        require(m.call(11740,slots,unit)==expected,"Grid size")
    r = m.r
    q = m.q
    helpers = {r[k]:zero for k in (20376,11799,12243,11200,11206,19443,19555)}
    for mode in (0,1,2,3):
        m.reset()
        m.put(SYS+0x2b,[mode])
        for owner,busy in ((1,0),(0,1),(2,1)):
            m.uc.mem_write(q,h16(1)+h16(owner)+bytes([busy])+bytes(0x15f))
            require(m.call(20169,PLAYER,8,2,1,stack=(1,0),stubs=helpers)==MASK,
                    "Reject a busy request or foreign source")
        m.uc.mem_write(q,bytes(0x164))
        if mode not in (1,2):
            require(m.call(20169,PLAYER,8,2,1,stack=(1,0),allow=((q+0x160,1),))==MASK and
                    m.get(q+0x160,1)==bytes([mode]),"Unsupported destination")
            continue
        bag = BAG if mode==1 else m.save+0xcaf4
        pages = 5 if mode==1 else 4
        size = 32 if mode==1 else 24
        for item,full,flags in product((8,0x30f),(0,1),(0,1,5,9)):
            m.uc.mem_write(q,bytes(0x164))
            m.put(bag,(h16(2)+h16(1) if full else bytes(4))*40)
            bit = m.history+4*(item>>5)
            m.put(bit,u32(0))
            allow = [(q,0x164)]
            if not full:
                allow += [(bag+32,4),(bit,4),(WORK+0x584,2)]
            got = m.call(20169,PLAYER,item,2,flags,stack=(1,0),stubs=helpers,allow=allow)
            need = full and item!=0x30f
            require(got==(5 if full else 0) and m.get(q+4,1)==bytes([need]) and
                    m.get(q+0x160,1)==bytes([mode]) and
                    m.get(bag+32,4)==h16(2 if full else item)+h16(1) and
                    m.word(bit)==(0 if full else 1<<(item&31)),"Request outcome")
            if need:
                require(m.get(q+8,2)==h16(item) and m.get(q+5,1)==bytes([1]) and
                        m.word(q+0x38)==PLAYER and m.word(q+0x40)==bag and m.word(q+0x3c)==bag+32 and
                        m.get(q+0x161,3)==bytes([1,0,size]) and m.get(q+0x155,1)==bytes([pages]) and
                        m.get(q+0x158,2)==h16(8) and r[20376] in m.trace,"Full bag selection")
            else:
                require(r[20376] not in m.trace,"Unexpected selection")
            prompts = [e[1] for e in m.events if e[0] in (r[11206],r[11200])]
            code = 14 if full else 17 if flags&4 else 7 if flags&8 else 11
            require(prompts==([code] if flags&1 and not need else []),"Prompt")
        for filled in (0,1):
            for remainder in (0,1,2):
                m.uc.mem_write(q,bytes(0x164))
                m.put(bag,(h16(2)+h16(1))*40)
                if not filled:
                    m.put(bag+32,h16(8)+h16(10))
                more = {**helpers,r[21812]:lambda *args:remainder}
                allow = ((q,0x164),(bag+32,4),(m.history,4))
                ret = m.call(20169,PLAYER,8,2,1,stack=(1,1),stubs=more,allow=allow)
                require(ret==(6 if mode==2 and remainder!=1 else 5 if filled else 3) and
                        m.trace.count(r[21812])==int(mode==2),"Overflow handoff")
    m.reset()

def settle(m):
    r = m.r
    m.reset()
    for delta,level,skill in product((-5,0,1,4,9,10,11,19,20,21,30,50),(0,3),
                                     (0,0xc0,0xc1,0x114,0x11400c1)):
        m.put(BODY+0x2f8,[level])
        m.put(BODY+0x2fc,u32(skill))
        add = delta
        if delta>0:
            if level==3:
                add += delta//10
            if skill in (0xc0,0x114,0x11400c1):
                add += add//4
            elif skill==0xc1:
                add -= add//4
        m.put(BODY+0x34c,h16(90)+h16(150))
        m.put(BODY+0x35c,h16(99))
        m.call(19472,PLAYER,delta&MASK,stubs={r[19885]:zero})
        require(len(m.events)==1 and m.events[0][1:3]==(PLAYER,add&MASK),"Handed HP")
        hp = min(150,90+add)
        m.call(19472,PLAYER,delta&MASK,allow=((BODY+0x34c,2),(BODY+0x35c,2)))
        require(m.get(BODY+0x34c,2)==h16(hp) and m.get(BODY+0x35c,2)==h16(max(hp,99)),
                "Actual and recoverable HP")
    m.reset()
    for local,skill,seed,cap in product((0,1),(0,0xc7),(*range(24),0xffff),(600,900)):
        m.put(SYS+0x22,h16(seed))
        m.put(BODY+0x33,[1-local])
        m.put(BODY+0x2fc,h16(skill))
        m.put(BODY+0x358,struct.pack("<f",cap))
        m.put(BODY+0x364,bytes(4))
        roll = (max(seed,1)*176)%65363 if local and skill else seed
        bonus = bool(local and skill and roll%3==0)
        writes = [(SYS+0x22,2)] if local and skill else []
        if bonus:
            writes.append((BODY+0x358,4))
            if cap==900:
                writes.append((BODY+0x364,4))
        m.call(19701,PLAYER,allow=writes)
        require(m.get(SYS+0x22,2)==h16(roll) and m.trace.count(r[19523])==bonus and
                m.get(BODY+0x358,4)==struct.pack("<f",min(cap+150*bonus,900)) and
                m.get(BODY+0x364,4)==struct.pack("<f",21600 if bonus and cap==900 else 0),"Bonus")
    m.reset()
    services = {r[k]:zero for k in (19338,19651,19749,19330,20169)}
    for alt in (0,1,0x4000,0x8000,0xc000):
        m.put(WORK+0xf0,u32(alt))
        m.call(19793,PLAYER,stubs=services)
        require([v[:3] for v in m.events]==[(r[19338],PLAYER,0x2ae if alt&0x4000 else 0x207),
                                             (r[19651],PLAYER,0)],"Motion and rate")
    for item,phase,skill,seed in product((8,9,0x18,0x6c0),range(8),(0,0x109),
                                         (0,24,25,26,99,100,124,125,65535)):
        m.reset()
        m.put(BODY+0x34c,h16(90)+h16(150))
        m.put(BAG+32,h16(item)+h16(2))
        m.put(BODY+0x2fc,h16(skill))
        m.put(WORK+0x586,h16(item))
        m.put(WORK+0xbc,h16(seed))
        m.put(m.phase,[phase])
        saved = phase<4 and skill and seed%100<25 and item not in (0x18,0x6c0)
        debit = int(phase<4 and not saved)
        allowed = [(BAG+34,2),(m.history+4*(item>>5),4)] if debit else []
        hp = 90
        if item<=9:
            hp = 120 if item==8 else 140
            allowed.extend(((BODY+0x34c,2),(BODY+0x35c,2)))
        else:
            allowed.append((BODY+0x39c,4))
            if item==0x18:
                allowed.extend(((WORK+0x1f4,4),(WORK+0x224,0x24),(WORK+0x260,1)))
            else:
                allowed.append((WORK+0xec,4))
        m.call(19609,PLAYER,stubs=services,allow=allowed)
        require(m.trace.count(r[19908])==debit and m.get(BAG+34,2)==h16(2-debit) and
                m.get(BODY+0x34c,2)==h16(hp) and m.get(WORK+0xbc,2)==h16(seed) and
                [v[1:] for v in m.events if v[0]==r[19330]]==([(PLAYER,1,0xbd,0)] if saved else []) and
                m.trace.count(r[19793])==1,"Settlement split")
        if item in (0x18,0x6c0):
            require(m.get(BODY+0x39c,4)==struct.pack("<f",1.7 if item==0x18 else 1.5) and
                    m.word(WORK+0xec)==(0 if item==0x18 else 0x8000000),"Final action state")
    m.put(m.phase,[0])
    m.reset()

def resets(m):
    for local,fast in product((0,1),(0,1,2)):
        m.reset()
        m.put(BODY+0x33,[1-local])
        m.put(WORK+0x1f4,u32(MASK))
        m.put(WORK+0x224,bytes([7])*0x40)
        m.call(19648,PLAYER,fast,allow=((WORK+0x224,0x40),(WORK+0x1f4,4)))
        require(m.word(WORK+0x1f4)==(MASK^(0x02200180 if local and not fast else 0)) and
                all(m.get(WORK+p,2)==h16(0) for p in (0x224,0x230,0x238,0x240)) and
                all(m.word(WORK+p)==(0x07070707 if fast else 0) for p in (0x228,0x22c,0x234,0x23c,0x244))
                and m.get(WORK+0x260,1)==bytes([7 if fast else 0]),"Status reset")
    for mode,kind,slot in product(range(6),(-1,0,1,2,3,9),(0,2)):
        m.reset()
        m.put(WORK+0x1e0,bytes([99,mode]))
        m.put(WORK+0x1dc,u32(ACTOR if kind!=-1 else 0))
        m.put(ACTOR+4,u32(kind&255))
        m.put(ACTOR+0x22c,[slot])
        ret = m.call(19771,PLAYER,7,allow=((WORK+0x1dc,6),(WORK+0x1e8,1)))
        linked = mode==4 and kind!=-1 and kind&7 in (1,2)
        next_mode = 0 if mode==1 else 3 if mode==2 or linked and not slot else mode
        keep = kind!=-1 and (mode!=4 or linked)
        require(ret==int(mode in (1,2)) and m.word(WORK+0x1dc)==(ACTOR if keep else 0) and
                m.get(WORK+0x1e0,2)==bytes([0 if linked else 99,next_mode]) and
                m.get(WORK+0x1e8,1)==bytes([7 if mode==2 else 0]),"Actor release")
    for local,active in product((0,1),(0,0x4000000)):
        m.reset()
        m.put(BODY+0x33,[1-local])
        m.put(WORK+0x1f4,u32(7|active))
        m.put(WORK+0x1fc,u32(8|active))
        m.put(WORK+0x1c4,bytes([1])*24)
        m.put(WORK+0x1e1,[2])
        m.call(19730,PLAYER,allow=((WORK+0x1c4,60),(BODY+0x368,4)) if active else ())
        require(m.word(WORK+0x1f4)==7 and m.word(WORK+0x1fc)==8 and
                m.trace.count(m.r[19771])==bool(active) and
                m.get(BODY+0x368,4)==struct.pack("<f",18000 if local and active else 0) and
                m.get(WORK+0x1e9,1)==bytes([int(bool(local and active))]),"Local state reset")
        if active:
            require(m.get(WORK+0x1c4,24)==bytes(2)+bytes([1,1])+bytes(9)+bytes([1])*3+bytes(8),
                    "Reserved neighbors")
    m.reset()
    for seats,block in product(range(6),(0,1)):
        m.put(SYS+0x5a,[block])
        m.put(ROSTER+0xaa8,u32(seats))
        for j,(identity,area) in enumerate(((0,0),(1,1),(2,0),(3,0))):
            who = ACTOR+0x1000*j
            m.put(ROSTER+0xa98+4*j,u32(who))
            m.put(who+0xe30,u32(who))
            m.put(who+9,[area])
            m.put(who+0x33,[identity])
        m.call(19759,PLAYER,17,stubs={m.r[19749]:zero})
        expect = [] if block else [(ACTOR+0x1000*j,17,0) for j in (2,3) if j<seats]
        require([v[1:4] for v in m.events]==expect,"Other eligible seats")
    m.put(ROSTER+0xaa8,u32(0))
    m.reset()


def weighted(m):
    for item,label,n in ((0xf0,"short",6),(0xf1,"long",7)):
        data = m.r[label]
        pairs = [struct.unpack("<HH",m.get(data+4*k,4)) for k in range(n)]
        require(m.get(data+4*n,2)==h16(65535) and sum(w for w,k in pairs)==100 and
                len(set(k for w,k in pairs))==n and all(w>0 for w,k in pairs),"Weighted table")
        expanded = [k for w,k in pairs for _ in range(w)]
        services = {m.r[k]:zero for k in (19338,20169)}
        for seed in (*range(100),100,124,65535):
            m.reset()
            m.put(WORK+0x586,h16(item))
            m.put(WORK+0xbc,h16(seed))
            m.put(WORK+0x590,h16(0x13))
            m.put(BODY+0x2fc,h16(0x109))
            m.put(BAG+32,h16(item)+h16(2))
            m.call(19609,PLAYER,stubs=services,allow=((BAG+34,2),(m.history+4*(item>>5),4)))
            require(m.get(BAG+34,2)==h16(1) and m.trace.count(m.r[19908])==1 and
                    m.events[0]==(m.r[20169],PLAYER,expanded[seed%100],0x13,3) and
                    m.events[1][:3]==(m.r[19338],PLAYER,0x208),"Weighted choice")
        for local,phase in product((0,1),(0,4)):
            m.reset()
            m.put(BODY+0x33,[1-local])
            m.put(m.phase,[phase])
            m.put(WORK+0x586,h16(item))
            m.put(BAG+32,h16(item)+h16(2))
            allowed = ((BAG+34,2),(m.history+4*(item>>5),4)) if local and not phase else ()
            m.call(19609,PLAYER,stubs=services,allow=allowed)
            require(m.trace.count(m.r[19908])==int(bool(allowed)) and
                    m.trace.count(m.r[20169])==int(bool(allowed)),"Delayed debit")
        m.put(m.phase,[0])
        m.reset()


def survey(images):
    starts = lookup(images)
    for reg,r in starts.items():
        m = Items(images[reg],reg,r)
        for test in (gates,partners,modify,requests,settle,resets,weighted):
            test(m)
        require(set(m.summary)==set(STARTS) and min(m.summary.values())>=2,"Inventory coverage")
        if reg=="jpn":
            counts = m.summary
        require(counts==m.summary,"Inventory case counts")
    return {i:(*(starts[reg][i] for reg in REGIONS),counts[i]) for i in STARTS}
