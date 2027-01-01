#pragma once
#include <stdint.h>

namespace GpArcPlacementV077 {
constexpr uint32_t Magic=0x50415047; // "GPAP"
constexpr uint32_t Version=77;
constexpr uint32_t MatrixWords=16;
constexpr uint32_t TranslationWords=3;
enum State:uint32_t {
    AnchorCaptured=1u<<0,
    Claimed=1u<<1,
    Applied=1u<<2,
    Complete=1u<<3
};
enum Reject:uint32_t {
    None=0,
    WrongIdentity=1,
    UnexpectedRoute=2,
    MissingAnchor=3,
    UnexpectedPreDistance=4,
    VerificationFailed=5,
    PostMismatch=6
};

struct Record {
    uint32_t state=0,reject=None,operationalRow=0xFFFFFFFF,modelDrawSerial=0;
    uint32_t generator=0,matrixPointer=0,generatorBasisE4=0;
    uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t anchorTranslation[TranslationWords]{};
    uint32_t beforeTranslation[TranslationWords]{};
    uint32_t afterTranslation[TranslationWords]{};
    uint32_t preDistanceSquared=0,postDistanceSquared=0;
};
struct Trace {
    uint32_t magic=Magic,version=Version,bytes=sizeof(Trace),titleLow=0,titleHigh=0;
    uint32_t buildTag=0x00000077,actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t attemptsMask=0,appliedMask=0,completeMask=0,rejectedMask=0;
    uint32_t snapshotSequence=0,anchorReady=0;
    Record record{};
};
static_assert(sizeof(Record)==21*sizeof(uint32_t),"arc-placement record layout");
static_assert(sizeof(Trace)==36*sizeof(uint32_t),"arc-placement trace layout");
}
