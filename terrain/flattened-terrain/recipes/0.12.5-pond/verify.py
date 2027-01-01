"""Verify the Sunken Hollow 09 handoff against the Ford source without editor dependencies."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack_from, pack_into
from zipfile import ZipFile
import json
import zlib

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'Valor-R2-Ford-v1.2.4'
PIN='6754cd4125465f77011630698f40c512ae583721a159a3c0ad1a2b19bc2fcc01'
TITLES={'JPN':'000400000011D700','USA':'0004000000126300','EUR':'0004000000126100'}
CHANGED={'m02','m02a09','em_data','quest00','quest01'}


def check(value,name):
    if not value:raise ValueError(str(name))


def digest(value):
    return sha256(value).hexdigest()


def unzip(p):
    with ZipFile(p) as z:
        check(len(z.namelist())==len(set(z.namelist())),'Path collision')
        return {n:z.read(n) for n in z.namelist()}


def entries(d):
    check(d[:6]==b'ARC\0\x13\0','ARC v19')
    out={}
    for n in range(unpack_from('<H',d,6)[0]):
        name,kind,size,raw,offset=unpack_from('<64s4I',d,12+n*80)
        name=name.split(b'\0')[0].decode('ascii')
        block=d[offset:offset+size]
        check(len(block)==size and (name,kind) not in out,'Member span')
        out[name,kind]=(raw,block)
    return out


def compare(tag,old,new,meta):
    a,b=entries(old),entries(new)
    check(list(a)==list(b),'Member order')
    changed=meta['members'][tag]
    check({k for k in a if a[k]!=b[k]}=={(v['member'],v['type']) for v in changed.values()},'Changed entries')
    for leaf,r in changed.items():
        key=r['member'],r['type']
        check(key[0].rsplit('\\',1)[-1]==leaf and (a[key][0]>>24)==(b[key][0]>>24),'Header flags')
        x,y=zlib.decompress(a[key][1]),zlib.decompress(b[key][1])
        check(digest(x)==r['before'] and digest(y)==r['after'],'Decoded member '+leaf)
        check(len(x)==(a[key][0]&0xffffff) and len(y)==(b[key][0]&0xffffff),'Length')
        if tag=='m02':
            if leaf=='m02d':
                check(key[1]==0x52776ab1 and x[:4]==b'IPS\0' and x[:2984]+x[2988:]==y[:2984]+y[2988:],'Gathering only')
            else:
                check(key[1]==0x51fc779f and leaf in {'m02a09d-a-'+k for k in ['g00','g00-shell','w00','w00-shell']},'Room collision')
        elif tag=='m02a09':
            check(key[1]==0x58a15856 and leaf in {'m02a09d','m02a09d-ko','m02a09d-kuro'},'Model set')
        else:
            check(key[1]==(0xa0e48d4 if tag=='em_data' else 0x1bbfd18e),'Actor kind')
            expected=bytearray(x)
            for e in meta['placement']['records']:
                if e['archive']!=tag or e['member']!=leaf:continue
                xyz=e['xyzOffset']
                check(list(unpack_from('<3f',x,xyz))==e['before'] and e['before'][::2]==e['after'][::2],'Source XYZ')
                pack_into('<f',expected,xyz+4,e['after'][1])
            check(y==expected,'Unexpected actor edit')
    return len(a)


def verify():
    sums=(ROOT/'SHA256SUMS.txt').read_text().splitlines()
    actual={p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in ROOT.rglob('*')
            if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts}
    check(sorted(sums)==sorted(h+'  '+k for k,h in actual.items()),'Inventory')
    source=(BASE/'SHA256SUMS.txt').read_bytes()
    check(digest(source)==PIN,'Unapproved predecessor')
    pins={p:h for h,p in (s.split('  ',1) for s in source.decode().splitlines())}
    mapping=json.loads((ROOT/'mapping.json').read_bytes())
    for region,title in TITLES.items():
        item=mapping[region]
        path='Azahar/'+region+'-Complete45-Azahar.zip'
        check(digest((BASE/path).read_bytes())==pins[path]==item['base'],'Wrong base '+region)
        origin=unzip(BASE/path)
        files=item['files']
        check(item['title']==title and len(files)==len(origin)==45 and
              not {'m02a05','m15a05','m17a07'}.intersection(files),'Scope')
        for n,row in files.items():
            loc='' if region=='JPN' or n=='em_data' else 'loc/'
            key='load/mods/'+title+'/romfs/'+loc+'data/'+n+'.arc'
            check(row['path']==key and digest(origin[key])==row['previous'],key)
            check((row['previous']!=row['result'])==(row['action']=='replace')==(n in CHANGED),key)
        check(Counter(r['archive'] for r in item['placement']['records'])=={'em_data':27,'quest00':15,'quest01':10},'Actor totals')
        packs={}
        for label,meta in item['packages'].items():
            check(meta['sha256']==actual[meta['path']],label)
            packs[label]=unzip(ROOT/meta['path'])
            check(len(packs[label])==meta['entries'],label)
        a,b,c=[packs[n] for n in ['Delta45','Rollback','Complete45']]
        check(set(a)==set(b)=={files[n]['path'] for n in CHANGED},'Delta scope')
        check({**origin,**a}==c and {**c,**b}==origin,'Reversibility')
        check(all(digest(c[row['path']])==row['result'] and len(c[row['path']])==row['length']
                  for row in files.values()),'Output '+region)
        count=sum(compare(n,origin[files[n]['path']],c[files[n]['path']],item) for n in sorted(CHANGED))
        print('PASS',region,'45 routes, 5 replacements, 40 identical, reversible,',count,'ARC members')
    print('PASS',len(sums),'files')


if __name__=='__main__':
    verify()
