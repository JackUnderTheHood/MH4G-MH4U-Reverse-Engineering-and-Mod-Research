"""Collision grid construction for reviewed regional edits."""
import numpy as np
from struct import unpack_from as read,pack,pack_into
from steppe_data import sbc_offsets
from terrace_streams import intervals,check_bounds

def coord(d,at):
    return np.asarray(read('<3f',d,at))

def grid(desc,links,v,f):
    nx,nz=read('<HH',desc,40)
    lo,hi=coord(desc,8),coord(desc,24)
    cells=[[] for _ in range(nx*nz)]
    boxes=bytearray()
    def cell(q):
        k=np.floor((q-lo)/(hi-lo)*[nx,0,nz]).astype(int)
        return np.clip(k,[0,0,0],[nx-1,0,nz-1])[::2]
    for j,(a,b,*_) in enumerate(links):
        p=v[f[[a,b] if b!=65535 else [a]]].reshape(-1,3)
        low=p.min(0)-1
        high=p.max(0)+1
        boxes+=pack('<3fI3f',*low,j,*high)
        x0,z0=cell(low)
        x1,z1=cell(high)
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                cells[x+nx*z].append(j)
    offset=bytearray(8*nx*nz)
    data=[]
    for x in range(nx):
        for z in range(nz):
            k=x+nx*z
            pack_into('<II',offset,k*8,len(cells[k]),len(data))
            data.extend(cells[k])
    return bytes(desc+offset+pack('<I',len(data))+np.asarray(data,dtype='<u2').tobytes()+boxes),len(data),max(map(len,cells))
