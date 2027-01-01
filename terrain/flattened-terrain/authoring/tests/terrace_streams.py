"""Reconstruct native stream constraints without using the C# encoder."""
from collections import defaultdict, Counter
from math import dist, hypot, isfinite
import struct

from level_items import nearest, surface
from steppe_data import parts, sbc_geometry, sbc_offsets, unpack
from steppe_mesh import grids, normal, unit
from verify_fields import h, u, vertices, vec, dot, sub, check

# The replacement area uses new leading meshes, while the two wall streams
# keep their native faces and receive a suffix inside the leading part.
PARTS = {
    "g00": (1118,1122,719), "g00-shell": (378,378,260), "cam": (378,378,260),
    "w00": (878,1058,838), "w00-shell": (957,964,758)
}


def intervals(blob):
    start=sbc_offsets(blob)[2]
    for at,l,count,face,n,v,size,role in parts(blob):
        nx,nz=unpack(blob,start+40,"2H")
        index=start+46+8*nx*nz
        boxes=index+4+2*u(blob,index)
        end=boxes+count*28
        yield start,boxes,end
        start=end


def check_bounds(blob, points):
    top=vec(blob,56)
    low=vec(blob,40)
    cells=list(intervals(blob))
    tree=cells[-1][2]
    check(blob[tree:tree+4]==b"BVHC" and vec(blob,tree+16)==low and vec(blob,tree+32)==top,"Root BVHC interval")
    for (at,l,total,f,n,first,count,role),(start,_,_) in zip(parts(blob),cells):
        a,b=vec(blob,at),vec(blob,at+16)
        check(vec(blob,start+8)==a and vec(blob,start+24)==b,"Grid interval differs from part")
        check(all(x<=z+.01 and w<=y+.01 for x,y,z,w in zip(low,top,a,b)), "Root interval")
        check(all(all(x-.002<=p<=y+.002 for x,p,y in zip(a,pt,b)) for pt in points[first:first+count]),"Part interval")
        found=False
        for row in range(tree+64,len(blob),112):
            for k in range(row+16,row+32,4):
                if tuple(unpack(blob,k+16*j,'f')[0] for j in range(6))==a+b:
                    found=True
        check(found,"No exact BVHC leaf")
    return tree


def within(left,right,allowed):
    check(len(left)==len(right),"Field length differs")
    for i,(a,b) in enumerate(zip(left,right)):
        if a!=b:check(i in allowed,"Unexpected field edit at "+hex(i))


def words(*locations):
    return {i+j for i in locations for j in range(4)}


# Reconstruct the intended subdivision independently from the emitted data.
# The six edges are in original vertex space, so two children on a split
# inherit one parent's slot even when a parent was already split earlier.
POOL_EDGES=((31,35,.53),(17,35,.58),(30,35,.61),(21,86,.42),(21,91,.405),(86,91,.50))


def pool_heights(stock,raw):
    from field_routes import plane
    from steppe_data import fetch
    before=surface(fetch(stock,6,"g00"))
    after=surface(raw["g00"])
    a=sbc_geometry(fetch(stock,6,"g00-shell"))[0]
    b=sbc_geometry(raw["g00-shell"])[0]
    for pt,(left,right,f) in zip(b[len(a):],POOL_EDGES):
        v=tuple(x*(1-f)+y*f for x,y in zip(a[left],a[right]))
        gap,i,base=nearest(before,v)
        check(gap<180 and i>=0,"Pool source support")
        target=plane(after[i],v[0],v[2])+max(-12,min(14,v[1]-base))
        check(dist(pt,(v[0],target,v[2]))<.003,"Shell resampling")


