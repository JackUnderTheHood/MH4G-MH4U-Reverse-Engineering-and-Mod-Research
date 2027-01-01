"""Check property dispatch, numerical interpolation, target remapping and playback steps."""
from itertools import product
import math
import struct

from actor_probes import load_word
from entry_checks import recover, targets
from native_index import require
from panel_probes import (Panels,MAN,EXT,POOLS,SIG,TAG,SCRIPT,INPUT,words,
                          lookup as panel_lookup)
from region_fixture import MASK,f32,measure,zero
from replay_native import u32

STARTS = (18871,18872,18877,18878,18879,18880,18881,18884,18916,18959,18960,18961,18962,18963,
          18964,18965,24697)


def lookup(images):
    starts = panel_lookup(images)
    extra = recover(images,{18872:(0,0x2c4),18877:(0,0x1f4),18878:(0,0x30),
                            18880:(0,0x120),18881:(0,0x54),18884:(0,0x60)})
    for reg,r in starts.items():
        im = images[reg]
        r.update(extra[reg])
        r[18879] = r[18878]+0x30
        targets(im,r,((18872,0x34,24697),(18872,0xac,18964),(18872,0x1cc,18964),
                      (18877,0x90,19185),(18877,0xa8,19188),(18877,0xb8,18916),
                      (18878,0x10,18871),(18878,0x1c,18874),(18879,0x70,18916),(18884,0x10,18873),
                      (18964,0x50,18959),(18964,0x194,18960),(18964,0x1b8,18965),
                      (18959,0x90,18963),(18959,0x10c,18962),(18959,0x1c0,18961),(18959,0x224,18961)))
        r["end_target"] = load_word(im,r[18877]+0x21c)
        require(load_word(im,r[18965]+0x1b0)==r["sine"] and
                load_word(im,r[18880]+0x128)==r["hidden"]==load_word(im,r[18877]+0x218),
                "Animation controls")
    return starts


BASE = MAN+0xc000
TRACK = BASE+0x100
PARENT = BASE+0x200
NODE = BASE+0x300
PARTNER = BASE+0x400
LEAF = BASE+0x500
ANCHOR = BASE+0x600
OUT = BASE+0x700
SOURCE = BASE+0x800
TARGET = BASE+0x900
CONTROLLER = BASE+0xa00
ROWS = BASE+0xb00


class Timeline(Panels):
    def __init__(self,im,reg,r):
        super().__init__(im,reg,r)
        self.data(r["end_target"],4)
        self.bind(r["end_target"],0x1234)
        for i in range(16):
            theta = i*math.pi/8
            self.uc.mem_write(r["sine"]+i*1024,f32(math.sin(theta)))

    def track(self,kind,channel=0,mode=1,size=3):
        self.put(TRACK,words(0,0,PARENT,NODE,SOURCE,0))
        self.put(PARENT,bytes(80))
        self.put(NODE,words(900,0,LEAF,TARGET,kind,PARTNER,0,0,0))
        self.put(PARTNER,words(901,0,ANCHOR,TARGET,1,0,0,0,0))
        self.put(LEAF,bytes(136))
        self.put(ANCHOR,bytes(48))
        self.put(TARGET,bytes(36))
        self.put(SOURCE,words((size<<16)|(channel<<8)|(mode<<4),ROWS,810,900))

    def support(self,entry,*args):
        ret = self.run_entry(entry,*args)
        require(self.summary.pop(entry)==1,"Uncounted support")
        return ret


