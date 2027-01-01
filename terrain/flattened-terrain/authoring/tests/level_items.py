"""Decode rItemPopSet and check supports separately from the editor."""
import struct
import zlib
from math import dist

from field_routes import Geometry, plane
from level_routes import Room
from steppe_data import unpack, sbc_geometry, fetch
from verify_fields import vertices, MOD, SBC
from verify_patch import check, layout, sha, u, vec
from verify_overlap import model_faces

IPS = ~zlib.crc32(b"rItemPopSet") & 0x7fffffff
IPL = ~zlib.crc32(b"rItemPopList") & 0x7fffffff
SDL = 0x4c0db839
SETS = {"m01d": 120, "m01d_tuto": 9}


def selected(archive, types):
    result = {}
    for (name,kind),entry in layout.archive_members(archive).items():
        if kind not in types:
            continue
        key=name.split("\\")[-1]
        check(key not in result, "Duplicate member "+key)
        result[key]=layout.read_member(archive,entry)
    return result


def table(d, name):
    check(d[:8]==b"IPS\0\x03\x20\0\0" and u(d,12)==len(d)-52, "IPS header")
    bases=[52,52+u(d,24),52+u(d,40),len(d)]
    n=u(d,8)
    out={}
    prefix="T" if name.endswith("_tuto") else ""
    counts=[]
    for section,base in enumerate(bases[:-1]):
        end=base+8*n
        for room in range(n):
            offset,count=unpack(d,base+8*room,"2I")
            at=base+offset
            check(at==end, "IPS area span")
            if section==0:
                for group in range(count):
                    out[room,prefix+"F"+str(group+1)]=at+36*group+4
                end=at+36*count
                continue
            if section==1:
                counts.append(count)
            else:
                check(count==counts[room], "IPS group/option correspondence")
            end=at+8*count
            for group in range(count):
                pos,num=unpack(d,at+8*group,"2I")
                pos+=base
                check(pos==end,"IPS nested span")
                end=pos+(28 if section==1 else 6)*num
                if section==1:
                    for j in range(num):
                        out[room,prefix+f"G{group+1}.{j+1}"]=pos+j*28
        check(end==bases[section+1], "IPS trailing data")
    check(len(out)==(59 if name=="m04d" else SETS[name]), "IPS row count")
    return out


def read_items(archive):
    rewards=selected(archive,{IPL})
    check(set(rewards)=={"m01d","m01d_tuto","m01d_high","m01d_g"},"IPL variants")
    sets=selected(archive,{IPS})
    check(sets.keys()==SETS.keys(),"IPS variants")
    return sets, {k:sha(v) for k,v in rewards.items()}


def byte_check(stock, archive, areas):
    """Reconstruct the allowed byte image using only the selected Y words."""
    source,old_list=stock
    updated,new_list=read_items(archive)
    check(old_list==new_list, "Rewards changed")
    rows={(int(a["area"][-2:]),site["label"]):site for a in areas for site in a["gathering"]["sites"]}
    positions={}
    changes={}
    for name,d in source.items():
        after=updated[name]
        expected=bytearray(d)
        records=table(d,name)
        check(records==table(after,name),"Item table moved")
        for key,xyz in records.items():
            p=vec(d,xyz)
            q=vec(after,xyz)
            if key not in rows:
                continue
            r=rows[key]
            check(name==r["set"] and r["yOffset"]==xyz+4 and dist(p,r["before"])<.002 and
                  dist(q,r["after"])<.002 and q[::2]==p[::2], "Item manifest coordinates")
            radius,height=unpack(d,xyz+12,"2f")
            check(abs(r["radiusXZ"]-radius)<.001 and abs(r["halfHeight"]-height/2)<.001,"IPS spatial limits")
            expected[xyz+4:xyz+8]=after[xyz+4:xyz+8]
            if p!=q:
                changes[key[0]]=changes.get(key[0],0)+1
            positions[key]=(p,q,unpack(d,xyz+12,"2f"))
        check(after==expected, "Unexpected IPS contents outside selected Y words")
    check(positions.keys()==rows.keys(),"Unknown IPS site in manifest")
    for r in areas:
        number=int(r["area"][-2:])
        sites=r["gathering"]
        check(sum(1 for k in positions if k[0]==number)==sites["candidates"]==len(sites["sites"])
              and changes.get(number,0)==sites["adjusted"], "IPS manifest counts")
    return positions


