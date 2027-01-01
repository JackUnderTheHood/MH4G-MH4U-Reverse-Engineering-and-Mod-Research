"""Load original SBCs and replay two native floor queries in an isolated ARM CPU.

Supply one synthetic static resource, all part switches enabled, and no dynamic
objects. Exercise the monster-side call fragment under both possible filter
masks. The caller context, feature conditions and current quest are unknown.
No live emulator, debugger or game process is used.
"""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import json
from math import hypot, isfinite
from pathlib import Path
from struct import pack, unpack, unpack_from
from zipfile import ZipFile

import unicorn as uc
from unicorn import arm_const as arm

from compare_placement_trials import FULL, OLD, PAIR
from field_routes import Geometry
from native_profiles import BASE, INPUTS, inspect
from placement_audit import STEPS, TAGS, EXPECTED, original, table
from steppe_data import members, fetch, read_archives
from verify_patch import check, h, layout, seams, sha


G = 0x02000000
HEAP = G+0x200000
MGR, RES, REG, TREE = (G+i for i in (0x4000, 0x10000, 0x11000, 0x12000))
STREAM, POINT, OUT = (G+i for i in (0x20000, 0x21000, 0x22000))
ACTOR, STATE = G+0x24000, G+0x26000
STACK, RET = G+0x140000, G+0x150000
R = [getattr(arm,"UC_ARM_REG_R%d"%i) for i in range(13)]+[arm.UC_ARM_REG_SP,arm.UC_ARM_REG_LR,arm.UC_ARM_REG_PC]
CALL = dict(JPN=0x8ff6bc, USA=0x915e5c, EUR=0x915e94)
REFERENCE = Path("exports/Steppe-Fields-v0.7.1")
SESSION, STAGE, FLAGS, TABLE, LIST = (G+i for i in (0x30000,0x40000,0x50000,0x52000,0x53000))


@lru_cache(None)
def profile(region):
    path,digest = INPUTS[region]
    info = inspect(region,path)
    image = path.read_bytes()
    check(sha(image)==digest,"Update hash")
    def word(a):
        return unpack_from("<I",image,a-BASE)[0]
    def bl(a):
        op=word(a)
        check(op>>24==0xeb,"Expected call")
        return a+8+4*(((op&0xffffff)^0x800000)-0x800000)
    def literal(a):
        op=word(a)
        check(op&0xffff0000==0xe59f0000,"Expected positive PC-relative literal")
        return word(a+8+(op&4095))
    needle=pack("<I",0x77cf8df8)
    check(image.count(needle)==1,"SBC loader uniqueness")
    loader=BASE+image.index(needle)-0x3e0
    check(loader==(0x15f5f8 if region=="JPN" else 0x160248) and bl(loader+0x13c)==0x1076cc,"Loader contract")
    primary,shell,entry=(int(info["queries"][k]["address"],16) for k in ("height_01","height_10","height_entry"))
    vtable=literal(primary+0xba0)
    check(word(vtable+0x2c)==primary-0x1360,"Manager surface filter")
    manager=int(info["manager_literal"],16)
    call=CALL[region]
    check(bl(call)==shell and literal(call-8)==manager,"Actor dispatch")
    ops=[word(call+i) for i in range(-44,40,4) if i]
    check(ops==[0xe3500001,0x03a05080,0xe28d000c,0xe58d5008,0xe88d0201,0xe5940e28,
                0xe3a02000,0xe28d1010,0xe5d0314c,0xe59f023c,0xe5900000,
                0xed8d0a05,0xe5960000,0xe59d1010,0xe3a0202c,0xe5a01198,0xe59d1014,
                0xe5801004,0xe59d1018,0xe5801008],"Actor setup or XYZ store")
    selector=bl(call-0x30)
    mapper=bl(selector+0x14)
    check(word(mapper)&0xfffff000==0xe59f3000 and word(mapper+16)==0xe5933c8c,"Stage lookup")
    stage=word(mapper+8+(word(mapper)&4095))
    return image,dict(selector=selector,mapper=mapper,flagManager=literal(call-0x38),
                      session=literal(selector+8),stage=stage,loader=loader, heapRoot=bl(loader+0x13c), heap=literal(loader+0x354)+16,
                      streamOpen=bl(loader+0x18),read=bl(loader+0x4c),streamClose=bl(loader+0x630),
                      manager=manager, vtable=vtable, primary=primary, shell=shell, caller=call, entry=entry)


