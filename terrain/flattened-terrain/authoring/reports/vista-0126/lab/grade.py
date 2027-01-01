"""Area 08, playable sheets and the lower approach from Area 06.

Only horizontal support is sampled. The canopy, far bank, painted hills, river
and the shared sky are excluded from all terrain fitting.
"""
from vista import *
import world
from check_d import Mesh
from parts_b import grid,check_bounds,intervals,sbc_offsets
from world import scalar,ramp,up_tri

LOW=1280.
TOP=1740.
def oldbed(v):
    return 1030.-.0027*v[:,0]-.0021*v[:,2]+.47
def sheet(m):
    return np.isin(m.types,[0,4])&(m.zones>0)
def ray(mesh,coords,mask=None,eps=.02):
    mask=sheet(mesh.m) if mask is None else mask
    p=np.array(coords,float)
    return mesh.find(p,eps=eps,mask=mask)
def ledge(v):
    # The southwest return used to join two small jump lips. The grade eases
    # to the new floor here so the former lips have no transverse step.
    x,_,z=v.T
    r=(x-.56*z+1430.)/1710.
    corner=np.clip(np.hypot(x+818.01947,z-353.5534)/30.,0.,1.)
    amount=np.maximum(ramp((137.-z)/420.+.58)*ramp((2350.-x)/440.),ramp((456.-z)/260.)*ramp((155.-x)/540.))
    return LOW+(TOP-LOW)*mix(np.clip(r,0.,1.),ramp(r),.22)*corner*amount
def mix(a,b,t):return a+(b-a)*t
def hollow(v):
    x,y,z=v.T
    return ramp((-x-2960.)/510.)*ramp((x+5280.)/805.)*ramp((z-1600.)/420.)*ramp((3660.-z)/710.)

