#pragma once
#include <stdint.h>

namespace GpCommonMountV080 {
constexpr uint32_t Magic=0x4D435047; // "GPCM"
constexpr uint32_t Version=80;
constexpr uint32_t Capacity=5;
constexpr uint32_t LinearWords=9;
enum State:uint32_t { Empty=0, Claimed=1u<<0, Prepared=1u<<1, Failed=1u<<31 };
enum Reject:uint32_t {
    None=0, WrongAction=1, InvalidRange=2, WrongPlayer=3, WrongParent=4,
    WrongLogicalIndex=5, UnexpectedAffine=6, InvalidBasis=7,
    UnexpectedOwnerRelation=8, DuplicatePrepare=9, VerificationFailed=10,
    ContinuationDrift=11, RowFailure=12, WrongTitle=13
};

struct Trace {
    uint32_t magic=Magic,version=Version,bytes=sizeof(Trace),capacity=Capacity;
    uint32_t titleLow=0,titleHigh=0,buildTag=0x00000080;
    uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t state=Empty,reject=None,player=0,owner=0;
    uint32_t appliedMask=0,completeMask=0;
    uint32_t actorBasis[LinearWords]{};
    uint32_t ownerBasis[LinearWords]{};
    uint32_t sourceAnchor[LinearWords]{};
    uint32_t commonWorldLeft[LinearWords]{};
    uint32_t targetAnchor[LinearWords]{};
};
static_assert(sizeof(Trace)==61*sizeof(uint32_t),"common-mount trace layout");
}
