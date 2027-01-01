#pragma once
#include <stdint.h>

namespace GpDynamicBasisV815 {
constexpr uint32_t Magic=0x44425047;
constexpr uint32_t Version=815;
constexpr uint32_t Capacity=5;
constexpr uint32_t MatrixWords=16;
enum State:uint32_t { Claimed=1u<<0, Applied=1u<<1, Complete=1u<<2 };
enum Reject:uint32_t { None=0, WrongIdentity=1, InvalidRange=2, UnexpectedRoute=3,
    UnexpectedAffine=4, MissingAnchor=5, InvalidBasis=6, VerificationFailed=7, PostMismatch=8 };

// MH4G display-space shell calibration retained exactly from admitted V084.
constexpr uint32_t TargetLocal[Capacity][9]={
    {0x3F800000,0,0, 0,0x3F800000,0, 0,0,0x3F800000},
    {0xBF3260DE,0x3DE2D30E,0x3F356B8C, 0xBF297827,0x3E8FE818,0xBF31DF87, 0xBE8D620C,0xBF7409E0,0xBDFAEF8A},
    {0xBF3FC9C0,0xBE6177D0,0x3F1FECDE, 0xBCB91F23,0xBF6F2062,0xBEB67088, 0x3F297827,0xBE8FE817,0x3F31DF88},
    {0x3CFDB081,0xBF6A7D6A,0xBECCD181, 0xBF3FB623,0xBE929AB8,0x3F19006B, 0x3F297827,0xBE8FE81A,0x3F31DF87},
    {0x3F800000,0,0, 0,0x3F800000,0, 0,0,0x3F800000},
};
constexpr uint32_t TargetLocalTranslation[Capacity][3]={
    {0,0,0},
    {0,0,0},
    {0xC1AC7D63,0x41127886,0xC1A21183},
    {0x419669AB,0xC0FF72BD,0x41C7C1E8},
    {0,0,0},
};
constexpr uint32_t ExpectedE4[Capacity]={0x00001144,0x00000154,0x00001144,0x00001144,0x00001144};
constexpr int32_t ExpectedDeterminantSign[Capacity]={1,1,1,-1,1};
struct Record { uint32_t state=0,reject=None,operationalRow=0xFFFFFFFF,modelDrawSerial=0;
    uint32_t generator=0,matrixPointer=0,generatorBasisE4=0; uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t before[MatrixWords]{},after[MatrixWords]{}; };
struct Trace { uint32_t magic=Magic,version=Version,bytes=sizeof(Trace),capacity=Capacity;
    uint32_t titleLow=0,titleHigh=0,buildTag=0x0000032F; uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t attemptsMask=0,appliedMask=0,completeMask=0,rejectedMask=0; uint32_t snapshotSequence=0,anchorReady=0;
    Record records[Capacity]{}; };
static_assert(sizeof(Record)==42*sizeof(uint32_t),"dynamic-basis record layout");
static_assert(sizeof(Trace)==904,"dynamic-basis trace layout");
}
