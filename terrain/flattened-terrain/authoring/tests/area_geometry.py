"""Measure archived ground, scene correspondence and retained edges independently."""
from struct import unpack_from

import numpy as np
from area_archives import extra_models
from area_data import (JUMPS, LAYER, MOD, SBC, SDL, RIDGE_DRAWS, check, model, name,
                       packet, read, sbc_geometry, selected, sha, stock, u, vec)
from refined_contacts import sbc_offsets
from seaway_surface import gradients, samples
from steppe_data import h

SLOTS={
    1:[0,1,*range(3,14)],2:[1,2,4,8],3:[2,4,5],4:[5,6,7,10,13,15,30,31],
    5:[0,3,4,5,6],6:[15,17,18,19,20],7:[*range(6,19)],
    8:[*range(4,13),16,17,18,19],9:[2,6,12,0],208:[*range(5,20)],209:[7,8,9,11,12,13,14,15]
}


class Layer:
    def __init__(self,raw):
        self.raw=raw
        self.v,self.f=map(np.asarray,sbc_geometry(raw))
        triangles,_,end=sbc_offsets(raw)
        self.slot=np.frombuffer(raw,dtype="<u2",offset=triangles,count=len(self.f)*16)[9::16].astype(int)
        self.prop=np.frombuffer(raw,dtype="u1",offset=end-32*h(raw,18),count=32*h(raw,18)).reshape(-1,32)
        self.types=self.prop[self.slot,0]
        self.zones=self.prop[self.slot,7]
        self.roles=np.full(len(self.f),-1)
        for j in range(h(raw,16)):
            first,count=unpack_from("<II",raw,124+72*j)
            self.roles[first:first+count]=u(raw,140+j*72)
        check(np.min(self.roles)>=0 and np.all(np.isfinite(self.v)) and
              self.f.min()>=0 and self.f.max()<len(self.v),"Invalid collision")
        self.angle,self.area=gradients(self.v,self.f)

    def sheet(self,s,n):
        code=s*100+n
        if s in (17,18):
            mask=np.isin(self.types,(0,4)) & (self.zones>0)
            if n==2:
                mask&=self.slot!=13
            if code==1803:
                mask&=self.slot!=0
        elif code==1506:
            mask=np.isin(self.types,(0,4)) & (self.zones==1)
        elif s==4:
            mask=np.isin(self.types,(0,4)) & (self.v[self.f[:,0],1]!=(-4500 if n==3 else -2000))
        else:
            mask=np.isin(self.slot,SLOTS.get(code,SLOTS[n]))
            if code in JUMPS:
                mask|=self.types==4
        return np.flatnonzero(mask & (self.area>0) & (self.roles==0))

    def slope(self,indices):
        weight=self.area[indices]
        angle=self.angle[indices]
        return dict(count=len(indices),projected=round(float(weight.sum()),1),
                    mean=round(float(np.average(angle,weights=weight)),4),
                    low=round(100*float(weight[angle<=3].sum()/weight.sum()),3),
                    below10=round(100*float(weight[angle<=10].sum()/weight.sum()),3))

    def heights(self,indices,x,z):
        result=np.full((len(z),len(x)),-np.inf)
        for i,ix,y,_ in samples(self.v,self.v,self.f,x,z,indices):
            result[ix]=np.maximum(result[ix],y)
        return result


