"""Check the Ancestral Steppe ford using only local assets and isolated CPU calls."""
from collections import Counter
from itertools import combinations
from struct import pack,unpack_from
import numpy as np

from area_data import layout,check,sha,SBC,SDL,MOD,model,vec,u
from area_geometry import Layer
from crossing_contacts import change,road,vectors
from native_floor import Ground,STAGE,REG,OUT,STACK,POINT,MGR
from native_mount_grip import PROFILES,QUERY_SPANS
from seaway_surface import samples
from verify_overlap import area,common,clip
from verify_patch import h
from steppe_data import parts

POLY=np.array([[-648,-210],[1840,-2235],[2638,-1760],[2620,-1250],
               [2000,-310],[815,872],[200,815],[-625,160]],float)
KEYS=('g00','g00-shell','cam','w00','w00-shell')
ACTIVE={'g00':69,'g00-shell':41,'cam':4,'w00':250,'w00-shell':150}
CONTROLS=((1911.23,-1369.30),(1186.03,-803.95),(1011.19,-1190.40),(1234.6,-476.20),
          (2000,-1500),(600,-200),(2100,-1710),(220,175),(647,-1202),(1950,-570))


def raw(d,k,t,path='m01'):
    r=d[path]
    a,=[v for (n,kd),v in layout.archive_members(r).items()
        if n.endswith('\\'+k) and 'm01a04' in n and kd==t]
    return layout.read_member(r,a)


def layer(d,key):
    return Layer(raw(d,'m01a04d-a-'+key,SBC))


def inside(x,z,margin=0.):
    value=np.ones_like(x,bool)
    for (a,b),(c,d) in zip(POLY,np.roll(POLY,-1,0)):
        value &= (c-a)*(z-b)-(d-b)*(x-a)> -margin*np.hypot(c-a,d-b)
    return value


def fixed(l):
    mid=l.v[l.f].mean(1)
    return np.flatnonzero(inside(mid[:,0],mid[:,2])&(l.roles==0)&
                          (l.v[l.f,1]==-200).all(1)&(l.area>0))


def highest(v,f,ids,x,z):
    top=np.full((len(z),len(x)),-np.inf)
    face=np.full(top.shape,-1,int)
    for i,ix,y,_ in samples(v,v,f,x,z,ids):
        face[ix]=np.where(y>top[ix],i,face[ix])
        top[ix]=np.maximum(top[ix],y)
    return top,face


def marker(d,key):
    m=layer(d,key)
    r=m.roles!=0
    q=m.v[m.f[r]]
    check(len(q)==(4 if key in ('g00','cam') else 8) and
          np.all(m.area[r]==0.) and np.all(q[:,:,0]<=-4416) and
          np.all(q[:,:,2]<=-5248) and np.all(q[:,:,1]<=-1316),'Off-map markers')
    # Include the full AABB of each active face. Exclude only the distant
    # bottom catch sheet on the primary ground.
    active=m.v[m.f[~r]]
    active=active[active[:,:,1].max(1)>-4000][:,:,[0,2]]
    dist=np.maximum(0,np.maximum(active.min(1)-[-4416,-5248],[-4480,-5312]-active.max(1)))
    nearest=float(np.linalg.norm(dist,axis=1).min())
    check(nearest>2900,'Switch overlaps active room')
    check(all(n==2 and nv==4 and nl==2 for _,_,nl,_,n,_,nv,role in parts(m.raw) if role),
          'Non-empty native role layout')
    return dict(markerTriangles=len(q),minimumInactiveSeparation=round(nearest,3))


