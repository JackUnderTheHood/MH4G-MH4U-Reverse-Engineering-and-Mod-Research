#pragma once
#include <stdint.h>
#include <math.h>

namespace GpSustainedBasisV820 {
constexpr uint32_t Version=820, Applied=1u<<7, Restored=1u<<8;
struct Identity {
    uint32_t generation=0,owner=0,generator=0,transform=0,instance=0;
    uint32_t resource=0,descriptor=0,row=0,role=0,thread=0,context=0;
};
inline bool Same(const Identity &a,const Identity &b) {
    return a.generation && a.generation==b.generation && a.owner==b.owner &&
        a.generator==b.generator && a.transform==b.transform && a.instance==b.instance &&
        a.resource==b.resource && a.descriptor==b.descriptor && a.row==b.row &&
        a.role==b.role && a.thread==b.thread && a.context==b.context;
}
inline float Abs(float x) { return x<0 ? -x:x; }
inline bool Finite(float x) { return x==x && x>-1.0e12f && x<1.0e12f; }
inline float Float(uint32_t x) { union { uint32_t u; float f; } v{x}; return v.f; }
inline uint32_t Word(float x) { union { float f; uint32_t u; } v{x}; return v.u; }
inline bool Affine(const uint32_t *m) {
    if(Float(m[3])!=0 || Float(m[7])!=0 || Float(m[11])!=0 || m[15]!=0x3f800000) return false;
    for(unsigned i=0;i<16;++i) if(!Finite(Float(m[i]))) return false;
    return true;
}
inline float Determinant(const float *b) {
    return b[0]*(b[4]*b[8]-b[5]*b[7])-b[1]*(b[3]*b[8]-b[5]*b[6])+b[2]*(b[3]*b[7]-b[4]*b[6]);
}
inline bool Normalize(const uint32_t *m,float *b,float *length) {
    if(!Affine(m)) return false;
    for(unsigned r=0;r<3;++r) {
        float n=0; for(unsigned c=0;c<3;++c) { b[r*3+c]=Float(m[r*4+c]); n+=b[r*3+c]*b[r*3+c]; }
        if(!(n>0.000001f && n<1.0e12f)) return false;
        length[r]=sqrtf(n);
        for(unsigned c=0;c<3;++c) b[r*3+c]/=length[r];
    }
    for(unsigned a=0;a<3;++a) for(unsigned c=0;c<3;++c) {
        float dot=0; for(unsigned k=0;k<3;++k) dot+=b[a*3+k]*b[c*3+k];
        if(Abs(dot-(a==c?1.0f:0.0f))>0.001f) return false;
    }
    return Abs(Abs(Determinant(b))-1.0f)<0.001f;
}
struct Frame { float basis[9]{},position[3]{}; };
inline bool ReadFrame(const uint32_t *m,Frame &f) {
    float length[3]{};
    if(!Normalize(m,f.basis,length) || Determinant(f.basis)<0) return false;
    for(unsigned i=0;i<3;++i) f.position[i]=Float(m[12+i]);
    return true;
}
inline void LocalVector(const float *v,const Frame &f,float *out) {
    for(unsigned r=0;r<3;++r) out[r]=v[0]*f.basis[r*3]+v[1]*f.basis[r*3+1]+v[2]*f.basis[r*3+2];
}
inline void WorldVector(const float *v,const Frame &f,float *out) {
    for(unsigned c=0;c<3;++c) out[c]=v[0]*f.basis[c]+v[1]*f.basis[3+c]+v[2]*f.basis[6+c];
}
inline void Product(const float *v,const float *m,float *out) {
    for(unsigned c=0;c<3;++c) out[c]=v[0]*m[c]+v[1]*m[3+c]+v[2]*m[6+c];
}
struct Reference { Identity identity; bool valid=false; float rotation[9]{},translation[3]{}; };
inline bool Learn(Reference &ref,const Identity &identity,const uint32_t *before,
                  const uint32_t *after,const uint32_t *owner) {
    ref.valid=false;
    Frame frame; float a[9]{},b[9]{},la[3]{},lb[3]{},al[9]{},bl[9]{};
    if(!identity.generation || !ReadFrame(owner,frame) || !Normalize(before,a,la) || !Normalize(after,b,lb)) return false;
    for(unsigned i=0;i<3;++i) {
        if(Abs(la[i]-lb[i])>0.001f*(1+la[i])) return false;
        LocalVector(a+i*3,frame,al+i*3); LocalVector(b+i*3,frame,bl+i*3);
    }
    // Row vectors: preLocal * R = postLocal. Current signed scale and spin remain inputs.
    for(unsigned r=0;r<3;++r) for(unsigned c=0;c<3;++c)
        ref.rotation[r*3+c]=al[r]*bl[c]+al[3+r]*bl[3+c]+al[6+r]*bl[6+c];
    if(Abs(Determinant(ref.rotation)-1)>0.002f) return false;
    float p[3]{},q[3]{},pl[3]{},ql[3]{},rotated[3]{};
    for(unsigned i=0;i<3;++i) { p[i]=Float(before[12+i])-frame.position[i]; q[i]=Float(after[12+i])-frame.position[i]; }
    LocalVector(p,frame,pl); LocalVector(q,frame,ql); Product(pl,ref.rotation,rotated);
    for(unsigned i=0;i<3;++i) ref.translation[i]=ql[i]-rotated[i];
    ref.identity=identity; ref.valid=true; return true;
}
inline bool Apply(const Reference &ref,const Identity &identity,const uint32_t *current,
                  const uint32_t *owner,uint32_t *out) {
    Frame frame;
    if(!ref.valid || !Same(ref.identity,identity) || !Affine(current) || !ReadFrame(owner,frame)) return false;
    for(unsigned i=0;i<16;++i) out[i]=current[i];
    for(unsigned r=0;r<4;++r) {
        float v[3]{},local[3]{},mapped[3]{},world[3]{};
        for(unsigned i=0;i<3;++i) v[i]=Float(current[r*4+i])-(r==3?frame.position[i]:0);
        LocalVector(v,frame,local); Product(local,ref.rotation,mapped);
        if(r==3) for(unsigned i=0;i<3;++i) mapped[i]+=ref.translation[i];
        WorldVector(mapped,frame,world);
        for(unsigned i=0;i<3;++i) {
            const float value=world[i]+(r==3?frame.position[i]:0);
            if(!Finite(value)) return false;
            out[r*4+i]=Word(value);
        }
    }
    return true;
}
}
