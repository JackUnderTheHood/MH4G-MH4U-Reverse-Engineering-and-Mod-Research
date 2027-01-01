"""Retire the entire long middle rock shelf, including its old wall proxies."""
from ref_t import *
from assess import coverage,lattice

def retired_wall(a,k):
    # Slot numbers refer to the retail part only. Do not touch the added
    # central lip which has its own contact strip and take-off surface.
    crest=[5,7,8,10,11,13,16] if k=='w00' else [0,3]
    t=a.v[a.f]
    near=t[:,:,[0,2]].sum(2).mean(1)>-1540.
    return np.isin(a.slot,crest)&near
def rear_soft_floor(a):
    import shapely as sh
    # The two 126 fallback patches are disjoint. The rear one still
    # serves the tall wall. Its foreground counterpart would now overlap
    # the solid floor at exactly the same coordinates.
    ids=np.flatnonzero(a.types==126)
    patch=sh.polygons(a.v[a.f[ids]][:,:,[0,2]])
    rear=[p for p in sh.get_parts(sh.union_all(patch)) if p.bounds[3]<-900.]
    check(len(rear)==1,'One rear fallback cluster')
    take=ids[sh.contains(rear[0],sh.point_on_surface(patch))]
    check(len(take)==23,'Rear footprint')
    return take
class Court(Layout):
    def band(self,v):
        # The old ground is now level right up to the wall. The rim above
        # and the upper access to Area 07 retain their native level.
        x,y,z=v.T
        prior=super().band(v)
        active=(x>-3700.)&(x<2480.)&(z<780.)&(z>-3660.)&(y<2180.)
        return np.where(active,LOW,prior)
    def ground(self,k):
        v=super().ground(k);a=Layer(self.src.a[k])
        n=len(a.v)
        x,y,z=a.v.T
        inner=(x>-3410.)&(x<2460.)&(z<780.)&(z>-3590.)&(y>800.)&(y<2240.)
        if k=='g00':
            inner&=np.isin(np.arange(n),np.unique(a.f[(a.zones>0)|(a.types==126)]))
            inner[207]=False
            inner[483:]=True
        if k=='g00-shell':inner[177]=False
        v[np.flatnonzero(inner),1]=LOW
        return scalar(v)
    def walls(self,k):
        v,live=super().walls(k);a=Layer(self.src.a[k])
        live[np.flatnonzero(retired_wall(a,k))]=False
        group=[5,8,13,16]if k=='w00'else [0,3]
        hi=live[:len(a.f)]&np.isin(a.slot,group)
        foot=np.unique(a.f[hi])
        low=foot[a.v[foot,1]<2240.]
        v[low,1]=np.where(a.v[low,1]<1900.,LOW-200.,LOW)
        return scalar(v),live

def shape(c):
    result={}
    for k in LAYERS:
        a=Layer(c.src.b[k])
        if k.startswith('w'):v,live=c.walls(k)
        else:
            v=c.ground(k)
            live=np.ones(len(a.f),bool)
            if k=='g00':
                live=~np.isin(a.slot,[20,21,22])
                raw=c.src.g
                rear=rear_soft_floor(raw)
                seed={tuple(sorted(t)) for t in raw.f[rear]}
                keep=[j for j in np.where(a.types==126)[0] if tuple(sorted(a.f[j])) in seed]
                check(len(keep)==23,'Fallback match')
                live[keep]=True
        result[k]=rebuild(c.src.b[k],v,live,k)
    return result
def assemble(s,layers,body):
    return {'m01':apply(s.prev['m01'],{(CODE+'-a-'+k,SBC):v for k,v in layers.items()}),
            'm01a08':apply(s.prev['m01a08'],{(CODE,MOD):body})}
def scan(s,data,tag,size=650):
    raw=read(data,1,8)
    views=cameras(s,raw)
    views['front']=[990.,1565.,1480.,-.27,-.098,-1.]
    views['side']=[1500.,1590.,-585.,-.9,-.09,-.75]
    views['base']=[-600.,1570.,-550.,-.35,-.015,-1.]
    views['east']=[-2560.,1590.,-120.,1.,-.054,-.55]
    views['right']=[380.,1565.,-1980.,1.,-.085,.12]
    views['left']=[245.,1640.,-1462.,-1.,-.12,.05]
    views['eastbase']=[390.,1590.,-1170.,-.48,.12,-1.]
    views['approach']=[2620.,1670.,-993.,-1.,-.095,.02]
    views['upper']=[-1550.,2920.,-2300.,.62,-.49,1.]
    views={name:views[name] for name in ['front','side','base','east','right','left','eastbase','approach','upper','climb','lip','overlook']}
    photos(data,views,tag,size,3,323)
    coverage(raw,lattice(38))
if __name__=='__main__':
    s=Assets()
    c=Court(s);d=shape(c)
    e,meta=visual(c,d)
    starter=assemble(s,d,e)
    for k in LAYERS:
        for name,r in [('Vista',s.c[k]),('New',d[k])]:
            m=Layer(r);print(k,name,len(m.f),dict(Counter(m.types.tolist())))
    scan(s,starter,'first')
    for k,data in starter.items():(WORK/('first-'+k+'.arc')).write_bytes(data)
