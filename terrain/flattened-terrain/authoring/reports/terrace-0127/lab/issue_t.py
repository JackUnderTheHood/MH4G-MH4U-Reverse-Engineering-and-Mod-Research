"""Compile all three independent Terrace resource transfers and re-read each archive."""
from probe_t import *
from artcheck_t import proof
from assess import lattice,coverage
from vista import STAGE
import argparse
def changes(k,a,b):
    before=layout.archive_members(a)
    after=layout.archive_members(b)
    check(list(before)==list(after),'Directory order')
    out={}
    for key in before:
        _,i,p,u=before[key];_,j,q,v=after[key]
        x=a[i:i+p];y=b[j:j+q]
        check(u>>24==v>>24,'Member settings')
        if x==y:
            check(u==v,'Length tag')
            continue
        name,t=key
        leaf=name.rsplit('\\',1)[-1]
        d=layout.read_member(a,before[key]);e=layout.read_member(b,after[key])
        check(d!=e and leaf not in out and (t==SBC or len(d)==len(e)),'Member edit')
        out[leaf]=dict(member=name,type=t,before=sha(d),after=sha(e),beforeLength=len(d),length=len(e))
    return out
def prior_report(s,report):
    # The compiler starts at the pinned Pond geometry so that the topology
    # stays stable. Account against Vista for the actual incremental update.
    before=s.par['placement']
    for name,fields in [('records',('archive','member','xyzOffset')),('sites',('table','id','offset')),('gates',('to',))]:
        def token(r):return tuple(r[k]for k in fields)
        older={token(r):r for r in before[name]}
        check(set(older)==set(map(token,report[name])) and len(before[name])==len(report[name]),'Record keys')
        for row in report[name]:
            prev=older[token(row)]
            if name=='gates':
                row['previousSupport']=prev['currentSupport']
                for part in ('exit','arrival'):
                    check(np.array_equal(row[part][::2],prev[part][::2]),'Travel axis')
                    row['previous'+part.title()]=prev[part]
                    if row['to']==7:check(np.array_equal(row[part],prev[part]),'Upper approach')
                row['changed']=any(not np.array_equal(row[part],prev[part])for part in ('exit','arrival'))
            else:
                row['previousFloor']=prev['currentFloor']
                row['before']=prev['after']
                row['changed']=not np.array_equal(row['after'],row['before'])
                check(np.array_equal(row['before'][::2],row['after'][::2]),'XZ drift')
                check(abs(row['before'][1]-row['previousFloor']-row['after'][1]+row['currentFloor'])<.004,'Relative height')
    return report
def build_region(reg):
    s=Assets(reg,True)
    arcs,detail=pos.compile_area(s,revised_room(s))
    detail=prior_report(s,detail)
    root=s.par
    meta=dict(title=TITLE[reg],program=INPUTS[reg][1],base=root['packages']['Complete45']['sha256'],files={},packages={},
              placement=detail,sourceInventory=PIN,members={})
    check(set(s.prior)==set(s.paths) and len(s.paths)==45 and not set(s.paths).intersection({'m02a05','m15a05','m17a07'}),'Route map')
    for k,path in sorted(s.paths.items()):
        data=arcs.get(k,s.prior[k]);row=root['files'][k]
        meta['files'][k]=dict(path=path,previous=row['result'],result=sha(data),original=row['original'],
                              action='replace' if k in EDIT else 'keep',length=len(data))
        if k in EDIT:meta['members'][k]=changes(k,s.prior[k],data)
        check((s.prior[k]!=data)==(k in EDIT),'Only five resources')
    check({k:v['type'] for k,v in meta['members']['m01'].items()}=={**{CODE+'-a-'+k:SBC for k in LAYERS},
        CODE+'-info':SIS,'m01d':IPS},'Common resources')
    check(list(meta['members']['m01a08'])==[CODE],'Main draw only')
    for k in pa.TAGS:
        check(set(meta['members'][k])=={v['member']for v in detail['records']if v['changed']and v['archive']==k},'Actor members')
    raw=read(arcs,1,8)
    previous7=read(s.prior,1,7)
    new7=read({**s.prior,**arcs},1,7)
    for k in previous7:
        if k!='sites':check(previous7[k]==new7[k],'Area 07 '+k)
    for (n,name),o in items.table(previous7['sites'],STAGE).items():
        if n!=8:check(previous7['sites'][o:o+12]==new7['sites'][o:o+12],'Non-target site')
    meta['evidence']=replay(s,raw,detail)
    meta['evidence']['art']=proof(s,raw)
    samples=lattice(38)
    q,delta,cover,ids=coverage(raw,samples,False)
    check(np.isfinite(delta).all(),'Missing soil within the test polygon')
    meta['evidence']['skin']=dict(samples=len(delta),missing=0,absErrorP95=round(float(np.percentile(abs(delta),95)),4),
                                outside40=int((abs(delta)>40.).sum()),coverOver40=int((cover>40.).sum()))
    meta['evidence']['unchanged07']=sha(s.prior['m01a07'])
    print('PASS',reg,'changed members',{k:len(v)for k,v in meta['members'].items()},'skin',meta['evidence']['skin'],flush=True)
    return meta,{s.paths[k]:v for k,v in arcs.items()}
def release(root,checking):
    check(not (root/'mapping.json').exists() or checking,'Refuse to replace an issued master')
    results={};packs={}
    for reg in ('JPN','USA','EUR'):
        results[reg],packs[reg]=build_region(reg)
    check(results['USA']['members']==results['EUR']['members'],'Western parity')
    for reg in ['USA','EUR']:
        a=results['JPN'];b=results[reg]
        for k in LAYERS:check(a['evidence']['layers'][k]['geometry']==b['evidence']['layers'][k]['geometry'],'Regional topology')
        check(a['evidence']['grip']==b['evidence']['grip'] and a['evidence']['controls']==b['evidence']['controls'],'Regional approach replay')
    for reg in results:
        prior=read_zip(BASE/reference()[reg]['packages']['Complete45']['path'])
        d=packs[reg]
        for tag,files in [('Delta45',d),('Rollback',{k:prior[k]for k in d}),('Complete45',{**prior,**d})]:
            results[reg]['packages'][tag]=save(root,reg,tag,files,checking)
    data=(json.dumps(results,sort_keys=True,default=encode,allow_nan=False,indent=2)+'\n').encode()
    path=root/'mapping.json'
    if not checking:path.write_bytes(data)
    check(path.read_bytes()==data,'Replay result drift')
    print('PASS',sha(data),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    p.add_argument('--output',type=Path,default=TARGET)
    a=p.parse_args()
    release(a.output.resolve(),a.check)
