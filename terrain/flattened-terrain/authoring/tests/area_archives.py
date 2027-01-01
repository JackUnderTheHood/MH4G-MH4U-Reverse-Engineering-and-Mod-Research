"""Independent byte boundaries for the private terrain presets."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

from area_data import (CODES, FLOWS, IPS, JUMPS, LAYER, MOD, SAI, SBC, SCD, SDL, SIS,
                       STAGES, TITLE, check, data, items, layout, name, pa, packet,
                       region_path, selected, sha, stock, u, vec, xyz)

SCOPES={"Dunes":(17,18),"Hollows":(15,2),"Seaway":(4,),"Combined":tuple(STAGES)}
PLATFORMS=("Azahar","Luma3DS")
REV="0.10.3"
MOUNT_REV="0.11.1"


def scope_codes(scope):
    return [v for v in CODES if v//100 in SCOPES[scope]]


def baseline(scope,prior=True):
    if not prior:
        return "Stock"
    return "Steppe081"+("-Ice090" if scope in ("Dunes","Hollows") else "")


def folder(root,scope,prior=True,target="Azahar"):
    return root/scope/(target+"-"+baseline(scope,prior))


def extra_models(code):
    if code in (203,1503):
        return ("-k01","-c00","-sky00")
    if code in (204,1504):
        return ("_kuro01",)
    if code in (208,1508):
        return ("-c00","-nolight")
    if code in (209,1509):
        return ("-ko","-kuro")
    if code in (1702,1802):
        return ("-c01","-c02")
    if code in (1705,1805):
        return ("-c00",)
    if code==1803:
        return ("-c03","-c04")
    return ()


def preset(root,scope,prior,target):
    d=data(root/"set.json")
    p=data(root/"Terrain.mhset")
    extended=d["revision"]==MOUNT_REV
    codes=([503,505] if scope=="Mount" else scope_codes(scope)+
           ([503,505] if extended and scope=="Combined" else []))
    check(d["revision"] in (REV,MOUNT_REV) and d["selected"]==codes and d["actorBase"]==baseline(scope,prior)
          and d["target"]==target and d["plan"]==p["Checksum"],"Set information")
    check(p["Format"]==("MH4T/areas/3" if extended else "MH4T/areas/2") and p["KeepSteppe"]==prior and
          p["KeepIce"]==d["actorBase"].endswith("Ice090"),"Recipe companions")
    check(p["Rooms"]==[dict(Code=i,Trim=0,Lift=12 if i==1508 else 0,Detail=65,Include=i in codes,
                            Step=i in JUMPS,Still=i in FLOWS,Light=[1,1,80,0,65]) for i in (CODES+(503,505) if extended else CODES)],
          "Preset drift")
    check(len(d["regions"])==3 and {r["region"] for r in d["regions"]}==set(TITLE),"Missing region")
    check({x.name for x in root.glob("*.zip")}=={r["archive"] for r in d["regions"]},"Unexpected ZIP")
    return d


@lru_cache(4)
def original_hashes(region):
    return {k:sha(v) for k,v in stock(region).items()}


def read_zip(root,region,info):
    path=region_path(root,region)
    z=path.with_suffix(".zip")
    row,=[r for r in info["regions"] if r["region"]==region]
    check(row["sha256"]==sha(z.read_bytes()) and row["archive"]==z.name and
          row["manifest"]==path.name+"/manifest.json" and
          row["manifestSha256"]==sha((path/"manifest.json").read_bytes()),"Regional file digest")
    m=data(path/"manifest.json")
    check(m["titleId"]==TITLE[region] and m["revision"]==info["revision"] and m["update"]==("1.2" if region=="JPN" else "1.1"),
          "Regional profile")
    for key in ("geometry","actorBase","target","plan"):
        check(m[key]==info[key],"Manifest "+key)
    check([a["stage"]*100+a["room"] for a in m["areas"]]==info["selected"] and
          len(m["geometry"])==len(m["areas"]),"Manifest selection")
    check(sha((path/"placements.json").read_bytes())==m["positionsSha256"],"Position checksum")
    target=info["target"]
    base=("load/mods/" if target=="Azahar" else "luma/titles/")+TITLE[region]+"/romfs/"
    assets={name(a["stage"],v) for a in m["areas"] for v in (0,a["room"])} | set(pa.TAGS)
    prefix="data/" if region=="JPN" else "loc/data/"
    expected={(base+("data/" if k=="em_data" else prefix)+k+".arc"):k for k in assets}
    check("m17a07" not in assets and len(m["files"])==len(expected),"Scope")
    check(set(expected)=={r["path"] for r in m["files"]}==
          {v.relative_to(path).as_posix() for v in (path/base).rglob("*") if v.is_file()},"Staging paths")
    listing=(path/"INSTALL.txt").read_text(encoding="utf-8-sig")
    with ZipFile(z) as f:
        check(len(expected)==len(f.infolist()) and set(f.namelist())==set(expected),"Exact ZIP layout")
        for rec in m["files"]:
            item=rec["path"]
            check(item in listing and rec["sourceSha256"]==original_hashes(region)[expected[item]],"Source digest")
            b=f.read(item)
            check(sha(b)==rec["patchSha256"] and b==(path/item).read_bytes(),"Staged bytes")
    return m


def copied(old,new,ranges,msg):
    buf=bytearray(old)
    for pos,width in ranges:
        check(0<=pos<=len(new)-width,msg+" pointer")
        buf[pos:pos+width]=new[pos:pos+width]
    check(new==buf,msg)


def controller(s,leaf,old,new,a):
    number=int(leaf[-1])
    code=a["stage"]*100+a["room"]
    check(new[:6]==old[:6]==b"SDL\0\x15\0" and new[6:24]==old[6:24],"SDL header")
    fx=leaf.endswith("e0"+str(number))
    if code in (1702,1802):
        return ("-c01","-c02")
    if code in (1705,1805):
        check(1<=number<=5,"Dunes controller number")
        pillar=number>=(5 if s==17 else 3)
        if fx:
            offsets=[272,288,304] if pillar else [272]
        elif pillar:
            offsets=[1616,2336,2544,2560,2640,2656,2672]
        elif s==17 and number==3:
            offsets=[1616,2512,2528,2608]
        else:
            offsets=[1984 if (s,number)==(17,1) else 1600,2480,2496,2576]
        piece,=[p for p in a["pieces"] if p["member"].endswith("k0"+str(number))]
        delta=piece["delta"][1]
    else:
        check(code in (203,1503) and 1<=number<=4,"Unexpected post controller")
        offsets=[272] if fx else [2464,2704,2720,2800] if s==15 else [2432,2752]
        delta=a["datum"]+10
    copied(old,new,[(p+4,4) for p in offsets],"SDL write outside attachment positions")
    check(all(abs(vec(new,i)[1]-vec(old,i)[1]-delta)<.003 for i in offsets),"Attachment translation")


def gate_bytes(old,new,a):
    off=24
    ranges=[(12,4)]
    check(xyz(a["center"])==new[8:20],"SIS default centre")
    for i,stride in enumerate((28,28,20,24)):
        count=u(old,off)
        off+=4
        if i in (1,2):
            ranges.extend((off+j*stride+8,4) for j in range(count))
        off+=stride*count
    check(off==len(old),"SIS length")
    copied(old,new,ranges,"SIS change outside Y")


def item_bytes(old,new,leaf,rooms):
    rows=items.table(old,leaf)
    points={(n,t["label"]):t for n,a in rooms.items() for t in a["sites"]}
    ranges=[]
    for key,offset in rows.items():
        if key not in points:
            continue
        t=points.pop(key)
        check(t["offset"]==offset+4 and old[offset:offset+12]==xyz(t["previous"]) and
              new[offset:offset+12]==xyz(t["result"]),"IPS coordinate")
        ranges.append((offset+4,4))
        if leaf=="m15d" and key==(9,"F2"):
            x,y,z=vec(old,offset)
            check(offset==828 and (round(x,3),round(y,3),round(z,3))==(5526.792,8.158,424.51)
                  and vec(new,offset)[0]==x-36,"Unexpected east ore shift")
            ranges.append((offset,4))
        elif key[0]==10:
            ranges.append((offset,4))
    check(not points,"Unmatched site")
    copied(old,new,ranges,"IPS changed an unselected site or a non-position field")
    if leaf.startswith("m17"):
        check(sum(1 for n,k in rows if n==7)==13,"Day 07 sites")


def changed_member(key,leaf,kind,old,new,rooms):
    if key in pa.TAGS:
        check(kind==(pa.EMD if key=="em_data" else pa.QUEST),"Unexpected actor resource")
        return
    s=int(key[1:3])
    shared=len(key)==3
    if s==5:
        if kind==IPS:
            from mount_geometry import items_check
            check(shared and leaf=="m05d","Mount item identity")
            items_check(old,new,rooms.values())
            return
        if kind in (SIS,SCD,MOD):
            n=int(leaf[4:6])
            check(n in rooms and leaf.startswith(name(5,n)+"d") and
                  (shared and kind==SIS and leaf[7:]=="-info" or not shared and name(5,n)==key and
                  (kind==SCD and leaf[7:]=="-cam" or kind==MOD and
                   (not leaf[7:] or n==5 and leaf[7:]=="-a03"))) and len(old)==len(new),
                  "Unexpected Mount resource "+leaf)
            # Coordinates, gate records and MOD streams are checked independently.
            return
        check(kind==SBC,"Unexpected Mount resource type")
    if kind==IPS:
        check(shared and (leaf==name(s)+"d" or (s,leaf)==(17,"m17d_q60141")),"IPS identity")
        item_bytes(old,new,leaf,rooms)
        return
    check(leaf.startswith(name(s)+"a") and leaf[6]=="d","Unrelated asset "+leaf)
    n=int(leaf[4:6])
    code=s*100+n
    check(n in rooms and (shared or name(s,n)==key) and code!=1707,"Unselected room "+leaf)
    suffix=leaf[7:]
    a=rooms[n]
    if code==1506:
        check(kind==MOD and not shared and not suffix,"Volcanic 06 is limited to the primary model")
    if kind==SBC:
        layers={"-a-"+r["name"]:r["sha256"] for r in a["layers"]}
        check(shared and layers.get(suffix)==sha(new),"Unlisted collision layer")
    elif kind==SIS:
        check(shared and suffix=="-info","SIS identity")
        gate_bytes(old,new,a)
    elif kind==SCD:
        check(not shared and suffix=="-cam" and code in (201,206,207,208,403,1501,1507,1508),"Unexpected camera")
        check(u(old,20)*40+40==len(old),"SCD length")
        copied(old,new,[(j+32,8) for j in range(40,len(old),40)],"SCD write outside bounds")
        for j in range(40,len(old),40):
            delta=[unpack_from("<f",new,j+k)[0]-unpack_from("<f",old,j+k)[0] for k in (32,36)]
            check(abs(delta[0]-delta[1])<.003,"SCD range changed")
    elif kind==SAI:
        check(shared and code in FLOWS and suffix=="-info","Unexpected flow table")
        size=7 if n==7 else 9
        test=bytearray(old)
        check(len(test)==12+26*size and u(test,8)==size and u(test,4)==7,"SAI header")
        for i in range(size):
            off=12+26*i
            check(u(test,off)==20+i and test[off+4]==(8 if n==7 else 9),"SAI ID and mode")
            test[off]=1+i
        check(test==new,"SAI data beyond the zone identifiers")
    elif kind==SDL:
        check(len(suffix)==4 and suffix[0]=="-" and suffix[1] in ("ke" if not shared else "k"),"SDL type")
        controller(s,leaf,old,new,a)
    elif kind==MOD:
        check((shared and code in (203,1503) and suffix=="-k01") or
              (not shared and (not suffix or suffix in extra_models(code))),"Unexpected model "+leaf)
        check(len(old)==len(new) or (not suffix and code in JUMPS and 0<len(new)-len(old)<8192),"MOD length")
    else:
        raise ValueError(f"Unexpected changed item {leaf} {kind:x}")


def compare_arc(key,source,patched,file,rooms):
    left,right=layout.archive_members(source),layout.archive_members(patched)
    check(list(left)==list(right) and source[:12]==patched[:12],"Archive header or file order")
    i=j=12+80*len(left)
    diff={}
    counts=Counter()
    for (path,kind),desc in left.items():
        head,pos,size,flags=desc
        header,at,count,info=right[path,kind]
        check(source[i:pos]==patched[j:at] and source[head:head+68]==patched[header:header+68] and
              flags>>24==info>>24,"Archive gap, type or flags")
        i,j=pos+size,at+count
        leaf=path.split("\\")[-1]
        if source[pos:i]==patched[at:j]:
            check(info==flags,"Identical compressed data with changed size")
            counts["copied"]+=1
            if leaf.startswith("m17a07"):
                counts["day07_members"]+=1
            continue
        old=layout.read_member(source,desc)
        new=layout.read_member(patched,right[path,kind])
        check(len(new)==(info&0xffffff) and old!=new,"Length or unnecessary recompression")
        changed_member(key,leaf,kind,old,new,rooms)
        member=f"{path}.{kind:08x}"
        diff[member]=dict(member=member,original=sha(old),edited=sha(new),length=len(new))
        counts["changed"]+=1
        counts[f"type_{kind:08x}"]+=1
    check(source[i:]==patched[j:] and counts["copied"]==file["unchangedCompressedMembers"],"Archive trailer")
    check(len(diff)==len(file["changed"]) and all(diff.get(z["member"])==z for z in file["changed"]),"Manifest diff")
    return counts


def boundaries(root,region,actors_only=False):
    files,m,pos=packet(root,region)
    orig=stock(region)
    counts=Counter()
    for row in m["files"]:
        key=Path(row["path"]).stem
        rooms={}
        if key.startswith("m"):
            if actors_only:
                continue
            rooms={a["room"]:a for a in m["areas"] if a["stage"]==int(key[1:3])}
        counts.update(compare_arc(key,orig[key],files[key],row,rooms))
    if "m17" in files and not actors_only:
        check(counts["day07_members"]>=7,"Missing day 07 controls")
        ips=selected(files["m17"],{IPS})
        check(ips["m17d"]==ips["m17d_q60141"],"Gathering alternatives diverged")
    return dict(counts)


def all_sets(export):
    inventory={}
    terrain={}
    extended=(export/"Mount").is_dir()
    for scope in (*SCOPES,*(("Mount",) if extended else ())):
        geometry={}
        for prior in (True,False):
            peers={}
            for target in PLATFORMS:
                root=folder(export,scope,prior,target)
                d=preset(root,scope,prior,target)
                check(d["revision"]==(MOUNT_REV if extended else REV),"Mixed release revisions")
                for region in TITLE:
                    m=read_zip(root,region,d)
                    digest={Path(r["path"]).stem:r["patchSha256"] for r in m["files"]}
                    if target=="Azahar":
                        peers[region]=(digest,m["positionsSha256"],m["areas"])
                        inventory[f"{scope}/{baseline(scope,prior)}/{region}"]=boundaries(root,region,
                            actors_only=scope!="Combined" or not prior)
                    else:
                        check(peers[region]==(digest,m["positionsSha256"],m["areas"]),"Platform divergence")
                    for key,h in digest.items():
                        if key.startswith("m"):
                            check(terrain.setdefault((region,key),h)==h,"Terrain varies by pack")
                    for code,h in zip(d["selected"],m["geometry"],strict=True):
                        check(geometry.setdefault(code,h)==h,"Geometry mismatch")
                    check((root/"Terrain.mhset").read_bytes()==(folder(export,scope,prior)/"Terrain.mhset").read_bytes(),
                          "Preset differs by platform")
    check(len(list(export.rglob("*.zip")))==(60 if extended else 48),"Independent regional archive count")
    return inventory
