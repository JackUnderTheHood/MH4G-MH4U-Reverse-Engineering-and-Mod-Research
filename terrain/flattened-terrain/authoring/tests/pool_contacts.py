"""Independent geometry, isolated ARM queries and placement checks for Sunken Hollow 09."""
from collections import Counter, defaultdict
from struct import pack, unpack_from
from itertools import product

import numpy as np

from area_data import check, read, sha, model, selected, MOD, LAYER, vec, u, items
from area_geometry import Layer
from native_floor import Ground, STAGE, REG, MGR, POINT, STACK, OUT
from native_mount_grip import QUERY_SPANS, PROFILES
from refined_contacts import sbc_offsets
from seaway_data import sy
from verify_patch import h

BED = float(np.float32(52.90818786621094))
TOL = .005
GROUNDS = ('g00','g00-shell')
WALLS = ('w00','w00-shell')
BANDS = (4,6,247)


def walk(l, shell=False):
    slots = (0,1,2,4,7,8) if shell else (7,8,9,11,12,13,14,15)
    return (l.roles == 0) & (l.area > 0) & np.isin(l.slot,slots)


def banks(l):
    """Pair the old shore by XZ, including distinct vertex IDs at a cliff."""
    edges=defaultdict(list)
    for i in np.flatnonzero(walk(l)):
        t=l.f[i]
        for j,v in enumerate(t):
            a,b=l.v[[v,t[(j+1)%3]]]
            key=tuple(sorted((tuple(a[::2]),tuple(b[::2]))))
            edges[key].append((int(l.zones[i]),i,a,b))
    for pairs in edges.values():
        if len(pairs)!=2 or (pairs[0][0]==1)==(pairs[1][0]==1):
            continue
        wet,dry=sorted(pairs,key=lambda r:r[0])
        p,q=wet[2],wet[3]
        t=l.v[l.f[wet[1]]].mean(0)
        side=q-p
        n=np.array([-side[2],0,side[0]])
        n/=np.linalg.norm(n)
        if np.dot(t-p,n)>0:
            n=-n
        yield (p,q,n,dry[0])


def cpu(region,d,layer):
    c=Ground(region)
    c.w(STAGE+0xc8c,2)
    c.w(STAGE+0xc90,9)
    c.load(d,9,layer.endswith('shell') and layer.startswith('g'))
    c.w(REG+16,{'g00':1,'w00':2,'g00-shell':16,'w00-shell':32}[layer])
    return c


def hit(c,p,mask=0,dy=80):
    x,_,z=p
    return c.probe((x,BED+dy-(100 if c.shell else 0),z),mask,False)


def trace(c,region,p,q,mask):
    c.w(POINT,pack('<4f3f',*p,0,*q))
    c.w(STACK,pack('<6I',OUT+64,OUT+80,OUT,mask,0,0))
    c.w(OUT,bytes(128))
    result=c.run(QUERY_SPANS['segment_b'][PROFILES[region][-1]],[MGR,POINT,POINT+16,9])
    return int(result),c.get(OUT+16,1)[0],c.word(OUT+8)


