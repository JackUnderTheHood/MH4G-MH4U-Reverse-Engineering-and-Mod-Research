"""Check both Dunes 02 crest strips in real regional assets and isolated ARM queries."""
from collections import Counter
from pathlib import Path
from struct import pack, unpack_from
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import argparse
import json

import numpy as np

from area_data import check, sha, selected, TITLE, SBC, layout, romfs
from area_geometry import Layer
from native_floor import Ground, MGR, OUT, POINT, REG, STACK, STAGE
from native_mount_grip import PROFILES, QUERY_SPANS
from native_profiles import INPUTS
from refined_contacts import sbc_offsets

BASE = Path('exports/Valor-R2-Net-v1.2.2')
NEW = Path('exports/Areas-v0.12.3/Dunes')
ROOT = Path('exports/Valor-R2-Dunes-v1.2.3')
PIN = 'bf7784cb8d6303f0ec64d668fb1abeaed85641651931c333c266d0a4339e6cbd'
EDIT = {'m17', 'm18'}
FALLBACK = {'m02a05', 'm15a05'}


def table(d):
    fa, va, ga = sbc_offsets(d)
    parts, slots, nl, nf, nv = unpack_from('<HHIII',d,16)
    check((parts, slots, nv) == (1,7,387), 'Unexpected wall table')
    links = [unpack_from('<5H',d,144+i*10) for i in range(nl)]
    faces = [d[pos:pos+32] for pos in range(fa,va,32)]
    check(sorted(i for r in links for i in r[:2] if i!=65535)==list(range(nf)), 'Link coverage')
    for a,b,_,_,slot in links:
        for j in (a,b):
            if j!=65535:
                check(unpack_from('<H',faces[j],18)[0]==slot,'Face and link property')
    x,z = unpack_from('<HH',d,ga+40)
    start = ga+46
    pool = start+8*x*z+4
    count, = unpack_from('<I',d,pool-4)
    ids = unpack_from('<%dH'%count,d,pool)
    check(set(ids)==set(range(nl)), 'Invalid grid domain')
    cells = []
    used = 0
    for j in range(x*z):
        length,offset = unpack_from('<II',d,start+j*8)
        check(offset==used and offset+length<=count,'Invalid grid range')
        cells.append(ids[offset:offset+length])
        used += length
    check(used==count,'Grid pool coverage')
    pos = pool+count*2
    boxes = [d[i:i+28] for i in range(pos,pos+28*nl,28)]
    check(all(unpack_from('<I',b,12)[0]==i for i,b in enumerate(boxes)), 'Box identity')
    same = d[:20]+d[28:120]+d[124:128]+d[132:144]+d[va:start]+d[pos+28*nl:]
    return same,faces,links,cells,boxes


def check_wall(old,new):
    a,of,ol,oc,ob = table(old)
    b,nf,nl,nc,nb = table(new)
    check(a==b and (len(of),len(nf),len(ol),len(nl))==(523,235,453,197),'Wall header, vertices, properties or sizes')
    m=Layer(old)
    keep=np.flatnonzero(m.types!=253).tolist()
    check(nf==[of[i] for i in keep], 'Surviving planes, corner flags and vertex IDs')
    check(Counter(Layer(new).types.tolist())=={81:122,126:113},'Remaining types')
    remap={j:i for i,j in enumerate(keep)}
    remap[65535]=65535
    ids={}
    for j,(u,v,s,t,slot) in enumerate(ol):
        if slot==2:
            check(u not in remap and (v==65535 or v not in remap),'Split crest pair')
            continue
        i=ids[j]=len(ids)
        check(nl[i]==(remap[u],remap[v],s,t,slot),'Retained link')
        check(nb[i]==ob[j][:12]+pack('<I',i)+ob[j][16:],'Box coordinates')
    check(len(ids)==len(nl) and nc==[tuple(ids[j] for j in cell if j in ids) for cell in oc],
          'Unexpected cell ownership')
    return dict(cells=len(nc),poolBefore=sum(map(len,oc)),poolAfter=sum(map(len,nc)),
                faces=[len(of),len(nf)],links=[len(ol),len(nl)],vertices=len(m.v))


