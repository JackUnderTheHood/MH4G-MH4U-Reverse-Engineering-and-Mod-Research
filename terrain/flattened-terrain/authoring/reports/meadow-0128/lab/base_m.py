"""Read back the approved Terrace master and match the new play-camera view."""
from eyes_t import *
import ref_t as ref
from pathlib import Path
import math
HERE=Path(__file__).resolve().parent
REPORT=HERE.parent
CHECK=REPORT/'checks'
WORK=ROOT/'local/meadow-0128/work'
PARENT=ROOT/'exports/Valor-R2-Terrace-0.12.7'
PREVIOUS=ROOT/'exports/Valor-R2-Vista-0.12.6'
TARGET=ROOT/'exports/Valor-R2-Meadow-0.12.8'
PIN='0979086958ecb49a879901fea7fcbddc53344e4e215a260d61d62c4cad8cd175'
META='57be893973e8609a050dbaa4841c2e64a7bf522544c8c78a23f13b73d067c525'
def photo(data,views,tag,width=780,cols=3,w=310):
    path=WORK/tag
    prepare(path,data,views)
    shoot(path,width)
    render.panel(path,8,list(views),WORK/(tag+'.jpg'),cols=cols,w=w)
def frame(tag,k):
    name=WORK/tag/('8-'+k)
    a=np.asarray(Image.open(name.with_suffix('.png')))[:,:,:3].astype(int)
    ids=np.fromfile(name.with_suffix('.bin'),'<i4').reshape(a.shape[:2])
    return a,ids
def archive(reg='JPN',full=False):
    check(sha((PARENT/'SHA256SUMS.txt').read_bytes())==PIN,'Terrace inventory')
    mapping=(PARENT/'mapping.json').read_bytes()
    check(sha(mapping)==META,'Terrace mapping')
    info=json.loads(mapping)[reg]
    entry=info['packages']['Complete45'];root=PARENT/entry['path']
    check(sha(root.read_bytes())==entry['sha256'],'Terrace Complete45')
    with ZipFile(root)as z:
        data={k:z.read(r['path'])for k,r in info['files'].items()if full or k in ('m01','m01a08')}
    check(all(sha(p)==info['files'][k]['result']for k,p in data.items()),'Parent resource')
    return data,info
class Input:
    def __init__(self,reg='JPN',full=False):
        self.data,self.info=archive(reg,full)
        self.room=read(self.data,1,8)
        self.d=d=self.room['model']
        self.v,self.f,self.g,self.o,self.st,self.fg=model(d)
        self.stream=corners(d,self.o)
        self.colors=self.stream[:,24:28]
        self.uv=bytesurf(self.stream[:,16:24]).astype(float)
        self.tab=get('<I',d,52)[0]
        self.materials=[get('<I',d,self.tab+48*i+4)[0]>>12&4095 for i in range(58)]
        a=get('<I',d,48)[0]
        self.names=[d[i:i+128].split(b'\x00')[0].decode()for i in range(a,a+get('<H',d,10)[0]*128,128)]
    def apply(self,mesh):
        return {'m01':self.data['m01'],'m01a08':apply(self.data['m01a08'],{(CODE,MOD):mesh})}
def shots(samples):
    return {k:[x,1280.+y,z,math.sin(math.radians(h)),-tilt,-math.cos(math.radians(h))]for k,x,z,y,h,tilt in samples}
def grid():
    x=Input()
    print(dict(enumerate(x.names)))
    print([(i,x.materials[i])for i in SOIL])
    choices=[]
    for i,(a,b)in enumerate(((930,1320),(650,1260),(1060,1510),(1380,1330),(960,1040),(1030,750))):
        for angle in (51,60,69,78):choices.append((str(i+1)+'-'+str(angle),a,b,292.,-angle,.245))
    photo(x.data,shots(choices),'angles',510,4,245)
if __name__=='__main__':grid()
