"""ARM read-back of Steppe quest and EMD coordinate paths.

All inputs are local immutable dumps or staged archives. Execution is
isolated in a CPU model, with synthetic owners, globals and scheduler phase.
No game, debugger, running process or console is contacted.
"""
from collections import Counter
import argparse
import json
from pathlib import Path
from struct import pack,unpack
from zipfile import ZipFile

import unicorn as uc
import unicorn.arm_const as arm

from placement_audit import TAGS, original, table
from native_terraces import NATIVE, REG
from native_profiles import BASE,INPUTS
from verify_patch import u, sha, check

# Boss packet, end of its locator write, small registration, small resume,
# common packet consumer, packed-index target, default target call site,
# area commit and selected quest member pointer inside the quest manager.
PATHS={
    "JPN":(0x6a53a0,0x6a5500,0x6a5860,0x677060,0x907b8c,0x91ffcc,0x919b68,0x902258,0xd480),
    "USA":(0x6bbc78,0x6bbde0,0x6bc124,0x68da84,0x91e328,0x93685c,0x93033c,0x9189f8,0xdc88),
    "EUR":(0x6bbcac,0x6bbe14,0x6bc158,0x68dab8,0x91e360,0x936894,0x930374,0x918a30,0xdc88)}
OWNER,STATE,MANAGER,SESSION,STAGE,DATA,RES,EMLIST,CELL,DEST,STACK,END=(
    0x2000000+i for i in (0,0x2000,0x10000,0x20000,0x30000,0x40000,0x50000,0x51000,0x52000,0x54000,0x5d000,0x5f000))