def controller(assets,src,index):
    events={}
    shift=None
    for prefix in ('k','e'):
        name='m01a04d-'+prefix+'0'+str(index)
        before=raw(src,name,SDL,'m01a04')
        after=raw(assets,name,SDL,'m01a04')
        if prefix=='k':
            check(after==raw(assets,name,SDL),'Duplicated controller')
        copy=bytearray(before)
        moved=0
        for label,kind,words in vectors(before):
            if label not in ('mBasePos','mCameraCheckPos','mKowareSeReqPos','KowareEftPos'):
                continue
            check(kind==0x1407,'Invalid position keys')
            for frame,at in words:
                pos=np.array(vec(before,at))
                seen=vec(after,at)
                if label=='mBasePos':
                    origin=np.array(seen)
                    shift=origin-pos
                    check(tuple(shift)==((-6448,-6000,-3780) if index==0 else (-5048,-6000,-5080)),
                          'Wrong origin')
                check(pack('<3f',*(pos+shift))==after[at:at+12] and seen[1]<-5900,'Position mismatch')
                copy[at:at+12]=after[at:at+12]
                if label=='KowareEftPos':events.setdefault(prefix,[]).append(seen)
                moved+=1
        check(copy==after and moved==(7 if prefix=='k' else 3),'Unexpected script changes')
    check(events['k']==events['e'],'Detached effects')
    name='k0%dm00'%index
    data=raw(assets,name,MOD)
    check(data==raw(assets,name,MOD,'m01a04')==raw(src,name,MOD),'Model identity')
    p=model(data)[0]+origin
    check(p[:,1].max() < -5000 and origin[1]+650 < -5000,'Former model above catch')
    return dict(origin=origin.tolist(),maxModelY=float(p[:,1].max()),maxRadiusY=float(origin[1]+650),
                positions=10,duplicateEffects=len(events['e']))


def cpu(d,reg,mask):
    c=Ground(reg)
    c.w(STAGE+0xc8c,1)
    c.w(STAGE+0xc90,4)
    c.load(d,4,mask in (16,32))
    c.w(REG+16,mask)
    return c


def states(blob):
    ids=sorted(row[-1] for row in parts(blob) if row[-1])
    for n in range(len(ids)+1):
        for choice in combinations(ids,n):
            yield list(choice)


def floor_replay(region,key,old,new,c):
    shell=key=='g00-shell'
    offset=100 if shell else 0
    mid=old.v[old.f].mean(1)
    retired=(old.roles!=0)|(inside(mid[:,0],mid[:,2])&(old.v[old.f,1].max(1)>-200))
    check(retired.sum()==ACTIVE[key]+24 and inside(mid[retired,0],mid[retired,2]).all(),'Old coverage')
    before=cpu(old.raw,region,16 if shell else 1)
    found=0
    for (x,_,z) in mid[retired]:
        hit,y=before.probe((x,1500-offset,z),0,False)
        if hit and y>-199:found+=1
    check(found>=20,'Old release did not discriminate the high bridge')
    tri=new.v[new.f[fixed(new)]]
    probes=sorted(set(tuple(q) for q in [*CONTROLS,*mid[retired][:,[0,2]],*tri.mean(1)[:,[0,2]]]))
    edges=(tri+np.roll(tri,-1,1))/2
    seams=np.unique(np.concatenate([edges,tri],axis=0).reshape(-1,3)[:,[0,2]],axis=0)
    peak=0
    counts=Counter()
    for roles in states(new.raw):
        change(c,new.raw,roles)
        def query(x,z,y,mask=0,actor=False):
            nonlocal peak
            ok,height=c.probe((x,y-offset,z),mask,actor)
            if y<-200:
                check(not ok,f'{key} {roles} ghost contact at {x},{z} returned {height}')
                counts['belowMiss']+=1
            else:
                check(ok and abs(height+200)<=.01,f'{key} {roles} {mask} {x},{z} returned {ok} {height}')
                peak=max(peak,abs(height+200))
                counts['callerHit' if actor else 'bedHit']+=1
        for x,z in probes:
            query(x,z,1500)
            query(x,z,-215)
        for x,z in CONTROLS:
            for mask in (0,1,4,128):
                query(x,z,-160,mask)
            if shell:
                for mask in (0,128):
                    query(x,z,-200,mask,True)
        # Also hit every tessellation seam, including the outer edge.
        if not roles or len(roles)==(4 if shell else 2):
            for x,z in seams:query(x,z,-160)
        counts['states']+=1
    change(c,new.raw,[1,3])
    return dict(counts=counts,highControls=found,points=len(probes),seams=len(seams),worstHeightError=peak)