def check_links(l):
    """Read every link, part, broad-phase cell and bounding box independently."""
    raw=l.raw
    fa,va,grid=sbc_offsets(raw)
    parts=h(raw,16)
    low=144 if parts==1 else 72+72*parts
    linked=0
    cells=0
    for part in range(parts):
        start,nl,base,nf,vi,nv,role=unpack_from('<7I',raw,116+part*72)
        links=np.frombuffer(raw,dtype='<u2',offset=low+start*10,count=5*nl).reshape(-1,5).astype(int)
        check(sorted(int(j) for t in links for j in t[:2] if j!=65535)==list(range(nf)),'Link permutation')
        x,z=unpack_from('<HH',raw,grid+40)
        pool=grid+46+8*x*z+4
        nc=u(raw,pool-4)
        indices=np.frombuffer(raw,dtype='<u2',offset=pool,count=nc)
        check(set(indices.tolist())==set(range(nl)),'Unindexed links')
        ranges=np.frombuffer(raw,dtype='<u4',offset=grid+46,count=2*x*z).reshape(-1,2)
        check(np.array_equal(np.sort(np.concatenate([np.arange(int(b),int(b+a)) for a,b in ranges if a])),np.arange(nc)),'Cell ranges')
        boxes=pool+nc*2
        for i,(a,b,_,_,s) in enumerate(links):
            idx=[base+a]+([base+b] if b!=65535 else [])
            check(np.all(l.slot[idx]==s) and np.all(l.roles[idx]==role),'Face property or role')
            pos=boxes+28*i
            check(u(raw,pos+12)==i,'Link id')
            v=l.v[l.f[idx]].reshape(-1,3)
            check(np.all(v.min(0)>=np.array(vec(raw,pos))-.01) and
                  np.all(v.max(0)<=np.array(vec(raw,pos+16))+.01),'Undersized link box '+str((part,i)))
        linked+=nl
        cells+=int(nc)
        grid=boxes+28*nl
    check(fa==low+linked*10 and va==fa+len(l.f)*32,'SBC sizes')
    return dict(vertices=len(l.v),faces=len(l.f),links=linked,cellReferences=cells)


def compare_ground(a,b,shell):
    check(np.array_equal(a.prop,b.prop),'Material table')
    kept=np.ones(len(a.f),bool)
    if not shell:
        # The discarded helpers cover the wet strip and the two low approaches.
        helper=(a.types==122)&(a.v[a.f,1].max(1)<BED+.001)
        check(Counter(a.slot[helper].tolist())=={3:50,4:43,5:44,6:52},'Unrelated helpers')
        kept&=~helper
    check(np.array_equal(a.f[kept],b.f),'Walking topology')
    moved=np.linalg.norm(b.v[:,::2]-a.v[:,::2],axis=1)
    wet=np.unique(b.f[b.slot==(7 if shell else 13)])
    check(np.count_nonzero(moved)==53 and moved.max()<.063 and
          set(np.flatnonzero(moved))<=set(wet),'Unexpected horizontal movement')
    src=a.slot[kept]
    changed=src!=b.slot
    expected={(0,8):50,(1,4):44,(2,7):93} if shell else {(7,11):44,(8,13):93,(9,14):50}
    check(Counter(zip(src[changed].tolist(),b.slot[changed].tolist()))==expected,'Shoreline type remap')
    check(np.array_equal(a.prop[src,1:],b.prop[b.slot,1:]),'Non-type surface data')
    ids=walk(b,shell)
    check(np.all(b.v[b.f[ids],1]>=BED-TOL) and
          np.all(np.abs(b.v[b.f[changed],1]-BED)<TOL),'Uneven shore')
    old=a.v[:,1]
    high=np.unique(a.f[walk(a,shell) & (a.v[a.f,1].min(1)>BED+.001)])
    check(len(high)>0 and np.array_equal(a.v[high],b.v[high]),'Raised terraces')
    delta=b.v[:,1]-a.v[:,1]
    marker=np.unique(b.f[b.slot==(3 if shell else 1)])
    check(np.all(delta>=0) and np.count_nonzero(delta[marker])==60 and
          np.count_nonzero(np.abs(b.v[marker,1]-BED-18.6)<TOL)==57,'Water contact separation')
    if shell:
        check(np.count_nonzero(delta[marker]==0)==24,'Distant shell markers')
    else:
        q=a.v[a.f].mean(1)
        check(np.max(np.abs(q[walk(a)&(a.zones==1),1]))<20,'Water selection')
    return dict(before=check_links(a),after=check_links(b),flatProperties=int(changed.sum()),
                wetEdgeCopies=int(np.count_nonzero(moved)),maxEdgeOverlap=float(moved.max()),
                movedHeight=int(np.count_nonzero(delta)),protectedHighVertices=len(high))