class Replay:
    def __init__(self,reg,stage=1):
        self.stage=stage
        self.reg=reg
        self.program=INPUTS[reg][0].read_bytes()
        check(sha(self.program)==INPUTS[reg][1],"Wrong code image")
        self.v=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_ARM)
        self.v.mem_map(BASE,0x1100000)
        self.put(BASE,self.program)
        self.v.mem_protect(BASE,0xc00000,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        self.v.mem_map(OWNER,0x60000,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
        self.v.reg_write(arm.UC_ARM_REG_C1_C0_2,0xf00000)
        self.v.reg_write(arm.UC_ARM_REG_FPEXC,0x40000000)
        self.boss,self.boss_end,self.small,self.resume,self.consume,self.direct,self.zone,self.commit,self.q=PATHS[reg]
        _,_,_,self.register,self.lookup,self.mapper=NATIVE[reg]
        self.slots=self.lit(self.branch(self.small+0xd4)+0x1c)
        self.default=self.branch(self.consume+0xf4)
        check(self.branch(self.zone+16)==self.default and self.branch(self.default+0xd8)==self.lookup
              and self.branch(self.direct+60)==self.lookup and self.branch(self.lookup+32)==self.mapper,"EMD path")
        self.put(self.lit(self.resume+0x2c),MANAGER)
        self.put(self.lit(self.resume+0xc8),SESSION)
        self.put(self.lit(self.mapper),STAGE)
        self.put(self.lit(self.register),EMLIST)
        self.put(STAGE+0xc8c,stage)
        self.put(STAGE+0x2b,b"\x01")
        self.put(STAGE+0x2e,b"\x00\x01")
        self.put(OWNER+0xe28,STATE)
        self.put(RES+0x64,DATA)
        self.put(MANAGER+self.q,RES)

    def get(self,address,n=4):
        return bytes(self.v.mem_read(address,n))

    def put(self,address,value):
        self.v.mem_write(address,pack("<I",value) if isinstance(value,int) else value)

    def r(self,k):
        return self.v.reg_read(REG[k])

    def word(self,x):
        return u(self.program,x-BASE)

    def lit(self,x):
        b=self.word(x)
        check(b&0x0f7f0000==0x051f0000,"Missing literal at "+hex(x))
        return self.word(x+8+(1 if b&0x800000 else -1)*(b&4095))

    def branch(self,x):
        b=self.word(x)
        check(b&0xe000000==0xa000000,"Expected direct branch at "+hex(x))
        return x+8+(((b&0xffffff)^0x800000)-0x800000)*4

    def run(self,a,b,regs,count=1200,stack=STACK):
        c=self.v
        if stack:
            c.reg_write(arm.UC_ARM_REG_SP,stack)
            c.reg_write(arm.UC_ARM_REG_LR,END)
        for k,v in regs.items():c.reg_write(REG[k],v)
        try:c.emu_start(a,b,count=count)
        except uc.UcError as err:
            pc=c.reg_read(arm.UC_ARM_REG_PC)
            raise RuntimeError(f"{self.reg} at {pc:x}, start {a:x} LR {c.reg_read(arm.UC_ARM_REG_LR):x}") from err
        check(c.reg_read(arm.UC_ARM_REG_PC)==b,f"Unfinished replay {a:x}")
        return c.reg_read(arm.UC_ARM_REG_SP)

    def accept(self,packet,data,rec):
        pos=rec.off
        check(self.get(packet+8,24)==data[pos:pos+24] and self.get(packet+1,2)==data[pos-7:pos-5],"Packet")
        self.put(STATE+0x198,b"\xaa"*32)
        self.run(self.consume,self.consume+0x12c,{0:OWNER,1:packet},stack=STACK-0x200)
        check(self.get(STATE+0x198,12)==data[pos:pos+12] and self.get(STATE+0x1a8,12)==data[pos+12:pos+24] and
              self.get(STATE+0x14c,1)==bytes([rec.area]),"Owner coordinates or orientation")
        return self.get(STATE+0x198,12)

    def large(self,data,rec):
        # Supply the selected quest row and first free slot. Execute the
        # packet copy, the species exception and the manager registration.
        self.put(MANAGER+0xad0e,b"\0")
        sp=self.run(self.boss,self.boss_end,{0:MANAGER,1:DATA+rec.off-16,2:0})
        addr=sp+(0 if self.reg=="JPN" else 8)
        check(self.get(MANAGER+0xac98)==pack("<I",DATA+rec.off-16),"Boss row pointer")
        return self.accept(addr,data,rec)

    def phase(self,phase):
        self.put(self.slots,bytes(0x4000))
        self.put(MANAGER+0xad0c,bytes([phase]))
        # Run the native pointer walks and actor record initialization.
        # Skip post-registration list maintenance, then publish the count.
        self.run(self.small,self.small+0x1d0,{0:MANAGER,1:phase,2:0},count=300000)
        self.run(self.small+0x1d4,self.small+0x1e8,{},stack=None)
        size=u(self.get(MANAGER+0x9858+4*phase),0)
        check(size<129,"Phase size")
        result={}
        for j in range(size):
            entry=MANAGER+0x8058+phase*0x800+16*j
            key,_,pointer,slot=unpack("<4I",self.get(entry,16))
            check(key==10000+phase*100+j and self.slots<=slot<self.slots+128*128,"Small slot and key")
            result[pointer-DATA+16]=slot
        return result

    def scheduled(self,data,rec,slot):
        # Resume after the 'already queued' guard. The key lookup, record
        # load and all vector and angle copies are native instructions.
        self.run(self.resume+0x2c,self.resume+0xdc,{4:slot})
        check(self.r(1)==rec.species,"Scheduler species")
        return self.accept(self.r(2),data,rec)

    def quests(self,d,records):
        result={}
        small={r.off:r for r in records if r.kind=="Small"}
        self.put(DATA,d)
        for r in records:
            if r.kind!="Small":result[r.off]=self.large(d,r)
        if small:
            for i in range(3):
                if not u(d,u(d,44)+4*i):break
                for off,slot in self.phase(i).items():
                    if off in small:result[off]=self.scheduled(d,small[off],slot)
        check(set(result)=={r.off for r in records},"Quest row coverage")
        return result


    def targets(self,d,records):
        self.put(DATA,d)
        sp=records[0].species
        self.put(EMLIST+sp*4,CELL)
        self.put(CELL,0)
        self.run(self.register,self.register+32,{5:RES,7:sp,8:0})
        check(self.get(CELL)==pack("<I",DATA+8),"Species registration")
        self.put(STATE+0x1c0,bytes([sp]))
        self.put(STATE+0x14b,bytes([self.stage]))
        self.put(STATE+0x797e,b"\x00")
        # Relocate the traversed pointers as the resource loader would.
        def walk(at,step):
            if not u(d,at):return
            self.put(DATA+at,DATA+u(d,at))
            for i in range(u(d,at),len(d),step):
                if d[i]==255:return
                self.put(DATA+i+4,DATA+u(d,i+4))
                yield i
        for loc in walk(0x48,8):
            if d[loc]==self.stage:list(walk(loc+4,16))
        choices={}
        at=u(d,0x4c)
        if at and u(d,at+8):
            self.put(DATA+0x4c,DATA+at)
            for m in walk(at+8,8):
                if d[m]!=self.stage:continue
                for k in range(u(d,m+4),len(d),2):
                    if d[k+1]==255:break
                    choices[d[k+1]]=d[k]
        result={}
        defaults={}
        for r in records:
            index=r.area*256+r.slot
            self.put(DEST,b"\x80"*16)
            self.run(self.direct,END,{0:OWNER,1:index,2:DEST})
            value=self.get(DEST,12)
            check(value==d[r.off:r.off+12],"Indexed coordinate")
            result[r.off]=value
            if choices.get(r.area)!=r.slot:continue
            self.put(STATE+0x14c,b"\xff")
            self.put(STATE+0x201,bytes([r.area]))
            self.put(STATE+0x198,b"\x80"*16)
            self.put(STATE+0x150,b"\x80"*16)
            self.run(self.zone,self.zone+20,{4:OWNER+0xe28,5:OWNER})
            check(self.r(0)==1 and self.get(STATE+0x198,12)==value,"Selected EMD fall-back")
            # Invoke only the opening coordinate/area copy, skipping the
            # caller's orientation logic, transition conditions and actions.
            self.run(self.commit,self.commit+0x88,{0:OWNER,1:0})
            check(self.get(STATE+0x150,12)==value and self.get(STATE+0x14c,1)==bytes([r.area]) and
                  self.get(STATE+0x200,1)==b"\xff","Destination coordinates")
            defaults[r.off]=value
        return result,defaults


def analyze(cpu,archive,expected=None):
    roles=Counter()
    result={}
    fallback={}
    for k in TAGS:
        files,rows=table(archive[k],k)
        members={}
        for row in rows:
            members.setdefault(row.name,[]).append(row)
            roles[row.kind]+=1
        for name,group in members.items():
            d=files[name]
            if k=="em_data":values,default=cpu.targets(d,group)
            else:values,default=cpu.quests(d,group),{}
            for r in group:
                key=(k,r.name,r.off)
                check(key not in result,"Duplicate replay")
                result[key]=values[r.off]
                if r.off in default:fallback[key]=(r,default[r.off])
    check(roles==(expected or dict(Boss=40,Invader=25,Small=693,EMD=801)),"Replay coverage")
    return result,fallback,roles


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("verified",type=Path)
    cli.add_argument("output",type=Path)
    opt=cli.parse_args()
    meta=json.loads(opt.verified.read_bytes())
    report=dict(evidence="Offline ARM replay with synthetic owners and globals. Rows are supplied after selection. "
                "The factory, stat rolls, quest activation, live floor snaps, animation and combat are outside these tests.",
                source=sha(opt.verified.read_bytes()),library=uc.__version__,regions={})
    for reg in INPUTS:
        name=reg+"-Fields-04-06-07-08-Terraces-Actors-Seltas-Azahar.zip"
        path,=opt.root.glob("*/"+name)
        rec,=[p for p in meta["packages"] if p["name"]==name]
        check(sha(path.read_bytes())==rec["sha256"],"Wrong staged archive")
        with ZipFile(path) as z:
            edited={Path(p).stem:z.read(p) for p in z.namelist() if Path(p).stem in TAGS}
        cpu=Replay(reg)
        before,old_routes,roles=analyze(cpu,original(reg))
        after,new_routes,selection=analyze(cpu,edited)
        check(roles==selection and before.keys()==after.keys() and old_routes.keys()==new_routes.keys(),"Row identity")
        num=sum(before[k]!=after[k] for k in before)
        check(num==meta["placementEdits"] and len(before)==meta["placementRows"],"Native edit count")
        destinations=[]
        for key,(r,p) in old_routes.items():
            q=new_routes[key][1]
            destinations.append(dict(area=r.area,species=r.species,index=r.slot,
                                     before=unpack("<3f",p),after=unpack("<3f",q)))
        check(report.setdefault("destinations",destinations)==destinations,"Different regional targets")
        addresses=dict(zip(("large","largeEnd","small","queued","consumer","indexed","zone","commit","questMember"),
                           map(hex,PATHS[reg])))
        addresses.update(targetLookup=hex(cpu.lookup),defaultLookup=hex(cpu.default),
                         locator=hex(cpu.branch(cpu.resume+0x38)))
        report["regions"][reg]=dict(program=INPUTS[reg][1],package=rec["sha256"],addresses=addresses,
            perImage=roles,original=len(before),edited=len(after),changed=num,zonePairs=len(new_routes),
            movedZones=sum(p["before"]!=p["after"] for p in destinations))
        print(reg,len(before),"original and edited pairs,",num,"changed,",len(destinations),"default destination pairs")
    opt.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
