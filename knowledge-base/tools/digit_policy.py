"""Follow a copied contribution into the native upper-frame callback of the six local builds."""
from __future__ import annotations

import argparse
import json
import struct
from collections import Counter
from itertools import product
from pathlib import Path

from damage_policy import Display,HEAP,ZONE,SHELL,OUT,emitter,queue
from linked_model import profiles
from native_index import require
from pose_probes import pack,floats,near
from replay_native import u32
from verify_ports import images

WINDOW = HEAP+0x30000
RENDER = HEAP+0x400A0
CAMERA = HEAP+0x50000
COPIED = HEAP+0x61000
PASSED = HEAP+0x62000
REPORT = HEAP+0x63000
LAYER = HEAP+0x64000
WIRE = HEAP+0x66000
RANGES = HEAP+0x67000
HANDLES = {
    "jpn":(0x1037C1C,0x1037C38,0xE4B17C,0xE4C524,0xAD7558,0xAD790C,0xBDBBA0),
    "usa":(0x105729C,0x10572CC,0xE6B6D0,0xE6CB28,0xAEE5D4,0xAEE988,0xBF5C08),
    "eur":(0x105729C,0x10572CC,0xE6B6D0,0xE6CB28,0xAEE624,0xAEE9D8,0xBF5C58),
}
BASIS = (1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
LENS = (1,0,0,0,0,1,0,0,0,0,-1.1,-1,0,0,-1.5,0)
WINDOW_RECT = (0,0,240,400)


def words(*values):
    return struct.pack("<%dI"%len(values),*values)


def amount(value=123,zone=45,style=0,serial=7,at=(0,0,-1),fixed=False):
    return struct.pack("<IIBBBBI3fI",value,zone,style,0,0,1,serial,*at,int(not fixed))


def label(value=123,color=0xFF00D7FF,x=200,y=120,s=1,glow=0):
    return struct.pack("<3I5f",7,value,color,x,y,s,s,glow)


def wire(items=(),weight=0,epoch=1,stamp=33):
    return words(0x3147444D,4,epoch,stamp,len(items),weight)+b"".join(items)


def read_number(m,p=WIRE,index=0):
    return struct.unpack("<3I5f",m.get(p+24+32*index,32))


class Digits(Display):
    def __init__(self,pin,data):
        super().__init__(pin,data)
        self.handles = HANDLES[self.region]
        for p in self.handles[:4]:
            self.page(p,64)
        self.shake = 0x103851C if self.region=="jpn" else 0x1057C34
        self.page(self.shake)
        self.put(self.shake,u32(0))
        self.clock = 0
        self.denied = 0
        self.pagesize = 0x1000
        self.hits = Counter()
        self.delegate(self.find("svcQueryMemory",False),self.memory)
        self.delegate(self.find("svcGetSystemTick",False),self.tick)
        self.copy = self.find(lambda n:"L10CopyCamera" in n)
        self.render = self.find(lambda n:"L13RenderNumbers" in n and "___ZN" in n)
        self.admit = self.find(lambda n:"Overlay5Layer5Admit" in n)
        self.host = self.find(lambda n:"L6LayoutERKN9DigitWire" in n)
        self.glyphs = self.state("glyphs",25344)
        self.current = self.state("epoch",4)
        self.reason = self.state("softReason",4)
        self.stamp = self.state("lastBatchStamp",4)
        self.packet = self.state("packet",2072)
        self.entry = self.find("native123_tail")
        self.match = self.find("hud_r3_upper_frame_match")
        self.put(self.current,u32(1))
        self.put(self.reason,u32(1))
        self.prepare()

    @staticmethod
    def memory(m,info,page,p,_):
        require(HEAP<=p<HEAP+0x400000 and not p&4095,"Unexpected synthetic memory query")
        m.hits["queries"] += 1
        m.put(info,words(p,m.pagesize,0 if p==m.denied else 3,5))
        m.put(page,u32(0))
        return 0

    @staticmethod
    def tick(m,*_):
        m.cpu.reg_write(m.regs[1],m.clock>>32)
        m.hits["ticks"] += 1
        return m.clock&0xFFFFFFFF

    def prepare(self,index=0,table=0,stamp=100,origin=(0,0,0)):
        ca,rd,ta,tb,driver,draw,upper = self.handles
        record = CAMERA+24+424*index
        self.record = record
        self.put(ca,u32(CAMERA))
        self.put(rd,u32(RENDER-0xA0))
        self.put(WINDOW,bytes(200))
        self.put(RENDER-0xA0,bytes(0x7000))
        self.put(CAMERA,bytes(0x2000))
        self.put(WINDOW+28,u32(record))
        self.put(WINDOW+40,words(index,CAMERA,RENDER,OUT,0,draw))
        self.put(WINDOW+148,words(CAMERA,RENDER,OUT,0))
        self.put(WINDOW+196,u32(upper))
        self.put(RENDER+4,u32(0x31C))
        self.put(RENDER+0x1BC,u32(index<<1))
        self.put(RENDER+0x6AF0,u32(stamp))
        self.put(self.stamp,u32(stamp))
        self.put(CAMERA,u32(tb if table else ta))
        self.put(ta+40,u32(driver))
        self.put(tb+40,u32(driver))
        self.put(record+16,u32(1))
        self.put(record+36,words(*WINDOW_RECT))
        self.put(RENDER+0x12C,words(*WINDOW_RECT))
        self.put(record+152,pack(*BASIS,*LENS))
        self.put(RENDER+224,pack(*origin))
        self.put(COPIED,bytes(140))
        self.put(REPORT,bytes(200))
        self.put(PASSED,bytes(24))
        self.denied = 0

    def camera(self):
        return self.run(self.copy,WINDOW,RENDER,COPIED,PASSED,stack=(REPORT,))

    def new(self,items):
        self.put(LAYER,bytes(5644))
        for item in items:
            self.put(OUT,item)
            require(self.run(self.admit,LAYER,OUT,0)==1,"Number admission")

    def show(self,age=0,stamp=1,state=5,scale=1):
        self.put(WIRE,wire()+bytes(2048))
        self.cpu.reg_write(self.a.UC_ARM_REG_S0,int.from_bytes(pack(scale),"little"))
        self.run(self.render,LAYER,WIRE,COPIED,state,
                 stack=(WINDOW,RENDER,age,stamp,0),limit=550000)
        n = self.word(WIRE+16)
        require(n<=64,"Active label count")
        return [read_number(self,index=j) for j in range(n)]


def pose(m,v=17,contact=True):
    emitter(m)
    m.put(SHELL,u32(0))
    m.put(ZONE,bytes([40,32,45,26,11,60,40,10]))
    queue(m,amount=v,contact=contact)



def tail(m,stamp,ms=0,adjust=0):
    m.clock = ms*268111+adjust
    m.put(RENDER+0x6AF0,u32(stamp))
    m.run(m.entry,WINDOW,0,RENDER,0,limit=650000)
    return [read_number(m,m.packet,j) for j in range(m.word(m.packet+16))]


def admission(m,programs,out):
    from matrix_probes import lookup
    rows = lookup(programs)[m.region]
    ca,rd,ta,tb,driver,draw,upper = m.handles
    require(rows[19017]==driver and rows["world"]==ca,"Independent camera entry")
    for table in (ta,tb):
        off = table+40-0x100000
        require(programs[m.region][off:off+4]==u32(driver),"Camera table membership")
    for i,which,value in product(range(8),range(2),(-1,0,.001,1,float("nan"),float("inf"))):
        m.prepare(i,which)
        m.put(CAMERA+0xD9C,pack(value))
        require(m.run(m.match,WINDOW,RENDER)==int(i==0),"Outer upper-frame guard")
        result = m.camera()
        require(result==(5 if value<=0 else 6),"Camera transition")
        if result==5:
            require(m.get(COPIED,140)==pack(*BASIS,*LENS,0,0,0) and
                    m.get(PASSED,24)==words(CAMERA,i,m.record,(ta,tb)[which],
                                            int.from_bytes(pack(value),"little"),int(not i)),"Raw camera")
        out["ready" if result==5 else "transition"] += 1
    for off in (28,44,48,52,60,148,152,156,160,196):
        m.prepare()
        m.put(WINDOW+off,u32(m.word(WINDOW+off)^16))
        require(not m.run(m.match,WINDOW,RENDER),"Frame mismatch")
        out["frame_controls"] += 1
    slot = CAMERA+24
    for p,val,bad in [(WINDOW+40,8,1),(WINDOW+28,slot+4,1),(WINDOW+48,0,1),
                      (ca,0,1),(ta+40,driver+4,1),(CAMERA,ta+4,1),
                      (RENDER+0x6AF0,99,1),(RENDER+0x1BC,2,1),
                      (slot+16,0,3),(slot+16,0x10001,3),(slot+20,0x10000,3),
                      (slot+36,1,3),(slot+44,400,3),(slot+48,240,3),
                      (RENDER+0x130,1,3),(RENDER+0x134,239,3),(RENDER+0x138,401,3),
                      (slot+152+12,1,4),(slot+152+60,0,4),(slot+216,0,4),
                      (slot+216+44,0,4),(slot+216+60,1,4),(RENDER+224,0x7F800000,4)]:
        m.prepare()
        m.put(p,u32(val))
        require(m.camera()==bad,"Camera refusal "+hex(p))
        out["bad_camera"] += 1
    for i in range(3):
        m.prepare()
        m.denied = CAMERA+4096*i
        require(m.camera()==(2 if i==0 else 5) and m.word(PASSED+20)==int(i==2),"Partial mapping")
        out["partial"] += 1
    m.prepare()
    m.put(RENDER-0xA0+0xD9C,pack(1.5))
    require(m.camera()==5,"Camera transition comes from the camera")


def coordinates(m,out):
    for origin in ((0,0,0),(5,-2,10),(-20,6,5)):
        m.prepare(origin=origin)
        require(m.camera()==5,"Usable camera")
        for x,y in product((-1.01,-1,-.91,-.88,-.25,0,.25,.88,.91,1,1.01),
                           (-1.01,-1,-.8,0,.8,1,1.01)):
            m.new([amount(at=(x,y,-1))])
            vals = m.show()
            inside = abs(x)<=1 and abs(y)<=1
            require(len(vals)==int(inside),"Screen edge")
            if inside:
                n = vals[0]
                mx,my = 1+5*(1+2*.574),1+10*64/72
                rawx,rawy = (1+x)*200,114-y*120
                px = max(mx,min(400-mx,rawx))
                py = my+24 if rawy<my else min(240-my,rawy)
                require(n[:3]==(7,123,0xFF00D7FF) and near(n[3:],(px,py,1.25,1.25,0),.0001),
                        "Initial projected placement")
            out["projected" if inside else "outside"] += 1
        for point in ((0,0,0),(0,0,-.00009),(0,0,1),(0,float("inf"),-1),(float("nan"),0,-1)):
            m.new([amount(at=point)])
            require(not m.show(),"Invalid or behind")
            out["invalid"] += 1
        m.new([amount(fixed=True)])
        require(m.show(state=4)[0][3:5]==(200,130),"Fixed placement independent of the camera")
    for index,axis in enumerate(((-1,0),(1,0),(0,1),(0,-1))):
        for dist in (.74,.79,.82,.87,.89,.97):
            for seq in (42,43,44):
                x,y = axis
                m.new([amount()])
                m.put(COPIED+48,pack(dist*x,dist*y,0))
                n = m.show(stamp=42)[0]
                m.put(COPIED+48,pack(1.25*x,1.25*y,0))
                labels = m.show(stamp=seq,age=14)
                expected = seq==43 and dist>=(.8 if y else .88)
                require(bool(labels)==expected and (not expected or labels[0][3:5]==n[3:5]),
                        "One-frame edge carry")
                m.put(COPIED+48,pack(0,0,0))
                labels = m.show(stamp=seq+1,age=32)
                raw = 114-120*dist*y
                bias = my+24-raw if raw<my else 0
                require(near(labels[0][3:5],n[3:5] if expected else (200,114+bias),.0001),
                        f"Re-entry anchor {dist} {axis} {seq} {n} {labels}")
                out["carried" if expected else "gap"] += 1
        m.new([amount(at=(.95*axis[0],.95*axis[1],-1))])
        m.show(stamp=1)
        m.put(COPIED+48,pack(-axis[0]*3,-axis[1]*3,0))
        require(not m.show(age=16,stamp=2),"Opposite edge")
        m.put(COPIED+48,pack(0,0,0))
        require(not m.show(age=770,stamp=3),"Fade debut after a gap")
    for blocked in (1,2,3,4,6):
        for age in (0,769,770,1099):
            m.new([amount()])
            require(not m.show(stamp=1,state=blocked),"Missing view")
            require(bool(m.show(stamp=2,age=age))==(age<770),"Late appearance gate")
            out["resume_checks"] += 1


def font_choices(m,out):
    choose = m.find("ModernFontValue")
    for size,order,symbol,initial in ((0,(3,1,0,2,4),"fontWeight",3),(1,tuple(range(6,19)),"fontSize",10)):
        lo = 6 if size else 1
        last = lo+len(order)-1
        state = m.state(symbol,4)
        require(m.run(choose,size,0)==initial,"Initial font choice")
        for k in range(lo,last+1):
            for step in (0,1,2,-1,-7):
                m.put(state,u32(order[k-lo]))
                target = lo+(k-lo+(step>0)-(step<0))%len(order)
                require(m.run(choose,size,step&0xFFFFFFFF)==target and m.word(state)==order[target-lo],
                        "Wire font choice")
                out["font"] += 1
        m.put(state,u32(order[initial-lo]))
    m.prepare()
    require(m.camera()==5,"Spread camera")
    for prior,style in product((0,1,2,3,4),(0,1,2,3,4)):
        # Different lane anchors meet at the center by shifting the second hit.
        m.new([amount(12,style=prior),amount(23,style=style,serial=8,at=(.12,-1/3,-1))])
        a,b = m.show()
        shift = (prior in (0,3) and style==1) or (prior==1 and style==3)
        expected = (220.74,114) if shift else (224,148) if style==2 else (200,114)
        require(near(a[3:5],(200,108 if prior==2 else 114)) and near(b[3:5],expected,.0001),
                f"Debut separation {prior} {style} {a} {b}")
        m.put(COPIED+48,pack(-.1,0,0))
        other = m.show(stamp=2)[1]
        require(near(other[3:5],(expected[0]-20,expected[1]),.0001),"Fixed displacement")
        m.put(COPIED+48,pack(0,0,0))
        out["shift" if shift else "plain"] += 1


def palette(m,out):
    m.prepare()
    require(m.camera()==5,"Palette camera")
    for style,zone,scale in product(range(13),(44,45,255),(.6,1,1.8)):
        m.new([amount(317,zone=zone,style=style)])
        small = style in (0,10,11) and zone!=45
        ink = (0xFFFFFF if small else 0x00D7FF)
        if style in (1,4,5,6,7,8,9):
            ink = 0x328CFF
        ink = {2:0xFF8BD0,3:0x5AE870,11:0xFF8AB5,12:0xFFD683}.get(style,ink)
        for age in (0,275,549,550,770,1099):
            n = m.show(age=age,stamp=age+1,scale=scale)[0]
            size = scale*(1 if small else 1.25)
            alpha = 255 if age<=770 else (255*(1100-age)+165)//330
            glow = {10:1,11:-1}.get(style,0)*max(0,550-age)/550
            require(n[:3]==(7,317,ink+(alpha<<24)) and near(n[5:],(size,size,glow),.00001),
                    "Style, threshold, scale or critical clock")
            out["palette"] += 1
        require(m.word(LAYER+3840)==m.word(LAYER+3844)==1 and m.word(LAYER+36)==1100 and
                m.word(LAYER+57,1)==1 and m.word(LAYER+58,1)==0 and
                m.word(LAYER+4360)==int(style in (0,3)) and m.word(LAYER+4380)==1100,
                "Layer storage")


def upper(m,out):
    m.prepare(stamp=40)
    pose(m)
    m.put(m.record+200,pack(-2,7,-10,1))
    for off in (28,44,48,52,60,148,152,156,160,196):
        val = m.word(WINDOW+off)
        m.put(WINDOW+off,u32(val^1))
        tail(m,40)
        require(m.word(m.depth)==1,"Rejected frame must leave the queue untouched")
        m.put(WINDOW+off,u32(val))
        out["outer_refusal"] += 1
    # A newer stamp is required once any callback has passed the outer guard.
    m.prepare(stamp=99)
    m.put(m.record+200,pack(-2,7,-10,1))
    first = tail(m,100)
    require(len(first)==1 and first[0][1:]==(17,0xFF00D7FF,200,114,1.25,1.25,0)
            and not m.word(m.depth),"Joined hit to upper-frame label")
    progress = m.find("ModernDigitsProgress")
    require(m.run(progress)==70,"Soft mailbox handoff")
    pose(m,19)
    seq = m.word(m.packet+12)
    require(tail(m,100,20)==first and m.word(m.depth)==1 and m.word(m.packet+12)==seq,"Duplicate frame")
    second = tail(m,101,20)
    require(len(second)==2 and second[1][1]==19 and not m.word(m.depth) and
            m.word(m.packet+12)==seq+1,"Next stamp")
    for j,ms in enumerate((200,549,550,769,770,771,830,1000,1099,1100,1119,1120)):
        if ms in (1100,1120):
            require(len(tail(m,102+2*j,ms,-1))==(2 if ms==1100 else 1),"Last tick before expiry")
            out["last_tick"] += 1
        numbers = tail(m,103+2*j,ms)
        expected = [(v,ms-born) for v,born in ((17,0),(19,20)) if ms-born<1100]
        require(len(expected)==len(numbers),"Lifetime and expiry")
        for n,(v,age) in zip(numbers,expected):
            elapsed = max(age-770,0)
            alpha = (255*(330-elapsed)+165)//330
            x,y = (200,114) if v==17 else (176,74)
            require(n[1]==v and n[2]>>24==alpha and near(n[3:5],(x,y-elapsed*24/330),.0001),
                    "Fade and movement")
        out["timeline"] += 1
    require(not m.word(m.find(lambda name:name.endswith("SoftDigitsL9availableE"))),"Empty retirement frame")
    stamp = m.word(m.packet+12)
    tail(m,154,1130)
    require(m.word(m.packet+12)==stamp,"Quiescent after the final empty frame")
    queue(m,amount=99,contact=False)
    fallback = tail(m,155,1131)
    require(len(fallback)==1 and fallback[0][1]==99 and fallback[0][3:5]==(200,130),
            "Joined and fixed positions")
    m.put(m.current,u32(3))
    pose(m,88)
    first = tail(m,155,1132)
    require(len(first)==1 and first[0][1]==88 and m.word(m.packet+8)==3,"Epoch change")
    m.put(m.current,u32(4))
    pose(m,71)
    tail(m,156,1133)
    require(m.word(m.depth)==1 and m.word(m.packet+8)==3,"Disabled epoch")
    out["joined"] += 1


def survey(programs,guests):
    results = {}
    for pin,data in guests:
        m = Digits(pin,data)
        out = Counter()
        admission(m,programs,out)
        coordinates(m,out)
        font_choices(m,out)
        palette(m,out)
        upper(m,out)
        out["linked_calls"] = m.calls
        results[m.region+"-"+m.build] = dict(out)
    require(len(results)==6 and all(r==next(iter(results.values())) for r in results.values()),
            "Different projection coverage")
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked)),sort_keys=True))


if __name__=="__main__":
    main()