def walls(a,b):
    check(np.array_equal(a.v,b.v) and np.array_equal(a.prop,b.prop),'Wall vertices or materials')
    seen=Counter((int(s),int(r),tuple(f)) for s,r,f in zip(b.slot,b.roles,b.f))
    removed=[]
    for i,(s,r,f) in enumerate(zip(a.slot,a.roles,a.f)):
        key=int(s),int(r),tuple(f)
        if seen[key]:
            seen[key]-=1
        else:
            removed.append(i)
    check(not any(seen.values()) and len(removed)==96,'Wall set')
    tri=a.v[a.f[removed]]
    check(np.all(np.isin(a.types[removed],BANDS)) and not a.roles[removed].any(),'Wrong wall role')
    check(np.sum(tri[:,:,2].max(1)<-470)==56 and np.sum(tri[:,:,2].min(1)>221)==40 and
          tri[:,:,0].min()>=-1050 and tri[:,:,0].max()<=1302,'Pond extents')
    return dict(before=check_links(a),after=check_links(b),removedByType={str(k):v for k,v in Counter(a.types[removed].tolist()).items()}),tri


def floor_test(region,key,primary,a,b):
    shell=key.endswith('shell')
    curves=list(banks(primary))
    check(len(curves)==54 and Counter(t[3] for t in curves)=={2:26,3:28},'Shore edges')
    controls=cpu(region,a.raw,key)
    target=cpu(region,b.raw,key)
    geom=compare_ground(a,b,shell)
    stats=Counter()
    peak=0.
    def test(p,group,mask=0,dy=80):
        nonlocal peak
        ok,y=hit(target,p,mask,dy)
        check(ok and abs(y-BED)<TOL,f'{region} {key} {group} {p} {mask} returned {ok} {y}')
        peak=max(peak,abs(y-BED))
        stats[group]+=1
    for p,q,n,side in curves:
        mid=(p+q)/2
        for f in np.linspace(0,1,33):
            test(p*f+q*(1-f),'edge')
        for sign in [-1,1]:
            for distance in (1,8,15,30):
                test(mid+n*sign*distance,'cross')
        for mask in (1,4,128):
            test(mid,'filter',mask)
        for dy in (8,650):
            test(mid,'vertical',0,dy)
    # Keep the clipped probes separate. Some extreme rays run beyond the
    # native end of the room and must not create a new path around the wall.
    dense=np.array([p*f+q*(1-f)+n*s for p,q,n,z in curves
                    for f,s in product((0,.2,.5,.8,1),(-90,-35,-3,0,3,35,90))])
    prior=sy(dense,a.v,a.f[walk(a,shell)])
    check(np.isnan(prior).sum()==(18 if shell else 14),'Unreviewed boundary')
    for p,y in zip(dense,prior):
        if np.isfinite(y):test(p,'nearShore')
    # This exact float pair was missed in the original shell and in the
    # first flat prototype before overlap was added.
    test(np.array([-671.2451782226562,0.,-111.81544189453125]),'edgeRegression')
    pond=walk(primary)&np.isin(primary.slot,[8,13])
    check(int(pond.sum())==140,'Pond area')
    for p in primary.v[primary.f[pond]].mean(1):
        test(p,'water')
        ok,y=hit(controls,p)
        if ok and y<BED-10:stats['oldLowControls']+=1
    check(stats['oldLowControls']>=125,'Missing low-bed controls')
    return dict(geometry=geom,tests=dict(stats),outsideVolume=int(np.isnan(prior).sum()),worstError=peak)


