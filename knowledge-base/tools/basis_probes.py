"""Check effect bases, local transforms, camera selection and color records with stock programs."""
import math
from itertools import permutations, product

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from pose_probes import rotation, axes, near, floats
from region_fixture import Fixture, MASK, f32, const, measure
from replay_native import ARENA, BASE, u32

OWNER = ARENA+0x10000
STATE = ARENA+0x20000
PEER = ARENA+0x30000
DATA = ARENA+0x40000
CHILD = ARENA+0x50000
PARAM = ARENA+0x60000
SYS = ARENA+0x70000
VT = ARENA+0x80000
OUT = ARENA+0xb0000
SERVICE = BASE+0x54

STARTS = (682,686,2989,2990,2992,18821,18823,18826,19137,19141,22234,22235,22236,22237,22238)


def lookup(images):
    rows = recover(images,{18821:(0x34,0x1ec),18823:(0,0x2f8),19141:(0,0xc9c),24717:(0,0x3e8),
                           22234:(0,0x118),22235:(0,0xfc),22236:(0,0x70),22237:(0,0x44),22238:(0,0x198)})
    for reg,r in rows.items():
        im = images[reg]
        targets(im,r,((19141,0x9c,2992),(19141,0x174,2989),(19141,0x6bc,2990),(19141,0xc98,19137),
                      (19137,0x128,18826),(19137,0x244,18826),(2992,0x4c,2991),(2992,0x11c,2991),
                      (2992,0x174,2991),(2992,0x1b0,682),(2992,0x274,686),(2989,0xc8,682),(2989,0x98,686),
                      (2990,0x44,686),(2990,0x74,682),(22238,0x30,19124),(22238,0x64,4978)))
        for j in range(6):
            targets(im,r,((686,0xec+16*j,24370+j),))
        for key,i,off in (("axis",18821,0x228),("matrix",682,0x5b4),("camera",19137,0x428),
                          ("slots",22236,0x70),("sine",24717,0x3ec),("extra",24717,0x408),("blank",24717,0x428)):
            r[key] = load_word(im,r[i]+off)
        require([load_word(im,r[18821]+24+4*i)-r[18821] for i in range(7)]==[52,68,80,532,52,68,80],
                "Basis switch")
        require(r["axis"]==load_word(im,r[18823]+0x2f8)==load_word(im,r[18826]+0x2f0)
                and r["matrix"]==load_word(im,r[19137]+0xac4),"Shared vectors")
    return rows

UNIT = rotation((0,0,0,1))
XYZ = tuple(tuple(UNIT[j*4:j*4+3]) for j in range(3))


def length(v):
    return math.sqrt(sum(x*x for x in v))


def normal(v):
    d = length(v)
    return tuple(x/d for x in v) if d>=2**-23 else tuple(v)


def cross(a,b):
    return tuple(a[i]*b[j]-a[j]*b[i] for i,j in ((1,2),(2,0),(0,1)))


def matrix(rows,pos=(0,0,0)):
    return tuple(a for row in rows for a in (*row,0))+(*pos,1)


class Basis(Fixture):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.globals(camera=SYS,slots=STATE)
        self.data(r["sine"],0x8400)
        for p in {r[k]&~4095 for k in ("extra","blank")}:
            require(self.end<=p and p+4096<=self.after,"Non-executable data pages only")
            self.uc.mem_protect(p,4096,self.lib.UC_PROT_READ|self.lib.UC_PROT_WRITE)
        self.budget,self.seconds = 500000,9
        self.call(24717,allow=((r["sine"],0x8400),(r["extra"],32),(r["blank"],48)))
        require(self.summary.pop(24717)==1 and self.get(r["matrix"],64)==f32(*UNIT),"Native reference matrix")
        self.budget,self.seconds = 60000,2

    def values(self,p,n=16):
        return floats(self.get(p,n*4))

