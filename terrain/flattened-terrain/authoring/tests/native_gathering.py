"""Bounded CPU replay of the item getters, record copies and two spatial tests.

An isolated ARM instruction harness with scratch objects. No emulator process,
debug protocol, live RAM, game files, or title profile is modified. Unicorn
is an optional test dependency. The editor and ZIP checks do not require it.
"""
import argparse
import json
import math
from pathlib import Path
from struct import pack, unpack, unpack_from
from zipfile import ZipFile

import unicorn as uc
import unicorn.arm_const as arm

from native_profiles import BASE, INPUTS
from level_items import read_items, table, surface, nearest
from steppe_data import fetch, members
from verify_patch import check, sha, u, vec

# Offsets are relative to the first retail update. Only the spans used here
# are compared. The three executables have different surrounding layouts.
REGIONS = {
    "JPN": (0, 0, 0xB3F8B8, 0x96523C),
    "USA": (0x3268, 0x19CB4, 0xB56B98, 0x97BB54),
    "EUR": (0x3268, 0x19CDC, 0xB56BE8, 0x97BB8C),
}
SPANS = {
    "accessors": (0x23AC28, 0x23AD38),
    "fixed": (0x5A0080, 0x5A00B8),
    "fixedAlternate": (0x5A0CFC, 0x5A0D30),
    "grouped": (0x59F854, 0x59F898),
    "stride36": (0x5A0110, 0x5A012C),
    "stride28": (0x59F780, 0x59F790),
    "firstPredicate": (0x59F960, 0x59F9D8),
    "selector": (0x5A0A78, 0x5A0C04),
}
# Private addresses inside the CPU harness.
SCRATCH = 0x2000000
MANAGER, RECORD, LIVE, POINT, SINK = (SCRATCH+i for i in (0, 0x5100, 0x5500, 0x5700, 0x5900))
RESOURCE, BODY, STACK, RET = (SCRATCH+i for i in (0x6000, 0x7000, 0xB000, 0xC000))
R0, R1, R2, R3, R4 = (getattr(arm, "UC_ARM_REG_R"+str(i)) for i in range(5))


def f32(n):
    return unpack("<f", pack("<f", n))[0]


def within(p, q, r, height):
    """Reproduce the half-open vertical range and inclusive squared XZ check."""
    x, y, z = map(f32, q)
    dx, dz = f32(x-p[0]), f32(z-p[2])
    return (f32(p[1]-.5*height) <= y < f32(p[1]+.5*height)
            and f32(f32(dx*dx)+f32(dz*dz)) <= f32(r*r))