def pool_stream(old,new,av,at,bv,bt):
    check((len(old),len(av),len(at))==(49818,198,299) and
          (len(new),len(bv),len(bt))==(50922,204,311),"Pool topology size")
    check(list(parts(new))==[(72,0,311,0,311,0,204,0)],"Pool part")
    fa,va,ga=sbc_offsets(old)
    fb,vb,gb=sbc_offsets(new)
    within(old[ga:ga+46],new[gb:gb+46],words(12,28))
    check(u(new,gb+46+8*43*47)==4467,"Pool lookup length")
    within(old[:144],new[:144],words(20,24,28,44,60,76,92,120,128,136))
    expected=[(t,i) for i,t in enumerate(at)]
    for k,(a,b,f) in enumerate(POOL_EDGES,len(av)):
        changes=[]
        for j,(t,i) in enumerate(expected):
            if not {a,b}<=set(t):continue
            p=next(m for m in range(3) if t[m] not in (a,b))
            x,y,z=t[(p+1)%3],t[(p+2)%3],t[p]
            expected[j]=((x,k,z),i)
            changes.append(((k,y,z),i))
        check(len(changes)==2 and {t[1] for t,i in changes}=={a,b},"Conforming pool edge")
        expected.extend(changes)
    check([t for t,i in expected]==bt,"Pool face order and winding")
    for i,v in enumerate(bv):
        check(isfinite(v[1]) and new[vb+16*i+12:vb+16*i+16]==bytes(4),"Pool vertex tail")
        if i<len(av):check(v[::2]==av[i][::2],"Shifted pool vertex")
    for j,(t,i) in enumerate(expected):
        src,dst=fa+32*i,fb+32*j
        slot=h(old,src+18)
        check(unpack(new,144+10*j,"5H")== (j,65535,65535,65535,slot),"Pool face link")
        check(old[src+18:src+24]==new[dst+18:dst+24] and
              old[src+27:src+32]==new[dst+27:dst+32],"Pool tags")
        check(t==at[i] or vec(new,dst)[1]>.8,"Inverted pool face")
        special={(a,at[i][(m+1)%3]):old[src+24+m] for m,a in enumerate(at[i]) if old[src+24+m]<2}
        found={(a,t[(m+1)%3]):new[dst+24+m] for m,a in enumerate(t) if new[dst+24+m]<2}
        check(found=={side:v for side,v in special.items() if set(side)<=set(t)},"Pool special edge")
        check(set(new[dst+24:dst+27])<={0,1,2,4},"Pool edge domain")
    return sum(x!=y for x,y in zip(av,bv))


# (inserted faces, inserted vertices, replaced faces) in the one static
# part of each file. No indices in local platform parts are renumbered.
CUTS = {
    9: {"g00-shell":(29,15,17)},
    4: {"g00":(90,154,77), "g00-shell":(66,100,39), "cam":(71,71,16),
        "w00":(24,32,0), "w00-shell":(24,32,0)},
    8: {"g00":(18,11,7), "g00-shell":(18,11,6), "cam":(20,12,2),
        "w00":(12,16,0), "w00-shell":(12,16,0)}
}


TRAIL_CUTS = {
    4: {"g00":(400,592,331), "g00-shell":(332,367,127), "cam":(385,308,44),
        "w00":(60,68,0), "w00-shell":(60,68,0)},
    8: {"g00":(69,49,7), "g00-shell":(42,28,6), "cam":(44,29,2),
        "w00":(30,34,0), "w00-shell":(30,34,0)}
}
BRIDGE_CUTS = {"g00": (533,692,332), "g00-shell": (415,428,128), "cam": (455,359,44),
               "w00": (120,136,0), "w00-shell": (120,136,0)}
TRAIL_SHELF = {"g00": (1210,1214,790), "g00-shell": (474,474,313), "cam": (474,474,313),
               "w00": (894,1074,854), "w00-shell": (973,980,774)}


RAISED_CUTS = {"g00":(510,681,332), "g00-shell":(450,465,128), "cam":(490,396,44),
               "w00":(120,188,0), "w00-shell":(120,188,0)}


