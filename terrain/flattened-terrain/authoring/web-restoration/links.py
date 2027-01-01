from steppe_data import sbc_geometry,sbc_offsets,h
def records(a):
 p,fs=sbc_geometry(a);s,v,_=sbc_offsets(a);t=v+len(p)*16
 for i,tr in enumerate(fs):
  k=h(a,s+i*32+18)
  att=a[t+32*k:t+32*k+32]
  yield i,k,att,tr,tuple(p[j] for j in tr)
def ground(a):
 return {(x,y,z) for i,k,att,tr,tri in records(a) if att[0] in (128,144,148,156) or att[4] in (39,40) for x,y,z in tri}
