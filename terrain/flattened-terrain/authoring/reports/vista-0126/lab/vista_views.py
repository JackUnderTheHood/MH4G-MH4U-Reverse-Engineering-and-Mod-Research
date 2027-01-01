"""Inspect the same translated camera in retail, the pond handoff and this candidate."""
from vista import *
sys.path[:0]=[str(ROOT/'reports/room-geometry/lab')]
import look_d as render
from PIL import Image,ImageDraw,ImageFont
from subprocess import run,DEVNULL
def prepare(path,archives,views):
    path.mkdir(parents=True,exist_ok=True)
    (path/'common.arc').write_bytes(archives['m01'])
    (path/'room8.arc').write_bytes(archives['m01a08'])
    (path/'preview.txt').write_text('m01a08d\nm01a08d-sky00\n',encoding='ascii')
    (path/'views.csv').write_text(''.join('8,'+k+','+','.join(str(float(x))for x in a)+'\n'for k,a in views.items()),encoding='ascii')
def shoot(path,size=540,mode=('ids',)):
    exe=render.BIN/'TrailWitness.exe'
    if not exe.exists():render.tools()
    run([str(exe),str(path),'8',str(size),'all',*mode],check=True,stdout=DEVNULL)
def panorama(src,tag,data,size=450):
    path=WORK/tag
    r=read(data,1,8)
    g=Layer(r['g00'])
    views={}
    ids=[]
    for k in ('F4','G4.2','G3.3','G3.1','F1','G2.1','F3'):
        q=np.array(vec(r['sites'],src.ks[8,k]))
        for n,heading in enumerate((-45,-17,15,45)):
            d=np.deg2rad(heading)
            forward=np.array([np.sin(d),-.204,np.cos(d)])
            right=np.array([-np.cos(d),0.,np.sin(d)])
            view=q-forward*490.-right*338.+[0.,208.,0.]
            name=k.replace('.','')+'-'+str(n)
            views[name]=np.r_[view,forward]
            ids.append(name)
    prepare(path,data,views)
    shoot(path,size)
    render.panel(path,8,ids,WORK/(tag+'.jpg'),cols=4,w=278)
if __name__=='__main__':
    src=Source()
    for label,data in [('retail',src.clean),('pond',src.prev)]:panorama(src,label,data)