def cut_stream(n,key,old,new,av,at,bv,bt,left,right,old_cell,new_cell,trail=False,jump=False,raised=False):
    fa,va,_=sbc_offsets(old)
    fb,vb,gb=sbc_offsets(new)
    base=72+72*h(new,16)
    _,link,links,face,faces,start,count,_=left
    df,dv,expected=RAISED_CUTS[key] if raised else BRIDGE_CUTS[key] if jump else (TRAIL_CUTS if trail else CUTS)[n][key]
    check(len(bt)==len(at)+df and len(bv)==len(av)+dv,"Cut growth")
    if raised and key.startswith("w"):
        df-=4
        dv-=8
    check(right==(left[0],link,links+df,face,faces+df,start,count+dv,0),"Cut part ranges")
    within(old[old_cell[0]:old_cell[0]+46],new[new_cell[0]:new_cell[0]+46],words(12,28))
    replaced={j for j in range(faces) if at[face+j]!=bt[face+j]}
    check(len(replaced)==expected,"Unexpected cut face count")
    changes=replaced|set(range(faces,faces+df))
    singles={h(old,base+10*(link+j)):j for j in range(links) if h(old,base+10*(link+j)+2)==65535}
    check(replaced<=singles.keys(),"Compound links cannot be cut")
    changed_links={singles[i] for i in replaced}
    for j in range(links):
        if j in changed_links:continue
        pos=base+10*(link+j)
        check(new[pos:pos+10]==old[pos:pos+10],"Unrelated link changed")
        a=old_cell[1]+28*j
        b=new_cell[1]+28*j
        within(old[a:a+28],new[b:b+28],words(4,20))
    moved=0
    for j in range(start,start+count+dv):
        check(all(isfinite(c) for c in bv[j]),"Nonfinite vertex")
        tail=new[vb+16*j+12:vb+16*j+16]
        if j<start+count:
            check(av[j][::2]==bv[j][::2] and tail==old[va+16*j+12:va+16*j+16],"Cut moved XZ or flags")
            moved+=av[j]!=bv[j]
        else:
            check(tail==bytes(4),"Unexpected new SBC vertex flags")
    kinds=Counter()
    for j in range(faces+df):
        a,b=fa+32*(face+j),fb+32*(face+j)
        if j not in changes:
            check(old[a+12:a+24]==new[b+12:b+24] and old[a+27:a+32]==new[b+27:b+32],"Kept face tags")
            for k in range(24,27):
                check(old[a+k]==new[b+k] or {old[a+k],new[b+k]}=={2,4},"Kept face special edge")
            continue
        slot=h(new,b+18)
        kinds[new[gb-32*(h(new,18)-slot)]]+=1
        pos=base+10*(link+(singles[j] if j<faces else links+j-faces))
        check(unpack(new,pos,"5H")== (j,65535,65535,65535,slot),"New face link")
        check(set(new[b+24:b+27])<={0,2,4},"New edge flags")
        wall=key.startswith("w")
        ny=vec(new,b)[1]
        check(abs(ny)<.0001 if wall else ny>.44,"Tilted wall or folded support")
    if key.startswith("w"):
        expected={4:12*(df//30),6:2*(df//30),247:16*(df//30)} if trail else {4:df//2,247:df//2}
        if raised:
            expected={4:40,6:4,247:48,1:12,241:12}
        check(kinds==expected,"Step side and cap materials")
    else:
        expected_kinds={9:{"g00-shell":{0:46}},
                        4:{"g00":{0:38,123:49,4:68,126:12},"g00-shell":{0:43,4:62},"cam":{0:87}},
                        8:{"g00":{0:25},"g00-shell":{63:24},"cam":{0:22}}}
        if trail:
            expected_kinds={4:{"g00":{0:332,4:190,123:178,126:31},"g00-shell":{0:282,4:177},"cam":{0:429}},
                            8:{"g00":{0:22,4:27,123:27},"g00-shell":{63:21,4:27},"cam":{0:46}}}
        if jump:
            expected_kinds[4]={"g00":{0:351,4:250,123:233,126:31},
                               "g00-shell":{0:303,4:240},"cam":{0:499}}
        if raised:
            expected_kinds[4]={"g00":{0:444,123:175,4:192,126:31},
                               "g00-shell":{0:396,4:182},"cam":{0:534}}
        check(kinds==expected_kinds[n][key],"Surface material coverage")
    return moved


def sbc(old,new,n,key,refined=False,refit=False,trail=False,aligned=False,jump=False,raised=False):
    check(not raised or (n==4 and trail and refit and not jump),"Invalid raised crossing")
    jump=jump and n==4 and trail
    trail=trail and n in (4,7,8)
    av,at=sbc_geometry(old)
    bv,bt=sbc_geometry(new)
    fa,va,ga=sbc_offsets(old)
    fb,vb,gb=sbc_offsets(new)
    pa,pb=list(parts(old)),list(parts(new))
    cut=refit and key in CUTS.get(n,{})
    extra=n==7
    wall=extra and key.startswith("w")
    replace=extra and not wall
    base=72+72*len(pa)
    check(len(pa)==len(pb) and len(new)%2==0,"Alignment or part count")
    growth=(3 if wall else 2) if trail and key.startswith("w") else 2*wall
    ground_slots = {
        (7,"g00"): [(5,4),(5,123),(11,4),(11,123)],
        (7,"g00-shell"): [(0,4)],
        (8,"g00"): [(9,4),(9,123),(7,4),(7,123)],
        (8,"g00-shell"): [(0,4)]
    }.get((n,key),[]) if trail else []
    if jump:
        ground_slots={"g00":[(13,4),(13,123)],"g00-shell":[(12,4)]}.get(key,[])
    growth+=len(ground_slots)
    check(old[:18]==new[:18] and h(new,18)==h(old,18)+growth,"Unexpected attributes")
    check(old[va+16*len(av):ga]==new[vb+16*len(bv):gb-32*growth],"Original attribute bytes")
    if ground_slots:
        for j,(slot,kind) in enumerate(ground_slots):
            a=ga-32*(h(old,18)-slot)
            b=gb-32*(growth-j)
            check(new[b:b+32]==bytes([kind])+old[a+1:a+32],"Local ledge floor material")
    elif growth and trail:
        parent={4:(1,2),8:(2,1),7:(0,2)}[n][key.endswith("-shell")]
        rail=(12 if key=="w00" else 1)
        for j,kind in enumerate((4,247,6) if wall else (4,6)):
            src=ga-32*(h(old,18)-(rail if kind==247 else parent))
            expected="f70400020000000001000100" if kind==247 else f"{kind:02x}0000020100000000040000"
            offset=gb-32*(growth-j)
            check(new[offset:offset+32]==bytes.fromhex(expected)+old[src+12:src+32],"Local wall action")
    elif wall:
        for j,expected in enumerate(["040000020000000000040000","f70400020000000001000100"]):
            parent=((0,12) if key=="w00" else (2,1))[j]
            offset=ga-32*(h(old,18)-parent)
            loc=gb-64+j*32
            check(new[loc:loc+32]==bytes.fromhex(expected)+old[offset+12:offset+32],"Regional step attribute")
    head=words(44,60)
    if extra or cut:
        head.update(words(20,24,28))
        if growth:head.update((18,19))
    first_l=first_f=first_v=0
    if replace and key=="g00":first_l,first_f,first_v=172,176,161
    if wall:first_l,first_f,first_v=pa[0][2],pa[0][4],pa[0][6]
    if extra:
        dims=(410,410,276) if refit and key in ("g00-shell","cam") else PARTS[key]
        if trail:dims=TRAIL_SHELF[key]
        if trail and aligned and key in ("g00-shell","cam"):dims=(506,506,329)
        check(pb[0][2::2]==dims,"Unexpected shelf part")
    old_cells,new_cells=list(intervals(old)),list(intervals(new))
    pool=refined and n==6 and key=="g00-shell"
    if pool:head.update(words(20,24,28,76,92,120,128,136))
    native=pool_stream(old,new,av,at,bv,bt) if pool else 0
    for idx,(left,right) in enumerate(zip(pa,pb)):
        if pool:break
        addr,link,links,face,faces,start,count,role=left
        addr2,l,ll,f,ff,s,ss,role2=right
        check(addr==addr2 and role==role2,"Switch part order or role")
        head.update(words(addr+4,addr+20))
        end_wall=raised and key.startswith("w") and role==4
        if cut:
            df,dv,_=RAISED_CUTS[key] if raised else BRIDGE_CUTS[key] if jump else (TRAIL_CUTS if trail else CUTS)[n][key]
            index,= [j for j,p in enumerate(pa) if p[-1]==0]
            if raised and key.startswith("w"):
                end_index,=[j for j,p in enumerate(pa) if p[-1]==4]
                if idx<=end_index:
                    df-=4
                    dv-=8
                if end_wall:
                    head.update(words(addr+48,addr+56,addr+64))
            if idx>=index:
                head.update(words(*(addr+(48 if idx==index else 44)+8*j for j in range(3))))
            if idx==index:
                native+=cut_stream(n,key,old,new,av,at,bv,bt,left,right,old_cells[idx],new_cells[idx],trail,jump,raised)
                continue
            check((l,f,s)==((link+df,face+df,start+dv) if idx>index else (link,face,start)),"Shifted local offsets")
        if extra:
            head.update(words(*(addr+(48 if not idx else 44)+8*j for j in range(3))))
        if end_wall:
            check((links,faces,count)==(4,4,6) and (ll,ff,ss)==(8,8,14),"Exposed west wall")
            for j in range(4,8):
                a=fb+32*(f+j)
                slot=1 if key=="w00" else 2
                check(unpack(new,base+10*(l+j),"5H")== (j,65535,65535,65535,slot)
                      and h(new,a+18)==slot and abs(vec(new,a)[1])<.0001
                      and set(new[a+24:a+27])<={0,2,4},"Exposed wall tags")
            for j in range(s+6,s+14):
                check(new[vb+16*j+12:vb+16*j+16]==bytes(4),"Exposed wall flags")
        elif idx or not extra:check((links,faces,count)==(ll,ff,ss),"Unexpected secondary changes")
        if idx==0 and extra:links,faces,count=first_l,first_f,first_v
        check(old[base+10*link:base+10*(link+links)]==new[base+10*l:base+10*(l+links)],"Native link stream")
        pillar=n==9 and (key,role) in {("w00",1),("w00-shell",1),("g00-shell",2)}
        fixed=replace or role!=0 and n!=4 and not pillar
        for j in range(count):
            i=start+j;k=s+j
            check(av[i][::2]==bv[k][::2] and isfinite(bv[k][1]) and
                  old[va+16*i+12:va+16*i+16]==new[vb+16*k+12:vb+16*k+16],"Native SBC XZ or tail")
            if fixed:check(av[i]==bv[k],"Unexpected change on retained part")
            if pillar and av[i]!=bv[k]:
                check((key=="g00-shell" and av[i][1]<0 and bv[k][1]==-344) or
                      (key.startswith("w00") and abs(av[i][1]+442.03174)<.002 and bv[k][1]==-659),
                      "Only the lower contacts of the pillar can move")
            native+=int(av[i]!=bv[k])
        for j in range(faces):
            x=fa+32*(face+j);y=fb+32*(f+j)
            if fixed:check(old[x:x+32]==new[y:y+32],"Retained SBC face")
            check(old[x+12:x+24]==new[y+12:y+24] and old[x+27:x+32]==new[y+27:y+32],"Native SBC tag")
            for k in range(24,27):
                a,b=old[x+k],new[y+k]
                check(a==b or {a,b}=={2,4},"Non-geometric edge tag")
        if idx or not extra:
            a,b,c=old_cells[idx];x,y,z=new_cells[idx]
            if end_wall:
                within(old[a:a+46],new[x:x+46],words(12,28))
            else:
                within(old[a:b],new[x:y],words(12,28))
            if fixed:check(old[b:c]==new[y:z],"Retained secondary boxes")
            for i in range(links):
                within(old[b+28*i:b+28*(i+1)],new[y+28*i:y+28*(i+1)],words(4,20))
    within(old[:base],new[:base],head)
    old_tree=old_cells[-1][2]
    tree=check_bounds(new,bv)
    allowed=words(20,36)
    for j in range(64,len(new)-tree,112):
        allowed.update(words(*(j+i for i in (32,36,40,44,80,84,88,92))))
    within(old[old_tree:],new[tree:],allowed)
    tri=vertices(bv,bt)
    counts=grids(new,new,tri,set(),set())
    sides=defaultdict(list)
    for i,(face,t) in enumerate(zip(bt,tri)):
        addr=fb+32*i
        check(dot(unit(normal(t)),vec(new,addr))>.9999,"Face normal")
        check(h(new,addr+18)<h(new,18),"Attribute index")
        for k in range(3):sides[tuple(sorted((face[k],face[(k+1)%3])))].append((i,k))
    tested=0
    for pair in sides.values():
        if len(pair)!=2:continue
        for (i,k),(j,m) in (pair,pair[::-1]):
            off=fb+32*i
            flag=new[off+24+k]
            if flag<2:continue
            signed=dot(vec(new,off),sub(tri[j][(m+2)%3],tri[i][k]))
            check(flag==(4 if signed>5 else 2) or abs(signed-5)<.001,"SBC edge mark")
            tested+=1
    if extra:
        roof=60 if trail else 0
        end=pb[0][4]-(2+roof if key=="g00" else 0)
        kinds=Counter()
        for i in range(first_f,end):
            loc=fb+32*i
            slot=h(new,loc+18)
            idx=base+10*(first_l+i-first_f)
            check(unpack(new,idx,"5H")== (i,65535,65535,65535,slot),"Generated link fields")
            kind=new[gb-32*(h(new,18)-slot)]
            kinds[kind]+=1
            if wall:check(abs(vec(new,loc)[1])<1e-4,"Expected vertical wall")
            else:check(vec(new,loc)[1]>0,"Reversed ground")
        if wall:
            check(kinds==({1:38,241:38,4:24,6:4,247:32} if trail else {1:38,241:38,4:22,247:22}),"Wall action types")
        if key=="g00":
            check(all(v[::2]==w[::2] and abs(w[1]-v[1]-2885)<.001 for v,w in
                zip(av[pa[0][6]-4:pa[0][6]],bv[pb[0][6]-4-(50 if trail else 0):pb[0][6]-(50 if trail else 0)])),"Separate eastern roof")
    return dict(faces=len(bt),vertices=len(bv),nativeMoved=native,edgeTests=tested,
                cells=counts["grid_cells"],links=counts["grid_links"],checkedBounds=True)
