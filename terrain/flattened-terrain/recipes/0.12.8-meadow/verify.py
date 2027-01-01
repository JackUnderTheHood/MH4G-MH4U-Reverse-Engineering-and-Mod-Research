"""Verify the Steppe Area 08 handoff against the Terrace source without editor dependencies."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile
import json
import zlib

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'Valor-R2-Terrace-0.12.7'
PIN='0979086958ecb49a879901fea7fcbddc53344e4e215a260d61d62c4cad8cd175'
TITLES={'JPN':'000400000011D700','USA':'0004000000126300','EUR':'0004000000126100'}
CHANGED={'m01a08'}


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


def draws(d):
    check(d[:4]==b'MOD\0' and unpack_from('<H',d,8)[0]==58,'58 mesh groups')
    n,k,t,sz=unpack_from('<4I',d,12)
    table,vb,ib=unpack_from('<3I',d,52)
    check(vb+sz==ib and ib+(k-1)*2==len(d) and sz==n*28,'Mesh spans')
    faces=Counter()
    streams={}
    next_vertex=0
    for g in range(58):
        p=table+g*48
        count=unpack_from('<H',d,p+2)[0]
        first,off=unpack_from('<II',d,p+12)
        index,length=unpack_from('<II',d,p+24)
        check(first==next_vertex and off==0 and index+length<k,'Draw slice')
        next_vertex+=count
        s=streams[g]=d[vb+first*28:vb+next_vertex*28]
        ids=unpack_from('<%dH'%length,d,ib+index*2)
        check(min(ids)>=first and max(ids)<next_vertex,'Vertex address')
        points=[s[o:o+12]+s[o+15:o+16]+s[o+27:o+28]for o in range(0,len(s),28)]
        for i in range(length-2):
            triplet=ids[i:i+3]
            if len(set(triplet))<3:continue
            a,b,c=(points[j-first]for j in triplet)
            if i&1:a,c=c,a
            faces[min(a+b+c,b+c+a,c+a+b)]+=1
    check(sum(faces.values())==t and n==next_vertex,'Strip counts')
    return faces,streams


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
        check(tag=='m01a08' and key[1]==0x58a15856 and leaf=='m01a08d','Model set')
        before,old=draws(x)
        after,new=draws(y)
        stats=meta['evidence']['meadow']
        check(before==after and sum(after.values())==10590,'Exact oriented XYZ and alpha')
        check(sorted(k for k in old if old[k]==new[k])==stats['preservedStreams'],'Preserved streams')
        check({31,51,19,21}.issubset(stats['preservedStreams']),'Prop and scenery')
        check(len(x)==stats['originalBytes'] and len(y)==stats['finalBytes'],'Draw geometry')
        check(stats['redSamples']==[[55,18,3]]*2,'Retained paint')
    return len(a)


def verify():
    sums=(ROOT/'SHA256SUMS.txt').read_text().splitlines()
    actual={p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in ROOT.rglob('*')
            if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts}
    check(sorted(sums)==sorted(h+'  '+k for k,h in actual.items()),'Inventory')
    source=(BASE/'SHA256SUMS.txt').read_bytes()
    check(digest(source)==PIN,'Unapproved predecessor')
    pins={p:h for h,p in (s.split('  ',1) for s in source.decode().splitlines())}
    check(actual['mapping.json']=='a3bd15d5bd96d41b073ed7fdca14320f020fd22fef7659bb75f2f6c0e003aa8c','Approved mapping')
    mapping=json.loads((ROOT/'mapping.json').read_bytes())
    for region,title in TITLES.items():
        item=mapping[region]
        path='Azahar/'+region+'-Complete45-Azahar.zip'
        check(digest((BASE/path).read_bytes())==pins[path]==item['base'],'Wrong base '+region)
        check(item['sourceInventory']==PIN and set(item['members'])==CHANGED,'Inventory and member scope')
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
                check(not row['changed'] and row['before']==row['after'],'No placement edits')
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
        print('PASS',region,'45 routes, 1 replacement, 44 identical, reversible,',count,'ARC members')
    print('PASS',len(sums),'files')


if __name__=='__main__':
    verify()