def scene(old,new,code,main=True):
    v,f,g,o,r,fg=model(old)
    p,t,group,offset,stride,pg=model(new)
    check(np.isfinite(p).all() and t.min()>=0 and t.max()<len(p),"Scene coordinates")
    check(h(old,8)==h(new,8) and old[u(old,48):u(old,52)]==new[u(new,48):u(new,52)],"Part count or material names")
    src=[];added=[]
    for k in range(h(old,8)):
        i=np.flatnonzero(g==k)
        j=np.flatnonzero(group==k)
        check(len(j)>=len(i),"Lost a visual vertex")
        src.extend(j[:len(i)])
        added.extend(j[len(i):])
    src=np.array(src)
    q=p[src]
    check(len(added)>0 if code in JUMPS and main else len(added)==0,"Unexpected scene growth")
    axes=[0] if code in (503,505) else [1,2] if code%100==10 else [0,2]
    panel=np.isin(g,list(RIDGE_DRAWS)) & (code==503) & main
    check(np.array_equal(q[~panel][:,axes],v[~panel][:,axes]),
          "Change outside permitted axis")
    check(np.array_equal(stride[src],r),"Vertex stride")
    # Recover the original triangle indices after any inserted vertices.
    retained=t[np.isin(t,src).all(1)]
    if panel.any():
        check(len(t)==len(f) and np.array_equal(group,g) and
              np.all(g[t]==pg[:,None]) and np.all(g[f]==fg[:,None]),"Crossed material stream")
        keep=~panel[f[:,0]]
        check(np.array_equal(f[keep],t[~panel[t[:,0]]]),"Unexpected changed faces")
        for idx,n in RIDGE_DRAWS.items():
            check(np.sum(pg==idx)==n, "Panel strip count")
    else:
        check(np.array_equal(src[f],retained),"Changed scene triangles")
    a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    b=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
    mask=(np.linalg.norm(a,axis=1)>.001) & (v[f]!=q[f]).any((1,2))
    mask &= ~panel[f[:,0]]
    check(np.all((a[mask]*b[mask]).sum(1)>0),"Turned scene triangle")
    # Three bounded material joins. Keep all outer walls and all
    # unrelated UVs byte exact. Only V may move on the inner ice strip.
    frost=(g==1)&(v[:,2]>250)&(v[:,2]<3400)&(code==403)&main
    inlet=np.isin(g,[32,39])&(code==1502)&main
    apron=np.zeros(len(g),dtype=bool)
    if main and code in (201,1501):
        groups=(2,3,62,66,68) if code==201 else (0,2,3,5,16)
        x,z=q[:,0],q[:,2]
        margin=np.minimum.reduce([x,3030-x,z+1400,1420-z])
        apron=(margin>0)&(np.abs(q[:,1]-1208.321)<6)&np.isin(g,groups)
        check(apron.sum()==(290 if code==201 else 302),"Apron coverage")
        w=np.clip(margin/360,0,1)
        w=w*w*(3-2*w)
    for j in (16,20):
        old_uv=np.frombuffer(old,'u1')[o[:,None]+np.arange(j,j+4)].copy().view("<f4")[:,0]
        new_uv=np.frombuffer(new,'u1')[offset[src,None]+np.arange(j,j+4)].copy().view("<f4")[:,0]
        if apron.any():
            uv=(.0016*x-.000975*z-5.08) if j==16 else (-.0009*x-.0017*z+3.553)
            target=(1-w)*old_uv+w*uv
            check(np.allclose(new_uv[apron],target[apron],atol=2e-6,rtol=0),"Discontinuous apron UV")
        allowed=panel|apron|inlet|(frost&(j==20))
        check(np.array_equal(old_uv[~allowed].view('u4'),new_uv[~allowed].view('u4')),"Changed source UV")
        check(np.isfinite(new_uv[allowed]).all(),"Invalid surface UV")
        if j==20 and code==403 and main:
            check(frost.sum()==112 and not np.isin(frost[f].sum(1),[1,2]).any() and
                  np.allclose(new_uv[frost],.017+.095*old_uv[frost],atol=2e-7,rtol=0),
                  "Retired inner strip or outer cliff UV mismatch")
    return v,f,q,p,t,added


def side_models(original,files,s,n,a,v,q):
    code=s*100+n
    if not extra_models(code):
        return {}
    key=name(s,n)
    old=selected(original[key],{MOD})
    new=selected(files[key],{MOD})
    # A single world coordinate may be represented in multiple streams.
    targets=dict(zip(map(tuple,v),map(tuple,q)))
    ties={}
    for suffix in extra_models(code):
        leaf=key+"d"+suffix
        p,f,edited,*_=scene(old[leaf],new[leaf],code,False)
        if suffix=="-k01":
            check(new[leaf]==selected(files[name(s)],{MOD})[leaf],"Shared post copy")
            continue
        if code in (1702,1802):
            from area_repairs import dunes_followers
            ties[leaf]=dunes_followers(s,suffix,original,files,p,edited,v,q,a,f)
            continue
        linked=[j for j,pt in enumerate(p) if tuple(pt) in targets]
        check(len(linked)>=10 and all(tuple(edited[i])==targets[tuple(p[i])] for i in linked),"Scenery seam "+leaf)
        ties[leaf]=len(linked)
        targets.update(zip(map(tuple,p),map(tuple,edited)))
    return ties


