"""Join status commits and effect rows to the v1.2.8 observers. The result stops at label layout."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

from damage_policy import Display,palette,HEAP,FRAME
from enemy_parameters import paired
from enemy_damage import parse
from geometry_probes import ACTOR,STATE,points
from hitzone_probes import half
from layout_members import stock
from linked_model import profiles
from mef_members import poison_rows
from native_index import require
from replay_native import u32,h16
from roster_probes import byte,put
from status_probes import Status,lookup
from verify_ports import images

MODEL = HEAP+0x20000
MAP = MODEL+264
BANK = MODEL+0x2000
ROOT = MODEL+0x10000
PARAM = ROOT+0x2000
BURST = PARAM+0x1000
MEF = PARAM+0x2000
IDS,ARRAY,ROW = MEF+0x1000,MEF+0x2000,MEF+0x3000
REGS,TICK = ROW+0x1000,ROW+0x2000
VIRTUAL = 0xE00000
KEYS = {
    "jpn":(0x90A224,0x901180,0x909B64,0xCE51C4,0xF1A230),
    "usa":(0x9209C0,0x917920,0x920300,0xD028A0,0xF3A020),
    "eur":(0x9209F8,0x917958,0x920338,0xD028F0,0xF3A020),
}


class Observer(Display):
    def __init__(self,pin,data):
        super().__init__(pin,data)
        self.tick,self.blast,self.caller,self.getter,self.root = KEYS[self.region]
        self.finish = self.tick+0x1A0
        self.page(VIRTUAL,128)
        self.page(self.root)
        self.before = self.find("SharedPoisonBefore")
        self.after = self.find("SharedPoisonAfter")
        self.finished = self.find("SharedPoisonFinished")
        self.post = self.find("SharedBlastCommitPolicy")
        self.count = self.find("shared_poison_pending")
        self.feature_alt = self.state("alternateBubbleSupported",1)
        self.model()

    def model(self):
        put(self,ACTOR+0xE28,STATE)
        put(self,ACTOR+0xC7C,ACTOR)
        byte(self,ACTOR+0xC8A,2)
        put(self,ACTOR,VIRTUAL)
        put(self,VIRTUAL+84,self.getter)
        put(self,ACTOR+0xF0,MODEL)
        put(self,ACTOR+0x224,BANK)
        put(self,ACTOR+0x228,MAP)
        put(self,MODEL+104,4)
        self.put(MAP,bytes([1])*256)
        self.put(BANK-8,u32(168)+u32(4))
        self.put(BANK+168+8,points(0,2,0)+u32(0)+points(-1,0,0)+u32(0)+points(0,0,0.5)+u32(0)+points(4,8,16))
        self.put(ACTOR+0xB0,points(1,0,0)+u32(0)+points(0,1,0)+u32(0)+points(0,0,1)+u32(0)+points(5,6,7))
        put(self,ACTOR+0xC80,MEF)
        self.put(MEF+100,b"MEF\0"+u32(9))
        put(self,MEF+112,1)
        put(self,MEF+124,ARRAY)
        put(self,MEF+128,IDS)
        half(self,MEF+132,1003)
        half(self,IDS+2004,0)
        put(self,ARRAY,ROW)
        self.put(ROW+12,struct.pack("<4H",1002,8,0,3))
        self.put(ROW+32,points(1,2,3))
        byte(self,STATE+0x1C0,1)
        self.put(STATE+0x1CA,bytes(2))
        put(self,self.root,ROOT)
        put(self,ROOT+4,ROOT+512)
        put(self,ROOT+512,ROOT+1024)
        put(self,ROOT+1024+180,PARAM)
        put(self,PARAM+84,BURST)
        half(self,BURST+12,105)
        self.put(BURST+16,(u32(3)+points(1,2,3)+u32(0))*8)

    def start(self,old=18,amount=8,tick=TICK,delta=None):
        put(self,STATE+0x3E8,old)
        half(self,STATE+0x7A6E,amount)
        self.put(REGS,u32(ACTOR)+u32((-amount if delta is None else delta)&0xFFFFFFFF)+bytes(8)+
                 u32(ACTOR)+bytes(20)+u32(ACTOR+0xE28))
        self.run(self.before,REGS,tick)

    def end(self,hp,tick=TICK):
        put(self,STATE+0x3E8,hp)
        self.run(self.after,tick)

    def final(self,hp,ordinary=0,ret=0,tick=TICK,actor=ACTOR):
        put(self,STATE+0x3E8,hp)
        self.run(self.finished,actor,tick+24,ordinary&0xFFFFFFFF,ret)

    def burst(self,slot=0,amount=105,old=0,marker=3,caller=True,regs=None,frame=None):
        loc = STATE+0x4B0+slot*2
        if regs is None:
            regs = [loc,old+amount,0,0,ACTOR,STATE+0x4B0,amount]+[0]*6
            frame = bytes(28)+u32(self.caller if caller else 0)
        byte(self,STATE+0x7AB8,slot)
        byte(self,STATE+0x7AB9,marker)
        half(self,loc+4,old)
        self.put(FRAME,bytes(8)+struct.pack("<13I",*regs[:13])+bytes(8)+frame)
        self.run(self.post,FRAME,0)
        require(self.word(FRAME+64)==self.blast+4 and self.word(loc+4,2)==(old+amount)&65535,
                "Displaced blast store")


def check(m,amount,style=2,xyz=(2,10,17.5)):
    hit = m.take()
    if not amount:
        require(hit is None,"Unexpected status event")
        return
    require(hit[:7]==(amount,255,style,0,0,0,0) and hit[-1]==1 and
            struct.pack("<3I",*hit[7:10])==points(*xyz),"Status event and transformed attachment")
    palette(m,hit)

class Observe(Status):
    def __init__(self,program,region,row):
        super().__init__(program,region,row)
        self.pcs = {row[15953]+k:k for k in (0x8F4,0x920,0xA80,0xA94)}
        self.pcs[row[15871]+112] = 112
        self.captures.update({pc:("observe",k) for pc,k in self.pcs.items()})

    def _visit(self,uc,pc,size,arg):
        if pc in self.pcs:
            base = STATE+0x4B4+2*self.get(STATE+0x7AB8,1)[0]
            self.states[self.pcs[pc]] = (self.word(STATE+0x3E8),self.get(STATE+0x7AB9,1)[0],
                                       int.from_bytes(self.get(base,2),"little"),uc.reg_read(self.a.UC_ARM_REG_LR))
        super()._visit(uc,pc,size,arg)


def commits(m,v,n):
    require((v.row[15953]+0x8F4,v.row[15871]+112,v.row[15953]+0x234,v.row[24253]+184)==
            (m.tick,m.blast,m.caller,m.getter),"Profile sites and native calls")
    for hp,protect,restore,shot,burst in product((1,5,8,9,58,1000),(0,1),(0,1),(0,1),(0,1)):
        v.states = {}
        v.fresh()
        v.rows()
        put(v,STATE+0x3E8,hp)
        if shot:
            v.resolve()
        v.tick()
        put(v,STATE+0x1B4,protect)
        byte(v,STATE+0x41A,restore)
        half(v,STATE+0x4EC,53 if burst else 0)
        v.commit(True)
        require((112 in v.states)==bool(burst),"Blast reached")
        if burst:
            r,_,_,frame = v.snap["observe",112]
            _,marker,old,_ = v.states[112]
            require(marker==3 and v.get(STATE+0x7AB9,1)==b"\0" and r[6]==105 and
                    int.from_bytes(frame[28:32],"little")==m.caller,"Transient marker and call")
            m.burst(1,r[6],old,marker,regs=r,frame=frame)
            check(m,105,3)
            n["blast_stores"] += 1
        r,_,sp,_ = v.snap["observe",0x8F4]
        require(r[0]==r[4]==ACTOR and r[10]==ACTOR+0xE28 and r[1]==0xFFFFFFF8
                and v.states[0x8F4][0]==hp,"Native poison call")
        after = v.states[0x920][0]
        finish = 0xA80 if 0xA80 in v.states else 0xA94
        final,_,_,lr = v.states[finish]
        r,_,end_sp,_ = v.snap["observe",finish]
        require(end_sp==sp and r[4]==ACTOR,"Same native invocation")
        m.start(hp)
        m.end(after)
        require(m.word(m.count)==int(not after),"Hold a zero result")
        m.final(final,r[9],lr if finish==0xA94 else 0)
        require(not m.word(m.count),"Retire pending poison")
        expected = hp-(after or final)
        check(m,expected)
        n["ticks"] += 1
        n["held"] += not after
        n["restored"] += bool(not after and final)
        n["no_drop"] += not expected

def mismatches(m,n):
    for previous,delta,should in ((0,105,105),(0,0,0),(32662,105,105),(32663,105,0),(65500,105,0),
                                  (0,0x8001,0),(0,104,0)):
        m.burst(old=previous,amount=delta)
        check(m,should,3)
    for opts in (dict(slot=8),dict(marker=2),dict(caller=False)):
        m.burst(**opts)
        check(m,0)
    for addr,val in ((ACTOR+0xC7C,0),(ACTOR+0xC8A,1),(ACTOR+0xF0,0),(ACTOR+0x224,0),
                     (ACTOR+0x228,0),(VIRTUAL+84,m.getter+4),(MODEL+104,3),(BANK-8,164),
                     (BANK-4,5),(MAP+3,4),(BANK+168+56,0x7FC00000),(BANK+168+8,0x7F800000)):
        before = m.get(addr,4)
        put(m,addr,val)
        m.burst()
        check(m,0)
        m.start()
        m.end(10)
        check(m,0)
        m.put(addr,before)
        n["rejected_attachments"] += 2
    byte(m,MAP+3,255)
    m.start()
    m.end(10)
    check(m,0)
    m.burst()
    check(m,105,3,(6,8,10))
    m.model()
    for p in (MEF+100,MEF+104,MEF+112,MEF+124,MEF+128,MEF+132,IDS+2004,ROW+12,ROW+14,ROW+16,ROW+18,ROW+32):
        m.deny = p
        m.start()
        m.end(10)
        check(m,0)
    m.deny = None
    for code in (17,18):
        byte(m,STATE+0x1C0,code)
        m.put(STATE+0x1CA,bytes((10,97)))
        for flag in (0,1):
            byte(m,m.feature_alt,flag)
            m.start()
            m.end(10)
            check(m,8*flag,xyz=(-241,8,-15.5))
    m.model()
    for initial,amount,after,delta in ((0,8,0,-8),(18,8,9,-8),(18,8,10,-9),(18,8,18,-8),(18,0,16,0)):
        m.start(initial,amount,delta=delta)
        m.end(after)
        require(not m.word(m.count),"Bad tick held")
        check(m,0)
    for model in (1,24,83,110,111):
        byte(m,STATE+0x1C0,model)
        m.start(5)
        m.end(0)
        m.final(1,-1)
        check(m,5 if model==1 else 0)
    m.model()
    for i in range(9):
        m.start(5,tick=TICK+32*i)
        m.end(0,tick=TICK+32*i)
        require(m.word(m.count)==min(8,i+1),"Eight pending receipts")
    m.start(7)
    m.end(0)
    require(m.word(m.count)==8,"Replace same stack")
    for i in range(8,-1,-1):
        m.final(0,tick=TICK+32*i)
        check(m,0 if i==8 else 5 if i else 7)
    require(not m.word(m.count),"Release all receipts")
    m.start(8)
    m.end(0)
    put(m,m.generation,3)
    m.final(0)
    check(m,0)
    require(not m.word(m.count),"Retire stale generation")


def transformed(point):
    x,y,z = point
    return 4-y,8+2*x,16+z*0.5


def actual(m,poisons,blasts,n):
    for path,data,start,joint,xyz in poisons:
        m.put(ROW+8,data[start:start+72])
        m.put(MAP,b"\xff"*256)
        byte(m,MAP+joint,1)
        m.start()
        m.end(10)
        check(m,8,xyz=transformed(xyz))
        n["poison_rows"] += 1
    for amount,data in blasts:
        m.put(BURST,data)
        for slot in range(8):
            joint,*xyz = struct.unpack_from("<i3f",data,16+20*slot)
            require(0<=joint<=255,"Expected a directly representable joint in these profiles")
            m.put(MAP,b"\xff"*256)
            byte(m,MAP+joint,1)
            m.burst(slot,amount)
            check(m,amount,3,transformed(xyz))
            n["blast_rows"] += 1
    m.model()


def inputs(titles,reg):
    poisons = list(poison_rows(stock(titles,reg)))
    blasts = []
    for d,t in paired(titles,reg).values():
        q = parse(d,t)
        if q.blast:
            at = q.tuned[100]
            blasts.append((q.blast[6],t[at:at+176]))
    require(len(poisons)==110 and len(blasts)==109,"Expected the measured attachment population")
    return poisons,blasts

def survey(programs,guests,titles):
    rows = lookup(programs)
    copies = {}
    result = {}
    for pin,data in guests:
        m = Observer(pin,data)
        v = Observe(programs[m.region],m.region,rows[m.region])
        if m.region not in copies:
            copies[m.region] = inputs(titles,m.region)
        n = Counter()
        commits(m,v,n)
        mismatches(m,n)
        actual(m,*copies[m.region],n)
        n["linked_calls"] = m.calls
        result[m.region+"-"+m.build] = dict(n)
    require(len(result)==6 and all(r==next(iter(result.values())) for r in result.values()),"Status profile mismatch")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    p.add_argument("--titles",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(survey(images(a.config),profiles(a.linked),a.titles),sort_keys=True))


if __name__=="__main__":
    main()
