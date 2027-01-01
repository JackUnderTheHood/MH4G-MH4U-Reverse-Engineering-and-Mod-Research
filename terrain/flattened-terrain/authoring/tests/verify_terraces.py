"""Independent read-back of the 0.7 Steppe plans, packages and route samples."""
import argparse
import json
import math
import struct
import zipfile
from collections import defaultdict
from pathlib import Path

from field_gates import endpoint
from field_routes import sample, plane
from level_items import IPS, SDL, byte_check, read_items, selected, nearest, surface
from steppe_data import signature, AREAS, area_id, fetch, members, parts, read_archives, sbc_geometry, sbc_offsets, unpack
from terrace_streams import sbc
from terrace_walk import Chamber, APPROACH, HUBS
from verify_fields import MOD, SBC, LAYERS, TITLES, check_arc, model_check, read
from verify_overlap import model_faces
import site_clearance
import placement_audit as actors
from verify_patch import check, h, layout, romfs, seams, sha, u, vec

SIS=0x065375d5
EMD=0x0a0e48d4
BITS={4:1,6:4,7:2,8:8}
CHANGES={4:13,6:13,7:14,8:13}
GATES={4:{2,7,8,9},6:{5,8,10},7:{4,5,8},8:{3,4,6,7}}
PROTECTED={(4,2),(6,10),(8,7)}
PANEL={4:{2:528,7:536,9:530,8:522},6:{5:400,8:398,10:260},
       7:{4:768,5:772,8:770},8:{3:18,4:22,6:16,7:26}}
SHAPES=[(4,6,7,8),(4,6,7,8),(4,7),(6,8),(4,),(6,),(7,),(8,)]
MODELS={4:["m01a04d","k00m00","k01m00"],6:["m01a06d"],
        7:["m01a07d","m01a07d-light","m01a07d-nolight"],8:["m01a08d"]}


def exits(n,stock,raw,room,report,raised=False):
    protected=PROTECTED-{(4,2)} if raised and n==4 else PROTECTED
    original=stock[area_id(n)+"d-info"]
    data=raw[area_id(n)+"d-info"]
    base=surface(fetch(stock,n,"g00"))
    edited=surface(raw["g00"])
    check(set(k for k,t,p in room.gates)==GATES[n]==set(k for k,t,p in room.exits),"SIS peers")
    moved=GATES[n]-{dest for i,dest in protected if i==n}
    # Area 08 retains the actual upper surface. Its arrival rounds to the
    # same value as the stock SIS. The full precision samples may differ.
    if n==8:moved.add(7)
    expected=bytearray(original)
    p=vec(original,8);q=vec(data,8)
    old=nearest(base,p)[2];after=nearest(edited,(q[0],-200 if n==4 else q[1],q[2]))[2]
    check(abs(q[1]-p[1]-after+old)<.02,"SIS header relief")
    expected[12:16]=data[12:16]
    at=24
    for section,stride in enumerate([28,28,20,24]):
        size=u(data,at);at+=4
        for _ in range(size):
            if section in (1,2) and data[at+17] in moved:
                expected[at+8:at+12]=data[at+8:at+12]
            at+=stride
    check(data==expected and at==len(data),"Changes outside approved SIS Y words")
    w=raw["w00"]
    fa,va,grid=sbc_offsets(w)
    pairs=defaultdict(list)
    points,faces=sbc_geometry(w)
    for i,t in enumerate(faces):
        kind=w[grid-32*(h(w,18)-h(w,fa+32*i+18))]
        if kind in ({0x51,0x7b} if n==6 else {0x51}):
            ends=tuple(sorted(set(points[k][::2] for k in t)))
            if len(ends)==2:pairs[ends].append(i)
    out=[]
    for (peer,tag,p),(_,_,before),record in zip(room.gates,seams.read_info(original)[1],report["landings"]):
        x,y,z=p
        pre=nearest(base,before)[2];post=nearest(edited,p)[2]
        check(abs(record["oldY"]-pre)<.02 and abs(record["newY"]-post)<.02 and
              (abs(post-pre) if (n,peer) in protected else abs(post-y))<.02,"Arrival not supported")
        orig=next(point for k,t,point in seams.read_info(original)[0] if k==peer)
        a,ey,b=next(point for k,t,point in room.exits if k==peer)
        check(abs(ey-orig[1]-post+pre)<.02,"Exit and landing do not move together")
        length=math.hypot(a-x,b-z)
        dx,dz=(a-x)/length,(b-z)/length
        limit,ids=endpoint(x,z,dx,dz,length,pairs)
        check(PANEL[n][peer] in ids,"Different first boundary panel")
        observations=[]
        for delta in range(0,int(limit)-80,10):
            i,k=x+dx*delta,z+dz*delta
            height=min(room.levels(i,k),key=lambda q:abs(q-y),default=None)
            check(height is not None and not room.blocked(i,height,k),"Blocked exit approach")
            gap,top=room.visual(i,height,k)
            check(gap<=45 and top<=85,"Visible surface on exit approach")
            if delta:check(abs(height-y)<10,"Abrupt change at portal")
            observations.append((i,height,k));y=height
        check(observations,"Empty arrival test")
        out.append(dict(peer=peer,original=before,edited=p,oldGround=pre,newGround=post,
                        firstPanel=ids[0],distance=round(limit,2),samples=len(observations)))
    check(len(out)==len(GATES[n]),"Missing arrival sample")
    return out


