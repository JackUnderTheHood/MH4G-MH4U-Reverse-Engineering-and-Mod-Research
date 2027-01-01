"""Audit all logical coordinates including unselected aliases and CPU readers."""
from collections import Counter, defaultdict
from functools import lru_cache
from struct import pack

from area_data import (STAGES, actors, check, emd, members, packet, pa, stock, u, xyz)
from native_placements import Replay
from seaway_data import EXPORT as ICE, packet as previous, steppe


def exact(d,at,point):
    return d[at:at+12]==xyz(point)


def same_v005(old,new,rows):
    test=bytearray(old)
    for p,r in rows:
        check(exact(old,r.off,p["previous"]) and exact(new,r.off,p["result"]),"Quest coordinates")
        if p["rule"]=="Follow shelf":
            test[r.off:r.off+4]=new[r.off:r.off+4]
        if p["rule"] in ("Follow Mount bed","Follow Mount clearance") or (
                p["rule"]=="Retain rock depth" and p["source"]=="Mount floor"
                and p["kind"]=="Small" and p["species"]==87):
            check(old[u(old,0)+0x24]==5 and r.area in (3,5) and p["source"]=="Mount floor",
                  "Unreviewed quest depth change")
            test[r.off+8:r.off+12]=new[r.off+8:r.off+12]
        test[r.off+4:r.off+8]=new[r.off+4:r.off+8]
    check(test==new,"Modified quest fields outside the selected coordinates")


def same_emd(old,new,rows):
    a,b=dict(emd(old)),dict(emd(new))
    check(list(a)==list(b) and len(old)<=len(new)<=len(old)+8192,"EMD structure")
    desired={(stage,r.area,r.slot):p for stage,p,r in rows}
    allowed=bytearray(old)
    appended=set()
    private=set()
    for key,(hdr,room,off) in a.items():
        stage,n,k=key
        h,j,i=b[key]
        check(h==hdr and new[j:j+4]==old[room:room+4] and new[j+8:j+16]==old[room+8:room+16],"EMD option changed")
        if room!=j:
            check(j>=len(old),"Crossed EMD directory")
            allowed[h+4:h+8]=new[h+4:h+8]
            appended.update(range(j,j+16))
            if new[j+16]==255:
                check(new[j+16:j+32]==old[room+16:room+32],"EMD terminator")
                appended.update(range(j+16,j+32))
        if off!=i:
            check(i>=len(old),"Reused position")
            if room==j:
                allowed[j+4:j+8]=new[j+4:j+8]
            private.add((stage,n))
            appended.update(range(i,i+12))
        if key not in desired:
            check(new[i:i+12]==old[off:off+12],"Unselected EMD alias moved")
            continue
        p=desired[key]
        check(exact(old,off,p["previous"]) and exact(new,i,p["result"]),"EMD coordinates")
        if p["rule"]=="Follow shelf":
            check(stage in (17,18) and n==10 and new[i+4:i+12]==old[off+4:off+12],"Unexpected shelf shift")
        elif p["rule"] in ("Follow Mount bed","Follow Mount clearance"):
            check(stage==5 and n in (3,5) and new[i:i+4]==old[off:off+4] and
                  abs(p["previous"][2]-p["result"][2])<1650 and p["source"]=="Mount floor",
                  "Unreviewed Mount EMD depth change")
        elif p["rule"]=="Follow wall foot":
            check((stage,n,k)==(2,8,11) and p["species"] in (19,45,112)
                  and old[off:off+12]==pack("<3f",-512,2618,-3080)
                  and new[i:i+12]==pack("<3f",-512,max(p["newBed"],p["newShell"]),-3072)
                  and abs(p["newBed"]-p["newShell"])<2,"Unexpected wall foot edit")
        elif p["rule"]=="Wall translation":
            check((stage,n)==(1,7) and new[i:i+4]==old[off:off+4],"Unexpected wall shift")
        else:
            check(new[i:i+4]==old[off:off+4] and new[i+8:i+12]==old[off+8:off+12],"Unexpected horizontal shift")
        if i==off:
            allowed[i:i+12]=new[i:i+12]
    check(allowed==new[:len(old)],"Unexpected EMD edit")
    # Zero-count rows are valid and their entire directory record is retained.
    for h,r,off in b.values():
        if r<len(old):
            continue
        j=r-16
        while j>=len(old) and new[j]!=255 and new[j+1]==0:
            appended.update(range(j,j+16))
            j-=16
    check(len(appended)==len(new)-len(old),"Unexpected EMD tail")
    return len(private)


