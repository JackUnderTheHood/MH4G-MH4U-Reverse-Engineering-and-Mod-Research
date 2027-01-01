"""Independent geometry and paint checks on the 0.10.3 ZIP members."""
from collections import Counter, defaultdict
from struct import unpack_from

import numpy as np

from area_data import (CODES, JUMPS, LAYER, MOD, SDL, RIDGE_DRAWS, check, model, name,
                       packet, read, selected, sha, stock, u, vec)


def dunes_followers(s, suffix, original, files, p, edited, v, q, report, f):
    key = name(s, 2)
    track = key + "d-a01"
    d = selected(original[key], {SDL})[track]
    check(d == selected(files[key], {SDL})[track], "Dune translations")
    # World positions reconstructed independently from the room SDL.
    shift = np.array(vec(d, 1760 + int(suffix[-1])*352))
    if suffix == "-c02":
        check(tuple(shift) == (2978, -997, -1191), "Plant frame")
        delta = edited[:, 1] - p[:, 1]
        check(np.max(np.ptp(delta[f], axis=1)) < .002, "Distorted plant or loose rock")
        count = int(np.count_nonzero(delta))
        check(count == (2415 if s == 17 else 2351) and report["planted"] == (196 if s == 17 else 193),
              "Dune planting coverage")
        return count
    check(suffix == "-c01" and tuple(shift) == (867, -692, 7288), "Ruin frame")
    groups = defaultdict(list)
    for i, pos in enumerate(v):
        groups[tuple(pos.round())].append(i)
    hits = []
    for i, pos in enumerate(p + shift):
        possible = [j for j in groups[tuple(pos.round())] if np.linalg.norm(v[j] - pos) <= .03]
        if possible:
            hits.append((i, min(possible, key=lambda j: np.linalg.norm(q[j]-edited[i]-shift))))
    a, b = np.array(hits).T
    err = np.linalg.norm(edited[a] + shift - q[b], axis=1)
    check(len(err) == report["sharedVertexRecords"] == 214 and err.max() < .031, "Detached ruins")
    return len(hits)


def match_vertices(d, e):
    p, f, g, o, stride, part = model(d)
    q, t, k, ofs, new_stride, new_part = model(e)
    ids = np.concatenate([np.flatnonzero(k == j)[:np.sum(g == j)] for j in np.unique(g)])
    check(len(ids) == len(p) and np.array_equal(g,k[ids]) and np.array_equal(stride,new_stride[ids]),
          "Vertex ordinal mapping")
    return p, q[ids], g, o, ofs[ids], stride, f


def table(d, idx, start=24, end=28):
    return np.frombuffer(d, 'u1')[idx[:, None]+np.arange(start, end)]