def wall_test(region,key,primary,a,b):
    stats,tri=walls(a,b)
    before=cpu(region,a.raw,key)
    after=cpu(region,b.raw,key)
    mask=32 if key.endswith('shell') else 2
    counts=Counter()
    for p,q,n,side in banks(primary):
        for factor,shift,y,distance in product((.2,.5,.8),(-.4,0,.4),(-10,30,110),(-85,85)):
            t=(1-factor)*p+factor*q
            t[1]=BED+y
            ray=(n+shift*(p-q)/np.linalg.norm(p-q))*distance
            old=trace(before,region,t-ray,t+ray,mask)
            new=trace(after,region,t-ray,t+ray,mask)
            if new[0] and new!=old:
                # Seven oblique rays can now reach the original west side
                # of the Area 08 shaft behind the removed type 247 strip.
                check(key=='w00' and new==(1,127,1) and old==(1,247,65537),'Unexpected second surface')
                cut=(a.v[a.f[9,0],0]-t[0])/ray[0]
                point=t+ray*cut
                check(abs(cut)<=1 and -3788<=point[2]<=-3124 and 136<point[1]<1809 and
                      np.array_equal(a.v[a.f[[9,11]]],b.v[b.f[[9,11]]]),'Shaft overlap')
                counts['shaftRevealed']+=1
            check(not new[0] or new[1] not in BANDS,'Remaining pond wall')
            if old[0] and old[1] in BANDS:counts['oldStepHits']+=1
            if new[0]:counts['preservedBoundary']+=1
            else:counts['open']+=1
    check(counts['oldStepHits']>100 and counts.get('shaftRevealed',0)==(7 if key=='w00' else 0),'Wall controls')
    for t in tri:
        v=np.cross(t[1]-t[0],t[2]-t[0])
        v/=np.linalg.norm(v)
        for sign in (-1,1):
            p=t.mean(0);r=3*sign*v
            result=trace(after,region,p-r,p+r,mask)
            check(not result[0] or result[1] not in BANDS,'Retired wall still hit')
            counts['retiredFaceChecks']+=1
    return dict(geometry=stats,tests=dict(counts))

def site_checks(region,old,new):
    raw=old['sites']
    fresh=new['sites']
    before=cpu(region,old['g00'],'g00')
    after=cpu(region,new['g00'],'g00')
    expected=bytearray(raw)
    detail=[]
    for (room,label),off in items.table(raw,'m02d').items():
        if room!=9:continue
        x,y,z,radius,span=unpack_from('<5f',raw,off)
        p=vec(fresh,off)
        ok,h0=before.probe((x,y+span*.5,z),0,False)
        hit1,h1=after.probe((x,p[1]+span*.5,z),0,False)
        check(ok and hit1 and abs(h0-y)<=span*.5 and abs(h1-p[1])<=span*.5,'Gathering reach '+label)
        if label=='G2.1':
            expected[off+4:off+8]=fresh[off+4:off+8]
            check(abs(h1-h0-9.8408)<.001 and abs(p[1]-y-h1+h0)<.002,'G2.1 clearance')
        check(abs(h1-p[1]-h0+y)<.002,'Gathering displacement '+label)
        detail.append(dict(name=label,xyzOffset=off,original=[x,y,z],result=p,before=h0,after=h1,
                           halfHeight=span*.5,radius=radius))
    check(len(detail)==12 and fresh==expected and fresh!=raw,'Unrelated gathering change')
    return detail


