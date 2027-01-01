"""Isolated regional game queries on the archived room. Synthetic actors only."""
from placements_v import *
from math import atan2,pi
from native_floor import Ground,STAGE,REG,POINT,STACK,MGR,OUT
from native_mount_grip import PROFILES,ACT,STATE,CTX,WORLD,IDENTITY,TREE,QUERY_SPANS
from pool_contacts import check_links
def install(region, raw, mask):
    cpu=Ground(region)
    cpu.w(STAGE+0xc8c,1)
    cpu.w(STAGE+0xc90,8)
    cpu.load(raw,8,mask in (16,32))
    cpu.w(REG+16,mask)
    return cpu
# Adapt the pinned Mount approach replay for Stage 01, Area 08.
class Contact:
    def __init__(self, region, raw):
        self.cpu = cpu = install(region, raw, 2)
        self.handler, vt, getter, cell, world, _ = PROFILES[region]
        delta = self.handler - PROFILES["JPN"][0]

        def literal(pc):
            pc += delta
            ins = cpu.word(pc)
            check(ins & 0xffff0000 == 0xe59f0000, "Wall routine literal")
            return cpu.word(pc+8+(ins & 4095))

        for pc, word in ((0xb04568, 0xe92d4ff0), (0xb0476c, 0xe3100008), (0xb0477c, 0xe3811080),
                         (0xb04d20, 0xe3110008), (0xb04df4, 0x13811080)):
            check(cpu.word(pc+delta) == word, "Wall routine opcode")
        check((literal(0xb045f4), literal(0xb045f8), literal(0xb04984)) ==
              (cpu.addr["manager"], world, cpu.addr["stage"]), "Wall singletons")
        check(cpu.word(vt+20) == getter and cpu.word(getter) == 0xe59f0000 and
              cpu.word(getter+4) == 0xe12fff1e and cpu.word(getter+8) == cell, "Player type getter")
        # Synthetic static transform and class registration in isolated memory.
        cpu.w(world, WORLD)
        cpu.w(IDENTITY, pack("<16f", *np.eye(4).ravel()))
        for i in range(6):
            cpu.w(TREE+0x24+i*4, IDENTITY)
        cpu.w(ACT, vt)
        cpu.w(cell+4, 1)
        cpu.w(ACT+0xe30, STATE)
        cpu.w(ACT+0xa29c, CTX)

    def run(self, mid, normal, angle=0, mode=0, depth=45, stride=None):
        cpu = self.cpu
        cpu.w(STATE, bytes(0x2000))
        cpu.w(CTX, bytes(0x1800))
        cpu.w(STATE+9, 8, "B")
        cpu.w(CTX+0xf0, mode)
        yaw = round((atan2(-normal[0], -normal[2])+angle*pi/180)*65536/(2*pi)) & 65535
        cpu.w(STATE+0x24, yaw)
        position = mid+depth*normal
        previous = mid+90*normal
        if stride is not None:
            previous = position-stride*np.array([np.sin(yaw*pi/32768), 0., np.cos(yaw*pi/32768)])
        cpu.w(STATE+0x10, pack("<3f", *position))
        cpu.w(STATE+0x6e8, pack("<3f", *previous))
        cpu.run(self.handler, [ACT])
        return bool(cpu.word(CTX+0xe8) & 128), cpu.get(CTX+0x690, 1)[0], cpu.word(STATE+0x4a8)



def segment(cpu,region,p,q,mask):
    cpu.w(POINT,pack('<4f3f',*p,0,*q))
    cpu.w(STACK,pack('<6I',OUT+64,OUT+80,OUT,mask,0,0))
    cpu.w(OUT,bytes(128))
    hit=cpu.run(QUERY_SPANS['segment_b'][PROFILES[region][-1]],[MGR,POINT,POINT+16,8])
    return int(hit),cpu.get(OUT+16,1)[0],cpu.word(OUT+8)
