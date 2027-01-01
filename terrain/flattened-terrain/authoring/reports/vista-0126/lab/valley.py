"""Restore the original view over the river and fit only the playable soil."""
from grade import *
from mesh_b import box
from book_c import reform
SOIL=[10,12,13,18,19,21,22,23,27,28,29,30,57]
RIGID=[3,4,5,9,11,15,16,17,20,24,25,*range(32,56)]
def correspond(a,b):
    x=[];y=[]
    for k in np.unique(a):
        u=np.flatnonzero(a==k);j=np.flatnonzero(b==k)
        check(len(j)>=len(u),'Original room surfaces')
        x.extend(j[:len(u)]);y.extend(j[len(u):])
    return np.array(x),np.array(y)
def transport(a,sbc,src,faces,g):
    x,y,z=src.T
    rigid=np.isin(g,RIGID)
    q=a.grade(src)
    support,ix=ray(a.old,src)
    remap=Layer(sbc['g00']).v[:len(a.src.g.v)].copy()
    remap[207,1]=LOW
    old=a.old.m
    deformed=Mesh(a.src.a['g00'])
    deformed.tri=remap[old.f]
    # Retain source-floor identity at a double-sided lip. The barycentric
    # positions are identical before and after this height-only edit.
    tri=deformed.tri[ix];u=tri[:,1,::2]-tri[:,0,::2];v=tri[:,2,::2]-tri[:,0,::2]
    dd=src[:,::2]-tri[:,0,::2]
    def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    det=cross(u,v)
    det[np.abs(det)<1e-6]=1.
    b=cross(dd,v)/det;c=cross(u,dd)/det
    dest=tri[:,0,1]*(1.-b-c)+tri[:,1,1]*b+tri[:,2,1]*c
    shift=dest-support
    dy=y-support
    out=y.copy()
    bed=np.isin(g,SOIL)
    valid=(ix>=0)&~rigid
    # Exclude the upper platform, its background and the deep shell.
    cliff=(z< -725.)&(x<1190.)&(x>-3030.)&(y>1955.)&(y<2544.)
    low=(y<2544.)&(y>805.)&(z<2790.)&(x>-3540.)&(x<3400.)
    keep=(g==0)|((g==1)&(z>1830.)&(x<-2600.)&(y>1630.))
    interior=(ix>=0)&(abs(dy)<54.)&((bed&low)|(abs(dy)<.012))
    out[valid&bed&low]=q[valid&bed&low]
    # The smooth rock passes under the exposed walls are not a second bed.
    out[cliff&bed]=q[cliff&bed]
    # Retain the lip where the field descends into an original portal.
    route=np.maximum.reduce([w for _,w in a.gates(src)])
    road=(~rigid)&~keep&(route>0.)&((valid&(abs(dy)<410.))|(bed&(y<2200.))|((g==1)&(y<3500.)))
    out[road]=q[road]
    contact=valid&((bed&low)|road|np.isin(g,[1,14,56]))
    rise=np.clip(dy,-30.,32.)
    rise=np.nan_to_num(rise,nan=0.)
    # Move upper and lower seams together. Preserve a slight depth bias on
    # overlapping passes and original local offsets on the gate exteriors.
    scale=mix(.055,1.,route)
    scale=np.where((y>2520.)&(z<-720.),1.,scale)
    match=contact&~keep&(abs(dy)<74.)
    out[match]=dest[match]+(scale*dy)[match]
    # The rendered side between old jump surfaces must cease to stick up.
    previous=np.isin(g,[10,12,13,18,19,23,27,28,57])&low&(z>25.)&(x<1030.)&(x>-3500.)&(y>1040.)
    out[previous&~match]=q[previous&~match]
    # Outer wall feet and the top of the lookout. Move the contact ring
    # and leave the old cliff toe, rocks by the river and skyline alone.
    border=valid&np.isin(g,[1,2,14,26,56])&~keep&(abs(dy)<330.)
    out[border]=y[border]+shift[border]*ramp((330.-abs(dy[border]))/262.)
    # Rigid dead trees and small decorations translate at their roots.
    for j in (0,6,7,8,26,31):
        zone=g==j
        if j==26:continue
        if j==7:
            out[zone]=y[zone]-ramp((2570.-y[zone])/908.)*280.
        elif j==0:
            out[zone]=y[zone]
        else:
            foot=zone&np.isfinite(dy)&(abs(dy)<48.)
            check(foot.any(),'Foot of tree or grass')
            out[zone]=y[zone]+np.median(shift[foot])
    out[interior]=dest[interior]+dy[interior]*scale[interior]
    fixed=valid&(abs(dy)<.012)
    out[fixed]=dest[fixed]
    out=mix(out,y,hollow(src))
    out[rigid|fixed]=np.where(fixed[rigid|fixed],dest[rigid|fixed],y[rigid|fixed])
    # One deformation for each coincident corner across authored materials.
    _,r,counts=np.unique(src,axis=0,return_inverse=True,return_counts=True)
    r=r.ravel()
    bins=defaultdict(list)
    for i in np.flatnonzero(counts[r]>1):bins[int(r[i])].append(i)
    for ids in bins.values():
        if rigid[ids].any():out[ids]=y[ids]
        else:
            j=max(ids,key=lambda i: (fixed[i],interior[i],bed[i],abs(out[i]-y[i])))
            out[ids]=out[j]
    check(np.isfinite(out).all(),'Surface coordinates')
    return scalar(out)

