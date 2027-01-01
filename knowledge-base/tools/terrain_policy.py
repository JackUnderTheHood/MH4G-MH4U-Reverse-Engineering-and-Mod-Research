"""Replay the v1.2.8 terrain policy from the four pinned ELFs, with no game or files in the guest."""
from __future__ import annotations

import argparse
from zipfile import ZipFile
from collections import Counter
import csv
import hashlib

from mod_formats import vft
import json
from pathlib import Path
import struct

from native_index import ROOT, require, records, file_hash
from replay_native import ARENA, RETURN, STACK, u32


def inspect_image(blob,reg):
    # Only called on an exact digest from the six package receipts.
    def words(fmt,pos):
        return struct.unpack_from("<"+fmt,blob,pos)
    require(blob[:6]==b"\x7fELF\x01\x01" and words("H",18)==(40,),"Expected a little-endian ARM ELF")
    programs,sections = words("II",28)
    step,count,n,size = words("4H",42)
    segments = []
    for i in range(count):
        tag,pos,addr,_,amount,total,flags,align = words("8I",programs+i*step)
        if tag==1 and total:
            require(0x07000000<=addr<addr+total<=0x07C00000 and amount<=total,"ELF span")
            segments.append((addr,blob[pos:pos+amount],total,flags))
    parts = [words("10I",sections+n*i) for i in range(size)]
    names = {}
    for _,kind,_,_,pos,section_size,link,_,_,stride in parts:
        if kind!=2:
            continue
        strings = parts[link][4]
        for p in range(pos,pos+section_size,stride):
            offset,value = words("II",p)
            start = strings+offset
            name = blob[start:blob.index(b"\0",start)].decode("ascii","replace")
            key = ""
            if "7Process6Read32E" in name:
                key = "read"
            if name==reg+"__VftPolicy":
                key = "policy"
            if name.startswith(reg+"__") and "9FlattenedL" in name:
                for item in ("installed","requested","loaded","active","problem","small","large","files","fetch","writable"):
                    if f"{len(item)}{item}" in name:
                        key = item
            if key:
                require(key not in names and value,"Repeated binding "+name)
                names[key] = value
    require(len(names)==12 and len(segments)==3,"Unexpected v1.2.8 layout")
    return segments,names


FRAME = ARENA+0x3000
MANAGER = ARENA+0x5000
RESOURCE = ARENA+0x20000
DATA = ARENA+0x30000
QUEST = 102
CONTROL = 99
OTHER = 201
PINS = ROOT/"regional/packages-128.tsv"
RESULTS = ROOT/"regional/terrain-policy.tsv"


