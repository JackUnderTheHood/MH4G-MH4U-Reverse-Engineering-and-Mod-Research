"""Q15 in six rebuilt profiles. Run linked owners, animation controls, dose policy and spark shutdown."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

import movement_probes
import latch_probes
from linked_model import Guest, HEAP, profiles
from native_index import require
from replay_native import RETURN, STACK, u32, h16
from stock_flow import BASE, TEXT_END, REGIONS
from verify_ports import images

PLAYER,BODY,WORK = HEAP,HEAP+0x10000,HEAP+0x20000
SLOT,CLIP,OBJECT,NODE,MANAGER,SCHED = (HEAP+n*0x10000 for n in range(3,9))
LOCAL = {"jpn":0x106c3f4,"usa":0x108bb8c,"eur":0x108bb8c}
# Return sites for items 8, 0x301 and the common group. Then native HP and sound destinations.
SITES = {
    "jpn":(0xb21e3c,0xb21f48,0xb21a44,0xb5418c,0x305138,0x3c8c84),
    "usa":(0xb39068,0xb39174,0xb38c70,0xb6b46c,0x30a150,0x3d9f78),
    "eur":(0xb390b8,0xb391c4,0xb38cc0,0xb6b4bc,0x30a174,0x3d9fa0),
}
JAPAN = (0x1099188,0x1037c24,0xe4b358,0xe4cb28,0xe43578)
WEST = (0x10ba0f8,0x10572a4,0xe6b8ac,0xe6d12c,0xe637f4)
FLAGS = 0x38000013


def real(x):
    return struct.pack("<f",x)


class Drink(Guest):
    def __init__(self,pin,blob,image,r):
        super().__init__(pin,blob)
        self.r = r
        self.counts = Counter()
        self.local = LOCAL[self.region]
        self.sites = SITES[self.region]
        self.palette,self.manager,self.scheduler_type,self.effect_type,self.node_type = (
            JAPAN if self.region=="jpn" else WEST)
        self.use = self.symbol("3useE",144)
        self.table = self.symbol("10shortLedgeE",44)
        self.types = self.find("_ZZN11MovingItems12_GLOBAL__N_1L10LocalActorEmE11hunterTypes",size=56)
        self.owner = u32(PLAYER)+u32(BODY)+u32(WORK)
        self.put(PLAYER+0xe30,u32(BODY))
        self.put(PLAYER+0xa29c,u32(WORK))
        for p,v in ((self.local,PLAYER),(self.manager,MANAGER),(self.palette,0x12345678),
                    (r["scheduler"],SCHED),(r["global"],0)):
            self.page(p)
            self.put(p,u32(v))
        for k,n in ((19880,0x70),(299,0x40),(4498,0x50),(12558,0xa8),(316,0x38),(318,0x20),
                    (463,0x24),("leave",0x50)):
            p = r[k]
            require(BASE<=p<p+n<=TEXT_END[REGIONS.index(self.region)],"Native extent")
            self.page(p,n,execute=True)
            self.cpu.mem_write(p,image[p-BASE:p-BASE+n])
        self.cpu.reg_write(self.a.UC_ARM_REG_C13_C0_3,HEAP+0x180000)
        for p in self.sites:
            self.page(p,execute=True)
        self.floats = [getattr(self.a,"UC_ARM_REG_S"+str(i)) for i in range(32)]

    def symbol(self,name,size=None):
        return self.find("_ZN11MovingItems12_GLOBAL__N_1L"+name,size=size)

    def prepare(self,kind=20):
        self.put(self.use,self.owner+bytes(132))
        self.put(BODY+0x1c0,[kind])
        self.put(PLAYER,u32(self.word(self.types+4*(kind-7))))
        self.put(PLAYER+0x244,h16(0x206))
        self.put(self.use+34,h16(65535))
        self.put(self.local,u32(PLAYER))

    def invoke(self,part,values,link,stop,updates,ret=None):
        # Stop before the original HP, animation or audio path. Compare all saved values.
        c,a = self.cpu,self.a
        start = self.find("Q15"+part+"Replay")
        args = [values.get(i,0x4500+i) for i in range(13)]
        fp = [0x3f123400+i for i in range(32)]
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,link)
        c.reg_write(a.UC_ARM_REG_CPSR,FLAGS)
        self.put(STACK-0x1000,bytes(0x1100))
        for reg,val in zip(self.regs+self.floats,args+fp):
            c.reg_write(reg,val)
        c.emu_start(start,stop,count=20000)
        require(c.reg_read(a.UC_ARM_REG_PC)==stop and c.reg_read(a.UC_ARM_REG_SP)==STACK and
                c.reg_read(a.UC_ARM_REG_LR)==(ret or link) and c.reg_read(a.UC_ARM_REG_CPSR)==FLAGS,
                "Q15 continuation "+part)
        for i,v in updates.items():
            args[i] = v
        require(all(c.reg_read(reg)==v for reg,v in zip(self.regs+self.floats,args+fp)),
                "Q15 frame "+part)
        self.counts[part] += 1


def owners(m):
    owner = m.symbol("9OwnsActorEm")
    allow = m.symbol("15AllowShortLedgeERKNS0_5ActorEb")
    for kind,bad in product(range(7,21),range(7)):
        m.prepare(kind)
        m.put(PLAYER+0xe30,u32(BODY+4 if bad==2 else BODY))
        m.put(PLAYER+0xa29c,u32(WORK+4 if bad==3 else WORK))
        if bad==1:
            m.put(m.local,u32(PLAYER+4))
        if bad==4:
            m.put(PLAYER,u32(0))
        if bad>4:
            m.put(BODY+0x1c0,[6 if bad==5 else 21])
        require(m.run(owner,PLAYER)==(bad==0),"Bound actor or class identity")
        m.counts["Identity"] += 1
    m.prepare()
    for initial,on in product((0,m.table,CLIP),(0,1)):
        base = WORK+0x100
        raw = u32(initial)+bytes([0xaf])*76
        m.put(base,raw)
        m.run(allow,m.use,on)
        rewrite = bool(on and not initial or not on and initial==m.table)
        expected = bytearray(raw)
        if rewrite:
            expected[0:0x3a] = u32(m.table if on else 0)+bytes(0x36)
            expected[64:73] = bytes(9)
        require(m.get(base,80)==expected,"Unexpected command-table ownership change")
        m.counts["Ledge"] += 1


def healing(m):
    m.prepare()
    use = m.use
    quick,great,drink = [m.symbol(k+"E",12) for k in ("11quickPotion","11greatPotion","5drink")]
    for item,timing,num,den,site in ((8,quick,3,5,0),(769,quick,3,5,1),(9,great,3,10,2),
                                     (770,great,3,10,2),(10,drink,0,1,2)):
        m.put(use+12,u32(timing))
        m.put(use+28,h16(item))
        for dose,reject in product(range(152),range(5)):
            link = m.sites[site]+(4 if reject==1 else 0)
            m.put(use+60,[int(reject!=2)])
            m.put(use+52,u32(0x123))
            m.put(use+101,[0])
            m.put(use+128,u32(0))
            m.put(m.local,u32(PLAYER+4 if reject==3 else PLAYER))
            m.put(use+112,u32(OBJECT if reject==4 else 0))
            approved = reject in (0,4) and dose<=150 and num
            first = dose*num//den if approved else dose
            m.invoke("Heal",{0:PLAYER,1:dose},link,m.sites[3],{1:first})
            require(m.word(use+52)==(dose-first if approved else 0x123)
                    and m.word(use+101,1)==int(first!=dose)
                    and m.word(use+128)==(0x12345678 if approved and reject!=4 else 0),"Dose accounting")

def gait(m):
    use = m.use
    m.prepare()
    walk,stand,upper = [m.symbol(k+"E",812) for k in ("11villageWalk","12villageStand","10climbUpper")]
    m.put(use+20,u32(CLIP)+u32(CLIP+4))
    m.put(use+104,u32(CLIP+8))
    for overlay,phase,offset,channel,bad in product((1,4,65535),range(5),(0,4,8,12),(0,1),(0,1)):
        m.put(use+34,h16(overlay))
        m.put(use+103,[phase])
        m.put(m.local,u32(PLAYER+4 if bad else PLAYER))
        src = CLIP+offset
        dst = src
        if not bad and channel==1 and overlay!=65535:
            if overlay==4 and offset==0:
                dst = walk
            if overlay==1 and offset==4:
                dst = stand
            if phase in (1,3,4) and offset==8:
                dst = upper
        m.invoke("Bind",{0:PLAYER,1:channel,2:src},RETURN,m.find("Q15BindNative"),{2:dst})
    m.prepare()
    for phase,cursor,remaining,factor in product(range(5),(0,18,19),(0.5,1,10),(0.5,1,2)):
        m.put(use+40,real(factor))
        m.put(use+103,[phase])
        m.put(use+100,[0])
        m.put(BODY+0x39c,real(0.75))
        m.put(WORK+0xc4,real(0.875))
        m.put(PLAYER+0x28c,real(cursor))
        m.put(PLAYER+0x3bc,real(cursor+2))
        for i,value in enumerate((18,remaining)):
            m.cpu.reg_write(m.a.UC_ARM_REG_S0+i,int.from_bytes(real(value),"little"))
        m.run(m.symbol("4RateEff"))
        alt = phase in (1,3,4)
        pos = cursor+2*alt
        value = ((18-pos)/remaining if pos<18 and remaining>0.5 else 0.02)*factor
        require(m.get(BODY+0x39c,4)==real(0.75 if alt else value) and
                m.get(WORK+0xc4,4)==real(value if alt else 0.875) and m.word(use+100,1)==alt,
                "Rate ownership")
        m.counts["Rate"] += 1


def gesture(m):
    m.prepare()
    quick,other = m.symbol("11quickPotionE",12),m.symbol("5drinkE",12)
    for prior,real_item,clip,code,which,bad in product((0,1),(0,1),(0x205,0x206),(24,25,26),(2,3),(0,1)):
        m.put(m.use+63,[prior])
        m.put(m.use+12,u32(quick if real_item else other))
        m.put(PLAYER+0x244,h16(clip))
        m.put(m.local,u32(PLAYER+4 if bad else PLAYER))
        matched = real_item and clip==0x206 and code==25 and which==3 and not bad
        sound,after = m.sites[4:]
        m.invoke("Gulp",{1:PLAYER,2:code,3:which},RETURN,after if matched and prior else sound,{},after)
        require(m.word(m.use+63,1)==int(prior or matched),"Mistaken sound suppression")
    for active,bad in product((0,1),(0,1)):
        m.put(m.local,u32(PLAYER+4 if bad else PLAYER))
        m.put(m.use+60,[active])
        dest = RETURN if active and not bad else m.find("Q15AfterItemNative")
        m.invoke("AfterItem",{0:PLAYER},RETURN,dest,{})


def spark(m):
    m.prepare()
    use = m.use
    pending = m.symbol("16pendingBarPlayerE",4)
    m.put(SCHED,u32(m.scheduler_type)+u32(1)+bytes(8)+u32(1))
    m.put(SCHED+0x614,u32(2))
    m.put(OBJECT,u32(m.effect_type))
    m.put(OBJECT+0x30,u32(PLAYER))
    m.put(OBJECT+0x1f0,u32(NODE))
    m.put(use+64,struct.pack("<5I",MANAGER,OBJECT,2,17,PLAYER))
    m.put(NODE,u32(m.node_type)+u32(OBJECT)+u32(NODE+0x100))
    m.put(NODE+0x12,h16(12))
    row = NODE+0x100
    for path,variant,n,fault in product(range(3),(0x20,0x120,0x40),(1,2,7,8),range(10)):
        m.put(pending,u32(PLAYER if fault==1 else 0))
        m.put(use+133,bytes([1,0]))
        m.put(MANAGER+0x200,u32(OBJECT if not path else 0))
        m.put(SCHED+0x38,u32(OBJECT if path==1 else 0))
        m.put(OBJECT+0x1e8,u32(18 if fault==2 else 17))
        m.put(OBJECT+0x1c8,u32(variant))
        m.put(OBJECT+0x1e0,h16(n))
        m.put(OBJECT+0x30,u32(PLAYER+4 if fault==3 else PLAYER))
        m.put(row,u32(m.node_type+4 if fault==4 else m.node_type)+u32(OBJECT+4 if fault==5 else OBJECT))
        m.put(row+0x12,h16(14 if fault==6 else 13))
        m.put(row+0x40,bytes([2 if fault==7 else 1,17,56 if fault==8 else 55]))
        m.put(m.local,u32(PLAYER+4 if fault==9 else PLAYER))
        m.run(m.find("Q15TickPlayer"),PLAYER)
        ready = fault not in (1,9)
        stop = not fault and path<2 and n in (2,7) and variant in (0x20,0x120)
        require(m.get(use+133,2)==bytes([not ready,ready])
                and m.get(row+0x40,3)==bytes([2 if fault==7 else int(not stop),17,56 if fault==8 else 55])
                and m.get(SCHED+4,12)==u32(1)+bytes(8),"Stale spark or scheduler ownership")
        m.counts["Tick"] += 1


def survey(stock,guests):
    found = movement_probes.lookup(stock)
    for reg,row in latch_probes.lookup(stock).items():
        require(all(found[reg].get(k,v)==v for k,v in row.items()),"Inconsistent native source")
        found[reg].update(row)
    out = {}
    for pin,blob in guests:
        g = pin["region"]
        m = Drink(pin,blob,stock[g],found[g])
        for part in (owners,healing,gait,gesture,spark):
            part(m)
        out[g+"-"+pin["platform"]] = dict(m.counts)
    require(len(out)==6 and len(set(tuple(sorted(v.items())) for v in out.values()))==1,"Uneven Q15 tests")
    return out


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--linked",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(survey(images(args.config),profiles(args.linked)),sort_keys=True))
