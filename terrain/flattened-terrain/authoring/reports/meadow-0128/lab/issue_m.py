"""Build one visual-only overlay from each approved, region-specific master."""
from weave_m import *
import argparse
import copy

def delta(a,b):
    before=layout.archive_members(a)
    after=layout.archive_members(b)
    check(list(before)==list(after),'Archive directory')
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
        check(d!=e and leaf==CODE and t==MOD and not out,'One MOD')
        out[leaf]=dict(member=name,type=t,before=sha(d),after=sha(e),beforeLength=len(d),length=len(e))
    check(list(out)==[CODE],'Room delta')
    return out
def directed(stream,idx,groups=None):
    tris=stream[idx]
    def token(t):
        a,b,c=map(bytes,t)
        return min(a+b+c,b+c+a,c+a+b)
    if groups is None:return Counter(token(t)for t in tris)
    return Counter((i,token(t))for i,t in zip(groups,tris))

def inspect(s,body):
    v,f,g,o,st,fg=model(body)
    data=corners(body,o)
    dst,base,patch,live,remap=grade_stream(s,4)
    faces=s.f
    check(np.isfinite(v).all() and (st==28).all()and len(f)==len(s.f)==get('<I',s.d,20)[0]==10590,'Shape')
    check(directed(s.stream[:,:12],faces)==directed(data[:,:12],f),'Directed positions')
    check(directed(s.stream[:,[ *range(12),15,27]],faces)==directed(data[:,[ *range(12),15,27]],f),'Winding and alpha')
    expected=base[faces]
    expected[live]=patch[faces[live]]
    ids=np.arange(len(expected)*3).reshape(-1,3)
    check(directed(expected.reshape(-1,28),ids,dst)==directed(data,f,fg),'Face attributes and materials')
    check(np.isfinite(bytesurf(data[:,16:24])).all(),'UV')
    for i in range(58):
        at=s.tab+48*i
        check(all(s.d[at+a:at+b]==body[at+a:at+b]for a,b in [(0,2),(4,12),(20,24),(32,48)]),'Group flags')
        check(np.unique(g[f[fg==i]]).tolist()==[i],'Strip owner')
    unchanged=[]
    for i in range(58):
        if np.array_equal(s.stream[s.g==i],data[g==i]):
            unchanged.append(i)
    check({19,21,31,51,*RIGID}<=set(unchanged),'Backdrop, climb face, prop and horizon')
    paint=[]
    for i in (5832,5833):
        seen=data[(v==s.v[i]).all(1)&(g==s.g[i])]
        check(any(np.array_equal(a,s.stream[i])for a in seen),'Retail stain tone')
        paint.append(s.stream[i,24:27].tolist())
    check(paint==[[55,18,3]]*2,'Contact paint')
    q=s.stream[faces]
    edits=np.any(q!=expected,axis=(1,2))|remap
    topo=directed(data[:,:12],f)
    geom=sha(b''.join(sorted(topo.elements())))
    points=s.v[faces[remap]]
    rgb=expected[:,:,24:27].astype(float)
    return dict(directedPositionSHA=geom,groups=58,triangles=len(f),oldVertices=len(s.v),vertices=len(v),preservedStreams=unchanged,
        remapped=int(remap.sum()),field=int(live.sum()),changedFaces=int(edits.sum()),
        remapFrom={int(k):int(a) for k,a in Counter(s.fg[remap]).items()},remapTo=23,positionOrAlphaEdits=0,
        originalBytes=len(s.d),finalBytes=len(body),affectedGroups=sorted(map(int,set(s.fg[edits]))),
        rgbFaces=int((q[:,:,24:27]!=rgb).any((1,2)).sum()),uvFaces=int((q[:,:,16:24]!=expected[:,:,16:24]).any((1,2)).sum()),
        normalFaces=int((q[:,:,12:15]!=expected[:,:,12:15]).any((1,2)).sum()),
        remapY=[float(points[:,:,1].min()),float(points[:,:,1].max())],redSamples=paint,
        stamp=dict(view='QQ20261224-005903',screenshotSHA='3b395ae1f111f45c10ffcb52b1a9b052bfc4ad7c762a0d92b29816565b0dfa9c'))

def new_plan(s):
    meta=copy.deepcopy(s.info)
    meta.update(base=s.info['packages']['Complete45']['sha256'],sourceInventory=PIN,packages={},members={})
    meta['evidence']['inherited']='The geometry, approach and prop measurements are from the unchanged Terrace collision and placement master. Art IDs in that measurement refer to Terrace.'
    for k,line in meta['files'].items():
        line.update(previous=line['result'],action='keep')
    for pool in ['records','sites']:
        for line in meta['placement'][pool]:
            line.update(before=line['after'],changed=False,previousFloor=line['currentFloor'])
    for line in meta['placement']['gates']:
        line.update(previousSupport=line['currentSupport'],previousExit=line['exit'],previousArrival=line['arrival'],changed=False)
    meta['placement']['scene']['inheritedFrom']='Terrace 0.12.7 base, see evidence.meadow for this revision'
    return meta

def release(root,checking):
    check(not (root/'mapping.json').exists()or checking,'No replacement of existing releases')
    root.mkdir(exist_ok=True,parents=True)
    results={}
    for reg in ('JPN','USA','EUR'):
        s=Input(reg,True)
        meta=new_plan(s)
        body=compile_body(s,4)
        new=s.apply(body)
        saved=read(new,1,8)
        check(saved['model']==body,'Archive body')
        meta['evidence']['meadow']=stats=inspect(s,saved['model'])
        patch=new['m01a08']
        meta['members']['m01a08']=delta(s.data['m01a08'],patch)
        row=meta['files']['m01a08']
        row.update(action='replace',length=len(patch),result=sha(patch))
        prior={meta['files'][k]['path']:d for k,d in s.data.items()}
        check(len(prior)==45 and new['m01']==s.data['m01'],'Scope')
        path=row['path']
        single={path:patch}
        for tag,pack in [('Delta45',single),('Rollback',{path:prior[path]}),('Complete45',{**prior,**single})]:
            meta['packages'][tag]=save(root,reg,tag,pack,checking)
        results[reg]=meta
        print('PASS',reg,len(body),sha(body),stats['remapped'],flush=True)
    for reg in ('USA','EUR'):
        check(results[reg]['evidence']['meadow']==results['JPN']['evidence']['meadow'],'Regional model')
    data=(json.dumps(results,sort_keys=True,default=encode,allow_nan=False,indent=2)+'\n').encode()
    path=root/'mapping.json'
    if not checking:
        with path.open('xb')as file:file.write(data)
    check(path.read_bytes()==data,'Deterministic replay')
    print('PASS',sha(data),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    p.add_argument('--output',type=Path,default=TARGET)
    a=p.parse_args()
    release(a.output.resolve(),a.check)