def edges(w,slot):
    lines={}
    for t in w.v[w.f[w.slot==slot]]:
        a,b=np.unique(t[:,::2],axis=0)
        p=unit(np.cross(t[1]-t[0],t[2]-t[0]))
        lines[tuple(a),tuple(b)]=p
    for (a,b),n in sorted(lines.items()):
        yield np.array(a),np.array(b),n
def approach(w,live,contact,slot):
    bits=[];corners=[]
    for i,(a,b,n)in enumerate(edges(w,slot)):
        for t in (.08,.25,.5,.75,.92):
            c=a*(1.-t)+b*t
            point=np.array([c[0],1450.,c[1]])
            point[1]=ray(live,point+n*50.)[0]
            check(np.isfinite(point).all(),'Missing wall approach')
            found=contact.run(point,n)[0]
            bits.append(found)
            if not found:corners.append([int(i),float(t)])
    return bits,corners
def tagged_test(cpu,reg,layer,shell):
    hits=Counter()
    for i,t in enumerate(layer.v[layer.f]):
        tag=int(layer.types[i])
        if tag not in (1,4,6,247,241):continue
        p=t.mean(0);n=unit(up_tri(t))
        hit,kind,bits=segment(cpu,reg,p+n,p-n,32 if shell else 2)
        hits[(tag,hit,kind)]+=1
    return {f'{tag}:{hit}:{kind}':n for (tag,hit,kind),n in sorted(hits.items())}

def replay(s,raw,report):
    reg=s.region
    m=Mesh(raw['g00']);f=m.m
    evidence={'layers':{},'contacts':{},'floors':{},'grip':{},'controls':{}}
    for key in LAYERS:
        g=Layer(raw[key]);prev=Layer(s.b[key])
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
    infield=weight&(f.zones!=3)&(f.angle<60.)
    evidence['battle']=dict(ground=LOW,shelf=TOP,flatCourt=f.slope(np.flatnonzero(infield)),withClimb=f.slope(np.flatnonzero(weight)))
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
    before=[Mesh(v['g00']) for v in (s.a,s.b,raw)]
    cpus=[Contact(reg,v['w00']) for v in (s.a,s.b,raw)]
    for j,k in ((10,'to06'),(13,'to07')):
        vals,failures=zip(*(approach(s.w,x,c,j) for x,c in zip(before,cpus)))
        check(vals[0]==vals[2],('Contact drift',reg,k,failures))
        if j==10:check(all(vals[2])and not any(vals[1]),'Area 06 climb control')
        else:check(vals[0]==vals[1],'Area 07 reference')
        evidence['grip'][k]=dict(samples=len(vals[0]),retail=sum(vals[0]),previous=sum(vals[1]),current=sum(vals[2]),
                                matchingClosedEnds=failures[2])
    poses=[];retail=[];negative=0
    for i,(a,b,n)in enumerate(edges(s.w,10)):
        for t in (.15,.30,.5,.7,.85):
            xz=mix(a,b,t);q=np.array([xz[0],1450.,xz[1]])
            orig=q.copy();orig[1]=ray(before[0],orig+50*n)[0]
            q[1]=ray(m,q+50*n)[0]
            for angle in (-25,0,25):
                for mode in (0,0x4000):
                    poses.append(cpus[-1].run(q,n,angle,mode)[0])
                    retail.append(cpus[0].run(orig,n,angle,mode)[0])
            if t==.5:
                for args in ({'angle':180},{'depth':110}):
                    check(not cpus[-1].run(q,n,**args)[0],'Facing/distance control')
                    negative+=1
    evidence['controls'].update(approaches=len(poses),flags=sum(poses),retail=sum(retail),matching=len(poses),rejected=negative)
    check(poses==retail and sum(poses)==355,'Oblique grip differs from retail '+str(sum(poses)))
    return evidence
if __name__=='__main__':
    import json
    d={k:(WORK/(k+'.arc')).read_bytes()for k in EDIT}
    print(json.dumps(replay(Source(),read(d,1,8),json.loads((WORK/'positions.json').read_text())),indent=1))