def bases(m):
    require(all(m.values(m.r["axis"]+48+16*k,3)==XYZ[k] for k in range(3)),"Native axes")
    for mode,n in product((0,1,2,3,4,5,6,7,8,9,12,255,MASK),range(5)):
        rows = [*XYZ] if n<4 else [(1,2,3),(3,2,6),(1,1,5)]
        active = mode in (2,3,4,6,7,8)
        pos = (17,-31,55)
        if active:
            j = (mode-2)%4
            axis = XYZ[j]
            k = 2 if j!=2 else 1
            t = 3-j-k
            if n in (1,2,3):
                rows[k] = axis
                if n==2:
                    rows[t] = axis
                if n==3:
                    rows[t] = tuple(x*2 for x in XYZ[t])
        m.put(OUT,f32(*matrix(rows,pos)))
        m.call(18821,OUT,mode,allow=((OUT,48),) if active else ())
        if active:
            rows[j] = axis
            expected = cross(axis,rows[k])
            parallel = length(expected)==0
            if parallel:
                t,k = k,t
                expected = cross(axis,rows[k])
            rows[t] = expected if parallel else normal(expected)
            rows[k] = normal(cross(axis,rows[t]))
        require(near(m.values(OUT),matrix(rows,pos)),"Axis selection, parallel fallback and origin")
    for mode,src,target in product((0,1,5,8,9,10,11,12,13), (XYZ,((1,2,3),(3,2,6),(1,1,5))),
                                   ((1,1,3),(3,2,1),(-1,3,-5),(1,2,6))):
        pos = (9,-2,5)
        m.put(OUT,f32(*matrix(src,pos)))
        m.put(DATA,f32(*(p+v for p,v in zip(pos,target))))
        m.call(18823,OUT,DATA,mode,allow=((OUT,48),) if 9<=mode<=12 else ())
        a,b,c = src
        direction = tuple(-x for x in target)
        if mode==9:
            c = normal(direction)
            a = normal(cross(b,c))
            b = normal(cross(c,a))
        if mode==10:
            a = XYZ[0]
            c = normal((0,*direction[1:]))
            b = normal(cross(c,a))
        if mode==11:
            b = XYZ[1]
            c = normal((direction[0],0,direction[2]))
            a = normal(cross(b,c))
        if mode==12:
            c = XYZ[2]
            a = normal(cross(b,direction))
            b = normal(cross(c,a))
        require(near(m.values(OUT),matrix((a,b,c),pos)),"Facing and locking modes")
    for mode in range(9,13):
        m.put(OUT,f32(*UNIT))
        m.put(DATA,f32(0,0,0))
        m.call(18823,OUT,DATA,mode,allow=((OUT,48),))
        require(near(m.values(OUT),UNIT),"Coincident point")
    m.put(OUT,f32(*UNIT))
    m.put(DATA,f32(1,0,0))
    m.call(18823,OUT,DATA,12,allow=((OUT,48),))
    require(m.values(OUT,12)==(*XYZ[2],0,0,0,0,0,*XYZ[2],0),"Degenerate third-axis lock")
    for sx,sy,sz,point in product((1,2),(1,3),(1,4),((1,0,0),(0,1,0),(2,1,3),(-1,0,1),(0,0,0))):
        rows = ((sx,0,0),(0,sy,0),(0,0,sz))
        m.put(OUT,f32(*matrix(rows)))
        m.put(DATA,f32(*point))
        m.put(PARAM,f32(0,1,0))
        m.call(18826,OUT,DATA,PARAM,allow=((OUT,48),))
        c = normal(point) if any(point) else rows[2]
        a = normal(cross(XYZ[1],c)) if c[0] or c[2] else XYZ[0]
        b = normal(cross(c,a))
        expected = [tuple(scale*v for v in row) for row,scale in zip((a,b,c),(sx,sy,sz))]
        require(near(m.values(OUT),matrix(expected)),"Opposite facing and measured row lengths")

def rotations(m):
    quats = [(0,0,0,1),(.5,.5,.5,.5),(.5,-.5,-.5,.5),(0,1,0,0)]
    quats += [(*xyz,.5) for xyz in product((.5,-.5),repeat=3) if (*xyz,.5) not in quats]
    quats += [normal((x,y,z,1)) for x,y,z in product((-.15,.25),(.45,-.125),(.36,-.2))]
    for mode,order in enumerate(permutations(range(3))):
        for xyz in product((0,.25,-.4,1.2),repeat=3):
            m.put(DATA,f32(*xyz))
            m.call(682,OUT,DATA,mode,allow=((OUT,64),))
            require(near(m.values(OUT),axes(xyz,order)),"Forward rotation order")
        for q in quats:
            m.put(DATA,f32(*q))
            m.call(686,OUT,DATA,mode,allow=((OUT,16),))
            angles = m.values(OUT,4)
            correct = mode!=4 or rotation(q)[9]!=-1
            require(m.r[24370+mode] in m.trace and angles[3]==0 and
                    near(axes(angles[:3],order),rotation(q))==correct,"Quaternion rotation order")
    for mode in (6,7,255,MASK):
        m.call(682,OUT,DATA,mode,allow=((OUT,64),))
        require(near(m.values(OUT),UNIT),"Invalid order identity")
        m.call(686,OUT,DATA,mode,allow=((OUT,16),))
        require(m.values(OUT,4)==(0,)*4,"Invalid order vector")