def adjust_normals(stream,off,f,old,new,clamped):
    def fans(points):
        fan=np.zeros_like(points)
        nv=up_tri(points[f])
        for j in range(3):np.add.at(fan,f[:,j],nv)
        return unit(fan)
    u,v=fans(old),fans(new)
    w=(u*v).sum(1)
    ids=np.flatnonzero((w<1.-1.e-8)&(norm(u)>.99)&(norm(v)>.99)&~clamped)
    result=np.frombuffer(stream,'i1',count=len(off)*28,offset=int(off[0])).reshape(-1,28)
    n=result[ids,12:15].astype(float)
    axis=np.cross(u[ids],v[ids]);d=np.cross(axis,n)
    nn=n+d+np.cross(axis,d)/np.maximum(1.+w[ids,None],1.e-6)
    nn[w[ids]<-.95]=127.*v[ids][w[ids]<-.95]
    floor=(v[ids,1]>.92)&(nn[:,1]<72.)&(norm(n)>25.)
    nn[floor]=127.*v[ids[floor]]
    result[ids,12:15]=np.rint(unit(nn)*127.).astype('i1')
    return len(ids)
def light(out,v,t,g,off,fixed):
    # Keep the native hue and the authored shade at both tunnel entrances.
    # Estimate direct sky using the actual new surface rather than a single
    # global multiplier. No changes to weather or the game's sun direction.
    raw=np.frombuffer(out,'u1',count=len(v)*28,offset=int(off[0])).reshape(-1,28)
    up=unit(up_tri(v[t]))[:,1]
    receive=np.zeros(len(v))
    for j in range(3):np.maximum.at(receive,t[:,j],ramp((up-.36)/.49))
    x,y,z=v.T
    daylight=ramp((x+4150.)/925.)*ramp((4070.-x)/1200.)*ramp((3550.-z)/790.)*ramp((z+3340.)/1060.)
    eyes=~fixed&np.isin(g,SOIL)&(y<2125.)&(y>=LOW-50.)&(receive*daylight>.001)
    ids=np.flatnonzero(eyes)
    mesh=object.__new__(Mesh)
    import shapely as sh
    occluder=(~np.isin(g[t[:,0]],[9,19,21,32,33,44,51,52,53]))&(v[t,1].max(1)>LOW+115.)
    mesh.tri=v[t[occluder]]
    m=mesh.tri[:,:,[0,2]]
    mesh.tree=sh.STRtree(sh.box(*(m.min(1)-.1).T,*(m.max(1)+.1).T))
    origin=v[ids]+[0.,53.,0.]
    sky=np.zeros(len(ids))
    for dx,dz in ((0.,.06),(.16,.8),(.55,.35),(-.6,.65),(-.3,1.),(.63,1.),(.07,1.3),(-.45,.12)):
        q=origin+np.array([dx,1.,dz])*3600.
        blocked=np.unique(mesh.block(origin,q)[0])
        sky+=1./8.
        sky[blocked]-=1./8.
    rgb=raw[ids,24:27].astype(float)
    y0=rgb@[.25,.5,.25]
    basis=np.where(np.isin(g[ids],[12,57,28]),76.,99.)
    motif=3.*np.sin(.0038*x[ids]+np.sin(.0021*z[ids]))+3.*np.cos(.003*z[ids]-.0016*x[ids])
    want=.56*y0+.44*(basis*(.58+.52*sky)+motif)+8.*sky
    # Fully dark cutouts are masks, not shadowed soil.
    amount=(receive*daylight)[ids]*ramp((y0-4.)/16.)
    target=np.clip(mix(y0,want,amount),np.maximum(y0*.83,y0-12.),np.minimum(152.,y0+34.))
    out_rgb=np.clip(rgb*(target/np.maximum(y0,1.))[:,None],0.,255.)
    raw[ids,24:27]=np.rint(out_rgb).astype('u1')
    return dict(samples=len(ids),changed=int((raw[ids,24:27]!=rgb).any(1).sum()),meanSky=float(sky.mean()),
        originalMean=float(y0.mean()),afterMean=float((raw[ids,24:27]@[.25,.5,.25]).mean()))
