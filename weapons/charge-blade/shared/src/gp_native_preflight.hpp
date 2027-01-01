#pragma once
#include <stdint.h>

namespace GpNative {
enum Reject : uint32_t {
    CodeIdentity = 1u << 0,
    ManagerPointer = 1u << 1,
    ManagerType = 1u << 2,
    ManagerCounts = 1u << 3,
    StageStorage = 1u << 4,
    StageCapacity = 1u << 5,
    ContextPointer = 1u << 6,
    ShieldType = 1u << 7,
    ShieldBoneBase = 1u << 8
};

struct Snapshot {
    bool codeIdentity=false, managerValid=false, stageDataValid=false;
    bool contextValid=false, shieldValid=false, shieldBoneBaseValid=false;
    uint32_t manager=0, managerVptr=0, groupCount=0, stageCount=0;
    uint32_t stageUsed=0, stageCapacity=0, stageData=0;
    uint32_t context=0, shield=0, shieldVptr=0, shieldBoneBase=0;
};

inline uint32_t Validate(const Snapshot &s) {
    uint32_t rejected = s.codeIdentity ? 0u : uint32_t(CodeIdentity);
    if (!s.managerValid) rejected |= ManagerPointer;
    else {
        if (s.managerVptr != 0x00e6b8ac) rejected |= ManagerType;
        if (s.groupCount != 0x20 || s.stageCount != 0x40) rejected |= ManagerCounts;
        if (!s.stageDataValid || !s.stageData) rejected |= StageStorage;
        if (s.stageUsed >= s.stageCapacity) rejected |= StageCapacity;
    }
    if (!s.contextValid || !s.shieldValid) rejected |= ContextPointer;
    else {
        if (s.shieldVptr != 0x00e5ef90) rejected |= ShieldType;
        if (!s.shieldBoneBaseValid || !s.shieldBoneBase) rejected |= ShieldBoneBase;
    }
    return rejected;
}
}