def cpu(region,stage,raw,mask):
    c=Ground(region)
    c.w(STAGE+0xc8c,stage)
    c.w(STAGE+0xc90,2)
    c.load(raw,2,False)
    c.w(REG+16,mask)
    return c


def cast(c,reg,pt,vec):
    c.w(POINT,pack('<4f3f',*(pt+vec),0,*(pt-vec)))
    c.w(STACK,pack('<6I',OUT+64,OUT+80,OUT,2,0,0))
    c.w(OUT,bytes(128))
    hit=c.run(QUERY_SPANS['segment_b'][PROFILES[reg][-1]],[MGR,POINT,POINT+16,2])
    return hit,c.get(OUT+16,1)[0],c.word(OUT+8)


def replay(region,stage,old,new,floor):
    before,after = (cpu(region,stage,w,2) for w in (old,new))
    ground=cpu(region,stage,floor,1)
    layer=Layer(old)
    counts=Counter()
    coverage=set()
    retained=set()
    exceptions=[]
    seams=[]
    xz=[set(),set()]
    for i,kind in enumerate(layer.types):
        a,b,c=layer.v[layer.f[i]]
        p=(a+b+c)/3
        normal=np.cross(b-a,c-a)
        normal/=np.linalg.norm(normal)
        if kind==253:
            band=int(p[2]>1550)
            xz[band].update((float(v[0]),float(v[2])) for v in (a,b,c))
            counts['southFaces' if band else 'northFaces']+=1
            # Check the retained primary floor under both approaches and the seam.
            for distance in (-45,0,45):
                hit,y=ground.probe(p+normal*distance+[0,90,0],0,False)
                check(hit and -800<y<-300,'Missing floor')
                counts['supported']+=1
                if distance==0 and y < -600:
                    sides=[ground.probe(p+normal*step+[0,90,0],0,False) for step in (-.01,.01)]
                    check(all(ok and 40<sy-y<60 for ok,sy in sides) and
                          abs(sides[0][1]-sides[1][1])<.01,'Ground seam moved')
                    seams.append([i,sides[0][1],y,sides[1][1]])
                    counts['centerLowerLayer']+=1
        else:
            retained.add(i)
        for span in (-4,-1,1,4):
            prev,now=(cast(e,region,p,normal*span) for e in (before,after))
            if prev[1]==253:
                check(kind==253 and now==(0,0,0),'Crest still active or unrelated hit')
                counts['removedHits']+=1
                coverage.add((i,int(span>0)))
            else:
                check(prev==now,'Unrelated contact changed')
                if kind==253:
                    exceptions.append([i,span,list(prev)])
                else:
                    counts['retainedTests']+=1
                    if now[0]:counts['retainedHits']+=1
    check(not (xz[0]&xz[1]) and counts['northFaces']==120 and counts['southFaces']==168,'Strip isolation')
    check(len(coverage)==576 and len(retained)==235 and counts['retainedTests']==940,'Bidirectional coverage')
    check(counts['removedHits']==1149 and counts['retainedHits']==470 and
          [row[0] for row in seams]==[80,81,224,225], 'Native replay drift')
    return dict(counts=counts,coveredDirections=len(coverage),otherResults=exceptions,seamControls=seams,
                bounds=[[list(map(float,op(list(v),axis=0))) for op in (np.min,np.max)] for v in xz])


def read_zip(path):
    with ZipFile(path) as z:
        check(len(z.namelist())==len(set(z.namelist())),'Duplicate path')
        return {p:z.read(p) for p in z.namelist()}


def one(region,stage,old,new,original):
    a,b=map(layout.archive_members,(old,new))
    check(list(a)==list(b),'Archive key/order')
    diff=[k for k in a if layout.read_member(old,a[k])!=layout.read_member(new,b[k])]
    member=f'm{stage}a02d-a-w00'
    check(len(diff)==1 and diff[0][0].split('\\')[-1]==member and diff[0][1]==SBC,'Unexpected member delta')
    w0,w1,stock=[selected(arc,{SBC})[member] for arc in (old,new,original)]
    check(np.sum(Layer(stock).types==253)==288,'Original crest count')
    floor=selected(new,{SBC})[member.replace('-w00','-g00')]
    return dict(member=diff[0][0],total=len(a),stockWall=sha(stock),before=sha(w0),after=sha(w1),
                wall=check_wall(w0,w1),native=replay(region,stage,w0,w1,floor))