def visual(a,sbc):
    d=a.src.a['model'];e=a.src.b['model']
    p,t,groups,off,st,fg=model(d)
    v,f,g,at,strides,draw=model(e)
    check(np.all(st==28) and np.all(strides==28),'Packed stream')
    ids,more=correspond(groups,g)
    check(np.all(p[:,::2]==v[ids,::2]) and len(more)==40,'Registered old surface')
    out=bytearray(e)
    new=v.copy()
    new[ids,1]=transport(a,sbc,p,t,groups)
    # Keep the two apron insertions on the body. The other additions are
    # draw corners from the same original curved ledge as the three floors.
    new[more,1]+=LOW-oldbed(v[more])
    apron=more[g[more]==10]
    new[apron,1]=a.grade(np.column_stack([v[apron,0],v[apron,1]+230.,v[apron,2]]))
    new=scalar(new)
    for i,j in zip(off,at[ids]):out[j:j+28]=d[i:i+28]
    for i in range(len(v)):pack_into('<f',out,int(at[i])+4,new[i,1])
    old=v.copy();old[ids]=p
    fixed=np.isin(g,RIGID)
    lights=light(out,new,f,g,at,fixed)
    n=adjust_normals(out,at,f,old,new,fixed)
    table=get('<I',out,52)[0]+48*58+4
    for j in range(58):
        pos=table+j*144
        if j in RIGID:
            out[pos:pos+144]=d[pos:pos+144]
            continue
        box(out,pos+16,new[g==j],True)
    box(out,64,new,False)
    result=bytes(out)
    q,ff,*_=model(result)
    check(np.array_equal(q,new) and np.array_equal(ff,f),'Rendered terrain readback')
    check(all(result[at[j]:at[j]+28]==d[off[i]:off[i]+28] for i,j in enumerate(ids) if fixed[j]),'Vista stream invariant')
    stats=dict(normals=n,lighting=lights,rigid=RIGID,unchangedDistantVertices=int(fixed.sum()),
               positionsChanged=int((p[:,1]!=new[ids,1]).sum()),retainedStepCorners=len(more)-len(apron))
    return result,stats

def apply(archive,replacements):
    changes={}
    for key in layout.archive_members(archive):
        k=(key[0].split('\\')[-1],key[1])
        if k in replacements:
            check(k not in changes,'Ambiguous name')
            changes[key]=replacements[k]
    check(len(changes)==len(replacements),'ARC member match')
    return reform(archive,changes)

def room(s):
    a=Layout(s)
    layers=terrain(a)
    main,info=visual(a,layers)
    return {'m01':apply(s.prev['m01'],{(CODE+'-a-'+k,SBC):v for k,v in layers.items()}),
            'm01a08':apply(s.prev['m01a08'],{(CODE,MOD):main})},info
if __name__=='__main__':
    s=Source()
    r,stats=room(s)
    print(stats)
    for k,d in r.items():(WORK/(k+'.arc')).write_bytes(d)