def setup(m,mode,flags,mirror=0,q=(0,0,0,1),other=(0,0,0,1)):
    m.put(OWNER,bytes(512))
    m.put(STATE,bytes(512))
    m.put(OWNER,u32(VT))
    m.put(VT+0xec,u32(SERVICE)+u32(SERVICE+4))
    m.put(STATE+0x80,f32(4,9,10)+u32(131)+f32(*q)+f32(1,7,8)+u32(99)+f32(*other))
    m.put(STATE+0xf0,f32(2,.5,.25))
    m.put(STATE+0x100,u32(OWNER)+u32(DATA)+u32(0)+u32(mode)+u32(flags))
    m.put(OWNER+0x60,f32(3,1,2))
    m.put(OWNER+0x104,f32(.75))
    if mirror:
        m.put(OWNER+0x118,u32(1<<26))
        m.put(OWNER+0xf0,u32(1<<23))
    m.put(PARAM,f32(*matrix(XYZ,(101,51,-5))))
    m.put(PEER,f32(*matrix(XYZ,(10,20,30))))
    m.put(OUT,bytes(128))
    return {SERVICE:const(PARAM),SERVICE+4:const(PEER)}

def local(m):
    q = normal((.12,-.44,.31,1))
    for method,order,flip,pose in product((2989,2990,2992),range(6),(0,1),(q,(0,0,0,1))):
        primary = method!=2990
        mode = order<<(8 if primary else 12)
        setup(m,mode,flip<<10,q=pose,other=pose)
        m.call(method,STATE,OUT,PARAM,allow=((OUT,64),(PARAM,16),(STATE+224,16),(STATE+252,4)))
        if flip:
            m.put(DATA,f32(*pose))
            saved = m.values(OUT)
            # The two angle signs are inverted between extraction and reconstruction.
            m.call(686,OUT,DATA,order,allow=((OUT,16),))
            x,y,z,w = m.values(OUT,4)
            expected = axes((x,-y,-z),list(permutations(range(3)))[order])
        else:
            saved,expected = m.values(OUT),rotation(pose)
        require(near(saved,expected) and m.values(PARAM,4)==((4,9,10,0) if primary else (1,7,8,0)),
                "Local position and rotation")
        require(m.values(STATE+224,4)==((6,.5,.5,0) if primary else (0,0,0,0)) and
                m.values(STATE+252,1)==((6,) if primary else (0,)),"Primary scale and maximum")


def attach(m):
    for (a,b),n,toggle,fixed,dynamic in product(((0,0),(1,2),(3,0),(2,3),(3,3)),range(4),
                                                 (0,1),(0,1),(0,1)):
        sign = -1 if fixed else 1
        mode = a<<16|b<<24|n<<20|n<<28|dynamic<<5
        flag = toggle<<6|fixed<<8
        stubs = setup(m,mode,flag,mirror=fixed)
        scaled = ((2,0,0),(0,3,0),(0,0,4))
        m.put(PARAM,f32(*matrix(scaled,(101,51,-5))))
        m.put(PEER,f32(*matrix(scaled,(10,20,30))))
        m.call(19141,OWNER,STATE,stubs=stubs,allow=((STATE,128),(STATE+224,16),(STATE+252,4),(STATE+272,4)))
        first = (4,9,10) if a==3 else (101+sign*4,60,5) if n in (0,2) else (101+sign*8,78,35)
        second = (1,7,8) if b==3 else (10+sign*6,23.5,34) if n==2 else (10+sign*12,30.5,46)
        expected = [(SERVICE,OWNER,131,fixed)] if a!=3 else []
        if toggle and b!=3:
            expected.append((SERVICE+4,OWNER,99,fixed))
        require([v[:4] for v in m.events]==expected and m.word(STATE+272)==flag|fixed<<10
                and (m.r[2992] in m.trace)==dynamic and (m.r[2990] in m.trace)==toggle,
                "Attachment selector and mirror gate")
        require(near(m.values(STATE),matrix(XYZ,first)) and
                near(m.values(STATE+64),matrix(XYZ,second if toggle else first)),"Attachment rows")

def facing(point,position):
    c = normal(tuple(p-v for p,v in zip(point,position)))
    a = normal(cross(XYZ[1],c))
    return matrix((a,normal(cross(c,a)),c),position)


