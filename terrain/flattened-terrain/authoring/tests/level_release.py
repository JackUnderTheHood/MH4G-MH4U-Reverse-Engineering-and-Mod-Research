"""Release-specific geometric qualifications for 0.6.0."""
from math import dist

from compare_fields import chart
from level_geometry import check_sheets, level_stream
from level_items import accessibility, nearest, selected, supports, surface, SDL
from level_routes import routes, flood_check
from steppe_data import area_id, fetch, sbc_offsets
from verify_fields import (MOD, SBC, LAYERS, mesh_check, model_check, south, displacement,
                           inspect_area, check, seams, u, vec)


def check_sis(n, before, after, data, result, info):
    expected={4:{2,7,9,8},7:{4,5,8}}[n]
    moved={9} if n==4 else expected
    design=info["design"]
    height=-200 if n==4 else 8000
    check(design["height"]==height and set(design["movedGatePeers"])==moved and
          design["refinementResidual"]<.001 and design["refinementPasses"]>0,
          "Height or refinement readout")
    check(len(before)==len(after)==(260 if n==4 else 212) and before[:8]==b"SIS\0\x06\0\0\0",
          "SIS header")
    floor0=surface(data["g00"])
    floor1=surface(result["g00"])
    old,next_=vec(before,8),vec(after,8)
    start=nearest(floor0,old)[2]
    end=nearest(floor1,(old[0],height,old[2]))[2]
    check(abs(old[1]-start)<5 and abs(next_[1]-old[1]-(end-start))<.01 and
          dist(old,design["anchorBefore"])<.002 and dist(next_,design["anchorAfter"])<.002,
          "Unexpected movement of SIS header point")
    image=bytearray(before)
    image[12:16]=after[12:16]
    at=24
    for section,stride in enumerate((28,28,20,24)):
        count=u(after,at)
        at+=4
        if section in (1,2):
            check(count==len(expected) and {after[at+j*stride+17] for j in range(count)}==expected,"Gate set")
            for j in range(count):
                record=at+j*stride
                if before[record+17] in moved:
                    check(vec(after,record+4)[1]==height,"Gate height")
                    image[record+8:record+12]=after[record+8:record+12]
        at+=stride*count
    check(at==len(after) and image==after,"Changes outside paired SIS Y words and anchor")
    exits,gates=seams.read_info(after)
    report=[]
    for (peer,tag,p),(_,_,q),record in zip(seams.read_info(before)[1],gates,info["landings"]):
        _,i,pre=nearest(floor0,p)
        _,j,post=nearest(floor1,q)
        check(record["from"]==peer and record["tag"]==tag and abs(post-record["newY"])<.01 and
              abs(pre-record["oldY"])<.01 and abs(post-(height if peer in moved else pre))<.01 and
              abs(p[1]-record["oldSisY"])<.01 and abs(q[1]-record["newSisY"])<.01 and
              abs(q[0]-record["x"])<.01 and abs(q[2]-record["z"])<.01 and
              i==record["originalFace"] and j==record["outputFace"],"Gate support read-back")
        report.append(dict(peer=peer,before=p,after=q,sourceHeight=pre,ground=post))
    check(len(report)==len(expected)==len(info["landings"])==len(exits),"Arrival count")
    return dict(arrivals=report,exits=exits,headerBefore=old,headerAfter=next_)


def inspect(n, raw, original, output, archive, info, positions, full):
    """Validate all regional native streams. Run geometry probes on each distinct geometry once."""
    name=area_id(n)+"d"
    local=selected(archive,{MOD,SBC,SDL}) if n in (4,7) else {}
    items=supports(n,local,original,output,positions,info["gathering"])
    if n not in (4,7):
        r=inspect_area(n,False,raw,original,archive,info,True)
        r["items"]=items
        return r
    left={k:fetch(original,n,k) for k in LAYERS}
    right={k:fetch(output,n,k) for k in LAYERS}
    left.update(local)
    right.update(local)
    left[name+"-info"],right[name+"-info"]=raw[name+"-info"]
    result=dict(items=items,layers={})
    basic={}
    for key in LAYERS:
        if n==7 and key in ("g00","g00-shell","cam"):
            meta,tris,outline=level_stream(left[key],right[key],key)
            if key=="g00":
                check(meta["interior"]==1239 and meta["faces"]==info["design"]["floorFaces"] and
                      meta["interior"]==info["design"]["matchedEdges"],"Plate edge readout")
                ground=tris
            check(abs(meta["footprint"]-100452850)<.01,"Secondary plate footprint")
            # The side boundaries with fewer vertices must trace the same polygon.
            corners={p:q for p,q in outline}
            check(len(corners)==len(outline) and set(corners)==set(corners.values()),"Outer boundary branches")
            chain=[]
            v=min(corners)
            while v in corners:
                chain.append(v)
                v=corners.pop(v)
            check(not corners and v==chain[0],"Disconnected plate outline")
            rim=[]
            for j,(x,y,z) in enumerate(chain):
                ax,_,az=chain[j-1]
                bx,_,bz=chain[(j+1)%len(chain)]
                if abs((ax-x)*(bz-z)-(bx-x)*(az-z))>.0001:
                    rim.append((x,z))
            check(set(rim)==result.setdefault("rim",set(rim)), "Different plate outlines")
        else:
            basic[key]=mesh_check(left[key], right[key], key, False, False, level=True)
            meta=basic[key][0]
        result["layers"][key]=meta
    result.pop("rim",None)
    for suffix in (["","-light","-nolight"] if n==7 else [""]):
        key=name+suffix
        left[key],right[key]=raw[key]
        basic[key]=model_check(left[key],right[key],n==7 and not suffix,level=True)
        result["layers"][key]=basic[key][0]
    if n==7:
        check(basic[name][4]==ground,"Different MOD and SBC plate geometry")
        check(info["nativeFloorBeforeExtension"]["After"]==100,"Single floor readout")
    result["gates"]=check_sis(n,left[name+"-info"],right[name+"-info"],left,right,info)
    if not full:
        return result
    if n==4:
        _,a,b,t,_=basic["g00"]
        d=left["g00"]
        stats=info["nativeFloorBeforeExtension"]
        for key,verts in [("before",a),("after",b)]:
            result[key]=chart(d,verts,t,sbc_offsets(d)[0])
            check(abs(result[key]["pct10"]-stats[key.capitalize()])<.001,"Area 04 grade readout")
        result["south"]=south(d,a,b,t)[0]
        result["displacement"]=displacement(d,a,b,t,stats)
        result["overlaps"]={x+" / "+y:check_sheets(basic[x],basic[y],x==y)
                            for x,y in (("g00","g00"),("g00-shell","g00-shell"),("cam","cam"),("g00","cam"))}
    result["routes"]=routes(n,left,right)
    result["stands"]=accessibility(n,right,items)
    if n==7:
        result["floorScan"]=flood_check(right)
    return result
