"""Drive the actual Q20 and Q21 callbacks through synthetic camera, UI and inventory state."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

from entry_checks import recover
from linked_model import Guest, HEAP, profiles
from native_index import require
from replay_native import ARENA, RETURN, STACK, u32, h16
from reward_probes import (lookup, simulate, cell, real, SAVE, QUEST, RESULT, MANAGER, CARD, DEFS, TEST,
                           CAM, PLAYER, DATA, ZONE, MASK)
from startup_model import catalog
from stock_flow import BASE, REGIONS, TEXT_END
from verify_ports import images

# Panel, HUD, local player, save, team and sound roots. Last two columns are skip and finish.
ROOTS = {
    "jpn": (0x107de84,0x1062ed4,0x106c3f4,0xfb02a8,0xf98f08,0xfad88c,0xab7c84,0xab75f4),
    "usa": (0x109ec94,0x108260c,0x108bb8c,0xfcf7ec,0xfb83e8,0xfccd6c,0xacede0,0xacdad8),
    "eur": (0x109ec94,0x108260c,0x108bb8c,0xfcf7ec,0xfb83e8,0xfccd6c,0xacee34,0xacdb2c),
}
AH,HOME,DATA_A,ROSTER = HEAP+0x30000,HEAP+0x40000,HEAP+0x50000,HEAP+0x70000
MAIN,TAIL,CLOCK,NODE = HEAP,HEAP+0x200,HEAP+0x400,HEAP+0x800
SPANS = {4672:0x28,11164:0x48,11722:0x20,13480:0x18,13578:0x14,15854:0x100,15936:0x24,
         16499:0x30,18641:0x50,18646:0x80,18670:0x9c,18863:0x44,18921:0x134,19092:0x74,
         20087:0x98,21369:0xb8,21719:0xa8,21732:0xb4,21785:0x3c,21788:0x114,21812:0x54,
         21862:0xb4,24319:0x64,25621:0x40,"receipt":0xc0}
FLAGS = 0x38000013


class Results(Guest):
    def __init__(self,pin,blob,stock,r):
        super().__init__(pin,blob)
        self.r = r
        self.counts = Counter()
        self.calls_by_id = Counter()
        self.lang = 1
        self.pc = {v[0]:k for k,v in catalog(self.region).items() if v[0].startswith(("Q20","Q21"))}
        self.panel,self.hud,self.actor,self.save,self.team,self.cue,self.skip,self.finish = ROOTS[self.region]
        end = TEXT_END[REGIONS.index(self.region)]
        for key,n in SPANS.items():
            p = r[key]
            require(BASE<=p<p+n<=end,"Regional code bounds")
            self.page(p,n,execute=True)
            self.cpu.mem_write(p,stock[p-BASE:p-BASE+n])
            self.cpu.hook_add(self.u.UC_HOOK_CODE,self.enter,key,begin=p,end=p)
        for p in [*self.pc.values(),self.skip,self.finish]:
            self.page(p,8,execute=True)
        for p,n in ((r["items"],0x790*20),(r["list"],88),(self.word(r[21732]+0xb0),428),
                    (self.word(r[11164]+0x40),8)):
            require(end<=p<p+n<=BASE+len(stock),"Regional data bounds")
            self.page(p,n)
            self.put(p,stock[p-BASE:p-BASE+n])
        self.page(self.panel,0x140)
        self.page(self.hud,0x300,writable=True)
        for origin,dest in ((self.actor,AH),(self.save,SAVE),(self.team,HOME),(self.cue,TEST),
                            (self.word(r[21862]+0xac),TEST),(r["zone"],ZONE),(r["pad"],DATA),(r["manager"],ROSTER),
                            (r["species"],DEFS),(r["camera"],CAM),(r["quest"],QUEST)):
            self.page(origin)
            self.put(origin,u32(dest))
        # Only text shaping, locale and final audio delegates are substituted.
        for pc in (r[20099],r[4655],r[18892],r[18912]):
            self.delegate(pc,lambda *_:0)
        self.delegate(self.find("StartMenuLocale"),lambda *_:self.lang)
        self.hid = self.find("hidSharedMem",local=False)
        self.put(self.hid,u32(TEST))
        self.vfp = [getattr(self.a,"UC_ARM_REG_S"+str(i)) for i in range(32)]
        self.cpu.hook_add(self.u.UC_HOOK_MEM_WRITE,self.watch)

    def enter(self,uc,pc,size,key):
        self.calls_by_id[key] += 1

    def watch(self,c,kind,p,n,value,_):
        if not (ARENA<=p<p+n<=ARENA+0x200000 or HEAP<=p<p+n<=HEAP+0x400000 or
                0x07000000<=p<p+n<=0x08000000 or self.hud+0x274<=p<p+n<=self.hud+0x276):
            raise ValueError("Unexpected write in result callback")

    def private(self,key,size=1):
        return self.find(f"_ZN3QoL7ActionsL{len(key)}{key}E",size=size)

    def replay(self,part,args,*,expect=None,change=None,cpsr=FLAGS):
        name = ("Q20" if part in ("Panel","Target") else "Q21")+part+"Replay"
        c,a = self.cpu,self.a
        self.events.clear()
        self.calls_by_id.clear()
        state = [args.get(i,0x6010+i) for i in range(13)]
        fp = [0x41a05a00+i for i in range(32)]
        dest = expect or self.pc[name]+4
        c.reg_write(a.UC_ARM_REG_CPSR,FLAGS)
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,RETURN)
        for reg,val in zip(self.regs+self.vfp,state+fp):
            c.reg_write(reg,val)
        self.put(STACK-0x4000,bytes(0x4100))
        try:
            c.emu_start(self.find(name),dest,count=3000000)
        except self.u.UcError as exc:
            raise ValueError(f"{name} stopped at 0x{c.reg_read(a.UC_ARM_REG_PC):08X}") from exc
        require(c.reg_read(a.UC_ARM_REG_PC)==dest and c.reg_read(a.UC_ARM_REG_SP)==STACK,
                "Wrong continuation or stack in "+name)
        if part=="Move":
            require(c.reg_read(a.UC_ARM_REG_LR)==self.pc[name]+4,"Missing cursor link")
        else:
            require(c.reg_read(a.UC_ARM_REG_LR)==RETURN and c.reg_read(a.UC_ARM_REG_CPSR)==cpsr,
                    "Flags or link in "+name)
        for i,val in (change or {}).items():
            state[i] = val
        require(all(c.reg_read(reg)==v for reg,v in zip(self.regs+self.vfp,state+fp)),
                "Replay frame in "+name)
        self.counts[part] += 1


def bind_actor(m):
    m.put(HOME+0xaa8,u32(1))
    m.put(HOME+0xa98,u32(PLAYER))
    m.put(PLAYER+0xe30,u32(DATA))
    m.put(ZONE+0x2b,[1])
    m.put(ZONE+0x2f,[0])
    m.put(ZONE+0xc90,u32(7))
    for i in range(2):
        actor,body = AH+0x1000*(i+1),DATA_A+0x8000*i
        m.put(ROSTER+0x18+i*4,u32(actor))
        m.put(actor+0xe28,u32(body))
        m.put(body+0x1c0,[i+1])
        m.put(DEFS+4*(i+1),u32(DEFS+0x400+i*4))
        m.put(DEFS+0x400+i*4,u32(CARD+0x80*i))
        m.put(CARD+0x80*i,u32(1))


def target(m):
    enable,held,edge = [m.private(k) for k in ("targetOn","held","edge")]
    req = m.hud+0x274

    def press(on=1,prior=0,down=1,local=1,mode=0):
        m.put(enable,[on])
        m.put(held,[prior])
        m.put(TEST+28,u32(0x1000 if down else 0))
        fire = bool(on and local and down and not prior)
        value = mode or int(on and local and (fire or bool(m.word(req,2))))
        flags = FLAGS&0x3fffffff | (value&0x80000000 if value else 0x40000000)
        m.replay("Panel",{0:mode,5:m.hud,7:AH if local else AH+4},change={6:value},cpsr=flags)
        require(m.word(held,1)==down and m.word(edge,1)==fire,"Edge state")

    for pending in (0,1,256):
        m.put(req,h16(pending))
        for args in product((0,1),(0,1),(0,1),(0,1),(0,1,2,0x80000000)):
            press(*args)
    for current,first,second in product(range(4),range(9),range(9)):
        m.put(req,h16(256))
        m.put(CAM+0xed5,[current])
        for i,bad in enumerate((first,second)):
            p = DATA_A+0x8000*i
            m.put(m.hud+0x26e+i,[0x20 if bad==1 else 0])
            m.put(p+0x14c,[6 if bad==2 else 7])
            m.put(p+0x3e8,u32(0 if bad==3 else MASK if bad==4 else 1))
            m.put(p+0x1ca,[11 if bad==5 else 0])
            m.put(p+0x7eec,[int(bad!=6)])
            m.put(p+0x556,[int(bad==7)])
            m.put(p+0x1dd,[int(bad==8)])
        press()
        allowed = current<3 and not(first and second)
        pick = 1 if not first and current!=1 else 2 if not second and current!=2 else 0
        want = (0,1,256)[pick] if allowed else 256
        m.replay("Target",{5:m.hud,9:m.r["camera"]},change={12:0})
        require(m.word(req,2)==want and not m.word(edge,1) and m.word(CAM+0xed5,1)==current,
                "Target decision")
        m.put(req,h16(1))
        m.replay("Target",{5:m.hud,9:m.r["camera"]},change={12:0})
        require(m.word(req,2)==1 and not m.calls_by_id,"Edge reused")

def ui(m):
    m.put(m.panel,u32(MAIN)+u32(TAIL)+u32(CLOCK))
    for base,key in zip((MAIN,TAIL,CLOCK),(0xd4419de3,0x0e198b8c,0xdb332c5c)):
        m.put(base,u32(key))
        m.put(base+0x14,u32(HOME))
        m.put(base+0x2c,real(200 if base==MAIN else 240))
        m.put(base+0x44,u32(0x400 if base==MAIN else 0))
    m.put(HOME+0x1c,bytes(8))

    def node(index,key,kind,offset=None,layer=None):
        p = NODE+index*0x400
        m.put(p,u32(key)+u32(0)+u32(p+0x100)+u32(p+0x200)+u32(kind)+u32(p+0x280))
        m.put(p+0x100,u32(1)+real(88))
        m.put(p+0x288,u32(p+0x300)+u32(p+0x380))
        if layer:
            m.put(m.panel+offset,u32(layer)+u32(p))
        return p
    for i,key in enumerate((0xd3cead81,0xa4c99d17,0x3dc0ccad,0x4ac7fc3b,0xd4a36998,0xef643221,
                            0x106ffff9,0x61974b81)):
        node(i,key,2,0x1c+8*i,(MAIN,TAIL,CLOCK)[min(i//3,2)])
    for i,key in enumerate((0x10e759ad,0x2da06b1f,0x3c6812e6,0xc6cf6b58,0x7a127f9b,0x86618eae,0x89ee0817)):
        node(8+i,key,1,0xe4+8*i,TAIL if i else MAIN)
    timer = node(15,0xb1f4dc9f,1)
    m.put(CLOCK+8,u32(timer))
    group = node(16,0x5aa75b89,1,0xbc,MAIN)
    link = group+0x20
    for i,key in enumerate((0x2fed60c6,0x10c042af,0x89c91315)):
        child = node(17+i,key,0)
        m.put(link,u32(child))
        m.put(child+0x1c,u32(group))
        m.put(child+0x124,real(77))
        link = child+0x14
    m.put(link,u32(0))


def grid(m,kind=1,rows=((1,1),),*,lang=1,broken=False,initialize=True):
    if initialize:
        ui(m)
    m.lang = lang
    m.put(m.private("rewardsOn"),[1])
    m.put(RESULT,bytes(0x1600))
    m.put(RESULT+4,bytes([kind,0,0]))
    start = RESULT+(0x4a if kind==1 else 0x10a)
    m.put(start,b"".join(cell(*v) for v in rows))
    m.put(RESULT+(0x10a if kind==1 else 0x4a),cell(1,1))
    m.replay("Stage",{4:RESULT},change={0:0})
    m.put(RESULT+5,[1])
    m.replay("Stage",{4:RESULT},change={0:1})
    if broken:
        m.put(NODE,u32(0))
    approved = not broken and 1<=lang<=(2 if m.region=="jpn" else 5)
    empty = not any(item for item,qty in rows)
    m.replay("Rows",{5:RESULT},change={0:(2 if empty else 1) if approved else 0})
    require(m.calls_by_id[18641]==approved,"Bound reward grid")
    m.replay("Paint",{})
    require(m.calls_by_id[18921]==approved and m.calls_by_id[11164]==4*approved and
            m.calls_by_id[18863]==5*approved,"Panel paint route")
    timer = NODE+15*0x400+0x104
    width = NODE+17*0x400+0x124
    require(m.get(timer,4)==real(52 if approved else 88) and m.get(width,4)==real(113 if approved else 77)
            and m.get(TAIL+0x2c,4)==real(146 if approved else 240),"Panel geometry")
    if approved:
        require(m.get(m.private("view",8),8)==u32(RESULT)+bytes([kind,not empty,1,not empty]),
                "Reward view state")
        require(all(m.word(NODE+i*0x400+0x138)==(0xfff0f0f0 if empty==(i==4) else 0xff646464)
                    for i in range(5)),"Action tints")
    return start


def restore(m,stale=False):
    width = NODE+17*0x400+0x124
    if stale:
        m.put(width,real(59))
    m.replay("Reset",{7:m.panel},change={4:0})
    require(m.get(width,4)==real(59 if stale else 77) and m.get(TAIL+0x2c,4)==real(240)
            and m.get(NODE+15*0x400+0x104,4)==real(88),"Reset geometry")


def appearance(m):
    for kind,lang,empty in product((1,2),range(7),(False,True)):
        grid(m,kind,() if empty else ((1,1),),lang=lang)
        restore(m)
    grid(m,broken=True)
    restore(m)
    for key in (0,1,2,3):
        grid(m)
        m.put(DATA+0x348,u32(key))
        m.replay("Move",{4:RESULT,0:RESULT+6},change={0:int(key!=0)})
        require(m.calls_by_id[20087]==1 and m.word(RESULT+6,1)==(2 if key&1 else 0),"Bulk row neighbor")
        m.put(DATA+0x348,u32(0))
        restore(m,stale=key==3)

def transfer(m):
    char = SAVE+m.r["char"]
    start = char+0x15e
    queue = QUEST+m.r["appraisal"]
    base = [(2,99)]*1200
    tests = [((1,1),0,2),((1,99),0,0),((1,100),0,2),((1,100),0,1),((1,7),0,3),
             ((36,1),149,0),((36,1),150,0),((36,150),0,0),((36,151),0,0),((36,2),149,1),
             ((1,0),0,1),((1,-1),0,1),((0x790,1),0,1),((87,1),0,4)]
    for kind in (1,2):
        for (item,qty),count,layout in tests:
            old = list(base)
            old[:2] = {0:base[:2],1:[(0,0),(2,99)],2:[(0,0)]*2,3:[(1,98),(2,99)],
                       4:[(87,1),(0,0)]}[layout]
            expected = old
            left = qty
            staged = item==36 and qty+count<=150
            if staged:
                left = 0
            elif item==1 and qty>0 and layout:
                expected,_,left,_ = simulate(old,item,qty)
            done = left!=qty
            empty = done and not left
            m.put(char+0xf220,bytes(244))
            m.put(start,b"".join(cell(*v) for v in old))
            m.put(queue-2,h16(0xabcd)+bytes(300)+h16(count)+h16(0x5a5a))
            # The last cell must be visited even if all preceding IDs were zero.
            slot = grid(m,kind,[(0,0)]*47+[(item,qty)])+47*4
            m.put(TEST+0x88,u32(MANAGER))
            m.replay("Accept",{4:RESULT,7:kind-1},change={0:0},expect=m.finish if empty else m.skip)
            require(m.get(slot,4)==cell(0 if empty else item,left)
                    and m.get(RESULT+(0x10a if kind==1 else 0x4a),4)==cell(1,1),"Reward remainder")
            require(m.calls_by_id[19092]==1 and m.calls_by_id[18641]==1 and
                    m.calls_by_id[18670]==int(staged) and m.calls_by_id[21812]==int(item==1 and done),
                    "Native reward route")
            require(m.get(start,4800)==b"".join(cell(*v) for v in expected) and
                    [e[-1] for e in m.events if e[0]==m.r[4655]]==[31 if done else 3],"Deposit or cue")
            final = count+qty if staged else count
            want = h16(0xabcd)+bytes(2*count)+h16(36)*(final-count)+bytes(300-2*final)+h16(final)+h16(0x5a5a)
            require(m.get(queue-2,306)==want,"Appraisal queue or adjacent halfwords")
            restore(m)
    for kind in (1,2):
        # Interleave 12 of each type. The last appraisal must stay because 11 fills the queue.
        m.put(char+0xf220,bytes(244))
        m.put(start,bytes(4800))
        m.put(queue-2,h16(0xbada)+bytes(300)+h16(139)+h16(0xface))
        first = grid(m,kind,[(1,25),(36,1),(87,1),(0x790,2)]*12)
        m.replay("Accept",{4:RESULT,7:kind-1},change={0:0},expect=m.skip)
        # The special quantity item fills the second slot once before item 1 needs another slot.
        ordinary = [(1,99),(87,1),(1,99),(1,99),(1,3)]
        require(m.get(start,4800)==b"".join(cell(*c) for c in ordinary)+bytes(4780),"Mixed box")
        left = b"".join(cell(0,0)+(cell(36,1) if i==11 else bytes(4))+
                        (cell(87,1) if i else bytes(4))+cell(0x790,2) for i in range(12))
        require(m.get(first,192)==left and m.get(queue-2,306)==h16(0xbada)+bytes(278)+h16(36)*11+
                h16(150)+h16(0xface) and m.calls_by_id[21812]==13 and m.calls_by_id[18670]==11,
                "Mixed rewards remaining on page")
        restore(m)
    for item in (5,6,7,8):
        m.put(char+0xf220,bytes(244))
        m.put(start,cell(2,99)*1400)
        m.put(start+4*1199,bytes(8))
        # Item history shares the capacity word. Test a second row in the same callback.
        first = grid(m,1,[(item,1),(1,1)])
        grew = item in (6,7)
        m.replay("Accept",{4:RESULT,7:0},change={0:0},expect=m.finish if grew else m.skip)
        require(m.word(char+0xf220)==(1<<item)|(2 if grew else 0) and
                m.get(first,8)==bytes(4)+(bytes(4) if grew else cell(1,1)) and
                m.get(start+4*1199,8)==cell(item,1)+(cell(1,1) if grew else bytes(4)),
                "Shared capacity word and consecutive rows")
        restore(m)
    for mode in range(7):
        slot = grid(m)
        m.put(start,bytes(4800))
        if mode==0:
            m.put(m.save,u32(0))
        elif mode==1:
            m.put(m.team,u32(0))
        elif mode==2:
            m.put(ZONE+0x5a,[1])
        elif mode==3:
            m.put(NODE,u32(0))
        elif mode==4:
            m.put(m.private("rewardsOn"),[0])
        elif mode==5:
            m.put(RESULT+5,[2])
        m.replay("Accept",{4:RESULT,7:int(mode==6)},change={0:0},expect=None if mode in (4,5) else m.skip)
        require(not m.events and m.get(start,4800)==bytes(4800) and m.get(slot,4)==cell(1,1),
                "Rejected bulk transfer")
        m.put(m.save,u32(SAVE))
        m.put(m.team,u32(HOME))
        m.put(ZONE+0x5a,[0])
        restore(m)


def survey(stock,guests):
    rs = lookup(stock)
    for reg,row in recover(stock,{18912:(0,0x148)}).items():
        rs[reg].update(row)
    out = {}
    for pin,blob in guests:
        g = pin["region"]
        m = Results(pin,blob,stock[g],rs[g])
        for part in (bind_actor,target,appearance,transfer):
            part(m)
        out[g+"-"+pin["platform"]] = dict(m.counts)
    require(len(out)==6 and len(set(tuple(sorted(v.items())) for v in out.values()))==1,"Uneven coverage")
    return out


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(survey(images(args.config),profiles(args.linked)),sort_keys=True))
