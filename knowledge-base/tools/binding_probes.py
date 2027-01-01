"""Check the two motion-effect handles on a monster and the four retained requests."""
from __future__ import annotations

from itertools import product
import struct

from actor_probes import load_word
from bounded_cpu import Batch
from entry_checks import recover,targets
from monster_probes import MAN,S,O,RESULT,WORK,SERVICE,FETCH,lookup as programs
from native_index import require,ROOT,records
from replay_native import u32,h16,ARENA
from stock_flow import REGIONS,BASE,decode_arm

CTX = O+0xC78
PRIMARY = ARENA+0x40000
SECOND = ARENA+0x80000
SESSION = ARENA+0xC0000
SLOTS = SESSION+1024
ACTIVE = SLOTS+4096
CLOCK = SLOTS+8192


def tail(im,pc):
    addr,call = decode_arm(pc,load_word(im,pc))
    require(not call,"Expected a tail branch")
    return addr


def lookup(images):
    rows = programs(images)
    extra = recover(images,{5402:(0,28),5405:(0,52),5406:(0,0x178),5409:(0,0x11C),5460:(0,0x4C)})
    for reg,r in rows.items():
        im = images[reg]
        r.update(extra[reg])
        targets(im,r,((16112,0x200,5402),(16112,0x218,5405),(5405,24,21153),
                      (5406,0x160,5409),(5409,56,5460)))
        r[21152] = tail(im,r[5405]+56)
        r["ref"] = tail(im,r[21152]+12)
        r["refresh"] = tail(im,r[5406]+0x178)
        r[5410] = tail(im,r[5409]+0x11C)
        targets(im,r,(("refresh",0x6C,22233),("refresh",0xEC,5460),("refresh",0x108,5410)))
        require(load_word(im,r[21152]+16)==load_word(im,r[21153]+24)==load_word(im,r[13398]+0x334)
                and load_word(im,r[5406]+0x180)==load_word(im,r[5409]+0x134),"Disagreeing services")
    return rows


def handles(image,row,i):
    # +0x14 points to two names, independently optional.
    def read(pc):
        require(BASE<=pc<=BASE+len(image)-4,"Invalid bundle")
        return load_word(image,pc)
    index = read(row[13398]+0x330)
    entry = read(read(index+4*i)+20)
    return (read(entry),read(entry+4)) if entry else (0,0)


class Context(Batch):
    def __init__(self,image,reg,row):
        super().__init__(image,reg)
        self.im = image
        self.row = row
        self.reg = reg
        def literal(i,delta):
            return load_word(image,row[i]+delta)
        self.descriptor = literal(13398,0x348)
        require([int(r["descriptor"],16) for r in records(ROOT/"formats/dispatch.tsv")
                 if r["region"]==reg and r["class_name"]=="rMhMotionEffect"]==[self.descriptor],"MEF type")
        for addr,p in ((literal(13398,0x334),SERVICE),(literal(13398,0x350),WORK),
                       (literal(16112,0x314),MAN),(literal(16112,0x338),0),
                       (literal(5406,0x180),SESSION),(literal("refresh",0x124),CLOCK)):
            self.bind(addr,p)
        self.put(CLOCK+92,struct.pack("<f",1))
        self.put(SERVICE,u32(SERVICE+256))
        self.put(SERVICE+312,u32(FETCH))
        self.put(SERVICE+328,u32(FETCH+4))
        self.put(O+0xE28,u32(S))
        self.put(O+4,u32(1))
        self.put(SESSION+0xC90,u32(2))
        self.put(S+0x14C,b"\2")
        self.put(O+0x338,u32(SLOTS))
        self.fetches = []
        self.handlers = {FETCH:self.fetch,FETCH+4:self.release}

    def invoke(self,i,*args,more=None):
        return self.run(i,self.row[i],*args,stubs={**self.handlers,**(more or {})})

    def fetch(self,cpu,service,kind,name,mode):
        require(service==SERVICE and mode==1,"Lookup")
        if kind!=self.descriptor:
            return 0
        self.fetches.append(name)
        return self.supply.get(name,0)

    def release(self,cpu,manager,handle,*_):
        require(manager==SERVICE and handle in (PRIMARY,SECOND),"Release service")
        self.releases.append(handle)
        return 0

    def bind_species(self,i,available=True):
        self.fetches.clear()
        self.releases = []
        a,b = handles(self.im,self.row,i)
        self.supply = {k:p for k,p in ((a,PRIMARY),(b,SECOND)) if k and available}
        self.put(MAN,bytes(0x1500))
        self.put(CTX,bytes(144))
        self.put(S+0x1C0,bytes([i]))
        self.put(PRIMARY+72,u32(1))
        self.put(SECOND+72,u32(1))
        require(self.invoke(13398,MAN,RESULT,i)==1 and self.fetches==[k for k in (a,b) if k],"MEF service")
        expected = b"".join(u32(self.supply.get(k,0)) for k in (a,b))
        require(self.get(RESULT+68,8)==expected and not self.get(RESULT+80,16).strip(b"\0"),"Manager slot")
        self.invoke(16112,O)
        require(self.get(CTX+4,12)==u32(O)+expected and self.get(CTX+18,1)==b"\2" and
                all(self.word(p+72)==1+int(p in self.supply.values()) for p in (PRIMARY,SECOND)) and
                not self.releases,"MEF publication")
        return a,b

    def clear(self):
        self.releases = []
        before = [self.word(CTX+8+4*i) for i in range(2)]
        for i in range(2):
            self.invoke(5405,CTX,0,i)
        require(self.releases==[p for p in before if p] and self.get(CTX+8,8)==bytes(8),"Release both slots")


