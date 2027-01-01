"""Independent spawn tables, byte masks and exported Steppe collision samples."""
from collections import Counter, defaultdict, namedtuple
from functools import lru_cache
import json
import math
from pathlib import Path
import struct
from zipfile import ZipFile

from field_routes import Geometry, plane
from level_items import selected, SDL, read_items
from steppe_data import area_id, members, read_archives, fetch, parts, sbc_geometry
from terrace_walk import Chamber
from verify_patch import check, layout, sha, romfs, u, vec
from verify_fields import MOD, SBC, LAYERS, check_arc

STEPS=(4,6,7,8)
TAGS=("quest00","quest01","em_data")
EMD=0x0a0e48d4
QUEST=0x1bbfd18e
EXPECTED={
    4:dict(Boss=27,Invader=20,Small=185,EMD=237),
    6:dict(Boss=3,Invader=4,Small=165,EMD=138),
    7:dict(Small=195,EMD=118),
    8:dict(Boss=10,Invader=1,Small=148,EMD=308)}
Row=namedtuple("Row","area kind species slot name off point")
INPUTS=(
    ("44729f2a6929f70dd6de0f25220bad1c4c28f9da80f8fd08a9d9526aa6895fa6",
     "d2fb49c0ba0efcd812de387984dab3ad895ef51d0c3e723d160fb08248ea4d74"),
    ("583fe51496b9c0d5af2542adafb2635b22b219bbf9db91a9b1af56a7981a81cd",
     "d959a75d3597dd505c354cb12390247ca4a8f8bfa94e35e4865178e9de86bb52"))


def original(region):
    game=romfs.Game(romfs.DEFAULT,region.lower())
    a={"em_data":game.base.get("data/em_data.arc")}
    check(sha(a["em_data"])=="1db9c6ec8ac38a1783059e2d429d0ccf09d93104af821066335f7290ec50d66e","EMD source")
    for i,key in enumerate(TAGS[:2]):
        name=("data/" if region=="JPN" else "loc/data/")+key+".arc"
        check((name in game.update.entries)==(region=="JPN"),"Unexpected quest update")
        a[key]=(game.update if name in game.update.entries else game.base).get(name)
        check(sha(a[key])==INPUTS[region!="JPN"][i],"Quest archive identity")
    return a


def quest(name,d,stage_id=1,rooms=None):
    rooms=STEPS if rooms is None else rooms
    if d[u(d,0)+0x24]!=stage_id:return
    check(d[:8]==b"\xa0\0\0\0v005","Steppe quest header")
    def pointers(offset):
        while u(d,offset):
            yield u(d,offset)
            offset+=4
    tables=[("Boss",i) for i in pointers(u(d,40))]
    tables.extend(("Small",i) for p in pointers(u(d,44)) for i in pointers(p))
    tables.append(("Invader",u(d,48)+4))
    seen=set()
    for role,at in tables:
        step=44 if role=="Invader" else 40
        for j,i in enumerate(range(at,len(d),step)):
            if u(d,i)==0xffffffff:break
            if d[i+9] not in rooms or i in seen:continue
            seen.add(i)
            check(d[i+10]!=7,"Position override")
            yield Row(d[i+9],role,u(d,i),j,name,i+16,vec(d,i+16))
        else:raise ValueError("Missing actor sentinel")


def monster(name,d,stage_id=1,rooms=None):
    rooms=STEPS if rooms is None else rooms
    if not u(d,0x48):return
    check(d[:8]==b"emd\0\x01\0\0\0","EMD header")
    seen=defaultdict(list)
    for m in range(u(d,0x48),len(d),8):
        stage=d[m]
        if stage==255:break
        for a in range(u(d,m+4),len(d),16):
            area=d[a]
            if area==255:break
            for i in range(d[a+1]):
                at=u(d,a+4)+12*i
                for j in range(at,at+12,4):seen[j].append((stage,area,i))
                if stage==stage_id and area in rooms:
                    yield Row(area,"EMD",int(name[-3:]),i,name,at,vec(d,at))
    check(all(len(r)==1 or not any(m==stage_id and n in rooms for m,n,i in r) for r in seen.values()),"Aliased EMD vector")


@lru_cache(6)
def table(data,tag):
    kind=EMD if tag=="em_data" else QUEST
    decoded=selected(data,{kind})
    check(len(decoded)==(110 if kind==EMD else 207 if tag=="quest00" else 301),"Unique member keys")
    if kind==QUEST:
        check(sum(d[0xc4]==1 for d in decoded.values())==(26 if tag=="quest00" else 32),"Steppe quest coverage")
    read=monster if kind==EMD else quest
    records=[item for name,d in decoded.items() for item in read(name,d)]
    return decoded,records


