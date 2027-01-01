"""Independent checks for the raised channel and the replacement plateau."""
from collections import Counter, defaultdict
import math
import struct

import verify_overlap as overlap
from steppe_data import index, parts, sbc_geometry, sbc_offsets, unpack
from steppe_mesh import grids, normal, unit
from verify_atlas import triangle
from verify_fields import vertices
from verify_patch import check, dot, h, u, vec


def grco_end(d):
    _, _, grid = sbc_offsets(d)
    nx,nz = unpack(d,grid+40,"2H")
    n = grid+46+8*nx*nz
    return n+4+2*u(d,n)+28*u(d,120)


def level_stream(old, new, name):
    """Reconstruct the new part without relying on the editor's mesh parser."""
    ground = name=="g00"
    nv, nf = {"g00": (482,860), "g00-shell": (236,386), "cam": (164,246)}[name]
    begin_v,begin_f,begin_l = (161,176,172) if ground else (0,0,0)
    av,at = sbc_geometry(old)
    bv,bt = sbc_geometry(new)
    fa,va,ga = sbc_offsets(old)
    fb,vb,gb = sbc_offsets(new)
    pa,pb = list(parts(old)),list(parts(new))
    check(len(pa)==len(pb)==(3 if ground else 1) and len(new)%4==0, "SBC alignment or number of parts")
    check(pb[0][1:]==(0,begin_l+nf+2*ground,0,begin_f+nf+2*ground,0,begin_v+nv+4*ground,0),
          "Static ranges")
    check(len(bt)==u(new,24) and len(bv)==u(new,28), "SBC data counts")
    original_head = bytearray(old[:72+72*len(pa)])
    original_tail = bytearray(old[-176:])
    descriptor = bytearray(old[ga:ga+46])
    if ground:
        high = av[pa[0][6]-1][1]+2885
        for blob,fields in ((original_head,(60,92)), (original_tail,(36,144,156)), (descriptor,(28,))):
            for at_ in fields:
                struct.pack_into("<f",blob,at_,high)
        check(all(vec(new,72+16)[1] == bv[pb[0][6]-i][1] for i in range(1,5)), "East roof bound")
    for field in (20,24,28):
        k=(field-20)//4
        diff=pb[0][2+2*k]-pa[0][2+2*k]
        for j in [field,120+8*k]+[116+72*part+8*k for part in range(1,len(pa))]:
            struct.pack_into("<I",original_head,j,u(old,j)+diff)
    start=len(original_head)
    check(original_head==new[:start] and original_tail==new[-176:] and descriptor==new[gb:gb+46],
          "SBC bounds, BVHC lanes or part header")
    check(old[grco_end(old):-176]==new[grco_end(new):-176], "Changed secondary grid")
    for off_a,off_b,unit_size,column,stop_a,stop_b,prefix in (
            (start,start,10,2,fa,fb,begin_l), (fa,fb,32,4,va,vb,begin_f), (va,vb,16,6,ga,gb,begin_v)):
        check(old[off_a:off_a+prefix*unit_size]==new[off_b:off_b+prefix*unit_size], "Changed lower catch")
        check(old[off_a+pa[0][column]*unit_size:stop_a]==new[off_b+pb[0][column]*unit_size:stop_b],
              "Changed regional attribute bytes or switchable part")
    if ground:
        for j in (1,2,3,4):
            i,k=pa[0][6]-j,pb[0][6]-j
            check(av[i][::2]==bv[k][::2] and abs(av[i][1]+2885-bv[k][1])<.001,"Overhead tile placement")
        for j in (1,2):
            i,k=pa[0][4]-j,pb[0][4]-j
            x,y=fa+i*32,fb+k*32
            check(tuple(v+pb[0][6]-pa[0][6] for v in at[i])==bt[k] and
                  old[x:x+12]+old[x+18:x+32]==new[y:y+12]+new[y+18:y+32],
                  "Overhead tile records")
    tris=vertices(bv,bt)
    summary=grids(new,new,tris,set(),set())
    for i,t in enumerate(tris):
        check(dot(unit(normal(t)),vec(new,fb+32*i))>.9999, "Incorrect stored face normal")
    for start_,_,_,face,count,v,n,_ in pb:
        lo,hi=vec(new,start_),vec(new,start_+16)
        check(all(all(l-.002<=x<=h_+.002 for l,x,h_ in zip(lo,p,hi)) for p in bv[v:v+n]),"Part bounds")
        check(all(v<=k<v+n for t in bt[face:face+count] for k in t),"Part-local vertex")
    disk=tris[begin_f:begin_f+nf]
    directed={}
    slots=Counter()
    for j,tri in enumerate(disk):
        check(all(p[1]==8000 for p in tri) and normal(tri)[1]>0,"Plate height or winding")
        i=begin_f+j
        slot=h(new,fb+32*i+18)
        slots[slot]+=1
        check(unpack(new,start+10*(begin_l+j),"5H")== (i,65535,65535,65535,slot),"Plate link")
        check(slot in ((5,7,10,11) if ground else (0,)),"Unknown floor material")
        for k in range(3):
            pair=bt[i][k],bt[i][(k+1)%3]
            check(pair not in directed,"Repeated directed edge")
            directed[pair]=fb+32*i+24+k
    graph=defaultdict(set)
    boundary=set()
    for (v,w),offset in directed.items():
        graph[v].add(w)
        paired=(w,v) in directed
        check(new[offset]==(2 if paired else 0),"Shared edge tag")
        if not paired:
            boundary.add((bv[v],bv[w]))
    reached=set()
    todo=[begin_v]
    while todo:
        q=todo.pop()
        if q in reached:
            continue
        reached.add(q)
        todo.extend(graph[q]-reached)
    interior=(len(directed)-len(boundary))//2
    check(reached==set(range(begin_v,begin_v+nv)) and nv+nf-len(boundary)-interior==1,
          "Plate connectivity or Euler characteristic")
    nearby=index(disk)
    for j,t in enumerate(disk):
        for k in nearby(t):
            if k>j:
                check(overlap.area(overlap.common(t,disk[k]))<.001,"Overlapping plate triangles")
    summary.update(vertices=nv,faces=nf,interior=interior,outer=len(boundary),materials=dict(slots),
                   footprint=sum(normal(t)[1]*.5 for t in disk))
    return summary, disk, boundary