def slope_profile(n,room,old,raw):
    if n!=6:return {}
    output={}
    for peer,_,p in room.gates:
        if peer==10:continue
        route=[p[::2]]+APPROACH[n][peer]+[HUBS[n]]
        stock=next(q for j,_,q in seams.read_info(old["m01a06d-info"])[1] if j==peer)
        curves=[]
        for sheet,initial in [(surface(fetch(old,n,"g00")),stock),(surface(raw["g00"]),p)]:
            h0=initial[1];length=0;steps=[]
            for x,z in sample(route,20):
                _,j,h0=nearest(sheet,(x,h0,z))
                check(j>=0,"Pool approach missing")
                if steps:length+=math.dist(steps[-1][::2],(x,z))
                steps.append((x,h0,z))
                if h0<32:break
            curves.append(dict(start=steps[0][1],end=h0,distance=length,
                grade=round(math.degrees(math.atan2(steps[0][1]-h0,length)),2)))
        check(abs(curves[0]["distance"]-curves[1]["distance"])<1 and curves[1]["grade"]<curves[0]["grade"]*.55,
              "Pool trail did not improve")
        output[str(peer)]=curves
    return output


def primary(n,room,modern=False,refit=False):
    # Probe the discontinuities on the two body-facing sides rather
    # than confusing intermediate overlapping ramps with step surfaces.
    probes={
        4:[(-869,-569), (2898,-1935)],
        7:[(-1479,-2317),(866,3333),(0,-4800)] if modern else [(-1479,-1619),(858,3333),(0,-4800)],
        8:[(-2586,354),(-83,1402),(-995,-1591)]}
    if refit:
        probes[4]=[(-1056,-558),(2909,-1992)]
        probes[8]=[(-64,208),(-995,-1591)]
    result=[]
    if n not in probes:return result
    wall=room.w
    for x,z in probes[n]:
        chosen=None
        for tag,(index,slot),tri in wall.nearby(x,z):
            if tag!="w00":continue
            endpoints=sorted(set(q[::2] for q in tri))
            if len(endpoints)!=2:continue
            (a,b),(c,d)=endpoints
            dx,dz=c-a,d-b
            length=math.hypot(dx,dz)
            mid=((a+c)/2,(b+d)/2)
            if math.dist(mid,(x,z))> (350 if x==0 else 3):continue
            sides=[]
            for s in (-18,18):
                ux,uz=mid[0]+s*dz/length,mid[1]-s*dx/length
                ys=[val for val,_,(j,k) in room.g.heights(ux,uz) if k in
                    ({1,2,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,27,28,29,30,31,32,33,34,35,36}
                    if n==4 else {5,7,10,11} if n==7 else set(range(20))-{5})]
                if not ys:break
                sides.append(max(ys))
            if len(sides)!=2:continue
            low,high=sorted(sides)
            if abs(max(q[1] for q in tri)-high)>90:continue
            if chosen is None or high-low>chosen["rise"]:
                chosen=dict(center=mid,wall=index,lower=low,upper=high,rise=round(high-low,2))
        check(chosen and ((1000<chosen["rise"]<1600) if ((x,z)==probes[n][-1] and n in (7,8)) else (90<chosen["rise"]<220)),
              f"Missing low step or climb {n} {x} {z} {chosen}")
        result.append(chosen)
    if n==7:check(result[-1]["rise"]==1260,"North shelf height")
    if n==8:check(not room.blocked(-818,1050,354),"Residual wall at retired junction")
    return result



