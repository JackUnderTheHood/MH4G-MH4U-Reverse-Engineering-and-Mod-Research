#pragma once
#include <stdint.h>

namespace NativeRetirement {
enum BackingCheck : uint32_t {
    BackingContext = 21, WrapperPointer, WrapperUnreadable, WrapperType, WrapperSize,
    WrapperChanged, PayloadPointer, PayloadNotWritable, PayloadChanged, VertexMode,
    MapStartChanged, MapLengthChanged, MapDeltaChanged, VertexVirtualRange, VertexPhysicalRange,
    VertexAddressChanged, VertexOverlap, BackingUnregistered,
};

struct WorkerTrace {
    uint32_t resets, drains, stamp, failure, observed, expected;
};

struct CacheIncident {
    uint32_t phase, stamp, caller, ownerSlot, cache, source, sourceCount;
    uint32_t entries, entryCount, entry, packet, tag, wrapper, physical, bytes;
    uint32_t innerReturn, renderer, expectedRenderer, owner, slotBefore, output, observed, expected;
};

struct CacheTraceSlot {
    uint32_t vertex[2], gx[5];
    CacheIncident hold;
    uint32_t postCopyGx[5];
    uint32_t postCloseFrames, postCloseStamp, ownerSlotStamp;
};

struct CacheReplacement {
    uint32_t stamp, cache, entries, entryCount;
    uint32_t deferred, replayStamp, replayCaller, pendingNodes;
    uint32_t pendingGx[5], completedGx[5];
};

struct CacheDisposal {
    uint32_t callStamp, objectStamp, threshold, queue, index, countBefore;
    uint32_t returnStamp, removedStamp, countAfter, replayOwnerSlot;
    uint32_t snapshotStamp, pendingNodes;
    uint32_t pendingGx[5], completedGx[5];
};

constexpr unsigned CacheObjectLimit = 32;
struct CacheObjectTrace {
    uint32_t id, cache, ownerSlot, storage, entries, entryCount, fingerprint, created;
    uint32_t initialSlots, slots, aliasSlots, copyPhase, outcome;
    uint32_t path, attempted, called, returned, dequeued, releaseSite, failure;
    uint32_t ownerAddressState, queueAddressState;
    uint32_t queue, queueIndex, queueCountBefore, queueCountAfter, useStamp, threshold;
};

struct GxListFailure {
    uint32_t check, stamp, node, ordinal, kind, list, bytes, flags, word, reg, observed, expected;
};

struct CacheReuseProgress {
    uint32_t releasedObjects, clearWindows, lastClearStamp, recopyBeforeDrain, drains, lastDrainStamp;
};

struct CacheReplayTrace {
    uint32_t stamp, caller, ownerSlot, aliasSlots, check;
};

struct CacheIdentityStep {
    uint32_t check, stamp, observed, expected, replayCount;
};

struct CacheIdentityTrace {
    uint32_t baseCount, storageBytes, duplicateOf;
    CacheIdentityStep replay, disposal;
};

struct IndexBoundsTrace {
    uint32_t check, stamp, node, ordinal, word, physical, guest, count, width;
    uint32_t minIndex, maxIndex, conservativeSlots, sampledSlots, stride, loaderBase;
};

struct GxHandoffTrace {
    uint32_t stamp, root, node, slots;
    uint32_t previousStamp, previousRoot, previousNode, previousHandle, previousTable, submitted;
    uint32_t required, published, acked, bytes, drained;
    uint32_t nodeValid, liveTable, liveCount, liveSent, liveAck, liveBytes;
    uint32_t completedOrdinal, completedList, completedBytes, pendingOrdinal, pendingList, pendingBytes;
};

struct CacheScopeTrace {
    uint32_t begins, ends, pairedCopies, excludedCopies;
    uint32_t excludedSlots, excludedStamp, excludedEntries, unprovedSlots;
    uint32_t failure, failureStamp, failureSlots, failures;
};

struct CacheTrace {
    uint32_t empty, held, pending;
    CacheTraceSlot slots[6];
    CacheReplacement replacements[6];
    CacheDisposal disposals[6];
    uint32_t liveCopies, awaitingGx, disposedCopies, reuseAfterCopy;
    uint32_t objectHistoryCount;
    CacheObjectTrace liveObjects[CacheObjectLimit], objectHistory[CacheObjectLimit];
    uint32_t hardHeld, closed, referenced, quiet[2];
    GxListFailure gxFailures[6];
    CacheReuseProgress reuseProgress[6];
    CacheReplayTrace liveReplays[CacheObjectLimit], historyReplays[CacheObjectLimit];
    CacheIdentityTrace liveIdentities[CacheObjectLimit], historyIdentities[CacheObjectLimit];
    IndexBoundsTrace indexBounds[6];
    GxHandoffTrace firstHandoffOverlap;
    CacheScopeTrace scope;
};

bool AttachForEnable();
void RollbackInstall();
bool DisposalAttached();
bool Reusable(unsigned slot);
#ifdef NATIVE123_WIDE_FRAME
bool Claim(unsigned slot, bool previouslyUsed);
void SetIdle(bool idle);
uint32_t IdleBackings();
#else
void Acquire(unsigned slot);
#endif
bool HoldBacking(unsigned slot, BackingCheck check, unsigned object = 0);
void BeginGlyphCall(unsigned slot, uint32_t renderer);
void EndGlyphCall(bool restored);
bool BeginDraw(unsigned slot, uint32_t renderer, uint32_t firstPayload, uint32_t secondPayload);
void Close(unsigned slot);
uint32_t Status(uint32_t *lastClaim);
struct GxBudgetTrace {
    uint32_t admissions, stamp, node, decodedBytes, sourceOrdinal, suffixOrdinal, suffixAddress, suffixBytes;
};
void ReadGxBudgetTrace(GxBudgetTrace &out);
struct GxBudgetOperation {
    uint32_t kind, address, bytes, flags;
};
struct GxBudgetFrame {
    uint32_t count, stamp, node, through, decodedBytes, source, suffix, result, groups;
    GxBudgetOperation ops[32];
};
struct GxBudgetFrames {
    GxBudgetFrame admitted, rejected;
};
void ReadGxBudgetFrames(GxBudgetFrames &out);
void ReadWorkerTrace(WorkerTrace &out);
void ReadCacheTrace(CacheTrace &out);
}
