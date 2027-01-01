"""Bounded ARM read-back of the terrace gathering records and Seltas targets.

This runs isolated instruction spans with synthetic manager state. It never
attaches to a running process or reads an emulator's memory.
"""
from pathlib import Path
from struct import pack,unpack
from zipfile import ZipFile
import argparse
import json
import math
import unicorn as uc
import unicorn.arm_const as arm

from native_gathering import CPU
from native_profiles import BASE,INPUTS
from native_returns import table
from level_items import read_items,selected
from steppe_data import check,romfs,sha,u,vec

# Command 01 dispatch vector, command parser, target resolver, EMD resource
# registration tail, position reader, region-specific area mapper.
NATIVE={
    "JPN":(0x938F88,0x91668C,0x9241AC,0x672B44,0x673524,0x686F28),
    "USA":(0x94F8A0,0x92CE60,0x93AA7C,0x689574,0x689F54,0x69DBBC),
    "EUR":(0x94F8D8,0x92CE98,0x93AAB4,0x68959C,0x689F7C,0x69DBF0),
}
REG=[getattr(arm,"UC_ARM_REG_R"+str(i)) for i in range(13)]
START=0x02000000
OBJ,STATE,DATA,STAGE,TABLE,CELL,RES,CMD,CURSOR,STACK,END=(START+i for i in
    [0,0x2000,0x10000,0x15000,0x17000,0x17800,0x18000,0x19000,0x1A000,0x1E000,0x1F000])