def shade(d, e, code, primary=True):
    p, q, group, o, ofs, stride, f = match_vertices(d, e)
    kind = {j:u(d, u(d,52) + int(j)*48 + 20) for j in np.unique(group)}
    eligible = np.isin([kind[j] for j in group], [0x3F78800C, 0x59DC400B])
    before, after = table(d,o), table(e,ofs)
    changed = (before[:,:3] != after[:,:3]).any(1) & (stride>=28)
    check(np.all(eligible[changed]) and after[changed,:3].max(initial=0) <= 127, "Unrecognized paint layout")
    if not primary:
        check(np.array_equal(before[:,3],after[:,3]), "Side geometry alpha")
        return int(changed.sum())
    alpha = (before[:,3] != after[:,3]) & (stride>=28)
    allowed = {201:[62], 1501:[3], 403:[0], 409:[46,47,48,49], 1502:[32,39], 503:list(RIDGE_DRAWS)}.get(code,[])
    check(np.isin(group[alpha], allowed).all(), "Unrelated blend change")
    if code in (201,1501,403,409):
        check(alpha.sum() > 15 and ((after[alpha,3] > before[alpha,3]) == (code==409)).all(), "Blend direction")
        bases = {201:[2,3],1501:[0,2],403:[9,10],409:[2,3]}[code]
        partners = set(map(tuple,q[np.isin(group,bases)]))
        check(all(tuple(x) in partners for x in q[alpha]), "Unpaired material change")
    if code == 1506:
        check(len(d)==len(e) and np.array_equal(p,q) and changed.sum()>800, "Light-only geometry")
        diff = np.flatnonzero(np.frombuffer(d,'u1') != np.frombuffer(e,'u1'))
        check(np.isin(diff,o[changed,None]+np.arange(24,27)).all(), "Volcanic 06 byte boundary")
    if code == 1502:
        stone = np.isin(group, [32,39])
        bank = defaultdict(list)
        for i in np.flatnonzero(group==30):
            bank[tuple(q[i])].append(e[ofs[i]+16:ofs[i]+27])
        keys = set()
        for i in np.flatnonzero(stone):
            if tuple(q[i]) not in bank:
                continue
            check(e[ofs[i]+16:ofs[i]+27] in bank[tuple(q[i])], "Model bank paint or UV seam")
            keys.add(tuple(q[i]))
        check(len(keys)==71,"Incomplete bank")
    if code==503:
        panel = np.isin(group,list(RIDGE_DRAWS))
        check(np.all(after[panel,3]==255) and alpha.sum()==19,"Unexpected curtain alpha")
        f = f[~panel[f[:,0]]]
        changed &= ~panel
    rgb = before[:,:3].astype(int)
    delta = after[:,:3].astype(int) - rgb
    # Coincident triangle edges offer a colour continuity diagnostic.
    # Keep source and edited edges paired and omit unpainted or dynamic data.
    idx = np.flatnonzero(changed)
    check(len(idx)>50, "Missing light pass in "+str(code))
    edges = np.unique(np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]),axis=1),axis=0)
    edges = edges[changed[edges].any(1)&eligible[edges].all(1)]
    def contrast(c):
        tone = c @ np.array([.25,.5,.25])
        gap = np.abs(tone[edges[:,0]]-tone[edges[:,1]])
        return [round(float(x),3) for x in [gap.mean(),np.percentile(gap,90)]]
    return dict(rgb=int(changed.sum()), alpha=int(alpha.sum()), sampleEdges=len(edges),
                raised=int((delta[changed].sum(1)>0).sum()), reduced=int((delta[changed].sum(1)<0).sum()),
                meanP90Source=contrast(rgb), meanP90Export=contrast(after[:,:3].astype(int)),
                rgbHash=sha(after[eligible].tobytes()))


