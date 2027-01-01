"""Verify a private terrain handoff without a RomFS dump. Python 3.10 or newer."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,csv
ROOT=Path(__file__).resolve().parent
NATIVE={'m02a05','m15a05'}
EDIT={'m01a09','m02','m02a04','m15','m15a04','quest00','quest01','em_data'}
TITLES={'JPN':'000400000011D700','USA':'0004000000126300','EUR':'0004000000126100'}
def check(condition,text):
    if not condition:raise ValueError(text)
def digest(b):
    return sha256(b).hexdigest()
def validate():
    sums=(ROOT/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
    rows=dict(row.split('  ',1)[::-1] for row in sums)
    found={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p!=ROOT/'SHA256SUMS.txt' and '__pycache__' not in p.parts}
    check(len(rows)==len(sums) and set(rows)==found,'Unexpected handoff inventory')
    for filename,value in rows.items():
        check(digest((ROOT/filename).read_bytes())==value,filename)
    tab=list(csv.DictReader((ROOT/'routes.tsv').read_text().splitlines(),delimiter='\t'))
    plans=json.loads((ROOT/'mapping.json').read_text())
    check(len(tab)==141 and set(plans)==set(TITLES),'Regional coverage')
    for region,tid in TITLES.items():
        entry=plans[region]
        profile=json.loads((ROOT/(region+'.json')).read_text())
        check(entry['title']==tid and profile['status']=='PASS',region)
        files=entry['files']
        check(len(files)==47 and set(profile['members'])==EDIT|NATIVE,'Region change list')
        check(len(profile['positions']['rows'])==320 and profile['candidateScan']['originalGroundFiles']==127,'Coverage')
        mapped={r['path']:r for r in tab if r['region']==region}
        check(len(mapped)==47 and 'm17a07' not in files,'Route inventory')
        for name,row in files.items():
            mode='stock' if name in NATIVE else 'replace' if name in EDIT else 'keep'
            prefix='data/' if region=='JPN' or name=='em_data' else 'loc/data/'
            path='load/mods/'+tid+'/romfs/'+prefix+name+'.arc'
            check(row['path']==path and row['action']==mode and mapped[path]['action']==mode,path)
            check(row['original']==mapped[path]['originalSha256'] and row['previous']==mapped[path]['priorSha256']
                  and row['result']==mapped[path]['resultSha256'],path+' digest table')
            check((row['result']==row['original'])==(mode=='stock') and
                  (row['result']==row['previous'])==(mode=='keep'),path+' ownership')
        for kind,names in [('Complete45',set(files)-NATIVE),('Delta45',EDIT),('Delta',EDIT|NATIVE)]:
            pack=entry['packages'][kind]
            path=pack['path']
            check(pack['entries']==len(names) and pack['sha256']==rows[path] and pack['size']==(ROOT/path).stat().st_size,path)
            with ZipFile(ROOT/path) as z:
                check(z.namelist()==sorted(files[n]['path'] for n in names),path+' entry list')
                for n in names:
                    info=files[n]
                    raw=z.read(info['path'])
                    check(raw[:4]==b'ARC\x00' and len(raw)==info['length'] and digest(raw)==info['result'],path+' '+n)
        print(region,'PASS 45 active, 8 replacements, 2 stock fallbacks, 37 unchanged')
    print('PASS',len(rows),'hashes and all ARC entries in nine ZIPs')
if __name__=='__main__':
    validate()
