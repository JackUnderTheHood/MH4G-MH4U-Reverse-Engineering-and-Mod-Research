#pragma once
#include <stdint.h>

namespace GpNative {
constexpr uint32_t OwnerGroup = 0x14;
constexpr uint32_t IsolatedIncludeMask = 0x00000001, IsolatedCategoryMask = 0xFFFFFFFF;
constexpr uint32_t ResourceManagerGlobal=0x01037C58;
// The current63c constructor stores E4C638 in the live resource manager.
// Its +0x38 slot is the derived four-argument name-acquisition override;
// the adjacent +0x3C BFB438 body is distinct and is not an admissible live slot.
constexpr uint32_t StaticResourceManagerVptr=0x00E4C638;
constexpr uint32_t ResourceAcquireByName=0x00BFB74C;
constexpr uint32_t BaseResourceAcquireByName=0x00BFB438;
constexpr uint32_t EflTypeDescriptor=0x010C6620;
constexpr uint32_t PrivateNameHash=0xCD956B6C, EflTypeHash=0x6D5AE854;
constexpr uint32_t AllocateAddress=0x00BF3124, SetupAddress=0x00AE8FBC;
constexpr uint32_t RegisterAddress=0x0062F62C, ActivateAddress=0x00C2CF0C, ReleaseAddress=0x00BC8848;
static const char PrivateEflName[]="effect\\efl\\gp_offline\\gp_five_rows_v1";

using AcquireByNameFn = void *(*)(void *, void *, const char *, uint32_t);
using AllocateFn = void *(*)();
using SetupFn = void (*)(void *, void *, uint32_t, uint32_t, const float *, void *, int32_t, const float *, uint32_t);
using RegisterFn = uint32_t (*)(void *, uint32_t, void *, uint32_t, uint32_t, uint32_t);
using ActivateFn = void (*)(void *, uint32_t);
using ReleaseFn = void (*)(void *);

// Fixed game entry points are a runtime ABI boundary; do not let IPA fold their callers away.
template <typename T>
#if defined(__GNUC__)
__attribute__((noinline, noipa))
#endif
T FunctionAt(uint32_t address) { return reinterpret_cast<T>(address); }
inline void *PointerAt(uint32_t address) { return reinterpret_cast<void *>(uintptr_t(address)); }
inline uint32_t AddressOf(const void *pointer) { return uint32_t(reinterpret_cast<uintptr_t>(pointer)); }

struct MountInput {
    uint32_t includeMask=IsolatedIncludeMask, categoryMask=IsolatedCategoryMask;
    const float *quaternion=nullptr;
    void *parent=nullptr;
    int32_t logicalIndex=0;
    const float *offset=nullptr;
    uint32_t rotationOrder=4;
};

inline void *AcquirePrivateEfl(AcquireByNameFn fn, void *manager) {
    return fn(manager, PointerAt(EflTypeDescriptor), PrivateEflName, 1);
}
inline void *AllocateOwner(AllocateFn fn) { return fn(); }
inline void SetupOwner(SetupFn fn, void *owner, void *resource, const MountInput &input) {
    fn(owner, resource, input.includeMask, input.categoryMask, input.quaternion,
       input.parent, input.logicalIndex, input.offset, input.rotationOrder);
}
inline uint32_t RegisterOwner(RegisterFn fn, void *manager, void *owner) {
    return fn(manager, OwnerGroup, owner, 0, 0, 0);
}
inline void ActivateOwner(ActivateFn fn, void *owner) { fn(owner, 1); }
inline void ReleaseResource(ReleaseFn fn, void *resource) { fn(resource); }
}
