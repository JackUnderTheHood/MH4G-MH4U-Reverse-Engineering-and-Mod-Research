#pragma once
#include "gp_native_role_v822.hpp"

namespace GpNativePositionV825 {
using namespace GpSustainedBasisV820;
// Port scale is 1; accepted geometry already represents MHXX's 0.25 space.
constexpr float ReferenceScale=0.25f;
inline bool ViewNudge(const float *position,const uint32_t *camera,float distance,float *out) {
    if(!camera || !Affine(camera) || !Finite(distance))return false;
    float delta[3],n=0;
    for(unsigned i=0;i<3;++i) {
        if(!Finite(position[i]))return false;
        delta[i]=position[i]-Float(camera[12+i]); n+=delta[i]*delta[i];
    }
    if(!Finite(n))return false;
    const float length=sqrtf(n);
    if(length>=Float(0x34000000))for(unsigned i=0;i<3;++i)delta[i]*=1.0f/length;
    float result[3];
    for(unsigned i=0;i<3;++i) {result[i]=position[i]+delta[i]*distance;if(!Finite(result[i]))return false;}
    for(unsigned i=0;i<3;++i)out[i]=result[i];
    return true;
}

// Only body0/1 replace the baked camera offset; all other roles retain V824.
__attribute__((noinline)) inline bool Place(Reference &ref,const Identity &id,
                    const uint32_t *native,const uint32_t *owner,const uint32_t *camera,uint32_t *out) {
    if(id.row!=2 && id.row!=3)return GpNativeRoleV822::Place(ref,id,native,owner,out);
    if(id.role!=GpNativeRoleV822::SourceRole[id.row] || !id.generation || !Affine(native))return false;
    Frame frame;
    if(!ReadFrame(owner,frame) || (ref.valid && !Same(ref.identity,id)))return false;
    float correction[3],position[3],result[3];
    const float base=(id.row==2?131.0f:-115.0f)*ReferenceScale;
    for(unsigned i=0;i<3;++i) {
        // Native mode2 bodies keep their birth position; do not rotate this correction later.
        correction[i]=ref.valid?ref.translation[i]:frame.position[i]+frame.basis[6+i]*base-Float(native[12+i]);
        position[i]=Float(native[12+i])+correction[i];
    }
    if(!ViewNudge(position,camera,(id.row==2?-10.0f:-20.0f)*ReferenceScale,result))return false;
    for(unsigned i=0;i<3;++i) {out[12+i]=Word(result[i]);ref.translation[i]=correction[i];}
    ref.identity=id;ref.valid=true;
    return true;
}
}
