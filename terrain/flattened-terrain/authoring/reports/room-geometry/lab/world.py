"""Numeric helpers shared with normal-transition terrain authoring."""
import numpy as np

def scalar(a):return np.asarray(a).astype('<f4').astype(float)

def up_tri(t):
    return np.cross(t[...,1,:]-t[...,0,:],t[...,2,:]-t[...,0,:])

def ramp(q):
    u=np.clip(q,0.,1.)
    return u*u*(3.-2.*u)
