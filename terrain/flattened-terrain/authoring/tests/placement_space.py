"""Measure visible and physical surfaces around large Steppe placements.

The 320-unit disk and wall probe are comparison gauges. No monster-specific
body dimensions, AI, animation, camera or runtime resources are assumed.
"""
from collections import Counter, defaultdict
from math import cos, sin, pi, dist
from pathlib import Path
import argparse
import csv
import json

from native_floor import Ground, REFERENCE, STEPS, archive, select, placements, verify_difference, refit_difference
from native_returns import names
from placement_audit import area_files, selected, MOD, read_items
from steppe_data import fetch, members, read_archives, sbc_geometry, model_indices
from verify_fields import LAYERS, check, sha, mod_vertices
from verify_overlap import common, area, plane


def local(files,n):
    tag=f"m01a{n:02d}"
    raw=selected(files[tag],{MOD})
    if n==4:
        from level_items import SDL
        scripts=selected(files[tag],{SDL})
        for k in ("m01a04d-k00","m01a04d-k01"):
            raw[k]=scripts[k]
    stage=members({"m01":files["m01"]})
    raw[tag+"d-info"]=stage[tag+"d-info"]
    raw.update({key:fetch(stage,n,key) for key in LAYERS})
    return raw


def apron(model,ground,split):
    # Compare over the actual projected intersections of the soil and
    # primary triangles. The extrema of the two linear interpolants occur
    # at corners of the intersections, including edges between vertices.
    points=[p for p,_ in mod_vertices(model)]
    faces=list(model_indices(model))
    xyz,indices=sbc_geometry(ground)
    if split:
        check(points[6387]==xyz[262],"Missing center fit")
        x=points[6386]
        check(abs(dist(xyz[262],x)+dist(xyz[258],x)-dist(xyz[262],xyz[258]))<.001,"Missing edge fit")
        group=[f for f in faces if 6386 in f or 6387 in f]
    else:group=[faces[4497],faces[4501]]
    gaps=[]
    overlaps=0
    total=0
    for ids in group:
        t=[points[i] for i in ids]
        paint=plane(t)
        total+=area([p[::2] for p in t])
        for ks in indices:
            s=[xyz[i] for i in ks]
            poly=common(t,s)
            if not poly or area(poly)<.001:continue
            floor=plane(s)
            gaps.extend(paint(*p)-floor(*p) for p in poly)
            overlaps+=1
    return dict(triangles=len(group),projectedArea=total,pieces=overlaps,vertices=len(gaps),
                lowest=min(gaps),highest=max(gaps))


def disk(g,s,room,point):
    x,y,z=point
    ok,ref=g.probe((x,y+100,z))
    shell,sref=s.probe(point)
    check(ok and shell,"Large marker has no support")
    stats=Counter()
    gaps=[]
    delta=[]
    for radius in (0,80,160,240,320):
        for i in range(1 if radius==0 else 24):
            a,b=x+cos(i*pi/12)*radius,z+sin(i*pi/12)*radius
            stats["locations"]+=1
            hit,bed=g.probe((a,ref+100,b))
            alt,_=s.probe((a,ref,b))
            if not hit:stats["primaryMiss"]+=1
            if not alt:stats["alternateMiss"]+=1
            if not hit:continue
            if room.blocked(a,bed,b,10):stats["wallAtBed"]+=1
            gap,above=room.visual(a,bed,b)
            if gap>50:stats["visualOver50"]+=1
            if above>50:stats["overhead"]+=1
            delta.append(bed-y)
            gaps.append(gap)
    return dict(point=point,primary=ref,alternate=sref,markerMinusBed=y-ref,
                bedMinusMarker=[min(delta),max(delta)],centerGap=gaps[0],maxGap=max(gaps),**stats)