def check_sheets(left,right,same):
    """Each gap is affine. Clipped polygon corners bound the entire overlap."""
    _,p,q,f,_=left
    _,v,w,t,_=right
    a,b,c,d=(vertices(x,y) for x,y in ((p,f),(q,f),(v,t),(w,t)))
    nearby=index(c)
    cases=Counter()
    for i,tri in enumerate(a):
        if triangle(tri,(0,1,2))[0]<1e-6:
            continue
        for j in nearby(tri):
            if (same and j<=i) or triangle(c[j],(0,1,2))[0]<1e-6:
                continue
            common=overlap.common(tri,c[j])
            if overlap.area(common)<.0001:
                continue
            before1,after1,before2,after2=map(overlap.plane,[tri,b[i],c[j],d[j]])
            gaps=[(before1(*pt)-before2(*pt),after1(*pt)-after2(*pt)) for pt in common]
            if max(abs(x-y) for x,y in gaps)<.01:
                continue
            cases["adjusted"]+=1
            for x,y in gaps:
                if abs(x)<.002:
                    check(abs(y)<.005,"Detached contact")
                else:
                    check((y if x>0 else -y)+.005>=.01*abs(x),f"Sheet order at {i}/{j}: {x}, {y}")
            old,new=zip(*gaps)
            prior=min(old)<-.01 and max(old)>.01
            crossed=min(new)<-.01 and max(new)>.01
            check(prior or not crossed,"New crossing")
            if prior:
                cases["existingCrossing" if crossed else "resolvedCrossing"]+=1
            if any(abs(x)>225 and abs(y)<210 for x,y in gaps):
                cases["compressedStacks"]+=1
    return dict(cases)
