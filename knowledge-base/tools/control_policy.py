"""Exercise four released QoL features from actual callbacks to their original continuations."""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct
import sys

from control_probes import lookup, PLAYER, DATA, WORK, CAM, TEST, MASK
from linked_model import Guest, profiles
from native_index import ROOT, require
from replay_native import RETURN, STACK, u32, h16
from startup_model import catalog
from stock_flow import BASE, TEXT_END, REGIONS
from verify_ports import images

# The regional pilot selects these roots. Function targets come from the independent stock search.
# Do not infer one root from another even when both tests require the local character.
ROOTS = {
    "jpn":(0x01062ed4,0x00f96a18,0x01037c4c,0x0106c3f4,0x00e4f8f8,0x0102a788,0x00b88e94),
    "usa":(0x0108260c,0x00fb5edc,0x010572e0,0x0108bb8c,0x00e6fefc,0x01049d60,0x00b9f0c4),
    "eur":(0x0108260c,0x00fb5edc,0x010572e0,0x0108bb8c,0x00e6fefc,0x01049d60,0x00b9f114),
}
DEMO,PAD,CONTROL = TEST,TEST+0x200,TEST+0x400
STOCK,EXTENDED = 0x4573c000,0x468ca000
FLAGS = 0x98000013


class Bridge(Guest):
    def __init__(self,pin,blob,im,r):
        super().__init__(pin,blob)
        self.stock = im
        self.r = r
        self.pc = {v[0]:p for p,v in catalog(self.region).items()}
        self.drive,self.demo,self.pad,self.actor,self.weapon,self.first,self.hud = ROOTS[self.region]
        self.put(PLAYER+0xe30,u32(DATA))
        self.put(PLAYER+0xa29c,u32(WORK))
        self.put(PLAYER,u32(self.weapon))
        self.put(DATA+0x451,b"\x01")
        for origin,ptr in ((self.drive,PLAYER),(self.actor,PLAYER),(self.demo,DEMO),(self.pad,PAD),(r["camera"],CAM)):
            self.page(origin)
            self.put(origin,u32(ptr))
        self.witness = Counter()
        self.counts = Counter()
        self.floats = [getattr(self.a,"UC_ARM_REG_S"+str(i)) for i in range(32)]
        self.end = TEXT_END[REGIONS.index(self.region)]
        for i,length in ((1496,40),(19532,0xb4),(19632,0x48),(19365,0x5c)):
            addr = r[i]
            require(BASE<=addr<addr+length<=self.end,"Native bounds")
            self.page(addr,length,execute=True)
            self.cpu.mem_write(addr,im[addr-BASE:addr-BASE+length])
            self.cpu.hook_add(self.u.UC_HOOK_CODE,self.visit,i,begin=addr,end=addr)
        for name,addr in self.pc.items():
            if name.startswith(("Q11","Q14","Q16","Q18")):
                self.page(addr+4,execute=True)

    def visit(self,c,pc,size,key):
        self.witness[key] += 1

    def private(self,key,n=1):
        return self.find(f"_ZN3QoL12_GLOBAL__N_1L{len(key)}{key}E",size=n)

    def replay(self,hook,args,*,lr=RETURN,save=0,cool=0,returns=None,flags=None,output=None):
        c,a = self.cpu,self.a
        self.witness.clear()
        state = [args.get(i,0x2200+i) for i in range(13)]
        floating = [0x40101010+i for i in range(32)]
        floating[19] = cool
        c.reg_write(a.UC_ARM_REG_CPSR,FLAGS)
        c.reg_write(a.UC_ARM_REG_FPSCR,0)
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,lr)
        for key,val in zip(self.regs+self.floats,state+floating):
            c.reg_write(key,val)
        self.put(STACK-0x400,bytes(0x500))
        self.put(STACK+0x8c,u32(save))
        continuation = self.pc[hook]+4
        c.emu_start(self.find(hook),continuation,count=4096)
        require(c.reg_read(a.UC_ARM_REG_PC)==continuation and c.reg_read(a.UC_ARM_REG_SP)==STACK and
                self.word(STACK+0x8c)==save,"Callback stack or continuation")
        if returns is not None:
            state[0] = returns
        if output is not None:
            floating[0] = output
        if hook.startswith("Q18"):
            # The displaced call can clobber caller-saved registers and condition flags.
            required = [0]+list(range(4,12))
        else:
            required = range(13)
            require(c.reg_read(a.UC_ARM_REG_LR)==lr and c.reg_read(a.UC_ARM_REG_CPSR)==
                    (FLAGS if flags is None else flags),"Link or flags changed")
        require(all(c.reg_read(self.regs[i])==state[i] for i in required),"General registers "+hook)
        require(all(c.reg_read(reg)==v for reg,v in zip(self.floats,floating)),"VFP registers "+hook)
        self.counts[hook] += 1