def compare(tag,old,edited,manifest,numbers,log,seen,use_rest):
    data,rows=table(old,tag)
    kind=EMD if tag=="em_data" else QUEST
    allow={(r.name,kind) for r in rows if r.area in numbers}
    mods,count=check_arc(old,edited,manifest,allow,set())
    accepted=0
    groups=defaultdict(list)
    for r in rows:
        if r.area in numbers:groups[r.name].append(r)
    for name,records in groups.items():
        raw=data[name]
        buf=bytearray(raw)
        changed=mods.get(name,(None,raw))[1]
        for r in records:
            key=TAGS.index(tag),name,r.off
            rec=log.pop(key)
            target=vec(changed,r.off)
            check((r.area,r.kind,r.species,r.slot)==(rec["area"],rec["kind"],rec["species"],rec["index"]) and
                  math.dist(r.point,rec["previous"])<.002 and math.dist(target,rec["result"])<.002 and
                  rec["changed"]==(target!=r.point),"Monster audit row")
            wall=use_rest and r.kind=="EMD" and r.species==25 and r.area==7 and r.slot in (8,9)
            x,y,z=r.point
            if wall:
                check(target==(x,y+5050,z-5020),"Wall displacement")
                buf[r.off+8:r.off+12]=changed[r.off+8:r.off+12]
            # The only permitted difference outside those two Z words is
            # the second float of a selected original record.
            buf[r.off+4:r.off+8]=changed[r.off+4:r.off+8]
            rec["actual"]=target
            check(seen.setdefault(key,rec)==rec,"Selection-dependent monster placement")
            accepted+=1
        check(buf==changed,"Changes outside monster coordinate whitelist")
    return mods,count,accepted


def area_files(n,ar,stock,edited,sets):
    a=area_id(n)
    raw=dict((k,fetch(stock,n,k)) for k in LAYERS)
    raw[a+"d-info"]=stock[a+"d-info"]
    raw.update(selected(ar[a],{MOD}))
    source=Chamber(n,raw,read_items(ar["m01"])[0])
    current=Chamber(n,edited,sets)
    if n in (4,8) and len(current.roles["g00"])!=len(source.roles["g00"]):
        # Reconstruct pre-cut relief from the original vertex ranges.
        # Output face IDs cannot serve as original IDs after the cuts.
        _,triangles=sbc_geometry(raw["g00"])
        points,_=sbc_geometry(edited["g00"])
        remap=[]
        for left,right in zip(parts(raw["g00"]),parts(edited["g00"])):
            remap.extend(points[right[5]:right[5]+left[6]])
        current.before_cut=[[remap[i] for i in tri] for tri in triangles]
    if n==7:
        local=selected(ar[a],{SBC,SDL})
        origin=vec(local["m01a07d-k00"],1952)
        source.g.add("K00",local["m01a07d-k00-a-g00"],origin)
    return source,current


