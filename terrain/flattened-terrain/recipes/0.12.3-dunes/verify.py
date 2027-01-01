"""Verify the Dunes handoff and reconstruct both directions of the Complete45 delta."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json

ROOT = Path(__file__).resolve().parent
TITLES = {'JPN':'000400000011D700','USA':'0004000000126300','EUR':'0004000000126100'}
PREVIOUS = ROOT.parent/'Valor-R2-Net-v1.2.2'
PIN = 'bf7784cb8d6303f0ec64d668fb1abeaed85641651931c333c266d0a4339e6cbd'


def check(value,label):
    if not value:
        raise ValueError(label)


def sha(data):
    return sha256(data).hexdigest()


def read_zip(path):
    with ZipFile(path) as z:
        check(len(z.namelist())==len(set(z.namelist())),str(path))
        return {k:z.read(k) for k in z.namelist()}


def verify():
    sums=(ROOT/'SHA256SUMS.txt').read_text().splitlines()
    actual={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in ROOT.rglob('*')
            if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts}
    check(len(sums)==len(actual) and all(actual.get(k)==h for h,k in
          (row.split('  ',1) for row in sums)),'Inventory')
    prior=(PREVIOUS/'SHA256SUMS.txt').read_bytes()
    check(sha(prior)==PIN,'v1.2.2 inventory')
    pins={p:h for h,p in (row.split('  ',1) for row in prior.decode().splitlines())}
    m=json.loads((ROOT/'mapping.json').read_bytes())
    for region,title in TITLES.items():
        item=m[region]
        base='Azahar/'+region+'-Complete45-Azahar.zip'
        check(sha((PREVIOUS/base).read_bytes())==pins[base]==item['base'],'Base '+region)
        origin=read_zip(PREVIOUS/base)
        files=item['files']
        check(item['title']==title and len(files)==len(origin)==45 and
              not {'m02a05','m15a05','m17a07'}.intersection(files),'Scope '+region)
        for n,row in files.items():
            loc='' if region=='JPN' or n=='em_data' else 'loc/'
            p='load/mods/'+title+'/romfs/'+loc+'data/'+n+'.arc'
            check(row['path']==p and sha(origin[p])==row['previous'],p)
            check((row['previous']!=row['result'])==(row['action']=='replace')==(n in {'m17','m18'}),p)
        packs={}
        for label,meta in item['packages'].items():
            check(meta['sha256']==actual[meta['path']],label)
            packs[label]=read_zip(ROOT/meta['path'])
            check(len(packs[label])==meta['entries'],label)
        a,b,c=[packs[k] for k in ['Delta45','Rollback','Complete45']]
        check(set(a)==set(b)=={files[n]['path'] for n in ('m17','m18')},'Delta scope')
        check({**origin,**a}==c and {**c,**b}==origin,'Round trip')
        check(all(sha(c[row['path']])==row['result'] and len(c[row['path']])==row['length']
                  for row in files.values()),'Output '+region)
        print('PASS',region,'45 routes, two replacements, 43 identical, reversible')
    print('PASS',len(sums),'files')


if __name__=='__main__':
    verify()
