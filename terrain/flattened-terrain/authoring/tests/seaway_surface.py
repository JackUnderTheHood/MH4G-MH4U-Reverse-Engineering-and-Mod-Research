"""Independent common-footprint sampling of the visible bed and g00."""
from math import atan2, degrees
import numpy as np
from seaway_data import MATERIAL, exits, model, primary, sbc_geometry
from verify_patch import check


def samples(v,edited,faces,x,z,mask):
    # Keep the same primitive in the two versions. Select with stock
    # heights, never with the size or sign of the edited clearance.
    for index in mask:
        ids=faces[index]
        p=v[ids]
        lo=p.min(0);hi=p.max(0)
        m,n=np.searchsorted(x,[lo[0],hi[0]],side="left")
        i,j=np.searchsorted(z,[lo[2],hi[2]],side="left")
        if n==m or i==j:
            continue
        a,b,c=p
        r=b-a;s=c-a
        det=r[0]*s[2]-r[2]*s[0]
        if det>=-1e-5:
            continue
        dx=x[m:n][None,:]-a[0];dz=z[i:j][:,None]-a[2]
        u=(dx*s[2]-dz*s[0])/det;w=(dz*r[0]-dx*r[2])/det
        row,col=np.nonzero((u>=0)&(w>=0)&(u+w<=1))
        if not len(row):
            continue
        weights=np.array([1-u[row,col]-w[row,col],u[row,col],w[row,col]])
        v0=v[ids,1]@weights;v1=edited[ids,1]@weights
        yield index,(row+i,col+m),v0,v1


def gradients(v,faces):
    a,b,c=v[faces].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    return np.degrees(np.arctan2(np.hypot(normal[:,0],normal[:,2]),normal[:,1])),normal[:,1]/2


def summarize(v0,v1):
    return dict(original=round(float(v0),4),edited=round(float(v1),4))


def analyze(n,a,b,step=35,detail=False):
    g,t,_=primary(a["g00"],n)
    new=np.array(sbc_geometry(b["g00"])[0])
    low=g[t].min((0,1));high=g[t].max((0,1))
    x=np.arange(low[0]+.47*step,high[0],step)
    z=np.arange(low[2]+.57*step,high[2],step)
    shape=(len(z),len(x))
    source=np.full(shape,-np.inf);dest=source.copy()
    id_map=np.full(shape,-1)
    for i,idx,old,y in samples(g,new,t,x,z,range(len(t))):
        updates=old>source[idx]
        selected=tuple(part[updates] for part in idx)
        source[selected]=old[updates];dest[selected]=y[updates];id_map[selected]=i
    ori,area=gradients(g,t);end,_=gradients(new,t)
    v,f,_,_,_,part=model(a["model"])
    u=model(b["model"])[0]
    slope,_=gradients(v,f)
    distance=np.full(shape,np.inf);updated=distance.copy()
    model_id=id_map.copy()
    ids=np.flatnonzero(np.isin(part,list(MATERIAL[n]))&(slope<55))
    for i,idx,old,y in samples(v,u,f,x,z,ids):
        so=old-source[idx]
        close=np.abs(so)<np.abs(distance[idx])
        selected=tuple(part[close] for part in idx)
        distance[selected]=so[close]
        updated[selected]=y[close]-dest[selected]
        model_id[selected]=i
    core=np.abs(distance)<50
    for peer,_,point,_,radius,_ in exits(a["info"]):
        if n==3 and peer<=2:
            continue
        core&=((x[None,:]-point[0])**2+(z[:,None]-point[2])**2>radius**2)
    original_gap=distance[core];new_gap=updated[core]
    face=id_map[core]
    check(len(face)>10000 and min(face)>=0,"Insufficient common ground coverage")
    gap90=np.percentile(abs(original_gap),90),np.percentile(abs(new_gap),90)
    if detail:
        row,col=np.nonzero(core)
        loss=abs(new_gap)-abs(original_gap)
        k=np.argsort(-loss)[:5]
        print("Largest increases",[(round(x[col[i]]),round(z[row[i]]),int(model_id[row[i],col[i]]),
                                    round(original_gap[i],2),round(new_gap[i],2)) for i in k])
        print("Over 35 worse",int((loss>35).sum()),"max gap",abs(new_gap).max())
    return dict(samplingStep=step,commonFloorPoints=len(face),
        allSupportAreaWithin10=summarize(*[100*area[v<=10].sum()/area.sum() for v in (ori,end)]),
        sampleWithin10=summarize(*[100*np.mean(v[face]<=10) for v in (ori,end)]),
        sampleWithin3=summarize(*[100*np.mean(v[face]<=3) for v in (ori,end)]),
        sampleLevel=summarize(*[100*np.mean(v[face]<.01) for v in (ori,end)]),
        medianGap=summarize(np.median(abs(original_gap)),np.median(abs(new_gap))),
        gap90=summarize(*gap90),gap99=summarize(*[np.percentile(abs(v),99) for v in (original_gap,new_gap)]),
        maximumGap=summarize(abs(original_gap).max(),abs(new_gap).max()),
        absoluteGapIncreasedByOver35=int(np.sum(abs(new_gap)-abs(original_gap)>35)))