def floor_match(a,b,s,n,step,mesh):
    # Vertical edits preserve XZ. Measure the same upward-facing visual triangle
    # before and after. A new jump face may replace it as the nearest contact.
    i=a.sheet(s,n);j=b.sheet(s,n)
    if (s,n)==(4,3):
        j=i  # The void moves with the fall trigger. Use original face IDs.
    v,f,q,p,t,added=mesh
    low=a.v[a.f[i]].min((0,1));high=a.v[a.f[i]].max((0,1))
    x=np.arange(low[0]+.47*step,high[0],step)
    z=np.arange(low[2]+.57*step,high[2],step)
    src=a.heights(i,x,z);out=b.heights(j,x,z)
    gap=np.full(src.shape,np.inf);after=gap.copy()
    for k,ix,y,new_y in samples(v,q,f,x,z,np.flatnonzero(gradients(v,f)[0]<55)):
        err=y-src[ix]
        ok=np.abs(err)<np.abs(gap[ix])
        ids=tuple(at[ok] for at in ix)
        gap[ids]=err[ok];after[ids]=new_y[ok]-out[ids]
    if len(added):
        for k,ix,y,_ in samples(p,p,t,x,z,np.flatnonzero(np.isin(t,added).all(1))):
            ok=np.abs(y-out[ix])<np.abs(after[ix])
            ids=tuple(at[ok] for at in ix)
            after[ids]=y[ok]-out[ids]
    core=np.abs(gap)<50
    loss=np.abs(after[core])-np.abs(gap[core])
    missing=int(np.sum(np.isfinite(src)&~np.isfinite(out)))
    metrics=dict(pitch=step,contacts=int(core.sum()),missing=missing,loss35=int((loss>35).sum()),
                 peak=round(float(loss.max()),2),p99=round(float(np.percentile(np.abs(after[core]),99)),2))
    return metrics

def bowl(original,old,new):
    d=selected(original["m17"],{SBC,SDL})
    cap=Layer(d["m17a07d-a-g00-s00"])
    offset=vec(d["m17a07d-s00"],2416)
    check(offset==(-370,0,2310) and len(cap.v)==81 and len(cap.f)==132,"Reference cover")
    cap.v+=offset
    x=np.arange(-2680,1720,25)
    z=np.arange(60,4460,25)
    source=cap.heights(range(len(cap.f)),x,z)
    covered=np.isfinite(source)
    day=source[covered]
    before=old.heights(old.sheet(18,7),x,z)[covered]
    after=new.heights(new.sheet(18,7),x,z)[covered]
    check(np.isfinite(before).all() and np.isfinite(after).all(),"Missing night support")
    delta=np.abs(day-after)
    check(len(delta)>23000 and np.percentile(delta,95)<7 and delta.max()<17,"Day versus night height")
    result=dict(samples=len(delta),p95=round(float(np.percentile(delta,95)),3),
                maximum=round(float(delta.max()),3),largest_lift=round(float(np.max(after-before)),3),
                original_p95=round(float(np.percentile(np.abs(day-before),95)),3))
    check(np.array_equal(old.slot,new.slot) and np.array_equal(old.prop,new.prop),"Bowl tags")
    return result


def width(g,ids,z):
    values=[]
    for face in ids[g.zones[ids]==1]:
        tri=g.v[g.f[face]]
        for a,b in zip(tri,np.roll(tri,1,axis=0)):
            if (a[2]-z)*(b[2]-z)<0:
                values.append(a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]))
    return round(float(np.ptp(values)),2)


def shelf(a,b,mesh,s):
    ia=a.sheet(s,10)
    check(np.array_equal(a.f,b.f) and np.array_equal(a.v[:,1:],b.v[:,1:]),"Changed shelf elevation")
    check(np.all(b.area[ia]>0),"Reversed shelf triangle")
    centers=a.v[a.f[ia]].mean(1)
    corridor=(centers[:,2]>=-880)&(centers[:,2]<2280)&(centers[:,0]>=-3200)&(centers[:,0]<3000)
    factors=[]
    for zone in (3,2,1):
        ids=ia[corridor & (a.zones[ia]==zone)]
        factors.append(round(float(b.area[ids].sum()/a.area[ids].sum()),5))
    check(all(.47<x<.53 for x in factors[:2]) and factors[2]>2,"Shelf area")
    limit=b.angle[ia[a.angle[ia]<22]].max()
    check(limit<23,"Compressed approach")
    x=np.arange(-5600,5600,29)
    z=np.arange(-4300,5150,29)
    height=a.heights(ia,x,z)
    dx=np.zeros(height.shape);gap=np.full(height.shape,np.inf)
    # At each contact interpolate the X move from the original triangles.
    def move(v,q,f,indices):
        displ=v.copy()
        displ[:,1]=q[:,0]-v[:,0]
        yield from samples(v,displ,f,x,z,indices)
    error=dx.copy()
    for i,at,y,h in move(a.v,b.v,a.f,ia):
        ok=np.abs(y-height[at])<.0001
        dx[tuple(t[ok] for t in at)]=h[ok]
    p,f,q=mesh[:3]
    for i,at,y,h in move(p,q,f,np.flatnonzero(gradients(p,f)[0]<55)):
        d=np.abs(y-height[at])
        ok=d<gap[at]
        match=tuple(t[ok] for t in at)
        gap[match]=d[ok]
        error[match]=np.abs(h[ok]-dx[match])
    error=error[gap<45]
    check(error.max()<40 and len(error)>50000,"Horizontal separation")
    return dict(west=factors[0],east=factors[1],basin=factors[2],width_before=width(a,ia,111),
                width_after=width(b,ia,111),new_max_under22=round(float(limit),3),
                x_contacts=len(error),x_max=round(float(error.max()),3),
                x_p99=round(float(np.percentile(error,99)),3))