def steps(code, old, new, row):
    """Reconstruct the lower bank and retained columns from the source SBC."""
    from area_geometry import Layer
    s,n = divmod(code,100)
    g,h = Layer(old["g00"]), Layer(new["g00"])
    report = {}
    ids = g.sheet(s,n)
    zones = np.zeros(len(g.v),int)
    columns = defaultdict(list)
    for i in ids:
        zones[g.f[i]] = g.zones[i]
    for i in np.unique(g.f[ids]):
        columns[tuple(g.v[i,(0,2)])].append(i)
    pairs = [sorted(r,key=lambda j:g.v[j,1]) for r in columns.values() if len(r)>1]
    # Registered pairs must stay aligned to the live wall vertices. Ignore
    # unreferenced SBC rows left over from retired walls and appended jumps.
    walls = {}
    for kind in ("w00","w00-shell","g00-shell"):
        a,b=Layer(old[kind]),Layer(new[kind])
        active = np.intersect1d(np.arange(len(a.v)),b.f)
        tests = []
        for z in row["anchors"]:
            for i in (z["lower"],z["upper"]):
                diff = a.v[active]-g.v[i]
                near = active[(np.hypot(diff[:,0],diff[:,2]) < .05) & (np.abs(diff[:,1])<2)]
                for j in near:
                    old_d = a.v[j,1]-g.v[i,1]
                    new_d = b.v[j,1]-h.v[i,1]
                    tests.append(abs(new_d-old_d))
        check(len(tests)>=25 and max(tests)<(1.01 if (code,kind)==(1508,"g00-shell") else .05),
              f"Wall ties {code} {kind}")
        walls[kind]=dict(matches=len(tests), maxChange=round(float(max(tests)),4))
    report["anchors"]=walls
    if n==1:
        lower=np.flatnonzero(zones==1)
        check(len(lower)==267 and np.all(np.abs(h.v[lower,1]-row["datum"])<.01),"Climb apron")
        feet=[p for p in pairs if zones[p[0]]==1 and zones[p[-1]]>1]
        check(len(feet)==33 and len(row["anchors"])==44 and row["ledge"],"Apron climbs and jump")
        report.update(footColumns=len(feet), levelNodes=len(lower))
    if n==8:
        west=[(i,j) for i,j in pairs if zones[i]==zones[j]==3 and g.v[i,0] < -2000]
        front=[(i,j) for i,j in west if g.v[i,2]>-1200]
        rear=[(i,j) for i,j in west if g.v[i,2]<=-1200]
        high=[(i,j) for i,j in pairs if zones[i]==3 and zones[j]==4]
        check((len(front),len(rear),len(high))==(9 if s==2 else 7,15,27),"Restored steps")
        front_delta=[h.v[j,1]-h.v[i,1] for i,j in front]
        check(all(abs((h.v[j,1]-h.v[i,1])-(g.v[j,1]-g.v[i,1]))<.01 for i,j in west),"Step profile")
        check(all(abs(h.v[j,1]-h.v[i,1]-1500)<.02 for i,j in high), "Large climb")
        if s==15:
            for i,j in ((1531,510),(1504,1529)):
                check(abs((h.v[j,1]-h.v[i,1])-(g.v[j,1]-g.v[i,1]))<.005,"Narrow front tips")
        angle=h.angle[ids[g.zones[ids]==3]]
        check(angle.max()<(22 if s==2 else 29) and np.percentile(angle,95)<17,"Abrupt grade beside climb")
        report.update(front=len(front),rear=len(rear),climb=len(high),
                      frontRange=[round(float(v),2) for v in (min(front_delta),max(front_delta))],
                      maximumSlope=round(float(angle.max()),2))
    if code==209:
        triple = [r for r in pairs if len(r)==3 and zones[r[0]]==3]
        check(len(triple)==1 and np.allclose(np.diff(h.v[triple[0],1]),[0,110],atol=.01),
              "Three-level shore column")
        pairs = [r for r in pairs if len(r)==2]
        edge=[(i,j) for i,j in pairs if zones[i]==1 and zones[j]==3]
        check(len(edge)==29 and all(abs(h.v[i,1]-h.v[j,1])<.01 and abs(h.v[i,1]+18.6)<.01
                                    for i,j in edge),"First shore lip")
        rear=Counter(round(h.v[j,1]-h.v[i,1]) for i,j in pairs if zones[i]==zones[j]==3)
        check(rear=={110:16,70:5},"Remaining ledges")
        report.update(mergedShore=len(edge),rear=sum(rear.values())+1)
    if n==4:
        # One column also includes the intermediate top of the ridge.
        check(len(row["anchors"])==27,"Retained risers")
        rise=[h.v[j,1]-h.v[i,1] for i,j in ((244,274),(245,276),(246,277),(247,275),(131,132))]
        check([round(x) for x in rise]==[195,185,172,200,165],"Restored eastern strip")
        for i,kind in enumerate(("w00","w00-shell")):
            a,b=Layer(old[kind]),Layer(new[kind])
            check(len(a.f)-len(b.f)==(218,141)[i],"Unexpected wall retirement")
        check(all(abs(p["after"]-row["datum"])<.01 for p in row["sites"] if p["label"] in ("F2","G2.3")),
              "Cave and ore positions")
        report.update(eastRises=[round(float(x),3) for x in rise],deckHeight=round(row["datum"],3))
    return report


def normal_repairs(code, old, new, report):
    """Recheck indexed normals in the packed MOD against the final SBC independently."""
    from area_geometry import Layer
    ids=np.asarray(report["normalRepairs"],dtype=int)
    if not len(ids):
        return {"count":0}
    check(code!=1506 and code%100!=10, "Normals outside the vertical grade")
    p,q,g,o,ofs,stride,f=match_vertices(old["model"],new["model"])
    check(np.array_equal(np.unique(ids),ids) and ids[0]>=0 and ids[-1]<len(q), "Normal ordinals")
    raw=table(new["model"],ofs[ids],12,15)
    axes=raw.view("i1")/127
    check(np.all(np.abs(np.linalg.norm(axes,axis=1)-1)<.009) and axes[:,1].min()>.95,"Collapsed wall normals")
    def relief(x):
        high=np.zeros(len(x))
        span=np.ptp(x[f,1],axis=1)
        np.maximum.at(high,f.ravel(),np.repeat(span,3))
        return high[ids]
    source,after=relief(p),relief(q)
    check(np.min(source)>=16 and np.max(after)<=5 and np.all(source>=8*after) and
          np.min(np.abs(q[ids,1]-p[ids,1]))>=12,"Normal on an intact lip")
    layer=Layer(new["g00"])
    tri=layer.f[(layer.roles==0)&(layer.angle<5.14)&(layer.area>0)]
    a,b,c=layer.v[tri].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    gap=[]
    for point,axis in zip(q[ids],axes,strict=True):
        # Test the three oriented edges with a tenth of a unit of border tolerance.
        hit=np.ones(len(tri),dtype=bool)
        for h,t in ((a,b),(b,c),(c,a)):
            dx,dy,dz=(t-h).T
            hit&=(point[0]-h[:,0])*dz-(point[2]-h[:,2])*dx>=-.11*np.hypot(dx,dz)
        delta=np.abs(np.sum((point-a)*normal,axis=1)/normal[:,1])
        viable=hit & (normal@axis>.968)
        gap.append(float(delta[viable].min(initial=1e8)))
    check(max(gap)<7.03, "Normal without level floor support")
    return dict(count=int(len(ids)),lowestY=round(float(axes[:,1].min()),4),
                contact=round(max(gap),4),span=round(float(np.max(after)),4),sha256=sha(raw.tobytes()))


