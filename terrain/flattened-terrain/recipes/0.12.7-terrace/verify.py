"""Verify the Steppe Area 08 handoff against the Vista source without editor dependencies."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack_from, pack_into
from zipfile import ZipFile
import json
import zlib

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'Valor-R2-Vista-0.12.6'
PIN='20f979ee9c3ce1467533f7512888495de00078926a565a27d466b4772692df19'
TITLES={'JPN':'000400000011D700','USA':'0004000000126300','EUR':'0004000000126100'}
CHANGED={'m01','m01a08','em_data','quest00','quest01'}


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
        if tag=='m01':
            if leaf=='m01d':
                expected=bytearray(x)
                check(key[1]==0x52776ab1 and x[:4]==b'IPS\0','Gathering table')
                for site in meta['placement']['sites']:
                    if site['table']!='m01d':continue
                    off=site['offset']
                    check(list(unpack_from('<3f',x,off))==site['before'] and site['before'][::2]==site['after'][::2],'Site')
                    pack_into('<f',expected,off+4,site['after'][1])
                check(y==expected,'Unexpected gathering word')
            elif leaf=='m01a08d-info':
                check(key[1]==0x65375d5 and x[:4]==b'SIS\0' and len(x)==len(y)==308,'Arrival table')
                allowed=[12]
                check(all(any(o<=j<o+4 for o in allowed)for j,(a0,b0) in enumerate(zip(x,y))if a0!=b0),'SIS scope')
            else:
                check(key[1]==0x51fc779f and leaf in {'m01a08d-a-'+k for k in ['g00','g00-shell','w00','w00-shell','cam']},'Collision')
                check(digest(y)==meta['evidence']['layers'][leaf[len('m01a08d-a-'):]]['raw'],'SBC identity')
        elif tag=='m01a08':
            check(key[1]==0x58a15856 and leaf=='m01a08d','Model set')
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
    check(actual['mapping.json']=='57be893973e8609a050dbaa4841c2e64a7bf522544c8c78a23f13b73d067c525','Approved mapping')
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
        check(Counter(r['kind'] for r in item['placement']['records'])=={'EMD':308,'Boss':10,'Invader':1,'Small':148},'Actor totals')
        check(len(item['placement']['sites'])==16,'Collection count')
        check(item['files']['m01a07']['result']==item['evidence']['unchanged07'],'Area 07 identity')
        audit=item['evidence']
        for key,ok,count in [('removedFront',0,360),('rear',253,270)]:
            x=audit['controls'][key]
            check((x['current'],x['approaches'],x['maxError'])==(ok,count,0.),'Contact replay')
        check(audit['grip']['removedFront']['current']==0 and audit['grip']['rear']['current']==42,'Climb')
        check(audit['art']['prop']['retail']['redSamples']==audit['art']['prop']['Terrace']['redSamples']==[[55,18,3]]*2,'Paint')
        for name in ('sites','records'):
            for row in item['placement'][name]:
                check(row['changed']==(row['before']!=row['after']),'Coordinate mask')
                check(abs(row['after'][1]-row['currentFloor']-row['before'][1]+row['previousFloor'])<.004,'Grounding')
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
