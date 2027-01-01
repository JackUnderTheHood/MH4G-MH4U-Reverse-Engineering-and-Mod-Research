"""Read-only independent inputs for the m04a03 and m04a09 tests."""
from functools import lru_cache
import json
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

import numpy as np

import placement_audit as pa
from level_items import IPS, selected
from refined_contacts import wall
from steppe_data import h, sbc_geometry, unpack, u, vec
from verify_fields import MOD, SBC
from verify_patch import check, romfs, seams, sha

EXPORT=Path("exports/Seaway-v0.9.0")
REPORT=Path("reports/v090")
TITLE={"JPN":"000400000011D700","USA":"0004000000126300","EUR":"0004000000126100"}
LAYER=("g00","w00","g00-shell","w00-shell","cam")
ANCHOR={3:6,9:3}
ARC=("m04","m04a03","m04a09")
SIS=0x065375d5
SCD=0x6b41a2f9
VOIDS={3:-4500,9:-2000}
MATERIAL={3:{0,1,*range(9,20),*range(24,28)},9:{*range(10),24,25,*range(45,51),54,55,56}}


def data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def pack_dir(folder,reg,mode="Steppe081",target="Azahar"):
    return folder/(target+"-"+mode)/(reg+"-Seaway-"+mode+"-"+target)


def packet(folder,reg,mode="Steppe081",target="Azahar"):
    with ZipFile(str(pack_dir(folder,reg,mode,target))+".zip") as archive:
        return {Path(i.filename).stem:archive.read(i) for i in archive.infolist()}


@lru_cache(3)
def original(reg):
    game=romfs.Game(romfs.DEFAULT,reg.lower())
    prefix="data/" if reg=="JPN" else "loc/data/"
    return {**{n:game.base.get(prefix+n+".arc") for n in ARC},**pa.original(reg)}


def steppe(reg):
    z,=Path("exports/Steppe-Fields-v0.8.1").glob("*Lit04-Azahar-all/"+reg+"-*.zip")
    with ZipFile(z) as archive:
        return {Path(i.filename).stem:archive.read(i) for i in archive.infolist()}


def extract(arcs,n):
    name="m04a0"+str(n)
    code=name+"d"
    shared=selected(arcs["m04"],{SIS,SBC,IPS})
    visual=selected(arcs[name],{MOD,SCD})
    return {**{key:shared[code+"-a-"+key] for key in LAYER},
            "info":shared[code+"-info"],"sites":shared["m04d"],"model":visual[code],"camera":visual.get(code+"-cam")}


def primary(a,n):
    p,t=sbc_geometry(a)
    faces=np.array([i for i,k,q in wall(a) if k in (0,4) and q[0][1]!=VOIDS[n]])
    check(len(faces)==(494 if n==3 else 936),"Unexpected ground count")
    return np.array(p),np.array(t)[faces],faces


def actor_records(arcs):
    for tag in pa.TAGS:
        em=tag=="em_data"
        for name,d in selected(arcs[tag],{pa.EMD if em else pa.QUEST}).items():
            rows=list((pa.monster if em else pa.quest)(name,d,4,(3,9)))
            if rows:
                yield tag,name,d,rows


def exits(info):
    outgoing,incoming=seams.read_info(info)
    records=[]
    for j,(peer,tag,p) in enumerate(outgoing):
        at=60+28*j
        check(vec(info,at+4)==p and (info[at+17],info[at+16])==(peer,tag),"Exit table")
        radius,height=unpack_from("<ff",info,at+20)
        entry=next((pos for k,k2,pos in incoming if (peer,tag)==(k,k2)),None)
        records.append((peer,tag,p,entry,radius,height/2))
    return records


def mouth(peer,n,p,entry,radius,ground):
    """Solve the threshold in XZ. Derive falls from actual wall 125 stations."""
    if n==3 and peer in (1,2):
        rim=[v for _,a,t in wall(ground["w00"]) if a==125 for v in t if (v[2]>5000)==(peer==1)]
        g,t,_=primary(ground["g00"],n)
        index=0 if peer==1 else 2
        points=[v for v in g[np.unique(t)] if np.linalg.norm(v-np.array(rim),axis=1).min()<.1]
        return min(points,key=lambda v:abs(v[index]-p[index])),None
    fwd=np.subtract(p,entry)
    fwd[1]=0
    fwd/=np.linalg.norm(fwd)
    return p-fwd*radius,fwd


def model(m):
    vs=[];faces=[];groups=[];offset=[];strides=[];fv=[]
    for j in range(h(m,8)):
        rec=u(m,52)+48*j
        count=h(m,rec+2);stride=m[rec+10];start=len(vs);base=u(m,rec+12)
        pos=u(m,56)+u(m,rec+16)+base*stride
        for k in range(count):
            adr=pos+k*stride;vs.append(vec(m,adr));groups.append(j);offset.append(adr);strides.append(stride)
        strip=unpack(m,u(m,60)+2*u(m,rec+24),str(u(m,rec+28))+'H')
        for k in range(2,len(strip)):
            ids=tuple(i-base+start for i in strip[k-2:k+1])
            if len(set(ids))==3:faces.append(ids if k%2==0 else ids[::-1]);fv.append(j)
    return tuple(np.array(x) for x in (vs,faces,groups,offset,strides,fv))
def sy(q,p,t,fill=np.nan):
    q=np.array(q)
    y=np.full(len(q),float(fill))
    for tri in np.array(p)[np.array(t)]:
        aa=np.where((q[:,0]>=tri[:,0].min()-.02)&(q[:,0]<=tri[:,0].max()+.02)&(q[:,2]>=tri[:,2].min()-.02)&(q[:,2]<=tri[:,2].max()+.02))[0]
        if not len(aa):continue
        a,b,c=tri
        x1,h1,z1=b-a;x2,h2,z2=c-a
        det=x1*z2-x2*z1
        if abs(det)<1e-3:continue
        x,h0,z=(q[aa]-a).T
        w1=(z2*x-x2*z)/det;w2=(x1*z-z1*x)/det
        m=(w1>=-1e-5)&(w2>=-1e-5)&(w1+w2<=1.00001)
        y[aa[m]]=np.fmax(y[aa[m]],(a[1]+w1*h1+w2*h2)[m])
    return y