def items(n,stock,local,raw,positions,room,report):
    base=surface(fetch(stock,n,"g00"))
    changed=surface(raw["g00"])
    out=[]
    if n==7:
        anchor=local["m01a07d-k00"]
        offs=vec(anchor,1952)
        check(offs==(-26,4046,-610) and unpack(anchor,2296,"f")[0]==unpack(anchor,2404,"f")[0]==-1000,"Platform pose")
        platform=surface(local["m01a07d-k00-a-g00"])
    for record in report["sites"]:
        label=record["label"]
        p,q,(radius,height)=positions[n,label]
        x,y,z=p
        err,i,before=nearest(base,p)
        source="Ground"
        if err>205:
            if n==7 and label in ("F1","G2.2"):
                dy=offs[1]-(1000 if label=="F1" else 0)
                err,i,before=nearest(platform,(x-offs[0],y-dy,z-offs[2]))
                before+=dy
                source="K00 lowered hypothesis" if label=="F1" else "K00 preview"
            elif n==7 and label=="G2.1":
                err,i,before=nearest(model_faces(fetch(stock,n)),p)
                source="East model lip"
            check(err<45,"Missing starting support")
        if n==7 or n==4 and label=="G2.3":
            _,j,after=nearest(changed,q)
            check(j>=0,"New item support")
            if n==4:check(-1060<before<-1040 and -180<after<-165,"Bridge item")
        else:
            after=plane(changed[i],x,z)
        check(after is not None and source==record["source"] and abs(record["oldSupport"]-before)<.01 and
              abs(record["newSupport"]-after)<.01 and abs((q[1]-p[1])-(after-before))<.01,"Candidate height")
        check(q[1]-.5*height<=after<q[1]+.5*height,"Item vertical range")
        out.append(dict(label=label,source=source,original=p,edited=q,radius=radius,height=height,
                        originalSupport=before,newSupport=after))
    check(len(out)==len(room.sites) and report["adjusted"]==CHANGES[n],"Record coverage")
    return out


