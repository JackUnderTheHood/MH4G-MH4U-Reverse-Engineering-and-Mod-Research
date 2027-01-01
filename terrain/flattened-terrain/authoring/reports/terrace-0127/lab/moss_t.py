"""Fit local rock texel scale, contact colors and daylight for the new court."""
from bench_t import *


def corners(d,o):
    check((np.diff(o)==28).all(),'Uniform terrain stride')
    return np.frombuffer(d,'u1',count=len(o)*28,offset=int(o[0])).reshape(-1,28)
def bytesurf(p):
    return p.copy().view('<f4').reshape(len(p),-1)
def map_stone(v,root,g,f,uv,step):
    # Work by connected UV chart. Moving a single vertex to another repeat
    # would pull a stripe of texture across every adjoining triangle.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    edges=coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,axis=1).ravel())),shape=(len(v),len(v)))
    _,island=connected_components(edges,directed=False)
    x,y,z=v.T
    u=root[:,1]
    mask=(x>-3200.)&(x<2600.)&(z<575.)&(z>-3450.)&(u>1060.)&(u<2720.)
    ink=np.zeros(len(g),bool)
    facet=island[f[:,0]]
    wall=ink.copy()
    strip=ink.copy()
    change=np.zeros_like(uv)
    for m in np.unique(island[mask&np.isin(g,[1,2,12,18,21,23,28,56,57])]):
        idx=np.flatnonzero(island==m)
        k=g[idx[0]]
        if step[idx].any():continue
        dy=y[idx]-u[idx]
        if abs(dy).max()<72.:continue
        use=idx[mask[idx]]
        if not len(use):continue
        if k in (12,28,57) and abs(y[idx]-LOW).max()<16.:
            strip[idx]=True
            change[idx,0]=(x[idx]-.33*z[idx])*.00182+4.-uv[idx,0]
            change[idx,1]=(-.33*x[idx]-z[idx])*.00182+.4-uv[idx,1]
            continue
        if np.ptp(y[use])<160. or y[use].max()<LOW+55.:continue
        # Estimate a patch's new vertical tangent only for strongly upright
        # faces. Leave the exact UV origin on flatter islands.
        if k in (12,28,57):
            change[idx,1]=dy*.00210
            wall[idx]=True
        elif k not in (2,21):
            # Hold horizontal floor triangles at their original UV. Extend
            # the repeating bins into the exposed face from its base.
            ty=ramp((x[idx]+3900.)/800.)*ramp((3070.-x[idx])/740.)*ramp((-z[idx]+740.)/800.)*ramp((z[idx]+4360.)/980.)
            add=np.clip(y[idx]-LOW,0,740.)*ramp((3080.-y[idx])/725.)
            # A near-vertical return needs the original vertical repeats right
            # up to the crown. Tapering there produces a conspicuous smear.
            ff=f[facet==m]
            base=np.count_nonzero(abs(y[idx]-LOW)<10.)
            if base<=1 and len(idx)<=80 and np.ptp(y[idx])>210.:
                delta=np.diff(root[ff,1],axis=1).ravel()
                jumps=np.diff(uv[ff],axis=1).reshape(-1,2)
                slope=delta@jumps/max(1.,delta@delta)
                if np.abs(slope[1])>.0006 and np.abs(slope[1])>abs(slope[0])*.63:
                    change[idx,1]=dy*np.sign(slope[1])*.00191
                    wall[idx]=np.abs(dy)>.1
                    continue
            change[idx,1]=(.00190*ty)*add
            wall[idx]=ty*add>.2
    uv+=change
    return wall,strip

def rock_margin(v,g):
    # Four short edges of the old ramp curl upwards at the west return.
    # Choose by position to keep duplicate corners on every pass welded.
    spots=[(-2747,-364),(-2679,-820),(-2773,-933),(-2643,-1109)]
    x,y,z=v.T
    hit=np.zeros(len(v),bool)
    for ex,ez in spots:
        cluster=(np.hypot(x-ex,z-ez)<1.2)&(y>=LOW+18.)&(y<LOW+355.)
        check(cluster.any() and not np.isin(g[cluster],RIGID).any(),'West contact')
        hit|=cluster
    v[hit,1]=LOW+1.75
    return hit

