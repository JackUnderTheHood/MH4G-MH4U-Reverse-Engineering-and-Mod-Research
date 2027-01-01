"""Compare the local linked software display against a separate CPU raster of synthetic frames."""
from __future__ import annotations

import argparse
import json
import struct
from collections import Counter
from itertools import product
from pathlib import Path

from digit_policy import Digits,HEAP,WIRE,words,u32,label,wire,pose,tail,pack
from linked_model import profiles
from native_index import require
from packet_policy import glyphs,layout

LEFT = HEAP+0x100000
RIGHT = HEAP+0x200000
SCREEN = HEAP+0xE1000
FRESH = 33513982


class ScreenModel(Digits):
    def __init__(self,pin,data):
        super().__init__(pin,data)
        self.post = self.find("BoxPostDigits")
        self.draw = self.find("BoxDrawDigits")
        self.progress = self.find("ModernDigitsProgress")
        self.step = self.find(lambda n:n.endswith("SoftDigitsL10screenStepE"))
        self.available = self.find(lambda n:n.endswith("SoftDigitsL9availableE"))
        self.mutex = self.find(lambda n:n.endswith("SoftDigitsL8transferE"))
        self.texture = self.find("NativeDigitAtlas",False)
        self.vertices = self.find("NativeDigitMesh",False)
        self.crop = self.state("DigitCrop",400)
        self.pulse = self.state("RedPulse",8816)
        self.atlas = self.get(self.texture,532480)

    def publish(self,items,weight=0,epoch=1,delta=0):
        self.clock = 19
        self.put(WIRE,wire(items,weight,epoch))
        self.run(self.post,WIRE)
        self.clock += delta

    def screen(self,fmt=1,bpp=3,stride=720,stereo=False,left=LEFT,right=RIGHT,top=True):
        spec = words(top+(stereo<<8),left,right,stride,bpp,fmt)
        self.put(SCREEN,spec)
        res = self.run(self.draw,SCREEN,limit=3000000)
        require(self.get(SCREEN,len(spec))==spec,"Caller screen changed")
        return res

def f(x):
    return struct.unpack("<f",pack(x))[0]


