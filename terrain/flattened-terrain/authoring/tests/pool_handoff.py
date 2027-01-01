"""Build or independently replay the Ford Complete45 to Sunken Hollow pond delta."""
import argparse
from pathlib import Path
from collections import Counter,defaultdict
from struct import pack_into,unpack_from
from tempfile import TemporaryDirectory
import subprocess
import json

import numpy as np

from area_data import (actors, check, emd, items, layout, members, pa, read, romfs,
                       selected, sha, vec, IPS, MOD, SBC, TITLE)
from area_geometry import Layer
from dune_crests import read_zip,save
from native_profiles import INPUTS
from pool_contacts import BED,TOL,walk,contacts
from seaway_data import sy

BASE=Path('exports/Valor-R2-Ford-v1.2.4')
PIN='6754cd4125465f77011630698f40c512ae583721a159a3c0ad1a2b19bc2fcc01'
TARGET=Path('exports/Valor-R2-Pool-v1.2.6-test.3')
EDIT=('m02','m02a09','em_data','quest00','quest01')
STAGE={'m02a09d-a-'+k:SBC for k in ('g00','g00-shell','w00','w00-shell')}
ROOM={k:MOD for k in ('m02a09d','m02a09d-ko','m02a09d-kuro')}


def change(tag,before,after):
    source,target=map(layout.archive_members,(before,after))
    check(list(source)==list(target),'Directory order '+tag)
    result={}
    for key,(at,x,n,size) in source.items():
        _,p,m,new_size=target[key]
        check((size>>24)==(new_size>>24),'Flags')
        if before[x:x+n]==after[p:p+m]:
            check(size==new_size,'Unchanged header')
            continue
        name,kind=key
        leaf=name.rsplit('\\',1)[-1]
        a=layout.read_member(before,source[key])
        b=layout.read_member(after,target[key])
        check(a!=b and leaf not in result,'Recompressed or ambiguous member')
        check(len(a)==len(b) or (tag=='m02' and kind==SBC),'Unexpected stream resize')
        result[leaf]=dict(member=name,type=kind,before=sha(a),after=sha(b),beforeLength=len(a),length=len(b))
    return result


def patch_members(a,edits,kind):
    keys={key[0].rsplit('\\',1)[-1]:key for key in layout.archive_members(a) if key[1]==kind and key[0].rsplit('\\',1)[-1] in edits}
    check(set(keys)==set(edits),'Missing edit target')
    return layout.replace_members(a,{keys[k]:bytes(value) for k,value in edits.items()})


def gathering(stage,l):
    raw=selected(stage,{IPS})['m02d']
    sites=items.table(raw,'m02d')
    off=sites[9,'G2.1']
    point=vec(raw,off)
    baseline=float(sy([point],l.v,l.f[walk(l)])[0])
    check(off==2980 and abs(baseline-43.0674)<.001,'Unexpected grouped site')
    b=bytearray(raw)
    pack_into('<f',b,off+4,point[1]+BED-baseline)
    return patch_members(stage,{'m02d':b},IPS)


def positions(archives,l):
    rows=[]
    by_name={}
    for _,tag,name,data in members(archives):
        if tag=='em_data':
            offsets=defaultdict(set)
            for (stage,area,j),(_,_,p) in emd(data):
                offsets[p].add((stage,area))
            for o in offsets.values():
                check((2,9) not in o or len(o)==1,'Shared EMD location')
        for stage,r in actors(data,tag,name,{2:[9]}):
            check((stage,r.area)==(2,9),'Wrong route')
            by_name[tag,name]=data
            rows.append((tag,r))
    check(Counter(r.kind for tag,r in rows)=={'EMD':187,'Small':173,'Boss':4},'Actor totals')
    floor=sy([r.point for tag,r in rows],l.v,l.f[walk(l)])
    changed={t:{} for t in pa.TAGS}
    moves=[]
    high=[]
    for (tag,r),support in zip(rows,floor):
        if not np.isfinite(support) or support>=BED-.01:continue
        height=r.point[1]
        if height-support>500:
            check(r.kind=='Small' and r.species==71,'Unexpected aerial record')
            high.append({'archive':tag,'member':r.name,'xyzOffset':r.off,'point':r.point})
            continue
        check(r.kind in ('EMD','Small') and -.01<=height-support<20,'Unbounded placement adjustment')
        stream=changed[tag].setdefault(r.name,bytearray(by_name[tag,r.name]))
        check(vec(stream,r.off)==r.point,'Overlapping coordinate')
        pack_into('<f',stream,r.off+4,BED+height-support)
        q=vec(stream,r.off)
        check(q[::2]==r.point[::2] and abs(q[1]-height-BED+support)<TOL,'Movement')
        moves.append(dict(archive=tag,member=r.name,kind=r.kind,slot=r.slot,species=r.species,xyzOffset=r.off,
                          before=r.point,after=q,oldSupport=float(support)))
    check(len(high)==2 and Counter(x['archive'] for x in moves)=={'em_data':27,'quest00':15,'quest01':10},'Record budget')
    check([len(changed[k]) for k in pa.TAGS]==[13,9,19],'Member budget')
    out={t:patch_members(archives[t],updates,pa.EMD if t=='em_data' else pa.QUEST) for t,updates in changed.items()}
    replay=[(tag,r) for _,tag,name,d in members(out) for _,r in actors(d,tag,name,{2:[9]})]
    check(len(rows)==len(replay) and sum(r!=s for r,s in zip(rows,replay))==52,'Readback of actor edits')
    return out,dict(total=len(rows),unmovedAerial=high,records=moves)


