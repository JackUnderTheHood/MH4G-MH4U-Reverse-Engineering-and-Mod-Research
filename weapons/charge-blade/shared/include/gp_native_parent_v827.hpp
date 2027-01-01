#pragma once
#include "gp_sustained_basis_v820.hpp"
namespace GpNativeParentV827 {
using namespace GpSustainedBasisV820;
struct Reference {
    uint32_t generation=0,owner=0,player=0;
    uint32_t quaternion[4]{},matrix[16]{};
    bool valid=false;
};
// Original 2AC624 degree conversion rounds 180 degrees to 40490FDC, not math-pi.
inline bool Inputs(const uint32_t *actor,const float *angles,float *euler,float *position) {
    float basis[9],length[3];
    if(!Affine(actor) || !Normalize(actor,basis,length) || Determinant(basis)<0)return false;
    for(unsigned i=0;i<3;++i) {
        euler[i]=angles[i]+(i==1?Float(0x40490fdcu):0.f);
        position[i]=(0.f*Float(actor[i])+100.f*Float(actor[4+i]))+100.f*Float(actor[8+i])+Float(actor[12+i]);
        if(!Finite(euler[i]) || !Finite(position[i]))return false;
    }
    return true;
}
inline bool Make(Reference &out,uint32_t generation,uint32_t owner,uint32_t player,
                 const uint32_t *quaternion,const float *position) {
    if(!generation || !owner || !player)return false;
    float q[4],n=0;
    for(unsigned i=0;i<4;++i){q[i]=Float(quaternion[i]);if(!Finite(q[i]))return false;n+=q[i]*q[i];}
    if(Abs(n-1.f)>0.001f)return false;
    Reference r;r.generation=generation;r.owner=owner;r.player=player;
    for(unsigned i=0;i<4;++i)r.quaternion[i]=quaternion[i];
    const float x=q[0],y=q[1],z=q[2],w=q[3];
    const float m[9]={1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y),
                     2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x),
                     2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)};
    for(unsigned i=0;i<9;++i)r.matrix[(i/3)*4+i%3]=Word(m[i]);
    for(unsigned i=0;i<3;++i){if(!Finite(position[i]))return false;r.matrix[12+i]=Word(position[i]);}
    r.matrix[15]=Word(1.f);r.valid=true;out=r;return true;
}
inline bool WordNear(unsigned index,uint32_t actual,uint32_t expected) {
    const float a=Float(actual),e=Float(expected);
    return Finite(a) && Finite(e) && Abs(a-e)<(index<12?0.00001f:0.001f);
}
}
