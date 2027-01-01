#pragma once
#include <stdint.h>

namespace GpWriterInputsV070 {
constexpr uint32_t Magic=0x49575047; // "GPWI"
constexpr uint32_t Version=70;
constexpr uint32_t Capacity=5;
constexpr uint32_t SnapshotWords=16;
enum State:uint32_t { PreModel=1u<<0, AtSubmit=1u<<1, Complete=1u<<2 };
enum Readable:uint32_t { PreInputs=1u<<0, SubmitInputs=1u<<1 };

struct InputSnapshot {
    uint32_t owner=0;
    uint32_t ownerScaleX=0,ownerScaleY=0,ownerScaleZ=0,ownerScalar=0;
    uint32_t generatorF0=0,generatorF4=0;
    uint32_t generatorScaleX=0,generatorScaleY=0,generatorScaleZ=0,generatorScaleW=0;
    uint32_t transformE0=0,transformE4=0,transformE8=0,transformFC=0,transform10C=0;
};

struct Record {
    uint32_t state=0,readable=0;
    uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t operationalRow=0xFFFFFFFF,modelDrawSerial=0;
    uint32_t generator=0,owner=0,transformPointer14=0;
    InputSnapshot pre{},submit{};
};

struct Trace {
    uint32_t magic=Magic,version=Version,bytes=sizeof(Trace),capacity=Capacity;
    uint32_t titleLow=0,titleHigh=0,buildTag=0x00000070;
    uint32_t actionGeneration=0,actionPackedTag=0,actionFlags=0;
    uint32_t preMask=0,submitMask=0,completeMask=0,rejectedIdentity=0;
    uint32_t snapshotSequence=0,reserved=0;
    Record records[Capacity]{};
};
static_assert(sizeof(InputSnapshot)==SnapshotWords*sizeof(uint32_t),"writer-input snapshot layout");
static_assert(sizeof(Record)==42*sizeof(uint32_t),"writer-input record layout");
static_assert(sizeof(Trace)==904,"writer-input trace layout");
}
