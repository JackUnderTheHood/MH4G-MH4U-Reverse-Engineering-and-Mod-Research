"""Transport coordinates from the verified Pond master, only at Steppe 08."""
from valley import *
from pool_handoff import patch_members
TOL=.004
def offset(d,t,h):
    pack_into('<f',d,t,float(h))
def entry_file(src,old,new):
    stock=src.a['info']
    base=src.b['info']
    out=bytearray(base)
    arrival={};gates=[]
    def floor(mesh,point):return float(ray(mesh,point)[0])
    for peer,p in src.entry.items():
        arrival[peer]=(floor(old,p),floor(new,p))
    original=Mesh(src.a['g00'])
    def set_y(at,value):
        check(np.isfinite(value),'Entry surface')
        offset(out,at,value)
    report=block(stock)
    q=np.array(vec(stock,8));v=np.array(vec(base,8))
    set_y(12,q[1]-floor(original,q)+floor(new,v))
    for a,b in zip(report[1],report[2]):
        j=stock[a+17]
        check(j==stock[b+17],'Portal order')
        before,after=arrival[j]
        ea=np.array(vec(base,a+4));eb=np.array(vec(base,b+4))
        check(abs(before-eb[1])<TOL,'Previous landing')
        expected=after+src.exit[j][1]-floor(original,src.entry[j])
        check(abs(ea[1]+after-before-expected)<TOL,'Exit reference')
        if j==7:
            check(abs(before-after)<TOL,'The upper approach must remain fixed')
        else:
            set_y(a+8,expected);set_y(b+8,after)
        ea=np.array(vec(out,a+4));eb=np.array(vec(out,b+4))
        check(abs(eb[1]-after)<TOL and abs(ea[1]-expected)<TOL,'SIS support')
        gates.append(dict(to=int(j),retailSupport=floor(original,src.entry[j]),previousSupport=before,
                          currentSupport=after,arrival=eb,exit=ea))
    return bytes(out),gates
def local_sites(src,old,new):
    original=Mesh(src.a['g00'])
    res={};log=[]
    before=selected(src.prev['m01'],{IPS});retail=selected(src.clean['m01'],{IPS})
    for n in ('m01d','m01d_tuto'):
        d=before[n];e=retail[n];out=bytearray(d)
        table=items.table(d,n)
        check(table==items.table(e,n),'Location records')
        for (i,k),o in table.items():
            if i!=8:continue
            p=np.array(vec(d,o));r=np.array(vec(e,o))
            a=float(ray(original,r)[0]);b=float(ray(old,p)[0]);c=float(ray(new,p)[0])
            check(np.all(p[::2]==r[::2]) and abs(r[1]-a-p[1]+b)<TOL,'Placement datum')
            if abs(c-b)>.001:offset(out,o+4,c+(r[1]-a))
            q=np.array(vec(out,o))
            check(np.all(q[::2]==p[::2]) and abs(q[1]-c-r[1]+a)<TOL,'Site support delta')
            log.append(dict(table=n,id=k,offset=o,stock=r,before=p,after=q,
                            stockFloor=a,previousFloor=b,currentFloor=c,changed=bool(p[1]!=q[1])))
        if out!=d:res[n,IPS]=bytes(out)
    check(len(log)==16 and sorted(res)==[('m01d',IPS)],'Fifteen standard and one tutorial placement')
    return res,log
def encounter(src,old,new):
    rows=[];by_name={};stock={}
    for _,tag,n,d in members(src.prev):
        if tag=='em_data':
            links=defaultdict(set)
            for (stage,i,k),(_,_,off) in emd(d):links[off].add((stage,i))
            check(all((1,8) not in l or len(l)==1 for l in links.values()),'Cross-area EMD alias')
        for _,row in actors(d,tag,n,{1:[8]}):
            rows.append((tag,row))
            by_name[tag,n]=d
    for _,tag,n,d in members(src.clean):
        for _,row in actors(d,tag,n,{1:[8]}):
            stock[tag,n,row.off]=row.point
    check(Counter(r.kind for _,r in rows)=={'Small':148,'Boss':10,'Invader':1,'EMD':308},'Position inventory')
    q=np.array([r.point for t,r in rows])
    x=np.array([stock[t,r.name,r.off]for t,r in rows])
    check(np.array_equal(q[:,::2],x[:,::2]),'Actor XZ history')
    h0,i=ray(old,q);h1,j=ray(new,q)
    h2,_=ray(Mesh(src.a['g00']),x)
    check(np.isfinite(h0+h1+h2).all(),'Lost support')
    updates={t:{}for t in pa.TAGS};log=[];done={}
    for ix,(tag,r) in enumerate(rows):
        key=tag,r.name,r.off
        p=r.point
        y=p[1]+h1[ix]-h0[ix]
        # Preserve the validated placement corrections, including the
        # vertical offsets of airborne placements. Do not touch other rooms.
        if abs(y-p[1])<=.001:y=p[1]
        after=(p[0],get('<f',pack('<f',float(y)),0)[0],p[2])
        check(abs(after[1]-h1[ix]-p[1]+h0[ix])<TOL,'Placement shift')
        if key in done:check(done[key]==after,'Shared result')
        done[key]=after
        if after!=p:
            d=updates[tag].setdefault(r.name,bytearray(by_name[tag,r.name]))
            offset(d,r.off+4,after[1])
            check(vec(d,r.off)==after,'Placement write')
        log.append(dict(archive=tag,member=r.name,xyzOffset=r.off,kind=r.kind,species=r.species,slot=r.slot,
                        before=p,after=after,stock=x[ix],stockFloor=h2[ix],previousFloor=h0[ix],currentFloor=h1[ix],changed=after!=p))
    archives={k:patch_members(src.prev[k],upd,pa.EMD if k=='em_data' else pa.QUEST) for k,upd in updates.items()}
    expected=[(t,r.name,r.off,done[t,r.name,r.off]) for t,r in rows]
    actual=[(t,n,r.off,r.point)for _,t,n,d in members(archives)for _,r in actors(d,t,n,{1:[8]})]
    check(actual==expected,'Read back all encounter coordinates')
    return archives,log
def compile_area(src,geodata=None):
    draft,scene=room(src) if geodata is None else geodata
    r=read(draft,1,8)
    old,new=Mesh(src.b['g00']),Mesh(r['g00'])
    info,gates=entry_file(src,old,new)
    updates,sites=local_sites(src,old,new)
    updates[CODE+'-info',SIS]=info
    arcs={**draft,'m01':apply(draft['m01'],updates)}
    records=[]
    if 'em_data' in src.prev:
        encounterdata,records=encounter(src,old,new)
        arcs.update(encounterdata)
    report=dict(scene=scene,gates=gates,sites=sites,records=records)
    return arcs,report
if __name__=='__main__':
    s=Source('JPN',True)
    data,meta=compile_area(s)
    for k,d in data.items():(WORK/(k+'.arc')).write_bytes(d)
    put(WORK/'positions.json',meta)
    for k in ('gates','sites','records'):
        print(k,len(meta[k]),Counter(i.get('kind',k)for i in meta[k]if i.get('changed',True)))