def cast(c,region,pt,direction,mask):
    c.w(POINT,pack('<4f3f',*(pt+direction),0,*(pt-direction)))
    c.w(STACK,pack('<6I',OUT+64,OUT+80,OUT,mask,0,0))
    c.w(OUT,bytes(128))
    hit=c.run(QUERY_SPANS['segment_b'][PROFILES[region][-1]],[MGR,POINT,POINT+16,4])
    return hit,c.get(OUT+16,1)[0],c.word(OUT+8)


def wall_replay(region,key,old,new):
    mask=32 if key.endswith('shell') else 2
    before,after=(cpu(l.raw,region,mask) for l in (old,new))
    def identity(l,i):
        return (int(l.slot[i]),l.v[l.f[i]].tobytes())
    surviving=Counter(identity(new,i) for i in np.flatnonzero(new.roles==0))
    removed=[]
    for i in np.flatnonzero(old.roles==0):
        k=identity(old,i)
        if surviving[k]:surviving[k]-=1
        else:removed.append(i)
    check(len(removed)==56 and not any(surviving.values()),'Unrelated walls changed')
    retired=removed+np.flatnonzero(old.roles!=0).tolist()
    check(len(retired)==56+ACTIVE[key],'Expected switch faces')
    points=[]
    for i in retired:
        a,b,c=old.v[old.f[i]]
        p=(a+b+c)/3
        n=np.cross(b-a,c-a)
        n/=np.linalg.norm(n)
        check(inside(p[0],p[2],.1),'Removed unrelated wall')
        for side in (-3,3):
            points.append((p,n*side))
    controls=sum(bool(cast(before,region,p,r,mask)[0]) for p,r in points)
    check(controls>0,'Wall replay negative control')
    trials=0
    for roles in states(new.raw):
        change(after,new.raw,roles)
        for p,r in points:
            hit=cast(after,region,p,r,mask)
            check(not hit[0],f'{key} retired {roles} {p} {hit}')
            trials+=1
    return dict(removedStatic=56,removedSwitch=ACTIVE[key],states=16,
                previousHits=controls,directedMisses=trials,survivingStatic=int(np.sum(new.roles==0)))