def texel(m,x,y,halo):
    tile = (y//8)*(8 if halo else 128)+x//8
    cell = sum(((v>>k)&1)<<(k*2+j) for j,v in enumerate((x,y)) for k in range(3))
    i = tile*64+cell
    if halo:
        return m.atlas[524288+i]
    return 17*(m.atlas[i//2]>>(4*(i&1))&15)


def blend(old,fmt,ink,a):
    # Decode component widths from the most significant end, leaving low alpha bits alone.
    widths = ((8,8,8),(8,8,8),(5,6,5),(5,5,5),(4,4,4))[fmt]
    off = (32,24,16,16,16)[fmt]
    for channel,bits in enumerate(widths):
        off -= bits
        mask = (1<<bits)-1
        old_bit = old>>off&mask
        new_bit = ink>>(8*channel+8-bits)&mask
        tone = (255*old_bit+(new_bit-old_bit)*a+127)//255
        old += (tone-old_bit)<<off
    return old


def marks(m,rows):
    for gx,gy,sx,_,_,sy,color,flags,_crop in rows:
        halo = bool(flags&256)
        paint = color if flags&272 else (color&0xFF000000)|0x101010
        tile = 100 if halo else 20*(flags>>5&7)+2*(flags&15)+bool(flags&16)
        uv = struct.unpack("<16f",m.get(m.vertices+64*tile,64))
        edge = 64 if halo else 1024
        left,top = f(f(1+gx)*200),f(f(1+gy)*120)
        w,h = f(200*sx),f(120*sy)
        if not (.25<w<=256 and .25<h<=128):
            continue
        def coords(start,width,first,last,limit):
            dx = f(f(last-first)*edge/width)
            for q in range(max(0,int(f(start+.5))),limit):
                if q+.5>=f(start+width):
                    break
                src = int(f(first*edge+f(f(q+.5-start)*dx)))
                if 0<=src<edge:
                    yield q,src

        xs = list(coords(left,w,uv[2],uv[14],400))
        for y,v in coords(top,h,f(1-uv[3]),f(1-uv[15]),240):
            for x,u in xs:
                a = (texel(m,u,v,halo)*(paint>>24)+127)//255
                if a:
                    yield x,y,paint,a


def compare(m,out,fmt,bpp,stride,stereo,src,joined=False,same=False):
    raw = fmt&7
    step = {0x22:7,0x42:8}.get(fmt,6)
    b = 2 if step>6 else bpp
    n = 400*stride+32
    pattern = bytes(range(256))
    initial = [(p*(1+n//256))[:n] for p in (pattern,pattern[::-1])]
    for buf,fill in zip((LEFT,RIGHT),initial):
        m.put(buf-16,fill)
    target = [bytearray(x) for x in initial]
    m.put(m.step,u32(0))
    if not joined:
        m.publish(src[0],src[1])
        nrows = len(layout(m,wire(*src))[0])
    else:
        nrows = 4
    require(m.screen(fmt,bpp,stride,stereo,right=LEFT if same else RIGHT),"Screen callback")
    require(m.run(m.progress)==step+(70 if joined else 0),"Screen progress")
    points = set()
    for x,y,c,a in marks(m,glyphs(m,nrows)):
        index = 16+x*stride+(239-y)*b
        for buf in target[:1+int(stereo and not same)]:
            old = int.from_bytes(buf[index:index+b],"little")
            buf[index:index+b] = blend(old,raw,c,a).to_bytes(b,"little")
        points.add((x,y))
        out["layers"] += 1
    for p,expected in zip((LEFT,RIGHT),target):
        actual = m.get(p-16,n)
        if actual!=expected:
            off = next(i for i,(x,y) in enumerate(zip(actual,expected)) if x!=y)
            raise ValueError(f"CPU surface mismatch in format {fmt} at byte {off}")
    require(len(points)>0,"Empty screen case")
    out["positions"] += len(points)
    out["screens"] += 1
    out["second"] += int(stereo and not same)
    out["adjusted"] += int(step>6)

def boundaries(m,out):
    def probe(want,step,**screen):
        m.put(m.step,u32(0))
        require(m.screen(**screen)==want and m.word(m.step)==step,"Descriptor/epoch control")
        out["control_"+str(step)] += 1
    m.publish([label()])
    probe(0,0,top=False)
    for key,v in ((m.current,2),(m.reason,0)):
        m.put(key,u32(v))
        probe(0,0)
        m.put(key,u32(1))
    for kw in (dict(fmt=5,bpp=2),dict(fmt=0,bpp=3),dict(fmt=2,bpp=3),
               dict(fmt=0x22,stride=481),dict(fmt=0x42,stride=479),dict(fmt=0x62,stride=480),
               dict(stride=719),dict(stride=4097),dict(left=0),dict(left=0xFFFE0000),
               dict(stereo=True,right=LEFT+400*720-1),dict(stereo=True,right=LEFT-1),
               dict(stereo=True,right=0xFFF00000,stride=4096)):
        probe(0,2,**kw)
    m.put(m.mutex,b"\x01")
    probe(0,3)
    m.publish([label()],epoch=3)
    require(m.word(m.available)==1,"Busy post must not replace a pending packet")
    m.put(m.mutex,b"\x00")
    probe(1,6,stereo=True,right=0)
    probe(1,6,stereo=True,right=LEFT+400*720)
    for delta in (FRESH-1,FRESH,FRESH+1):
        m.publish([label()],delta=delta)
        probe(int(delta<=FRESH),6 if delta<=FRESH else 3)
        require(m.word(m.available)==int(delta<=FRESH),"Publication expiry")
    probe(0,1)
    m.publish([label(0)])
    probe(0,4)
    m.publish([label(s=17)])
    probe(0,5)
    for items in ([],[label()]*65):
        m.publish(items)
        probe(0,1)
    m.publish([label()],epoch=3)
    probe(0,1)
    m.publish([label()])
    probe(1,8,fmt=0x42,stride=480)
    m.publish([])
    require(not m.screen() and m.word(m.step)==8,"Sticky progress")


def survey(guests):
    results = {}
    opts = ((0,4),(1,3),(2,2),(3,2),(4,2),(0x22,3),(0x42,3))
    for pin,data in guests:
        m = ScreenModel(pin,data)
        out = Counter()
        boundaries(m,out)
        for (fmt,bpp),weight,stereo in product(opts,range(5),(False,True)):
            items = [label(n,color=0x9AEF720C,s=s,glow=g,x=x,y=y) for n,s,g,x,y in (
                (192,.6,0,0,83),(34567,1.8,0,399,42),(308,1.2,-.5,220,119),(56,1,.5,68,240))]
            stride = 240*bpp+8*weight if fmt<5 else 480
            compare(m,out,fmt,bpp,stride,stereo,(items,weight),same=weight==1)
        pose(m,17)
        m.put(m.record+200,pack(-2,7,-10,1))
        require(tail(m,131)[0][1]==17,"Joined contact")
        compare(m,out,0x42,3,480,True,None,joined=True)
        out["linked_calls"] = m.calls
        results[m.region+"-"+m.build] = dict(out)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),
            "Regional software coverage")
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--linked",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