def previous_edges(retail, old, new):
    """Compare the same primary vertex pairs against the prior test release."""
    p,q,g,o,after,stride,f=match_vertices(retail,new)
    if old==retail:
        before=o
    else:
        before=match_vertices(retail,old)[4]
    b,a=table(old,before),table(new,after)
    changed=(b!=a).any(1) & (stride>=28)
    edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    edges=edges[changed[edges].any(1) & (stride[edges]>=28).all(1)]
    def score(rgb):
        grey=rgb[:,:3]@np.array([.25,.5,.25])
        delta=np.abs(grey[edges[:,0]]-grey[edges[:,1]])
        return [round(float(x),3) for x in (np.mean(delta),np.percentile(delta,90))]
    prior=score(b)
    current=score(a)
    check(len(edges)>200 and current[0]<prior[0] and current[1]<prior[1],"Residual colour steps")
    return dict(pairs=len(edges),before=prior,after=current)


def audit(root, region, previous):
    from area_archives import extra_models, folder
    files,m,_=packet(root,region)
    last=packet(folder(previous,"Combined"),region)[0]
    src=stock(region)
    report={}
    for r in m["areas"]:
        s,n=r["stage"],r["room"]
        key=name(s,n)
        code=100*s+n
        old=read(src,s,n)
        new=read(files,s,n)
        try:
            active=shade(old["model"],new["model"],code)
            prior=old["model"] if code==1506 else selected(last[key],{MOD})[key+"d"]
            active["normals"]=normal_repairs(code,old,new,r)
            active["versus0100"]=previous_edges(old["model"],prior,new["model"])
            side={}
            if extra_models(code):
                raw=selected(src[key],{MOD})
                out=selected(files[key],{MOD})
                for part in extra_models(code):
                    if part=="-k01":
                        continue
                    k=key+"d"+part
                    side[k]=shade(raw[k],out[k],code,False)
            check(r["painted"]==active["rgb"] and r["frosted"]==(112 if code==403 else 0)
                  and r["apronUV"]=={201:290,1501:302}.get(code,0), "Final paint count")
            if code in (205,1505,1807):
                parts={205:[18,22],1505:[18,19],1807:[158,167]}[code]
                p,q,g,o,no,_,_=match_vertices(old["model"],new["model"])
                changed=(table(old["model"],o)[:,:3]!=table(new["model"],no)[:,:3]).any(1)
                active["additionalMaterials"]={str(j):int((changed&(g==j)).sum()) for j in parts}
                check(min(active["additionalMaterials"].values())>=8,"Web or sand material missing")
            active["scenery"]=side
            pass2=r["ambient"]
            check(pass2["method"]=="area-ambient/1" and pass2["detail"]==65 and
                  pass2["changed"]==sum(pass2[k] for k in ("bed","rim","scenery"))==
                  pass2["brighter"]+pass2["darker"] and pass2["additional"]>0,
                  "Incomplete ambient pass")
            check(sum(side.values())==pass2["scenery"],"Side paint count")
            if code!=1502:
                check(active["alpha"]==r["pairedPaint"],"Paired tint accounting")
            else:
                check(r["shoreMatches"]==71,"Inlet paint contacts")
            if code==1506:
                check(all(old[k]==new[k] for k in (*LAYER,"info","camera")) and
                      all(x["previous"]==x["result"] for x in r["sites"]+r["routes"]),
                      "Volcanic 06 non-light edit")
            if code in (201,1501,208,1508,209,1704,1804):
                active["repairs"]=steps(code,old,new,r)
            report[key]=active
        except Exception as exc:
            raise ValueError(region+" "+key+" "+str(exc)) from exc
    check(len(report)==len(CODES)==30,"Missing rooms")
    return report
