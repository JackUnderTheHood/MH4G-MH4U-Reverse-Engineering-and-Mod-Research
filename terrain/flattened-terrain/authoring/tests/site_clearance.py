"""Inspect the narrow approach to Area 07 G2.2 using staged and original walls."""
from collections import deque
import json
from math import hypot
from pathlib import Path
import sys
from zipfile import ZipFile

from field_routes import Geometry
from level_items import selected, MOD, SBC, SDL
from level_routes import Room
from steppe_data import fetch, members, read_archives
from verify_patch import check, sha
from verify_regions import LAYERS


def chamber(release,evidence):
    filename="JPN-Fields-04-07-Level-Azahar.zip"
    desc,=[p for p in evidence["packages"] if p["name"]==filename]
    source=release/"Fields-04-07-Level-Azahar-all"/filename
    check(sha(source.read_bytes())==desc["sha256"],"JPN ZIP drift")
    with ZipFile(source) as z:
        files={Path(name).stem:z.read(name) for name in z.namelist()}
    shared=members({"m01":files["m01"]})
    current={k:fetch(shared,7,k) for k in LAYERS}
    current.update(selected(files["m01a07"],{MOD,SBC,SDL}))
    current["m01a07d-info"]=shared["m01a07d-info"]
    original=members(read_archives("JPN"))
    past=Geometry(54)
    for k in ("w00","w00-shell"):
        past.add(k,fetch(original,7,k))
    return Room(7,current),past


def eastern_contact(room,x0,eye,z,body):
    # Starting inside the field, sweep toward the marker one unit at a time.
    for x in range(x0+330,x0-1,-1):
        item=room.blocked(x,eye,z,body)
        if item:
            return x,item[0],item[1]
    raise ValueError("Missing western wall")


def inspect(room,old_wall,item,seed):
    x0,y0,z0=item["edited"]
    radius,height=item["properties"]
    walls=room.w
    edges=[]
    # Compare the approach normal to the long wall. Ignore the opposite
    # side of the wall even if the point is inside the mathematical range.
    for z in range(-1040,-839,5):
        row=[]
        for wall,level in ((walls,8000),(old_wall,item["originalSupport"])):
            room.w=wall
            row.append(eastern_contact(room,round(x0),level,z,74))
        edges.append(dict(z=z,edited=row[0],original=row[1]))
    room.w=walls
    check(all(e["edited"][0]==e["original"][0] for e in edges),"Changed east approach")
    seen=set()
    accepted=set()
    queue=deque([(int(seed[0]),int(seed[2]))])
    while queue:
        i,k=queue.popleft()
        if (i,k) in seen:
            continue
        seen.add((i,k))
        if (i-x0)**2+(k-z0)**2>radius**2:
            continue
        if room.blocked(i,8000,k,74):
            continue
        gap,high=room.visual(i,8000,k)
        if gap>.01 or high>35:
            continue
        check(y0-height/2<=8000<y0+height/2 and 8000 in room.levels(i,k),"Unexpected floor")
        accepted.add((i,k))
        queue.extend(((i-1,k),(i+1,k),(i,k-1),(i,k+1)))
    check(len(accepted)>500,"Insufficient room")
    center=min(accepted,key=lambda p:hypot(p[0]-x0,p[1]-z0))
    # A local approach from the field center to the selected site, starting
    # outside the item radius. This is a path sample, not a movement replay.
    for x in range(0,int(seed[0])-1,-1):
        gap,high=room.visual(x,8000,seed[2])
        check(not room.blocked(x,8000,seed[2],74) and gap<.01 and high<=35 and 8000 in room.levels(x,seed[2]),
              "Approach failure "+str(x))
    rows=[]
    for body in (60,66,70,74,76,80,82,83,84,88):
        # Keep the original wall side. The connected set above is evaluated
        # at radius 74, so this only describes the easternmost horizontal strip.
        valid=[]
        for z in range(round(z0)-200,round(z0)+201):
            h2=radius**2-(z-z0)**2
            if h2<=0:
                continue
            east=int((x0+h2**.5)//1)
            if room.blocked(east,8000,z,body):
                continue
            if max(room.visual(east,8000,z))<=35 and 8000 in room.levels(east,z):
                valid.append(z)
        rows.append(dict(gauge=body,clearEdgeRows=len(valid)))
    return dict(scope="JPN offline W00 and wall shell, G00, static models and one item. "
                      "Original comparison is restricted to the wall sample at two support elevations. "
                      "No in-game actor size, local platform state or interaction is assumed.",
                site="G2.2",point=item["edited"],radius=radius,halfHeight=height/2,
                gaugeRadius=74,gaugeHeight=220,step=1,componentSamples=len(accepted),
                boundsXZ=[[min(a),max(a)] for a in zip(*accepted)],
                witness=seed,approachSamples=1-int(seed[0]),closestSample=center,
                bestHorizontalMargin=round(radius-hypot(center[0]-x0,center[1]-z0),3),
                sensitivity=rows,wallComparisons=edges)


if __name__=="__main__":
    root,evidence=map(Path,sys.argv[1:])
    report=json.loads((evidence/"verified.json").read_bytes())
    area=report["stages"]["m01a07-Level"]
    item,=[i for i in area["items"] if i["label"]=="G2.2"]
    seed,=[i["stand"] for i in area["stands"]["withLocal"]["observations"] if i["site"]=="G2.2"]
    data=inspect(*chamber(root,report),item,seed)
    (evidence/"site-clearance.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    print("PASS   G2.2 local stations",data["componentSamples"],"wall pairs",len(data["wallComparisons"]),
          "best margin",data["bestHorizontalMargin"])