def q11(m):
    marker = m.private("extendedWork",8)
    on = m.private("driveEnabled")
    for slot,level,enabled in product((0,1),(0,1,2,3,65535),(0,1)):
        other = WORK+0x900
        record = marker+slot*4
        m.put(marker,bytes(8))
        m.put(on,bytes([enabled]))
        m.put(WORK+0x2c4+2*slot,h16(level))
        allowed = enabled and level in (1,2)
        expected = EXTENDED if allowed else STOCK
        m.replay("Q11DriveActivation",{0:PLAYER,1:slot,2:WORK},output=expected)
        require(m.word(record)==(WORK if allowed else 0),"Activation did not track this work")
        m.put(on,bytes([1-enabled]))
        for owner,index,ret in ((PLAYER,slot,m.hud),(PLAYER,slot,m.hud+4),(other,slot,m.hud),
                                (PLAYER,1-slot,m.hud),(PLAYER,2,m.hud)):
            valid = owner==PLAYER and index==slot and ret==m.hud
            m.replay("Q11DriveHud",{0:3,1:0x2c0+2*index},lr=ret,save=owner,output=expected if valid else STOCK)
        cooldown = 0x45f3c000
        for player,s,work in ((PLAYER,slot,other),(other,slot,WORK),(PLAYER,2,WORK),(PLAYER,1-slot,WORK)):
            m.replay("Q11DriveExpiry",{1:work,5:s,6:player},cool=cooldown,output=cooldown)
        for attempt in (0,1):
            m.replay("Q11DriveExpiry",{1:WORK,5:slot,6:PLAYER},cool=cooldown,
                     output=0 if allowed and not attempt else cooldown)
            require(m.word(marker,8)==0,"Expiry failed to consume the marker")
    m.put(on,b"\1")
    for player,s,work in ((PLAYER,2,WORK),(0,0,WORK),(PLAYER,1,0),(PLAYER+4,0,WORK),(PLAYER,0,WORK+4)):
        m.replay("Q11DriveActivation",{0:player,1:s,2:work},output=STOCK)
        require(m.word(marker,8)==0,"Rejected activation created a marker")


def q14(m):
    before = sys.path[:]
    try:
        sys.path.insert(0,str(ROOT.parent/"qol/tools"))
        import private_tables
    finally:
        sys.path[:] = before
    ids = {q for group in private_tables.rotation_groups(m.stock,m.region) for q in group}
    embedded = struct.unpack("<84H",m.get(m.private("hubAdvancedQuests",168),168))
    require(len(ids)==84 and list(embedded)==sorted(ids),"Q14 IDs disagree with native rotation lists")
    toggle = m.private("advancedQuestsEnabled")
    sample = ids|{0,65535,MASK}|{v+d for v in ids for d in (-1,1)}
    for quest,rotation,on in product(sorted(sample),(0,1,0x80000000,MASK),(0,1)):
        m.put(toggle,bytes([on]))
        result = 0 if on and quest in ids else rotation
        flags = 0x28000013 | (result&0x80000000 if result else 0x40000000)
        m.replay("Q14RotationCheck",{5:quest,7:rotation},flags=flags)