def compare_shell(a,b,n,bed):
    """Check a vertex-only projection against the fitted coarse support.

    Use a regular survey offset from all sixteen quadrature points. Retain
    the locked entry faces and the two out-of-footprint edge samples.
    """
    from seaway_data import seams, sy
    ps,ts=sbc_geometry(a["g00-shell"])
    base=np.array(ps);faces=np.array(ts)
    fitted=np.array(sbc_geometry(b["g00-shell"])[0])
    seed=fitted.copy()
    inside=np.isfinite(sy(base,bed.old,bed.faces))
    check(int((~inside).sum())==(0 if n==3 else 2),"Shell border control")
    for i in np.flatnonzero(inside):
        seed[i,1]=bed.at(base[i])[1]
    for _,_,p in seams.read_info(a["info"])[1]:
        for f in faces:
            tri=base[f]
            v,w=(tri[1:]-tri[0])[:,::2]
            u,t=np.linalg.solve(np.column_stack((v,w)),(p-tri[0])[::2])
            if min(u,t,1-u-t)>=-.00002:
                seed[f,1]=bed.reference
    changed=np.flatnonzero(abs(seed[:,1]-fitted[:,1])>.01)
    check(len(changed)==(7 if n==3 else 24),"Coarse shell adjustment count")
    check(np.max(abs(seed[:,1]-fitted[:,1]))<54,"Excessive shell correction")
    bound=set(map(tuple,model(a["model"])[0]))
    for key in ("g00","w00","w00-shell","cam"):
        bound.update(sbc_geometry(a[key])[0])
    check(all(ps[i] not in bound for i in changed),"Shared shell corner moved")
    lo=base.min(0);hi=base.max(0)
    x=np.arange(lo[0]+12.9,hi[0],31.)
    z=np.arange(lo[2]+21.1,hi[2],31.)
    shape=(len(z),len(x))
    before=np.full(shape,-np.inf)
    after=before.copy()
    for _,idx,h0,h1 in samples(bed.old,bed.new,bed.faces,x,z,range(len(bed.faces))):
        keep=h0>before[idx]
        pos=tuple(k[keep] for k in idx)
        before[pos]=h0[keep];after[pos]=h1[keep]
    errors=[]
    for _,idx,h0,h1 in samples(seed,fitted,faces,x,z,range(len(faces))):
        m=np.isfinite(after[idx])
        errors.append(np.array([h0[m]-after[idx][m],h1[m]-after[idx][m]]))
    box=np.hstack(errors)
    check(box.shape[1]>24000,"Insufficient coarse overlap")
    rms=np.mean(box**2,axis=1)**.5
    peak=abs(box).max(1)
    check(rms[1]<rms[0]*.85 and peak[1]<peak[0],"Coarse fit regression")
    def pair(v):
        return dict(projection=round(float(v[0]),4),fitted=round(float(v[1]),4))
    return dict(step=31,comparisons=box.shape[1],corners=len(changed),rms=pair(rms),peak=pair(peak))
