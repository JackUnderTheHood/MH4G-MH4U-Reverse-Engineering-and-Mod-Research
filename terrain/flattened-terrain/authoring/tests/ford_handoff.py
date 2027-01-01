"""Merge the Steppe 04 ford into the pinned Dunes Complete45 release, without replacing unrelated quests."""
from pathlib import Path
from struct import pack_into, unpack_from
from collections import Counter
import argparse
import json

from area_data import check, layout, sha, TITLE, romfs, SBC, SDL, MOD
from dune_crests import read_zip, save
from native_profiles import INPUTS
from ford_contacts import validate

BASE = Path('exports/Valor-R2-Dunes-v1.2.3')
PIN = '0593539529009109a8d6d811525845e66bc3f4d8d6cb982df36140c677aadcd9'
REF = Path('exports/Steppe-Fields-v0.8.2')
SRC = Path('exports/Steppe-Fields-v0.8.3')
ROOT = Path('exports/Valor-R2-Ford-v1.2.4')
EDIT = ('m01','m01a04','quest00','quest01')
PROPS = {'k00m00':MOD,'k01m00':MOD,'m01a04d-k00':SDL,'m01a04d-k01':SDL}
SCOPE = {
    'm01':{**PROPS,'m01a04d-info':0x65375d5,**{'m01a04d-a-'+k:SBC for k in ('g00','w00','g00-shell','w00-shell','cam')}},
    'm01a04':{**PROPS,'m01a04d':MOD,'m01a04d-e00':SDL,'m01a04d-e01':SDL}}
LOCATIONS = {
    'JPN':(0x640,0x668,0xce8,0xc68,0x728),
    'West':(0x1440,0x1288,0x1908,0x1a48,0x1428)}