def sweep(root,folder):
    reg="JPN"
    current=select(root,reg)
    routes=json.loads((folder/"native-placements.json").read_bytes())
    check(sha(current.read_bytes())==routes["regions"][reg]["package"],"Large trial identity")
    arr=routes["destinations"]
    arch=archive(current)
    trial=archive(select(REFERENCE.with_name("Steppe-Fields-v0.7.2"),reg))
    refit=json.loads((root/"packs.json").read_bytes())["version"]=="0.7.4.0"
    if refit:
        parent=archive(select(REFERENCE.with_name("Steppe-Fields-v0.7.3"),reg))
        verify_difference(trial,parent,"m01a08","m01a08d")
        refit_difference(parent,arch)
        prior_targets={(r.area,r.species,r.slot):r for r in placements(trial).values() if r.kind=="EMD"}
    else:
        verify_difference(trial,arch,"m01a08","m01a08d")
    actors=placements(arch)
    stock=read_archives(reg)
    original=members(stock)
    labels=names()
    spots=defaultdict(lambda:defaultdict(list))
    for k,r in actors.items():
        if r.kind in ("Boss","Invader"):spots[r.area][r.point].append(r)
    targets={(r.area,r.species,r.slot):r for r in actors.values() if r.kind=="EMD"}
    for rec in arr:
        n=rec["area"]
        r=targets[(n,rec["species"],rec["index"])]
        check(r.point==tuple(rec["after"]),"Location receipt")
        spots[n][r.point].append(r)
    report_rows=[]
    output={}
    known={}
    pools={}
    g,s=Ground(reg),Ground(reg)
    for n in STEPS:
        raw=local(arch,n)
        stock_room,room=area_files(n,stock,original,raw,read_items(arch["m01"])[0])
        if n==8:
            previous=local(trial,n)
            old=area_files(n,stock,original,previous,read_items(trial["m01"])[0])[1]
            b=apron(previous["m01a08d"],previous["g00"],False)
            a=apron(raw["m01a08d"],raw["g00"],True)
            check(abs(a["projectedArea"]-b["projectedArea"])<.15,"Projected field boundary changed")
            check(b["lowest"]< -67 and a["lowest"]> -14 and a["highest"]<21,"Apron range")
            pools=dict(previous=b,current=a)
        g.load(raw["g00"],n,False)
        s.load(raw["g00-shell"],n)
        results=[]
        for point,rows in sorted(spots[n].items()):
            p=disk(g,s,room,point)
            quest=any(r.kind!="EMD" for r in rows)
            high=all(r.kind=="EMD" and r.species in (20,90) for r in rows)
            if high:
                source=next(q["before"] for q in arr if q["area"]==n and q["species"]==rows[0].species)
                bed=next(G for G in stock_room.g.heights(source[0],source[2]))
                check(p["markerMinusBed"]>900 and abs(source[1]-bed[0]-p["markerMinusBed"])<.1,
                      "Changed high anchor clearance")
            else:
                check(p["maxGap"]<=50 and abs(p["markerMinusBed"])<10
                      and not any(p.get(k,0) for k in ("primaryMiss","alternateMiss","wallAtBed","overhead")),
                      f"Review large position {n} {point} {p}")
            if n==8 and any(r.species in (11,25) and r.kind=="EMD" for r in rows):
                if refit:
                    r=rows[0]
                    g.load(previous["g00"],n,False)
                    s.load(previous["g00-shell"],n)
                    prior=disk(g,s,old,prior_targets[(n,r.species,r.slot)].point)
                    g.load(raw["g00"],n,False)
                    s.load(raw["g00-shell"],n)
                else:
                    prior=disk(g,s,old,point)
                check(prior["centerGap"]>20 and prior["maxGap"]>64 and p["centerGap"]<3,
                      "Incorrect comparison at transfer marker")
                known[rows[0].species]=dict(before=prior,after=p)
            p.update(largeQuest=quest,highAnchor=high,rows=len(rows),species=sorted(set(r.species for r in rows)))
            results.append(p)
            for r in rows:
                report_rows.append((n,r.kind if r.kind!="EMD" else "Area default",r.name,r.slot,
                    r.species,labels[r.species],*(round(t,3) for t in point),round(p["primary"],3),
                    round(p["alternate"],3),round(p["centerGap"],3),round(p["maxGap"],3),
                    "High reference, original clearance" if high else "Ground reference"))
        output[n]=results
        print("Room",n,len(results),"positions",len([p for p in results if p["largeQuest"]]),"quest",flush=True)
    points=[p for group in output.values() for p in group]
    count=sum(1 for p in points if p["largeQuest"])
    check(len(known)==2 and len(report_rows)==160 and len(points)==31 and count==13 and
          sum(p["highAnchor"] for p in points)==2,"Large probe coverage")
    result=dict(scope="JPN only. Two native height calls in isolated ARM plus static host geometry. "
                "Each marker and 24 points at each radius of 80, 160, 240 and 320. Two tall reference positions "
                "are separate. Misses there describe surfaces below the marker and are not movement tests.",
                questRows=65,zoneRows=len(arr),uniqueMarkers=len(points),questMarkers=count,
                questSamples=sum(p["locations"] for p in points if p["largeQuest"]),
                groundSamples=sum(p["locations"] for p in points if not p["highAnchor"]),
                apron=pools,comparison=known,rooms=output)
    (folder/"space.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    with (folder/"large.csv").open("w",newline="",encoding="utf8") as fp:
        writer=csv.writer(fp,lineterminator="\n")
        writer.writerow(("area","positionType","member","index","speciesID","species","x","y","z","primaryY",
                         "alternateY","centerVisualGap","maxVisualGapAroundBed","scope"))
        writer.writerows(sorted(report_rows))
    print("PASS",result["questSamples"],"quest and",result["groundSamples"],"total ground samples")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("reports",type=Path)
    args=ap.parse_args()
    sweep(args.root,args.reports)