def bindings(m):
    for owner,kind in product((0,O),(0,1,2,3,255,256)):
        m.put(CTX,bytes([119])*32)
        m.invoke(5402,CTX,owner,kind)
        require((m.word(CTX+4),m.get(CTX+18,1))==((O,bytes([kind&255])) if owner else (0x77777777,b"w")),
                "Attach or leave unchanged")
    for key,available in product(range(1,124),(0,1)):
        m.bind_species(key,available)
        m.clear()
    for before in (0,1,2,255,0xFFFFFFFE):
        m.put(PRIMARY+72,u32(before))
        m.invoke(21152,PRIMARY)
        require(m.word(PRIMARY+72)==before+1,"Resource retain")
        m.releases = []
        m.invoke(21153,PRIMARY)
        require(m.releases==[PRIMARY],"Resource forwarding")
    for i,first,second in product((0,1),(0,PRIMARY,SECOND),(0,PRIMARY,SECOND)):
        m.releases = []
        m.put(CTX+8,bytes(8))
        m.put(CTX+8+i*4,u32(first))
        m.put(PRIMARY+72,u32(5))
        m.put(SECOND+72,u32(5))
        m.invoke(5405,CTX,second,i)
        require(m.releases==([first] if first else []) and m.word(CTX+8+4*i)==second and
                all(m.word(p+72)==5+(p==second) for p in (PRIMARY,SECOND)),"Swap order and identity")
        if first and second:
            require(m.trace.index(m.row[21153])<m.trace.index(m.row[21152]),"Release before retain")
        require(m.run("get",m.row[5402]+16,CTX,i)==second,"Second entry within the owner span")

def populate(m,handle,items):
    """Construct the tested live view with the original row at +8 and a checked reverse map."""
    size = max(items,default=0)+1
    require(0<len(items)<=128 and size<=32767,"Handle length")
    ids = handle+0x8000
    cells = handle+256
    m.put(handle+112,u32(len(items)))
    m.put(handle+124,u32(cells)+u32(ids)+h16(size))
    m.put(ids,b"\xff\xff"*size)
    loc = {}
    for i,(k,item) in enumerate(items.items()):
        ptr = handle+1024+96*i
        require(len(item)==72 and int.from_bytes(item[4:6],"little")==k,"Request ID")
        m.put(ptr+8,item)
        m.put(ids+2*k,h16(i))
        m.put(cells+4*i,u32(ptr))
        loc[k] = ptr+8
    return loc


def prepare(m):
    m.put(CTX,bytes(144))
    m.put(CTX+4,u32(O))
    m.put(CTX+18,b"\2")
    m.put(CTX+0x4C,b"\xff"*16)
    m.put(SESSION+43,b"\0")


def track(m):
    # Deliberately place the same key in both tables. Only one row may reach the sink.
    prepare(m)
    m.put(CTX+8,u32(PRIMARY)+u32(SECOND))
    ids = (0,1,1999,2000,2001,8999,9000,9001)
    def item(k,f=0):
        return bytes([f,0,0,0])+h16(k)+bytes(66)
    cells = [populate(m,p,{k:item(k) for k in ids}) for p in (PRIMARY,SECOND)]
    def emit(*_):
        return 0
    def trial(key,i=3):
        m.put(CTX+0x70,bytes(4))
        m.invoke(5409,CTX,i,key,more={m.row[5410]:emit})
        return [(a,b) for pc,owner,a,b,c in m.events if pc==m.row[5410] and owner==CTX]
    for k in ids:
        target = cells[2000<=k<9000][k]
        for gate,kind,mask in product((0,3),(1,2,4),(0,8)):
            m.put(target,bytes([gate]))
            m.put(CTX+18,bytes([kind]))
            m.put(CTX+36,u32(8))
            m.put(CTX+44,u32(8))
            m.put(CTX+48,u32(mask))
            good = gate==0 or kind==4 or mask!=0
            require(trial(k)==([(target,k)] if good else []) and m.word(CTX+36)==(8 if good else 0),
                    "Bank selection and class gate")
        m.put(target,b"\0")
    for i,mode,kind,instance in product(range(4),(0,2),(1,2),(0,ACTIVE)):
        m.put(SESSION+43,bytes([mode]))
        m.put(CTX+18,bytes([kind]))
        m.put(CTX+44,u32(0))
        m.put(CTX+0x4C,b"\xff"*16)
        m.put(CTX+0x4C+4*i,u32(2001))
        m.put(CTX+0x74+4*i,u32(instance))
        retry = mode==2 and kind==1 and not instance
        require(trial(2001)==([(cells[1][2001],2001)] if retry else []) and
                m.get(CTX+0x70,4)==u32(1<<(8*i)) and m.word(CTX+44)==8*retry,"Retained key and retry")
    require(not trial(1100),"Missing request key")