def fields(folder,region):
    def load(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    result=[]
    for platform in ('Azahar','Luma3DS'):
        root,=folder.glob('*-Lit04-'+platform+'-all')
        f,=root.glob(region+'-*.zip')
        contents=read_zip(f)
        arcs={Path(k).stem:v for k,v in contents.items()}
        check(len(arcs)==len(contents)==9,'Steppe routes')
        meta,=[i for i in load(root/'fields.json')['regions'] if i['region']==region]
        m=root/meta['manifest']
        area,=[a for a in load(m)['areas'] if a['area']=='m01a04']
        result.append((arcs,area,load(m.parent/'placements.json')['records']))
    check(result[0]==result[1],'Platform mismatch')
    return result[0]


def placement(region,a,b):
    _,old,rows=a
    _,new,updated=b
    check(len(rows)==len(updated)==1997 and sum(p['area']==4 for p in rows)==469,'Placement count')
    g,h=[x['gathering']['sites'] for x in (old,new)]
    check(len(g)==len(h)==13,'Gathering count')
    for u,v in zip(g,h):
        check({**u,'newSupport':v['newSupport']}==v and abs(u['newSupport']-v['newSupport']) < .0001,'Gathering drift')
    gates=[{k:v for k,v in p.items() if k!='outputFace'} for p in new['landings']]
    check(len(gates)==4 and gates==[{k:v for k,v in p.items() if k!='outputFace'} for p in old['landings']],'Landings')
    changes={k:{} for k in ('quest00','quest01','em_data')}
    off=LOCATIONS['JPN' if region=='JPN' else 'West']
    expected=list(zip(('m00201','m00205','m00205','m00206','m10103'),off))
    seen=[]
    for p,q in zip(rows,updated):
        check(all(p[k]==q[k] for k in ('archive','member','offset','kind','species','area','previous','reviewShell','reviewPrimary')),'Actor changed')
        if p['result']==q['result']:continue
        check(p['area']==4 and p['result'][::2]==q['result'][::2] and not (q['reviewPrimary'] or q['reviewShell']),'Actor exception')
        archive=('quest00','quest01','em_data')[p['archive']]
        y,z=p['result'][1],q['result'][1]
        if archive=='em_data':
            check(p['kind']=='EMD' and abs(y-z)<.00004,'Material EMD move')
        else:
            check(p['kind']=='Small' and abs(q['newBed']+200)<.0001,'Non-small or floating actor')
            seen.append((p['member'],p['offset']))
            check((p['species'],y,z)==((56,711.0514,-200) if len(seen)==1 else (68,797.711548,-106.373871)),'Vertical delta')
        changes[archive].setdefault(p['member'],[]).append(dict(xyz=p['offset'],before=y,after=z))
    check(seen==expected and {k:len(v) for k,v in changes['em_data'].items()}=={'em020':2,'em090':2,'em103':1},'Placement scope')
    return dict(gathering=len(g),landings=gates,counts=dict(Counter(x['kind'] for x in rows if x['area']==4)),
                total=len(rows),localY=changes,retainEmData=True)


def fragment(data,row):
    _,offset,size,_=row
    return data[offset:offset+size]


def diff(name,before,after):
    a,b=map(layout.archive_members,(before,after))
    check(list(a)==list(b),'Directory '+name)
    result={}
    for t in a:
        check(a[t][3]==b[t][3] or name in SCOPE,'Length changed '+str(t))
        if fragment(before,a[t])==fragment(after,b[t]):
            check(a[t][3]==b[t][3],'Size flags')
            continue
        x,y=layout.read_member(before,a[t]),layout.read_member(after,b[t])
        check(x!=y,'Unnecessary recompression '+str(t))
        leaf=t[0].split('\\')[-1]
        check(leaf not in result,'Ambiguous member')
        if name in SCOPE:
            check('\\m01a04d\\' in t[0],'Other room changed')
            if leaf=='m01a04d-info':
                check(len(x)==len(y)==260 and x[:12]+x[16:]==y[:12]+y[16:] and
                      abs(unpack_from('<f',x,12)[0]-unpack_from('<f',y,12)[0])<.002,'Unexpected SIS edit')
        result[leaf]=dict(member=t[0],type=t[1],before=sha(x),after=sha(y))
    if name in SCOPE:check({k:v['type'] for k,v in result.items()}==SCOPE[name],'Map scope '+name)
    return dict(total=len(a),changed=result)


def actors(name,prior,old,new,moves):
    evidence=diff(name,old,new)
    check(set(evidence['changed'])==set(moves),'Actor members')
    a,b,c=map(layout.archive_members,(prior,old,new))
    check(list(a)==list(b)==list(c),'Actor member ordering')
    pos=12+80*len(a)
    out=bytearray(prior[:pos])
    for t,(offset,start,size,flags) in a.items():
        check(start>=pos and b[t][3]==c[t][3] and (name=='em_data' or flags==b[t][3]),'Unexpected ARC layout')
        out.extend(prior[pos:start])
        data=fragment(prior,a[t])
        leaf=t[0].split('\\')[-1]
        if leaf in moves and t[0]==evidence['changed'][leaf]['member'] and t[1]==evidence['changed'][leaf]['type']:
            v,w=layout.read_member(old,b[t]),layout.read_member(new,c[t])
            copy=bytearray(v)
            for row in moves[leaf]:
                at=row['xyz']+4
                y,z=(unpack_from('<f',buf,at)[0] for buf in (v,w))
                check(abs(y-row['before'])<.00004 and abs(z-row['after'])<.00004,'Y declaration')
                if name=='em_data':
                    check(abs(y-z)<=.000016 and layout.read_member(prior,a[t])[at:at+4]==v[at:at+4],'Unexpected EMD drift')
                copy[at:at+4]=w[at:at+4]
            check(copy==w,'Other actor bytes changed')
            if name!='em_data':
                check(layout.read_member(prior,a[t])==v,'Quest conflicts with Complete45')
                data=fragment(new,c[t])
        pack_into('<I',out,offset+68,len(data))
        pack_into('<I',out,offset+76,len(out))
        out.extend(data)
        pos=start+size
    out.extend(prior[pos:])
    result=bytes(out)
    if name=='em_data':check(result==prior,'Unintended EMD write')
    else:check(diff(name,prior,result)==evidence,'Merged quest read-back')
    return result


def run(root,checking):
    sums=(BASE/'SHA256SUMS.txt').read_bytes()
    check(sha(sums)==PIN,'Pinned Dunes baseline')
    pins={p:h for h,p in (line.split('  ',1) for line in sums.decode().splitlines())}
    check(sha((BASE/'mapping.json').read_bytes())==pins['mapping.json'],'Dunes mapping')
    mapping=json.loads((BASE/'mapping.json').read_bytes())
    result={}
    for reg in ('JPN','USA','EUR'):
        entry=mapping[reg]
        ref=entry['packages']['Complete45']['path']
        check(pins[ref]==sha((BASE/ref).read_bytes()),'Baseline ZIP')
        prior=read_zip(BASE/ref)
        paths={n:r['path'] for n,r in entry['files'].items()}
        check(entry['title']==TITLE[reg] and len(paths)==45 and set(paths.values())==set(prior)
              and not {'m02a05','m15a05','m17a07'}.intersection(paths),'Route set')
        old={n:prior[p] for n,p in paths.items()}
        a,b=fields(REF,reg),fields(SRC,reg)
        check({n for n in a[0] if a[0][n]!=b[0][n]}==set(EDIT)|{'em_data'},'Field delta')
        check(all(old[n]==a[0][n] for n in SCOPE),'Wrong lit preset')
        proof=placement(reg,a,b)
        new={n:b[0][n] for n in SCOPE}
        for name,moves in proof['localY'].items():
            data=actors(name,old[name],a[0][name],b[0][name],moves)
            if name in EDIT:new[name]=data
        game=romfs.Game(romfs.DEFAULT,reg.lower())
        original={}
        meta=dict(title=TITLE[reg],program=INPUTS[reg][1],base=pins[ref],files={},packages={},members={},placement=proof)
        for n,p in sorted(paths.items()):
            row=entry['files'][n]
            check(sha(prior[p])==row['result'],'Base ARC '+p)
            output=new.get(n,prior[p])
            meta['files'][n]=dict(path=p,previous=row['result'],result=sha(output),original=row['original'],
                                  action='replace' if n in EDIT else 'keep',length=len(output))
            if n in EDIT:
                local=p.split('/romfs/')[1]
                src=game.update if local in game.update.entries else game.base
                original[n]=src.get(local)
                check(sha(original[n])==row['original'] and output!=old[n],'Local source or no change '+p)
                meta['members'][n]=diff(n,old[n],output)
        meta['evidence']=validate(reg,old,new,original)
        result[reg]=meta
        print('PASS',reg,'local sources, stage, room, four quest members, all switch states',flush=True)
    if not checking:root.mkdir(parents=True,exist_ok=False)
    for reg,meta in result.items():
        prior=read_zip(BASE/mapping[reg]['packages']['Complete45']['path'])
        paths={n:r['path'] for n,r in meta['files'].items()}
        a,b=fields(REF,reg)[0],fields(SRC,reg)[0]
        delta={paths[n]:b[n] for n in SCOPE}
        for n in ('quest00','quest01'):
            delta[paths[n]]=actors(n,prior[paths[n]],a[n],b[n],meta['placement']['localY'][n])
        check(all(sha(data)==meta['files'][Path(p).stem]['result'] for p,data in delta.items()),'Assembly')
        for label,data in [('Delta45',delta),('Rollback',{k:prior[k] for k in delta}),('Complete45',{**prior,**delta})]:
            meta['packages'][label]=save(root,reg,label,data,checking)
    path=root/'mapping.json'
    text=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if not checking:path.write_bytes(text.encode())
    check(path.read_bytes()==text.encode(),'Independent replay report mismatch')
    print('PASS all nine ZIPs, 135 routes, 12 changed, 123 identical')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    p.add_argument('--root',type=Path,default=ROOT)
    args=p.parse_args()
    run(args.root,args.check)
