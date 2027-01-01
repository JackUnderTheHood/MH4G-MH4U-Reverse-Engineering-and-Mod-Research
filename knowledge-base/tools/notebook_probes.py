"""Offline notes selector, tips directory, species pages and synthetic profile tests."""
from itertools import product
import struct

from actor_probes import load_word
from binding_probes import tail
from entry_checks import recover, targets
from native_index import require
from region_fixture import Fixture, MASK, f32, zero, const, measure
from replay_native import ARENA, STACK, u32, h16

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
SERVICE = ARENA+0xf0000

STARTS = (12088,12101,12103,12160,12161,12187,12188,12194,12195,13479,21530,21853,21854,
          25135,25627,25646,25652)


def lookup(images):
    starts = recover(images,{12088:(0,0x248),12160:(0,0x144),12194:(0,0x6ac),
                             12195:(0,0x138),25135:(0x1c0,0xfa4)})
    for reg,r in starts.items():
        im = images[reg]
        r["tips"] = r[25135]+0x1c0
        targets(im,r,((25135,0x2c,11470),("tips",0x10ac,10827),("tips",0x10c0,10876),
                      (12088,0x34,11757),(12088,0xb8,12152),(12088,0xcc,12126),(12088,0xe0,12009),
                      (12088,0xf4,4672),(12088,0x10c,636),(12088,0x124,10826),(12088,0x138,3188),
                      (12088,0x144,11790),(12088,0x150,10875),(12088,0x168,18921),(12088,0x174,21580),
                      (12088,0x184,21153),(12088,0x190,12043),(12088,0x19c,12176),(12088,0x1a8,3392),
                      (12088,0x1b4,12052),(12088,0x1e8,11739),(12088,0x224,3289),(12088,0x238,11756),
                      (12160,0x1c,25627),(12160,0x7c,18947),(12160,0x8c,25652),(12160,0xfc,25646),
                      (12160,0x120,11162),(12195,0x1c,25627),(12195,0x100,11163),(12195,0x10c,11144),
                      (12195,0x12c,3187),(12194,0x20,25627),(12194,0x90,25652),(12194,0x110,11163),
                      (12194,0x140,21530),(12194,0x170,11162),(12194,0x2c0,12188),(12194,0x2dc,25566),
                      (12194,0x2f8,21080),(12194,0x340,18912),(12194,0x3ac,12187),(12194,0x3d0,25567),
                      (12194,0x440,11181),(12194,0x540,3187),(12194,0x558,12101),(12194,0x574,13479),
                      (12194,0x580,12103),(12194,0x58c,12161),(12187,0xa4,21853),(12188,0xa4,21854),
                      (12103,0x8c,11181),(12103,0x104,11162),(21530,0x50,424),(21530,0x80,21545)))
        r[4565] = tail(im,r[25135]+0x48)
        require(tail(im,r["tips"]+0x10d0)==r[4565] and tail(im,r[12160]+0x144)==r[11162]
                and tail(im,r[25646]+0x6c)==tail(im,r[25652]+0x4c)==r[18947],"Page continuations")
        for name,i,p in (("guide",12088,0x24c),("page",12088,0x250),("audio",12088,0x248),
                         ("service",12088,0x254),("labels",12088,0x258),("list",12195,0x13c),
                         ("points",12195,0x140),("profile",12101,0x288),("sizes",13479,0xa4),
                         ("icons",21530,0xac),("directory",12152,0x1a0 if reg=="jpn" else 0x124)):
            r[name] = load_word(im,r[i]+p)
        for name,spots in (("page",((12195,0x138),(12194,0x6ac),(12160,0x148))),
                           ("guide",((12160,0x14c),("tips",0x10d8))),("list",((12194,0x6b0),)),
                           ("points",((12194,0x6c4),("tips",0x10d4))),
                           ("profile",((12187,0x390),(12188,0x390))),("directory",(("tips",0xfa4),)),
                           ("service",((12194,0x6b4),(21530,0xb0)))):
            require(all(r[name]==load_word(im,r[i]+p) for i,p in spots),"Page globals")
        r["base"] = 0x58 if reg=="jpn" else 0x5c
    return starts


