"""Independent projected surface probes, used on re-read archives."""
from valley import *
from types import SimpleNamespace
from PIL import Image
RING=[(-3460,320),(-2770,-230),(-2600,-1600),(-2460,-2820),(-1080,-2990),(-520,-2600),
      (1270,-1380),(2830,-1210),(3420,-1100),(3620,-220),(1990,515),(865,1630),
      (-17,2320),(-320,2680),(-1150,2580),(-1440,1760),(-1820,1420),(-2560,1300),(-3285,1240)]
def lattice(spacing):
    import shapely as sh
    field = sh.Polygon(RING)
    grid=np.mgrid[-3500:3650:spacing,-3000:2760:spacing].reshape(2,-1).T
    return grid[sh.contains_xy(field,*grid.T)]
def summary(z):
    return [round(float(k),3) for k in np.nanpercentile(z,[0,25,50,75,90,95,99,100])]
def coverage(r,xz,show=True):
    mesh=Mesh(r['g00'])
    v,f,g,o,st,groups=model(r['model'])
    q=np.column_stack([xz[:,0],np.full(len(xz),1390.),xz[:,1]])
    h,face=ray(mesh,q)
    check(np.isfinite(h).all(),'Support domain')
    q[:,1]=h
    layer=object.__new__(Layer);layer.v=v;layer.f=f;skin=Mesh(layer)
    t=skin.tri
    up=unit(up_tri(t))[:,1]
    ground=(up>.24)&np.isin(groups,SOIL+[0,1,2,14,26,56])
    y,ids=skin.find(q,mask=ground)
    delta=y-h
    m,k,k_y=skin.all(xz)
    # A cover can conceal a correct lower pass.
    selected=ground[k]&(k_y<h[m]+370.)
    high=np.full(len(h),-np.inf)
    np.maximum.at(high,m[selected],k_y[selected]-h[m[selected]])
    if show:
        print(len(h),'physics to nearest skin',summary(delta),'highest',summary(np.where(np.isfinite(high),high,np.nan)),'missing',int((~np.isfinite(y)).sum()))
        print('deviations',*[int((abs(delta)>n).sum()) for n in (5,20,40,80)],'above',*[int((high>n).sum())for n in (5,20,40,80)])
        print('over draws',Counter(groups[k[selected&(k_y>h[m]+28.)]].tolist()).most_common(8))
        print('under draws',Counter(groups[ids[delta< -28.]].tolist()).most_common(8))
        print('worst bins',Counter((int(a//460.),int(b//460.)) for a,b in xz[(high>55.)|(delta<-50)]).most_common(8))
    return q,delta,high,ids
def profile(data,p=42):
    return coverage(data,lattice(p))
def load():return {k:(WORK/(k+'.arc')).read_bytes()for k in ('m01','m01a08')}
if __name__=='__main__':
    s=Source()
    for row in (s.a,s.b,read(load(),1,8)):profile(row,38)