def ranges(m):
    p = CONTROLLER
    for n,lo,hi,ok in ((3,1,2,True),(3,0,0,True),(3,2,1,True),(3,0,2,False),(7,0,6,True)):
        m.fresh()
        owner,node = m.panel()
        require(m.summary.pop(21520)==m.summary.pop(19179)==1,"Group setup")
        m.anim(n=n)
        m.put(SCRIPT+8,u32(ROWS))
        m.put(SCRIPT+16,u32(1))
        m.put(ROWS,words(810,900 if ok else 901,(hi<<16)|lo))
        m.put(p,bytes(48))
        for ref in (EXT,EXT,0):
            m.run_entry(18871,p,ref)
            require(m.word(p)==ref,"Retained pointer")
        m.put(TAG,words(900 if ok else 901,0))
        m.run_entry(18916,OUT,owner,TAG)
        require(m.get(OUT,8)==(words(owner,node) if ok else bytes(8)),"Node selection")
        for entry in (18878,18879,18880,18877):
            if entry==18878:
                m.run_entry(18878,p,EXT,0,owner)
            elif entry==18879:
                m.run_entry(18879,p,owner)
            elif entry==18880:
                m.put(TAG,words(owner,node))
                m.put(SIG,u32(900 if ok else 901))
                m.run_entry(18880,p,TAG,SIG)
            else:
                m.put(TAG,words(810,0,900 if ok else 901,0,900,0,0x1234))
                m.run_entry(18877,p,MAN,TAG)
            indices = (list(range(lo,hi+1)) if entry in (18878,18879) else list(range(n)))[:6] if ok else []
            item = m.word(p+8)
            for j in indices:
                require(item and m.get(item+8,16)==words(owner,node,INPUT+j*16,0),"Bound inclusive range")
                item = m.word(item)
            require(not item and m.word(POOLS[7]+12)==len(indices),"Selection length")
            m.support(18886,p)


def clocks(m):
    p = CONTROLLER
    for t in (-3.75,-1.0,-.5,0,.5,1.75,1024.0625,2**24):
        m.singles(t)
        m.run_entry(24697)
        require(m.bits()==f32(math.floor(t)),"Floor on finite input")
        m.put(p,bytes(48))
        m.singles(t)
        m.run_entry(18884,p)
        require(m.get(p+32,8)==f32(max(0,t),max(0,t)),"Nonnegative reset")
    for choice,flags in product((0,1,2),(0,1,2,3,12,255)):
        m.put(p+44,u32(0xa5000055|(flags<<16)))
        m.run_entry(18881,p,choice)
        require(m.word(p+44)==0xa5000055|(((flags&252)|(1 if choice else 2))<<16),"Mode swap")
    # The key value equals time plus one. Cursor and destination are checked separately.
    for t,rate,mode,delta in product((0,8.75,19,20),(-1,1),(0,1,4,8),(.5,1,2)):
        m.track(0,5)
        m.put(ROWS,f32(0,1,0,0,10,11,0,0,20,21,0,0))
        m.put(p,words(0,SCRIPT,TRACK,TRACK,0,0)+f32(0,20,t,t,rate)
              +u32((mode<<16)|((12 if rate<0 else 4)<<24)))
        m.singles(delta)
        m.run_entry(18872,p)
        now = math.floor(t) if mode==8 else t
        after = now if mode==4 else now+rate*delta
        if after>20 or after<0:
            after = after%20 if mode==1 else min(max(0,after),20)
        parked = t==20 and rate>0 and mode!=1
        require(m.get(p+32,8)==f32(now,after) and m.get(LEAF+40,4)==f32(now+1)
                and m.word(p+(16 if parked else 8))==TRACK,"Sample, park and advance")