class Policy:
    def __init__(self,blob,region,tables):
        import unicorn as u
        import unicorn.arm_const as arm
        segments,sy = inspect_image(blob,region)
        self.sy = sy
        self.arm = arm
        self.guest = cpu = u.Uc(u.UC_ARCH_ARM,u.UC_MODE_ARM)
        cpu.ctl_set_cpu_model(arm.UC_CPU_ARM_11MPCORE)
        cpu.mem_map(RETURN,4096,u.UC_PROT_READ|u.UC_PROT_EXEC)
        cpu.mem_map(ARENA,0x200000,u.UC_PROT_READ|u.UC_PROT_WRITE)
        end = max(p+length for p,_,length,_ in segments)
        cpu.mem_map(0x07000000,(end+4095&~4095)-0x07000000,u.UC_PROT_READ|u.UC_PROT_WRITE)
        for p,raw,total,flags in segments:
            cpu.mem_write(p,raw)
            if flags&1:
                self.text = p,p+len(raw)
                cpu.mem_protect(p&~4095,((p+total+4095)&~4095)-(p&~4095),u.UC_PROT_READ|u.UC_PROT_EXEC)
        self.root = 0xF9FB1C if region=="jpn" else 0xFBEFFC
        self.quest = 0xAD4C if region=="jpn" else 0xAD50
        self.member = 0xD480 if region=="jpn" else 0xDC88
        self.rows = {}
        for key,data in zip(("small","large"),tables):
            cpu.mem_write(sy[key],data)
            self.rows.update(vft(data))
        require(len(self.rows)==305 and QUEST in self.rows and OTHER in self.rows
                and CONTROL not in self.rows,"Expected the reviewed VFT1 groups")
        for tag in ("read","writable","fetch"):
            pc = sy[tag]
            cpu.hook_add(u.UC_HOOK_CODE,self.step,begin=pc,end=pc)

    def word(self,p):
        return int.from_bytes(self.guest.mem_read(p,4),"little")

    def step(self,cpu,pc,size,_):
        arm = self.arm
        require(self.text[0]<=pc<self.text[1],"Execution outside the linked text")
        x = cpu.reg_read(arm.UC_ARM_REG_R0)
        y = cpu.reg_read(arm.UC_ARM_REG_R1)
        if pc==self.sy["read"]:
            self.reads.append(x)
            require(x in self.inputs and ARENA<=y<STACK,"Unexpected read")
            cpu.mem_write(y,u32(self.inputs[x]))
        elif pc==self.sy["writable"]:
            require(x==DATA and y in (0xC8,self.length),"Unexpected member bounds")
        elif pc==self.sy["fetch"]:
            require(self.sy["files"]<=x<self.sy["files"]+43*16,"Only room prerequisites are stubbed")
        else:
            return
        cpu.reg_write(arm.UC_ARM_REG_R0,1)
        cpu.reg_write(arm.UC_ARM_REG_PC,cpu.reg_read(arm.UC_ARM_REG_LR))

    def choose(self,current,neighbor,member_id,condition="valid",enabled=True,flat=False):
        cpu,arm,n = self.guest,self.arm,self.sy
        def write(p,v):
            cpu.mem_write(p,u32(v))
        for key in ("installed","requested","active","problem"):
            write(n[key],int(key=="installed" or (key=="requested" and enabled)))
        cpu.mem_write(n["loaded"],u32(1)*2)
        self.reads = []
        self.inputs = {self.root:MANAGER,MANAGER+self.member:RESOURCE if member_id else 0,
                       RESOURCE+0x64:DATA,MANAGER+self.quest-4:neighbor,MANAGER+self.quest:current}
        item = self.rows.get(member_id,self.rows[QUEST])
        stage = item["stage"]
        self.length = item["length"]
        image = bytearray(self.length+16)
        struct.pack_into("<II",image,0,0xA0 if condition!="header" else 0,0x35303076)
        struct.pack_into("<III",image,0x28,*item["headers"])
        struct.pack_into("<II",image,0xC0,member_id,stage if condition!="map" else 255)
        image[-16:] = b"\xDA"*16
        other = bytearray(image)
        for pos,stock,edit in item["edits"]:
            struct.pack_into("<I",image,pos,edit if flat else stock)
            struct.pack_into("<I",other,pos,stock if flat else edit)
        if condition=="mixed":
            pos,stock,edit = item["edits"][0]
            require(len(item["edits"])>=2 and stock!=edit,"Need two distinct edits")
            struct.pack_into("<I",image,pos,stock if flat else edit)
        cpu.mem_write(DATA,bytes(image))
        cpu.mem_write(FRAME,bytes(68))
        write(FRAME+20,stage)
        cpu.reg_write(arm.UC_ARM_REG_CPSR,0x13)
        for i in range(13):
            cpu.reg_write(getattr(arm,"UC_ARM_REG_R"+str(i)),0)
        cpu.reg_write(arm.UC_ARM_REG_SP,STACK)
        cpu.reg_write(arm.UC_ARM_REG_LR,RETURN)
        cpu.reg_write(arm.UC_ARM_REG_R0,FRAME)
        cpu.emu_start(n["policy"],RETURN,timeout=2000000,count=65000)
        require(cpu.reg_read(arm.UC_ARM_REG_PC)==RETURN and cpu.reg_read(arm.UC_ARM_REG_SP)==STACK,
                "Unfinished stage callback")
        require(self.reads==[self.root,MANAGER+0xAD4C,MANAGER+self.member]+
                ([RESOURCE+0x64] if member_id else []),"Recheck the actual profile read")
        live = self.word(n["active"])
        require((live&255)==(stage if live else 0) and self.word(n["problem"])==int(enabled and not live),
                "Stage selection mismatch")
        after = cpu.mem_read(DATA,len(image))
        require(image!=other and after in (image,other),"Unexpected or partial member writes")
        return int(bool(live)),int(after==other)