def cameras(m):
    def capture(cpu,d,src,*args):
        cpu.put(d,f32(*UNIT))
        return d
    slots = (CHILD,CHILD+256,CHILD+512)
    points = ((5,1,4),(4,1,-3),(-1,2,6))
    for p,point in zip(slots,points):
        m.put(p,u32(VT))
        m.put(p+64,f32(*point,0,0,1,0,0))
    m.put(VT+72,u32(SERVICE+8))
    for mask,live,second,aim in product((0,1,2,4,128,129,133,255,256),(0,1,2,3,7),(0,1),(0,1)):
        setup(m,0,second<<6|aim<<13)
        m.put(OWNER+4,u32(mask<<16))
        chosen = None
        for n,k in enumerate((0,2,7)):
            available = live>>n&1
            m.put(SYS+k*424+28,u32(slots[n]*available))
            if chosen is None and available and mask>>k&1:
                chosen = n
        first,other = (1,2,3),(2,3,4)
        m.put(STATE,f32(*matrix(XYZ,first),*matrix(XYZ,other)))
        m.call(19137,OWNER,STATE,stubs={SERVICE+8:capture},allow=((STATE,128),) if chosen is not None else ())
        if chosen is None:
            require(not m.events and not m.writes,"No selected camera")
        else:
            point = points[chosen]
            expected = [facing(point,p) if aim else matrix(XYZ,p) for p in (first,other if second else first)]
            require(near(m.values(STATE,32),expected[0]+expected[1]) and
                    m.trace.count(m.r[18826])==aim*(1+second),"First selected camera")
            require([e[2] for e in m.events]==([] if aim else [slots[chosen]]),"Camera method choice")
    for active,linked,enabled,mirror in product((0,1),repeat=4):
        setup(m,0x03030000,0x3000|enabled<<8|0x400)
        m.put(OWNER+0x118,u32(linked<<26))
        m.put(OWNER+0xf0,u32(mirror<<23))
        m.put(OWNER+4,u32(active<<16))
        m.put(SYS+28,u32(CHILD))
        m.call(19141,OWNER,STATE,allow=((STATE,128),(STATE+224,16),(STATE+252,4),(STATE+272,4)))
        expected = facing(points[0],(4,9,10)) if active else matrix(XYZ,(4,9,10))
        require(m.r[19137] in m.trace and near(m.values(STATE),expected) and
                bool(m.word(STATE+272)&1024)==bool(linked and enabled and mirror),"Camera tail and reset")

def tint(m):
    colors = ((12,25,132,11),(225,25,3,255),(255,255,255,0),(0,0,0,255))
    for entry,slot,color in product((22234,22238),range(4),colors):
        m.put(OWNER,bytes(0x278))
        m.put(OUT,bytes(color))
        m.call(entry,OWNER,OUT,slot,allow=((OWNER+0x24d+slot,1),(OWNER+0x264+slot*4,4),(OWNER+0x251+slot,1)))
        flags = u32(1<<(slot*8))
        require(m.get(OWNER+0x264+slot*4,4)==bytes(color) and m.get(OWNER+0x24d,4)==flags
                and m.get(OWNER+0x251,4)==(flags if entry==22238 else bytes(4)),"Slot and marker")
    for factor,color,add in product((0,.25,.5,1,1.5,2),colors,colors):
        m.put(OWNER+0x23c,f32(factor))
        m.put(OWNER+0x260,bytes(add))
        m.put(DATA,bytes(color))
        m.put(OUT,bytes([44])*4)
        m.call(22235,OUT,OWNER,DATA,allow=((OUT,4),))
        result = [min(255,(int(x*factor)&255)+b) for x,b in zip(color,add)]
        require(m.get(OUT,4)==bytes(result[:3]+[color[3]]),"Scale, narrow, clamp and restore alpha")
    for denominator in (-1,0,.25,.5,1,2,16):
        m.put(OWNER+0x240,f32(6,99,99))
        m.singles(denominator)
        m.call(22237,OWNER,allow=((OWNER+0x244,8),) if denominator>=0 else ())
        require(m.values(OWNER+0x244,2)==((denominator,6/denominator if denominator else math.inf) if denominator>=0 else (99,99)),
                "Non-negative parameter branch")
    for reason,present,kind,select,mask,slot in product((12,13),(0,1),range(5),(0,1),(0,2),(0,3,7)):
        m.put(OWNER+0x21a,bytes([reason]))
        m.put(OWNER+48,u32(PEER*present))
        m.put(PEER+4,u32(kind|slot<<3|select<<10))
        m.put(STATE+28+24*slot,u32(mask))
        eligible = reason!=13 and present and (kind==1 or kind==2 and (not select or mask==2))
        require(m.call(22236,OWNER,0,0,13)==eligible,"Pass admission")


def survey(images):
    return measure(images,lookup,STARTS,Basis,(bases,rotations,local,attach,cameras,tint))