def interpolation(m):
    for i,mode in product(range(9),range(4)):
        m.track(4,0,mode,2)
        m.put(ROWS,f32(0,3,0,4,8,19,12,0))
        t = i/8
        weights = (0,t,t*t*(3-2*t),.5-.5*math.cos(math.pi*t))
        curve = 4*t*(1-t)**2-12*t*t*(1-t)
        m.singles(i)
        m.run_entry(18965,OUT,TRACK)
        predicted = 3+16*weights[mode]+(curve if mode==2 else 0)
        require(abs(struct.unpack("<f",m.get(OUT,4))[0]-predicted)<0.00001,"Scalar evaluation")
        a,b = (216,32,10,32),(22,176,240,221)
        m.put(ROWS,f32(0)+bytes(a)+f32(0,0,8)+bytes(b)+f32(0,0))
        m.singles(i)
        m.run_entry(18960,OUT,TRACK)
        w = weights[mode]
        if mode==3 and i==4:
            w = .5
        expected = bytes(int(x+(y-x)*w) if mode==2 else x+((y-x)*int(256*w)//256)
                         for x,y in zip(a,b))
        require(m.get(OUT,4)==expected,"Four-channel evaluation")


COMMON = (0,4,8,16,20,24,28,32,36,40,44,64,68,72,48,48,52,56,60)
EXTENDED = COMMON+(80,84,88,92,96,100,104)
GROUP = (0,4,8,None,None,16,20,None,None,None,None,28,32,36,24)


def footprint(row,channel,val):
    data = bytearray(112)
    if channel>=len(row) or row[channel] is None:
        return bytes(data)
    start = row[channel]
    if channel==12:
        data[start:start+4] = f32(max(0,min(2,struct.unpack("<f",val)[0])))
    elif channel==13:
        data[start] = (val[0]&1)*(1 if row==GROUP else 128)
    elif channel==14 and row!=GROUP:
        data[start:start+16] = val*4
    elif channel==25:
        data[start] = int(struct.unpack("<f",val)[0])&255
    else:
        data[start:start+4] = val
    return bytes(data)


def assignments(m):
    for entry,row in ((18961,GROUP),(18962,COMMON),(18963,EXTENDED)):
        for k,value in product(range(len(row)+1),(f32(1.5),f32(4),f32(.25),u32(1))):
            m.track(4,k)
            m.put(OUT,value)
            m.run_entry(entry,TRACK,LEAF,k,OUT)
            require(m.get(LEAF,112)==footprint(row,k,value),"Property dispatch")
    for kind,k in product(range(6),range(29)):
        m.track(kind,k)
        value = f32(1.5) if k!=13 else u32(1)
        m.put(OUT,value)
        m.run_entry(18959,TRACK,OUT)
        if kind in (0,4):
            row = COMMON if kind==0 else EXTENDED
            require(m.get(LEAF+16,112)==footprint(row,k,value),"Leaf property view")
            if kind==4 and k in (26,27):
                require(m.get(LEAF+4*(k-25),4)==value and m.get(PARENT+66,1)==bytes([3]),
                        "Extended prefix")
        elif kind in (1,2):
            dest = LEAF if kind==1 else ANCHOR
            require(m.get(dest,48)==footprint(GROUP,k,value)[:48],"Group and text partner")
        else:
            require(not m.writes,"No writer for this node class")
        require(m.get(TARGET+18,1)==bytes([3 if kind in (0,1,2,4) else 0]),
                "Work lanes separate from value change")
    for k in range(29):
        m.track(4,k)
        m.put(ROWS,f32(0,1,0,0,8,3,0,0,16,9,0,0))
        m.singles(4)
        require(m.run_entry(18964,TRACK)==0 and m.word(TRACK+20)==0,"Inner segment")
        dispatch = [i for i in (18960,18965) if m.r[i] in m.trace]
        require(dispatch==([] if k==13 else [18960] if k in (14,15,16,17,18,23,24)
                          else [18965]),"Channel evaluation service")
    for start in (0,1,2):
        for t in (0,1,7,8,9,12,16,18):
            m.track(0,0)
            m.put(TRACK+20,u32(start))
            m.put(ROWS,f32(0,1,0,0,8,3,0,0,16,9,0,0))
            m.singles(t)
            done = m.run_entry(18964,TRACK)
            expected = 1+t/4 if t<=8 else min(9,3+(t-8)*.75)
            require(m.get(LEAF+16,4)==f32(expected) and done==int(t>=16 or (not t and start>0)),
                    "Cached key search and endpoint")


def partial_words(m):
    for entry,k,off,changes in ((18961,13,36,1),(18962,13,72,128),(18963,13,72,128),
                                (18963,25,104,255)):
        for original,value in ((0x35ac012d,0),(0x74ab80c2,1)):
            m.track(4,k)
            m.put(LEAF+off,u32(original))
            m.put(OUT,f32(40.25) if k==25 else u32(value))
            m.run_entry(entry,TRACK,LEAF,k,OUT)
            mask = 40 if k==25 else changes*value
            require(m.word(LEAF+off)==(original&~changes)|mask,"Neighboring property bits")


def survey(images):
    return measure(images,lookup,STARTS,Timeline,(ranges,clocks,interpolation,assignments,partial_words))