@lru_cache(6)
def companion(region,base):
    if base.endswith("-Ice090"):
        files=previous(ICE,region,base.split("-")[0])
    elif base=="Steppe081":
        files=steppe(region)
    else:
        return {}
    return {(i,key):d for i,t,key,d in members(files)}


def audit(root,region,replay=False):
    files,manifest,placements=packet(root,region)
    stage_rooms=defaultdict(set)
    for a in manifest["areas"]:
        stage_rooms[a["stage"]].add(a["room"])
    base=manifest["actorBase"]
    carry=set()
    if base.startswith("Steppe"):
        stage_rooms[1]={4,6,7,8,9}
        carry.add(1)
    if base.endswith("-Ice090"):
        stage_rooms[4]={3,9}
        carry.add(4)
    original=stock(region)
    edited={**original,**files}
    prior=companion(region,base)
    table={}
    for a in placements["records"]:
        p=a["data"]
        key=(p["archive"],p["member"],a["stage"],p["offset"])
        check(key not in table and a["carried"]==(a["stage"] in carry),"Duplicate actor record")
        table[key]=p
    counts=Counter()
    engines={}
    # Include unselected day 07 even when the pack only rebuilds night.
    stage_rooms[17].add(7)
    for (i,t,member,d),(k,u,name,e) in zip(members(original),members(edited),strict=True):
        check((i,t,member)==(k,u,name),"Member order")
        same=[]
        group=defaultdict(list)
        records=list(actors(d,t,member,stage_rooms))
        after=list(actors(e,t,member,stage_rooms))
        for (s,r),(stage,row) in zip(records,after,strict=True):
            check(s==stage and r[:5]==row[:5],"Placement row order")
            group[s].append(row)
            if (s,r.area)==(15,6):
                check(xyz(r.point)==xyz(row.point),"Volcanic 06 actor moved by a light-only edit")
                counts["lightingOnly_"+r.kind]+=1
                continue
            if (s,r.area)==(17,7):
                check(xyz(r.point)==xyz(row.point),"Daytime Area 07 actor moved")
                counts["day07_"+r.kind]+=1
                continue
            p=table.pop((i,member,s,r.off))
            check((r.area,r.kind,r.species,r.slot)==(p["area"],p["kind"],p["species"],p["index"]),
                  "Species, group, stage or slot")
            check(exact(e,row.off,p["result"]) and p["changed"]==(r.point!=row.point),"Coordinates or flag")
            if s in carry:
                check(exact(prior[i,member],r.off,row.point),"Companion lost a position")
                counts["carried"]+=p["changed"]
            else:
                counts[r.kind]+=1
                counts["selected"]+=1
                counts["adjusted"]+=p["changed"]
                if r.kind!="EMD":
                    check((p["newBed"]-row.point[1])<=max(100,p["oldBed"]-r.point[1]+.02),"New deep spawn")
                    counts["review_spawn"]+=int(p["reviewPrimary"])
                else:
                    counts["review_target"]+=int(p["reviewPrimary"])
                    check(p["newBed"]-row.point[1]<=max(100,p["oldBed"]-r.point[1]+.05),"New deep target")
                    if p["rule"]=="Retain adjacent depth":
                        check(abs((p["newBed"]-p["oldBed"])-(row.point[1]-r.point[1]))<.005 and
                              abs((p["newShell"]-p["oldShell"])-(row.point[1]-r.point[1]))<10,"Bank depth")
                        counts["adjacent_depth"]+=1
            same.append((s,p,r))
        if i==2:
            counts["privateArrays"]+=same_emd(d,e,same)
        else:
            same_v005(d,e,[(p,r) for s,p,r in same])
        if not replay:
            continue
        for s,rows in group.items():
            if s not in engines:
                engines[s]=Replay(region,s)
            cpu=engines[s]
            try:
                if i==2:
                    direct,default=cpu.targets(e,rows)
                    counts["cpu_targets"]+=len(direct)
                    counts["cpu_fallback"]+=len(default)
                else:
                    counts["cpu_quest"]+=len(cpu.quests(e,rows))
            except Exception as error:
                raise ValueError(f"{region} {t} {member} stage {s}") from error
    check(not table and all(counts[k]==placements[k] for k in ("selected","adjusted","carried","privateArrays")),
          "Incomplete actor coverage")
    check(counts["day07_EMD"]==365 and sum(v for k,v in counts.items() if k.startswith("day07_"))==468,
          "Daytime actor controls")
    return dict(counts)