def seltas(original,edited,local,raw,modern=False):
    check(sha(original)=="858185f204c4be39d88cf5acc89fcedb31e0c1946cc1e56b3189f84265b91a6a","Normal Seltas identity")
    base=u(original,0x48)
    check(original[base]==1,"Map identifier")
    a=u(original,base+4)
    entries=[a+16*i for i in range(6)]
    rec,=[v for v in entries if original[v]==7]
    pos=u(original,rec+4)
    check(pos==0x12fc and original[rec+1]==13,"Area target entries")
    expected=bytearray(original)
    location=vec(local["m01a07d-k00"],1952)
    wall=surface(local["m01a07d-k00-a-w00"])
    out=[]
    for i,old_index in [(8,83),(9,96)]:
        off=pos+i*12
        p=vec(original,off)
        x,y,z=p
        new=(x,y+5050,z-5020)
        struct.pack_into("<3f",expected,off,*new)
        check(vec(edited,off)==new,"Wall target read-back")
        (x0,z0),(x1,z1)=sorted(set((a+location[0],c+location[2]) for a,b,c in wall[old_index]))
        delta=((x1-x0)*(z-z0)-(z1-z0)*(x-x0))/math.hypot(x1-x0,z1-z0)
        check(0<delta<20 and 8000<new[1]<9260,"Wall offset")
        hits={}
        for key in ("w00","w00-shell"):
            target=raw[key]
            fl,_,ga=sbc_offsets(target)
            found=[]
            for j,tri in enumerate(surface(target)):
                if target[ga-32*(h(target,18)-h(target,fl+32*j+18))]!=1:continue
                edge=sorted(set(w[::2] for w in tri))
                if len(edge)==2 and math.dist(edge[0],(x0,z0-5020))<.01 and math.dist(edge[1],(x1,z1-5020))<.01:
                    found.append(j)
            check(len(found)==2,"Missing corresponding wall pair")
            hits[key]=found
        out.append(dict(index=i,stock=p,edited=new,sourceFace=old_index,editedWallFaces=hits,offsetXZ=delta))
    if not modern:check(expected==edited,"Unexpected additional EMD bytes")
    return out


def inspect(n,rec,stock,arc,raw,sets,positions,modern=False,refit=False):
    local=selected(arc[area_id(n)],{SDL,SBC})
    r=Chamber(n,raw,sets)
    routes=r.routes()
    check(len(routes)==len(GATES[n]) and all(row["blocks"]==row["visual"]==0 for row in routes.values()),
          f"Approach test {n}")
    witnesses={}
    for original in ([True,False] if n==4 else [True]):
        subject=r if original else Chamber(n,raw,sets,local=False)
        result=subject.sites_in_reach()
        check(all(pt["inside"] for pt in result.values()),f"Gathering witness {n} {original}")
        check(set(subject.seeds)==GATES[n],"Arrival sample missing")
        if n==7:check(subject.seeds[4]==subject.seeds[8]!=subject.seeds[5],"North shelf components")
        elif n==8:check(subject.seeds[3]==subject.seeds[4]==subject.seeds[6]!=subject.seeds[7],"Ridge components")
        else:check(len(set(subject.seeds.values()))==1,"Connected low ground")
        witnesses["staticPlacement" if original else "withoutBridge"]=dict(components=subject.seeds,sites=result)
    sites=items(n,stock,local,raw,positions,r,rec["gathering"])
    record=dict(approaches=routes,exits=exits(n,stock,raw,r,rec),stands=witnesses,features=primary(n,r,modern,refit),
                pool=slope_profile(n,r,stock,raw),items=sites)
    if n==7:
        item=next(x.copy() for x in sites if x["label"]=="G2.2")
        item["properties"]=[item["radius"],item["height"]]
        prior=site_clearance.Geometry(52)
        for k in ("w00","w00-shell"):prior.add(k,fetch(stock,n,k))
        record["recess"]=site_clearance.inspect(r,prior,item,witnesses["staticPlacement"]["sites"]["G2.2"]["stand"])
        check(record["recess"]["componentSamples"]>=729,"Lost access to 07 G2.2")
    return record