class Layout:
    def __init__(self,src):
        self.src=src
        self.old=Mesh(src.a['g00'])
        self.start={k:float(ray(self.old,v)[0]) for k,v in src.entry.items()}
        self.deltas={k:(LOW-a if k!=7 else 0.)for k,a in self.start.items()}
    def gates(self,v):
        x,y,z=v.T
        # Only carry each entrance along its own axis. No transformation
        # crosses to the non-playable valley beyond the rim.
        for j in (3,4,6):
            a=self.src.entry[j]
            u=unit((self.src.exit[j]-a)[::2])
            d=(x-a[0])*u[0]+(z-a[2])*u[1]
            e=abs((x-a[0])*u[1]-(z-a[2])*u[0])
            reach={3:565.,4:515.,6:890.}[j]
            weight=ramp((d+reach)/reach)*ramp(({3:935.,4:580.,6:980.}[j]+630.+.4*np.maximum(d,0.)-e)/630.)
            if j==3:weight*=ramp((z-2510.)/430.)
            if j==4:weight*=1.-ramp((x+3750.)/460.)*ramp((660.-z)/455.)
            yield j,weight
    def band(self,v):
        x,y,z=v.T
        # At the retained wall the two supports are separated by a vertical
        # interval. There is no shared xz-only surface for this location.
        base=LOW+(ledge(v)-LOW)*ramp((y-1325.)/362.)
        # Preserve the original high entrance and its floor. Interpolate the
        # actual cliff, without distorting the rim or the arrival above it.
        t=ramp((1480.-x)/720.)*ramp((-z-505.)/430.)
        return mix(base,y,t*ramp((y-2145.)/397.))
    def grade(self,v):
        y=v[:,1];target=self.band(v)
        for j,t in self.gates(v):target=mix(target,y+self.deltas[j],t)
        return mix(target,y,hollow(v))
    def ground(self,k):
        a=Layer(self.src.a[k]);b=Layer(self.src.b[k])
        n=len(a.v)
        check(np.array_equal(a.v[:,::2],b.v[:n,::2]),'Stable sheet coordinates')
        v=a.v.copy();x,y,z=v.T
        target=self.grade(v)
        if k=='g00':
            active=np.unique(a.f[(a.zones>0)|(a.types==126)])
            rest=np.ones(n,dtype=bool);rest[active]=False
            target[rest]=y[rest]
            # Leave the upper arrival at its native altitude. Do not lift the
            # hidden return floor of either climb to the opposite support.
            upper=np.unique(a.f[a.zones==4])
            target[upper]=y[upper]
            target[475:482]=LOW
            target[482]=LOW
            target[483:491]=ledge(v[483:491])
            target[491:495]=LOW
            target[495]=ledge(v[[495]])[0]
            target[496:]=LOW
        else:
            # Surrounding skirts of the shell and camera are independent.
            keep=((y>2544.)|((y<610.)&(x<2200.))|(abs(x)>7450.)|(z>5200.))
            target[keep]=y[keep]
        result=b.v.copy()
        result[:n,1]=target
        # The mirrored central patch already owns the exact published native
        # contact fans, including the single crest and the sloped rear.
        lift=np.arange(len(b.v))>=n
        if k=='g00':lift[207]=True
        if k=='g00-shell':lift[177]=True
        result[lift,1]=b.v[lift,1]+LOW-oldbed(b.v[lift])
        return scalar(result)
    def walls(self,k):
        a=Layer(self.src.a[k]);b=Layer(self.src.b[k])
        n=len(a.v);m=len(a.f)
        check(np.array_equal(a.v[:,::2],b.v[:n,::2]),'Stable wall coordinates')
        result=b.v.copy()
        v=a.v;x,y,z=v.T
        result[:n]=v
        ret=np.ones(len(b.f),bool)
        # Eliminate all discarded jump bodies, including the cap over each
        # defunct lip. The new central patch has independent links.
        ret[:m]=~np.isin(a.types,[4,247,245,5])
        if k=='w00':
            ret[[0,1,2,3,4,13,*range(155,162)]]=False
            ret[[147,148,227,228,229,230,231]]=True
            primary=np.isin(a.slot,[5,7,8,10,11,13,16])
        else:
            primary=np.isin(a.slot,[0,3])
            ret[[20,21]]=False
        inside=np.unique(a.f[primary&ret[:m]])
        high=inside[((y[inside]>=1810.)&(z[inside]<-950.)&(x[inside]<1024.))|(y[inside]>=2400.)]
        low=np.setdiff1d(inside,high)
        top=ledge(v)
        # Heights at a crown and at the start of the cap must coincide.
        # Reuse each retail approach's 200-unit overlap below and above it.
        new=np.where(y<1170.,LOW-200.,np.where(y<1500.,LOW,
                    np.where(y>=1870.,top+200.,top)))
        new[high]=np.where(y[high]>=2400.,y[high],top[high]-np.where(y[high]<1900.,200.,0.))
        if k=='w00':
            # These type-127 triangles project the crest in front of the
            # wall. Preserve their height at the corresponding lip column.
            new[[419,420,421,422,423]]=new[[137,122,211,165,7]]
            new[212]=mix(LOW,new[165],.49);new[6]=LOW
        result[inside,1]=new[inside]
        result[n:,1]+=LOW-oldbed(b.v[n:])
        return scalar(result),ret

