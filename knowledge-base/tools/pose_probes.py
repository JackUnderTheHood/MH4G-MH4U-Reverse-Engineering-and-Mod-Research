"""Exercise the six actor rotation selectors used by a GP parent and the stock placement update."""
from __future__ import annotations

import math
import struct
from itertools import permutations,product

from actor_probes import load_word
from entry_checks import recover,targets
from native_index import require
from owner_probes import Owner,O,P,T,REQ,IDENTITY,FULL,ZERO,lookup as owners
from replay_native import u32


def lookup(images):
    actors = recover(images,{24185:(0,0xD8),2672:(0,0x84)})
    rows = owners(images)
    for reg,r in rows.items():
        im = images[reg]
        r.update(actors[reg])
        targets(im,r,[(24185,0xF4+16*n,24370+n) for n in range(6)])
        for n in range(6):
            require(load_word(im,r[24185]+0xD8+4*n)==r[24185]+0xF0+n*16,"Actor switch")
            targets(im,r,((24370+n,0x4C,24691),(24370+n,0x38 if n in (1,2,5) else 0x3C,24692)))
    return rows


def pack(*v):
    return struct.pack("<%df"%len(v),*v)


def floats(b):
    return struct.unpack("<%df"%(len(b)//4),b)


def near(x,y,tol=0.00001):
    return len(x)==len(y) and all(abs(a-b)<tol for a,b in zip(x,y))


def rotation(q):
    x,y,z,w = q
    return (1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y),0,
            2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x),0,
            2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y),0,
            0,0,0,1)


def axes(angles,order):
    def transform(v,k):
        a,b = (k+1)%3,(k+2)%3
        c,s = math.cos(angles[k]),math.sin(angles[k])
        v[a],v[b] = v[a]*c-v[b]*s,v[b]*c+v[a]*s
    rows = []
    for n in range(3):
        v = [int(n==j) for j in range(3)]
        for k in order:
            transform(v,k)
        rows.extend((*v,0))
    return (*rows,0,0,0,1)


def angles(m):
    samples = (0,0.125,-0.25,0.5,-0.875,1,-1)
    for y,x in product(samples,samples):
        for i,expected in ((24691,math.asin(y)),(24692,math.atan2(y,x))):
            m.uc.reg_write(m.a.UC_ARM_REG_S0,int.from_bytes(pack(y),"little"))
            m.uc.reg_write(m.a.UC_ARM_REG_S1,int.from_bytes(pack(x),"little"))
            m.call(i)
            require(abs(floats(u32(m.uc.reg_read(m.a.UC_ARM_REG_S0)))[0]-expected)<1e-6,"VFP scalar")
    for n,order in enumerate(permutations(range(3))):
        for xyz in product((-0.8,-0.25,0,0.5),repeat=3):
            m.put(REQ,pack(*xyz))
            m.put(P+56,u32(n|0xBB0000))
            m.call(14245,P,REQ)
            mat = axes(xyz,order)
            require(near(rotation(floats(m.get(P+80,16))),mat),"Euler order")
            m.put(T,pack(*mat))
            m.put(T+64,b"k"*20)
            m.call(24370+n,T+64,T)
            require(near(floats(m.get(T+64,16)),(*xyz,0)) and m.get(T+80,4)==b"kkkk","Matrix angles")
            m.call(24185,T+64,P)
            require(near(floats(m.get(T+64,16)),(*xyz,0)) and m.r[24370+n] in m.trace,
                    "Actor angle selector")
        for sign in (-1,1):
            xyz = [0.25,-0.5,0.75]
            xyz[order[1]] = sign*math.pi/2
            mat = axes(xyz,order)
            m.put(T,pack(*mat))
            m.call(24370+n,T+64,T)
            recovered = floats(m.get(T+64,16))
            if n==4 and sign==1:
                require(near(recovered,(math.pi/2,0,0,0)) and
                        not near(axes(recovered[:3],order),mat),"Positive X counterexample")
            else:
                require(near(axes(recovered[:3],order),mat) and recovered[3]==0,"Pole matrix")
    for q in product((.5,-.5),repeat=4):
        mat = rotation(q)
        if abs(mat[9])!=1 or q[3]<0:
            continue
        m.put(P+56,u32(4))
        m.put(P+80,pack(*q))
        m.call(24185,T,P)
        rec = floats(m.get(T,16))
        require(near(axes(rec[:3],(2,0,1)),mat)==(mat[9]>0) and
                (mat[9]>0 or near(rec,(math.pi/2,0,0,0))),"Unit quaternion at pole")
    for n in (6,7,65535):
        m.put(P+56,u32(n))
        m.put(P+80,pack(.5,.5,.5,.5))
        m.call(24185,T,P)
        require(m.get(T,16)==bytes(16),"Fallback actor constant")


def update(m):
    from mount_probes import TURN,OFFSET,PREVIOUS,QUATERNION,TURNED
    for state,mode,stop,scale in product((-1,0,1,2,3,9),range(4),range(4),((1,1,1),(2,3,4))):
        m.clear()
        m.call(22251,O)
        m.put(P+4,u32(max(state,0)))
        m.put(P+176,TURN)
        m.put(O+48,u32(P if state>=0 else 0)+u32(FULL))
        m.put(O+64,PREVIOUS)
        m.put(O+80,QUATERNION)
        m.put(O+96,pack(*scale))
        m.put(O+0x114,u32((mode<<28)|42)+u32(stop))
        m.put(O+0x120,IDENTITY)
        m.put(O+0x160,OFFSET)
        m.call(2672,O)
        active = state>=0 and state&7 in (1,2)
        lost = state>=0 and not active
        expected = TURNED if active and mode!=3 else ZERO if lost else PREVIOUS
        basis = floats((TURN if active and mode<2 else IDENTITY)[:48])
        display = pack(*(value*scale[i//4] for i,value in enumerate(basis)))
        require(m.get(O+0x120,64)==pack(*basis)+expected+pack(1) and
                m.get(O+176,64)==display+expected+pack(1) and m.get(O+64,12)==expected and
                m.word(O+48)==(P if active else 0) and m.word(O+0x118)==(stop|int(lost)<<25),
                "Effect placement update")
        require((m.r[19127] in m.trace)==lost and (m.r[19149] in m.trace)==(lost and stop==0) and
                (m.r[19120] in m.trace)==(lost and stop==2) and bool(m.word(O+240)&32)==(lost and stop==1),
                "Parent release path")


def survey(images):
    rows = lookup(images)
    result = {}
    for reg,r in rows.items():
        m = Owner(images[reg],reg,r)
        angles(m)
        update(m)
        counts = {i:m.summary[i] for i in (2672,24185,*range(24370,24376),24691,24692)}
        require(all(counts.values()) and (not result or result==counts),"Rotation coverage")
        result = counts
    return {i:(*(r[i] for r in rows.values()),n) for i,n in result.items()}
