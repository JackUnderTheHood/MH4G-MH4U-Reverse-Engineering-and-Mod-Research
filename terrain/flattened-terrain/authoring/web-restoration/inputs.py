"""Prepare otherwise immutable inputs for the restricted editor repair host."""
from pathlib import Path
import sys
from zipfile import ZipFile
from area_data import romfs,packet,TITLE,sha
PACKS={'JPN':'f073abae61cfd23f5d55b4dc7a96d6a9cd3530135cc6d988d4907ca4484b05ec',
'USA':'e788b2c0e69079359bc30e0f850367d5ba718439ddc54e12177d69311e6e6ef4',
'EUR':'836cbb1c0227ead363dc0fd9f2a69d99cd6540c8df6805a0dc6d0d01cacd4e86'}
BASE=Path('exports/Valor-R2-Terrain-0.12.2/Azahar')
def baseline(region):
    z=BASE/(region+'-Complete-Azahar.zip')
    assert sha(z.read_bytes())==PACKS[region]
    with ZipFile(z) as f:
        assert len(f.namelist())==47
        paths={Path(i).stem:i for i in f.namelist()}
        assert len(paths)==47
        return paths,{k:f.read(p) for k,p in paths.items()}
def source(region,paths):
    game=romfs.Game(romfs.DEFAULT,region.lower())
    result={}
    for key,path in paths.items():
        item=path.split('/romfs/')[1]
        updated=item in game.update.entries
        assert updated==(region=='JPN' and key in ('quest00','quest01'))
        result[key]=(game.update if updated else game.base).get(item)
    return result
def prepare(run,work):
    work.mkdir(parents=True,exist_ok=False)
    for region in TITLE:
        paths,base=baseline(region)
        stock=source(region,paths)
        fresh,manifest,actors=packet(run,region)
        assert len(fresh)==39 and set(k for k in fresh if fresh[k]!=base[k])=={'m02','m15','quest00','quest01','em_data'}
        for mode,content in [('stock',stock),('input',{**base,**fresh})]:
            dest=work/region/mode
            dest.mkdir(parents=True)
            for key in ['m01','m02','m15','m01a09','m02a04','m15a04']:
                (dest/(key+'.arc')).write_bytes(content[key])
        print(region,'preflight ok',flush=True)
if __name__=='__main__':
    prepare(Path(sys.argv[1])/'Custom-Azahar-Steppe081',Path(sys.argv[2]))
