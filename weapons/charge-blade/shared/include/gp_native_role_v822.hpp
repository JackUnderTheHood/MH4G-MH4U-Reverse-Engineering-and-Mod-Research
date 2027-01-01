#pragma once
#include "gp_sustained_basis_v820.hpp"
#include "gp_dynamic_basis_v815.hpp"

namespace GpNativeRoleV822 {
using namespace GpSustainedBasisV820;
constexpr uint32_t Version=822;
constexpr uint32_t SourceRole[5]={3,2,0,1,4};

// Builder output has w=0; only its finite linear part participates in this product.
inline bool Linear(const uint32_t *m,float *basis,float *length) {
    for(unsigned r=0;r<3;++r) {
        float n=0;
        for(unsigned c=0;c<3;++c) { const float v=Float(m[4*r+c]);if(!Finite(v))return false;basis[3*r+c]=v;n+=v*v; }
        // A captured MHXX fading axis is 0.000495, below the frame-normalization scale.
        if(!(n>1e-20f && n<1e12f)) return false;
        length[r]=sqrtf(n);
        for(unsigned c=0;c<3;++c) basis[3*r+c]/=length[r];
    }
    for(unsigned a=0;a<3;++a) for(unsigned c=0;c<3;++c) {
        float dot=0;for(unsigned k=0;k<3;++k)dot+=basis[3*a+k]*basis[3*c+k];
        if(Abs(dot-(a==c?1.0f:0.0f))>0.001f)return false;
    }
    return Abs(Abs(Determinant(basis))-1.0f)<0.001f;
}
inline bool Near(const float *a,const float *b) {
    for(unsigned i=0;i<9;++i) if(Abs(a[i]-b[i])>0.001f) return false;
    return true;
}

// No resource, phase, scale or material write: replace only the final basis combination.
__attribute__((noinline)) inline bool Compose(unsigned row,const uint32_t *builder,const uint32_t *staged,
                    const uint32_t *transform,const uint32_t *parent,const uint32_t *native,
                    const uint32_t *facing,uint32_t *out) {
    if(row>=5 || !Affine(native)) return false;
    float b[9],bl[3],scratch[9],nl[3],x[9],length[3],right[9];
    if(!Linear(builder,b,bl) || !Linear(native,scratch,nl))return false;
    // Native phase scale can cross zero (captured row0 age7); keep its current handedness.
    const float sign=Determinant(b)<0?-1.0f:1.0f;
    if(Abs(Determinant(scratch)-sign)>0.001f)return false;
    for(unsigned r=0;r<3;++r)if(Abs(bl[r]-nl[r])>0.001f*(1+nl[r]))return false;
    if(!Normalize(transform,x,length) || Determinant(x)<0 ||
       !Normalize(parent,right,length) || Determinant(right)<0 ||
       !Normalize(staged,scratch,length))return false;
    const float identity[9]={1,0,0,0,1,0,0,0,1};
    if(!Near(scratch,row==1?x:identity))return false;
    // Ported source0 also discarded the parent in X; selector -1 resolves parent+120.
    if(row==2) { if(!Near(x,identity))return false; }
    else if(row==3) { if(!Near(x,right))return false; for(unsigned i=0;i<9;++i)right[i]=x[i]; }
    else if(row==1) { if(!Near(x,right))return false; for(unsigned i=0;i<9;++i)right[i]=identity[i]; }
    else if(!facing || !Normalize(facing,right,length) || Determinant(right)<0)return false;
    uint32_t result[16];
    for(unsigned i=0;i<16;++i)result[i]=native[i];
    for(unsigned r=0;r<3;++r)for(unsigned c=0;c<3;++c) {
        const float value=(b[3*r]*right[c]+b[3*r+1]*right[3+c]+b[3*r+2]*right[6+c])*nl[r];
        if(!Finite(value))return false;
        result[4*r+c]=Word(value);
    }
    if(!Linear(result,scratch,length) || Abs(Determinant(scratch)-sign)>0.001f)return false;
    for(unsigned r=0;r<3;++r)if(Abs(length[r]-nl[r])>0.00001f*(1+nl[r]))return false;
    for(unsigned i=0;i<16;++i) out[i]=result[i];
    return true;
}

// V084 offsets are in its star reference frame. D2 maps that frame to source0;
// source0's native fixed Rx(pi) supplies the remaining parent-frame conversion.
inline void ParentOffset(unsigned row,float *out) {
    float v[3]{};
    for(unsigned r=0;r<3;++r) for(unsigned k=0;k<3;++k)
        v[r]+=Float(GpDynamicBasisV815::TargetLocalTranslation[row][k])*
              Float(GpDynamicBasisV815::TargetLocal[2][3*r+k]);
    const float sinPi=Float(0xb3bbbd2e);
    out[0]=v[0]; out[1]=-v[1]-v[2]*sinPi; out[2]=v[1]*sinPi-v[2];
}

// Retain the accepted initial separation and each row's native later displacement.
__attribute__((noinline)) inline bool Place(Reference &ref,const Identity &id,
                    const uint32_t *native,const uint32_t *owner,uint32_t *out) {
    if(id.row>=5 || id.role!=SourceRole[id.row] || !id.generation || !Affine(native)) return false;
    Frame frame;
    if(!ReadFrame(owner,frame)) return false;
    float correction[3],world[3],position[3];
    if(ref.valid) {
        if(!Same(ref.identity,id)) return false;
        for(unsigned i=0;i<3;++i) correction[i]=ref.translation[i];
    } else {
        float relative[3],local[3],target[3];
        for(unsigned i=0;i<3;++i) relative[i]=Float(native[12+i])-frame.position[i];
        LocalVector(relative,frame,local); ParentOffset(id.row,target);
        for(unsigned i=0;i<3;++i) correction[i]=target[i]-local[i];
    }
    WorldVector(correction,frame,world);
    for(unsigned i=0;i<3;++i) {
        position[i]=Float(native[12+i])+world[i];
        if(!Finite(position[i])) return false;
    }
    for(unsigned i=0;i<3;++i) {out[12+i]=Word(position[i]);ref.translation[i]=correction[i];}
    ref.identity=id;ref.valid=true;
    return true;
}
}