def visuals(old,new):
    source,change=[selected(s['m02a09'],{MOD}) for s in (old,new)]
    check(change.keys()==source.keys() and source['m02a09d-kemuri']==change['m02a09d-kemuri'],'Vapour effect')
    tied={}
    result={}
    wet=Layer(read(old,2,9)['g00'])
    probes=wet.v[wet.f[walk(wet)&(wet.zones==1)]].mean(1)
    for name in sorted(source):
        if name.endswith('-kemuri'):continue
        m=source[name];d=change[name]
        v,f,g,o,r,fg=model(m)
        p,t,group,off,stride,pg=model(d)
        check(np.array_equal(o,off) and np.array_equal(r,stride) and np.array_equal(v[:,::2],p[:,::2])
              and np.array_equal(f,t) and np.array_equal(g,group),'Model topology')
        check(d[u(d,60):]==m[u(m,60):] and d[u(d,48):u(d,52)]==m[u(m,48):u(m,52)],'Material or indices')
        check(len(np.unique(r))==1,'Mixed material stream')
        colors=lambda blob: np.frombuffer(blob,dtype=np.uint8)[o[:,None]+np.arange(15,int(r[0]))]
        check(np.array_equal(colors(m),colors(d)),'Surface UV/alpha/colour')
        a,b=[np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]]) for x in (v,p)]
        changed=v[:,1]!=p[:,1]
        active=changed[f].any(1)&(np.linalg.norm(a,axis=1)>.001)
        check(np.all(np.isfinite(p)) and np.all(np.sum(a[active]*b[active],axis=1)>0),'Folded scene')
        check(np.min(v[changed,1])>-105 and np.max(v[changed,1])<123,'Unrelated elevation')
        for x,y in zip(v,p):
            check(tied.setdefault(tuple(x),tuple(y))==tuple(y),'Split in coincident positions')
        out=result[name]=dict(vertices=len(v),triangles=len(f),changed=int(changed.sum()))
        if name=='m02a09d-ko':
            use=f[np.isin(fg,[2,4,5,6])]
            u0,u1=(sy(probes,x,use) for x in (v,p))
            check(np.array_equal(np.isnan(u0),np.isnan(u1)) and np.isfinite(u1).sum()==137,'Water coverage')
            check(np.nanmax(abs(u1-BED))<7 and 0<np.nanmedian(u1)-BED<3,'Waterline')
            out.update(oldMedian=float(np.nanmedian(u0)),newMedian=float(np.nanmedian(u1)),
                       minimum=float(np.nanmin(u1)),maximum=float(np.nanmax(u1)),wetSamples=int(np.isfinite(u1).sum()))
    return result


def contacts(region,before,after,placements):
    a,b=read(before,2,9),read(after,2,9)
    for name in ('cam','info','camera','sand'):
        check(a[name]==b[name],name+' changed')
    primary=Layer(a['g00'])
    results={}
    for k in (*GROUNDS,*WALLS):
        run=floor_test if k in GROUNDS else wall_test
        results[k]=run(region,k,primary,Layer(a[k]),Layer(b[k]))
    source=cpu(region,a['g00'],'g00')
    ground=cpu(region,b['g00'],'g00')
    outer=cpu(region,b['g00-shell'],'g00-shell')
    for edit in placements:
        p=edit['before']
        ok,y0=hit(source,p)
        check(ok and abs(edit['oldSupport']-y0)<TOL,'Actor baseline')
        for c in (ground,outer):
            ok,y1=hit(c,p)
            check(ok and abs(y1-BED)<TOL,'Actor support')
            check(abs((p[1]-y0)-(edit['after'][1]-y1))<TOL,'Actor clearance')
    # Probe the two established Gendrome control positions. These are
    # height tests on the rear bank, not evidence of an AI state transition.
    control=cpu(region,a['g00-shell'],'g00-shell')
    samples=0
    for x,z in [(-4524.,-71.),(-3082.,-84.)]:
        for p in [[x,163.,z]]+[[x+r*np.cos(t),163.,z+r*np.sin(t)] for r in (15,35,60,95)
                                 for t in np.arange(24)*(np.pi/12)]:
            for mask in (0,128):
                ok,v=hit(control,p,mask,280)
                ok1,w=hit(outer,p,mask,280)
                check(ok==ok1 and abs(v-w)<TOL,'Rear control height changed')
                samples+=1
    return dict(layers=results,bed=BED,pairedShoreEdges=54,actorPositions=len(placements),
                gendromeControlComparisons=samples,gathering=site_checks(region,a,b),
                models=visuals(before,after),sis=sha(b['info']),camera=sha(b['cam']))