def rebuild(d,v,live,k):
    """Preserve source vertex numbers, triangle winding and paired wall links."""
    a=Layer(d);v=scalar(v)
    p0,ns,nlinks,nf,nv=get('<HHIII',d,16)
    check(p0==1 and len(v)==nv and len(live)==nf and np.all(v[:,::2]==a.v[:,::2]),'SBC layout')
    start,vert,desc=sbc_offsets(d)
    faces=a.f[live];slots=a.slot[live].copy()
    if k=='g00':
        # Both original take-off strips become ordinary soil. Remove the
        # duplicate 0x7b strip with them, leave the new central pair alone.
        for old,new in ((0,9),(1,11),(2,12),(3,11)):
            slots[slots==old]=new
    remap=np.full(nf,-1,int);remap[live]=np.arange(live.sum())
    links=[];dropped=0
    for i in range(nlinks):
        x,y,s,t,old=get('<5H',d,144+10*i)
        if not live[x] and (y==65535 or not live[y]):continue
        if y!=65535 and (not live[x] or not live[y]):
            x=x if live[x] else y;y=s=t=65535;dropped+=1
        x=int(remap[x]);y=65535 if y==65535 else int(remap[y])
        check(y==65535 or slots[x]==slots[y],'Pair agreement')
        links.append((x,y,s,t,int(slots[x])))
    check(sorted(q for link in links for q in link[:2] if q!=65535)==list(range(len(faces))),'Complete link table')
    original=np.frombuffer(d,'u1',32*nf,start).reshape(-1,32)[live]
    out=original.copy()
    nvectors=up_tri(v[faces])
    bad=norm(nvectors)<.0001
    if bad.any():raise ValueError((k,'Degenerate',np.flatnonzero(live)[bad].tolist()))
    normals=unit(nvectors)
    changed=(a.v[faces,1]!=v[faces,1]).any(1)
    out[changed,:12]=normals[changed].astype('<f4').view('u1').reshape(-1,12)
    out[:,18:20]=slots.astype('<u2').view('u1').reshape(-1,2)
    adj=defaultdict(list)
    for i,f in enumerate(faces.tolist()):
        for j in range(3):adj[tuple(sorted((f[j],f[(j+1)%3])))].append((i,j,f[(j+2)%3]))
    for items in adj.values():
        for i,j,t in items:
            if out[i,24+j] not in (2,4):continue
            if len(items)!=2:
                if len(items)==1:out[i,24+j]=0
                continue
            p=items[0] if items[1][0]==i else items[1]
            if not (changed[i] or changed[p[0]]):continue
            out[i,24+j]=4 if normals[i]@(v[p[2]]-v[faces[i,j]])>5. else 2
    head=bytearray(d[:144])
    pack_into('<II',head,20,len(links),len(faces))
    pack_into('<I',head,120,len(links))
    pack_into('<I',head,128,len(faces))
    outer=bytearray(d[desc:desc+46])
    tree=bytearray(d[-176:])
    check(tree[:4]==b'BVHC' and outer[:4]==b'grco','SBC structure')
    for j,num in enumerate((v[:,1].min(),v[:,1].max())):
        for data,at in ((head,44),(head,76),(outer,12),(tree,20)):pack_into('<f',data,at+16*j,num)
        pack_into('<4f',tree,96+j*48,*([num]*4))
    body=bytearray(d[vert:desc])
    np.frombuffer(body,'<f4',len(v)*4).reshape(-1,4)[:,1]=v[:,1]
    cells,nr,peak=grid(outer,links,v,faces)
    result=bytes(head+np.array(links,'<u2').tobytes()+out.tobytes()+body+cells+tree)
    r=Layer(result)
    check(np.array_equal(v,r.v) and np.array_equal(faces,r.f) and np.array_equal(r.slot,slots),'SBC round trip')
    check_bounds(result,v)
    check(len(list(intervals(result)))==1,'Single part')
    return result
def terrain(scene):
    data={}
    for k in LAYERS:
        if k.startswith('w'):v,live=scene.walls(k)
        else:
            v=scene.ground(k)
            a=Layer(scene.src.b[k])
            live=~np.isin(a.slot,[20,21]) if k=='g00' else np.ones(len(a.f),bool)
        data[k]=rebuild(scene.src.b[k],v,live,k)
    return data
def trial():
    scene=Layout(Source())
    for k,d in terrain(scene).items():
        g=Layer(d);print(k,len(d),len(g.f),g.slope(np.flatnonzero(sheet(g))) if k=='g00' else '')
        if k=='g00':
            m=Mesh(d)
            print('Arrivals',[(p,float(ray(m,q)[0]))for p,q in scene.src.entry.items()])
            ids=np.flatnonzero(sheet(g)&(g.angle>25)&(np.min(g.v[g.f,1],axis=1)<2600))
            print('Steep supports',[(int(i),g.v[g.f[i]].mean(0).astype(int).tolist(),int(g.angle[i]))for i in ids[:18]])
if __name__=='__main__':trial()
