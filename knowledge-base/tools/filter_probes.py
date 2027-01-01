"""Connect area-filter gradients to a native preset, binding and four CPU vertices."""
from __future__ import annotations

from itertools import product
from actor_probes import load_word
from entry_checks import recover,targets
from frustum_probes import vector
from native_index import require
from quad_probes import Quads,CTX,VIEW,AUX,OUTPUT,pack,floats,near,words,u32,lookup as quads
from stock_flow import REGIONS

FILTER = AUX+1024
OBSERVER = AUX+2048
TABLE = AUX+4096
MGR = TABLE+8192
HANDLE = MGR+256
SLOT = MGR+512
PRESET = MGR+1024
EXTRA = MGR+1536
SHADERS = TABLE+0x4000
PROGRAM = SHADERS+0x8000


def lookup(images):
    rows = quads(images)
    more = recover(images,{22254:(0,144),2281:(0,40)})
    for g,r in rows.items():
        r.update(more[g])
        im = images[g]
        r["draw"] = r[22254]+0x5F0
        targets(im,r,(("draw",12,22253),("draw",64,11678),("draw",260,11687),
                      ("draw",408,11710),("draw",424,11708),(22253,228,22255),(22253,276,22255),
                      (11687,68,21294)))
        ptr = u32(r[22254])
        pos = im.find(ptr)
        require(pos==im.rfind(ptr) and pos>=0 and im[pos+32:pos+36]==u32(r["draw"]),"Paired filter methods")
        for i in range(32):
            v = load_word(im,load_word(im,r[2281]+44)+4*i)
            require(v&4095<1024,"Preset slot")
    return rows


class Area(Quads):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        del self.services[r[11687]]
        self.bind(self.word(r[11687]+156),MGR)
        self.bind(self.word(r[22254]+0x918),PRESET)
        self.put(MGR+20,u32(HANDLE))
        self.put(HANDLE+112,u32(SLOT))
        self.put(SLOT,words(*(PROGRAM+128*i for i in range(20))))
        self.put(EXTRA+20,u32(2))
        self.shader = self.word(r[22254]+0x920)
        self.put(SHADERS+(self.shader&4095)*8,u32(EXTRA))
        self.call(2281,PRESET+72)

    def _visit(self,uc,pc,size,user):
        super()._visit(uc,pc,size,user)
        if pc==self.r[22255] and hasattr(self,"factors"):
            self.factors.append((floats(u32(uc.reg_read(self.a.UC_ARM_REG_S0)))[0],
                                 self.get(uc.reg_read(self.regs[2]),4),self.get(uc.reg_read(self.regs[3]),4)))

    def start(self,mode=0,stage=13):
        self.reset()
        self.put(CTX+16,u32(SHADERS))
        self.put(FILTER,bytes(256))
        self.put(FILTER+64,words(mode,240<<16))
        self.put(FILTER+124,words(stage,55))
        self.put(VIEW+28,u32(OBSERVER))
        self.put(OBSERVER+64,bytes(32)+pack(0,0,-1))
        self.put(FILTER+72,pack(0,0,-1))
        for i in range(32):
            index = self.word(PRESET+76+4*i)&4095
            self.put(CTX+0x210+4*index,u32(TABLE+4*index))
        self.put(FILTER+92,b"".join(bytes([i*24+1,252-i*16,i*16+3,40+i*20]) for i in range(8)))


def shading(m):
    slots = [m.word(PRESET+76+4*i)&4095 for i in range(32)]
    require(len(set(slots))==30 and slots[12]==slots[14] and slots[28]==slots[30] and
            slots[0]==319 and slots[15]==345,"Preset aliases")
    m.start()
    for shift in (0,32,64):
        m.put(TABLE,bytes(256))
        a = TABLE+shift
        require(m.call(2281,a)==a and m.get(a,132)==m.get(PRESET+72,132) and
                m.word(a+132)==0,"Preset constructor")
    m.put(CTX+0x1E8,words(803,997))
    for base,offset,mode in product((0,2,7),range(3),range(4)):
        m.put(EXTRA+20,u32(base))
        p = PROGRAM+128*(base+offset)
        m.put(p,words(mode<<30))
        m.put(p+72,words(47,71,277))
        m.put(CTX+0x1E0,u32(0))
        require(m.call(21294,MGR,EXTRA,offset)==p,"Program table")
        m.call(11687,CTX,m.shader,offset)
        require(m.word(CTX+0x1A0)==p and m.get(CTX+0x194,12)==words(47,71,277) and
                m.word(CTX+0x190)==(803 if mode&2 else m.word(m.r[11687]+160)) and
                m.word(CTX+0x18C)==(997 if mode&1 else m.word(m.r[11687]+164)) and
                m.get(CTX+0x1BD,1)==bytes([offset]) and m.word(CTX+0x188)&1,"Selected program")
        m.call(11687,CTX,m.shader,offset)
        require(m.r[21294] not in m.trace,"Unchanged program")
    m.put(EXTRA+20,u32(2))