def monster(reg,game,package):
    vector,parser,resolve,register,lookup,mapping=NATIVE[reg]
    program=INPUTS[reg][0].read_bytes()
    check(sha(program)==INPUTS[reg][1],"Profile")
    def word(a):
        return u(program,a-BASE)
    def literal(a):
        y=word(a)
        check(y&0x0f7f0000==0x051f0000,"Expected PC load at "+hex(a))
        return word(a+8+(1 if y&(1<<23) else -1)*(y&4095))
    def call(a):
        check(word(a)>>24==0xeb,"Expected BL at "+hex(a))
        return a+8+(((word(a)&0xffffff)^0x800000)-0x800000)*4
    handler=word(vector)
    check(call(handler+8)==parser and call(parser+0x2a4)==resolve and call(lookup+32)==mapping,"Branch topology")
    bind=call(parser+0x224)
    write=call(bind+0xb4)
    select=word(resolve+0xb8)
    get=word(select+0x40)
    param=call(get+0x24)
    check(call(get+0x38)==lookup and literal(register)==literal(param) and
          literal(mapping)==literal(lookup+0x24),"Getter pointers")
    c=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_ARM)
    mapped=set()
    def page(a,code=False):
        v=a&~4095
        if v not in mapped:
            c.mem_map(v,4096)
            if code:
                c.mem_write(v,program[v-BASE:v+4096-BASE])
                c.mem_protect(v,4096,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
            mapped.add(v)
    for a,length in [(vector-44,handler+20-vector+44),(parser,0x2b0),(bind,0xc0),(write,0x370),
                     (resolve,0x1000),(register,64),(param,32),(lookup,0x100),(mapping,0x70)]:
        for i in range(a&~4095,a+length,4096):page(i,True)
    c.mem_map(START,0x20000,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    def put(a,value):
        c.mem_write(a,pack("<I",value))
    def mem(a,size=4):
        return bytes(c.mem_read(a,size))
    def run(a,b,regs):
        c.reg_write(arm.UC_ARM_REG_SP,STACK)
        c.reg_write(arm.UC_ARM_REG_LR,END)
        for k,v in regs.items():c.reg_write(REG[k],v)
        try:c.emu_start(a,b,count=700)
        except uc.UcError as err:
            raise RuntimeError(reg+" CPU at "+hex(c.reg_read(arm.UC_ARM_REG_PC))) from err
        check(c.reg_read(arm.UC_ARM_REG_PC)==b and c.reg_read(arm.UC_ARM_REG_SP)==STACK,"Incomplete execution")
    c.reg_write(arm.UC_ARM_REG_C1_C0_2,0xf00000)
    c.reg_write(arm.UC_ARM_REG_FPEXC,0x40000000)
    for v in (literal(register),literal(resolve+0x70),literal(resolve+0x74),literal(lookup+0x10),literal(mapping)):
        page(v)
    put(literal(register),TABLE)
    put(literal(mapping),STAGE)
    put(STAGE+0xc8c,1)
    put(OBJ+0xe28,STATE)
    put(TABLE+25*4,CELL)
    put(RES+0x64,DATA)
    c.mem_write(STATE+0x1c0,bytes([25]))
    path="data/em025.arc"
    script=(game.update if path in game.update.entries else game.base).get(path)
    data=selected(script,{0x3aabba02})["em025_cmd"]
    check(sha(data)=="6103c019b5f6e3602f93d4d89c072b3f7ba4ab5c14e08ee3345868096b402ac3" and
          u(data,u(data,20)+20)==0x2f0,"Seltas script")
    results=[]
    accesses=[]
    def trace(cpu,access,addr,size,value,user):
        if DATA<=addr<DATA+0x4000:accesses.append(addr-DATA)
    c.hook_add(uc.UC_HOOK_MEM_READ,trace)
    stock=game.base.get("data/em_data.arc")
    for version,arc in [("original",stock),("exported",package)]:
        body=selected(arc,{0x0a0e48d4})["em025"]
        check(len(body)==16108,"EMD length")
        c.mem_write(DATA,body)
        # Supply just the map and area pointer fixups used here. The
        # registration, species lookup and both index searches execute on ARM.
        stage=table(body,u(body,0x48),1)
        rooms=u(body,stage+4)
        put(DATA+0x48,DATA+stage)
        put(DATA+stage+4,DATA+rooms)
        for i in range(rooms,rooms+6*16,16):put(DATA+i+4,DATA+u(body,i+4))
        put(CELL,0)
        run(register,register+0x20,{5:RES,7:25,8:0})
        check(mem(CELL)==pack("<I",DATA+8),"EMD registration")
        for n in (7,8,9):
            c.mem_write(STATE+0x14c,bytes([n]))
            rec=table(body,rooms,n,16)
            for idx,offset in [(8,0x324),(9,0x32b)]:
                if n==9 and idx==9:continue
                op=data[offset:offset+5]
                check(op==bytes([1,0,5,8,idx]) and idx<body[rec+1],"Command operand")
                entry=u(body,rec+4)+12*idx
                for flag in [0,1]:
                    c.mem_write(STATE+0x218,b"\xff"*16)
                    c.mem_write(STATE+0x278,bytes(10))
                    c.mem_write(CMD,op)
                    put(CURSOR,CMD)
                    put(STACK+12,flag)
                    accesses.clear()
                    run(vector-44,handler+12,{6:OBJ,8:CURSOR})
                    check(mem(STATE+0x278,6)[::2]==op[2:] and mem(CURSOR)==pack("<I",CMD+1),"Target state")
                    check(mem(STATE+0x218,12)==body[entry:entry+12] and
                          accesses[-3:]==[entry,entry+4,entry+8],"Target vector")
                results.append(dict(image=version,area=n,key=idx,commandOffset=hex(offset),
                                   readOffset=hex(entry),result=vec(body,entry)))
    check(results[4]["result"]==results[9]["result"],"Area 09 control changed")
    for a,b in zip(results[2:4],results[7:9]):
        check(a["result"][::2]==b["result"][::2],"Area 08 horizontal offset")
    check([i["result"] for i in results[5:7]]==[(737,8609,-4926),(-127,8534,-4816)],"Wrong wall")
    return dict(script=sha(data),command=hex(vector-44),handler=hex(handler),setter=hex(write),resolve=hex(resolve),
                tableLookup=hex(lookup),registration=hex(register),calls=20,tests=results)

def gathering(reg,game,main,report):
    cpu=CPU(reg,INPUTS[reg][0],INPUTS["JPN"][0].read_bytes())
    prefix="data/" if reg=="JPN" else "loc/data/"
    stock=read_items(game.base.get(prefix+"m01.arc"))[0]
    current=read_items(main)[0]
    result={}
    for key,stage in report["stages"].items():
        n=int(key[-2:])
        stale=[]
        samples=[]
        for row in stage["items"]:
            label=row["label"]
            file="m01d_tuto" if label.startswith("T") else "m01d"
            point=cpu.install(stock[file],n,label,file)
            x,y,z=point
            check(list(point)==row["original"] and cpu.probe((x,row["originalSupport"],z)),"Original item")
            if not cpu.probe((x,row["newSupport"],z)):stale.append(label)
            edited=cpu.install(current[file],n,label,file)
            check(list(edited)==row["edited"] and cpu.radius==row["radius"] and cpu.height==row["height"],"Edited item")
            check(cpu.probe((x,row["newSupport"],z)),"Edited support")
            cpu.boundaries()
            for kind,layout in stage["stands"].items():
                q=layout["sites"][label]["stand"]
                check(cpu.probe(q),"Witness rejected")
                samples.append(dict(site=label,pose=kind,stand=q,marginXZ=round(cpu.radius-math.hypot(q[0]-x,q[2]-z),3),
                                    marginY=round(cpu.height/2-abs(q[1]-edited[1]),3)))
        result[key]=dict(sites=len(stage["items"]),staleOutside=stale,observations=samples)
    return dict(meta=cpu.meta,probePairs=cpu.probes,results=result)


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("root",type=Path)
    args.add_argument("verified",type=Path)
    args.add_argument("output",type=Path)
    ns=args.parse_args()
    report=json.loads(ns.verified.read_bytes())
    out=dict(evidence="Isolated ARM instruction windows with synthetic state, item eligibility and pointer fixups. "
                      "Seltas tests start at each selected command. Area 08 uses the same indices with new heights. Area 09 is an unedited control. "
                      "No proof of quest activation, animation, wall attachment or live item availability.",
             library=uc.__version__,source=sha(ns.verified.read_bytes()),images={})
    variant="Fields-04-06-07-08-Terraces-"+("Actors-" if "actors" in report else "")+"Seltas-Azahar"
    for reg in INPUTS:
        game=romfs.Game(romfs.DEFAULT,reg.lower())
        name=reg+"-"+variant+".zip"
        rec,=[p for p in report["packages"] if p["name"]==name]
        path=ns.root/(variant+"-all")/name
        check(sha(path.read_bytes())==rec["sha256"],"ZIP identity")
        with ZipFile(path) as z:
            arc={Path(k).stem:z.read(k) for k in z.namelist()}
        targets=monster(reg,game,arc["em_data"])
        items=gathering(reg,game,arc["m01"],report)
        tests=targets.pop("tests")
        check(out.setdefault("walls",tests)==tests,"Regional wall coordinates")
        rows=items.pop("results")
        check(rows==out.setdefault("stands",rows),"Regional gathering outcomes")
        out["images"][reg]=dict(targets=targets,gathering=items)
        print(reg,targets["calls"],"commands,",items["probePairs"],"spatial probe pairs passed")
    check(sum(o["sites"] for o in out["stands"].values())==59,"Missing candidates")
    ns.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
