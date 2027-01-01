from steppe_data import h,u
import zlib
MRL=0x2749c8a8
TEX=0x241f5deb
def values(m,r):
 nm=u(m,48)
 lut={}
 for i in range(u(r,8)):
  a=u(r,24)+60*i
  pos=u(r,a+52)
  j=u(r,pos+28)-1
  b=u(r,20)+j*76+12
  if 0<=j<u(r,12) and r[pos+24]%16==3:
   lut[u(r,a+4)]=r[b:b+64].split(b'\0')[0].decode().split('\\')[-1]
 for k in range(h(m,8)):
  a=u(m,52)+48*k
  index=u(m,a+4)>>12&4095
  loc=nm+index*128
  key=m[loc:loc+128].split(b'\0')[0]
  label=lut.get(~zlib.crc32(key)&0xffffffff,'?')
  start=u(m,56)+u(m,a+16)+u(m,a+12)*m[a+10]
  yield k,label,start,h(m,a+2),m[a+10]