def tables(package,pin):
    result = []
    with ZipFile(package) as z:
        for row in records(ROOT/"formats/terrain.tsv"):
            if (row["region"],row["platform"])!=(pin["region"],pin["platform"]):
                continue
            entries = [f for f in z.infolist() if f.filename.lower().endswith("/"+row["route"]+".vft")]
            require(len(entries)==1 and entries[0].file_size==int(row["bytes"]),"Wrong VFT table")
            data = z.read(entries[0])
            require(hashlib.sha256(data).hexdigest()==row["table_sha256"],"VFT table hash")
            result.append(data)
    require(list(map(len,result))==[27248,32620],"Need both VFT1 tables in route order")
    return result

def tests(rows):
    for key in rows:
        yield "enable",key,CONTROL,key,"valid",True,False
        yield "repeat",key,CONTROL,key,"valid",True,True
        yield "restore",key,CONTROL,key,"valid",False,True
        yield "missing",key,CONTROL,0,"valid",True,False
        yield "conflict",key,OTHER if key==QUEST else QUEST,key,"valid",True,False
    for name,current,neighbor,member in (
            ("swapped",CONTROL,QUEST,0),("both out",CONTROL,CONTROL,0),("both in",QUEST,QUEST,0),
            ("other resource",OTHER,CONTROL,QUEST),("fallback",CONTROL,CONTROL,QUEST),
            ("not listed",QUEST,CONTROL,CONTROL),("equal",QUEST,QUEST,QUEST),
            ("low half",0x10066,0xA1A10066,QUEST)):
        yield name,current,neighbor,member,"valid",True,False
    for issue in ("header","map","mixed"):
        yield issue,QUEST,CONTROL,QUEST,issue,True,False
    yield "restore conflict",QUEST,OTHER,QUEST,"valid",False,True


def expected(rows,read_id,member,condition,enabled,flat):
    # A reference decision for one choice of the manager field. The ELF does the actual work.
    key = read_id&65535
    needed = key in rows
    if not member or condition in ("map","header") or (needed and key!=member):
        return int(enabled and not needed),0
    if member not in rows:
        return int(enabled),0
    if condition=="mixed":
        return 0,0
    return int(enabled),int(enabled!=flat)


HEADER = "region platform case runs active changed different_from_native_id".split()


def run(elfs,packages):
    pins = list(records(PINS))
    elf = {file_hash(f):f for f in elfs}
    zips = {file_hash(f):f for f in packages}
    require(len(elf)==len(elfs)==4 and set(elf)=={p["linked_elf"] for p in pins},
            "Need all four exact v1.2.8 linked images")
    require(len(zips)==len(packages)==6 and set(zips)=={p["package_sha256"] for p in pins},
            "Need all six exact v1.2.8 standalone ZIPs")
    rows = []
    for pin in pins:
        region = pin["region"]
        data = tables(zips[pin["package_sha256"]],pin)
        pol = Policy(elf[pin["linked_elf"]].read_bytes(),region,data)
        counts = {}
        for case,current,neighbor,member,*opts in tests(pol.rows):
            actual = pol.choose(current,neighbor,member,*opts)
            native = expected(pol.rows,current,member,*opts)
            wanted = native if region=="jpn" else expected(pol.rows,neighbor,member,*opts)
            require(actual==wanted,f"Unexpected {region} decision for {case}")
            tally = counts.setdefault(case,Counter())
            tally.update(runs=1,active=actual[0],changed=actual[1],delta=int(actual!=native))
        rows.extend((region,pin["platform"],name,t["runs"],t["active"],t["changed"],t["delta"])
                    for name,t in counts.items())
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--elfs",type=Path,nargs=4,required=True,metavar="ELF")
    p.add_argument("--packages",type=Path,nargs=6,required=True,metavar="ZIP")
    a = p.parse_args()
    found = run(a.elfs,a.packages)
    with RESULTS.open(encoding="utf8") as f:
        saved = list(csv.reader(f,delimiter="\t"))
    require(saved==[HEADER]+[list(map(str,row)) for row in found],"Policy experiment changed")
    print(json.dumps(dict(launches=sum(r[3] for r in found),divergences=sum(r[6] for r in found))))


if __name__=="__main__":
    main()
