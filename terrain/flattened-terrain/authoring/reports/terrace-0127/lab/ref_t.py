"""Immutable Vista parent, retail identifiers and matching reference cameras."""
from valley import *
import vista as stock
import placements_v as pos
import native_v as tests
from vista_views import prepare,shoot,render
from proof_v import cameras
from PIL import Image
import sys
HERE=Path(__file__).resolve().parent
REPORT=HERE.parent
WORK=ROOT/'local/terrace-0127/work'
BASE=ROOT/'exports/Valor-R2-Vista-0.12.6'
PIN='20f979ee9c3ce1467533f7512888495de00078926a565a27d466b4772692df19'
MAPPING='8dcfedcb050253e92d4dc862f23cf712890c6c6e787153f44881f82f6563e440'
TARGET=ROOT/'exports/Valor-R2-Terrace-0.12.7'
@lru_cache(None)
def reference():
    raw=(BASE/'SHA256SUMS.txt').read_bytes()
    data=(BASE/'mapping.json').read_bytes()
    check(sha(raw)==PIN and sha(data)==MAPPING,'Vista provenance')
    return json.loads(data)
class Assets(Source):
    def __init__(self,region='JPN',full=False):
        super().__init__(region,full)
        self.par=rec=reference()[region]
        pointer=rec['packages']['Complete45']
        check(sha((BASE/pointer['path']).read_bytes())==pointer['sha256'],'Vista full kit')
        with ZipFile(BASE/pointer['path'])as z:
            check(len(z.infolist())==45 and set(z.namelist())==set(self.paths.values()),'Routes')
            self.prior={}
            for k,d in self.prev.items():
                row=rec['files'][k]
                raw=z.read(self.paths[k])
                check(sha(d)==row['previous'] and sha(raw)==row['result'],'Prior rollout')
                self.prior[k]=raw
        self.c=read(self.prior,1,8)
def compose(shots):
    result={}
    for key,x,y,z,yaw,tilt in shots:
        t=math.radians(yaw)
        result[key]=[x,y,z,math.sin(t),tilt,-math.cos(t)]
    return result
def photos(data,views,tag,width=800,cols=3,w=300):
    path=WORK/tag
    prepare(path,data,views)
    shoot(path,width)
    render.panel(path,8,list(views),WORK/(tag+'.jpg'),cols=cols,w=w)
import math
def register():
    s=Assets()
    for tag,items_ in [('Original',s.clean),('Vista',s.prior)]:
        v=read(items_,1,8)
        g=Mesh(v['g00'])
        shots=[]
        for a,x,z in [('L',1100,1580),('C',965,1520),('R',840,1630)]:
            y=ray(g,np.array([x,1290.,z]))[0]+285.
            for h in (-21,-12,-3,6):
                shots.append((a+str(h+30),x,float(y),z,h,-.091))
        photos(items_,compose(shots),tag,800,4,278)
if __name__=='__main__':register()