def verify(root,editor):
    index=read(root/"packs.json")
    modern=index["version"] in ("0.7.1.0","0.7.2.0","0.7.3.0","0.7.4.0")
    revision=index["version"][:-2]
    refit=revision=="0.7.4"
    apron=revision=="0.7.3" or refit
    refined=revision=="0.7.2" or apron
    check((index["version"]=="0.7.0.0" or modern) and not index["draft"] and
          index["editorSha256"]==sha(editor.read_bytes()),"Pinned release")
    packs={i["pack"]:i["sha256"] for i in index["packs"]}
    check(len(packs)==len(index["packs"])==16,"Pack index")
    inputs={reg:read_archives(reg) for reg in TITLES}
    source={reg:members(value) for reg,value in inputs.items()}
    original=source["JPN"]
    stock=read_items(inputs["JPN"]["m01"])
    anchor={area_id(n):signature(original,n) for n in AREAS}
    for reg,files in inputs.items():
        check(read_items(files["m01"])==stock and
              anchor=={area_id(n):signature(source[reg],n) for n in AREAS},"Original geometry and gathering")
        game=romfs.Game(romfs.DEFAULT,reg.lower())
        check("data/em_data.arc" not in game.update.entries,"Enemy data override")
        files["em_data"]=game.base.get("data/em_data.arc")
        check(sha(files["em_data"])=="1db9c6ec8ac38a1783059e2d429d0ccf09d93104af821066335f7290ec50d66e",
              "Unrecognized enemy data")
        if modern:files.update(actors.original(reg))
    placements={reg:{} for reg in TITLES}
    results={}
    stages={}
    audit=dict(evidence="Offline ZIP read-back. Route witnesses use sampled positions, a radius of 74 and height of 220. "
                        "They do not simulate actor state, climbing, moving props, quest selection or visible output.",
               editorSha256=index["editorSha256"],packsSha256=sha((root/"packs.json").read_bytes()),
               stages=stages,streams=results,packages=[],stockItemLists=stock[1])
    seen,contents,positions,details,shared,images={},{},{},{},{},{}
    for variant,numbers in enumerate(SHAPES):
        use=7 in numbers and variant!=1
        sync=modern and variant!=1
        ids=[area_id(n) for n in numbers]
        name="Fields-"+"-".join(k[-2:] for k in ids)+"-Terraces"+("-Actors" if sync else "")+("-Seltas" if use else "")
        mask=sum(BITS[n] for n in numbers)+16*use+32*sync
        allow={(key+"d-a-"+layer,SBC) for key in ids for layer in LAYERS}
        allow.update((key+"d-info",SIS) for key in ids)
        allow.add(("m01d",IPS))
        if 6 in numbers:allow.add(("m01d_tuto",IPS))
        grow={"m01a07d-a-"+layer for layer in LAYERS}|{"m01a07d"} if 7 in numbers else set()
        if refined and 6 in numbers:grow.add("m01a06d-a-g00-shell")
        if apron and 8 in numbers:grow.add("m01a08d")
        reworked={}
        if refit:
            for n in numbers:
                if n==6:continue
                tag=area_id(n)+"d"
                if n==7:tag+="-nolight"
                else:grow.update(tag+"-a-"+layer for layer in LAYERS)
                grow.add(tag)
                reworked[tag]=n
        for platform in ("Azahar","Luma3DS"):
            stem=name+"-"+platform
            path=root/(stem+"-all")
            check(packs.pop(path.name,None)==sha((path/"fields.json").read_bytes()),"Batch manifest")
            batch=read(path/"fields.json")
            project=(path/"Steppe.mhfield").read_bytes()
            plan=json.loads(project)
            payload=str(mask)+"\n"+json.dumps(plan["Areas"],separators=(",",":"))
            check(plan["LevelMask"]==batch["levelMask"]==mask and plan["Format"]=="MH4T/field/1" and
                  plan["Revision"]==batch["revision"]==revision and batch["stage"]=="m01" and batch["target"]==platform
                  and plan["Checksum"]==sha(("MH4T/field/1\n"+revision+"\n"+payload).encode()) and
                  batch["projectSha256"]==sha(project),"Plan checksum")
            chosen=sorted([p for p in plan["Areas"] if p["Include"]],key=lambda v:v["Area"])
            check(len(plan["Areas"])==7 and [p["Area"] for p in chosen]==ids and chosen==batch["selection"] and
                  all(p["Geometry"]==anchor[p["Area"]] and p["Strength"]==100 and
                      not p["Marks"] and p["Route"]==(p["Area"]=="m01a07") for p in chosen),"Recipe selection")
            check([row["region"] for row in batch["regions"]]==list(TITLES) and len(list(path.glob("*.zip")))==3,
                  "Missing title")
            print("Checking",path.name,flush=True)
            for row in batch["regions"]:
                region=row["region"]
                title,version,code=TITLES[region]
                base=region+"-"+stem
                folder=path/base
                document=(folder/"manifest.json").read_bytes()
                info=json.loads(document)
                target=path/(base+".zip")
                check(row["archive"]==target.name and row["manifest"]==base+"/manifest.json" and
                      row["title"]==title and row["version"]==version and sha(target.read_bytes())==row["sha256"]
                      and sha(document)==row["manifestSha256"],"Package hash")
                check(info["stage"]=="m01" and info["target"]==platform and info["titleId"]==title
                      and info["update"]==version and info["updateCodeSha256"]==code and
                      info["normalSeltasTargets"]==([8,9] if use else []),"Regional metadata")
                check([rec["area"] for rec in info["areas"]]==ids,"Areas")
                prefix=("load/mods/" if platform=="Azahar" else "luma/titles/")+title+"/romfs/"
                names=["m01"]+ids+(["em_data","quest00","quest01"] if sync else ["em_data"] if use else [])
                audit_path=folder/"placements.json"
                check(audit_path.exists()==sync and info.get("monsterHeights")==("placements.json" if sync else None),"Placement log")
                if sync:
                    pl=read(audit_path)
                    log={(p["archive"],p["member"],p["offset"]):p for p in pl["records"]}
                    if apron:
                        check(all(p["reviewPrimary"]==(p["newBed"]>p["result"][1]+100) for p in log.values()),"Primary floor warnings")
                    if refined:
                        check(all({"oldShell","newShell","reviewShell"}<=p.keys() for p in log.values()),"Missing alternate floor report")
                    check(len(log)==len(pl["records"])==pl["selected"]==sum(sum(actors.EXPECTED[n].values()) for n in numbers) and
                          pl["adjusted"]==sum(p["changed"] for p in log.values()),"Placement coverage")
                paths=[prefix+("data/" if region=="JPN" or k=="em_data" else "loc/data/")+k+".arc" for k in names]
                check([rec["path"] for rec in info["files"]]==paths,"File layout")
                if sync:check(pl["archives"]==[s[len(prefix):] for s in paths[-2:]+[paths[-3]]],"Placement sources")
                untouched=0
                raw={}
                with zipfile.ZipFile(target) as z:
                    check(z.namelist()==paths,"ZIP file set")
                    for tag,rec in zip(names,info["files"]):
                        data=z.read(rec["path"])
                        old=inputs[region][tag]
                        check((folder/rec["path"]).read_bytes()==data and rec["sourceSha256"]==sha(old) and
                              rec["patchSha256"]==sha(data),"Expanded file identity")
                        if sync and tag in actors.TAGS:
                            mods,count,accepted=actors.compare(tag,old,data,rec,numbers,log,placements[region],use)
                            check(accepted>0 and images.setdefault((region,tuple(numbers),tag),sha(data))==sha(data),"Placement package drift")
                            untouched+=count
                            if tag=="em_data":raw.update(mods)
                            continue
                        permitted=allow if tag=="m01" else {("em025",EMD)} if tag=="em_data" else {
                            (model,MOD) for model in MODELS[int(tag[-2:])]}
                        mods,count=check_arc(old,data,rec,permitted,grow)
                        check(len(mods)==len(permitted),"Missing change")
                        raw.update(mods)
                        untouched+=count
                        for key,(_,updated) in mods.items():
                            if key in ("m01d","m01d_tuto"):continue
                            digest=sha(updated)
                            check(contents.setdefault((region,key),digest)==digest,"Selection-dependent asset")
                        key=(region,tuple(numbers) if tag=="m01" else tag)
                        check(images.setdefault(key,sha(data))==sha(data),"Variant drift")
                        if tag!="m01":continue
                        check(sha(data)==row["mainSha256"],"Common file")
                        shared[region]=sha(data)
                        coords=byte_check(stock,data,info["areas"])
                        for site,pair in coords.items():check(positions.setdefault(site,pair)==pair,"Item drift")
                        sets=read_items(data)[0]
                if sync:check(not log,"Extra placements")
                for n,rec in zip(numbers,info["areas"]):
                    tag=area_id(n)
                    check(anchor[tag]==rec["geometrySha256"] and rec["strength"]==100 and rec["marks"]==0 and
                          rec["residual"]<.001 and details.setdefault(tag,rec)==rec,"Metadata drift")
                    if variant or platform!="Azahar":continue
                    data={k:v[1] for k,v in raw.items()}
                    geom=signature(data,n)
                    streams={s:sha(data[s][u(data[s],56):]) for s in MODELS[n]}
                    check(seen.setdefault(n,(geom,streams))==(geom,streams),"Regional output geometry drift")
                    data.update({layer:data[tag+"d-a-"+layer] for layer in LAYERS})
                    checks={layer:sbc(fetch(source[region],n,layer),data[layer],n,layer,refined,refit) for layer in LAYERS}
                    if n==6 and refined:
                        from terrace_streams import pool_heights
                        pool_heights(source[region],data)
                    for k in MODELS[n]:
                        checks[k]=model_check(*raw[k],k=="m01a07d",level=True,shelf=k=="m01a07d",stone=n==4,apron=apron and n==8,
                                               refit=reworked.get(k,0))[0]
                    results.setdefault(region,{})[tag]=checks
                    if n==7:
                        wall=seltas(*raw["em025"],selected(inputs[region][tag],{SDL,SBC}),data,modern)
                        check(audit.setdefault("wallTargets",wall)==wall,"EMD correspondence")
                    if sync:
                        pair=actors.area_files(n,inputs[region],source[region],data,sets)
                        check_set=actors.check_points(n,placements[region].values(),*pair)
                        check(audit.setdefault("actors",{}).setdefault(tag,check_set)==check_set,"Cross-region actor drift")
                    if region=="JPN":
                        result=inspect(n,rec,original,inputs[region],data,sets,coords,modern,refit)
                        stages[tag]=dict(result,geometry=geom,vertexIndexStreams=streams)
                        print(tag,"PASS",flush=True)
                audit["packages"].append(dict(name=target.name,sha256=row["sha256"],shared=row["mainSha256"],
                    arcCount=len(names),stockUnchangedMembers=untouched))
            check(shared["JPN"]!=shared["USA"]==shared["EUR"],"Regional repacking")
    if modern:
        def profile(rows):
            return sorted((r["member"],r["kind"],r["species"],r["index"],r["area"],tuple(r["previous"]),r["actual"]) for r in rows.values())
        reference=profile(placements["JPN"])
        check(len(reference)==1559 and all(profile(v)==reference for v in placements.values()),"Placement profiles")
        audit["placementRows"]=len(reference)
        audit["placementEdits"]=sum(p["changed"] for p in placements["JPN"].values())
    audit["candidates"]=len(positions)
    audit["moved"]=sum(p!=q for p,q,bounds in positions.values())
    check(audit["candidates"]==59 and audit["moved"]==53 and len(audit["packages"])==48 and not packs,"Coverage")
    return audit


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("report",type=Path)
    ap.add_argument("--editor",type=Path,default=Path("dist/0.7.4/TerrainEditor.exe"))
    args=ap.parse_args()
    report=verify(args.root,args.editor)
    args.report.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS",len(report["packages"]),"regional ZIP files")
