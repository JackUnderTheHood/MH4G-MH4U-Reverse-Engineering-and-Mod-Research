"""Compare two private terrain trials to the stock quest and EMD positions."""
from collections import Counter
import csv
import json
from pathlib import Path
from zipfile import ZipFile
from placement_audit import TAGS, Geometry, check, fetch, members, original, sha, table

PAIR=Path("exports/Steppe-Fields-v0.6.0/Fields-04-07-Level-Azahar-all/JPN-Fields-04-07-Level-Azahar.zip")
FULL="Fields-04-06-07-08-Terraces-Actors-Seltas-Azahar"
OLD="461fe6a96122eca9abadceb28bd0475fdd19b4ba7cd2a56b4c475c95a627cb43"
BASE=Path("exports/Steppe-Fields-v0.7.1")/(FULL+"-all")/("JPN-"+FULL)
OUT=Path("reports/v071")


def previous():
    check(sha(PAIR.read_bytes())==OLD,"Incorrect control")
    with ZipFile(PAIR) as z:
        data={Path(p).stem:z.read(p) for p in z.namelist()}
    check(set(data)=={"m01","m01a04","m01a07"},"Control contents")
    col=members(data)
    g={}
    for n in (4,7):
        g[n]=Geometry(52)
        g[n].add("g00",fetch(col,n,"g00"))
    return g,{k:sha(v) for k,v in data.items()}


def compare():
    controls,identity=previous()
    old=original("JPN")
    audit=json.loads((BASE/"placements.json").read_bytes())["records"]
    rows={(r['archive'],r['member'],r['offset']):r for r in audit}
    with ZipFile(BASE.with_suffix(".zip")) as z:
        ar={Path(p).stem:z.read(p) for p in z.namelist()}
    out=[]
    for index,tag in enumerate(TAGS):
        stock=table(old[tag],tag)[1]
        new=table(ar[tag],tag)[1]
        changed={(r.name,r.off):r for r in new}
        check(len(changed)==len(stock),"Input count")
        for r in stock:
            n=r.area
            rec=rows.pop((index,r.name,r.off))
            x,y,z=r.point
            tx,ty,tz=changed.pop((r.name,r.off)).point
            prev=rec['oldBed']
            now=rec['newBed']
            if n in (4,7):
                points=[h for h,*_ in controls[n].heights(x,z)]
                # 07's single plane is unique. At the bridge in 04 prefer
                # the control surface closest to the original support.
                prev=min(points,key=lambda h:abs(h-(8000 if n==7 else prev)))
            out.append([n,tag,r.name,r.kind,r.species,r.slot,r.off,x,y,z,
                        rec['oldBed'],y-rec['oldBed'],prev,y-prev,now,y-now,tx,ty,tz,ty-now])
    check(len(out)==1559 and not rows,"Missing coordinates")
    labels="area archive member role species slot offset x y z stockGround stockDelta pairGround pairDelta terraceGround unsyncedDelta correctedX correctedY correctedZ correctedDelta".split()
    with (OUT/"comparison.csv").open("w",encoding="utf-8",newline="") as f:
        write=csv.writer(f)
        write.writerow(labels)
        for line in out:
            write.writerow([round(v,4) if isinstance(v,float) else v for v in line])
    groups={}
    for n in (4,6,7,8):
        groups[n]={}
        for kind in ("Large","Small","EMD"):
            part=[t for t in out if t[0]==n and (t[3] in ("Boss","Invader") if kind=="Large" else t[3]==kind)]
            if not part:continue
            block=groups[n][kind]=dict(records=len(part))
            for col in (11,13,15,19):
                d=[r[col] for r in part]
                block[labels[col]]=dict(min=round(min(d),2),max=round(max(d),2),
                    below100=sum(v < -100 for v in d),above100=sum(v>100 for v in d))
            if kind=="Large":
                check(max(abs(t[19]) for t in part)<10,"Large placement")
                print(n,block)
    check(groups[4]["Large"]["unsyncedDelta"]["below100"]==47 and
          groups[8]["Large"]["unsyncedDelta"]["above100"]==11,"Trial no longer reproduces")
    info=dict(note="Vertical distance equals point minus ground. Pair uses stock 06 and 08. EMD and small groups can include air targets and props. No engine snap is simulated.",
              pairSHA256=identity,byArea=groups)
    (OUT/"comparison.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    compare()
