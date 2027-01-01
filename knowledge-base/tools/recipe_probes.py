"""Recover the native combination tables and compare their consumers in three stock programs."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from bounded_cpu import Batch
from entry_checks import recover, targets
from native_index import require
from replay_native import ARENA, u32, h16
from stock_flow import REGIONS, RODATA, BASE

SAVE = ARENA+0x1000
TEST = ARENA+0x2000
USER = ARENA+0x3000
MODE = ARENA+0x4000
NEG = 0xffffffff
CHECK = (10798,11797,21785)+tuple(range(12505,12515))


def lookup(images):
    found = recover(images,{12505:(0,0xbc),12506:(0,0x28),12507:(0,0x124),12508:(0,0x30c),
                            12509:(0,0x18),12510:(0,0x1c),12511:(0x14,0x18),12512:(0x18,0x20),
                            12514:(0,0x40),11797:(0,0xe0),10798:(0,0xc0),21785:(0,0x38)})
    for g,r in found.items():
        im = images[g]
        r[12513] = r[12514]-0x18
        require(tail(im,r[12513]+0x10)==r[12505] and tail(im,r[12506]+0x20)==r[12508],
                "Recipe tail calls")
        targets(im,r,((12506,8,12505),(12514,0x1c,12505),(12508,0x38,19091),
                      (12508,0x288,11715),(12508,0x2a4,21730),(12508,0x2c4,21888)))
        targets(im,r,((11797,0xa0,12503),(11797,0xcc,12503),(10798,0x30,12505),
                      (10798,0x9c,636),(10798,0xa8,12086),(10798,0xc4,21785),
                      (10798,0xdc,21861),(10798,0x108,12506),(10798,0x114,12510),
                      (10798,0x120,12509),(10798,0x14c,10797),(12503,0x28,12505),
                      (12503,0x54,12508),(12503,0x104,3637),(12503,0x180,3637),
                      (12503,0x13c,19091),(12503,0x150,24318),(12503,0x27c,21746),
                      (12503,0x294,21746),(12503,0x300,21843),(12503,0x354,21843)))
        for callee,sites in [(24318,(0x60,0x78,0x9c,0xb4,0xfc,0x114,0x168,0x190,
                                     0x1a8,0x1c0,0x1e4,0x1fc)),(24315,(0xd8,0x12c,0x144,0x214,0x22c))]:
            targets(im,r,[(12508,p,callee) for p in sites])
        for n,off,key in ((12505,0xbc,"items"),(12505,0xc0,"index"),(12505,0xc8,"recipes"),
                          (12507,0x124,"items"),(12507,0x128,"index"),(12507,0x130,"recipes"),
                          (12513,0x14,"pairs"),(12514,0x40,"pairs"),(12508,0x30c,"base_rates"),
                          (12508,0x310,"player"),(12508,0x31c,"mode"),(12508,0x320,"pouch"),
                          (12508,0x324,"ordered"),(12508,0x328,"save"),(12508,0x32c,"bonus"),
                          (12509,0x18,"quantity"),(12510,0x1c,"lists"),(12511,0x2c,"save"),
                          (12512,0x38,"save")):
            v = load_word(im,r[n]+off)
            require(r.setdefault(key,v)==v,"Inconsistent recipe pointers")
        lo,hi = RODATA[REGIONS.index(g)][1],BASE+len(im)
        require(lo<=r["items"]<r["bonus"]<r["recipes"]<r["index"]<r["pairs"]<hi,
                "Combination data bounds")
    return found


class Recipe(Batch):
    budget = 250000

    def __init__(self,im,reg,r):
        super().__init__(im,reg)
        self.r = r
        self.start = SAVE+(0x58 if reg=="jpn" else 0x5c)+0x11e
        for key,p in (("player",USER),("pouch",USER+0x80),("save",SAVE),("mode",MODE)):
            self.bind(r[key],p)

    def call(self,i,*args,**kw):
        return self.run(i,self.r[i],*args,**kw)

    def data(self):
        r = self.r
        table,groups,pairs = (r[k] for k in ("recipes","index","pairs"))
        require(groups-table==168*8 and pairs-groups==68*4,"Recipe data boundaries")
        found = {}
        active = set()
        for i in range(68):
            a,n,j = struct.unpack("<HBB",self.get(groups+i*4,4))
            require(j==len(found) and n and j+n<=168,"Bucket order")
            for k in range(j,j+n):
                ptr = table+8*k
                b,out,rate,quantity,bit,flags = struct.unpack("<HH4B",self.get(ptr,8))
                require(a<=b and b<0x8000 and (a,b) not in found and rate<6 and quantity<=10,
                        "Recipe row")
                found[a,b] = (ptr,rate,quantity,bit)
                active.update((a,b))
        pair_list = [struct.unpack("<HH",self.get(pairs+4*i,4)) for i in range(168)]
        require(len(found)==168 and set(found)==set(pair_list) and
                {row[-1] for row in found.values()}==set(range(168)) and
                self.word(pairs+168*4)==NEG,"Indirect recipe list or known bit")
        require({i for i in range(max(active)+1) if self.get(r["items"]+i*20+2,1)[0]&32}
                ==active and len(active)==128,"Item flag over the observed span")
        return found,pair_list


def table_cases(m):
    r = m.r
    found,ordered = m.data()
    require(m.call(12509,0)==m.call(12510,0)==m.call(12512,0)==0,"Null row")
    for i,(a,b) in enumerate(ordered):
        ptr,rank,quantity,bit = found[a,b]
        require(m.call(12505,a,b)==m.call(12505,b,a)==ptr,"Symmetric lookup")
        require(m.call(12513,i)==ptr,"Indirect lookup")
        m.put(TEST,b"!"*12)
        require(m.call(12514,i,TEST,TEST+4)==ptr and
                m.get(TEST,12)==h16(a)+b"!!"+h16(b)+b"!"*6,"Pair write extent")
        base = m.get(r["base_rates"]+rank,1)[0]
        require(m.call(12506,b,a,2)==m.call(12508,ptr,2)==base,"UI tail or base rate")
        require(m.call(12509,ptr)==m.get(r["quantity"]+quantity,1)[0] and
                m.call(12510,ptr)==m.get(m.word(r["lists"]+quantity*4),1)[0],"Quantity lookup")
        m.put(m.start-2,b"!!"+bytes(32)+b"!!")
        require(not m.call(12512,ptr),"Unexpected initial discovery")
        m.call(12511,ptr)
        m.call(12511,ptr)
        require(m.call(12512,ptr)==1 and
                m.get(m.start-2,36)==b"!!"+(1<<bit).to_bytes(32,"little")+b"!!","Discovery isolation")
    # Probe missing combinations, including two items that both have the eligibility flag.
    members = sorted({item for pair in found for item in pair})
    for pair in ((0,0),(0,members[0]),(members[-1],members[0]),(members[-1],members[-1])):
        require(tuple(sorted(pair)) not in found and m.call(12505,*pair)==0 and
                m.call(12506,*pair,2)==NEG,"Missing recipe")
    m.bind(r["pairs"],0)
    require(m.call(12513,0)==0,"Missing list row")
    m.put(TEST,b"!"*12)
    require(not m.call(12514,0,TEST,TEST+4) and
            m.get(TEST,12)==bytes(2)+b"!!"+bytes(2)+b"!"*6,"Pair failure")
    for item in (0,1,*members):
        require(m.call(12507,item)==int(item in members),"Ingredient flag and bucket search")


def rates(m):
    r = m.r
    bonus = (0,5,10,20,30,50)
    require(m.get(r["bonus"],6)==bytes(bonus),"Ordered bonuses")
    for flags,kind,key in ((2,24318,0x6b),(2,24318,0x112),(16,24318,0xf0),(16,24318,0x112),
                          (0x40,24315,42),(0x20,24318,5),(0x20,24318,6),(0x20,24315,45),
                          (0x20,24315,21),(0x80,24318,217)):
        for gate in (0,flags):
            m.put(TEST,bytes(7)+bytes([gate]))
            callbacks = {r[19091]:lambda *_:USER,r[11715]:lambda *_:0,
                         r[24318]:lambda *v:int(kind==24318 and v[2]==key),
                         r[24315]:lambda *v:int(kind==24315 and v[2]==key)}
            require(m.call(12508,TEST,0,stubs=callbacks)==(100 if gate else 95),"Rate override")
    m.put(TEST,bytes(8))
    for mode,given in ((3,0),(NEG,0),(0,NEG),(1,NEG)):
        require(m.call(12508,TEST,mode,stubs={r[19091]:lambda *_:0})==given,"No rate")
    for variant,rank,mods,meal,n in product(range(3),(0,4),
            ((),(212,),(213,),(214,),(215,),(277,),(212,215)),((),(12,),(13,),(12,13)),range(6)):
        mode = int(variant==2)
        m.put(MODE+43,bytes([2 if variant==1 else 0]))
        m.put(TEST,bytes(4)+u32(rank))
        probe = (11715,21730,21888)[variant]
        asked = []
        def query(cpu,obj,x,y,z):
            item = y if not variant else x
            i = len(asked)
            require(i<5 and h16(item)==m.get(r["ordered"]+2*i,2),"Item query order")
            asked.append(item)
            return (0 if i<n else NEG) if variant==1 else int(i<n)
        callbacks = {r[19091]:lambda *_:USER,r[24318]:lambda *v:int(v[2] in mods),
                     r[24315]:lambda *v:int(v[2] in meal),r[probe]:query}
        extra = {212:45,213:20,214:-10,215:-20,277:20}.get(next(iter(mods),0),0)
        val = (95 if rank==0 else 55)+extra+20*(12 in meal)+10*(13 in meal)+bonus[n]
        got = m.call(12508,TEST,mode,stubs=callbacks)
        require(got==min(100,val) and len(asked)==min(n+1,5),"Effective rate")
    # A synthetic negative base checks the low clamp without changing the stock tables.
    m.bind(r["base_rates"],0x80808080)
    require(m.call(12508,TEST,2)==55,"Neighboring rank damaged")
    m.put(TEST,bytes(8))
    require(m.call(12508,TEST,2)==0,"Signed low clamp")


def consumers(m):
    r = m.r
    owner = m.start-0x11e
    for flags in (0,64,128,192,63,255):
        m.put(owner+0xf220,u32(flags))
        require(m.call(21785,SAVE,owner)==1200+100*(flags&192).bit_count(),"Box capacity flags")
    m.bind(m.word(r[11797]+0xf0),MODE)
    pair = m.data()[1][0]
    for source,instant,option in product((0,1,2,3,4,255),(0,1),(0,1)):
        m.put(TEST,bytes(4)+h16(pair[0])+h16(pair[1])+h16(33)+h16(55)+
              h16(0)+bytes((source,0,instant))+bytes(32))
        m.put(MODE+0x9d,b"\0")
        def record(cpu,p,x,y,z):
            sp = cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP)
            require((p,x,y,z)==(TEST+18,*pair,source//2) and cpu.get(sp,8)==u32(33)+u32(55),
                    "Transaction arguments")
            require(cpu.uc.reg_read(cpu.a.UC_ARM_REG_LR)==r[11797]+(0xd0 if z else 0xa4),
                    "Transaction return")
            return 91
        m.call(11797,TEST,option,stubs={r[12503]:record})
        require(len(m.events)==(source<4) and m.get(TEST+12,2)==h16(91 if source<4 else 0)
                and m.get(TEST+0x13,1)==b"\1" and m.get(MODE+0x9d,1)==bytes([0 if instant else 7]),
                "Dispatch gating")
        require(m.get(TEST+0x14,8)==struct.pack("<ff",1 if instant else 60,10 if option else 32)
                and m.get(TEST+0x1c,1)==bytes([option]),"Display timing parameters")
        def show(cpu,p,s,item,count):
            sp = cpu.uc.reg_read(cpu.a.UC_ARM_REG_SP)
            active = option or instant
            require((p,s)==(USER,source) and count==(0 if not active or source>3 else
                    9 if source<2 else 11),"Display inventory route")
            require(cpu.word(sp+12)==(88 if active else 0),"Displayed rate argument")
            return 0
        m.call(10798,USER,option,TEST,0,stubs={r[636]:lambda *_:USER,r[12086]:lambda *_:9,
            r[21861]:lambda *_:11,r[10797]:show,r[12506]:lambda *_:88})
        rates = [e for e in m.events if e[0]==r[12506]]
        require([e[1:4] for e in rates]==([(*pair,int(source in (2,3)))] if option or instant else []),
                "Display mode")


def transaction(m):
    r = m.r
    found,ordered = m.data()
    a,b = ordered[0]
    ptr,rank,qty,idx = found[a,b]
    out = int.from_bytes(m.get(ptr+2,2),"little")
    ids = [r[k] for k in (21746,21843)]
    m.put(MODE+43,b"\2")
    for mode,known,rate,roll in product((0,1),(0,1),(0,1,50,99,100),(0,1,49,50,98,99,100,999)):
        m.put(m.start,(known<<idx).to_bytes(32,"little"))
        m.put(TEST,b"\x55"*4)
        def effective(cpu,p,k,y,z):
            require((p,k)==(ptr,mode),"Resolved recipe and mode")
            return rate
        got = m.call(12503,TEST,a,b,mode,stack=(65535,65535),
                     stubs={r[12508]:effective,r[3637]:lambda *_:roll,r[19091]:lambda *_:USER,
                            r[24318]:lambda *_:1,ids[0]:lambda *_:0,ids[1]:lambda *_:0})
        success = not known or roll%100<rate
        delta = [e for e in m.events if e[0] in ids]
        require(got==(out if success else NEG) and m.get(TEST,4)==
                bytes([m.get(r["quantity"]+qty,1)[0] if success else 0,85,85,85]),"Result gate")
        require([e[2 if mode else 3] for e in delta]==[a,b] and all(e[0]==ids[mode] for e in delta),
                "Both material debit requests")


def quantities(m):
    """Interrogate every observed quantity group across one complete remainder cycle."""
    r = m.r
    found,ordered = m.data()
    groups = {}
    for pair in ordered:
        groups.setdefault(found[pair][2],pair)
    require(len(groups)==8,"Unexpected active quantity groups")
    m.put(MODE+43,b"\2")
    m.put(m.start,bytes(32))
    for key,(a,b) in groups.items():
        loc = m.word(r["lists"]+4*key)
        minimum = m.get(loc,1)[0]
        bins = []
        for i in range(1,8):
            n = m.get(loc+i,1)[0]
            require(n and n+len(bins)<=100,"Quantity weight overflow")
            bins.extend([minimum+i-1]*n)
            if len(bins)==100:
                break
        require(len(bins)==100 and max(bins)==m.get(r["quantity"]+key,1)[0],"Quantity endpoints")
        for roll,expected in enumerate(bins):
            draws = iter((0,roll))
            m.put(TEST,b"\xff"*4)
            m.call(12503,TEST,a,b,0,stack=(65535,65535),
                   stubs={r[12508]:lambda *_:100,r[3637]:lambda *_:next(draws),
                          r[19091]:lambda *_:USER,r[24318]:lambda *_:0,r[21746]:lambda *_:0})
            require(m.get(TEST,4)==bytes([expected,255,255,255]) and
                    sum(e[0]==r[3637] for e in m.events)==2,"Weighted quantity")


def survey(images):
    found = lookup(images)
    results = []
    for g,r in found.items():
        m = Recipe(images[g],g,r)
        consumers(m)
        transaction(m)
        quantities(m)
        table_cases(m)
        rates(m)
        results.append(m.summary)
    require(results[0]==results[1]==results[2],"Unequal table coverage")
    return {k:(*(found[g][k] for g in REGIONS),results[0][k]) for k in CHECK}