def gradients(m):
    for a,b,step in product((0,1,15,128,255),(0,3,16,135,254),range(9)):
        x,y = (a,b,255-a,255-b),(b,255-a,255-b,a)
        m.put(AUX,bytes(x+y))
        vector(m,step/8)
        m.call(22255,AUX+8,0,AUX,AUX+4)
        require(m.get(AUX+8,4)==bytes((p*(8-step)+q*step)//8 for p,q in zip(x,y)),
                "Packed gradient rounding")
    directions = ((0,-1),(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1))
    sequence = (0,2,1,3,0)
    def single(x):
        return floats(pack(x))[0]
    count = 0
    for view,sun,n in product(range(8),range(8),(0,1,11,31)):
        m.start()
        m.put(CTX+0x1BC,u32((n<<1)|0xC1))
        if n:
            m.put(VIEW+28,u32(0))
        m.put(VIEW+424*n+28,u32(OBSERVER))
        a,b = directions[view]
        m.put(OBSERVER+96,pack(a,77,b))
        a,b = directions[sun]
        m.put(FILTER+72,pack(a,-11,b))
        def color(key):
            p,q = divmod(key%8,2)
            def endpoint(k):
                return m.get(FILTER+92+16*row+4*sequence[k],4)
            return bytes((x+y)//2 for x,y in zip(endpoint(p),endpoint(p+q)))
        expected = bytearray()
        for row in range(2):
            expected.extend(color(sun-view))
            expected.extend(color(view-sun))
        m.factors = []
        m.call(22253,FILTER,CTX)
        actual = m.get(FILTER+48,16)
        exact = bytes(int(single(p+single((q-p)*weight))) for weight,x,y in m.factors for p,q in zip(x,y))
        require(len(m.factors)==4 and actual==exact and
                all(abs(p-q)<=1 for p,q in zip(actual,expected)),"Directional interpolation")
        count += actual!=expected
    require(count==24,"Unexpected deviation from ideal octants")
    m.start()
    m.put(FILTER+48,b"Z"*16)
    m.put(VIEW+28,u32(0))
    m.call(22253,FILTER,CTX)
    require(m.get(FILTER+48,16)==b"Z"*16,"No view")


def quad(m):
    # Slot 32 is past the initialized set. Supply a separate sentinel in guest memory.
    for alias in (0,15):
        m.put(PRESET+76+32*4,u32(m.word(PRESET+76+alias*4)))
        for raw,selected in ((32,alias),(33,1),(255,1),(256,0),(257,1)):
            m.start(raw,13)
            m.call("draw",FILTER,CTX)
            index = m.word(PRESET+76+4*selected)&4095
            require(m.word(CTX+0x160)==TABLE+4*index,"Preset limit or low byte")
    m.put(PRESET+76+32*4,u32(0))
    for mode,stage,sides in product(range(32),(0,12,13,15),((0,240),(24,200))):
        m.start(mode,stage)
        m.put(FILTER+68,u32(sides[0]|(sides[1]<<16)))
        m.put(OUTPUT,bytes(48)+b"edge")
        m.call("draw",FILTER,CTX)
        idx = m.word(PRESET+76+4*mode)&4095
        require(m.word(CTX+0x160)==TABLE+4*idx and m.word(CTX+0x1B8)==55*32+stage and
                m.word(CTX+0x1A0)==PROGRAM+256 and m.word(CTX+28)==OUTPUT+48 and
                m.word(CTX+56)==1 and m.get(OUTPUT+48,4)==b"edge","Filter state and stride")
        for i in range(4):
            p = OUTPUT+i*12
            color = m.get(FILTER+48+4*i,4)
            require(near(floats(m.get(p,8)),(1-sides[i//2]/120,(-1.56 if i&1 else 1))) and
                    m.get(p+8,4)==bytes(v//2 if stage<13 else v for v in color),
                    "Gradient and draw stage")


def survey(images):
    rows = lookup(images)
    out = {}
    for reg,r in rows.items():
        m = Area(images[reg],reg,r)
        shading(m)
        gradients(m)
        quad(m)
        counts = {i:n for i,n in m.summary.items() if isinstance(i,int)}
        require(all(counts.values()) and (not out or out==counts),"Filter coverage")
        out = counts
    return {i:(*(rows[reg][i] for reg in REGIONS),n) for i,n in out.items()}
