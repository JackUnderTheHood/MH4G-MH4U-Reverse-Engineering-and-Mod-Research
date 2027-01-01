"""Ground, approach, slide and link checks against each regional image."""
from native_v import install,Contact,edges,tagged_test,check_links,approach
from moss_t import *
def replay(s,raw,report):
    reg=s.region
    m=Mesh(raw['g00']);f=m.m
    evidence={'layers':{},'contacts':{},'floors':{},'grip':{},'controls':{}}
    for key in LAYERS:
        g=Layer(raw[key]);prev=Layer(s.c[key])
        meta=check_links(g)
        check(np.array_equal(g.prop,prev.prop),'Material table')
        check(np.array_equal(g.v[:,::2],prev.v[:,::2]),'Horizontal registration')
        check(np.all(norm(up_tri(g.v[g.f]))>.001),'Zero-area triangle')
        faceat,_,_=sbc_offsets(g.raw)
        n=np.frombuffer(g.raw,dtype='<f4',offset=faceat,count=8*len(g.f)).reshape(-1,8)[:,:3]
        dots=(unit(up_tri(g.v[g.f]))*n).sum(1)
        check(np.all(dots>.999),'Unit face direction '+key+str((int(np.argmin(dots)),float(dots.min()))))
        meta['geometry']=sha(g.v.astype('<f4').tobytes()+g.f.astype('<u2').tobytes())
        meta['raw']=sha(g.raw)
        evidence['layers'][key]=meta
        ct=Counter(g.types.tolist())
        if key.startswith('w'):
            check(ct[4]==12 and ct[247]==16 and ct[6]==2,'Single central step')
            shell=key.endswith('shell')
            w=install(reg,g.raw,32 if shell else 2)
            scans=tagged_test(w,reg,g,shell)
            evidence['contacts'][key]=scans
            check('1:1:1' in scans and scans['1:1:1']==ct[1] and scans['4:1:4']==ct[4] and scans['247:1:247']==ct[247],str(scans))
        if key in ('cam','g00-shell'):
            install(reg,g.raw,4 if key=='cam'else 16)
    check(not np.isin(f.slot,[0,1,2,3,20,21]).any(),'Retired jump bands')
    check((f.types==4).sum()==(f.types==123).sum()==27,'Take-off band')
    weight=sheet(f)&(f.types==0)&(f.zones<4)
    center=m.tri.mean(1)
    weight&=(center[:,0]>=-3200.)&(center[:,0]<2950.)&(center[:,2]<2490.)&(center[:,2]>-1910.)
    infield=weight&(f.angle<60.)
    evidence['battle']=dict(ground=LOW,retiredShelf=TOP,flatCourt=f.slope(np.flatnonzero(infield)),withClimb=f.slope(np.flatnonzero(weight)))
    primary=install(reg,raw['g00'],1)
    probes={}
    probes['gates']=np.array([k['arrival'] for k in report['gates']])
    probes['sites']=np.array([k['after']for k in report['sites']])
    probes['encounters']=np.array([k['after']for k in report['records']])
    probes['soils']=center[sheet(f)&(f.angle<80.)]
    probes['seams']=s.g.v[s.g.f[:42]].mean(1)
    for tag,q in probes.items():
        h,ids=ray(m,q)
        check(np.isfinite(h).all(),'Missing support '+tag)
        # Exclude no points by measured hit outcome. Start low over the
        # physical surface so the independent take-off proxy cannot shadow it.
        cases=[]
        for p,y,ix in zip(q,h,ids):
            pt=p.copy();pt[1]=y+1.
            ok,ry=primary.probe(pt,0,False)
            check(ok and abs(ry-y)<.03,(tag,ix,p,y,ry,ok))
            cases.append(abs(float(ry-y)))
        evidence['floors'][tag]=dict(checked=len(cases),uniqueXZ=len(np.unique(q[:,::2],axis=0)),maxAbsError=round(max(cases),6))
    before=[Mesh(v['g00']) for v in (s.a,s.c,raw)]
    cpus=[Contact(reg,v['w00']) for v in (s.a,s.c,raw)]
    for j,k in ((10,'removedFront'),(13,'rear')):
        vals,failures=zip(*(approach(s.w,x,c,j) for x,c in zip(before,cpus)))
        check(vals[0]==vals[1],('Prior grip control',reg,k))
        if j==10:check(all(vals[0])and not any(vals[2]),'Former wall still interactive')
        else:check(vals[0]==vals[2],'Rear grip differs from retail')
        evidence['grip'][k]=dict(samples=len(vals[0]),retail=sum(vals[0]),previous=sum(vals[1]),current=sum(vals[2]),
                                closedEnds=failures[2] if j==13 else [])
        poses=[[],[],[]]
        negative=0
        floors=[]
        for i,(a,b,n)in enumerate(edges(s.w,j)):
            for t in (.15,.30,.5,.7,.85):
                xz=mix(a,b,t)
                for index,(probe,geom) in enumerate(zip(cpus,before)):
                    q=np.array([xz[0],1450.,xz[1]])
                    q[1]=ray(geom,q+50*n)[0]
                    for angle in (-25,0,25):
                        for mode in (0,0x4000):
                            poses[index].append(probe.run(q,n,angle,mode)[0])
                if t==.5:
                    for args in ({'angle':180},{'depth':110}):
                        check(not cpus[-1].run(q,n,**args)[0],'Facing/distance control')
                        negative+=1
                for distance in ((-160.,-50.,0.,50.,160.) if j==10 else (25.,50.,95.)):
                    p=q+distance*n
                    p[1]=LOW+2.
                    ok,h=primary.probe(p,0,False)
                    check(ok and abs(h-LOW)<.03,('Base height',k,i,t,distance,ok,h))
                    floors.append(float(abs(h-LOW)))
        evidence['controls'][k]=dict(approaches=len(poses[0]),current=sum(poses[2]),retail=sum(poses[0]),previous=sum(poses[1]),
            matching=sum(int(i==j2)for i,j2 in zip(poses[0],poses[2])),rejected=negative,flatFoot=len(floors),maxError=max(floors))
        check(poses[0]==poses[1],'Vista oblique control')
        if j==10:check(sum(poses[0])==355 and not any(poses[2]),'Residual oblique grip')
        else:check(poses[0]==poses[2],('Rear oblique grip',evidence['controls'][k]))
    return evidence

if __name__=='__main__':
    s=Assets('JPN',True)
    d,detail=pos.compile_area(s,revised_room(s))
    e=replay(s,read(d,1,8),detail)
    print(e['controls'],e['battle'],e['grip'])
