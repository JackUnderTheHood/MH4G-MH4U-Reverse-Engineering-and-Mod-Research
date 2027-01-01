#pragma once
#include <stdint.h>

namespace GpDispatch {
constexpr uint32_t UpdateEntry=0x0062F8D0, UpdateEntryWord=0xE92D4070;
constexpr uint32_t ManagerVptr=0x00E4B358, GroupCount=0x20, EffectGroup=0x14;

enum Reject : uint32_t {
    CodeIdentity=1u << 0,
    NotOpening=1u << 1,
    Reentrant=1u << 2,
    ManagerPointer=1u << 3,
    ManagerMismatch=1u << 4,
    ManagerType=1u << 5,
    ManagerCounts=1u << 6
};

struct Snapshot {
    bool codeIdentity=false, opening=false, transactionActive=false;
    uint32_t receiver=0, currentManager=0, managerVptr=0, groupCount=0;
};

inline uint32_t Validate(const Snapshot &s) {
    uint32_t rejected=s.codeIdentity ? 0u : uint32_t(CodeIdentity);
    if (!s.opening) rejected |= NotOpening;
    if (s.transactionActive) rejected |= Reentrant;
    if (!s.receiver || !s.currentManager) rejected |= ManagerPointer;
    else if (s.receiver != s.currentManager) rejected |= ManagerMismatch;
    if (s.managerVptr != ManagerVptr) rejected |= ManagerType;
    if (s.groupCount != GroupCount) rejected |= ManagerCounts;
    return rejected;
}
}
