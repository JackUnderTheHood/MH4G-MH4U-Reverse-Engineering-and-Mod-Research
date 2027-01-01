"""Read the 0.7.4 through 0.8.1 combined ZIPs. Do not load an emulator or modify any profile."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from struct import unpack_from

from field_routes import Geometry
from native_floor import Ground, archive, select, REFERENCE
from placement_space import local
from steppe_data import sbc_geometry, sbc_offsets
from steppe_mesh import normal, unit
from verify_fields import check, h, u, sha
from verify_overlap import common, area, model_faces
from verify_patch import vec


def wall(data):
    pos,tri=sbc_geometry(data)
    f,_,g=sbc_offsets(data)
    for i,row in enumerate(tri):
        slot=h(data,f+32*i+18)
        yield i,data[g-32*(h(data,18)-slot)],tuple(pos[j] for j in row)


def ends(t):
    return tuple(sorted({v[::2] for v in t}))


def caps(raw,n,key="w00"):
    out={}
    low,high={4:(-225,0),7:(7990,8300),8:(1000,1250)}[n]
    for _,kind,t in wall(raw[key]):
        if kind!=247 or not low<min(p[1] for p in t)<high:continue
        a,b=ends(t)
        for p in t:
            xz=p[::2]
            out[xz]=min(out.get(xz,math.inf),p[1])
    return out


def rails(n,old,raw):
    main=caps(raw,n)
    check(main==caps(raw,n,"w00-shell"),"Mismatched wall endpoints")
    # The upper rim of each body strip is also the lower rim of its cap.
    for name in ("w00","w00-shell"):
        body=Counter()
        cap=Counter()
        for _,kind,t in wall(raw[name]):
            if kind not in (4,247) or any(p[::2] not in main for p in t):continue
            y=[p[1]-main[p[::2]] for p in t]
            if kind==4:
                check(max(y)<=.002 and min(y)<-150,"Insufficient lower panel")
                body[ends(t)]+=1
            else:
                check(min(y)>=-.002 and max(y)>195,"Insufficient upper panel")
                cap[ends(t)]+=1
        check(body==cap and len(cap)=={4:6,7:11,8:3}[n] and set(cap.values())=={2},
              "Unmatched ledge panels")
    if n==4:
        check(len(main)==8,"Bank geometry")
        return {"segments":len(cap),"steps":2}
    if n==7:
        prev=caps(old,n)
        summary=[]
        for sign in (-1,1):
            a=sorted((x,z,y) for (x,z),y in prev.items() if z*sign>0)
            b=sorted((x,z,y) for (x,z),y in main.items() if z*sign>0)
            check(len(a)==len(b),"Area 07 contours")
            for i,((x,z,y),(r,s,t)) in enumerate(zip(a,b)):
                check(y==t and abs(2*(r-b[0][0])-(x-a[0][0]))<.002 and
                      abs(2*(s-b[0][1])-(z-a[0][1]))<.002,"Half width curve")
            summary.append(dict(previousX=a[-1][0]-a[0][0],widthX=b[-1][0]-b[0][0],
                                rise=max(e[2] for e in b)-8000))
        return summary
    prev=list(wall(old["w00"]))
    prior=[]
    for j in (52,45,60):
        i,kind,t=prev[j]
        check(i==j and kind==4,"Southern step parent")
        prior.append(math.dist(*ends(t)))
    spans=[math.dist(*seg) for seg in sorted(cap)]
    check(len(main)==4 and len(spans)==3 and all(abs(x-2*y)<.002 for x,y in zip(prior,spans)),
          "Meadow step is not half the old width")
    center=(sum(x for x,z in main)/4,sum(z for x,z in main)/4)
    check(math.hypot(*center)<350 and max(abs(x) for x,z in main)<455,"Step outside centre")
    return dict(previousSpans=prior,currentSpans=spans,width=sum(spans),centre=center,steps=1)


def extension(blob,group,count):
    # Recover actual game strip coordinates independently of the editor.
    rec=u(blob,52)+48*group
    pos=u(blob,56)+u(blob,rec+16)
    last=u(blob,rec+12)+h(blob,rec+2)
    new={vec(blob,pos+blob[rec+10]*i) for i in range(last-count,last)}
    patch=[tri for tri in model_faces(blob) if all(p in new for p in tri)]
    check({p for tri in patch for p in tri}==new,"Orphan patch coordinates")
    return patch


def triangles(blob):
    points,faces=sbc_geometry(blob)
    return [tuple(points[k] for k in face) for face in faces]


def overlap(n,raw,g,s):
    stage=raw[f"m01a{n:02d}d"]
    skin=extension(stage,35,20) if n==4 else extension(stage,13,10)
    face=extension(stage,32,16) if n==4 else extension(stage,12,8)
    check(len(skin)==(22 if n==4 else 11) and len(face)*11==6*len(skin),"Visible surface size")
    check(all(abs(unit(normal(t))[1])<.00001 for t in face),"Visible riser")
    key=lambda t:min(t,t[1:]+t[:1],t[2:]+t[:2])
    edge=set(caps(raw,n))
    check(edge=={p[::2] for t in face for p in t},"Wall and skin disagree")
    projected=sum(area([p[::2] for p in tri]) for tri in skin)
    residual={}
    for name in ("g00","g00-shell","cam"):
        floor=triangles(raw[name])
        counts=Counter(key(t) for t in floor)
        for t in skin:check(counts[key(t)]==1,"Missing or repeated visible support on "+name)
        # Clip every other upward surface, even local platform parts, to
        # the projected cap. Allow only float rounding along the cut edges.
        area_sum=0.
        for t in skin:
            x,_,z=zip(*t)
            for q in floor:
                if key(t)==key(q) or normal(q)[1]<=0:continue
                a,_,b=zip(*q)
                if max(a)<=min(x) or min(a)>=max(x) or max(b)<=min(z) or min(b)>=max(z):continue
                delta=area(common(q,t))
                check(delta<.04,f"Unexpected overlapping floor in {n} {name} {delta}")
                area_sum+=delta
        check(area_sum/projected<.000001,"Competing ground below step")
        residual[name]=area_sum/projected
    # Sample the interior of every generated facet. Starting below the
    # contact should find no residual floor in either regional query.
    total=0
    error=0
    for tri in skin:
        for w in ((1,1,1),(6,1,1),(1,6,1),(1,1,6)):
            x,y,z=[sum(u*v for u,v in zip(w,axis))/sum(w) for axis in zip(*tri)]
            for cpu,d in ((g,0),(s,100)):
                found,bed=cpu.probe((x,y+50-d,z),0,False)
                check(found and abs(bed-y)<.013,f"Support {n} {bed} expected {y}")
                error=max(error,abs(bed-y))
                under,_=cpu.probe((x,y-15-d,z),0,False)
                check(not under,f"Ghost floor {n} {x} {z}")
                total+=1
    return dict(capTriangles=len(skin),sideTriangles=len(face),projectedArea=projected,
                floorOverlapFraction=residual,pairedAboveBelowCalls=total,worstVerticalError=error)


def floor_probes(n,old,raw,g,s):
    samples={4:[(-900,-521),(-1056,-532),(2940,-1935),(2980,-1935),(2970,-2050)],
             7:[(-1479,-2336),(-1479,-2299),(866,3314),(866,3352)],
             8:[(-64,190),(-64,232),(-64,290),(-2586,354),(-83,1402)]}[n]
    h0={4:-160,7:8040,8:1070}[n]
    result={}
    for label,room in (("prior",old),("current",raw)):
        g.load(room["g00"],n,False)
        s.load(room["g00-shell"],n,True)
        out=[]
        for x,z in samples:
            data={}
            for key,cpu,off in (("primary",g,0),("alternate",s,100)):
                row=[]
                for start in (h0,h0+275):
                    hit,y=cpu.probe((x,start-off,z),0,False)
                    row.append(round(y,4) if hit else None)
                data[key]=row
            out.append(dict(x=x,z=z,**data))
        result[label]=out
    for j,r in enumerate(result["current"]):
        a,b=r["primary"]
        c,d=r["alternate"]
        check(abs(d-b)<1,"Floor disagreement")
        if n==4:
            pre=result["prior"][j]["primary"]
            check(pre[0] is not None and pre[1]-pre[0]>100 and a is c is None and
                  b==(-46 if j<2 else -34),"Bank underpass remains")
        if n==7:
            check(b==(8162,8000,8000,8174)[j],"Short ledge rise lost")
        if n==8:
            raised=j in (1,2)
            check((1187<b<1189 if raised else 1020<b<1045) and (a is None)==raised,"Meadow contact")
    return dict(low=h0,high=h0+275,**result)


def cliff(raw,sites):
    # Intersect rays along X with the three new rock runs. Test their
    # front faces. Leave the transition to 08 completely open.
    model=raw["m01a07d-nolight"]
    tri=extension(model,35,657)
    rec=u(model,52)+48*35
    pos=u(model,56)+u(model,rec+16)
    last=u(model,rec+12)+h(model,rec+2)
    check(model[rec+10]==28,"Unexpected rock vertex layout")
    uv={vec(model,pos+28*i):unpack_from("<2f",model,pos+28*i+16)
        for i in range(last-657,last)}
    check(len(uv)==657,"Aliased rock texture coordinates")
    density=[]
    check(len(tri)==1120,"Cliff face count")
    sides=Counter()
    projections=[]
    for t in tri:
        x,y,z=zip(*t)
        nx,ny,nz=unit(normal(t))
        check(abs(ny)<.65,"A cliff panel folded")
        (a,b),(c,d),(e,f)=map(uv.get,t)
        check((c-a)*(f-b)-(e-a)*(d-b)<0,"Rock texture folded or collapsed")
        for v,w in zip(t,t[1:]+t[:1]):
            scale=math.dist(v,w)/math.dist(uv[v],uv[w])
            check(300<scale<2000,"Rock texture stretched")
            density.append(scale)
        for i,v in enumerate(t):
            sides[tuple(sorted((v,t[(i+1)%3])))]+=1
        projections.append((min(y),max(y),min(z),max(z),nx,tuple((a[1],a[0],a[2]) for a in t)))
    check(max(sides.values())==2 and Counter(sides.values())[1]==188,"Open cliff seam")
    def trace(y,z,side):
        from field_routes import plane
        for a,b,c,d,nx,points in projections:
            if not a<=y<=b or not c<=z<=d or nx*side>=0:continue
            x=plane(points,y,z,True)
            if x is not None and side*x>0:yield side*x
    coverage={}
    for name,side,start,end in (("eastNorth",1,-4080,-780),("eastSouth",1,635,6570),("west",-1,225,3330)):
        rays=0
        for z in range(start,end,49):
            for y in range(7990,9860,81):
                hits=list(trace(y,z,side))
                check(hits,f"Cliff gap {name} at {y} {z}")
                rays+=1
        coverage[name]=rays
    for z in (-377,-350,-310,-270,-230):
        for y in (8050,8320,8600):
            check(not list(trace(y,z,1)),"Cliff crosses 08 road")
    clearance={}
    for row in sites:
        label=row["label"]
        if label not in ("F2","F3","G1.1","G1.2","G2.1","G1.3","G3.2"):continue
        x,_,z=row["edited"]
        sign=1 if x>0 else -1
        space=min(min(trace(y,z,sign))-sign*x for y in (8025,8100,8275,8530))
        check(space>85,"Rock over item marker "+label)
        clearance[label]=space
    check(len(clearance)==7,"Wall item set")
    return dict(faces=len(tri),rays=coverage,openRoadRays=15,addedRockBeyondItemX=clearance,
                edgeUnitsPerUV=[min(density),max(density)])


def meadow(room, skip=()):
    geo=Geometry(52)
    geo.add("g",room["g00"])
    geo.add("m",room["m01a08d"],model=True)
    # Test both retired shoulders away from the protected roads. Heights
    # are measured against the small designed XZ slope, not an arbitrary
    # choice of the lowest original triangle.
    stats={}
    for name,x0,x1,z0,z1 in (("west",-2850,-2150,0,650),("south",-1225,820,1080,1770),
                             ("field",-2400,2401,-550,1600)):
        err=[]
        gaps=[]
        for x in range(x0,x1+1,112):
            for z in range(z0,z1+1,95):
                if -490<x<454 and 120<z<876:continue
                hit=list(geo.heights(x,z))
                h=max(v for v,k,i in hit if k=="g" and i[1]!=5 and i[0] not in skip)
                err.append(abs(h-(1030-.0027*x-.0021*z)))
                gaps.append(min(abs(v-h) for v,k,i in hit if k=="m"))
        stats[name]=dict(samples=len(err),maxRelief=max(err),maxVisualGap=max(gaps))
    return stats


def evaluate(root,verified):
    report=json.loads(verified.read_bytes())
    prior=json.loads(Path("reports/v073/verified.json").read_bytes())
    check(sha((root/"packs.json").read_bytes())==report["packsSha256"],"Wrong manifest")
    version=json.loads((root/"packs.json").read_bytes())["version"]
    if version in ("0.7.6.0", "0.7.7.0", "0.7.8.0", "0.8.0.0", "0.8.1.0"):
        import trail_contacts
        return trail_contacts.evaluate(root, verified)
    check(version in ("0.7.4.0","0.7.5.0"),"Unexpected trial")
    digest={}
    common=None
    for region in ("JPN","USA","EUR"):
        if version=="0.7.5.0":
            from verify_vines import package
            path=package(root,region).with_suffix(".zip")
        else:
            path=select(root,region)
        previous=select(REFERENCE.with_name("Steppe-Fields-v0.7.3"),region)
        for archive_path,audit in ((path,report),(previous,prior)):
            stamp,=[row["sha256"] for row in audit["packages"] if row["name"]==archive_path.name]
            check(sha(archive_path.read_bytes())==stamp,"Unexpected ZIP identity")
        a,b=archive(previous),archive(path)
        digest[region]=dict(previous=sha(previous.read_bytes()),current=sha(path.read_bytes()))
        g,s=Ground(region),Ground(region)
        results={}
        for n in (4,7,8):
            old,raw=local(a,n),local(b,n)
            for key in ("cam","w00","w00-shell"):
                g.load(raw[key],n,False)
            receipt=dict(ledges=rails(n,old,raw),samples=floor_probes(n,old,raw,g,s))
            if n==7:
                receipt["panels"]=cliff(raw,report["stages"]["m01a07"]["items"])
            else:
                receipt["contact"]=overlap(n,raw,g,s)
            if n==8:
                before=meadow(old)
                after=meadow(raw)
                for k,v in after.items():
                    check(before[k]["maxRelief"]>150 and v["maxRelief"]<4 and v["maxVisualGap"]<3,
                          "Unfinished grade "+k)
                receipt["field"]=dict(previous=before,current=after)
            if n==4:
                for k in ("k00m00","k01m00"):
                    check(old[k]==raw[k],"Moving bridge model changed")
            results[n]=receipt
            print(region,n,"PASS",flush=True)
        if common is None:common=results
        check(results==common,"Regional step support differs")
    return dict(scope="Reopened regional packages. Decoded projections and isolated native SBC loading and "
                "floor queries. Ray and marker tests cover the added rock only. "
                "No game, movement, draw call, jump action or hardware verification.",
                packages=digest,regionalAgreement=common)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("verified",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    data=evaluate(args.root,args.verified)
    args.output.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")
