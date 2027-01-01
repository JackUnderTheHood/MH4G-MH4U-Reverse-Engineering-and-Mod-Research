"""Independent triangle support and intersection sampling."""
import numpy as np
from area_geometry import Layer

def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def norm(a):
    return np.linalg.norm(a,axis=-1)

class Mesh:
    def __init__(self,d,origin=np.zeros(3)):
        # Visual-only Meadow authoring imports these helpers without building a mesh.
        import shapely as sh
        self.m=d if isinstance(d,Layer) else Layer(d)
        self.tri=self.m.v[self.m.f]+origin
        self.xz=self.tri[:,:,[0,2]]
        self.start=self.xz[:,0]
        self.t,self.u=(self.xz[:,1:]-self.start[:,None,:]).transpose(1,0,2)
        self.det=cross2(self.t,self.u)
        self.tree=sh.STRtree(sh.box(*(self.xz.min(1)-.02).T,*(self.xz.max(1)+.02).T))
    def all(self,points,eps=.001):
        import shapely as sh
        p=points.reshape(-1,2)
        q,k=self.tree.query(sh.points(p))
        ix=abs(self.det[k])>1.e-6
        q=q[ix];k=k[ix]
        d=p[q]-self.start[k]
        a=cross2(d,self.u[k])/self.det[k]
        b=cross2(self.t[k],d)/self.det[k]
        # A linear tolerance in game units, independent of triangle size.
        c=(1.-a-b)
        rad=np.abs(self.det[k])
        valid=(a*rad>=-eps*norm(self.u[k]))&(b*rad>=-eps*norm(self.t[k]))&(c*rad>=-eps*norm(self.t[k]-self.u[k]))
        q=q[valid];k=k[valid]
        yy=self.tri[k,:,1]
        y=yy[:,0]*c[valid]+yy[:,1]*a[valid]+yy[:,2]*b[valid]
        return q,k,y
    def find(self,points,eps=.001,mask=None,nearest=True):
        p=points.reshape(-1,3)
        q,k,y=self.all(p[:,::2],eps)
        if mask is not None:
            valid=mask[k]
            q,k,y=q[valid],k[valid],y[valid]
        out=np.full(len(p),np.nan)
        hit=np.full(len(p),-1,int)
        order=np.argsort(-abs(y-p[q,1])if nearest else y)
        out[q[order]]=y[order]; hit[q[order]]=k[order]
        return out.reshape(points.shape[:-1]),hit.reshape(points.shape[:-1])
    def block(self,p,q):
        import shapely as sh
        # Exact two-sided ray/triangle intersections on bounded horizontal segments.
        a=p.reshape(-1,3);b=q.reshape(-1,3)
        box=sh.box(*(np.minimum(a,b)[:,::2]-.01).T,*(np.maximum(a,b)[:,::2]+.01).T)
        ix,k=self.tree.query(box)
        d=b[ix]-a[ix];t=self.tri[k]
        u=t[:,1]-t[:,0];v=t[:,2]-t[:,0]
        diff=a[ix]-t[:,0]
        h=np.cross(d,v)
        den=(u*h).sum(1)
        valid=abs(den)>1e-8
        den[~valid]=1.
        z=np.cross(diff,u)
        x=(diff*h).sum(1)/den
        y=(d*z).sum(1)/den
        f=(v*z).sum(1)/den
        ok=valid&(x>=-1e-6)&(y>=-1e-6)&(x+y<=1.000001)&(f>=-1e-6)&(f<=1.000001)
        return ix[ok],k[ok],f[ok]
