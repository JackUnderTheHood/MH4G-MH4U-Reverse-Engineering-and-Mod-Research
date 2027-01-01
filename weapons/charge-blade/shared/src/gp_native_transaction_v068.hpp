#pragma once
#include <stdint.h>

namespace GpNative {
constexpr uint32_t ExpectedPrivateRows=5;
// V19Q2T routes five effect rows through four distinct transform groups
// (3,2,0,1,2).  The sealed V9 post-setup record therefore contains four
// transform records.  Keep this exact instead of accepting an arbitrary count.
constexpr uint32_t ExpectedTransformRecords=4;
constexpr uint32_t TransformRecordStride=0x130;

struct ResourceManagerRoute {
    uint32_t manager=0, vptr=0, acquireSlot=0, expectedAcquireSlot=0;
    bool managerValid=false, vtableValid=false;
};

inline bool CanAcquireByName(const ResourceManagerRoute &s) {
    return s.managerValid && s.vtableValid && s.manager && s.vptr &&
        s.acquireSlot && s.acquireSlot==s.expectedAcquireSlot;
}

inline uint32_t ResourceManagerRejectDetail(const ResourceManagerRoute &s) {
    if (!s.managerValid) return s.manager;
    if (!s.vtableValid) return s.vptr;
    return s.acquireSlot;
}
enum RuntimeStage : uint32_t {
    RuntimeIdle,
    RuntimePreflight,
    RuntimeResource,
    RuntimeOwner,
    RuntimeReady,
    RuntimeRegistered,
    RuntimeReleased,
    RuntimeActivated,
    RuntimeManaged,
    RuntimeSetup = 9
};

enum RuntimeReject : uint32_t {
    RuntimeDispatchRejected = 1u << 0,
    RuntimePreflightRejected = 1u << 1,
    RuntimeAcquireFailed = 1u << 2,
    RuntimeAllocateFailed = 1u << 3,
    RuntimeOwnerRejected = 1u << 4,
    RuntimeCommitRejected = 1u << 5,
    RuntimeRegisterFailed = 1u << 6,
    RuntimePostCommitRejected = 1u << 7,
    RuntimeActivationRejected = 1u << 8,
    RuntimeActivationPostRejected = 1u << 9,
    RuntimeResourceManagerRejected = 1u << 10
};

inline bool FiniteWord(uint32_t word) { return (word & 0x7F800000u) != 0x7F800000u; }

enum OwnerReject : uint32_t {
    OwnerType = 1u << 0,
    OwnerParent = 1u << 1,
    OwnerIndex = 1u << 2,
    OwnerResource = 1u << 3,
    OwnerInit = 1u << 4,
    OwnerRecords = 1u << 5,
    OwnerPosition = 1u << 6,
    OwnerGenerator = 1u << 7
};

struct OwnerReadiness {
    uint32_t vptr=0, parent=0, expectedParent=0;
    uint32_t logicalIndex=0, expectedLogicalIndex=0;
    uint32_t resource=0, expectedResource=0;
    uint32_t owner118=0, ownerF0=0, recordCount=0, recordArray=0;
    bool recordPositionFinite=false, generatorChain=false;
};

struct FreshOwnerReadiness {
    uint32_t vptr=0, parent=0, logicalIndex=0, resource=0;
    uint32_t generator=0, recordCount=0, recordArray=0, control=0;
};

enum FreshOwnerReject : uint32_t {
    FreshOwnerType = 1u << 0,
    FreshOwnerParent = 1u << 1,
    FreshOwnerIndex = 1u << 2,
    FreshOwnerResource = 1u << 3,
    FreshOwnerGenerator = 1u << 4,
    FreshOwnerRecords = 1u << 5,
    FreshOwnerControl = 1u << 6
};

inline uint32_t ValidateFreshOwner(const FreshOwnerReadiness &s) {
    uint32_t rejected=0;
    if (s.vptr != 0x00e6d12c) rejected |= FreshOwnerType;
    if (s.parent) rejected |= FreshOwnerParent;
    if (s.logicalIndex != 0xFFFFFFFFu) rejected |= FreshOwnerIndex;
    if (s.resource) rejected |= FreshOwnerResource;
    if (s.generator) rejected |= FreshOwnerGenerator;
    if (s.recordCount || s.recordArray) rejected |= FreshOwnerRecords;
    if (s.control) rejected |= FreshOwnerControl;
    return rejected;
}

inline uint32_t ValidateOwner(const OwnerReadiness &s) {
    uint32_t rejected=0;
    if (s.vptr != 0x00e6d12c) rejected |= OwnerType;
    if (!s.parent || s.parent != s.expectedParent) rejected |= OwnerParent;
    if (s.logicalIndex != s.expectedLogicalIndex) rejected |= OwnerIndex;
    if (!s.resource || s.resource != s.expectedResource) rejected |= OwnerResource;
    if (!(s.owner118 & 0x01000000) || (s.ownerF0 & 0x06000000)) rejected |= OwnerInit;
    if (s.recordCount != ExpectedTransformRecords || !s.recordArray) rejected |= OwnerRecords;
    if (!s.recordPositionFinite) rejected |= OwnerPosition;
    if (!s.generatorChain) rejected |= OwnerGenerator;
    return rejected;
}

struct FreshRegistration {
    uint32_t ownerVptr=0, encodedGroup=0, next=0, previous=0, stageLow=0, stageHigh=0;
    bool managerAdmitted=false, ownerReady=false;
};

inline bool CanCommit(const FreshRegistration &s) {
    return s.managerAdmitted && s.ownerReady && s.ownerVptr == 0x00e6d12c &&
        s.encodedGroup == 0x7F && !s.next && !s.previous && !s.stageLow && !s.stageHigh;
}

struct CommitPost {
    uint32_t encodedGroup=0, stageUsedBefore=0, stageUsedAfter=0, stageSlotOwner=0, owner=0;
    uint32_t stageLow=0, stageHigh=0;
    bool mainLinksConsistent=false;
};

enum CommitReject : uint32_t {
    CommitGroup = 1u << 0,
    CommitMainLinks = 1u << 1,
    CommitStageMask = 1u << 2,
    CommitStageCount = 1u << 3,
    CommitStageSlot = 1u << 4
};

inline uint32_t ValidateCommit(const CommitPost &s) {
    uint32_t rejected=0;
    if (s.encodedGroup != 0x14) rejected |= CommitGroup;
    if (!s.mainLinksConsistent) rejected |= CommitMainLinks;
    if (s.stageLow != 0x10 || s.stageHigh) rejected |= CommitStageMask;
    if (s.stageUsedBefore == 0xFFFFFFFF || s.stageUsedAfter != s.stageUsedBefore + 1) rejected |= CommitStageCount;
    if (!s.owner || s.stageSlotOwner != s.owner) rejected |= CommitStageSlot;
    return rejected;
}

inline bool CommitConsistent(const CommitPost &s) { return !ValidateCommit(s); }

inline bool CanActivate(uint32_t owner228) { return !(owner228 & 4); }
inline bool ActivationConsistent(uint32_t ownerF0, bool allRecordsEnabled) {
    return (ownerF0 & 0x00040000) && !(ownerF0 & 0x00004000) && allRecordsEnabled;
}

enum class Disposition : uint32_t {
    Stop,
    ReleaseTemporaryResource,
    FreshCleanupCandidateUnqualified,
    RegisteredHold,
    NativeManaged
};

inline Disposition FailureDisposition(bool resource, bool owner, bool committed, bool consistent, bool activated) {
    if (!resource) return Disposition::Stop;
    if (!owner) return Disposition::ReleaseTemporaryResource;
    if (!committed) return Disposition::FreshCleanupCandidateUnqualified;
    if (!consistent || !activated) return Disposition::RegisteredHold;
    return Disposition::NativeManaged;
}
}
