"""Bounding-volume updates for a local edited draw."""
import numpy as np
from struct import pack_into

def box(d,off,pts,part):
    lo=pts.min(0)-.5
    hi=pts.max(0)+.5
    center=(lo+hi)*.5
    radius=float(np.max(np.linalg.norm(pts-center,axis=1)))+1.
    pack_into('<4f',d,off,*center,radius)
    pack_into('<3f',d,off+16,*lo)
    pack_into('<3f',d,off+32,*hi)
    if part:
        pack_into('<16f',d,off+48,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,*center,1.)
        pack_into('<3f',d,off+112,*(hi-center))