def geometry(assets,old,src):
    x,z=np.arange(-650,2643,10),np.arange(-2240,882,10)
    mask=inside(*np.meshgrid(x,z))
    check(mask.sum()==53737,'Sampling footprint changed')
    common_grid=None
    for key in KEYS[:3]:
        body=layer(assets,key)
        ids=fixed(body)
        check(len(ids)==136 and np.all(body.types[ids]==0),'Flat topology or action tags')
        tri=body.v[body.f[ids]]
        normalized=sorted([tuple(map(tuple,t)) for t in tri])
        if common_grid is None:common_grid=normalized
        else:check(common_grid==normalized,'Ground and camera footprint mismatch')
        check(abs(body.area[ids].sum()-area(list(POLY)))<.05 and
              inside(tri[:,:,0],tri[:,:,2],.002).all(),'Flat coverage')
        # Check geometric area as well as the discrete walk samples.
        boxes=tri[:,:,[0,2]]
        hi,lo=boxes.max(1),boxes.min(1)
        overlap=0.
        for a,b in combinations(range(len(tri)),2):
            if np.all(hi[a]>lo[b]) and np.all(hi[b]>lo[a]):
                overlap+=area(common(tri[a],tri[b]))
        check(overlap<.1,'Overlapping sheets '+str(overlap))
        y,faces=highest(body.v,body.f,np.flatnonzero(body.roles==0),x,z)
        check(np.max(abs(y[mask]+200))<.00001 and np.isin(faces[mask],ids).all(),'Uncovered or raised contact')
        if key=='cam':continue
        wet=mask & (body.prop[body.slot[faces],4]==6)
        if key=='g00':
            water=wet
            base=layer(src,key)
            _,ref=highest(base.v,base.f,np.flatnonzero(base.roles==0),x,z)
            check(np.array_equal(wet,mask & (base.prop[base.slot[ref],4]==6)),'Changed native wet footprint')
        else:check(np.array_equal(wet,water),'Shell wet footprint')
    for key in KEYS[3:]:
        m=layer(assets,key)
        for i in np.flatnonzero(m.v[m.f,1].max(1)>-200.01):
            # Include vertical and zero-area XZ faces using half-plane clipping.
            segment=list(map(tuple,m.v[m.f[i]][:,[0,2]]))
            for a,b in zip(POLY,np.roll(POLY,-1,0)):
                segment=clip(segment,lambda x,z:(b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(x-a[0]))
                if not segment:break
            check(not segment,'Wall enters the playable ford')
    def visual(d):
        return raw(d,'m01a04d',MOD,'m01a04')
    before,after=visual(old),visual(assets)
    p,f,g,o,r,fg=model(after)
    q,t,k,a,b,kg=model(before)
    check((len(f),len(t))==(9449,9863) and (len(p),len(q))==(12030,12386),'Main room topology')
    check(np.array_equal(np.bincount(kg)-np.bincount(fg),
                         np.bincount([32]*270+[35]*24+[68]*120,minlength=80)),'Unintended visual removal')
    for j in range(h(after,8)):
        ids,prev=np.flatnonzero(g==j),np.flatnonzero(k==j)
        if j in (32,35,68):
            n=int(np.sum(model(visual(src))[2]==j))
            prev=np.r_[prev[:n],prev[len(prev)-len(ids)+n:]]
        check(np.array_equal(p[ids],q[prev]),'Unexpected scenery displacement')
        if j in (6,7,8):
            check(all(after[o[i]:o[i]+r[i]]==before[a[jj]:a[jj]+b[jj]] for i,jj in zip(ids,prev))
                  and np.array_equal(t[kg==j],f[fg==j]),'Stream or waterfall geometry/UV/color')
    height,_=highest(p,f,np.flatnonzero(fg!=6),x,z)
    flow,_=highest(p,f,np.flatnonzero(fg==6),x,z)
    wet_visual=mask & np.isfinite(flow)
    check(np.sum(wet_visual)==4837 and np.max(abs(height[mask]+200))<3.,'Scene-bed coverage')
    check(np.max(np.abs(flow[wet_visual]-height[wet_visual]))<.001,'Buried water or bank')
    check(len(f[fg==6])==87 and len(p[g==6])==69,'Stream detail')
    return dict(identicalStaticFloorFaces=len(common_grid),area=area(list(POLY)),samples=int(mask.sum()),
                streamVertices=69,streamFaces=87,wetSamples=int(water.sum()),visualStreamSamples=int(wet_visual.sum()),
                maxSceneBedError=round(float(np.max(abs(height[mask]+200))),6),
                modelTriangles=[len(t),len(f)],modelVertices=[len(q),len(p)])


def validate(reg,old,new,src):
    scene=geometry(new,old,src)
    out=dict(geometry=scene,controllers=[controller(new,src,k) for k in (0,1)],layers={})
    floors=[]
    for key in KEYS:
        a,b=layer(old,key),layer(new,key)
        proof=marker(new,key)
        proof.update(before=sha(a.raw),after=sha(b.raw),triangles=[len(a.f),len(b.f)])
        check(np.array_equal(a.prop,b.prop),'Changed attributes')
        check([t[-1] for t in parts(a.raw)]==[t[-1] for t in parts(b.raw)],'Changed switch slots')
        if key.startswith('w'):
            proof['segments']=wall_replay(reg,key,a,b)
        else:
            c=cpu(b.raw,reg,16 if key.endswith('shell') else 1)
            proof['floor']=floor_replay(reg,key,a,b,c)
            floors.append(c)
        out['layers'][key]=proof
    out['road02']=road(*floors[:2])
    return out