class Ground:
    """One game update, one native resource slot and a scratch arena."""
    def __init__(self,region):
        image,self.addr=profile(region)
        self.v=c=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_ARM)
        c.mem_map(BASE,0x1100000)
        c.mem_write(BASE,image)
        c.mem_protect(BASE,0xc00000,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        c.mem_map(G,0x700000)
        c.reg_write(arm.UC_ARM_REG_C1_C0_2,0xf00000)
        c.reg_write(arm.UC_ARM_REG_FPEXC,0x40000000)
        c.reg_write(arm.UC_ARM_REG_C13_C0_3,G+0x160000)
        self.next=HEAP
        self.w(G+0x100+60,G+0x2020)
        heap=G+0x1000
        self.w(heap,G+0x1100)
        for i in (0x20,0x24,0x28):
            self.w(G+0x1100+i,G+0x2000)
        self.w(self.addr["heap"],heap)
        self.stub(self.addr["heapRoot"],lambda:heap)
        self.stub(self.addr["streamOpen"],lambda:self.r(0))
        self.stub(self.addr["streamClose"],lambda:0)
        self.stub(self.addr["read"],self.read)
        self.stub(G+0x2020,lambda:0)
        self.stub(G+0x2000,self.alloc)
        self.w(ACTOR+0xe28,STATE)
        self.w(self.addr["flagManager"],FLAGS)
        self.w(self.addr["stage"],STAGE)
        self.w(self.addr["session"],SESSION)
        self.w(STAGE+0xc8c,1)
        self.w(FLAGS+0x74c,TABLE)
        self.w(STATE+0x5f5,1,"B")
        self.w(MGR,self.addr["vtable"])
        self.w(self.addr["manager"],MGR)
        self.cache={}
        self.trace=[]
        self.record=False
        def origin(cpu,*_):
            if self.record:
                self.trace.append(unpack("<3f",self.get(self.r(1),12)))
        entry=self.addr["entry"]
        c.hook_add(uc.UC_HOOK_CODE,origin,begin=entry,end=entry)

    def r(self,i):
        return self.v.reg_read(R[i])

    def w(self,a,v,fmt='I'):
        self.v.mem_write(a,v if isinstance(v,bytes) else pack("<"+fmt,v))

    def get(self,a,n=4):
        return bytes(self.v.mem_read(a,n))

    def word(self,a):
        return unpack("<I",self.get(a))[0]

    def stub(self,at,handler):
        def callback(cpu,*_):
            cpu.reg_write(R[0],handler())
            cpu.reg_write(R[15],self.r(14))
        self.v.hook_add(uc.UC_HOOK_CODE,callback,begin=at,end=at)

    def run(self,at,args,end=RET):
        c=self.v
        for i,v in enumerate(args):
            c.reg_write(R[i],v)
        c.reg_write(R[13],STACK)
        c.reg_write(R[14],RET)
        c.emu_start(at,end,count=4000000)
        check(self.r(15)==end,f"Unexpected PC {self.r(15):x}")
        return self.r(0)

    def read(self):
        start=self.cursor
        size=self.r(2)
        self.cursor+=size
        check(self.cursor<=len(self.blob),"Overread")
        if size:self.w(self.r(1),self.blob[start:self.cursor])
        return size

    def alloc(self):
        n=self.r(1)
        p=self.next
        self.next+=max(16,(n+15)&~15)
        check(self.next<HEAP+0x500000,"Arena exhausted")
        return p

    def load(self,d,n,shell=True):
        self.cursor=0
        self.blob=d
        self.room=n
        self.shell=shell
        self.cache.clear()
        self.w(RES,bytes(0x10000))
        self.w(RES,G+0x100)
        ok=self.run(self.addr["loader"],[RES,STREAM])
        check(ok==1 and self.cursor==len(d),"SBC loader")
        self.w(REG+5,1,"B")
        self.w(REG+0x10,16 if shell else 1)
        self.w(REG+0x14,1<<n)
        self.w(REG+0x54,RES)
        self.w(REG+0x58,TREE)
        self.w(REG+0x5c,h(d,16))
        for i in range(h(d,16)):
            self.w(TREE+64*i+12,1,"B")
        broad=MGR+0x98+n*80
        self.w(broad+0x2c,1)
        self.w(broad+0x38,REG+0x180)
        self.w(REG+0x180,REG+0x200)
        self.w(REG+0x208,REG)
        self.w(REG+0x210,d[40:72])
        self.w(MGR+0x88,REG+0x190)
        self.w(REG+0x190,REG)
        self.w(MGR+0x7c,1)
        self.w(MGR+0x80,1)
        self.w(STATE+0x14c,n,"B")
        self.w(TABLE+n*4,LIST)

    def probe(self,p,mask=0,actor=True):
        # Cache identical float inputs only within one resource and mask.
        raw=pack("<fff",*p)
        key=(raw,mask,actor)
        if key in self.cache and not self.record:
            return self.cache[key]
        if self.shell and actor:
            call=self.addr["caller"]
            # Exercise both list outcomes with a synthetic selector byte. The
            # native mapper indexes the list by room for stage 1. Start from
            # the state position, not from a prepared register or stack copy.
            self.w(LIST,bytes([254 if mask else 1,255]))
            self.w(STACK+0x10,b"\x55"*16)
            self.w(STACK+12,0x55)
            self.w(STATE+0x198,raw)
            self.run(call-0x64,[STATE,0,0,0,ACTOR,0,ACTOR+0xe28,0,0,0],call+0x28)
            check(self.word(STACK+8)==mask,"Unexpected actor filter")
            ok=self.word(STACK+12)
            saved=self.get(STATE+0x198,12)
            check(saved[:4]==raw[:4] and saved[8:]==raw[8:],"Actor XZ changed")
            value=unpack_from("<f",saved,4)[0]
        else:
            self.w(POINT,raw)
            self.w(OUT,0x55)
            self.w(STACK,pack("<4I",OUT,0,mask,0))
            self.run(self.addr["shell" if self.shell else "primary"],[MGR,POINT,0,self.room])
            ok=self.word(OUT)
            value=unpack('<f',pack('<I',self.v.reg_read(arm.UC_ARM_REG_S0)))[0]
        check(ok in (0,1) and isfinite(value),"Invalid floor query")
        if not ok:check(unpack_from("<f",raw,4)[0]==value,"Unexpected fallback on miss")
        self.cache[key]=ok,value
        return ok,value


def corridor(ground,alternate,stage):
    # Sample each approach in its original local direction. Restrict this
    # test to the footprint of the static G00. Ignore portal trigger logic.
    floor=Geometry(52)
    floor.add("g00",fetch(stage,6,"g00"))
    out={}
    exits,arrivals=seams.read_info(stage["m01a06d-info"])
    for peer,slot,(x,y,z) in arrivals:
        if peer not in (5,8):continue
        (u,_,v),=[q for j,k,q in exits if (j,k)==(peer,slot)]
        scale=hypot(u-x,v-z)
        dx,dz=(u-x)/scale,(v-z)/scale
        errors=Counter()
        offsets=[]
        for j in range(-800,1041,40):
            for k in range(-240,241,40):
                a,b=x+j*dx+k*dz,z+j*dz-k*dx
                pts=[t for t,_,_ in floor.heights(a,b)]
                if not pts:
                    errors["outside"]+=1
                    continue
                bed=min(pts,key=lambda t:abs(t-y))
                ok,actual=ground.probe((a,bed+100,b))
                if not ok:
                    errors["bedMiss"]+=1
                    continue
                if abs(actual-bed)>.1:
                    errors["differentBed"]+=1
                hit,height=alternate.probe((a,actual,b))
                if not hit:
                    errors["shellMiss"]+=1
                    continue
                offsets.append(height-actual)
        out[peer]=dict(samples=47*13,paired=len(offsets),exceptions=dict(errors),
                       minOffset=min(offsets),maxOffset=max(offsets))
    return out


def archive(path):
    with ZipFile(path) as z:
        rows={Path(k).stem:z.read(k) for k in z.namelist()}
        check(len(rows)==len(z.namelist()),"Repeated archive name")
        return rows


def placements(files):
    pairs=[((tag,p.name,p.off),p) for tag in TAGS for p in table(files[tag],tag)[1]]
    check(len(dict(pairs))==len(pairs)==1559,"Placement identity")
    return dict(pairs)


def select(root,region):
    return root/(FULL+"-all")/(region+"-"+FULL+".zip")


def verify_difference(previous,edited,tag="m01",member="m01a06d-a-g00-shell",expected_count=8):
    # Restrict the change between releases to one exact member. Check even
    # untouched compressed members to catch accidental repacks.
    check(previous.keys()==edited.keys() and len(edited)==expected_count,"Unexpected selection size")
    check([k for k in previous if previous[k]!=edited[k]]==[tag],"Changes outside "+tag)
    a,b=previous[tag],edited[tag]
    x,y=layout.archive_members(a),layout.archive_members(b)
    check(list(x)==list(y),"Member order")
    different=[]
    for k,e in x.items():
        _,i,length,_=e
        _,j,size,_=y[k]
        if a[i:i+length]!=b[j:j+size]:different.append(k[0].split("\\")[-1])
    check(different==[member],"Unexpected member change")
    return dict(changed=different[0],retainedArchives=expected_count-1,retainedMembers=len(x)-1)


def refit_difference(previous,edited):
    """Confirm which map members changed relative to the archived 0.7.3 trial."""
    check(previous.keys()==edited.keys() and len(edited)==8 and
          [k for k in previous if previous[k]==edited[k]]==["m01a06"],"Unexpected field delta")
    allowed={"m01":{f"m01a0{n}d-a-"+name for n in (4,7,8)
                    for name in ("g00","g00-shell","cam","w00","w00-shell")}|{"m01a08d-info","m01d"},
             "m01a04":{"m01a04d"},"m01a07":{"m01a07d","m01a07d-nolight","m01a07d-light"},"m01a08":{"m01a08d"}}
    result={}
    for tag,names in allowed.items():
        a,b=previous[tag],edited[tag]
        x,y=layout.archive_members(a),layout.archive_members(b)
        check(list(x)==list(y),"Map member order")
        changed=set()
        for k,(_,i,length,_) in x.items():
            _,j,size,_=y[k]
            if a[i:i+length]!=b[j:j+size]:changed.add(k[0].split("\\")[-1])
        check(changed==names,f"Unexpected map members on {tag} {changed^names}")
        result[tag]=sorted(changed)
    before,after=placements(previous),placements(edited)
    check(before.keys()==after.keys(),"Changed record mask")
    by_area=Counter()
    for k,v in before.items():
        w=after[k]
        check(v[:-1]==w[:-1] and v.point[::2]==w.point[::2],"Unrelated placement field changed")
        if v!=w:by_area[v.area]+=1
    check(by_area=={4:19,7:50,8:441},"Unexpected placement changes")
    return dict(members=result,verticalAdjustments=dict(by_area))


def sample(ground,alternate,point,modes):
    x,y,z=point
    # The primary wrapper receives an explicitly lifted position. The
    # actor fragment passes the unmodified point to the alternate query.
    p=(x,y+100,z)
    g=ground.probe(p)
    s=alternate.probe(point)
    if modes:
        check(g==ground.probe(p,128),"Primary sensitivity")
        check(s==alternate.probe(point,128),"Alternate sensitivity")
        check(s==alternate.probe(point,0,False) and s==alternate.probe(point,128,False),
              "Alternate wrapper differed from caller store")
    return g,s


def controls(ground,alternate,p):
    # Check the exact position entering the dispatch, including null reference
    # behavior. A query miss must preserve Y in the actor fragment.
    for cpu in (ground,alternate):
        cpu.record=True
        for m in (0,128):
            cpu.trace.clear()
            cpu.probe(p,m)
            check(len(cpu.trace)==1,"Missing query trace")
            x,y,z=unpack("<3f",pack("<3f",*p))
            target=unpack("<f",pack("<f",y+(100 if cpu.shell else 0)))[0]
            check(cpu.trace[0]==(x,target,z),"Unexpected start height")
        cpu.record=False
        check(cpu.probe((40000,-1100,40000))==(0,-1100),"Out-of-bounds guard")
        cpu.cache.clear()


def survey(reg,root,report,details):
    base=original(reg)
    base["m01"]=read_archives(reg)["m01"]
    path=select(root,reg)
    prev=select(REFERENCE,reg)
    expected,=[p for p in report["packages"] if p["name"]==path.name]
    check(sha(path.read_bytes())==expected["sha256"],"Wrong candidate")
    baseline=REFERENCE.parent.parent/"reports/v071/verified.json"
    index=json.loads(baseline.read_bytes())["packages"]
    prior,=[p for p in index if p["name"]==prev.name]
    check(sha(prev.read_bytes())==prior["sha256"],"Wrong reference")
    old=archive(prev)
    new=archive(path)
    revision=json.loads((root/"packs.json").read_bytes())["version"]
    check(revision in ("0.7.2.0","0.7.3.0","0.7.4.0"),"Unknown floor release")
    if revision in ("0.7.3.0","0.7.4.0"):
        pool=select(REFERENCE.with_name("Steppe-Fields-v0.7.2"),reg)
        ref=json.loads((baseline.parent.parent/"v072/verified.json").read_bytes())["packages"]
        prior_pool,=[p for p in ref if p["name"]==pool.name]
        check(sha(pool.read_bytes())==prior_pool["sha256"],"Wrong pool reference")
        middle=archive(pool)
        parent=new
        if revision=="0.7.4.0":
            apron=select(REFERENCE.with_name("Steppe-Fields-v0.7.3"),reg)
            archived=json.loads((baseline.parent.parent/"v073/verified.json").read_bytes())
            refit,=[p for p in archived["packages"] if p["name"]==apron.name]
            check(sha(apron.read_bytes())==refit["sha256"],"Wrong meadow reference")
            parent=archive(apron)
        change=dict(pool=verify_difference(old,middle),
                    apron=verify_difference(middle,parent,"m01a08","m01a08d"))
        if revision=="0.7.4.0":
            change["wallsAndSteps"]=refit_difference(parent,new)
    else:change=verify_difference(old,new)
    before,after=placements(base),placements(new)
    historical=placements(old)
    check(before.keys()==after.keys() and sum(before[k]!=v for k,v in after.items())==1430,"Candidate keys")
    check(all(before[k][:-1]==v[:-1] for k,v in after.items()),"Placement metadata")
    sources=dict(stock=base, previous=old, current=new)
    if reg=="JPN":
        check(sha(PAIR.read_bytes())==OLD,"0.6.0 pair")
        sources["pair060"]=archive(PAIR)
    g,s=Ground(reg),Ground(reg)
    common=dict(images=INPUTS[reg][1],addresses={k:hex(v) for k,v in g.addr.items()},
                previous=prior["sha256"],current=expected["sha256"],difference=change)
    summary={}
    roads={}
    for n in STEPS:
        keys=[k for k,r in before.items() if r.area==n]
        check(Counter(before[k].kind for k in keys)==EXPECTED[n],"Region coverage")
        result={}
        for mode,files in sources.items():
            if mode=="pair060" and n not in (4,7):continue
            data=members({"m01":files["m01"]})
            g.load(fetch(data,n,"g00"),n,False)
            s.load(fetch(data,n,"g00-shell"),n,True)
            if n==6:roads[mode]=corridor(g,s,data)
            select_rows=after if mode=="current" else historical if mode=="previous" else before
            controls(g,s,select_rows[keys[0]].point)
            result[mode]={k:sample(g,s,select_rows[k].point,mode=="current") for k in keys}
            if mode=="current":
                result["stockCoordinates"]={k:sample(g,s,before[k].point,False) for k in keys}
        tested=defaultdict(dict)
        for mode,runs in result.items():
            for i,label in enumerate(("primary","alternate")):
                misses=Counter(before[k].kind for k,v in runs.items() if not v[i][0])
                tested[mode][label]=dict(hit=len(keys)-sum(misses.values()),miss=dict(misses))
        large=[k for k in keys if before[k].kind in ("Boss","Invader")]
        check(len(large)=={4:47,6:7,7:0,8:11}[n],"Large sample count")
        bounds=[]
        for layer in range(2):
            delta=[after[k].point[1]-result["current"][k][layer][1] for k in large]
            check(all(abs(d)<(10 if layer==0 else 12) for d in delta),"Large root clearance")
            bounds.append([min(delta),max(delta)] if delta else [])
        exceptions=[]
        for k in keys:
            rec=after[k]
            for i,kind in enumerate(("primary","alternate")):
                if not result["current"][k][i][0]:
                    check(not result["stock"][k][i][0] and rec.kind=="EMD" and
                          result["current"][k][1-i][0],"New miss or both floors missed")
                    exceptions.append((kind,rec.name,rec.slot))
            if reg=="JPN":
                row=[n,rec.kind,rec.species,rec.name,rec.slot,hex(rec.off),*before[k].point,*rec.point]
                for mode in ("stock","pair060","stockCoordinates","previous","current"):
                    for hit,value in result[mode][k] if mode in result else [(0,None)]*2:
                        row.append("n/a" if value is None else f"{value:.4f}" if hit else "miss")
                details.append(row)
        check(len(exceptions)=={4:6,6:2,7:0,8:0}[n],"Expected legacy markers")
        repaired=[k for k in keys if not result["previous"][k][1][0] and result["current"][k][1][0]]
        check(Counter(before[k].kind for k in repaired)==(dict(EMD=9,Small=2) if n==6 else {}),"Pool improvements")
        check(all(before[k].kind!="Small" or before[k].species==81 for k in repaired),"Pool rocks")
        summary[n]=dict(total=len(keys),uniquePositions=len(set(after[k].point for k in keys)),
                        large=len(large),largeYMinusPrimary=bounds[0],largeYMinusAlternate=bounds[1],
                        inheritedMiss=sorted(exceptions),restored=sorted((k[1],before[k].slot) for k in repaired),
                        trials=tested)
        print(reg,n,len(keys),"placements,",len(large),"large,",len(exceptions),"inherited exceptions",flush=True)
    check([roads["previous"][peer]["exceptions"] for peer in (5,8)]==[{"shellMiss":174},{"shellMiss":200}]
          and all(roads["current"][p]["paired"]==611 for p in (5,8)),"Pool query coverage")
    common.update(rooms=summary,pool=roads)
    return common


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("report",type=Path)
    ap.add_argument("output",type=Path)
    options=ap.parse_args()
    verified=json.loads(options.report.read_bytes())
    rows=[]
    profiles={reg:survey(reg,options.root,verified,rows) for reg in INPUTS}
    for key in ("USA","EUR"):
        for n in STEPS:
            result=profiles[key]["rooms"][n]
            jpn=profiles["JPN"]["rooms"][n]
            check(all(result[k]==jpn[k] for k in result if k!="trials") and
                  all(v==jpn["trials"][k] for k,v in result["trials"].items()),"Regional query drift")
        check(profiles[key]["pool"]==profiles["JPN"]["pool"],"Regional pool results")
    out=dict(evidence="Isolated regional CPU. Native SBC loader with synthetic input stream and allocation. "
             "One static resource, all parts active. A primary probe from Y+100 and a conditional actor-side alternate query "
             "from the marker with both filter outcomes. No scheduler, game, animation or hardware observations.",
             controls="stock = original tables and stage. pair060 = older JPN pair with stock placements. "
             "stockCoordinates = candidate collision with stock tables. previous = 0.7.1. current = inspected candidate.",
             version=json.loads((options.root/"packs.json").read_bytes())["version"],
             profiles=profiles)
    options.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf8")
    check(len(rows)==1559,"Output row count")
    with options.output.with_suffix(".csv").open("w",encoding="utf8",newline="") as fp:
        writer=csv.writer(fp,lineterminator="\n")
        writer.writerow(["room","role","species","member","index","offset","sourceX","sourceY","sourceZ","X","Y","Z"]+
                        [name+"_"+k for name in ("stock","pair060","stockCoordinates","previous","current")
                         for k in ("G00","G00shell")])
        writer.writerows(sorted(rows))
    print("PASS  Three regions, 65 large placements each, 1,222 paired pool samples each.")


if __name__=="__main__":
    main()