class CPU:
    def __init__(self, name, path, reference):
        getter, shift, call_a, call_b = REGIONS[name]
        buf = path.read_bytes()
        check(sha(buf) == INPUTS[name][1], "Wrong update for "+name)
        self.getter = 0x23AC28+getter
        self.delta = shift
        self.selector = 0x5A0A78+shift
        self.first = 0x59F8FC+shift
        self.probes = 0
        self.tags = {}
        def word(a):
            return u(buf, a-BASE)
        def call(a, target):
            check(word(a)>>24 == 0xEB and (word(a)&0xffffff) == ((target-a-8)//4)&0xffffff, "Call at "+hex(a))
        for label, (start, end) in SPANS.items():
            change = getter if label=="accessors" else shift
            block = buf[start+change-BASE:end+change-BASE]
            check(reference[start-BASE:end-BASE] == block, "Unexpected ARM span "+label)
            self.tags[label] = dict(start=hex(start+change), bytes=len(block), sha256=sha(block))
        for site, target in ((0x5A0018, 0), (0x5A0C94, 0), (0x5A0134, 0x38),
                             (0x5A0DAC, 0x38), (0x59F728, 0x78), (0x59F74C, 0xC4)):
            call(site+shift, self.getter+target)
        call(0x5A0178+shift, 0x59F6E8+shift)
        for site, target in ((call_a,self.first), (call_b,self.selector)):
            call(site, target)
            body = [word(a) for a in range(site-16,site,4)]
            check(0xE5D01009 in body and 0xE2802010 in body, "Caller area and position")
        check(word(self.getter+0x22c) == 0x535049 and word(self.getter+0x128)==0xe3a02034
              and word(self.getter+0x14c)==0xe2401a02 and word(self.getter+0x150)==0xe2511003, "IPS header or version")
        check(word(self.first+0x280) == word(self.selector+0x190) == 0x3F000000, "Height scale")
        check(word(self.first+0x24)==0xe59f0250 and word(self.selector+0x20)==0xe59f3164, "Literal load")
        state = word(self.first+0x27c)
        check(state==word(self.selector+0x18c), "Shared state")
        self.meta = dict(image=sha(buf), getter=hex(self.getter), loader=hex(self.getter+0x110),
                         spatialPrefix=hex(self.first), selector=hex(self.selector),
                         callers=[hex(call_a),hex(call_b)], regions=self.tags)
        # Copy only the inspected pages. The state pointer and resource backing
        # are synthetic and exist only in this independent CPU address space.
        self.cpu = c = uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_ARM)
        for first, last in [(self.getter,self.getter+0x260), (0x59F6E8+shift,0x5A0E48+shift)]:
            start, end = first&~4095, (last+4095)&~4095
            c.mem_map(start,end-start)
            c.mem_write(start,buf[start-BASE:end-BASE])
            c.mem_protect(start,end-start,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        c.mem_map(SCRATCH,0x10000,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
        c.mem_map(state&~4095,4096,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
        c.mem_write(state,pack("<I",LIVE))
        c.mem_write(MANAGER+0x4A1C,pack("<I",RECORD))
        c.mem_write(LIVE+0x14,pack("<I",1))  # Enable the bit selected by RECORD+0x61.
        c.reg_write(arm.UC_ARM_REG_C1_C0_2,0xF00000)
        c.reg_write(arm.UC_ARM_REG_FPEXC,0x40000000)
        self.loaded=None

    def run(self,start,stop,regs,count=140):
        c=self.cpu
        c.reg_write(arm.UC_ARM_REG_SP, STACK)
        c.reg_write(arm.UC_ARM_REG_LR, RET)
        for key,value in regs.items():
            c.reg_write(key,value)
        c.emu_start(start,stop,count=count)
        check(c.reg_read(arm.UC_ARM_REG_PC)==stop, "Unexpected end of ARM span starting at "+hex(start))
        return c.reg_read(R0)

    def word(self,a):
        return unpack("<I",self.cpu.mem_read(a,4))[0]

    def load(self,data,name="m01d"):
        if data is self.loaded:
            return
        check(data[:8] == b"IPS\0\3 \0\0" and len(data)==52+u(data,12),"IPS header")
        self.cpu.mem_write(RESOURCE+0x64,pack("<I",BODY)+data[8:52])
        self.cpu.mem_write(BODY,data[52:])
        self.loaded=data
        self.offsets=table(data,name)

    def install(self,data,area,label,name="m01d"):
        self.load(data,name)
        c=self.cpu
        at=self.offsets[area,label]
        if name=="m01d_tuto":
            check(label.startswith("T"),"Expected tutorial site")
            label=label[1:]
        fixed=label[0]=="F"
        if fixed:
            args={R0:RESOURCE,R1:area,R2:SINK,R3:SINK+4}
            check(self.run(self.getter,RET,args)==1, "Fixed table pointer")
            index=int(label[1:])-1
            entry=self.word(SINK)+36*index
            xyz=entry+4
        else:
            group,index=(int(i)-1 for i in label[1:].split("."))
            check(self.run(self.getter+0x38,RET,{R0:RESOURCE,R1:area})>group,"Group count")
            c.mem_write(STACK,pack("<I",SINK+4))
            args={R0:RESOURCE,R1:area,R2:group,R3:SINK}
            check(self.run(self.getter+0x78,RET,args)==1,"Group table pointer")
            entry=self.word(SINK)+28*index
            xyz=entry
        check(index<self.word(SINK+4) and xyz==BODY+at-52,"Getter / parser disagreement")
        c.mem_write(RECORD,bytes(0x94))
        c.mem_write(STACK+(0 if fixed else 12),pack("<I",entry))
        for key in (("fixed","fixedAlternate") if fixed else ("grouped",)):
            a,b=SPANS[key]
            c.mem_write(RECORD+0x34,bytes(32))
            self.run(a+self.delta,b+self.delta,{R0:RECORD,R4:RECORD})
            check(c.mem_read(RECORD+0x34,12)==data[at:at+12] and
                  c.mem_read(RECORD+0x4C,8)==data[at+12:at+20],"Record position/range")
        # One eligible record only. No assertion about the activation flag,
        # item choice, remaining count, rank or quest conditions in a real run.
        c.mem_write(RECORD+0x19,b"\1")
        c.mem_write(RECORD+0x28,pack("<I",SINK))
        c.mem_write(RECORD+0x2E,bytes([1 if fixed else 2,area,1,0]))
        self.area=area
        self.pos=vec(data,at)
        self.radius,self.height=unpack_from("<ff",data,at+12)
        check(0<self.radius<1000 and 0<self.height<1000,"Range")
        return self.pos

    def probe(self,q,eligible=True):
        expected=eligible and within(self.pos,q,self.radius,self.height)
        c=self.cpu
        c.mem_write(POINT,pack("<3f",*q))
        args={R0:MANAGER,R1:self.area,R2:POINT,R3:SINK}
        record=self.run(self.selector,RET,args)
        check(record==(RECORD if expected else 0),f"Selector mismatch for {self.pos} at {q}")
        c.mem_write(STACK,pack("<I",SINK+8))
        # Stop on acceptance or on rejection before non-geometric side effects.
        # The prefix also checks the caller's item reference against RECORD+0x28.
        self.run(self.first,self.first+(0xdc if expected else 0x274),args)
        self.probes+=1
        return expected

    def negative_controls(self):
        """Match a valid center but remove one independent precondition at a time."""
        c = self.cpu
        for addr, off in ((RECORD+0x19,0), (RECORD+0x30,0), (LIVE+0x14,0),
                          (RECORD+0x78,1), (RECORD+0x2F,0)):
            old=bytes(c.mem_read(addr,1))
            c.mem_write(addr,bytes([off]))
            check(not self.probe(self.pos,eligible=False),"Activation control")
            c.mem_write(addr,old)

    def boundaries(self):
        x,y,z=self.pos
        bottom=f32(y-self.height/2)
        top=f32(y+self.height/2)
        check(self.probe((x,bottom,z)) and not self.probe((x,bottom-.125,z)),"Lower endpoint")
        check(self.probe((x,top-.125,z)) and not self.probe((x,top,z)),"Upper endpoint")
        check(self.probe((x+self.radius-.125,y,z)) and not self.probe((x+self.radius+.125,y,z)),"Radius")
        # Floating-point addition need not recover the original radius
        # exactly. Test an exact boundary in a translated scratch record.
        self.cpu.mem_write(RECORD+0x34,bytes(12))
        self.pos=(0.,0.,0.)
        check(self.probe((self.radius,0,0)) and not self.probe((self.radius,0,1)),"Inclusive XZ")
        self.pos=(x,y,z)
        self.cpu.mem_write(RECORD+0x34,pack("<3f",*self.pos))
        self.negative_controls()


def archive(path,digest):
    check(sha(path.read_bytes())==digest, "Package drift "+path.name)
    with ZipFile(path) as z:
        names=[n for n in z.namelist() if n.endswith("/m01.arc")]
        check(len(names)==1,"Expected one shared archive")
        return z.read(names[0])


def baseline_data(location, controls):
    backup=location/"JPN-Steppe-overlay-backup"/"previous"/"data"/"m01.arc"
    arc=backup.read_bytes()
    check(sha(arc)==controls["legacyArcs"]["data/m01.arc"], "0.5.1 snapshot")
    trial,=list((location/"item-control").glob("*/JPN*.zip"))
    trial_arc=archive(trial,controls["controlSha256"])
    check(read_items(arc)[1]==read_items(trial_arc)[1],"Control IPL data changed")
    points={}
    for n in (4,7):
        legacy=surface(fetch(members({"m01":arc}),n,"g00"))
        for record in controls["areas"][f"m01a{n:02d}"]:
            points[n,record["site"]]=(record["previousGround"],legacy)
    return read_items(arc)[0]["m01d"], read_items(trial_arc)[0]["m01d"], points


def exercise(machine, region, release, verified, baseline):
    stock,control,old_ground=baseline
    filename=region+"-Fields-04-07-Level-Azahar.zip"
    desc,=[p for p in verified["packages"] if p["name"]==filename]
    arc=archive(release/"Fields-04-07-Level-Azahar-all"/filename,desc["sha256"])
    points=read_items(arc)[0]["m01d"]
    check(sha(stock)==verified["itemSets"]["m01d"] and sha(arc)==desc["shared"],"Shared resource")
    results=[]
    for n in (4,7):
        room=verified["stages"][f"m01a{n:02d}-Level"]
        triangles=surface(fetch(members({"m01":arc}),n,"g00"))
        for row in room["items"]:
            label=row["label"]
            original=machine.install(stock,n,label)
            x,old,z=original
            check(list(original)==row["original"], "Unexpected original record")
            h,legacy=old_ground[n,label]
            gap,_,h=nearest(legacy,(x,h,z))
            check(gap<.01, "Missing 0.5.1 support")
            gap,_,floor=nearest(triangles,(x,row["newSupport"],z))
            check(gap<.01, "Missing 0.6.0 support")
            check(machine.probe((x,row["originalSupport"],z)),"Original reference support")
            a=machine.probe((x,h,z))
            stale=machine.probe((x,floor,z))
            control_center=machine.install(control,n,label)
            b=machine.probe((x,h,z))
            edited=machine.install(points,n,label)
            check(list(edited)==row["edited"] and [machine.radius,machine.height]==row["properties"],"Trial record")
            match=machine.probe((x,floor,z))
            check(b and match,"Out-of-range support for synced point")
            machine.boundaries()
            samples={}
            for pose,stands in room["stands"].items():
                obs,=[o for o in stands["observations"] if o["site"]==label]
                q=obs["stand"]
                check(machine.probe(q),"Failed nearby stand "+str((n,label,pose,q)))
                samples[pose]=dict(position=q,accepted=True,
                    horizontalMargin=round(machine.radius-math.hypot(x-q[0],z-q[2]),3),
                    verticalMargin=round(machine.height/2-abs(q[1]-edited[1]),3))
            results.append(dict(area=n,site=label,source=row["source"],x=x,z=z,
                originalY=old,radius=machine.radius,halfHeight=machine.height/2,
                priorFloorY=round(h,4),priorInRange=a,controlY=control_center[1],controlInRange=b,
                newFloorY=round(floor,4),staleInRange=stale,editedY=edited[1],inRange=match,stands=samples))
    check(len(results)==27,"Candidate count")
    return results


def summarize(results):
    summary={}
    for n in (4,7):
        found=[p for p in results if p["area"]==n]
        samples=[s for p in found for s in p["stands"].values()]
        summary[f"{n:02d}"]=dict(count=len(found),
            priorOutside=[r["site"] for r in found if not r["priorInRange"]],
            controlInside=sum(r["controlInRange"] for r in found),
            staleOutside=[r["site"] for r in found if not r["staleInRange"]],
            editedInside=sum(r["inRange"] for r in found),
            standPasses=len(samples),
            smallestHorizontalMargin=min(s["horizontalMargin"] for s in samples),
            smallestVerticalMargin=min(s["verticalMargin"] for s in samples))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release",type=Path)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("snapshot",type=Path)
    for n,(path,_) in INPUTS.items():
        parser.add_argument("--"+n.lower(),type=Path,default=path)
    args=parser.parse_args()
    ref=args.jpn.read_bytes()
    report=args.evidence
    verified=json.loads((report/"verified.json").read_bytes())
    controls=json.loads((report/"item-control.json").read_bytes())
    baseline=baseline_data(args.snapshot,controls)
    result=dict(evidence="Offline ARM CPU test only. Synthetic flags, one record, area index and supplied query coordinates. "
                "No quest, movement, runtime surface selection, rendered prop, prompt or reward claim.",
                library=uc.__version__,sourceRevision=verified["editorSha256"],
                predicate="y - h/2 <= query.y < y + h/2 and dx^2 + dz^2 <= radius^2",
                compared="Each record tested separately, including grouped alternatives. Legacy and control inputs "
                "use the same archived JPN baseline across CPUs. The new pair is read separately per title.",
                images={})
    for name in REGIONS:
        cpu=CPU(name,getattr(args,name.lower()),ref)
        cases=exercise(cpu,name,args.release,verified,baseline)
        check(result.setdefault("cases",cases)==cases,"Regional result differs")
        check(result.setdefault("summary",summarize(cases))==summarize(cases),"Summary mismatch")
        result["images"][name]=dict(cpu.meta,pairedSpatialProbes=cpu.probes)
        print(name, cpu.probes, "probe pairs passed")
    result["pairedSpatialProbes"]=sum(v["pairedSpatialProbes"] for v in result["images"].values())
    (report/"native-gathering.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"]))
    print("PASS   ARM instruction windows only")


if __name__=="__main__":
    main()