class Notebook(Fixture):
    def __init__(self,image,region,r):
        super().__init__(image,region,r)
        self.globals(service=SERVICE,profile=PEER,audio=SYS)
        self.data(r["directory"],600)
        self.data(r["guide"],0x200)
        self.guide = r["guide"]
        self.page = r["page"]
        self.savebase = PEER+r["base"]
        # Only the isolated data page containing the two initialization words is writable.
        page = r["points"]&~4095
        require(self.end<=page and page+4096<self.after,"Two words in data")
        self.uc.mem_protect(page,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.rows = [self.get(r["list"]+8*k,8) for k in range(123)]
        self.put(MENU,bytes(0x800))

    def handles(self):
        for k in range(24):
            base = CHILD+0x400*k
            self.bind(self.page+0x28+8*k,OWNER)
            self.bind(self.page+0x2c+8*k,base)
            self.put(base,bytes(0x400))
            self.put(base+8,u32(base+0x100)+u32(base+0x200))
            self.put(base+0x14,u32(base+0x300))
            self.put(base+0x30c,u32(base+0x200))
            self.put(base+0x100,u32(base+0x80))
        self.put(OWNER,bytes(128))
        self.bind(self.page+0x20,0)

    def child(self,p):
        return self.word(self.page+p+4)

    def marked(self,p,mask):
        return bool(self.word(self.child(p)+0x100+(0x58 if mask==128 else 0x5c))&mask)


MENU = ARENA+0x100000


def directory(m):
    r = m.r
    p = r[25135]
    for tag in (0,255):
        m.put(OUT,bytes([tag])*12)
        def register(t,source,label,parent,size):
            require(source==t.word(p+0x4c) and label==p+0x54 and parent==t.word(p+0x50) and
                    t.get(label,16)==b"uSwkbdSceneBase\0" and size==72 and
                    [t.stack(k) for k in range(3)]==[0,1,0],"Distinct class registration")
            return OUT
        m.call(25135,stubs={r[11470]:register,r[4565]:zero},allow=((OUT,4),))
        require(m.word(OUT)==m.word(p+0x64) and m.events_of(4565)[0][:3]==
                (OUT,m.word(p+0x6c),0x100000),"Registration cleanup")
        m.uc.mem_write(r["directory"],bytes([tag])*600)
        m.call("tips",stubs=m.stubs_for(10827,10876,4565),
               allow=((r["directory"],600),(r["points"],8),(r["guide"]+0x54,1)))
        body = m.get(r["directory"],600)
        m.items = [tuple(body[k:k+4]) for k in range(0,600,4)]
        require(m.get(r["points"],8)==u32(170)+u32(44) and len(m.events)==3,"Notes setup")
    # The directory starts inside the indexed span, after an earlier return.
    require(m.summary.pop("tips")==2,"Count interior controls separately")


    leaves = [k for k,v in enumerate(m.items) if v[3]==255]
    starts = sorted((lo+256*hi,k) for k in leaves for flag,lo,hi,group in (m.items[k],))
    sections = sorted(v[3] for v in m.items if v[3]!=255)
    require(len(leaves)==139 and len(sections)==11 and len(set(sections))==11 and
            all(k in leaves for k in sections) and starts[0][0]==0 and starts[-1][0]==268 and
            len(set(v[0] for v in starts))==139,"Directory geometry")
    m.handles()
    targets_seen = set()
    for (offset,index),(end,_) in zip(starts,starts[1:]+[(270,None)]):
        for page in range(end-offset):
            m.bind(m.guide+0x2c,page)
            m.bind(m.page+0x20,0)
            m.call(12160,index,offset,allow=allowed(m),stubs=m.stubs_for(11162))
            msg = [v[:3] for v in m.events_of(11162)]
            require(msg==[(m.page+0x30,11,index+36),(m.page+0x38,11,offset+page+186)]
                    and m.word(m.page+0x20)==0x39,"Tips title and body")
            targets_seen.add(msg[1][2])
    require(targets_seen==set(range(186,456)),"Body records")


def allowed(m):
    return ((m.page+0x20,4),(CHILD,0x6000),(OWNER,128))


def directions(m):
    for key,extra,mode in product((0,1,16,32,49),(0,2,48),(0,1,2,3)):
        r = m.r
        m.put(MENU,bytes(0x800))
        m.put(MENU+1,b"\x05")
        m.put(MENU+0x1f6,b"\x05")
        m.put(MENU+0x16,h16(mode)+h16(32))
        m.put(MENU+0x558,u32(key))
        m.put(MENU+0x56c,u32(extra))
        m.uc.mem_write(m.guide,bytes([0xa5])*0x54+bytes(24))
        calls = m.stubs_for(11757,12152,12126,12009,4672,10826,3188,11790,10875,18921,
                            21580,21153,12043,12176,3392,12052,3289,11756)
        calls[r[636]] = const(MENU)
        calls[r[11739]] = const((mode+1)%4)
        value = m.call(12088,MENU,allow=((MENU+1,1),(MENU+0x16,4),(MENU+0x1f6,1),
                       (m.guide,0x70)),stubs=calls)
        dispatched = [i for i in (12152,12126,12009) if m.events_of(i)]
        cue = [e[1] for e in m.events_of(4672)]
        require(value==(2 if key==32 else 0),"Exit result")
        if key&16:
            require(dispatched==[12152,12126,12009][mode:mode+1] and cue==[26] and
                    m.get(MENU+1,1)==bytes([mode+1 if mode<3 else 5]) and
                    m.get(m.guide,0x54)==u32(0)+u32(MASK)*3+bytes(0x44) and
                    m.get(MENU+0x18,2)==h16(0) and m.get(MENU+0x1f6,1)==b"\0",
                    "Open priority and scratch reset")
        elif key&32:
            require(not dispatched and cue==[25] and m.get(MENU+1,1)==b"\0" and
                    m.word(m.guide+0x5c)==MASK and not m.events_of(11756),"Close")
        else:
            moved = (key|extra)&3
            row = (mode+1)%4 if moved else mode
            require(not dispatched and cue==([4] if moved else []) and
                    m.events_of(11756)[0][0]==row and
                    [e[2] for e in m.events_of(3289)]==([m.word(r["labels"]+4*row)&65535]
                    if moved and row<3 else []),"Low nibble and cursor label")


COUNT_GROUPS = {
    19:(19,45,112),42:(42,43,113),54:(54,55),68:(68,69,70,71),73:(73,74,75,76),
    77:(77,78,79,117),28:(28,97),44:(44,98),31:(31,82),48:(48,114),40:(40,115),
    99:(99,119),93:(93,120),11:(11,121),88:(88,122)
}


def saturate(n):
    return min(n&65535,9999)


def profile(m):
    base = m.savebase
    for case in range(4):
        first,second = [],[]
        for i in range(128):
            first.append((1+i,65535,9000,0)[case])
            second.append((17+2*i,2,3000,32771)[case])
        for k,data in enumerate((first,second)):
            m.put(base+0xc598+k*256,b"".join(map(h16,data)))
        for i in (*range(129),255):
            one = second[i] if i<128 else 0
            both = saturate(one+first[i]) if i<128 else 0
            require(m.call(21853,PEER,i)==one and m.call(21854,PEER,i)==both,"Count lanes")
            group = [p for p in COUNT_GROUPS.get(i,(i,)) if p<128]
            require(m.call(12187,i)==saturate(sum(second[p] for p in group)) and
                    m.call(12188,i)==saturate(sum(saturate(first[p]+second[p]) for p in group)),
                    "Count groups")
    for case in range(3):
        sizes = [(1+i,400-i,(i%3)*50)[case] for i in range(124)]
        m.put(base+0xc798,b"".join(h16(v)+h16(v+3) for v in sizes))
        for i,lane in product((*range(125),255),(0,1,2)):
            group = COUNT_GROUPS[i] if i in (54,68,73,77) else (i,)
            values = [sizes[p]+lane*3 for p in group if p<124]
            expected = (max(values) if lane else min(values)) if values and lane<2 else 0
            actual = m.call(12101,i,lane)
            require(actual==expected,"Size lane and subset")


def single(v):
    return struct.unpack("<f",f32(v))[0]


def grades(m):
    observed = set()
    stamp = bytes([0xa5])*8
    for i in range(125):
        ranges = struct.unpack("<4f",m.get(m.r["sizes"]+i*16,16)) if i<124 else (-1,)*4
        for value in (0,50,85,90,99,100,110,120,125,130,200,65535):
            m.put(OUT,stamp)
            m.call(13479,i,value,OUT,allow=((OUT,1),(OUT+4,4)))
            base,low,high,top = ranges
            ratio = single(single(value)*single(.01))
            grade = 255 if base<0 else 0
            display = stamp[4:]
            if base>=0:
                display = f32(base*ratio)
                if low>=0:
                    grade = 3 if ratio<=low else 1 if top<=ratio else 2 if high<=ratio else 0
            observed.add(grade)
            require(m.get(OUT,8)==bytes([grade])+stamp[1:4]+display,"Size rule")
    require(observed=={0,1,2,3,255},"Size classes")


def convert(m,src,bound,out,capacity):
    require(bound==MASK and capacity in (16,128),"Conversion contract")
    m.uc.mem_write(m.stack(),u32(2))
    return 6


def panels(m):
    r = m.r
    for i,active in product(range(9),(0,1)):
        before = 0xa5a5a5a5
        m.bind(m.page+0x20,before)
        m.call(25627,m.page+4,i,active,allow=((m.page+0x20,4),))
        bit = 1<<i if i<7 else 0
        require(m.word(m.page+0x20)==(before|bit if active else before&~bit)
                and bool(m.writes)==(i<7),"Page switches")
    for entry,base,mask in ((25646,0x28,1<<28),(25652,0x98,128)):
        for i,active,update in product(range(10),(0,1),(False,True)):
            m.handles()
            offset = base+8*i
            slot = m.child(offset)
            tag = slot+0x200
            if not update:
                m.put(slot+(0x30c if entry==25646 else 12),u32(0))
            m.put(slot+0x100+(0x5c if entry==25646 else 0x58),u32(3 if active else MASK))
            m.call(entry,m.page,i,active,stubs=m.stubs_for(18947),allow=allowed(m))
            require(m.marked(offset,mask)==active and
                    m.get(tag+18,1)==bytes([3 if update else 0]) and
                    bool(m.events_of(18947))!=update,"Selected pane and notification")
            if entry==25646:
                require((m.word(slot+0x80+0x24)&1)==active,"Linked pane")
    for value in (0,1,2,3,255):
        m.handles()
        p = 0xd8
        m.call(12161,m.page+p,value,allow=allowed(m))
        require(m.marked(p,128)==(value in (1,2)) and
                m.get(m.child(p)+0x134,4)==f32({1:.25,2:.30859375}.get(value,0)),
                "Record badge")
    for value in (-1,0,1.25,9.998,99.125,41.059,1000.5):
        m.handles()
        p = m.page+0x78
        m.singles(value)
        m.call(12103,p,allow=allowed(m),
               stubs={**m.stubs_for(11162,25567,11181),r[21080]:convert})
        rounded = single(single(value)+single(.005))
        parts = [int(rounded),int(single(100*rounded))-100*int(rounded)] if value>0 else []
        require([e[2] for e in m.events_of(25567)]==parts and
                [(e[0],e[2]) for e in m.events_of(11181)]==[(k,2) for k in range(len(parts))] and
                m.events_of(11162)[0][:3]==(p,11,7 if value>0 else 6),"Size display inputs")


def icons(m):
    def resolve(t,a,b,c,d):
        require(a==SERVICE and b==key and d==c+4,"Icon resolution")
        t.uc.mem_write(c,u32(0x9812)+u32(0x789a))
        return 1
    for i in (*range(125),255):
        key = m.get(m.r["icons"]+i,1)[0] if i<124 else 127
        m.put(OUT,bytes(64))
        m.call(21530,SERVICE,OUT,i,stubs={m.r[21545]:resolve},
               allow=((OUT+0x20,8),(OUT+0x30,16)))
        expected = u32(0x9812)+u32(0x789a)+bytes(8)+u32(MASK)*4
        require(m.get(OUT+0x20,32)==(expected if key!=127 else bytes(32))
                and len(m.events)==int(key!=127),"Icon sentinel")


def species(m):
    r = m.r
    calls = {**m.stubs_for(11144,11162,11163,11181,18912,25566,25567,3187,21530),
             r[21080]:convert}
    for index,row in enumerate(m.rows):
        raw = row[0]
        m.handles()
        m.call(12195,index,allow=allowed(m),stubs=calls)
        require(m.word(m.page+32)==0x35 and m.events_of(11163)[0][:2]==(m.page+0x28,raw)
                and m.events_of(11144)[0][:2]==(m.page+0x38,raw)
                and m.events_of(3187)[0][:3]==(170,44,1),"Description routing")
    for recorded in (False,True):
        m.put(m.savebase+0xc598,(h16(9)*128+h16(4)*128+h16(75)*248) if recorded else bytes(1008))
        for raw in range(124):
            if struct.unpack("<f",m.get(r["sizes"]+16*raw,4))[0]<0:
                m.put(m.savebase+0xc798+4*raw,bytes(4))
        for index in (*range(123),MASK):
            m.handles()
            m.call(12194,index,allow=allowed(m),stubs=calls)
            require(m.word(m.page+32)==0x55,"Records mask")
            labels = [(e[0]-m.page,e[1],e[2]) for e in m.events_of(11162)]
            if index==MASK:
                require(not m.events_of(11163) and not m.events_of(21530) and
                        labels==[(k,11,20) for k in (0x28,0x60,0x70,0x68)]+[(0x48,11,1)]
                        and not m.marked(0xd0,128),"Blank record view")
                continue
            row = m.rows[index]
            raw = row[0]
            require(m.events_of(11163)[0][:2]==(m.page+0x28,raw) and
                    m.events_of(21530)[0][2]==raw and m.events_of(3187)[0][:3]==(170,44,0),
                    "Record identity")
            group = len(COUNT_GROUPS.get(raw,(raw,)))
            total,part = (13*group,4*group) if recorded else (0,0)
            head = [(0x60,11,20 if raw==28 else row[1]+22),(0x70,11,row[2]+11)]
            if row[6]:
                head += [(0x48,11,2)]
                require(m.events_of(25566)[0][2]==total and len(m.events_of(18912))==1,
                        "One count")
            else:
                head += [(0x68,11,10),(0x48,11,1)]
                require([e[2] for e in m.events_of(25567)[:2]]==[total,part] and
                        [e[0] for e in m.events_of(11181)[:2]]==[0,1],"Two counts")
            require(labels[:len(head)]==head and bool(labels[len(head):])==(not row[7]),
                    "Count labels and size visibility")
            if not row[7]:
                expected = 7 if recorded and struct.unpack("<f",m.get(r["sizes"]+16*raw,4))[0]>0 else 6
                require(labels[-4:]==[(0x78,11,expected),(0x50,11,4),(0x80,11,expected),(0x58,11,5)],
                        "Size label order")


def residue(m):
    # Artificial nonzero sizes on an invalid row. The classifier leaves result+4 unchanged.
    require(m.rows[91][0]==0 and m.get(m.r["sizes"],4)==f32(-1),"Invalid size control")
    m.put(m.savebase+0xc798,h16(75)*2)
    m.handles()
    for length in (1,2,5):
        seen = []
        def capture(t,*args):
            seen.append(t.bits())
            return 0
        def replace(t,src,bound,out,capacity):
            t.uc.mem_write(t.stack(),u32(length))
            return 2*(length+1)
        m.call(12194,91,allow=allowed(m),
               stubs={**m.stubs_for(11162,11163,11181,18912,25566,25567,3187,21530),
                      m.r[21080]:replace,m.r[12103]:capture})
        require(seen==[u32(length)]*2,"Scratch reuse")


def survey(images):
    return measure(images,lookup,STARTS,Notebook,(directory,directions,profile,grades,panels,icons,species,residue))