def q16(m):
    on = m.private("questIntroSkipEnabled")
    for prior,enabled,known,mode,pad,edge,phase,left in product(
            (0,1),(0,1),(0,1),(0,1,2),(0,PAD),(0,8,0x108),(4,5),(69,70,71)):
        m.put(DEMO+0x18,bytes([prior]))
        m.put(on,bytes([enabled]))
        m.put(m.demo,u32(DEMO if known else DEMO+4))
        m.put(CONTROL+0x2b,bytes([mode]))
        m.put(m.pad,u32(pad))
        m.put(PAD+0x94,u32(edge))
        m.put(DEMO+0x11,bytes([phase]))
        m.put(DEMO+0x98,u32(37)+u32(37+left))
        call = bool(not prior and enabled and known and mode==1 and pad and edge&8)
        expected = int(prior or call and phase==5 and left>=70)
        m.replay("Q16QuestIntroSkipCheck",{1:CONTROL,5:DEMO},returns=expected)
        require(m.word(DEMO+0x18,1)==expected and m.witness[1496]==call,"Native intro request")


def q18(m):
    key = "Q18CancelDirectionReplay"
    toggle = m.private("directionalControlEnabled")
    command = (4,70,0,37,28)
    rows = [m.first+n for n in (0,0x42,0x84,0xc6,0x134,0x1a2)]
    for row in rows:
        require(struct.unpack_from("<5H",m.stock,row-BASE)==command,"Cancel command changed")
        m.page(row,10)
        m.put(row,struct.pack("<5H",*command))
    m.put(WORK+0xb0,u32(0x4000))

    def step(row,angle=0xc000,strength=50,*,on=1,actor=PLAYER,vt=None,stick=0,low=0xa38e,high=0xdc72,ok=True):
        m.put(toggle,bytes([on]))
        m.put(m.actor,u32(actor))
        m.put(PLAYER,u32(m.weapon if vt is None else vt))
        m.put(DATA+0x3c0,h16(angle)*2+h16(strength)*2)
        direct = ok and on
        relative = (angle-(0 if direct else 0x4000))&65535
        expected = int(strength>=50 and low<=relative<=high)
        m.replay(key,{0:PLAYER,1:stick,2:low,3:high,4:row},returns=expected)
        require(m.witness[19632]==int(direct) and m.witness[19532]==int(not direct) and
                m.witness[19365]==int(not direct),"Wrong direction target")

    for row,on,angle,power in product(rows,(0,1),(0,0x4000,0xa38d,0xa38e,0xc000,0xdc72,0xdc73,65535),
                                      (0,49,50,51)):
        step(row,angle,power,on=on)
    for row in rows:
        for which,value in enumerate(command):
            m.put(row+2*which,h16(value^1))
            step(row,ok=which==2)
            m.put(row+2*which,h16(value))
        for flags in (dict(actor=PLAYER+4),dict(actor=0),dict(vt=m.weapon+4),dict(stick=1),
                      dict(low=0xa38f),dict(high=0xdc71)):
            step(row,ok=False,**flags)
    for pos in (0,rows[0]-2,rows[-1]+2,rows[1]+0x10):
        step(pos,ok=False)


def survey(stock,guests):
    rows = lookup(stock)
    out = {}
    for pin,blob in guests:
        g = pin["region"]
        m = Bridge(pin,blob,stock[g],rows[g])
        for task in (q11,q14,q16,q18):
            task(m)
        out[g+"-"+pin["platform"]] = dict(m.counts)
    require(len(out)==6 and len(set(tuple(sorted(v.items())) for v in out.values()))==1,"Uneven coverage")
    return out


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(survey(images(args.config),profiles(args.linked)),sort_keys=True))