def check_points(n,records,source,room):
    records=[p for p in records if p["area"]==n]
    check(Counter(r["kind"] for r in records)==EXPECTED[n],"Placement coverage")
    result={}
    high=[]
    unchanged=[]
    accepted=Counter()
    examples=[]
    min_gaps=[]
    review=[]
    for r in records:
        x,y,z=r["previous"]
        px,py,pz=r["actual"]
        k=r["kind"]
        sp=r["species"]
        # Reconstruct source supports from decoded triangles. Do not use
        # face numbers or ground heights produced by the editor.
        choices=[(v,tag,i) for v,tag,(i,j) in source.g.heights(x,z) if tag!="K00" or v<=y+5]
        before,s,j=min(choices,key=lambda q:abs(q[0]-y))
        surfaces=[(v,i,b) for v,tag,(i,b) in room.g.heights(px,pz)]
        if n==7:
            after=min((v for v,i,b in surfaces),key=lambda v:abs(v-(9260 if pz< -4950 else 8000)))
        else:
            if hasattr(room,"before_cut"):
                reference=plane(room.before_cut[j],px,pz)
                check(reference is not None,"Missing original horizontal support")
                after=min((v for v,i,b in surfaces),key=lambda v:abs(v-reference))
            else:
                after,=[v for v,i,b in surfaces if i==j]
            if n==4:after=max([after]+[v for v,i,b in surfaces if room.roles["g00"][i] and 0<v-after<85])
        check(r["source"]==s.upper() and abs(before-r["oldBed"])<.02 and abs(after-r["newBed"])<.02,
              f"Placement floor {n} {r['member']} {r['index']} {before} {after}")
        if "newShell" in r:
            for ref,key,pos in ((source,"oldShell",(x,y,z)),(room,"newShell",(px,py,pz))):
                hits=[v for v,t,i in ref.layers.heights(pos[0],pos[2]) if t=="g00-shell"]
                expected=min(hits,key=lambda v:abs(v-pos[1]),default=None)
                check((expected is None and r[key] is None) or
                      (expected is not None and r[key] is not None and abs(expected-r[key])<.02),
                      f"Alternate floor report {key} {n} {r['member']} / {r['index']}")
            check(r["reviewShell"]==(r["newShell"] is None or r["newShell"]>py+100),"Range marker")
            if r["reviewShell"]:review.append((r["member"],r["index"]))
        if r["changed"]:accepted[k]+=1
        offset=y-before
        if k=="EMD" and n==7 and sp==25 and r["index"] in (8,9):
            check(py-y==5050 and pz-z==-5020,"Rest target moved twice")
        elif k=="EMD" and n==7 and y==7588:
            high.append((py,after,offset))
        elif k=="EMD" and n==4 and y in (543,1045):
            check(py==y and py>after,"Flight band obstructed")
        elif abs(after-before)<=.01:
            check(abs(py-y)<.002,"Unnecessary change to a fixed bed")
        else:
            clearance=offset if sp==81 and k=="Small" else max(0,offset)
            check(abs(py-after-clearance)<.012,f"Actor height {r} {before} {after}")
        if py<after-.01 and not (sp==81 and k=="Small"):
            check(not r["changed"] and abs(before-after)<.01,"Introduced a submerged point")
            unchanged.append((k,sp,r["index"],round(py-after,2)))
        if k in ("Boss","Invader"):
            check(abs(py-after)<10 and not room.blocked(px,py,pz,300),"Large monster vertical or wall probe")
            gap,top=room.visual(px,py,pz)
            check(gap<10 and top<10,"Visual/physical mismatch at large quest root")
            min_gaps.append(gap)
            examples.append(dict(quest=r["member"],role=k,species=sp,x=px,oldY=y,z=pz,y=py,bed=after))
        if n==7 and k=="EMD" and sp in (11,12,28,29,80,97,121):
            check(not room.blocked(px,py,pz,240),"New ledge near a Tigrex or Magala target")
        if n==8 and k=="EMD" and (sp in (56,57) and r["index"]==0 or sp==15 and r["index"]==3):
            roof=min(v for v,*_ in room.w.heights(px,pz,True) if v>py)
            check(roof-py>450,"Low shell over the western run")
        result.setdefault(k,[]).append((y-after,py-after))
    if n==7:
        check(len(high)==8 and len(set(h[0] for h in high))==1 and
              abs(min(y-a for y,a,_ in high)-min(t for _,_,t in high))<.01,"Common air altitude")
    if "newShell" in records[0]:
        check(sorted(review)==([("em015",2),("em020",7),("em056",0),("em057",0),("em090",7),("em094",1)]
                              if n==4 else []),"Unexpected alternate floor warnings")
    return dict(reviewAlternateFloor=sorted(review),candidates=len(records),counts=EXPECTED[n],adjusted=dict(accepted),changed=sum(accepted.values()),
                largestVisualDelta=max(min_gaps,default=None),retainedStockOffsets=unchanged,
                belowByOver100Before={k:sum(a< -100 for a,b in r) for k,r in result.items()},
                belowByOver100After={k:sum(b< -100 for a,b in r) for k,r in result.items()},
                questLarge=examples)


def single(path,reg="JPN"):
    ar=read_archives(reg)
    ar.update(original(reg))
    stock=members({name:value for name,value in ar.items() if name not in TAGS})
    folder=path.parent/path.stem
    info=json.loads((folder/"manifest.json").read_bytes())
    log=json.loads((folder/"placements.json").read_bytes())
    rows={(p["archive"],p["member"],p["offset"]):p for p in log["records"]}
    seen={}
    with ZipFile(path) as z:
        files={Path(p).stem:z.read(p) for p in z.namelist()}
    for tag in TAGS:
        rec,=[e for e in info["files"] if e["path"].endswith("/"+tag+".arc")]
        compare(tag,ar[tag],files[tag],rec,STEPS,rows,seen,True)
    check(not rows and len(seen)==1559,"Total records")
    data=members({name:value for name,value in files.items() if name not in TAGS})
    for n in STEPS:
        room=dict(data)
        room.update(selected(files[area_id(n)],{MOD}))
        room.update({k:fetch(data,n,k) for k in LAYERS})
        rooms=area_files(n,ar,stock,room,read_items(files["m01"])[0])
        content=check_points(n,seen.values(),*rooms)
        del content["questLarge"]
        print(n,content,flush=True)


if __name__=="__main__":
    import sys
    single(Path(sys.argv[1]),*sys.argv[2:])