def slope_lanes(g,s):
    # Traverse the eased transition between the removed shelf and the
    # northwest platform on parallel lines. Exclude independent upper sheets.
    ids=g.sheet(s,4)
    ids=ids[g.zones[ids]==3]
    x=np.arange(1120,1321,40)
    z=np.arange(-860,491,17)
    angles=np.full((len(z),len(x)),np.nan)
    for i,at,_,_ in samples(g.v,g.v,g.f,x,z,ids):
        angles[at]=g.angle[i]
    check(np.isfinite(angles).all() and angles.max()<22,"Ramp traversal grade")
    return [round(float(v),2) for v in angles.max(0)]


def basin(g,indices):
    # The type 123 triangulation is coarser than the primary sand.
    # Sample across its diagonals, including the outer transition.
    axis=np.arange(-12000,12000,20)
    primary=g.heights(indices,axis,axis)
    under=g.heights(np.flatnonzero(g.types==123),axis,axis)
    overlap=np.isfinite(primary)&np.isfinite(under)
    center=overlap&(np.abs(primary+555.9477)<.01)
    gap=under[overlap]-primary[overlap]
    crest=float((under[center]-primary[center]).max())
    check(len(gap)>340000 and center.sum()>150000,"Basin footprint")
    check(gap.min()>-175 and gap.max()<4 and crest<.01 and -51<np.median(gap)<-49,
          "Coarse sand support")
    check(g.angle[indices].max()<30,"Excess rim grade")
    return dict(shared=int(overlap.sum()),level=int(center.sum()),peak=round(crest,3),
                rim_max=round(float(g.angle[indices].max()),3),
                range=[round(float(v),3) for v in (gap.min(),np.median(gap),gap.max())])


def access(a,b,code):
    s,n=divmod(code,100)
    old=a.sheet(s,n)
    result={}
    if s in (17,18):
        check(np.array_equal(a.slot,b.slot) and np.array_equal(a.prop,b.prop) and np.array_equal(a.f,b.f),
              "Unexpected Dunes floor topology")
        if n==2:
            check(b.slope(old)["low"]>52 and a.slope(old)["mean"]>20 and b.slope(old)["mean"]<8,"Dune bed grade")
            result["basin"]=basin(b,old)
        if n==3:
            check(b.slope(old)["low"]>90,"Coastal grade")
        if n==4:
            lower=np.unique(a.f[old[a.zones[old]<=4]])
            check(len(lower)==653 and np.ptp(b.v[lower,1])<.01,"Lower Dunes landing")
            upper=np.unique(a.f[old[a.zones[old]>=5]])
            check(len(upper)==152 and np.ptp(b.v[upper,1])>850,"Lost staggered platforms")
            result["ramp_maxima"]=slope_lanes(b,s)
        if n==5:
            check(b.slope(old)["mean"]<.4*a.slope(old)["mean"],"Nest slope")
    if code in (204,1504,205,1505,207,1507):
        check(b.slope(b.sheet(s,n))["low"]>99.5,"Lower plate / web / two-level floor")
    if code==1502:
        for i in np.flatnonzero(a.slot!=b.slot):
            check(b.types[i]==0,"Dry crossing label")
        check(np.sum(a.slot!=b.slot)==77,"Unexpected inlet")
    if code==1509:
        wet=np.unique(a.f[np.isin(a.slot,[0,1,3,6])])
        check(np.array_equal(a.v[wet],b.v[wet]),"Volcanic bank")
    return result

def jump(edited,mesh,a):
    lip=np.array(a["ledge"])
    base=lip.copy()
    base[:,1]=a["datum"]
    check(lip.shape==(9,3) and abs((lip-base)[:,1].max()-100)<.01 and
          abs(np.linalg.norm(lip[-1]-lip[0])-1022)<5,"Jump dimensions")
    for key in ("g00","g00-shell","w00","w00-shell","model"):
        points=Layer(edited[key]).v if key!="model" else mesh[3]
        rows=[lip,base]
        if key=="model":
            rows=[lip,base-(0,5,0)]
        elif key.startswith("w00"):
            rows=[lip,base-(0,200,0),lip+(0,200,0)]
        for row in (p[1:-1] for p in rows):
            check((np.linalg.norm(points[:,None,:]-row[None,:,:],axis=2).min(0)<.05).all(),
                  "Missing jump station "+key)


