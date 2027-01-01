"""Independent three-way audit of the private R2 fallback set and original webs."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import json,re,sys
import area_actors
from area_data import (pa, TITLE, MOD, SBC, IPS, SIS, sha, items, layout, romfs, members,
                       actors, packet, selected, sbc_geometry, model, u, vec)
from steppe_data import h, sbc_offsets
from native_placements import Replay
from inputs import baseline, source, PACKS
from stage import DROP, REPLACE, LOCAL
from probe import values, MRL, TEX
from links import records, ground

FIVE={'m01a02':204,'m01a09':530,'m02a04':158,'m02a06':218,'m15a04':158}
SEAMS={'m01a09':17,'m02a04':5,'m15a04':6}
EXTRA={'m03a02','m03a06','m03a07','m05a02','m12a01','m13a06'}
def entry(data):
    return {key:layout.read_member(data,r) for key,r in layout.archive_members(data).items()}
def report(folder,name,data):
    (folder/(name+'.json')).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n',encoding='UTF-8',newline='\n')
def leaf(name):
    return name.split('\\')[-1]
def read_package(folder,rec):
    p=folder/rec['path']
    assert sha(p.read_bytes())==rec['sha256']
    with ZipFile(p) as z:
        assert not z.testzip()
        assert len(z.namelist())==rec['entries']==len(set(z.namelist()))
        return {k:z.read(k) for k in z.namelist()}
def mapping(folder,reg):
    rec=json.loads((folder/'mapping.json').read_text())[reg]
    paths,old=baseline(reg)
    assert rec['predecessor']==PACKS[reg] and rec['title']==TITLE[reg]
    orig=source(reg,paths)
    blobs={t:read_package(folder,it) for t,it in rec['packages'].items()}
    for tag,group in [('Delta',REPLACE|DROP),('Delta45',REPLACE),('Complete45',set(old)-DROP)]:
        assert set(blobs[tag])=={paths[k] for k in group}
    final={k:blobs['Complete45'].get(p,orig[k]) for k,p in paths.items()}
    for k,p in paths.items():
        stamp=rec['files'][k]
        assert stamp['path']==p and sha(orig[k])==stamp['original'] and sha(old[k])==stamp['previous']
        assert final[k]==blobs['Delta'].get(p,old[k]) and sha(final[k])==stamp['result']
        assert (final[k]==orig[k])==(k in DROP)
        assert (final[k]!=old[k])==(k in DROP|REPLACE)
        if k not in DROP:assert final[k]==blobs['Delta45'].get(p,old[k])
    return orig,old,final

def candidate_scan(reg,after):
    game=romfs.Game(romfs.DEFAULT,reg.lower())
    prefix='data/' if reg=='JPN' else 'loc/data/'
    keys=[p for p in game.base.entries if re.fullmatch(re.escape(prefix)+r'm[0-9]{2}\.arc',p)
          or re.fullmatch(r'data/m13a[0-9]{2}qr\.arc',p)]
    assert len(keys)==33
    count=total=0
    surfaces={}
    for path in sorted(keys):
        assert path not in game.update.entries
        d=game.base.get(path)
        arc=Path(path).stem
        for (n,t),e in layout.archive_members(d).items():
            if t!=SBC or not re.fullmatch(r'm\d\d[a]\d\dd-a-g00',leaf(n)):continue
            a=layout.read_member(d,e)
            count+=1
            total+=u(a,24)
            ids=Counter((op[0],op[4]) for _,_,op,_,_ in records(a) if op[0] in (128,144,148) or
                        (op[0] in (16,156) and op[4] in (39,40)))
            if not ids:continue
            key=leaf(n)[:6]
            assert key not in surfaces
            body=after.get(arc,d)
            end=layout.read_member(body,layout.archive_members(body)[(n,t)])
            if key not in FIVE:assert end==a
            surfaces[key]={'input':path,'member':n,'slots':{'0x%02x/%d'%j:c for j,c in ids.items()},
                           'completeG00Identical':a==end,'original':sha(a),'final':sha(end)}
    assert count==127 and total==139363 and set(surfaces)==set(FIVE)|DROP|EXTRA
    assert not (EXTRA&set(after)) and 'm01a02' not in after
    return dict(archives=len(keys),originalGroundFiles=count,originalFaces=total,rooms=surfaces)

def collision_snapshot(b,layer):
    fa,va,_=sbc_offsets(b)
    counts=Counter()
    for i,k,att,tr,tri in records(b):
        hit=(att[0]==128 if layer=='w00-shell' else att[0] in (128,144,148,156) or att[4] in (39,40))
        if not hit:continue
        o=fa+32*i
        # Plane normal, oriented triangle, complete surface record, edge flags.
        # Indices can be renumbered by the lower jump insert in m02a06.
        sample=(att,b[o:o+12],b[o+24:o+27],tuple(b[va+16*j:va+16*j+12] for j in tr))
        counts[sample]+=1
    return counts

def surface_check(orig,old,after):
    out={}
    for key in (*FIVE,'m05a02',*sorted(DROP)):
        stage=key[:3]
        parts=[selected(p[stage],{SBC}) for p in (orig,old,after)]
        res={}
        for layer in ('g00','g00-shell','w00-shell'):
            member=key+'d-a-'+layer
            a,b,c=[d[member] for d in parts]
            x,y,z=[collision_snapshot(v,layer) for v in (a,b,c)]
            assert x==z
            if key not in DROP:
                assert sum((x-y).values())==(13 if layer=='w00-shell' and key in ('m02a04','m15a04') else 0)
            core=sum(t for (att,*_),t in x.items() if att[0] in (128,144))
            if layer=='g00' and key in FIVE:assert core==FIVE[key]
            res[layer]=dict(verified=sum(x.values()),restored=sum((x-y).values()),
                            identicalOriginalFile=a==c,sha256=sha(c))
        if key in FIVE:
            bed=set.union(*(ground(parts[0][key+'d-a-'+k]) for k in ('g00','g00-shell')))
            for layer in ('w00','w00-shell'):
                a,b=[d[key+'d-a-'+layer] for d in (parts[0],parts[-1])]
                attached={v for _,_,_,_,tri in records(a) for v in tri if v in bed}
                remaining={v for _,_,_,_,tri in records(b) for v in tri}
                assert attached<=remaining
                res['knots-'+layer]=len(attached)
        out[key]=res
    return out

def actor_check(reg,orig,old,after):
    counts=Counter()
    controls=Counter()
    samples=[]
    cpus={}
    def target(x,kind,name):
        return {(s,row.area,row.kind,row.slot,row.off):row for s,row in actors(x,kind,name,{2:{5},15:{5}})}
    for (_,kind,name,a),(_,q,i,b),(_,t,j,c) in zip(members(orig),members(old),members(after),strict=True):
        assert kind==t==q and name==j==i
        src,prev,final=[target(z,kind,name) for z in (a,b,c)]
        assert src.keys()==prev.keys()==final.keys()
        want=bytearray(b)
        for rowid,r in src.items():
            stage,area,tp,k,at=rowid
            assert area==5 and stage in (2,15) and r==final[rowid]
            assert a[at:at+12]==c[at:at+12]!=b[at:at+12]
            assert a[at:at+4]==b[at:at+4] and a[at+8:at+12]==b[at+8:at+12]
            want[at:at+12]=a[at:at+12]
            counts[kind]+=1
            controls['%02d-%s-%s'%(stage,kind,tp)]+=1
            samples.append(dict(stage=stage,area=area,archive=kind,member=name,offset=at,
                                species=r.species,slot=k,category=tp,priorY=prev[rowid].point[1],stockY=r.point[1]))
        assert want==c
        for s in (2,15):
            rows=[r for rid,r in final.items() if rid[0]==s]
            if not rows:continue
            if s not in cpus:cpus[s]=Replay(reg,s)
            if kind=='em_data':
                d,f=cpus[s].targets(c,rows)
                controls['cpuDirect']+=len(d)
                controls['cpuFallback']+=len(f)
            else:controls['cpuQuest']+=len(cpus[s].quests(c,rows))
    assert counts=={'quest00':111,'quest01':143,'em_data':66}
    return dict(byFile=dict(counts),byType=dict(controls),rows=samples)

def check_item(a,b,c,key):
    table=items.table(a,key)
    assert items.table(b,key)==items.table(c,key)==table
    want=bytearray(b)
    rows={}
    for (room,label),at in table.items():
        if room!=5:continue
        assert a[at:at+12]==c[at:at+12]!=b[at:at+12]
        want[at+4:at+8]=a[at+4:at+8]
        rows[label]=dict(offset=at,stock=vec(a,at),prior=vec(b,at))
    assert c==want and len(rows)==7
    return rows

def stage_check(orig,old,after):
    tally={}
    for stage in ('m02','m15'):
        a,b,c=[entry(p[stage]) for p in (orig,old,after)]
        assert a.keys()==b.keys()==c.keys()
        edits={}
        expected={stage+'a05d-a-'+q for q in ('g00','w00','g00-shell','w00-shell','cam')}
        expected.add(stage+'a05d-info')
        for name,kind in a:
            k=(name,kind)
            short=leaf(name)
            if short in expected:
                assert c[k]==a[k]!=b[k]
                edits[short]=sha(c[k])
            elif short==stage+'d' and kind==IPS:
                edits['items']=check_item(a[k],b[k],c[k],short)
            elif short==stage+'a04d-a-w00-shell':
                d,e,f=[obj[k] for obj in (a,b,c)]
                p,t=sbc_geometry(d)
                q,r=sbc_geometry(e)
                s,v=sbc_geometry(f)
                assert v==r and len(q)==len(s)==len(p)
                assert [idx for idx,x in enumerate(q) if x!=s[idx]]==[353,355,359,361,377]
                assert all(aa==cc or bb==cc for aa,bb,cc in zip(p,q,s,strict=True))
                diffs=[abs(y[1]-z[1]) for y,z in zip(q,s,strict=True) if y!=z]
                edits['underface']=dict(count=len(diffs),maxAbsY=max(diffs),sha256=sha(f))
            else:assert c[k]==b[k]
        assert set(edits)==expected|{'items','underface'}
        for key in DROP:
            if key.startswith(stage):assert after[key]==orig[key]!=old[key]
        for layer in ('g00','g00-shell'):
            src=a[next(k for k in a if leaf(k[0])==stage+'a05d-a-'+layer)]
            verts={material:{v for i,k,att,tr,tri in records(src) if att[4]==material for v in tr} for material in (10,39,40)}
            edits['contacts-'+layer]={str(m):len(verts[40]&verts[m]) for m in (10,39)}
        tally[stage]=edits
    return tally

def check_visual(orig,old,after):
    out={}
    for key in (*SEAMS,'m02a06'):
        arcs=selected(orig[key[:3]],{SBC})
        bed=set.union(*(ground(arcs[key+'d-a-'+x]) for x in ('g00','g00-shell')))
        report=Counter()
        a,b,c=[entry(o[key]) for o in (orig,old,after)]
        assert list(a)==list(b)==list(c)
        for path,kind in a:
            member=(path,kind)
            original,prior,result=[arc[member] for arc in (a,b,c)]
            if kind!=MOD:
                if kind in (MRL,TEX):
                    assert original==result
                    report['materials' if kind==MRL else 'textures']+=1
                assert prior==result
                continue
            if original==prior==result:
                report['stockModels']+=1
                continue
            report['checkedModels']+=1
            want=bytearray(prior)
            desc=a[(path,MRL)]
            for g0,g1 in zip(values(original,desc),values(result,desc),strict=True):
                k,t,off,count,step=g0
                j,tt,start,current,stride=g1
                assert j==k and step==stride and current>=count and t==tt
                if re.search(r'_(?:su\d|tuta17|tutas)',t,re.I):
                    assert original[off:off+count*step]==result[start:start+current*stride]
                    report['stockClothStreams']+=1
                for i in range(count):
                    pos=off+step*i
                    p=start+step*i
                    if vec(original,pos) not in bed:continue
                    report['renderJoints']+=1
                    assert result[p:p+step]==original[pos:pos+step]
                    if result[p:p+step]!=prior[p:p+step]:
                        want[p+12:p+15]=original[pos+12:pos+15]
                        report['revertedNormals']+=1
            assert result==want
        assert report['revertedNormals']==SEAMS.get(key,0)
        out[key]=dict(report)
    return out

def all_members(orig,old,after):
    changes={}
    for key in sorted(after):
        oa,ob,oc=[layout.archive_members(o[key]) for o in (orig,old,after)]
        assert list(oa)==list(ob)==list(oc)
        changed=[]
        for slot,e in oc.items():
            h0,start,size,flags=e
            h1,prev,n,previous=ob[slot]
            assert h0==h1 and flags>>24==previous>>24
            if flags!=previous:
                assert key in ('m02','m15') and slot[1]==SBC
                assert leaf(slot[0]) in (key+'a05d-a-w00',key+'a05d-a-w00-shell')
                assert flags==oa[slot][3] and (flags & 0xffffff)>(previous & 0xffffff)
            if after[key][start:start+size]==old[key][prev:prev+n]:continue
            before=layout.read_member(old[key],ob[slot])
            result=layout.read_member(after[key],oc[slot])
            assert result!=before
            if slot[1] in (TEX,MRL):raise AssertionError(slot)
            if key in ('quest00','quest01','em_data'):assert slot[1] in (0x0a0e48d4,pa.QUEST)
            changed.append(dict(name=slot[0],type='%08x'%slot[1],prior=sha(before),result=sha(result)))
        if changed:changes[key]=changed
    assert set(changes)==DROP|REPLACE
    return changes

def run(folder,reg):
    orig,old,after=mapping(folder,reg)
    print(reg,'package identity and delta reconstruction passed',flush=True)
    changes=all_members(orig,old,after)
    screen=candidate_scan(reg,after)
    surfaces=surface_check(orig,old,after)
    stages=stage_check(orig,old,after)
    visuals=check_visual(orig,old,after)
    print(reg,'member, material, ground, rim, shell and visual checks passed',flush=True)
    people=actor_check(reg,orig,old,after)
    run=LOCAL/'run1/Custom-Azahar-Steppe081'
    fresh=packet(run,reg)[0]
    assert all(fresh[k]==after[k] for k in ('quest00','quest01','em_data'))
    cpu=area_actors.audit(run,reg,True)
    assert all(cpu[k]==v for k,v in dict(privateArrays=28,adjusted=8632,carried=1646,cpu_quest=4652,cpu_targets=8447,cpu_fallback=462).items())
    print(reg,'archived coordinate and CPU reader checks',people['byType'],flush=True)
    report(folder,reg,dict(status='PASS',scope='Offline regional archives and isolated ARM readers',
                          candidateScan=screen,surfaces=surfaces,stageArchives=stages,visualChecks=visuals,
                          positions=people,actorChecks=cpu,members=changes))
if __name__=='__main__':
    assert __debug__
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for reg in TITLE:run(folder,reg)