def save(root,region,label,files,checking):
    name=f'Azahar/{region}-{label}-Azahar.zip'
    target=root/name
    if not checking:
        target.parent.mkdir(exist_ok=True,parents=True)
        with ZipFile(target,'x') as z:
            for p in sorted(files):
                z.writestr(ZipInfo(p),files[p],compress_type=ZIP_STORED)
    check(read_zip(target)==files,'ZIP readback '+name)
    return dict(path=name,entries=len(files),sha256=sha(target.read_bytes()),size=target.stat().st_size)


def run(root,checking):
    check(sha((BASE/'SHA256SUMS.txt').read_bytes())==PIN,'Unapproved predecessor')
    checks={k:h for h,k in (row.split('  ',1) for row in (BASE/'SHA256SUMS.txt').read_text().splitlines())}
    check(checks['mapping.json']==sha((BASE/'mapping.json').read_bytes()),'Predecessor mapping')
    mapping=json.loads((BASE/'mapping.json').read_bytes())
    if not checking:root.mkdir(parents=True,exist_ok=False)
    result={}
    for region in ('JPN','USA','EUR'):
        entry=mapping[region]
        name=entry['packages']['Complete45']['path']
        check(checks[name]==sha((BASE/name).read_bytes()),'Predecessor ZIP')
        prior=read_zip(BASE/name)
        check(len(prior)==45 and entry['title']==TITLE[region],'Title and route count')
        active=set(entry['files'])-FALLBACK
        check(set(prior)=={entry['files'][n]['path'] for n in active},'Input scope')
        delta={}
        for mode in ('Azahar-Stock','Azahar-Steppe081-Ice090','Luma3DS-Stock','Luma3DS-Steppe081-Ice090'):
            def stage_files(base):
                path,= (base/mode).glob(region+'-Areas-*.zip')
                data=read_zip(path)
                return {Path(k).stem:v for k,v in data.items()}
            old=stage_files(Path('exports/Areas-v0.12.2/Dunes'))
            current=stage_files(NEW)
            check(len(old)==len(current)==16 and set(old)==set(current),'Dunes export contents')
            check({k for k in old if old[k]!=current[k]}==EDIT,'Unexpected room or actor delta')
            for n in EDIT:
                key=entry['files'][n]['path']
                check(old[n]==prior[key] and delta.setdefault(key,current[n])==current[n],'Platform drift')
        game=romfs.Game(romfs.DEFAULT,region.lower())
        meta=dict(title=TITLE[region],base=checks[name],program=INPUTS[region][1],files={},evidence={},packages={})
        for n in sorted(active):
            row=entry['files'][n]
            p=row['path']
            check(sha(prior[p])==row['result'],'Predecessor hash '+p)
            new=delta.get(p,prior[p])
            meta['files'][n]=dict(path=p,previous=row['result'],result=sha(new),original=row['original'],
                                  action='replace' if n in EDIT else 'keep',length=len(new))
            if n in EDIT:
                local=p.split('/romfs/')[1]
                original=game.base.get(local)
                check(local not in game.update.entries and sha(original)==row['original'],'Retail map digest')
                ev=one(region,int(n[1:]),prior[p],new,original)
                meta['evidence'][n]=ev
                print(region,n,ev['native']['counts'],ev['native']['otherResults'],flush=True)
        for label,data in [('Delta45',delta),('Rollback',{k:prior[k] for k in delta}),('Complete45',{**prior,**delta})]:
            meta['packages'][label]=save(root,region,label,data,checking)
        result[region]=meta
    target=root/'mapping.json'
    if not checking:target.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf8')
    check(result==json.loads(target.read_bytes()),'Independent replay results')
    print('PASS six map archives, all linked members and native query pairs across three titles')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--root',type=Path,default=ROOT)
    args=parser.parse_args()
    run(args.root,args.check)