def cycles(m):
    row = m.row
    def observe(*_):
        return 0
    sinks = {row[k]:observe for k in (5409,5410,22233)}
    for kind,mode,start,count in product((1,2,3,4),(0,2),(0,1,7,16,29),(1,2,4,20,32)):
        prepare(m)
        m.put(SESSION+43,bytes([mode]))
        m.put(CTX+18,bytes((kind,0,start,count)))
        m.put(CTX+36,b"\xff"*4)
        ids = (200,201,1100,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16)+tuple(range(100,114))
        m.put(SLOTS,b"".join(h16(i) for i in ids))
        m.invoke(5406,CTX,more=sinks)
        end = min(start+count-1,{1:8,2:16,3:8,4:31}[kind])
        wanted = [(j,ids[j]) for j in range(start,end+1) if end>0 and
                  not (kind==1 and mode!=2 and ids[j] in (200,201) or kind==2 and ids[j]==1100)]
        calls = [(i,key) for pc,ctx,i,key,_ in m.events if pc==row[5409] and ctx==CTX]
        require(calls==wanted and m.get(CTX+17,1)==bytes([int(not (kind==2 and start<=2<=end))]),
                "Motion lane limit and special keys")
    for flags,old in product(range(8),range(8)):
        prepare(m)
        m.put(O+4,u32(flags))
        m.put(ACTIVE+4,u32(old))
        m.put(CTX+0x74,u32(ACTIVE)*4)
        m.invoke(5406,CTX,more=sinks)
        require(m.word(CTX+4)==(O if flags in (1,2) else 0) and
                m.get(CTX+0x74,16)==(u32(ACTIVE if flags not in (1,2) or old in (1,2) else 0)*4),
                "Owner and retained object validity")
    m.put(O+4,u32(1))
    m.put(ACTIVE+4,u32(1))
    prepare(m)
    m.put(CTX+8,u32(PRIMARY))
    item = bytes(4)+h16(313)+bytes(66)
    row_ptr = populate(m,PRIMARY,{313:item})[313]
    for slot,keep,held in product(range(4),(0,1),(0,1)):
        for delay in (0,0.5,1,2):
            m.put(CTX+0x70,bytes(4))
            m.put(CTX+0x70+slot,bytes([keep]))
            m.put(CTX+0x5C+slot,bytes([2 if keep else 1]))
            m.put(CTX+0x74+4*slot,u32(ACTIVE if held else 0))
            m.put(ACTIVE+4,u32(0x2001))
            m.put(CTX+0x4C+4*slot,u32(313))
            m.put(CTX+0x3C+4*slot,struct.pack("<f",delay))
            m.put(CTX+0x60+4*slot,struct.pack("<f",30))
            m.invoke("refresh",CTX,more=sinks)
            reset = keep and delay<=1
            expected = 30 if reset else delay-1 if keep else 0
            expected_calls = ([row[5410]] if reset else [row[22233]] if held and not keep else [])
            require(m.get(CTX+0x3C+4*slot,4)==struct.pack("<f",expected)
                    and m.word(CTX+0x4C+4*slot)==(313 if keep else 0xFFFFFFFF)
                    and [x[0] for x in m.events]==expected_calls,"Refresh, expire or retire")
            if reset:
                require(m.events[0][1:4]==(CTX,row_ptr,313),"Reloaded request")
            if not keep and held:
                require(m.word(ACTIVE+4)==1 and not m.word(CTX+0x74+4*slot),"Retiring the old pointer")
            m.put(CTX+0x5C+slot,b"\0")
            m.put(CTX+0x74+4*slot,u32(0))


def survey(images):
    rows = lookup(images)
    first = None
    for r in REGIONS:
        m = Context(images[r],r,rows[r])
        bindings(m)
        track(m)
        cycles(m)
        counts = {i:n for i,n in m.summary.items() if i not in (13398,16112) and isinstance(i,int)}
        require(not first or counts==first,"Binding counts")
        first = counts
    return {i:(*(rows[r][i] for r in REGIONS),n) for i,n in first.items()}
