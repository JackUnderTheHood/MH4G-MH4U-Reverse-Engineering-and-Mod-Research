"""Order-preserving triangle strip regeneration."""
import numpy as np

def strip(tri):
    rows=tri.tolist()
    out=[]
    for k,(a,b,c)in enumerate(rows):
        n=len(out)
        if n:
            x,y=out[-2:]
            if n&1:x,y=y,x
            if (x,y)==(a,b):out.append(c);continue
            if (x,y)==(b,c):out.append(a);continue
            if (x,y)==(c,a):out.append(b);continue
        if n&1:a,c=c,a
        # If a restart is necessary, aim the new trailing edge at the
        # next face. A cyclic permutation has the same material and winding.
        if k+1<len(rows):
            z=rows[k+1]
            if b not in z:a,b,c=b,c,a
            elif c not in z:a,b,c=c,a,b
        if n:out.extend((out[-1],a))
        out.extend((a,b,c))
    idx=np.array(out,dtype='i4')
    f=np.lib.stride_tricks.sliding_window_view(idx,3).copy()
    f[1::2]=f[1::2,::-1]
    f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
    if f.shape!=tri.shape or not np.all(((f==tri).all(1))|
                      ((np.roll(f,1,axis=1)==tri).all(1))|((np.roll(f,2,axis=1)==tri).all(1))):
        raise ValueError('Strip winding')
    return idx
