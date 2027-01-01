"""Trace motion-effect requests from a loaded MEF to the first resource handoff."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from enemy_parameters import MemberStream
from entry_checks import recover,targets
from native_index import require,records
from replay_native import ARENA,u32,h16
from resource_types import HEAP,INSTANCE,SERVICE,HERE
from stock_flow import REGIONS,decode_arm

FIX = ARENA+0x1C0000
CTX = FIX+0x200
ACTOR = FIX+0x1000
STATE = FIX+0x3000
SESSION = FIX+0x6000
TABLE = FIX+0x8000
POINT = FIX+0x9000


def lookup(images):
    rows = recover(images,{5458:(0,0x148),5459:(0,0x60),5460:(0,0x4C),5461:(0,0x280),
                           5404:(0,0xB4),5403:(0,0x7C),5400:(0,0x7C)})
    for reg,row in rows.items():
        image = images[reg]
        row[5462] = next(int(r["delete"],16) for r in records(HERE/"dispatch.tsv")
                         if r["class_name"]=="rMhMotionEffect" and r["region"]==reg)
        targets(image,row,((5462,4,5463),(5461,0xD8,5458),(5404,0x1A8,5460),
                           (5404,0x400,5400),(5404,0x3CC,5403),(5404,0x3DC,5403),
                           (5404,0x428,21462),(5404,0x294,13386),(5404,0x2C4,4409),
                           (5404,0x484,21453),(5404,0x494,21454),(5404,0x4C4,21427)))
        require(load_word(image,load_word(image,row[5458]+0x148)+4)==row[5459],"Entry destructor")
        pc = row[5400]+0x78
        require(decode_arm(pc,load_word(image,pc))==(row[5403],False),"Effect interval tail")
    return rows


def synthetic(keys):
    data = bytearray(12+72*len(keys))
    struct.pack_into("<4sII",data,0,b"MEF\0",9,len(keys))
    for i,key in enumerate(keys):
        pos = 12+72*i
        struct.pack_into("<BHHHH",data,pos+3,1,key,8,0,3)
        struct.pack_into("<III",data,pos+12,0x204,0xFFFFFFFF,0)
        struct.pack_into("<3f",data,pos+24,1,2,3)
        struct.pack_into("<3f",data,pos+56,1,1,1)
    return bytes(data)


class Effects(MemberStream):
    def __init__(self,image,region,row):
        super().__init__(image,region)
        self.row = row
        self.bind(self.literal(row[5458]+0xC4),HEAP)
        self.bind(self.literal(row[5404]+0x8C),SESSION)
        self.bind(self.literal(row[21462]+0x10),FIX)
        self.put(FIX,u32(FIX+64))
        self.put(FIX+64+56,u32(SERVICE+0x250))
        self.put(CTX+4,u32(ACTOR))
        self.put(ACTOR+0xE28,u32(STATE))
        self.put(ACTOR+0xE30,u32(STATE))
        self.put(CTX+8,u32(INSTANCE))
        self.put(CTX+17,bytes((1,2)))
        self.put(SESSION+0xC90,u32(1))
        self.put(STATE+0x14C,b"\1")
        self.deliveries = []
        self.handlers = {SERVICE+0x250:self.resolve}

    def resolve(self,m,manager,res,key,flag):
        require((manager,res,flag)==(FIX,self.literal(self.row[21462]+32),1),"Resource lookup call")
        self.deliveries.append(key)
        return 0

    def invoke(self,i,*args,stack=(),extra=None):
        self.deliveries.clear()
        return self.run(i,self.row[i],*args,stack=stack,stubs={**self.handlers,**(extra or {})})

    def member(self,data):
        self.create("rMhMotionEffect")
        require((self.reader,self.delete)==(self.row[5461],self.row[5462]),"Class dispatch")
        self.read_member(data)
        n = (len(data)-12)//72
        cap = (n+15)//16*16
        array = self.word(INSTANCE+0x7C)
        require(self.word(INSTANCE+112)==n and self.word(INSTANCE+116)==cap and
                (self.live[array]==cap*4 if n else not array),"MEF instance counters")
        cells = {}
        for i in range(n):
            p = self.word(array+4*i)
            item = data[12+i*72:84+i*72]
            require(self.live[p]==88 and self.get(p+8,72)==item and self.word(self.word(p)+4)==self.row[5459],
                    "MEF row copy and dispatch")
            key = int.from_bytes(item[4:6],"little")
            cells[key] = i
        size = max(cells,default=0)+1
        reverse = self.word(INSTANCE+128)
        require(int.from_bytes(self.get(INSTANCE+132,2),"little")==size and self.live[reverse]==2*size,
                "MEF reverse map size")
        mapping = bytearray(b"\xff\xff"*size)
        for key,i in cells.items():
            mapping[2*key:2*key+2] = h16(i)
        require(self.get(reverse,2*size)==mapping,"MEF reverse map")
        return {k:self.word(array+4*i) for k,i in cells.items()}

    def resource(self,bank,slot):
        p = self.word(self.literal(self.row[21462])+4*bank)
        return self.word(p+slot*4)

    def emit(self,key,arg=0xFFFFFFFF,stubs=None):
        self.invoke(5404,CTX,key,arg,extra=stubs)
        return self.deliveries[:]


KINDS = {1002:(1,8,0,94),1003:(1,8,2,96),1004:(0,0,1,1),
         1006:(1,8,10,104),1011:(1,8,8,102)}


def label(kind,group,variant):
    stem = ("qe" if kind else "cm")+f"{group:03}"
    return f"effect\\efl\\{stem[:2]}\\{stem}\\{stem}_{variant:03}".encode()


def resource_key(m,p):
    key,term,_ = m.get(p,80).partition(b"\0")
    require(term and key.startswith(b"effect\\efl\\"),"Effect member path")
    return key


def loader(m):
    for n in (0,1,15,16,17,35,87):
        keys = [i*3 for i in range(n)]
        lookup = m.member(synthetic(keys))
        for key in set((*keys,0,1,2,27,259,260,65535)):
            require(m.invoke(5460,INSTANCE,key)==lookup.get(key,0),"Missing or present status key")
        m.invoke(5463,INSTANCE,extra=m.services())
        require(not m.live and INSTANCE not in m.freed and not m.word(INSTANCE+0x70)
                and not m.word(INSTANCE+0x80) and m.trace.count(m.row[5459])==n,
                "Inner delete and row ownership")
        m.check_guards(m.size)
    m.create("rMhMotionEffect")
    for k in range(4):
        p = m.allocate(m,HEAP,88,16,0)
        require(m.invoke(5458,p,extra=m.services())==p and m.word(m.word(p)+4)==m.row[5459] and
                m.get(p+12,2)==h16(65535) and m.word(p+20)==0x204 and m.word(p+80) in m.live,
                "Row initialization")
        m.invoke(5459,p,extra=m.services())
        require(not m.live and p==m.freed[-1],"Row release")
    m.close()
    lookup = m.member(synthetic([1002,5,1002,1]))
    require(m.invoke(5460,INSTANCE,1002)==lookup[1002]==m.word(m.word(INSTANCE+124)+8),
            "Last duplicate wins in the synthetic case")
    m.close()


def intervals(m):
    for key in range(26):
        m.put(TABLE,b"".join(struct.pack("<ii",a,b) for a,b in ((1,15),(6,18),(16,22),(-1,26))))
        m.put(POINT,h16(777))
        expected = 777 if key<1 else key+14 if key<6 else key+12 if key<16 else key+6
        accepted = 1<=key<4 or 6<=key<10 or 16<=key<20
        require(m.invoke(5403,CTX,key,TABLE,POINT)==accepted and m.get(POINT,2)==h16(expected),
                "Piecewise mapping with gaps")
    for kind,group in ((1,8),(0,0),(1,255)):
        for i in range(256):
            m.put(POINT,h16(777))
            if group==255:
                expected,allowed = 777,False
            elif kind:
                expected = i+94 if i<40 else i+81
                allowed = i<27 or i==40
            else:
                expected,allowed = i,i<5
            require(m.invoke(5400,CTX,kind,group,i,stack=(POINT,))==allowed and
                    m.get(POINT,2)==h16(expected),"Group and variant")
            if allowed:
                require(m.invoke(21462,FIX+512,kind,expected)==0 and
                        m.deliveries==[m.resource(kind,expected)] and
                        resource_key(m,m.deliveries[0])==label(kind,group,i),"Resource handoff")


def requests(m):
    m.member(synthetic(list(KINDS)))
    for kind,area,key,arg in product((1,2,3),(0,1,255),(*KINDS,999,1001,1033),(0,1,0xFFFFFFFF)):
        m.put(CTX+18,bytes([kind]))
        m.put(STATE+{1:9,2:0x14C,3:39}[kind],bytes([area]))
        got = m.emit(key,arg,stubs={m.row[13386]:lambda *_:0})
        if key in KINDS and area in (1,255):
            k,group,variant,index = KINDS[key]
            require(got==[m.resource(k,index)] and resource_key(m,got[0])==label(k,group,variant),
                    "Status dispatch")
        else:
            require(not got,"Unexpected effect lookup")
    m.close()


def survey(images):
    rows = lookup(images)
    prior = None
    for reg in REGIONS:
        m = Effects(images[reg],reg,rows[reg])
        loader(m)
        intervals(m)
        requests(m)
        actual = {i:n for i,n in m.summary.items() if isinstance(i,int)}
        require(len(actual)==8 and (prior is None or actual==prior),"Motion effect sample count")
        prior = actual
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in prior.items()}