def surface(d):
    return vertices(*sbc_geometry(d))


def nearest(tris,p):
    x,y,z=p
    return min(((abs(val-y),i,val) for i,t in enumerate(tris)
                for val in (plane(t,x,z),) if val is not None),default=(1e8,-1,0))


def supports(n, local, original, output, positions, info):
    original_ground=surface(fetch(original,n,"g00"))
    edited_ground=surface(fetch(output,n,"g00"))
    result=[]
    if n==7:
        placement=local["m01a07d-k00"]
        offset=vec(placement,1952)
        check(offset==(-26,4046,-610) and unpack(placement,2296,"f")[0]==unpack(placement,2404,"f")[0]==-1000,
              "Unrecognized K00 reference poses")
        platform=surface(local["m01a07d-k00-a-g00"])
        for k in ("m01a07d-k00-a-g00","m01a07d-k00-a-w00"):
            check(max(y+offset[1] for x,y,z in sbc_geometry(local[k])[0])<8000,"Local part rises above plate")
    for row in info["sites"]:
        label=row["label"]
        p,q,words=positions[n,label]
        x,y,z=p
        error,i,before=nearest(original_ground,p)
        source="Ground"
        if error<=205:
            after=plane(edited_ground[i],x,z) if n!=7 else 8000
        elif n==7 and label in ("F1","G2.2"):
            dy=offset[1]-(1000 if label=="F1" else 0)
            error,i,h=nearest(platform,(x-offset[0],y-dy,z-offset[2]))
            before,after=h+dy,8000
            check(error<45,"Unsupported platform displacement")
            source="K00 lowered hypothesis" if label=="F1" else "K00 preview"
        elif n==7 and label=="G2.1":
            error,i,before=nearest(model_faces(fetch(original,n)),p)
            check(error<45,"Unsupported east lip")
            source,after="East model lip",8000
        else:
            check(n==9 and label=="F1" and q==p,"Unexpected fallback site")
            before=after=y
            source="Unresolved local support, retained"
        check(source==row["source"] and abs(row["oldSupport"]-before)<.01 and
              abs(row["newSupport"]-after)<.01 and abs((q[1]-p[1])-(after-before))<.01, f"Support of {n} {label}")
        if n==7:
            check(nearest(edited_ground,(x,8000,z))[0]<.001,"Missing plateau under item")
        if n==4 and label=="G2.3":
            check(p==q and -1060<after<-1040 and nearest(edited_ground,(x,-240,z))[0]<160,
                  "Bridge site moved to upper sheet")
        result.append(dict(label=label,source=source,original=p,edited=q,properties=words,
                           originalSupport=round(before,4),newSupport=round(after,4),relativeY=round(y-before,4)))
    return result


def accessibility(number,edited,items):
    positions={r["label"]:r["edited"] for r in items}
    by_label={r["label"]:r for r in items}
    results={}
    for local in ((True,False) if number==4 else (True,)):
        room=Room(number,edited,local)
        total,witness=room.stands(positions)
        for p in witness:
            entry=by_label[p["site"]]
            # Keep the earlier host gauge alongside the record-specific spatial
            # bounds. Actor size and the active state of each record are unknown.
            check(p["stand"] is not None and p["distance"]<=200, f"No clear sample near {number} {p}")
            p["verticalDistance"]=round(abs(p["stand"][1]-entry["edited"][1]),3)
            check(p["verticalDistance"]<=125, "Vertical stand distance")
            x,y,z=entry["edited"]
            a,b,c=p["stand"]
            radius,height=entry["properties"]
            check((x-a)**2+(z-c)**2<=radius**2 and y-height/2<=b<y+height/2, "Outside IPS cylinder")
            p["clearanceXZ"]=round(radius-dist((x,z),(a,c)),3)
            p["clearanceY"]=round(height/2-abs(y-b),3)
        results["withLocal" if local else "withoutLocal"]=dict(gridStep=80,cells=total,observations=witness)
    return results
