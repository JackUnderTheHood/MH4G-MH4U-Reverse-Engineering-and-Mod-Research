"""Ownership, hashes and retail inputs for the Steppe Area 08 valley revision."""
from pathlib import Path
import sys,os,json,struct
from functools import lru_cache
from struct import unpack_from as get, pack_into, pack
from collections import Counter,defaultdict
from zipfile import ZipFile
import numpy as np
from hashlib import sha256
HERE=Path(__file__).resolve().parent
REPORT=HERE.parent
ROOT=REPORT.parents[1]
assert Path.cwd()==ROOT,'Run from Terrain Editor root'
sys.path[:0]=[str(ROOT/'tests')]
from area_data import actors,check,emd,items,layout,members,pa,read,romfs,selected,sha,vec,IPS,MOD,SBC,TITLE,SIS,model
from area_geometry import Layer
from dune_crests import read_zip,save
from native_profiles import INPUTS
from seaway_data import sy
BASE=ROOT/'exports/Valor-R2-Pool-v1.2.6-test.3'
PIN='532723d1a2dfd4de4179a2cb859eed6110c282d650e50c184a52e81655e1de33'
TARGET=ROOT/'exports/Valor-R2-Vista-0.12.6'
LOCAL=ROOT/'local/vista-0126'
WORK=LOCAL/'work'
EDIT=('m01','m01a08','em_data','quest00','quest01')
CODE='m01a08d'
STAGE='m01d'
LAYERS=('g00','g00-shell','w00','w00-shell','cam')
def encode(v):
    if isinstance(v,np.ndarray):return v.tolist()
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,Path):return v.as_posix()
    raise TypeError(type(v))
def put(path,report):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((json.dumps(report,indent=2,allow_nan=False,default=encode)+'\n').encode())
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(q):return q/np.maximum(norm(q)[...,None],1.e-10)
def block(d):
    pos=24
    out=[]
    for size in (28,28,20,24):
        n=get('<I',d,pos)[0];pos+=4
        out.append([pos+k*size for k in range(n)])
        pos+=n*size
    check(pos==len(d),'SIS size')
    return out
@lru_cache(None)
def parent():
    data=(BASE/'SHA256SUMS.txt').read_bytes()
    check(sha(data)==PIN,'Pool handoff')
    pins={k:h for h,k in (x.split('  ',1) for x in data.decode().splitlines())}
    raw=(BASE/'mapping.json').read_bytes()
    check(sha(raw)==pins['mapping.json'],'Pool mapping')
    return pins,json.loads(raw)
class Source:
    def __init__(self,region='JPN',full=False):
        self.region=region
        pins,db=parent()
        self.meta=meta=db[region]
        self.paths={k:row['path']for k,row in meta['files'].items()}
        path=meta['packages']['Complete45']['path']
        check(sha((BASE/path).read_bytes())==pins[path]==meta['packages']['Complete45']['sha256'],'Pool master')
        game=romfs.Game(romfs.DEFAULT,region.lower())
        self.clean={};self.prev={}
        with ZipFile(BASE/path)as zipfile:
            check(len(zipfile.infolist())==45 and set(zipfile.namelist())==set(self.paths.values()),'Route set')
            for k in (self.paths if full else EDIT[:2]):
                r=meta['files'][k];n=self.paths[k]
                check((len(n.split('/romfs/'))==2),'RomFS path')
                p=n.split('/romfs/')[1]
                data=zipfile.read(n)
                check(sha(data)==r['result'],k)
                self.prev[k]=data
                if k in EDIT:
                    archive=game.update if p in game.update.entries else game.base
                    clean=archive.get(p)
                    check(sha(clean)==r['original'],k+' release source')
                    self.clean[k]=clean
        self.a=read(self.clean,1,8)
        self.b=read(self.prev,1,8)
        self.g=Layer(self.a['g00'])
        self.w=Layer(self.a['w00'])
        self.ks=items.table(self.a['sites'],STAGE)
        self.sites={k:vec(self.a['sites'],off)for (i,k),off in self.ks.items() if i==8}
        d=self.a['info']
        self.entry={d[t+17]:np.array(vec(d,t+4))for t in block(d)[2]}
        self.exit={d[t+17]:np.array(vec(d,t+4))for t in block(d)[1]}
        check(set(self.entry)==set(self.exit)=={3,4,6,7},'Steppe Area 08 entries')
        check(len(self.g.f)==914 and len(self.w.f)==522 and len(self.sites)==15,'Retail layout')
def show():
    src=Source()
    print('Arrivals', {i:v.round(2).tolist() for i,v in src.entry.items()})
    print('Exits', {i:v.round(2).tolist() for i,v in src.exit.items()})
    print('Ground belts')
    w=src.w
    for k in sorted(set(w.slot.tolist())):
        q=w.slot==k;v=w.v[w.f[q]];print(k,int(w.types[q][0]),int(q.sum()),v.min((0,1)).astype(int),v.max((0,1)).astype(int))
if __name__=='__main__':show()
