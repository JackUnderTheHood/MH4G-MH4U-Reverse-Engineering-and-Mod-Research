"""Create R2 terrain deltas at their unmodified public RomFS paths."""
import sys,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_STORED
from area_data import packet,TITLE,sha
from inputs import source,baseline,PACKS
DROP={'m02a05','m15a05'}
REPLACE={'m02','m15','m02a04','m15a04','m01a09','em_data','quest00','quest01'}
LOCAL=Path('local/stock-webs-122')
def write_zip(path,payload):
    with ZipFile(path,'x',compression=ZIP_STORED) as z:
        for k,v in sorted(payload.items()):
            entry=ZipInfo(k,date_time=(2026,12,21,0,0,0))
            entry.create_system=0
            entry.external_attr=32
            z.writestr(entry,v)
    with ZipFile(path) as z:
        assert z.namelist()==sorted(payload) and z.testzip() is None
        for k,v in payload.items():
            assert z.read(k)==v
    return {'path':'Azahar/'+path.name,'entries':len(payload),'size':path.stat().st_size,'sha256':sha(path.read_bytes())}
def read_build(run,region,base):
    combined=LOCAL/('run'+str(run))/'Custom-Azahar-Steppe081'
    changes,manifest,actors=packet(combined,region)
    assert len(changes)==39 and not DROP&set(changes) and len(actors['records'])==12368
    assert sorted(a['stage']*100+a['room'] for a in manifest['areas'])==sorted(
        [a['stage']*100+a['room'] for a in packet(Path('exports/Areas-v0.12.2/Combined/Azahar-Steppe081'),region)[1]['areas'] if a['name'] not in DROP])
    fixes={f.stem:f.read_bytes() for f in (LOCAL/('repair'+str(run))/region/'output').glob('*.arc')}
    assert set(fixes)=={'m01a09','m02a04','m15a04','m02','m15'}
    actual={**base,**changes,**fixes}
    return {k:v for k,v in actual.items() if k not in DROP}
def main(dest):
    folder=dest/'Azahar'
    folder.mkdir(parents=True,exist_ok=False)
    full={}
    rows=['region\taction\tpath\toriginalSha256\tpriorSha256\tresultSha256']
    for reg in TITLE:
        paths,old=baseline(reg)
        orig=source(reg,paths)
        new=read_build(1,reg,old)
        assert len(new)==45 and read_build(2,reg,old)==new
        assert all(new[k]!=orig[k] for k in new)
        delta={k:v for k,v in new.items() if v!=old[k]}
        assert set(delta)==REPLACE
        ten={**delta,**{k:orig[k] for k in DROP}}
        assert {k:v for k,v in {**old,**ten}.items() if v!=orig[k]}==new
        files={}
        for k,p in sorted(paths.items()):
            result=new.get(k,orig[k])
            action='stock' if k in DROP else 'replace' if k in delta else 'keep'
            files[k]=dict(action=action,path=p,original=sha(orig[k]),previous=sha(old[k]),result=sha(result),length=len(result))
            rows.append('\t'.join([reg,action,p,sha(orig[k]),sha(old[k]),sha(result)]))
        bundle={}
        for tag,entries in (('Delta',ten),('Delta45',delta),('Complete45',new)):
            bundle[tag]=write_zip(folder/(reg+'-'+tag+'-Azahar.zip'),{paths[k]:v for k,v in entries.items()})
        full[reg]=dict(title=TITLE[reg],predecessor=PACKS[reg],files=files,packages=bundle)
        print(reg,[(k,rec['sha256']) for k,rec in bundle.items()],flush=True)
    (dest/'mapping.json').write_text(json.dumps(full,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    (dest/'routes.tsv').write_text('\n'.join(rows)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':
    assert __debug__
    main(Path(sys.argv[1]))