def build(host,work,reg,old):
    with TemporaryDirectory(dir=work,prefix=reg+'-') as tmp:
        scratch=Path(tmp)
        for k in ('m02','m02a09'):
            (scratch/(k+'.arc')).write_bytes(old[k])
        subprocess.run([str(host.resolve()),'write',str(scratch.resolve())],check=True)
        arcs={k:(scratch/('next-'+k+'.arc')).read_bytes() for k in ('m02','m02a09')}
    g=Layer(read(old,2,9)['g00'])
    arcs['m02']=gathering(arcs['m02'],g)
    outcome,records=positions(old,g)
    arcs.update(outcome)
    return arcs,records


def run(host,root,checking):
    work=host.resolve().parent
    check(host.is_file() and root.exists()==checking,'Missing host or unsafe output directory')
    sums=(BASE/'SHA256SUMS.txt').read_bytes()
    check(sha(sums)==PIN,'Wrong base release')
    pins={p:h for h,p in (s.split('  ',1) for s in sums.decode().splitlines())}
    check(sha((BASE/'mapping.json').read_bytes())==pins['mapping.json'],'Wrong baseline mapping')
    mapping=json.loads((BASE/'mapping.json').read_bytes())
    results={}
    changes={}
    for reg in ('JPN','USA','EUR'):
        source=mapping[reg]
        name=source['packages']['Complete45']['path']
        check(sha((BASE/name).read_bytes())==pins[name]==source['packages']['Complete45']['sha256'],'Input pack')
        prior=read_zip(BASE/name)
        paths={n:f['path'] for n,f in source['files'].items()}
        check(len(prior)==45 and set(prior)==set(paths.values()) and
              not set(paths).intersection({'m02a05','m15a05','m17a07'}),'Route set')
        old={n:prior[p] for n,p in paths.items()}
        check(all(sha(old[k])==r['result'] for k,r in source['files'].items()),'Input path digest')
        arcs,record=build(host,work,reg,old)
        check(set(arcs)==set(EDIT),'Edit list')
        meta=dict(title=TITLE[reg],program=INPUTS[reg][1],base=pins[name],files={},packages={},members={},
                  placement=record,sourceInventory=PIN)
        game=romfs.Game(romfs.DEFAULT,reg.lower())
        for n,p in sorted(paths.items()):
            row=source['files'][n]
            data=arcs.get(n,old[n])
            meta['files'][n]=dict(path=p,previous=row['result'],result=sha(data),original=row['original'],
                                  action='replace' if n in EDIT else 'keep',length=len(data))
            if n in EDIT:
                path=p.split('/romfs/')[1]
                src=game.update if path in game.update.entries else game.base
                check(sha(src.get(path))==row['original'],'Retail archive mismatch '+reg+' '+path)
                meta['members'][n]=change(n,old[n],data)
        for tag,scope in [('m02',{**STAGE,'m02d':IPS}),('m02a09',ROOM)]:
            check({k:r['type'] for k,r in meta['members'][tag].items()}==scope,'Unexpected '+tag+' edit')
        check(all(len(meta['members'][n])==count for n,count in zip(pa.TAGS,[13,9,19])),'Placement members')
        meta['evidence']=contacts(reg,old,arcs,record['records'])
        results[reg]=meta
        changes[reg]={paths[k]:v for k,v in arcs.items()}
        print('PASS',reg,'54 paired edges, 12 gathering ranges, 364 positions, floor and wall replays',flush=True)
    check(results['USA']['members']==results['EUR']['members'],'Western member parity')
    for reg in ['USA','EUR']:
        check(results[reg]['evidence']['layers']==results['JPN']['evidence']['layers'],'Layer parity')
    if not checking:root.mkdir(parents=True,exist_ok=False)
    for reg,meta in results.items():
        prior=read_zip(BASE/mapping[reg]['packages']['Complete45']['path'])
        delta=changes[reg]
        for label,package in [('Delta45',delta),('Rollback',{p:prior[p] for p in delta}),('Complete45',{**prior,**delta})]:
            meta['packages'][label]=save(root,reg,label,package,checking)
    path=root/'mapping.json'
    text=json.dumps(results,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if not checking:path.write_bytes(text.encode())
    check(path.read_bytes()==text.encode(),'Replay metadata mismatch')
    print('PASS 9 ZIPs, 135 paths, 15 replaced, 120 identical',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',type=Path,required=True)
    parser.add_argument('--root',type=Path,default=TARGET)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    run(args.host,args.root,args.check)