def lit_normals(v,f,g,stream,step,root):
    # Collapsed strips have mixed winding. Exclude overturned triangles
    # from the exposed floor fan, leaving relief normals on the wall.
    n=up_tri(v[f])
    flag=(abs(v[f,1]-LOW).max(1)<13.)&(unit(n)[:,1]>.90)&(n[:,1]>1.)
    inward=(np.abs(v[f,1]-LOW).max(1)>75.)&(norm(n)>25.)
    main=np.zeros_like(v)
    for j in range(3):np.add.at(main,f[flag,j],n[flag])
    m=(norm(main)>1.)&~step&np.isin(g,SOIL+[1])&(abs(root[:,1]-v[:,1])>20.)
    m[np.unique(f[inward])]=False
    m[g==21]=False
    old=stream.view('i1')[:,12:15]
    direction=unit(main)
    m&=((old*direction).sum(1)<109.)
    old[m]=np.rint(127.*unit(direction[m]+.12*unit(old[m]))).astype('i1')
    return m

def illuminated(c,d,strategy=1):
    body,detail=visual(c,d)
    raw=bytearray(body)
    v,f,g,o,st,fg=model(body)
    q,t,tag,off,_,_=model(c.src.a['model'])
    ids,extra=correspond(tag,g)
    render0=corners(c.src.a['model'],off)
    stream=corners(raw,o)
    uv=bytesurf(stream[:,16:24]).astype(float)
    colors=stream[:,24:27].copy().astype(float)
    original=colors.copy()
    original[ids]=render0[:,24:27]
    root=v.copy()
    root[ids]=q
    x,y,z=v.T
    u=root[:,1]
    step=np.zeros(len(v),bool);step[extra]=True
    stone=((x+z)<-1620.)&(x>-3190.)&(x<1160.)&(z<-630.)&(z>-3730.)&(u<2720.)&(u>1740.)
    crop=rock_margin(v,g)
    # Group 19 is the old front contact shadow. Its whole footprint now
    # has continuous soil. Put it under the ground instead of exposing it.
    v[g==19,1]=np.minimum(y[g==19],LOW-26.)
    # Only the low return of the rear recess is buried. Preserve the
    # cap and its shade over the actual rock. Re-evaluate its group bounds.
    occluded=(g==21)&(y<LOW+8.)
    v[occluded,1]=LOW-11.
    # The rear moss, exposed stone and wall cap repeat vertically. Keep
    # the authoring U, continue V at the measured original texel pitch.
    rear=stone&np.isin(g,[12,57,28,1,18,21,23])
    # Recalculate changed fans before treating the former vertical faces.
    clear=np.isin(g,RIGID)
    stream[:,12:15][ids]=render0[:,12:15]
    adjust_normals(raw,o,f,root,v,clear)
    lifted=lit_normals(v,f,g,stream,step,root)
    climb,strip=map_stone(v,root,g,f,uv,step)
    cover=(x>450.)&(x<2890.)&(z<-1150.)&(z>-3555.)&(u>1450.)&(u<2970.)&np.isin(g,[1,18,2,56])
    # Anchor the old shadow falloff to the foot of the rear cliff. The
    # sculpture retains local variations in occlusion and native hue.
    weight=ramp((y-1265.)/290.)
    lightness=colors@[.25,.5,.25]
    wall=rear&(y>LOW+5.)&(y<2540.)
    gain=46.+28.*weight+6.*np.sin(.004*x+.003*y)+6.*np.cos(.008*z-.004*y)
    wallvalue=mix(lightness,gain,.38)
    wallvalue=np.where(g==21,22.+.33*gain,wallvalue)
    colors[wall]=wallvalue[wall,None]
    # Use the actual distance to the kept rock wall for ambient shade.
    # Limit the darkening to a narrow strip at its base. This also blends
    # duplicate normals where a boulder touches a second material.
    from native_v import edges
    import shapely as sh
    lines=sh.multilinestrings(np.array([(a,b)for a,b,n in edges(c.src.w,13)]))
    dist=sh.distance(sh.points(v[:,::2]),lines)
    ambient=np.isin(g,[1,10,12,13,18,23,28,57])&~step&(y>=LOW-6.)&(y<2390.)&(dist<345.)
    face=np.isin(g,[12,28,57])&(dist<108.)&(u>2050.)&(y<2450.)&(y>=LOW-4.)
    zf=ramp((y-1264.)/865.)
    angle=.45+.22*np.sin(x*.004+z*.003)+.09*np.cos(y*.008-z*.003)
    natural=40.+13.*angle+23.*zf
    depth=.74*ramp((2420.-y)/485.)
    colors[face]=mix(colors[face],natural[face,None],depth[face,None])
    colors[occluded]=26.
    flank=cover&(y>LOW+12.)&(y<2280.)
    colors[flank]=.59*colors[flank]+.41*gain[flank,None]
    # Recover muted original ground markings. A saturated stain is not a
    # broad shadow and must not be scaled by a grey-surface exposure fit.
    pigment=np.ptp(original,axis=1)>11.
    nearby=np.hypot(x-1777.,z+862.)
    floor=np.isin(g,SOIL)&(abs(y-LOW)<5.)&~step
    colors[strip]=97.
    # Retain the lighter grain of the stone bed without a white cut line.
    # The mask is restricted to the horizontal exposure, not the tall rim.
    lightrock=floor&(g==13)
    colors[lightrock]*=.836
    backwash=lifted&np.isin(g,[12,28,57])&floor&(colors.mean(1)<62.)
    colors[backwash]=.27*colors[backwash]+.73*80.
    restore=floor&(g!=19)&(g!=21)
    a=ramp((810.-nearby)/345.)*restore
    colors=mix(colors,original,a[:,None])
    colors[ambient]*=(1.-.18*ramp((345.-dist[ambient])/330.)*ramp((1580.-y[ambient])/300.))[:,None]
    colors[pigment]=original[pigment]
    stream[:,16:24]=np.asarray(uv,dtype='<f4').view('u1').reshape(-1,8)
    stream[:,24:27]=np.rint(np.clip(colors,0,255)).astype('u1')
    stream[:,4:8]=np.asarray(v[:,1].copy(),dtype='<f4').view('u1').reshape(-1,4)
    for n in np.unique(np.r_[g[crop],19,21]):
        box(raw,get('<I',raw,52)[0]+48*58+4+n*144+16,v[g==n],True)
    box(raw,64,v,False)
    result=bytes(raw)
    a0,ff,*_=model(result)
    check(np.array_equal(a0,v) and np.array_equal(ff,f),'Model round trip')
    check(all(result[o[j]:o[j]+28]==c.src.a['model'][off[i]:off[i]+28] for i,j in enumerate(ids) if g[j] in RIGID),'Vista stream invariant')
    detail.update(margin=int(crop.sum()),seatedNormals=int(lifted.sum()),sunlitStone=int(lightrock.sum()),wallUV=int(climb.sum()),stripUV=int(strip.sum()),painted=int(pigment.sum()),occlusion=int((g==19).sum()))
    return result,detail
def revised_room(s,strategy=1):
    shape0=Court(s)
    layers=shape(shape0)
    art,stats=illuminated(shape0,layers,strategy)
    return assemble(s,layers,art),stats
def trial(tag,strategy=1):
    s=Assets();data,stats=revised_room(s,strategy)
    print(stats)
    for k,v in data.items():(WORK/(tag+'-'+k+'.arc')).write_bytes(v)
    scan(s,data,tag)
if __name__=='__main__':
    trial(sys.argv[1],int(sys.argv[2])if len(sys.argv)>2 else 1)