def all_rooms(root,reg="JPN",reference=None):
    files,m,positions=packet(root,reg)
    original=stock(reg)
    result={}
    for a in m["areas"]:
        s,n=a["stage"],a["room"]
        key=name(s,n)
        code=s*100+n
        old=read(original,s,n)
        new=read(files,s,n)
        g=Layer(old["g00"])
        h0=Layer(new["g00"])
        try:
            mesh=scene(old["model"],new["model"],code)
            tied=side_models(original,files,s,n,a,mesh[0],mesh[2])
            if code==403:
                check(np.array_equal(g.f,h0.f),"Changed Ice 03 face indices")
            report=dict(old=g.slope(g.sheet(s,n)),new=h0.slope(g.sheet(s,n) if code==403 else h0.sheet(s,n)),
                        vertices=len(mesh[3]),ties=tied,retained=len(a["anchors"]))
            layers={j["name"]:j["sha256"] for j in a["layers"]}
            for t in LAYER:
                check(layers[t]==sha(new[t]),"Layer digest")
                if s==18 and n in (2,4,10):
                    day=selected(files["m17"],{SBC})[name(17,n)+"d-a-"+t]
                    d,e=Layer(day),Layer(new[t])
                    check(np.array_equal(d.v,e.v) and np.array_equal(d.f,e.f),"Day/night disparity "+t)
                if t!="g00":
                    Layer(new[t])
            for rec in a["anchors"]:
                lo,hi=rec["lower"],rec["upper"]
                before=g.v[hi,1]-g.v[lo,1]
                after=h0.v[hi,1]-h0.v[lo,1]
                check(abs(rec["before"]-before)<.01 and abs(rec["after"]-after)<.01 and after>0,"Retained bank height")
                if n==1 or s>=17 and n in (3,4,5,10):
                    check(abs(before-after)<.01,"Retained rise changed")
            report.update(access(g,h0,code))
            if code in JUMPS:
                jump(new,mesh,a)
            else:
                check(a["ledge"] is None,"Unexpected jump")
            if code==403:
                nodes=np.unique(h0.f[g.sheet(4,3)])
                middle=nodes[(h0.v[nodes,2]>=0)&(h0.v[nodes,2]<=3500)]
                check(len(middle)==88 and np.ptp(h0.v[middle,1])<.01 and len(a["anchors"])==8,"Ice centre")
            if code==409:
                values=h0.v[np.unique(h0.f[h0.sheet(4,9)]),1]
                check(values.min()>=a["datum"]-.02 and abs(values.max()-a["datum"]-100)<.02,"Ice pit")
            if code==1508:
                check(a["brightened"]>2000 and a["lightLift"]==12,"Volcanic floor exposure")
            else:
                check(a["lightLift"]==0 and not a["brightened"],"Unrequested exposure")
            if code==1807:
                report["bowl"]=bowl(original,g,h0)
            if n==10:
                report["shelf"]=shelf(g,h0,mesh,s)
            else:
                if reference is None:
                    matches=floor_match(g,h0,s,n,22 if code in (201,1501,208,1508,209,403,409,1704,1804) else 35,mesh)
                else:
                    # All collision and visual coordinates must be identical,
                    # including the material groups. Regional metadata can differ.
                    other=read(packet(root,"JPN")[0],s,n)
                    for t in LAYER:
                        other_g=Layer(other[t]);here=Layer(new[t])
                        check(np.array_equal(here.v,other_g.v) and np.array_equal(here.f,other_g.f),"Regional coordinates "+t)
                    comp=model(other["model"])
                    check(np.array_equal(comp[0],mesh[3]) and np.array_equal(comp[1],mesh[4]),"Regional model")
                    matches=reference[key]["vertical"]
                check(matches["contacts"]>1000 and matches["missing"]==0,"Support coverage")
                check((matches["peak"]<48 and matches["loss35"]<40) if n==1 else
                      (matches["peak"]<40 and matches["loss35"]<5),"Contact outliers "+str(matches))
                report["vertical"]=matches
            if reference is not None:
                check(report==reference[key],"Regional geometry comparison")
            result[key]=report
        except Exception as err:
            raise ValueError(f"{reg} {key}") from err
    check(len(result)==30,"Incomplete geometry set")
    return result
