"""Verify the source of the red mark and the lighting transforms from the packed mesh."""
from moss_t import *
def proof(s,b):
    pairs={}
    red=[5832,5833]
    v0,f0,g0,o0,st,gf0=model(s.a['model'])
    ref=corners(s.a['model'],o0)
    face=None
    for tag,data in [('retail',s.a),('Vista',s.c),('Terrace',b)]:
        v,f,g,o,_,fg=model(data['model']);cc=corners(data['model'],o)
        ids,more=correspond(g0,g)
        check(np.array_equal(v[ids,::2],v0[:,::2]),'Source vertex registration')
        j=ids[g0==31]
        mesh=f[fg==31]-j.min()
        check(len(j)==644 and len(mesh)==833 and (face is None or np.array_equal(face,mesh)),'Retail prop geometry')
        face=mesh
        check(np.array_equal(ref[g0==31,12:],cc[j,12:]),'Prop attributes')
        delta=(v[j]-v0[g0==31])[:,1]
        check(np.ptp(delta)<.0002,'Non-rigid prop edit')
        paint=cc[ids[red],24:27]
        check((paint==([135,44,7] if tag=='Vista' else [55,18,3])).all(),'Original pigment')
        pairs[tag]=dict(vertices=len(j),faces=len(mesh),areaCentroid=v[j].mean(0),uniformLift=delta.mean(),
                        faceOrder=sha(mesh.astype('<i4').tobytes()),sourceIds=red,redSamples=paint)
    check((cc[ids[np.isin(g0,RIGID)]]==ref[np.isin(g0,RIGID)]).all(),'Scenery')
    check((cc[ids,27]==ref[:,27]).all(),'Alpha drift')
    hue=np.ptp(ref[:,24:27],axis=1)>11
    check(np.array_equal(cc[ids[hue],24:27],ref[hue,24:27]),'High chroma details')
    check(np.array_equal(v[ids,::2],v0[:,::2]),'Layout')
    previous=s.c['model']
    w,t,h,p,_,_=model(previous);index=corners(previous,p)
    check(np.array_equal(t,f)and np.array_equal(h,g),'No extra triangles')
    stats={}
    for key,xyz,c in [('previous',w,index),('now',v,cc)]:
        uv=bytesurf(c[:,16:24])
        check(np.isfinite(uv).all()and np.isfinite(xyz).all(),'Finite')
        tri=xyz[f];x,y,z=tri.mean(1).T
        d=norm(np.roll(tri,1,1)-tri);u=norm(np.roll(uv[f],1,1)-uv[f])
        tooLarge=(x<2750)&(x>-3650)&(z>-3400)&(z<1550)&(y>1200)&(y<2800)&((u>np.maximum(.85,d*.006)).any(1))
        stats[key]=dict(wideUV=np.flatnonzero(tooLarge),groups=fg[tooLarge])
    mask=(abs(v[:,1]-LOW)<10.)&np.isin(g,SOIL)&(g!=21)
    check(not np.isin(stats['now']['groups'],[1,12,18,23,28,57]).any(),'Stretched stone')
    return dict(prop=pairs,originalPigments=int(hue.sum()),UV=stats,bodySHA=sha(b['model']),
              touchedFromVista=dict(height=int((w[:,1]!=v[:,1]).sum()),normals=int((cc[:,12:15]!=index[:,12:15]).any(1).sum()),
                                   UV=int((cc[:,16:24]!=index[:,16:24]).any(1).sum()),RGB=int((cc[:,24:27]!=index[:,24:27]).any(1).sum())),
              drawTriangles=len(f),floorColor=np.percentile(cc[mask,24:27].mean(1),[5,25,50,75,95]))
