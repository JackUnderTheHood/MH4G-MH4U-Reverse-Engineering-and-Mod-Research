#include "guest_perf_trace.hpp"
#include "retirement_adapter.hpp"
#include "damage_adapter.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include "native123/frame_backing.hpp"
#include "native_glyph_cut.hpp"
#include "detached_arena.hpp"
#include "detached_gx_range.hpp"
#include <atomic>
#include <cstring>

#pragma GCC target ("general-regs-only")

using CTRPluginFramework::Hook;
using CTRPluginFramework::Lock;
using SharedAdapter::ReplayFrame;
using namespace NativeRetirement;

#ifdef NATIVE123_WIDE_FRAME
namespace NativeRetirement { static bool ReusableLocked(unsigned slot, bool parking = false, bool claim = false); }
#endif

namespace {
constexpr u32 DriverSlot = 0x01037c38, HudSlot = 0x01037ea0;
constexpr u32 Context = 0x010ec750, Listener = 0x01038680;
constexpr u32 SlotCount = SharedAdapter::DamageSceneLimit;
constexpr unsigned Limit = 32;
constexpr u32 CacheTable = 0xe5a550;
constexpr u32 CacheReturn = 0x6162b0;
constexpr u32 CacheScanLimit = 512;
constexpr u32 CacheFollowStamps = 8;
constexpr u32 ReplacementSearchStamps = 2048;
constexpr u32 OuterReplayReturn = 0x1a5f98;
constexpr u32 DeferredThreshold = 0x01037bfc, CacheDestructor = 0x6162bc;
constexpr u32 IndexProbeLimit = 4096;

enum Point { Copy, Handoff, Reset, Drain, Admission, Publish, Ack, CopyDone, ReplayAppend,
    DeleteCall, DeleteReturn, QueueCompacted, DirectDelete, DirectOuterReturn, DirectOuterRefreshReturn,
    DirectHudReturn, CaptureBegin, CaptureEnd, MaterialBegin, MaterialEnd, GlyphGeometry, GlyphTransfer, MaterialCapture, MaterialCopy, MaterialLoadBegin, MaterialLoadEnd, MaterialDestroy, MaterialDestroyEnd, PointCount };
enum Hold { Waiting, CacheCopy, Route, Worker, List, Publication, Notification, LegacyBackingChanged,
    DriverChanged, FrameStamp, HandoffRegisters, HandoffOverlap, HandoffStream, HandoffNode, HandoffHud,
    AdmissionBeforeHandoff, AdmissionIdentity, AdmissionBeforeDrain, AdmissionRoot, AdmissionRepeat, HookChanged };
enum WorkerCheck : u32 {
    DriverRegister = 1, BackendRegister, ControlRegister, ControlStack, PublishedRoot, PublishedSize, BackendEnd,
    ResetRepeated, ResetInitialized, ResetCursor, ResetDescriptor,
    DrainMissingReset, DrainRepeated, DrainResult, DrainControl, DrainState, DrainInitialized,
    DrainDepth, DrainCursor, DrainAccounting, DrainCaller,
};
enum CachePhase : u32 {
    CopyRoute = 1, CopyReturn, CopyObject, CopyEmptyMetadata, CopyEntryTable, CopyPacket,
    CopyTag, CopyBinding, CopyWrapper, CopyNoBindingMatch, CopyVertexAlias, CopyInterrupted,
    CopySource, CopyInnerReturn, CopyParentReturn, CopyDriver, CopyRenderer, CopyOwner,
    CopySlot, CopySlotChanged, CopyEmptyOutput, CopyMap, CopyParentChanged,
};
enum ObjectOutcome : u32 { ObjectTracking, ObjectDisposed, ObjectHardHold };
enum ObjectPath : u32 { NoReleaseObserved, DeferredRelease, DirectRelease };
enum ObjectCheck : u32 {
    ObjectOK, ObjectCopyUnqualified, ObjectStorage, ObjectDuplicate, ObjectCapacity, ObjectDisarmed,
    ObjectType, ObjectRefcount, ObjectEntryIdentity, ObjectAge, ObjectQueue, ObjectReturn,
    ObjectDirectCaller, ObjectOwner, ObjectOtherGuard,
};
enum AddressState : u32 { AddressUnobserved, AddressAbsent, AddressPresent };
enum ListCheck : u32 {
    GxNodeReadable = 1, GxNodeIdentity, GxNodeRegistry, GxNodeHandle, GxNodeMode,
    GxNodeBytes, GxNodeSentCursor, GxNodeAckCursor, GxOperationCount, GxOperationTable,
    GxTransferDimensions, GxTransferSource, GxTransferDestination, GxOperationKind,
    GxListSize, GxListAlignment, GxListFlags, GxListReadable, GxListBudget, GxSavedSuffix,
    GxListStorage, GxPicaExtent, GxPicaJump, GxPicaFinalize, GxPicaMissingFinalize,
    GxVertexBase, GxVertexCount, GxVertexParameter, GxIndexRange, GxIndexOverlap,
    GxLoaderFormat, GxLoaderStride, GxLoaderOffset, GxVertexRange, GxOtherLoaderOverlap,
    GxGlyphExtent, GxNoPicaOperations,
};
enum ReplayCheck : u32 { ReplayIdentity = 32, ReplaySpan, ReplayBytes };
enum IdentityCheck : u32 {
    IdentityOriginal = 1, IdentityRebuilt, IdentityStorage, IdentityReplayPointer,
    IdentityBaseLayout, IdentityBaseDigest, IdentityReplayCount, IdentityReplayUnreadable,
    IdentityReplayDigest, IdentityReplayDirty, IdentitySelectionCount, IdentitySelectionEntry,
    IdentityType, IdentityRefcount,
};
enum IndexCheck : u32 { IndexSampled = 1, IndexBudget, IndexUnmapped, IndexUnreadable };
enum ScopeCheck : u32 { ScopeOK, ScopeCaller, ScopeNested, ScopeMarker, ScopeUnpaired, ScopeEntries,
    ScopeAliased, ScopeRestore, ScopeInitialization, ScopeGlyphActive, ScopeStorage, ScopeRelocation,
    ScopePacket, ScopeParameters, ScopeMaterial, ScopeBinding };
struct ListScan {
    GxListFailure at{};
    GxListFailure *firstFailures = nullptr;
    u32 uncertain = 0, followIndexes = 0, indexedReferences = 0, directReferences = 0;
    u32 watchedBegin = 0xffffffffu, watchedEnd = 0;
};
struct Operation {
    u32 fields[7];
    u32 digest, references;
};
struct Frame {
    u32 stamp, root, size, node, handle, table, bank, closed;
    u32 reset, drained, submitted, required, published, acked, bytes, references;
    u32 follow, afterClose, replacementFollow, disposalFollow;
    Operation ops[Limit];
    u32 snapshotMask, seededSuffixMask, suffixSeed, digestMask;
    u32 indexedReferences, directReferences;
};
struct Span { u32 begin, end; };
struct Reference { u32 stamp, node, ordinal, address, bytes; };
struct CopyObservation { u32 frames, lastFrame, ownerSlotFrame; };
struct DeferredCopy {
    CacheObjectTrace trace;
    CacheReplayTrace replay;
    CacheIdentityTrace identity;
    u32 stack;
};
struct CaptureWindow {
    u32 renderer, stamp, begin, parent, stack, touched;
};
struct CaptureReceipt {
    u32 stamp, renderer, parent, source, count, stack, touched;
};

Hook hooks[PointCount];
u32 installed[PointCount]{};
LightLock stateLock = 1;
std::atomic<u32> watching{0};
#ifdef NATIVE123_WIDE_FRAME
std::atomic<bool> copyWatch{false};
u32 idleBackings;
bool sceneIdle;
#endif
std::atomic<u32> replayWatch{0};
std::atomic<u32> disposalWatch{0};
std::atomic<bool> disposalAttached{false};
std::atomic<bool> deferredCopyWatch{false};
u32 driver, tracked, closed, blocked, qualified, referenced, quiet[2], reason, backingObject;
u32 waitingHandoff, drawStamp;
u32 mapStart, mapLength, mapDelta;
Span vertices[SlotCount][2]{};
Reference lastReference[SlotCount]{}, postCopyReference[SlotCount]{}, lastClaim{};
Frame frame{};
WorkerTrace workerTrace{};
CacheIncident pendingCopy{}, copyHolds[SlotCount]{};
u32 copySlots, copyStack, emptyCopies, heldCopies;
u32 cacheFollow, awaitingOwnerSlot, followStart[SlotCount]{};
CopyObservation copyObservations[SlotCount]{};
CacheReplacement replacements[SlotCount]{};
CacheDisposal disposals[SlotCount]{};
u32 oldEntryDigests[SlotCount]{}, pendingReplacements, replacementFollow;
u32 deleteStacks[SlotCount]{}, pendingDisposals, disposalFollow;
DeferredCopy deferredCopies[CacheObjectLimit]{};
CacheObjectTrace objectHistory[CacheObjectLimit]{};
CacheReplayTrace replayHistory[CacheObjectLimit]{};
CacheIdentityTrace identityHistory[CacheObjectLimit]{};
CacheReuseProgress reuseProgress[SlotCount]{};
GxListFailure firstListFailures[SlotCount]{};
IndexBoundsTrace firstIndexBounds[SlotCount]{};
enum IndexCompletionStage : u32 { IndexHeld = 1, IndexPublished, IndexP3d };
struct IndexCompletion { u32 stage, generation, cursor; };
static_assert(sizeof(IndexCompletion) == 3 * sizeof(u32), "indexed completion layout");
IndexCompletion indexCompletions[SlotCount]{};
u32 pendingIndexCompletions, pendingIndexedBackings, suspendedIndexedBackings;
GxHandoffTrace firstHandoffOverlap{};
u32 objectSerial, objectHistoryCount;
u32 liveCopySlots, awaitingCopyGx, seenCopySlots, disposedCopies, reuseAfterCopy;
CaptureWindow captureWindow{};
CaptureReceipt captureReceipt{};
CacheScopeTrace scopeTrace{};
u32 scopeRenderer, glyphCall, unprovedScopes, copyOutsideScope;
u32 detachedUnknownSource, detachedLeasedSlots;
u32 wakingSources, indexedWakeSerial, indexedWakeGenerations[SlotCount];
u32 PermanentSourceHolds();
void WakeSourceBackings(u32 slots);
bool currentCopyPaired;
void RecordDetachedOwnerReturn(const DeferredCopy &copy);
void CheckDetachedReplayOwner(const CacheObjectTrace &object, u32 cache, u32 caller, const u32 *stack);
static_assert(SlotCount == 6 && sizeof(ReplayFrame) == 68 && sizeof(CacheObjectTrace) == 112 &&
              sizeof(GxListFailure) == 48 && sizeof(CacheReuseProgress) == 24 && sizeof(CacheReplayTrace) == 20 &&
              sizeof(CacheIdentityTrace) == 52 && sizeof(IndexBoundsTrace) == 60 && sizeof(GxHandoffTrace) == 108 &&
              sizeof(CacheScopeTrace) == 48 && sizeof(CacheTrace) == 14648, "cache diagnostics layout");

u32 Word(u32 address) { return *reinterpret_cast<const volatile u32 *>(address); }
u8 Byte(u32 address) { return *reinterpret_cast<const volatile u8 *>(address); }

bool Readable(u32 address, u32 bytes, u32 low = 0x08000000, u32 high = 0x38000000) {
    if ((address & 3) || !bytes || bytes > high - low || address < low || address > high - bytes)
        return false;
    MemInfo info;
    PageInfo page;
    return R_SUCCEEDED(svcQueryMemory(&info, &page, address)) && info.state != MEMSTATE_FREE &&
        (info.perm & MEMPERM_READ) && info.base_addr <= address &&
        u64(address) + bytes <= u64(info.base_addr) + info.size;
}

constexpr u32 FingerprintInitial = 2166136261u;

__attribute__((noinline))
u32 DigestSeeded(u32 address, u32 bytes, u32 hash) {
    constexpr u32 prime = 16777619u;
    const u32 stop = address + (bytes & ~127u);
    if (address != stop) {
        asm volatile(
            "1: ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "cmp %[address], %[stop]\n"
            "bne 1b\n"
            : [address] "+&r" (address), [hash] "+&r" (hash)
            : [stop] "r" (stop), [prime] "r" (prime)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r12", "cc", "memory");
    }
    if (bytes & 64u) {
        asm volatile(
            "ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            : [address] "+&r" (address), [hash] "+&r" (hash)
            : [prime] "r" (prime)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r12", "cc", "memory");
    }
    for (u32 i = 0; i < (bytes & 63u); i += 4) hash = (hash ^ Word(address + i)) * prime;
    return hash;
}

__attribute__((noinline))
u32 Digest(u32 address, u32 bytes) {
    return DigestSeeded(address,bytes,FingerprintInitial);
}


bool SameEntry(u32 a, u32 b) {
    return Word(a) == Word(b) && Word(a + 4) == Word(b + 4);
}

u32 LookupNode(u32 handle) {
    if (!handle) return 0;
    u32 entry = Word(Context + 0x1c + 4 * (handle & 31));
    // shortcut: cap the pinned registry bucket walk, hold on longer chains.
    for (unsigned i = 0; i < 16 && Readable(entry, 0x44); ++i) {
        if (Word(entry) == handle) return entry;
        entry = Word(entry + 0x40);
    }
    return 0;
}

bool RegistryNode(u32 node, u32 handle) {
    return handle && (handle == Word(driver + 0x8a64) || handle == Word(driver + 0x8a68)) && LookupNode(handle) == node;
}

u32 WatchingSlots() {
#ifdef NATIVE123_WIDE_FRAME
    // A retired allocation remains watched until an atomic claim consumes its proof.
    return tracked & ~blocked;
#else
    return tracked & ~blocked & ~qualified;
#endif
}

u32 GxWatchingSlots() {
#ifdef NATIVE123_WIDE_FRAME
    return WatchingSlots() & ~(idleBackings | suspendedIndexedBackings | (closed & PermanentSourceHolds()));
#else
    return WatchingSlots();
#endif
}

void UpdateWatch() {
    const u32 pendingFrame = frame.root ? (1u << SlotCount) : 0;
#ifdef NATIVE123_WIDE_FRAME
    copyWatch.store((WatchingSlots() | copySlots) != 0, std::memory_order_release);
#endif
    watching.store(GxWatchingSlots() | (cacheFollow & closed) | awaitingOwnerSlot | replacementFollow |
                   disposalFollow | pendingFrame,
                   std::memory_order_release);
}

#ifdef NATIVE123_WIDE_FRAME
u32 backing2FirstPark, backing2ParkStamp, backing2WakeStamp;

void ResumeBackings(u32 slots) {
    const u32 resumed = (idleBackings | suspendedIndexedBackings) & slots;
    suspendedIndexedBackings &= ~resumed;
    if (!resumed) return;
    if ((resumed & 4) && driver && Word(DriverSlot) == driver) backing2WakeStamp = Word(driver+0x6b90);
    idleBackings &= ~resumed;
    // A stopped observer supplies no evidence for a new claim.
    qualified &= ~resumed;
    quiet[0] &= ~resumed;
    quiet[1] &= ~resumed;
    frame.closed &= ~resumed;
    WakeSourceBackings(resumed);
    UpdateWatch();
}

#include "gx_reuse_trace.inc"

void ParkReadyBackings();

#endif

void ArchiveObject(CacheObjectTrace trace, ObjectOutcome outcome, const CacheReplayTrace &replay = {},
                   const CacheIdentityTrace &identity = {}) {
    trace.outcome = outcome;
    const u32 index = objectHistoryCount++ % CacheObjectLimit;
    objectHistory[index] = trace;
    replayHistory[index] = replay;
    identityHistory[index] = identity;
}

void HoldSlots(u32 why, u32 slots, unsigned object = 0) {
#ifdef NATIVE123_WIDE_FRAME
    idleBackings &= ~slots;
    qualified &= ~slots;
#else
    slots &= ~qualified;
#endif
    blocked |= slots;
    pendingIndexedBackings &= ~slots;
    suspendedIndexedBackings &= ~slots;
    if (liveCopySlots & slots) {
        for (auto &copy : deferredCopies) {
            if (!(copy.trace.slots & slots)) continue;
            auto held = copy.trace;
            held.slots &= slots;
            if (!held.failure) held.failure = ObjectOtherGuard;
            ArchiveObject(held, ObjectHardHold, copy.replay, copy.identity);
            copy.trace.slots &= ~slots;
            if (!copy.trace.slots) copy = {};
        }
        liveCopySlots &= ~slots;
        deferredCopyWatch.store(liveCopySlots != 0, std::memory_order_release);
    }
    awaitingCopyGx &= ~slots;
    wakingSources &= ~slots;
    waitingHandoff &= ~blocked;
    reason = why;
    backingObject = object;
    UpdateWatch();
}

void Reject(u32 why, u32 additional = 0) {
    const u32 slots = WatchingSlots() | additional;
    frame.root = 0;
    pendingIndexCompletions = 0;
    if (slots) HoldSlots(why, slots);
    else UpdateWatch();
}

u32 MapChange(u32 start, u32 length, u32 delta) {
    if (start != mapStart) return MapStartChanged;
    if (length != mapLength) return MapLengthChanged;
    if (delta != mapDelta) return MapDeltaChanged;
    return 0;
}

u32 CurrentMapChange() {
    return MapChange(Word(0x010380e8), Word(0x010380ec), Word(0x010621b8));
}

struct Register { u32 value, known; };

u32 Overlap(u64 begin, u64 end, u32 slots) {
    u32 mask = 0;
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!(slots & (1u << i))) continue;
        for (const auto &span : vertices[i])
            if (span.begin && begin < span.end && span.begin < end) mask |= 1u << i;
    }
    return mask;
}

void CopyFailure(CacheIncident &incident, u32 phase, u32 observed, u32 expected) {
    incident.phase = phase;
    incident.observed = observed;
    incident.expected = expected;
}

void RecordScopeFailure(ScopeCheck why, u32 slots, u32 stamp) {
    scopeTrace.failure = why;
    scopeTrace.failureStamp = stamp;
    scopeTrace.failureSlots = slots;
    ++scopeTrace.failures;
}

void LoseCaptureScope(ScopeCheck why, u32 stamp) {
    const u32 slots = WatchingSlots() | glyphCall;
    unprovedScopes |= slots;
    detachedUnknownSource |= slots;
    scopeRenderer = 0;
    captureWindow = {};
    captureReceipt = {};
    copyOutsideScope = 0;
    RecordScopeFailure(why, slots, stamp);
#ifdef NATIVE123_WIDE_FRAME
    ResumeBackings(slots);
#endif
}

void ObserveCapture(Point point, const ReplayFrame &f) {
    const u32 current = Word(DriverSlot);
    const u32 renderer = f.r[point == CaptureBegin ? 0 : 4];
    if (current < 0x08000000 || current > 0x38000000 - 0x6b94 || current + 0xa0 != renderer) return;
    const u32 stamp = Word(current + 0x6b90);
    const auto *stack = reinterpret_cast<const u32 *>(&f + 1);
    const u32 sp = reinterpret_cast<u32>(stack);
    if (point == CaptureBegin) {
        const u32 parent = f.lr == 0x1a5e48 ? 0x1a5e90 : f.lr == 0xacfce0 ? 0xacfd10 : 0;
        captureReceipt = {};
        if (!stamp || !parent) { LoseCaptureScope(ScopeCaller, stamp); return; }
        if (captureWindow.renderer) { LoseCaptureScope(ScopeNested, stamp); return; }
        captureWindow = {renderer, stamp, Word(renderer + 0x38), parent, sp, glyphCall};
        ++scopeTrace.begins;
        return;
    }
    const auto window = captureWindow;
    captureWindow = {};
    captureReceipt = {};
    if (!window.renderer || window.renderer != renderer || window.parent != f.lr || window.stamp != stamp ||
        window.stack != sp + 16 || stack[3] != f.lr) {
        LoseCaptureScope(ScopeUnpaired, stamp);
        return;
    }
    const u32 first = f.r[0], end = f.r[1], entries = Word(renderer + 0x34);
    const u64 source = u64(entries) + 8ull * first;
    if (first != window.begin || end < first || source >= 0x38000000 || entries < 0x08000000) {
        LoseCaptureScope(ScopeMarker, stamp);
        return;
    }
    ++scopeTrace.ends;
    scopeRenderer = renderer;
    if (end != first)
        captureReceipt = {stamp, renderer, f.lr, u32(source), end - first, sp, window.touched | glyphCall};
}

void CopyRouteSlot(const ReplayFrame &f, const u32 *stack, CacheIncident &incident) {
    incident.caller = stack[3];
    incident.expectedRenderer = driver + 0xa0;
    const bool outer = incident.caller == 0x1a5e90;
    if (!outer && incident.caller != 0xacfd10) {
        CopyFailure(incident, CopyParentReturn, incident.caller, 0x1a5e90);
        return;
    }
    incident.renderer = outer ? stack[2] : f.r[7];
    incident.owner = stack[outer ? 1 : 2];
    const u32 offset = outer ? 0x18c : 0x1c;
    const bool ownerRange = !(incident.owner & 3) && incident.owner >= 0x08000000 &&
        incident.owner <= 0x38000000 - offset - 4;
    if (ownerRange) incident.ownerSlot = incident.owner + offset;
    const u32 currentDriver = Word(DriverSlot);
    if (currentDriver != driver) CopyFailure(incident, CopyDriver, currentDriver, driver);
    else if (incident.renderer != incident.expectedRenderer)
        CopyFailure(incident, CopyRenderer, incident.renderer, incident.expectedRenderer);
    else if (!ownerRange || !Readable(incident.owner, 4))
        CopyFailure(incident, CopyOwner, incident.owner, 0);
    else if (!Readable(incident.ownerSlot, 4))
        CopyFailure(incident, CopySlot, incident.ownerSlot, 0);
    else incident.slotBefore = Word(incident.ownerSlot);
}

ObjectCheck TrackDeferredCopy(const CacheIncident &incident, CacheObjectTrace &record, CacheIdentityTrace &identity) {
    if (incident.phase || incident.output != CopyNoBindingMatch || !incident.stamp) return ObjectCopyUnqualified;
    if (!disposalAttached.load(std::memory_order_acquire)) return ObjectDisarmed;
    const u32 storage = Word(incident.cache + 0x10), bytes = Word(incident.cache + 0x14);
    const u32 entryBytes = 8 * incident.entryCount;
    record.storage = storage;
    identity.storageBytes = bytes;
    if (!entryBytes || entryBytes > bytes || incident.entries < storage ||
        incident.entries - storage > bytes - entryBytes || !Readable(storage, bytes)) return ObjectStorage;
    record.fingerprint = Digest(incident.entries, entryBytes);
    const u32 capacity = incident.sourceCount;
    const u32 baseCount = (Word(incident.cache + 0x1a4) >> 7) & 0xfff;
    // The original constructor reserves two entry arrays and then the selector bitmap.
    if (baseCount == incident.entryCount && baseCount <= capacity && capacity <= CacheScanLimit &&
        16 * capacity + 4 * ((capacity + 31) / 32) <= bytes &&
        Word(incident.cache + 0x1c) == storage && incident.entries == storage + 8 * capacity &&
        Word(incident.cache + 0x1a8) == storage + 16 * capacity) {
        u32 i = 0;
        while (i < baseCount && SameEntry(storage + 8 * i, incident.entries + 8 * i)) ++i;
        if (i == baseCount) identity.baseCount = baseCount;
    }
    DeferredCopy *empty = nullptr;
    for (auto &copy : deferredCopies) {
        if (copy.trace.cache == incident.cache) {
            identity.duplicateOf = copy.trace.id;
            return ObjectDuplicate;
        }
        if (!copy.trace.cache && !empty) empty = &copy;
    }
    if (!empty) return ObjectCapacity;
    // The copy remains a dependency even if its observed bindings look disjoint.
    empty->trace = record;
    empty->identity = identity;
    const u32 slots = record.slots;
    for (unsigned i = 0; i < SlotCount; ++i)
        if ((slots & awaitingCopyGx) & (1u << i)) ++reuseProgress[i].recopyBeforeDrain;
    liveCopySlots |= slots;
    awaitingCopyGx &= ~slots;
    seenCopySlots |= slots;
    quiet[0] &= ~slots;
    quiet[1] &= ~slots;
    deferredCopyWatch.store(true, std::memory_order_release);
    return ObjectOK;
}

void ClearPendingCopy() {
    copySlots = 0;
    copyStack = 0;
    currentCopyPaired = false;
    pendingCopy = {};
    copyOutsideScope = 0;
}

void HoldCopy(CacheIncident incident, const CacheIncident *matches = nullptr, u32 outside = 0) {
#ifdef NATIVE123_WIDE_FRAME
    const u32 slots = (copySlots | WatchingSlots()) & ~outside;
    ResumeBackings(slots);
    qualified &= ~slots;
#else
    const u32 slots = (copySlots | WatchingSlots()) & ~qualified & ~outside;
#endif
    // An unresolved source can be replayed into a subsequent capture.
    unprovedScopes |= slots;
    u32 aliasSlots = 0;
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if ((slots & bit) && matches && matches[i].output == CopyVertexAlias) aliasSlots |= bit;
        if (!(slots & bit) || copyHolds[i].phase) continue;
        auto &saved = copyHolds[i];
        saved = matches && matches[i].output ? matches[i] : incident;
        if (!saved.phase) saved.phase = saved.output;
        const bool verifiedRoute = saved.phase == CopyNoBindingMatch || saved.phase == CopyVertexAlias;
        if ((saved.output == CopyVertexAlias || verifiedRoute) && saved.stamp && Word(DriverSlot) == driver) {
            cacheFollow |= bit;
            followStart[i] = saved.stamp;
            if (verifiedRoute) awaitingOwnerSlot |= bit;
        }
    }
    const bool paired = currentCopyPaired;
    ClearPendingCopy();
    if (outside && !slots) return;
    ++heldCopies;
    if (!slots) { Reject(CacheCopy); return; }
    CacheObjectTrace record{};
    record.id = ++objectSerial;
    if (!record.id) record.id = ++objectSerial;
    record.cache = incident.cache;
    record.ownerSlot = incident.ownerSlot;
    record.entries = incident.entries;
    record.entryCount = incident.entryCount;
    record.created = incident.stamp;
    record.initialSlots = record.slots = slots;
    record.aliasSlots = aliasSlots;
    record.copyPhase = incident.phase ? incident.phase : aliasSlots ? CopyVertexAlias : incident.output;
    CacheIdentityTrace identity{};
    record.failure = TrackDeferredCopy(incident, record, identity);
    if (!paired || record.failure != ObjectOK) detachedUnknownSource |= slots;
    if (record.failure == ObjectOK) {
        reason = CacheCopy;
        backingObject = 0;
        UpdateWatch();
    } else {
        ArchiveObject(record, ObjectHardHold, {}, identity);
        Reject(CacheCopy, slots);
    }
}

struct WrapperFields { u32 table, flags, size, payload; };

bool ReadWrapperFields(u32 wrapper, WrapperFields &fields) {
    if (!Readable(wrapper, 28)) return false;
    fields = {Word(wrapper), (Word(wrapper+16)>>8)&255, Word(wrapper+20), Word(wrapper+24)};
    return true;
}

bool WrapperExtent(const WrapperFields &fields, u32 &physical, u32 &bytes) {
    const u32 table = fields.table, flags = fields.flags, payload = fields.payload;
    bytes = fields.size;
    if ((table != 0xe5a6dc && table != 0xe5a468) || flags > 2 || !bytes) return false;
    if (payload >= 0x1f000000 && bytes <= 0x600000 && payload <= 0x1f600000 - bytes) {
        physical = payload - 0x07000000;
        return true;
    }
    if (payload < mapStart || bytes > mapLength || payload - mapStart > mapLength - bytes)
        return false;
    physical = payload + mapDelta;
    return physical >= 0x20000000 && bytes <= 0x08000000 && physical <= 0x28000000 - bytes;
}

bool WrapperExtent(u32 wrapper, u32 &physical, u32 &bytes) {
    WrapperFields fields;
    return ReadWrapperFields(wrapper,fields) && WrapperExtent(fields,physical,bytes);
}

CacheIncident ScanCacheBindings(CacheIncident incident, u32 slots, CacheIncident *matches) {
    if (incident.entryCount > CacheScanLimit || !Readable(incident.entries, 8 * incident.entryCount)) {
        incident.output = CopyEntryTable;
        return incident;
    }
    incident.output = CopyNoBindingMatch;
    CacheIncident failure = incident;
    for (u32 index = 0; index < incident.entryCount; ++index) {
        CacheIncident entry = incident;
        entry.entry = index;
        entry.packet = Word(entry.entries + 8 * index + 4);
        if (!Readable(entry.packet, 20)) entry.output = CopyPacket;
        else {
            entry.tag = (Word(entry.packet) >> 24) & 15;
            const u32 binding = Word(entry.packet + 16);
            if (entry.tag > 1) entry.output = CopyTag;
            else if (!Readable(binding, 20) || !Word(binding)) entry.output = CopyBinding;
            else {
                for (u32 offset : {0u, 16u}) {
                    CacheIncident input = entry;
                    input.wrapper = Word(binding + offset);
                    if (!input.wrapper) continue;
                    u32 bytes = 0;
                    if (!WrapperExtent(input.wrapper, input.physical, bytes)) {
                        input.output = CopyWrapper;
                        if (failure.output == CopyNoBindingMatch) failure = input;
                        continue;
                    }
                    input.bytes = bytes;
                    const u32 aliases = Overlap(input.physical, u64(input.physical) + bytes, slots);
                    input.output = CopyVertexAlias;
                    for (unsigned i = 0; i < SlotCount; ++i)
                        if ((aliases & (1u << i)) && !matches[i].output) matches[i] = input;
                }
            }
        }
        if (failure.output == CopyNoBindingMatch && entry.output != CopyNoBindingMatch) failure = entry;
    }
    return failure;
}

ScopeCheck CheckCapturedEntries(const CacheIncident &copy) {
    const u32 count = copy.entryCount;
    const u32 storage = Word(copy.cache + 0x10), bytes = Word(copy.cache + 0x14);
    if (!count || count != copy.sourceCount || count > CacheScanLimit || bytes > 0x80000 ||
        !Readable(copy.source, 8 * count) || !Readable(storage, bytes) ||
        ((Word(copy.cache + 0x1a4) >> 7) & 0xfff) != count ||
        Word(copy.cache + 0x1c) != storage || copy.entries != storage + 8 * count ||
        Word(copy.cache + 0x1a8) != storage + 16 * count) return ScopeStorage;
    const u32 headerBytes = 16 * count + 4 * ((count + 31) / 32);
    const auto inCopy = [storage, bytes, headerBytes](u32 address, u32 size) {
        return !(address & 3) && address >= storage + headerBytes && size <= bytes &&
            address - storage <= bytes - size;
    };
    const u32 relocations = Word(copy.cache + 0x1a4) & 127;
    if (headerBytes > bytes || relocations > 32) return ScopeStorage;
    u32 relocationBudget = 4 * CacheScanLimit;
    for (u32 i = 0; i < relocations; ++i) {
        const u32 row = copy.cache + 0x24 + 12 * i;
        const u32 writes = Word(row) >> 12, targets = Word(row + 4);
        if (writes > relocationBudget || (writes && !inCopy(targets, 4 * writes))) return ScopeRelocation;
        relocationBudget -= writes;
        for (u32 j = 0; j < writes; ++j)
            if (!inCopy(Word(targets + 4 * j), 4)) return ScopeRelocation;
    }
    for (u32 i = 0; i < count; ++i) {
        const u32 source = copy.source + 8 * i, saved = copy.entries + 8 * i;
        if (!SameEntry(storage + 8 * i, saved) || Word(source) != Word(saved)) return ScopeEntries;
        const u32 from = Word(source + 4), to = Word(saved + 4);
        if (!Readable(from, 20) || !inCopy(to, 20) || Word(from) != Word(to)) return ScopePacket;
        const u32 tag = (Word(from) >> 24) & 15;
        if (tag > 1) return ScopePacket;
        const u32 packetBytes = tag ? 32 : 28;
        if (!Readable(from, packetBytes) || !inCopy(to, packetBytes) || Word(to + 4)) return ScopePacket;
        const u32 sourceMaterial = Word(from + 12), copyMaterial = Word(to + 12);
        if (!Readable(sourceMaterial, 28) || !inCopy(copyMaterial, 28) ||
            Word(sourceMaterial + 24) != Word(copyMaterial + 24)) return ScopeMaterial;
        const u32 sourceParams = Word(from + 8), copyParams = Word(to + 8);
        if (!Readable(sourceParams, 20) || !inCopy(copyParams, 20)) return ScopeParameters;
        for (u32 offset = 0; offset < 20; offset += 4)
            if (Word(sourceParams + offset) != Word(copyParams + offset)) return ScopeParameters;
        for (u32 offset = 20; offset < packetBytes; offset += 4)
            if (Word(from + offset) != Word(to + offset)) return ScopePacket;
        const u32 sourceBinding = Word(from + 16), copyBinding = Word(to + 16);
        if (!Readable(sourceBinding, 28) || !inCopy(copyBinding, 28)) return ScopeBinding;
        for (u32 offset = 0; offset < 28; offset += 4)
            if (Word(sourceBinding + offset) != Word(copyBinding + offset)) return ScopeBinding;
    }
    return ScopeOK;
}

void InspectCopiedEntries(CacheIncident incident) {
#ifdef NATIVE123_WIDE_FRAME
    const u32 slots = copySlots | WatchingSlots();
#else
    const u32 slots = (copySlots | WatchingSlots()) & ~qualified;
#endif
    CacheIncident matches[SlotCount]{};
    const auto result = ScanCacheBindings(incident, slots, matches);
    u32 outside = copyOutsideScope & slots & ~unprovedScopes;
    if (outside) {
        bool alias = false;
        for (const auto &match : matches) alias |= match.output == CopyVertexAlias;
        const ScopeCheck check = alias ? ScopeAliased : (result.phase || result.output != CopyNoBindingMatch) ?
            ScopeEntries : CheckCapturedEntries(result);
        if (check != ScopeOK) {
            RecordScopeFailure(check, outside, incident.stamp);
            outside = 0;
        } else {
            ++scopeTrace.excludedCopies;
            scopeTrace.excludedSlots = outside;
            scopeTrace.excludedStamp = incident.stamp;
            scopeTrace.excludedEntries = incident.entryCount;
        }
    }
    HoldCopy(result, matches, outside);
}

void ObserveCopy(Point point, const ReplayFrame &f, const u32 *stack, u32 slots) {
    const auto &r = f.r;
    if (point == Copy) {
        if (!r[2]) return;
        const auto receipt = captureReceipt;
        captureReceipt = {};
        if (copySlots) {
            pendingCopy.phase = CopyInterrupted;
            HoldCopy(pendingCopy);
            return;
        }
        CacheIncident incident{};
        if (Word(DriverSlot) == driver && Readable(driver + 0x6b90, 4))
            incident.stamp = Word(driver + 0x6b90);
        incident.innerReturn = f.lr;
        incident.cache = r[0];
        incident.source = r[1];
        incident.sourceCount = r[2];
        if (f.lr != CacheReturn) {
            CopyFailure(incident, CopyInnerReturn, f.lr, CacheReturn);
            HoldCopy(incident);
            return;
        }
        CopyRouteSlot(f, stack, incident);
        if (r[0] != r[4] || r[1] != r[5] || r[2] != r[6] || r[2] > 0xfff) {
            if (!incident.phase) incident.phase = CopySource;
            HoldCopy(incident);
            return;
        }
        if (!incident.phase) {
            const u32 first = Word(incident.renderer + 0xf0);
            const u64 source = u64(Word(incident.renderer + 0x34)) + 8ull * first;
            if (CurrentMapChange()) incident.phase = CopyMap;
            else if (first != Word(incident.renderer + 0x38) || source != r[1] ||
                     !Readable(r[1], 8 * r[2]) || !Readable(r[0], 0x1ac) || Word(r[0]) != CacheTable)
                incident.phase = CopySource;
        }
        // Route failures remain held. Pair the same native call for output evidence.
        if (!incident.phase && receipt.stamp == incident.stamp && receipt.stamp &&
            receipt.renderer == incident.renderer && receipt.parent == incident.caller &&
            receipt.source == incident.source && receipt.count == incident.sourceCount &&
            receipt.stack == reinterpret_cast<u32>(stack)) {
            currentCopyPaired = true;
        ++scopeTrace.pairedCopies;
            const u32 touched = slots & (receipt.touched | glyphCall);
            if (touched) RecordScopeFailure(ScopeGlyphActive, touched, incident.stamp);
            copyOutsideScope = slots & ~(touched | unprovedScopes);
        } else if (scopeRenderer == incident.renderer && slots) {
            RecordScopeFailure(ScopeUnpaired, slots, incident.stamp);
        }
        pendingCopy = incident;
        copySlots = slots;
        copyStack = reinterpret_cast<u32>(stack);
        return;
    }
    if (!copySlots) return;
    CacheIncident incident = pendingCopy;
    if (reinterpret_cast<u32>(stack) != copyStack || r[4] != incident.cache ||
        r[5] != incident.source || r[6] != incident.sourceCount) {
        if (!incident.phase) incident.phase = CopyReturn;
        HoldCopy(incident);
        return;
    }
    if (!incident.phase) {
        CacheIncident returned{};
        CopyRouteSlot(f, stack, returned);
        if (returned.caller != incident.caller)
            CopyFailure(incident, CopyParentChanged, returned.caller, incident.caller);
        else if (returned.phase)
            CopyFailure(incident, returned.phase, returned.observed, returned.expected);
        else if (returned.ownerSlot != incident.ownerSlot)
            CopyFailure(incident, CopySlotChanged, returned.ownerSlot, incident.ownerSlot);
        else if (returned.slotBefore != incident.slotBefore)
            CopyFailure(incident, CopySlotChanged, returned.slotBefore, incident.slotBefore);
    }
    if (!Readable(r[4], 0x1ac) || Word(r[4]) != CacheTable) {
        incident.output = CopyObject;
        HoldCopy(incident);
        return;
    }
    const u32 meta = Word(r[4] + 0x1a4);
    incident.entryCount = (meta >> 19) & 0xfff;
    incident.entries = Word(r[4] + 0x20);
    if (CurrentMapChange() || incident.phase == CopyMap) {
        incident.output = CopyMap;
        HoldCopy(incident);
        return;
    }
    if (incident.entryCount) {
        InspectCopiedEntries(incident);
        return;
    }
    // Replay can patch stored locations even for an empty entry vector.
    const u32 relocations = meta & 127;
    if (!(meta >> 7) && relocations <= 32) {
        u32 writes = 0;
        for (u32 i = 0; i < relocations; ++i) writes |= Word(r[4] + 0x24 + 12 * i) >> 12;
        if (!writes) {
            if (incident.phase) {
                incident.output = CopyEmptyOutput;
                HoldCopy(incident);
            } else {
                ++emptyCopies;
                ClearPendingCopy();
            }
            return;
        }
    }
    incident.output = CopyEmptyMetadata;
    HoldCopy(incident);
}

bool ListFailure(ListScan &scan, ListCheck check, u32 observed, u32 expected) {
    scan.at.check = check;
    scan.at.observed = observed;
    scan.at.expected = expected;
    return false;
}

void SaveListFailure(GxListFailure *failures, u32 slots, const GxListFailure &evidence) {
    if (!failures) return;
    for (unsigned i = 0; i < SlotCount; ++i)
        if ((slots & (1u << i)) && !failures[i].check) failures[i] = evidence;
}

void ListOverlap(ListScan &scan, u32 slots, ListCheck check, u64 start, u64 end, bool hard = true) {
    if (!slots) return;
    auto evidence = scan.at;
    evidence.check = check;
    evidence.observed = u32(start);
    evidence.expected = u32(end);
    SaveListFailure(scan.firstFailures, slots, evidence);
    if (hard) scan.uncertain |= slots;
}

void RecordIndexBounds(const ListScan &scan, u32 slots, u32 watched, u32 physical, u32 count, u32 width,
                       u32 loaderBase, u32 stride) {
    if (!scan.firstFailures) return;
    for (unsigned i = 0; i < SlotCount; ++i)
        if (firstIndexBounds[i].check) slots &= ~(1u << i);
    if (!slots) return;
    IndexBoundsTrace evidence{};
    evidence.stamp = scan.at.stamp;
    evidence.node = scan.at.node;
    evidence.ordinal = scan.at.ordinal;
    evidence.word = scan.at.word;
    evidence.physical = physical;
    evidence.count = count;
    evidence.width = width;
    evidence.conservativeSlots = slots;
    evidence.loaderBase = loaderBase;
    evidence.stride = stride;
    const u32 bytes = count * width;
    const u32 physicalStart = mapStart + mapDelta;
    if (bytes > IndexProbeLimit) evidence.check = IndexBudget;
    else if (physicalStart < 0x20000000 || physicalStart >= 0x28000000 ||
             physical < physicalStart || physical >= 0x28000000 || bytes > 0x28000000 - physical ||
             bytes > mapLength || physical - physicalStart > mapLength - bytes ||
             u64(mapStart) + (physical - physicalStart) + bytes > 0x38000000ull)
        evidence.check = IndexUnmapped;
    else {
        const u32 guest = mapStart + (physical - physicalStart);
        evidence.guest = guest;
        if (!Readable(guest & ~3u, bytes + (guest & 3u))) evidence.check = IndexUnreadable;
        else {
            evidence.check = IndexSampled;
            evidence.minIndex = 0xffff;
            for (u32 i = 0; i < bytes; i += width) {
                u32 index = Byte(guest + i);
                if (width == 2) index |= u32(Byte(guest + i + 1)) << 8;
                if (index < evidence.minIndex) evidence.minIndex = index;
                if (index > evidence.maxIndex) evidence.maxIndex = index;
            }
            evidence.sampledSlots = Overlap(u64(loaderBase) + u64(evidence.minIndex) * stride,
                                            u64(loaderBase) + u64(evidence.maxIndex) * stride + 256, watched);
        }
    }
    for (unsigned i = 0; i < SlotCount; ++i)
        if (slots & (1u << i)) firstIndexBounds[i] = evidence;
}

inline u32 DrawOverlap(const ListScan &scan, u64 begin, u64 end, u32 slots) {
    if (begin >= scan.watchedEnd || end <= scan.watchedBegin) return 0;
    return Overlap(begin, end, slots);
}

#include "r32_fade_probe.inc"
// A diagnostic only. Publication samples CPU bytes, and P3D compares them again.
constexpr u32 FullWakeSlots = (1u<<0) | (1u<<1) | (1u<<5);
constexpr unsigned FullWakeQueueLimit = 16;
struct FullWakeQueue {
    u32 before, after, queue, depth, stable, members[FullWakeQueueLimit][5];
};
enum QueueRosterCause : u32 {
    RosterOK, RosterNativeLimit, RosterNativeCapacity, RosterUnreadable, RosterEmptied,
    RosterNeedsCompletion, RosterBackingClass, RosterFullLimit, RosterCauseCount
};
bool ReadDeferredQueue(u32 &queue, u32 &count);

bool FullWakeQueueIdentity(u32 object, u32 (&identity)[5]) {
    identity[0]=object;
    if (!Readable(object,8)) return false;
    identity[1]=Word(object);
    identity[2]=Word(object+4);
    if (identity[1]==CacheTable) {
        if (!Readable(object,0x24)) return false;
        identity[3]=Word(object+0x10);
        identity[4]=Word(object+0x20);
    }
    return true;
}

__attribute__((noinline))
void ReadFullWakeQueue(FullWakeQueue &out, bool headers, bool afterHandoff, u32 stamp=0) {
    out.before=Word(driver+0x6b90);
    const bool readable=ReadDeferredQueue(out.queue,out.depth) && out.depth<=FullWakeQueueLimit;
    bool stable=readable;
    if (readable) {
        for (unsigned i=0; i<out.depth; ++i) {
            const u32 object=Word(out.queue+4*i);
            if (headers) stable &= FullWakeQueueIdentity(object,out.members[i]);
            else out.members[i][0]=object;
        }
        for (unsigned i=0; i<out.depth; ++i) {
            const auto &item=out.members[i];
            if (Word(out.queue+4*i)!=item[0]) { stable=false; break; }
            if (!headers) continue;
            u32 current[5]{};
            if (!FullWakeQueueIdentity(item[0],current) || std::memcmp(item,current,sizeof(current))) {
                stable=false;
                break;
            }
        }
    }
    out.after=Word(driver+0x6b90);
    out.stable=stable && Word(DriverSlot)==driver && out.before==out.after &&
        out.before-(stamp ? stamp : frame.stamp)<=u32(afterHandoff) &&
        Word(driver+0x6bf0)==out.queue && Word(driver+0x6bf4)==out.depth;
}

constexpr unsigned FirstSourceOperands = 16, FirstSourceBytes = 8192;
struct FirstSourceOwner {
    u32 object, use, generation, reserved[6];
};
struct FirstSourceSlot {
    u32 stamp, cause, generation, waking, withdrawal, pending, quietA, quietB;
    Reference last;
};
struct FirstSourceFrame {
    u32 driver, stamp, node, handle, table, root, serial, slots;
    u32 required, transferred, operands, omitted;
    FirstSourceOwner owner;
    FullWakeQueue queue;
    u32 generations[3];
    Span spans[3][2];
    u32 saved[21], savedAcked, savedChanged;
};
struct FirstSourceOperand {
    u32 row, ordinal, list, listBytes, word, physical, guest, count, width, base, stride, slots;
    u32 offset, published, cursor, compared;
};
struct FirstSourceAudit {
    u32 seen, frames, count, bytes;
    FirstSourceSlot slots[3];
    FirstSourceFrame framesAt[3];
    FirstSourceOperand candidates[FirstSourceOperands];
};
FirstSourceAudit firstSourceAudit{}, laterHeaderAudit{};
constexpr unsigned FollowIndexBytes=4096;
u8 firstSourceIndices[FollowIndexBytes], laterHeaderIndices[FirstSourceBytes];
u8 *FirstSourceIndices(const FirstSourceAudit &audit) {
    return &audit==&laterHeaderAudit ? laterHeaderIndices : firstSourceIndices;
}
extern "C" bool Native25MenuArmed();
bool Qd25Capture(const FirstSourceFrame &row);
void Qd26Start();
u32 firstHeaderStamp, firstHeaderDriver, firstHeaderGeneration;

FirstSourceFrame *firstSourceActive;
static_assert(sizeof(FirstSourceAudit)==731*sizeof(u32), "first-source diagnostic layout");

__attribute__((noinline,noclone))
void RetainLaterHeader(u32 stamp, u32 object, u32 use, u32 generation, u32 withdrawal, const Reference &prior) {
    if (sceneIdle || !object || !generation || laterHeaderAudit.frames || !Native25MenuArmed()) return;
    if (!firstHeaderStamp || firstHeaderDriver!=driver || firstHeaderGeneration!=generation) {
        firstHeaderStamp=stamp;
        firstHeaderDriver=driver;
        firstHeaderGeneration=generation;
        return;
    }
    if (s32(stamp-firstHeaderStamp)<=0) return;
    auto &row=laterHeaderAudit.framesAt[0];
    const u32 node=Word(Context+0x9c);
    if (firstSourceActive==&row) firstSourceActive=nullptr;
    // Start with a fresh operand table even when this object's use word has not changed.
    std::memset(&laterHeaderAudit,0,sizeof(FirstSourceAudit));
    laterHeaderAudit.seen=1u<<5;
    laterHeaderAudit.frames=1;
    row.driver=driver;
    row.stamp=stamp;
    row.node=node;
    row.owner={object,use,generation,{}};
    row.slots=1u<<5;
    laterHeaderAudit.slots[2]={stamp,64,generation,wakingSources,withdrawal,
        pendingIndexedBackings,quiet[0],quiet[1],prior};
    ReadFullWakeQueue(row.queue,true,false,stamp);
    if (!Qd25Capture(row)) {
        laterHeaderAudit.seen=laterHeaderAudit.frames=0;
        return;
    }
    if (!Readable(node,0x44)) return;
    row.handle=Word(node);
    row.table=Word(node+0x18);
    if (frame.root && !frame.required && !frame.submitted && frame.stamp==stamp &&
        frame.node==node && frame.handle==row.handle) {
        row.root=frame.root;
        firstSourceActive=&row;
    }
}

__attribute__((noinline,noclone))
void JoinFirstSourceHandoff() {
    firstSourceActive=nullptr;
    if (!laterHeaderAudit.frames || sceneIdle) return;
    const auto &target=laterHeaderAudit.framesAt[0];
    if (target.driver!=driver || target.owner.generation!=detachedGenerations[5] ||
        s32(frame.stamp-target.stamp)<0) return;
    if (frame.stamp==target.stamp) {
        if (target.node!=frame.node || target.handle!=frame.handle ||
            target.table!=Word(frame.node+0x18)) return;
        firstSourceActive=&laterHeaderAudit.framesAt[0];
    } else {
        // Working bytes are overwritten on every new native handoff.
        std::memset(&firstSourceAudit,0,sizeof(FirstSourceAudit));
        auto &row=firstSourceAudit.framesAt[0];
        row.driver=driver;
        row.stamp=frame.stamp;
        row.node=frame.node;
        row.handle=frame.handle;
        row.table=Word(frame.node+0x18);
        row.owner=target.owner;
        firstSourceActive=&row;
    }
    firstSourceActive->root=frame.root;
}

bool CurrentFirstSource(const FirstSourceFrame &row) {
    return !sceneIdle && row.owner.generation==detachedGenerations[5] &&
        row.driver==driver && Word(DriverSlot)==driver && row.stamp==frame.stamp &&
        row.node==frame.node && row.handle==frame.handle && row.table==frame.table &&
        Word(frame.node)==row.handle && Word(frame.node+0x18)==row.table;
}

__attribute__((noinline))
void NoteFirstSourceIndex(const ListScan &scan, u32 slots, u32 physical, u32 count, u32 width,
                          u32 base, u32 stride) {
    auto *row=firstSourceActive;
    auto &audit=row==&laterHeaderAudit.framesAt[0] ? laterHeaderAudit : firstSourceAudit;
    if (!row || !CurrentFirstSource(*row) || !row->root || row->root!=frame.root ||
        scan.firstFailures!=firstListFailures || scan.at.stamp!=row->stamp || scan.at.node!=row->node ||
        scan.at.ordinal>=frame.submitted || !scan.at.word ||
        scan.at.word>=scan.at.bytes/4) return;
    if (row==&laterHeaderAudit.framesAt[0] && !(scan.at.flags&2)) {
        // Only original commands in a checked candidate saved suffix can pair with a replay.
        bool suffix=false;
        const u32 command=scan.at.list+4*(scan.at.word-1);
        for (unsigned n=scan.at.ordinal+1;n<frame.submitted;++n) {
            const auto &op=frame.ops[n].fields;
            if ((op[0]&255)==1 && op[3]==2 && scan.at.list<op[1] && op[2]<scan.at.bytes &&
                op[1]-scan.at.list==scan.at.bytes-op[2] && command>=op[1]) suffix=true;
        }
        if (!suffix) return;
    }
    const u32 index=u32(row-audit.framesAt);
    for (unsigned i=0; i<audit.count; ++i) {
        auto &op=audit.candidates[i];
        if (op.row==index && op.ordinal==scan.at.ordinal && op.list==scan.at.list &&
            op.word==scan.at.word && op.physical==physical && op.count==count && op.width==width &&
            op.base==base && op.stride==stride) {
            op.slots |= slots;
            return;
        }
    }
    if (audit.count==FirstSourceOperands) { ++row->omitted; return; }
    const u32 size=count*width, first=mapStart+mapDelta;
    u32 guest=0;
    if (first>=0x20000000 && physical>=first && physical<0x28000000 && size<=0x28000000-physical &&
        size<=mapLength && physical-first<=mapLength-size &&
        u64(mapStart)+(physical-first)+size<=0x38000000ull)
        guest=mapStart+(physical-first);
    audit.candidates[audit.count++]={index,scan.at.ordinal,scan.at.list,scan.at.bytes,scan.at.word,
                                     physical,guest,count,width,base,stride,slots|((scan.at.flags&2) ? 0x80000000u : 0),0,0,0,0};
    ++row->operands;
}

__attribute__((noinline))
void AdmitFirstSource(u32 serial) {
    auto *row=firstSourceActive;
    if (!row || !CurrentFirstSource(*row) || row->root!=frame.root || row->serial) return;
    row->serial=serial;
    row->required=frame.required;
    for (unsigned i=0; i<3; ++i) {
        const unsigned slot=i==2 ? 5 : i;
        row->generations[i]=detachedGenerations[slot];
        std::memcpy(row->spans[i],vertices[slot],sizeof(row->spans[i]));
    }
    for (unsigned i=0; i<21; ++i) row->saved[i]=Word(driver+0x7b48+4*i);
}

__attribute__((noinline))
void FirstSourceBoundary(unsigned ordinal, bool ack, u32 serial) {
    auto *row=firstSourceActive;
    if (!row || !CurrentFirstSource(*row) || !serial || serial!=row->serial ||
        ordinal>=frame.submitted || CurrentMapChange()) return;
    auto &audit=row==&laterHeaderAudit.framesAt[0] ? laterHeaderAudit : firstSourceAudit;
    const unsigned indexCapacity=&audit==&laterHeaderAudit ? FirstSourceBytes : FollowIndexBytes;
    const auto &operation=frame.ops[ordinal];
    if (ack && (operation.fields[3]&2)) {
        row->savedAcked |= 1u<<ordinal;
        for (unsigned i=0; i<21; ++i)
            if (row->saved[i]!=Word(driver+0x7b48+4*i)) row->savedChanged |= 1u<<ordinal;
    }
    for (unsigned i=0; i<audit.count; ++i) {
        auto &op=audit.candidates[i];
        if (op.row!=unsigned(row-audit.framesAt) || op.ordinal!=ordinal ||
            op.list!=operation.fields[1] || op.listBytes!=operation.fields[2]) continue;
        const u32 size=op.count*op.width;
        const bool readable=op.guest && size<=indexCapacity &&
            Readable(op.guest&~3u,size+(op.guest&3u));
        if (!ack) {
            if (op.published) continue;
            op.published=size>indexCapacity ? 3 : 2;
            if (!readable) continue;
            // Reuse actual bytes only after comparing within this exact GX frame.
            for (unsigned j=0; j<i && !op.offset; ++j) {
                const auto &prior=audit.candidates[j];
                if (prior.row!=op.row || prior.guest!=op.guest || prior.count*prior.width!=size ||
                    !prior.offset) continue;
                bool equal=true;
                for (unsigned k=0; equal && k<size; ++k)
                    equal=Byte(op.guest+k)==FirstSourceIndices(audit)[prior.offset-1+k];
                if (equal) op.offset=prior.offset;
            }
            if (!op.offset) {
                if (size>indexCapacity-audit.bytes) { op.published=3; continue; }
                op.offset=audit.bytes+1;
                for (unsigned k=0; k<size; ++k) FirstSourceIndices(audit)[audit.bytes+k]=Byte(op.guest+k);
                audit.bytes+=size;
            }
            op.published=1;
        } else {
            op.cursor=ordinal+1;
            op.compared=3;
            if (!readable || !op.offset || op.published!=1) continue;
            op.compared=1;
            for (unsigned k=0; k<size; ++k) {
                if (Byte(op.guest+k)==FirstSourceIndices(audit)[op.offset-1+k]) continue;
                op.compared=2;
                break;
            }
        }
    }
}

constexpr unsigned Qd25LastBytes=4096;
extern std::atomic<u32> admissionSerial;
struct Qd25LastFrame {
    Reference receipt;
    u32 driver, generation, serial, handle, table, required, published, acked;
    u32 captured, count, omitted, bytes, saved[21];
    FirstSourceOperand operands[FirstSourceOperands];
    u8 indices[Qd25LastBytes];
};
Qd25LastFrame qd25Last{};
static_assert(sizeof(Qd25LastFrame)==1318*sizeof(u32), "qd25 final GX layout");

__attribute__((noinline,noclone))
void Qd25KeepLast(unsigned ordinal, u32 serial) {
    if (sceneIdle || !laterHeaderAudit.frames || !serial || ordinal>=frame.submitted) return;
    const auto &target=laterHeaderAudit.framesAt[0];
    const auto &operation=frame.ops[ordinal];
    const auto &last=lastReference[5];
    if (!(frame.required & frame.published & frame.acked & (1u<<ordinal)) ||
        serial!=admissionSerial.load(std::memory_order_relaxed)) return;
    if (target.driver!=driver || target.owner.generation!=detachedGenerations[5] ||
        s32(frame.stamp-target.stamp)<0 || !(operation.references&32) || (blocked&32) ||
        last.stamp!=frame.stamp || last.node!=frame.node || last.ordinal!=ordinal ||
        last.address!=operation.fields[1] || last.bytes!=operation.fields[2]) return;
    auto &out=qd25Last;
    std::memset(&out,0,offsetof(Qd25LastFrame, indices));
    out.receipt=last;
    out.driver=driver;
    out.generation=target.owner.generation;
    out.serial=serial;
    out.handle=frame.handle;
    out.table=frame.table;
    out.required=frame.required;
    out.published=frame.published;
    out.acked=frame.acked;
    auto *row=firstSourceActive;
    if (!row || row->serial!=serial || !CurrentFirstSource(*row) || CurrentMapChange()) return;
    out.captured=1;
    out.omitted=row->omitted;
    std::memcpy(out.saved,row->saved,sizeof(out.saved));
    const auto &audit=row==&target ? laterHeaderAudit : firstSourceAudit;
    for (unsigned i=0;i<audit.count;++i) {
        const auto &source=audit.candidates[i];
        if (source.ordinal!=ordinal || source.list!=last.address || source.listBytes!=last.bytes) continue;
        auto &op=out.operands[out.count++];
        op=source;
        op.offset=0;
        if (!source.offset) continue;
        const u32 size=source.count*source.width;
        for (unsigned j=0;j+1<out.count && !op.offset;++j) {
            const auto &prior=out.operands[j];
            if (prior.offset && prior.guest==op.guest && prior.count*prior.width==size &&
                !std::memcmp(out.indices+prior.offset-1,FirstSourceIndices(audit)+source.offset-1,size))
                op.offset=prior.offset;
        }
        if (op.offset) continue;
        if (size>Qd25LastBytes-out.bytes) {
            op.published=3;
            op.compared=3;
            ++out.omitted;
            continue;
        }
        op.offset=out.bytes+1;
        std::memcpy(out.indices+out.bytes,FirstSourceIndices(audit)+source.offset-1,size);
        out.bytes+=size;
    }
}

// Keep the incoming loader registers across every operation on this node, including the saved suffix.
__attribute__((noinline, optimize("O2")))
bool ReadDraw(Register *regs, bool indexed, u32 slots, u32 follow, u32 &references, ListScan &scan) {
    const auto &address = regs[0x00], &count = regs[0x28], &parameter = regs[indexed ? 0x27 : 0x2a];
    const u32 needed = indexed ? 0x8fffffffu : 0xffffffffu;
    if ((address.known & 0x1ffffffe) != 0x1ffffffe)
        return ListFailure(scan, GxVertexBase, address.known, 0x1ffffffe);
    if (count.known != 0xffffffffu)
        return ListFailure(scan, GxVertexCount, count.known, 0xffffffffu);
    if (!count.value || count.value > 0x100000)
        return ListFailure(scan, GxVertexCount, count.value, 0x100000);
    if ((parameter.known & needed) != needed)
        return ListFailure(scan, GxVertexParameter, parameter.known, needed);
    const u64 base = u64((address.value >> 1) & 0x0fffffff) * 16;
    const u32 width = parameter.value >> 31 ? 2 : 1;
    const u32 first = indexed ? 0 : parameter.value;
    const u32 extent = indexed ? (1u << (8 * width)) - 1 : count.value - 1;
    const u64 indexBegin = base + (parameter.value & 0x0fffffff);
    if (indexed) {
        const u64 end = indexBegin + count.value * width;
        if (end > 0x100000000ull) return ListFailure(scan, GxIndexRange, u32(indexBegin), u32(end >> 32));
        if (const u32 overlap = DrawOverlap(scan, indexBegin, end, slots))
            ListOverlap(scan, overlap, GxIndexOverlap, indexBegin, end);
    }
    // Prove disabled secondary loaders from this draw's register values.
    // Any unknown or enabled loader keeps the original ordered checks.
    u32 known = 0xffffffffu, values = 0;
    #pragma GCC unroll 11
    for (unsigned i = 1; i < 12; ++i) {
        const auto &format = regs[5 + 3 * i];
        known &= format.known;
        values |= format.value;
    }
    const unsigned loaderCount = ((~known | values) & 0xf0000000u) == 0 ? 1 : 12;
    for (unsigned i = 0; i < loaderCount; ++i) {
        const auto &offset = regs[3 + 3 * i], &format = regs[5 + 3 * i];
        if ((format.known & 0xf0000000u) != 0xf0000000u)
            return ListFailure(scan, GxLoaderFormat, format.known, 0xf0000000);
        if (format.value >> 28 > 12) return ListFailure(scan, GxLoaderFormat, format.value >> 28, 12);
        if (!(format.value >> 28)) continue;
        if ((format.known & 0x00ff0000u) != 0x00ff0000u)
            return ListFailure(scan, GxLoaderStride, format.known, 0x00ff0000);
        if ((offset.known & 0x0fffffffu) != 0x0fffffffu)
            return ListFailure(scan, GxLoaderOffset, offset.known, 0x0fffffff);
        const u32 step = (format.value >> 16) & 255;
        const u64 start = base + (offset.value & 0x0fffffff) + u64(first) * step;
        // The validated count and eight-bit stride keep extent * step within u32.
        const u64 end = start + extent * step;
        if (end + 256 > 0x100000000ull)
            return ListFailure(scan, GxVertexRange, u32(start), u32((end + 256) >> 32));
        const bool glyph = !indexed && !i && step == 80;
        if (glyph && fadeScanning) FindFadeRange(start, end + step, scan.at.ordinal);
        if (firstSourceActive && indexed) {
            const u32 candidates=Overlap(start,end+256,1u<<5);
            if (candidates)
                NoteFirstSourceIndex(scan,candidates,u32(indexBegin),count.value,width,u32(start),step);
        }
        const u32 possible = DrawOverlap(scan, start, end + 256, slots | (glyph ? follow : 0));
        if (!possible) continue;
        // The emitted glyph packet uses one 80-byte loader, wholly within its backing.
        if (!glyph) {
            // A CPU sample cannot establish the index bytes that the GPU used.
            if (indexed) RecordIndexBounds(scan, possible & slots, slots, u32(indexBegin), count.value, width,
                                           u32(start), step);
            const u32 conservative = indexed ? possible & scan.followIndexes : 0;
            if (conservative) {
                // Use the entire index domain. Every candidate becomes a native reference until contradicted by later frames.
                ListOverlap(scan, conservative, GxOtherLoaderOverlap, start, end + 256, false);
                scan.indexedReferences |= conservative;
                references |= conservative;
            }
            ListOverlap(scan, possible & slots & ~conservative, GxOtherLoaderOverlap, start, end + 256);
            continue;
        }
        u32 found = 0;
        for (unsigned j = 0; j < SlotCount; ++j) {
            if (!(possible & (1u << j))) continue;
            bool inRange = false;
            for (const auto &span : vertices[j])
                inRange |= span.begin <= start && end + step <= span.end;
            if (inRange) found |= 1u << j;
        }
        if (!(found & slots)) ListOverlap(scan, possible & slots, GxGlyphExtent, start, end + step);
        scan.directReferences |= found;
        references |= found;
    }
    return true;
}

// One saved suffix per admission. Both participants live within the same
// retirement lock. Keep this scratch off the native worker stack.
constexpr u32 ListDecodeBudget = 0x80000;
u32 textureFrameBytes;
constexpr u32 NativeListBytes = 0x48000;
constexpr u32 SavedSourceBytes = NativeListBytes;
// Each command group occupies at least eight bytes, including its header.
constexpr unsigned SavedGroupLimit = SavedSourceBytes / 8;
static_assert(SavedSourceBytes <= ListDecodeBudget && SavedGroupLimit <= 65536 && SavedGroupLimit % 32 == 0);
alignas(8) u32 savedSource[ListDecodeBudget / sizeof(u32)];
// Store eight-byte group indices so the larger dense map uses the same scratch budget.
constexpr unsigned SparseSavedGroups = 768;
u16 savedGroups[SparseSavedGroups];
u32 savedGroupBits[SavedGroupLimit / 32];

inline void MarkSavedGroup(u32 offset) {
    const u32 group = offset / 2;
    savedGroupBits[group / 32] |= 1u << (group % 32);
}

inline bool SavedFullLoaderWrite(u32 header) {
    return (header & 0xffffu) - 0x200u <= 0x2au && (header & 0x0fff0000u) == 0x000f0000u;
}

struct SavedGroupCursor {
    unsigned index = 0, nextBlock = 0;
    u32 bits = 0;

    u32 contiguousStart = UINT32_MAX;

    u32 DenseWord() {
        while (!bits) bits = savedGroupBits[nextBlock++];
        return (32*(nextBlock-1) + __builtin_ctz(bits))*2;
    }

    u32 Word(unsigned count) {
        if (count <= SparseSavedGroups) return 2u * savedGroups[index];
        return contiguousStart != UINT32_MAX ? contiguousStart + 2 * index : DenseWord();
    }

    void Advance() {
        ++index;
        bits &= bits-1;
    }
};
NativeRetirement::GxBudgetTrace gxBudget{};
NativeRetirement::GxBudgetFrames gxBudgetFrames{};
enum class SuffixResult : u32 { None, NotReached, SplitGroup, GroupCapacity, BytesChanged, Replayed };
struct SavedSuffix {
    u32 words = 0;
    unsigned count = 0;
    u32 contiguousStart = UINT32_MAX;
    bool boundary = false, cleanLongParent = false;
    SuffixResult result = SuffixResult::None;
};

void SaveBudgetFrame(NativeRetirement::GxBudgetFrame &out, const Frame &batch, u32 through, u32 decodedBytes,
                     unsigned parent, unsigned suffix, const SavedSuffix &saved) {
    if (out.count) return;
    static_assert(Limit == sizeof(out.ops) / sizeof(out.ops[0]), "GX operation inventory");
    out.count = batch.submitted;
    out.stamp = batch.stamp;
    out.node = batch.node;
    out.through = through;
    out.decodedBytes = decodedBytes;
    out.source = parent;
    out.suffix = suffix;
    out.result = static_cast<u32>(saved.result);
    out.groups = saved.count;
    for (unsigned i = 0; i < batch.submitted; ++i) {
        const auto &op = batch.ops[i].fields;
        const u32 kind = op[0] & 255;
        out.ops[i] = {kind, op[1], kind == 1 ? op[2] : 0, op[3]};
    }
}

#ifndef GX_WITHDRAWN_SOURCES
u32 CopyGxFingerprint(u32 *copy, u32 address, u32 bytes, u32 hash = FingerprintInitial) {
    constexpr u32 prime = 16777619u;
    const u32 stop = address + (bytes & ~63u);
    if (address != stop) {
        asm volatile(
            "1: ldmia %[address]!, {r4-r10, r12}\n"
            "stmia %[copy]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r10, r12}\n"
            "stmia %[copy]!, {r4-r10, r12}\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r8\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r9\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r10\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r12\n"
            "mul %[hash], %[prime], %[hash]\n"
            "cmp %[address], %[stop]\n"
            "bne 1b\n"
            : [address] "+&r" (address), [hash] "+&r" (hash), [copy] "+&r" (copy)
            : [stop] "r" (stop), [prime] "r" (prime)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r12", "cc", "memory");
    }
    for (u32 i = 0; i < (bytes & 63u); i += sizeof(u32)) {
        const u32 word = Word(address + i);
        *copy++ = word;
        hash = (hash ^ word) * prime;
    }
    return hash;
}

#endif

// Each list still has an exact frozen image for its immediate publication check.
// Read the same bounded words in order and keep the original scalar tail.
void CopyGxWords(u32 *copy, u32 address, u32 bytes) {
    constexpr u32 block = 128;
    const u32 stop = address + (bytes & ~(block - 1));
    if (address != stop) {
#define GX_COPY_EIGHT "ldmia %[address]!, {r4-r10, r12}\n" \
                      "stmia %[copy]!, {r4-r10, r12}\n"
        asm volatile(
            "1: " GX_COPY_EIGHT GX_COPY_EIGHT GX_COPY_EIGHT GX_COPY_EIGHT
            "cmp %[address], %[stop]\n"
            "bne 1b\n"
            : [address] "+&r" (address), [copy] "+&r" (copy)
            : [stop] "r" (stop)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r12", "cc", "memory");
#undef GX_COPY_EIGHT
    }
    for (u32 i = 0; i < (bytes & (block - 1)); i += sizeof(u32))
        *copy++ = Word(address + i);
}

#include "gx_snapshot_compare.inc"

#ifndef GX_WITHDRAWN_SOURCES
u32 SnapshotSavedSource(u32 address, u32 bytes) {
    PreservePublicationDigests();
    return CopyGxFingerprint(savedSource,address,bytes);
}

__attribute__((noinline))
bool MatchSavedSuffix(const u32 *copy, u32 address, u32 bytes, u32 &digest) {
    u32 hash = 2166136261u;
    constexpr u32 prime = 16777619u;
    const u32 stop = address + (bytes & ~63u);
    // Verify all four words before adding them to the per-list fingerprint.
    // Group four blocks under one loop test. Short lists go directly to the tail.
    if (address != stop) {
        asm volatile(
            "1: ldmia %[address]!, {r4-r7}\n"
            "ldmia %[copy]!, {r8-r10, r12}\n"
            "cmp r4, r8\n"
            "cmpeq r5, r9\n"
            "cmpeq r6, r10\n"
            "cmpeq r7, r12\n"
            "bne 2f\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r7}\n"
            "ldmia %[copy]!, {r8-r10, r12}\n"
            "cmp r4, r8\n"
            "cmpeq r5, r9\n"
            "cmpeq r6, r10\n"
            "cmpeq r7, r12\n"
            "bne 2f\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r7}\n"
            "ldmia %[copy]!, {r8-r10, r12}\n"
            "cmp r4, r8\n"
            "cmpeq r5, r9\n"
            "cmpeq r6, r10\n"
            "cmpeq r7, r12\n"
            "bne 2f\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "ldmia %[address]!, {r4-r7}\n"
            "ldmia %[copy]!, {r8-r10, r12}\n"
            "cmp r4, r8\n"
            "cmpeq r5, r9\n"
            "cmpeq r6, r10\n"
            "cmpeq r7, r12\n"
            "bne 2f\n"
            "eor %[hash], %[hash], r4\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r5\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r6\n"
            "mul %[hash], %[prime], %[hash]\n"
            "eor %[hash], %[hash], r7\n"
            "mul %[hash], %[prime], %[hash]\n"
            "cmp %[address], %[stop]\n"
            "bne 1b\n"
            "b 3f\n"
            "2: mov %[address], #0\n"
            "3:"
            : [address] "+&r" (address), [copy] "+&r" (copy), [hash] "+&r" (hash)
            : [stop] "r" (stop), [prime] "r" (prime)
            : "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r12", "cc", "memory");
    }
    if (!address) return false;
    for (u32 i = 0; i < (bytes & 63u); i += sizeof(u32)) {
        const u32 word = Word(address + i);
        if (word != *copy++) return false;
        hash = (hash ^ word) * prime;
    }
    digest = hash;
    return true;
}
#endif

__attribute__((always_inline))
inline bool ReadLoaderGroup(const volatile u32 *commands, u32 header, u32 word, Register *regs,
                            u32 slots, u32 follow, u32 &references, ListScan &scan) {
    const u32 first = header & 0xffff;
    const u32 extra = (header >> 20) & 255;
    const bool sequential = header >> 31;
    static constexpr u32 byteMasks[] = {
        0x00000000u, 0x000000ffu, 0x0000ff00u, 0x0000ffffu,
        0x00ff0000u, 0x00ff00ffu, 0x00ffff00u, 0x00ffffffu,
        0xff000000u, 0xff0000ffu, 0xff00ff00u, 0xff00ffffu,
        0xffff0000u, 0xffff00ffu, 0xffffff00u, 0xffffffffu,
    };
    const u32 mask = byteMasks[(header >> 16) & 15];
    if (first >= 0x200 && first <= 0x22a && (!extra || !sequential)) {
        // Identical masks on repeated writes to one shadow register leave only the last value.
        // Draw and jump registers still run once per parameter below.
        auto &reg = regs[first - 0x200];
        const u32 value = commands[extra ? extra + 1 : 0];
        if (mask == 0xffffffffu) {
            reg.value = value;
            reg.known = mask;
        } else {
            reg.value = (reg.value & ~mask) | (value & mask);
            reg.known |= mask;
        }
        return true;
    }
    for (u32 i = 0; i <= extra; ++i) {
        const u32 r = first + (sequential ? i : 0);
        if (r >= 0x200 && r <= 0x22a) {
            auto &reg = regs[r - 0x200];
            const u32 value = commands[i ? i + 1 : 0];
            reg.value = (reg.value & ~mask) | (value & mask);
            reg.known |= mask;
        } else if (r == 0x22e || r == 0x22f || r == 0x23c || r == 0x23d) {
            scan.at.word = word + 1;
            scan.at.reg = r;
            if (r >= 0x23c) return ListFailure(scan, GxPicaJump, header, 0);
            if (!ReadDraw(regs, r == 0x22f, slots, follow, references, scan)) return false;
        }
    }
    return true;
}

#include "native_draw_groups.inc"
#include "native_saved_tail.inc"
#include "gx_decode_blocks.inc"

template<bool RecordSuffix = false, bool CacheBlocks = false>
__attribute__((noinline, optimize("O3")))
bool ReadList(u32 address, u32 bytes, Register *regs, u32 slots, u32 follow, u32 &references, ListScan &scan,
              SavedSuffix *saved = nullptr, GxDecodeWalk *walk = nullptr) {
    const u32 end = address + bytes;
    const u32 suffix = RecordSuffix ? end - saved->words * 4 : 0;
    u32 header = 0;
    for (u32 cursor = address; cursor != end;) {
        if (RecordSuffix && cursor == suffix) {
            saved->boundary = true;
            if (saved->words >= LongSavedWords) std::memcpy(parentSuffixEntry,regs,sizeof(parentSuffixEntry));
        }
        u32 stop = RecordSuffix && cursor < suffix ? suffix : end;
        if (CacheBlocks && walk->Advance(address,cursor,end,regs,references,scan,stop)) {
            cursor = stop;
            continue;
        }
        for (u32 next; cursor < stop; cursor = next) {
            // An aligned single-write group fits before either aligned boundary.
            u32 first;
            do {
                header = Word(cursor + 4);
                // Walk ordinary scalar writes without calculating a variable group extent.
                // These bits exclude the finalizer and all tracked draw and loader registers.
                while (!(header & 0x7ff00000u) && (header & 0xfdc0u)) {
                    cursor += 8;
                    if (cursor == stop) break;
                    header = Word(cursor + 4);
                }
                if (cursor == stop) break;
                if (!(header & 0x7ff00000u)) {
                    first = header & 0xffff;
                    if (first == 0x10 || first - 0x200u <= 0x3du) break;
                    cursor += 8;
                } else {
                    first = header & 0xffff;
                    if (header & 0x70000000u) break;
                    const u32 extra = (header >> 20) & 255u;
                    // Refine the coarse bound using the group's actual final register.
                    if (first <= 0x23du && first - 0x11u >= 0xf0u) {
                        const u32 last = first + (header >> 31 ? extra : 0);
                        if (first <= 0x10 ? last >= 0x10 : last >= 0x200) break;
                    }
                    const u32 extent = ((extra + 3u) & ~1u) * 4;
                    if (extent > stop-cursor) break;
                    cursor += extent;
                }
            } while (cursor != stop);
            if (cursor == stop) {
                next = cursor;
                continue;
            }
            const auto *commands = reinterpret_cast<const volatile u32 *>(cursor);
            if (header == 0x00020229) {
                const unsigned groups = NativeDrawGroups(commands, (stop-cursor)/8);
                if (groups) {
                    const unsigned relative = RecordSuffix && saved->boundary ? (cursor-suffix)/4 : 0;
                    if (!ApplyNativeDraw(groups, commands, (cursor-address)/4, regs, slots, follow, references, scan,
                                         RecordSuffix && saved->boundary ? saved : nullptr, relative)) return false;
                    next = cursor + 8*groups;
                    header = 0xf0111;
                    continue;
                }
            }
            const u32 extra = (header >> 20) & 255;
            if (header & 0x70000000u) {
                scan.at.word = (cursor - address) / 4 + 1;
                scan.at.reg = first;
                return ListFailure(scan, GxPicaExtent, (header >> 20) & 0x7ff, 255);
            }
            next = cursor + ((extra + 3) & ~1u) * 4;
            if (next > end) {
                scan.at.word = (cursor - address) / 4 + 1;
                scan.at.reg = first;
                return ListFailure(scan, GxPicaExtent, (next - address) / 4, bytes / 4);
            }
            // From 0x11 through 0x100 even 255 extra writes cannot reach 0x200.
            if (first > 0x23d || first - 0x11u < 0xf0u) continue;
            const u32 last = first + (header >> 31 ? extra : 0);
            if (last >= 0x200) {
                const bool fullWrite = first - 0x200u <= 0x2au && (header & 0x0fff0000u) == 0x000f0000u;
                if (fullWrite) {
                    regs[first - 0x200u] = {commands[0], 0xffffffffu};
                } else {
                    // A group wholly within either gap changes no shadow state and cannot draw or jump.
                    if ((first > 0x22a && last < 0x22e) || (first > 0x22f && last < 0x23c)) continue;
                    if (!ReadLoaderGroup(commands, header, (cursor - address) / 4, regs, slots, follow, references, scan))
                        return false;
                }
                if (RecordSuffix && saved->boundary) {
                    RememberDrawGroup(*saved,(cursor-suffix)/4);
                }
            } else if (first <= 0x10 && last >= 0x10) {
                scan.at.word = (cursor - address) / 4 + 1;
                scan.at.reg = 0x10;
                if (next != end) return ListFailure(scan, GxPicaFinalize, (next - address) / 4, bytes / 4);
                if (header != 0x000f0010) return ListFailure(scan, GxPicaFinalize, header, 0x000f0010);
                const u32 marker = commands[0];
                if (marker != 0x12345678) return ListFailure(scan, GxPicaFinalize, marker, 0x12345678);
                return true;
            }
        }
        if (!RecordSuffix && !CacheBlocks) break;
    }
    if (bytes) {
        // A successful group walk without a finalizer reports the last group's location.
        const u32 extra = (header >> 20) & 255;
        scan.at.word = bytes / 4 - ((extra + 3) & ~1u) + 1;
        scan.at.reg = (header & 0xffff) + (header >> 31 ? extra : 0);
    }
    return ListFailure(scan, GxPicaMissingFinalize, 0, 0x000f0010);
}

__attribute__((noinline, optimize("O2")))
bool ReplaySavedSuffix(const u32 *commands, unsigned count, Register *regs,
                       u32 slots, u32 follow, u32 &references, ListScan &scan, SavedGroupCursor &cursor) {
    const auto apply = [&](u32 word, u32 header, bool full) __attribute__((always_inline)) {
        if (!full) return ReadLoaderGroup(commands+word,header,word,regs,slots,follow,references,scan);
        regs[(header & 0xffffu)-0x200u] = {commands[word],UINT32_MAX};
        return true;
    };
    if (count <= SparseSavedGroups) {
        for (unsigned i=cursor.index; i<count; ++i) {
            const u32 word = 2u * savedGroups[i], header = commands[word+1];
            if (!apply(word,header,SavedFullLoaderWrite(header))) return false;
        }
    } else if (cursor.contiguousStart != UINT32_MAX) {
        const u32 end = cursor.contiguousStart+2*count;
        for (u32 word=cursor.contiguousStart+2*cursor.index; word<end; word+=2) {
            const u32 header = commands[word+1];
            if (!apply(word,header,SavedFullLoaderWrite(header))) return false;
        }
    } else {
        for (; cursor.index<count; cursor.Advance()) {
            const u32 word = cursor.DenseWord(), header = commands[word+1];
            if (!apply(word,header,SavedFullLoaderWrite(header))) return false;
        }
    }
    return true;
}

unsigned SuffixSource(const Frame &batch, unsigned ordinal) {
    const auto &op = batch.ops[ordinal].fields;
    for (unsigned i = 0; i < ordinal; ++i) {
        const auto &prior = batch.ops[i].fields;
        if ((prior[0] & 255) == 1 && prior[3] == 0 && prior[1] < op[1] && prior[2] > op[2] &&
            op[1] - prior[1] == prior[2] - op[2]) return i;
    }
    return Limit;
}

bool ReadOperations(Frame &batch, u32 slots, ListScan &scan, u32 storage = 0, u32 storageEnd = 0) {
    const u32 node = batch.node;
    PreservePublicationDigests();
    batch.table = Word(node + 0x18);
    batch.submitted = Word(node + 0x20);
    const u32 capacity = Word(node + 0x1c);
    const u32 limit = capacity < Limit ? capacity : Limit;
    if (!batch.submitted || batch.submitted > limit)
        return ListFailure(scan, GxOperationCount, batch.submitted, limit);
    if (!Readable(batch.table, batch.submitted * 28))
        return ListFailure(scan, GxOperationTable, batch.table, batch.submitted * 28);
    // The retirement lock holds the registered spans through this scan.
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!((slots | batch.follow) & (1u << i))) continue;
        for (const auto &span : vertices[i]) {
            if (!span.begin) continue;
            if (span.begin < scan.watchedBegin) scan.watchedBegin = span.begin;
            if (span.end > scan.watchedEnd) scan.watchedEnd = span.end;
        }
    }
    for (unsigned i = 0; i < batch.submitted; ++i)
        for (unsigned j = 0; j < 7; ++j) batch.ops[i].fields[j] = Word(batch.table + i * 28 + j * 4);
    unsigned savedParent = Limit, savedOrdinal = Limit;
    SavedSuffix saved;
    if (!storage) {
        for (unsigned i = 1; i < batch.submitted; ++i) {
            const auto &op = batch.ops[i].fields;
            if ((op[0] & 255) != 1 || op[3] != 2 || op[2] < 16 || ((op[1] | op[2]) & 7)) continue;
            const unsigned parent = SuffixSource(batch, i);
            if (parent == Limit || batch.ops[parent].fields[2] > SavedSourceBytes) continue;
            savedParent = parent;
            savedOrdinal = i;
            saved.words = op[2] / sizeof(u32);
            saved.result = SuffixResult::NotReached;
            break;
        }
    }
    Register regs[LoaderRegisters]{};
    GxDecodeBank *decodeBank = nullptr;
    u32 decodedBytes = 0, reusedBytes = 0;
    u32 suffixOffset = 0;
    for (u32 i = 0; i < batch.submitted; ++i) {
        auto &op = batch.ops[i];
        const u32 kind = op.fields[0] & 255, address = op.fields[1], size = op.fields[2];
        scan.at.ordinal = i;
        scan.at.kind = kind;
        scan.at.list = address;
        scan.at.bytes = size;
        scan.at.flags = op.fields[3];
        scan.at.word = 0xffffffffu;
        scan.at.reg = 0;
        if (kind == 3) {
            // The sampled route only transfers between the display's VRAM surfaces.
            const u32 dimensions = op.fields[3], target = op.fields[4];
            const u32 span = 4 * (dimensions & 0xffff) * (dimensions >> 16);
            if (dimensions >> 16 > 512 || (dimensions & 0xffff) > 512 || !span)
                return ListFailure(scan, GxTransferDimensions, dimensions, 0x02000200);
            if (target >> 16 > 512 || (target & 0xffff) > 512)
                return ListFailure(scan, GxTransferDimensions, target, 0x02000200);
            if (address < 0x1f000000 || address > 0x1f600000 - span)
                return ListFailure(scan, GxTransferSource, address, 0x1f600000 - span);
            if (size < 0x1f000000 || size > 0x1f600000 - 4 * (target & 0xffff) * (target >> 16))
                return ListFailure(scan, GxTransferDestination, size,
                                   0x1f600000 - 4 * (target & 0xffff) * (target >> 16));
            continue;
        }
        if (kind != 1) return ListFailure(scan, GxOperationKind, kind, 1);
        if (size < 16 || size > NativeListBytes) return ListFailure(scan, GxListSize, size, NativeListBytes);
        if ((address | size) & 7) return ListFailure(scan, GxListAlignment, (address | size) & 7, 0);
        if (op.fields[3] & ~2u) return ListFailure(scan, GxListFlags, op.fields[3], 2);
        if (!Readable(address, size, 0x30000000)) return ListFailure(scan, GxListReadable, address, size);
        if (op.fields[3] & 2) {
            if (SuffixSource(batch, i) == Limit)
                return ListFailure(scan, GxSavedSuffix, address, address + size);
        } else if (storage && (address < storage || address >= storageEnd || size > storageEnd - address)) {
            return ListFailure(scan, GxListStorage, address, storageEnd);
        }
        const u32 *suffix = nullptr;
        if (i == savedOrdinal) {
            if (!saved.boundary) saved.result = SuffixResult::SplitGroup;
            else if (saved.count > SavedGroupLimit) saved.result = SuffixResult::GroupCapacity;
            else {
                const auto *copy = savedSource + suffixOffset / sizeof(u32);
                if (SameGxSnapshot(copy,address,size)) {
                    suffix = copy;
                    batch.seededSuffixMask = 1u << i;
                    if (&batch == &frame) publicationSuffixParent = savedParent;
                    saved.result = SuffixResult::Replayed;
                } else saved.result = SuffixResult::BytesChanged;
            }
        }
        // A verified alias shares its proven parent bytes in the bounded snapshot.
        const u32 snapshotOffset = suffix ? suffixOffset : decodedBytes;
        if (!suffix) {
            decodedBytes += size;
            if (decodedBytes > ListDecodeBudget) {
                if (!storage) SaveBudgetFrame(gxBudgetFrames.rejected, batch, i, decodedBytes,
                                              savedParent, savedOrdinal, saved);
                return ListFailure(scan, GxListBudget, decodedBytes, ListDecodeBudget);
            }
        }
        u32 matches = 0;
        const u32 *captured = suffix;
        if (suffix) {
            SavedGroupCursor cursor;
            cursor.contiguousStart = saved.contiguousStart;
            if (!firstSourceActive && !fadeScanning && saved.cleanLongParent && !scan.uncertain &&
                !CheckLongTail(suffix,saved.count,regs,slots,batch.follow,matches,scan,cursor)) return false;
            if (!ReplaySavedSuffix(suffix,saved.count,regs,slots,batch.follow,matches,scan,cursor))
                return false;
            reusedBytes = size;
        } else {
            auto *copy = savedSource + snapshotOffset/sizeof(u32);
            // Keep the initial list in its native arena's history, independent of saved suffix storage.
            const u32 arena = i == 0 && &batch == &frame ? Word(node + 4) : 0;
            const u32 arenaBytes = arena == address ? Word(node + 8) : 0;
            const bool cache = i == 0 && i != savedParent && arena == address && size <= arenaBytes &&
                batch.bank < 2 && size >= 4 * DecodeBlockBytes && size <= CachedListBytes;
            if (cache) copy = gxDecodeImages[gxDecodeStaging];
            captured = copy;
            const u32 snapshot = reinterpret_cast<u32>(copy);
            if (i == savedParent) {
                const u32 prefix = size - saved.words*sizeof(u32);
                suffixOffset = snapshotOffset + prefix;
                CopyGxWords(copy,address,size);
                if (!ReadList<true>(snapshot, size, regs, slots, batch.follow, matches, scan, &saved))
                    return false;
                saved.cleanLongParent = saved.boundary && saved.words >= LongSavedWords && !matches && !scan.uncertain;
                if (saved.cleanLongParent) std::memcpy(parentSuffixExit,regs,sizeof(parentSuffixExit));
            } else {
                CopyGxWords(copy,address,size);
                if (cache) {
                    auto &bank = gxDecodeBanks[batch.bank];
                    auto &resident = gxDecodeImageForBank[batch.bank];
                    const auto owner = DecodeOwner(batch,op,slots,capacity,arena,arenaBytes);
                    const u32 age = batch.stamp - bank.stamp;
                    const u32 prior = bank.stamp && age && age <= 2 &&
                        !std::memcmp(&bank.owner,&owner,sizeof(owner)) ? bank.count : 0;
                    GxDecodeWalk walk(bank,gxDecodeImages[resident],(fadeScanning || firstSourceActive) ? 0 : prior);
                    bank.stamp = bank.count = 0;
                    if (!ReadList<false,true>(snapshot,size,regs,slots,batch.follow,matches,scan,nullptr,&walk))
                        return false;
                    bank.owner = owner;
                    const u32 old = resident;
                    resident = gxDecodeStaging;
                    gxDecodeStaging = old;
                    decodeBank = &bank;
                } else if (!ReadList(snapshot, size, regs, slots, batch.follow, matches, scan)) return false;
            }
        }
        if (&batch == &frame) publicationSources[i] = captured;
        batch.references |= matches;
        batch.required |= 1u << i;
        op.references = matches;
    }
    if (decodedBytes + reusedBytes > ListDecodeBudget && ++gxBudget.admissions == 1) {
        gxBudget = {1, batch.stamp, batch.node, decodedBytes, savedParent, savedOrdinal,
                    batch.ops[savedOrdinal].fields[1], reusedBytes};
        SaveBudgetFrame(gxBudgetFrames.admitted, batch, batch.submitted - 1, decodedBytes,
                        savedParent, savedOrdinal, saved);
    }
    if (decodeBank && !scan.uncertain) decodeBank->stamp = batch.stamp;
    if (&batch == &frame) {
        frame.snapshotMask = batch.required;
        textureFrameBytes = ListDecodeBudget - decodedBytes;
    }
    return batch.required != 0 || ListFailure(scan, GxNoPicaOperations, 0, 1);
}

bool ReadAdmission(u32 node, u32 slots, ListScan &scan, bool traceFade) {
    scan.at = {0, frame.stamp, node, 0xffffffffu, 0, 0, 0, 0, 0xffffffffu, 0, 0, 0};
    if (!Readable(node, 0x44)) return ListFailure(scan, GxNodeReadable, node, 0x44);
    if (node != frame.node) return ListFailure(scan, GxNodeIdentity, node, frame.node);
    if (!RegistryNode(node, frame.handle)) return ListFailure(scan, GxNodeRegistry, node, frame.handle);
    const u32 handle = Word(node);
    if (handle != frame.handle) return ListFailure(scan, GxNodeHandle, handle, frame.handle);
    const u32 mode = Word(node + 0x2c);
    if (mode != 0x300) return ListFailure(scan, GxNodeMode, mode, 0x300);
    const u32 bytes = Word(node + 0x10);
    if (bytes) return ListFailure(scan, GxNodeBytes, bytes, 0);
    const u32 sent = Word(node + 0x24), ack = Word(node + 0x28);
    if (sent) return ListFailure(scan, GxNodeSentCursor, sent, 0);
    if (ack) return ListFailure(scan, GxNodeAckCursor, ack, 0);
    auto *observed = traceFade ? FadeAt(frame.stamp) : nullptr;
    if (observed) {
        const unsigned slot = observed->pose >> 24;
        if (!observed->range || !observed->generation || observed->stages || slot >= SlotCount ||
            observed->generation != detachedGenerations[slot]) observed = nullptr;
    }
    fadeScanning = observed;
    scan.followIndexes = slots & ~detachedLeasedSlots;
    const bool ok = ReadOperations(frame, slots, scan);
    frame.indexedReferences = scan.indexedReferences;
    frame.directReferences = scan.directReferences;
    fadeScanning = nullptr;
    if (ok && observed) observed->stages = FadeAdmission;
    return ok;
}

bool IdentityResult(CacheIdentityStep &step, IdentityCheck check, u32 observed, u32 expected) {
    step.check = check;
    step.observed = observed;
    step.expected = expected;
    return check == IdentityOriginal || check == IdentityRebuilt;
}

bool CheckCacheEntries(const CacheObjectTrace &trace, const CacheIdentityTrace &identity, CacheIdentityStep &step) {
    const u32 cache = trace.cache;
    const u32 storage = Word(cache + 0x10), entries = Word(cache + 0x20);
    if (storage != trace.storage) return IdentityResult(step, IdentityStorage, storage, trace.storage);
    if (entries != trace.entries) return IdentityResult(step, IdentityReplayPointer, entries, trace.entries);
    const u32 meta = Word(cache + 0x1a4);
    const u32 count = (meta >> 19) & 0xfff;
    step.replayCount = count;
    const u32 baseCount = identity.baseCount;
    const u32 bitmap = entries + (entries - storage);
    if (baseCount) {
        const u32 bytes = Word(cache + 0x14);
        if (bytes != identity.storageBytes || !Readable(storage, bytes))
            return IdentityResult(step, IdentityBaseLayout, bytes, identity.storageBytes);
        if (Word(cache + 0x1c) != storage)
            return IdentityResult(step, IdentityBaseLayout, Word(cache + 0x1c), storage);
        if (((meta >> 7) & 0xfff) != baseCount)
            return IdentityResult(step, IdentityBaseLayout, (meta >> 7) & 0xfff, baseCount);
        if (Word(cache + 0x1a8) != bitmap)
            return IdentityResult(step, IdentityBaseLayout, Word(cache + 0x1a8), bitmap);
        const u32 digest = Digest(storage, 8 * baseCount);
        if (digest != trace.fingerprint)
            return IdentityResult(step, IdentityBaseDigest, digest, trace.fingerprint);
    }
    if (count > (baseCount ? baseCount : trace.entryCount))
        return IdentityResult(step, IdentityReplayCount, count, baseCount ? baseCount : trace.entryCount);
    if (count && !Readable(entries, 8 * count))
        return IdentityResult(step, IdentityReplayUnreadable, entries, 8 * count);
    const u32 digest = Digest(entries, 8 * count);
    if (count == trace.entryCount && digest == trace.fingerprint)
        return IdentityResult(step, IdentityOriginal, count, trace.entryCount);
    if (!baseCount) {
        if (count != trace.entryCount) return IdentityResult(step, IdentityReplayCount, count, trace.entryCount);
        return IdentityResult(step, IdentityReplayDigest, digest, trace.fingerprint);
    }
    // FUN_0061600C materializes only the selected base entries, in their original order.
    if (meta >> 31) return IdentityResult(step, IdentityReplayDirty, meta >> 31, 0);
    u32 selected = 0;
    for (u32 i = 0; i < baseCount; ++i) {
        if (!(Word(bitmap + 4 * (i / 32)) & (1u << (i % 32)))) continue;
        if (selected >= count) return IdentityResult(step, IdentitySelectionCount, selected + 1, count);
        if (!SameEntry(storage + 8 * i, entries + 8 * selected))
            return IdentityResult(step, IdentitySelectionEntry, selected, i);
        ++selected;
    }
    if (selected != count) return IdentityResult(step, IdentitySelectionCount, selected, count);
    return IdentityResult(step, IdentityRebuilt, count, trace.entryCount);
}

ObjectCheck CheckCacheIdentity(DeferredCopy &copy, CacheIdentityStep &step, u32 stamp, bool deleting) {
    const auto &trace = copy.trace;
    const u32 cache = trace.cache;
    step = {};
    step.stamp = stamp;
    if (!Readable(cache, 0x1ac) || Word(cache) != CacheTable || Word(CacheTable + 4) != CacheDestructor) {
        IdentityResult(step, IdentityType, cache, CacheTable);
        return ObjectType;
    }
    if (deleting && Word(cache + 8)) {
        IdentityResult(step, IdentityRefcount, Word(cache + 8), 0);
        return ObjectRefcount;
    }
    return CheckCacheEntries(trace, copy.identity, step) ? ObjectOK : ObjectEntryIdentity;
}

void RecordCopyAppend(u32 cache, u32 renderer, u32 end, u32 stamp, u32 caller, const u32 *stack) {
    for (auto &copy : deferredCopies) {
        const auto &object = copy.trace;
        auto &replay = copy.replay;
        if (detachedLeasedSlots & object.slots) CheckDetachedReplayOwner(object,cache,caller,stack);
        if (cache != object.cache || !object.id || object.called || replay.stamp) continue;
        replay.stamp = stamp;
        replay.caller = caller;
        const u64 ownerSlot = caller == OuterReplayReturn ? u64(stack[1]) + 0x18c :
                              caller == 0xacfd9c ? u64(stack[2]) + 0x1c : 0;
        if (ownerSlot <= 0xffffffffu && Readable(u32(ownerSlot), 4) && Word(u32(ownerSlot)) == cache)
            replay.ownerSlot = u32(ownerSlot);
        if (CheckCacheIdentity(copy, copy.identity.replay, stamp, false)) {
            replay.check = ReplayIdentity;
            return;
        }
        const u32 stream = Word(renderer + 0x34), used = Word(renderer + 0x38);
        const u32 count = copy.identity.replay.replayCount;
        if (end > 0x10000 || u64(used) + count != end || (end && !Readable(stream, end * 8))) {
            replay.check = ReplaySpan;
            return;
        }
        for (u32 i = 0; i < 2 * count; ++i) {
            if (Word(object.entries + i * 4) == Word(stream + used * 8 + i * 4)) continue;
            replay.check = ReplayBytes;
            return;
        }
        CacheIncident observed{};
        observed.entries = object.entries;
        observed.entryCount = count;
        CacheIncident matches[SlotCount]{};
        replay.check = count ? ScanCacheBindings(observed, object.slots, matches).output : CopyNoBindingMatch;
        for (unsigned i = 0; i < SlotCount; ++i)
            if (matches[i].output == CopyVertexAlias) replay.aliasSlots |= 1u << i;
        return;
    }
}

void ObserveReplayAppend(const ReplayFrame &f, const u32 *stack) {
    const u32 initial = replayWatch.load(std::memory_order_relaxed);
    u32 watch = initial;
    const auto &r = f.r;
    if (Word(DriverSlot) != driver || CurrentMapChange()) {
        replayWatch.store(0, std::memory_order_release);
        return;
    }
    if (r[5] != driver + 0xa0) return;
    const u32 stamp = Word(driver + 0x6b90), cache = r[4], caller = stack[5];
    if (!stamp) return;
    if (caller != OuterReplayReturn && caller != 0xacfd9c && caller != 0xaed600) return;
    const bool outer = caller == OuterReplayReturn;
    if (outer && stack[2] != r[5]) return;
    if (liveCopySlots) RecordCopyAppend(cache, r[5], r[0], stamp, caller, stack);
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(watch & bit)) continue;
        const auto &old = copyHolds[i];
        auto &change = replacements[i];
        const u32 start = change.stamp ? change.stamp : old.stamp;
        if (stamp - start > ReplacementSearchStamps) {
            watch &= ~bit;
            continue;
        }
        const bool replacement = !change.stamp && outer && stack[1] == old.owner && cache != old.cache;
        const bool oldReplay = change.stamp && !change.replayStamp && cache == old.cache;
        if (!(replacement || oldReplay) || !Readable(cache, 0x1ac) || Word(cache) != CacheTable) continue;
        if (replacement && (!Readable(old.ownerSlot, 4) || Word(old.ownerSlot) != cache)) continue;
        const u32 entries = Word(cache + 0x20), count = (Word(cache + 0x1a4) >> 19) & 0xfff;
        const u32 stream = Word(r[5] + 0x34), used = Word(r[5] + 0x38);
        if (!count || count > CacheScanLimit || r[0] > 0x10000 || u64(used) + count != r[0] ||
            !Readable(stream, 8 * r[0]) || !Readable(entries, 8 * count)) continue;
        const u32 digest = Digest(entries, 8 * count);
        if (Digest(stream + 8 * used, 8 * count) != digest) continue;
        if (replacement) {
            change.stamp = stamp;
            change.cache = cache;
            change.entries = entries;
            change.entryCount = count;
            if (disposalAttached.load(std::memory_order_acquire))
                disposalWatch.fetch_or(bit, std::memory_order_release);
            pendingReplacements |= bit;
            replacementFollow |= bit;
            cacheFollow |= bit;
            followStart[i] = stamp;
        } else if (entries == old.entries && count == old.entryCount && digest == oldEntryDigests[i]) {
            change.replayStamp = stamp;
            change.replayCaller = caller;
            const u64 ownerSlot = outer ? u64(stack[1]) + 0x18c :
                caller == 0xacfd9c ? u64(stack[2]) + 0x1c : 0;
            if (ownerSlot <= 0xffffffffu && Readable(u32(ownerSlot), 4) && Word(u32(ownerSlot)) == cache)
                disposals[i].replayOwnerSlot = u32(ownerSlot);
            watch &= ~bit;
        }
    }
    if (watch != initial) replayWatch.store(watch, std::memory_order_release);
    if (pendingReplacements) UpdateWatch();
}

QueueRosterCause ReadDeferredQueueDetail(u32 &queue, u32 &count, u32 &capacity) {
    queue = Word(driver + 0x6bf0);
    count = Word(driver + 0x6bf4);
    if (count>128) return RosterNativeLimit;
    capacity = Word(driver + 0x6bf8);
    if (count>capacity) return RosterNativeCapacity;
    if (count && !Readable(queue,4*count)) return RosterUnreadable;
    return RosterOK;
}

bool ReadDeferredQueue(u32 &queue, u32 &count) {
    u32 capacity;
    return ReadDeferredQueueDetail(queue,count,capacity)==RosterOK;
}

bool QueueContains(u32 queue, u32 count, u32 cache) {
    for (u32 i = 0; i < count; ++i)
        if (Word(queue + 4 * i) == cache) return true;
    return false;
}

void CompleteCopy(DeferredCopy &copy) {
    RecordDetachedOwnerReturn(copy);
    copy.trace.failure = ObjectOK;
    ArchiveObject(copy.trace, ObjectDisposed, copy.replay, copy.identity);
    for (unsigned i = 0; i < SlotCount; ++i)
        if (copy.trace.slots & (1u << i)) ++reuseProgress[i].releasedObjects;
    copy = {};
    ++disposedCopies;
}

void RefreshCopyGuard(u32 stamp) {
    const u32 previous = liveCopySlots;
    liveCopySlots = 0;
    for (const auto &copy : deferredCopies) liveCopySlots |= copy.trace.slots;
    const u32 released = previous & ~liveCopySlots;
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!(released & (1u << i))) continue;
        ++reuseProgress[i].clearWindows;
        reuseProgress[i].lastClearStamp = stamp;
    }
    awaitingCopyGx |= released;
    frame.closed &= ~released;
    quiet[0] &= ~released;
    quiet[1] &= ~released;
    deferredCopyWatch.store(liveCopySlots != 0, std::memory_order_release);
}

void RetireDeferredCopies(Point point, const ReplayFrame &f, u32 sp, u32 stamp, u32 queue, u32 count) {
    const auto &r = f.r;
    bool removed = false;
    for (auto &copy : deferredCopies) {
        auto &trace = copy.trace;
        if (!trace.cache) continue;
        if (point == DeleteCall) {
            if (trace.called || r[0] != trace.cache) continue;
            trace.path = DeferredRelease;
            trace.attempted = stamp;
            trace.releaseSite = 0xbdb970;
            trace.failure = CheckCacheIdentity(copy, copy.identity.disposal, stamp, true);
            if (trace.failure) continue;
            trace.useStamp = Word(trace.cache + 4);
            trace.threshold = Word(DeferredThreshold);
            if (r[2] != trace.useStamp || int32_t(trace.useStamp) >= int32_t(trace.threshold)) {
                trace.failure = ObjectAge;
                continue;
            }
            if (r[1] != CacheTable || r[4] >= count || Word(queue + 4 * r[4]) != trace.cache) {
                trace.failure = ObjectQueue;
                continue;
            }
            trace.called = stamp;
            copy.stack = sp;
            trace.queue = queue;
            trace.queueIndex = r[4];
            trace.queueCountBefore = count;
            continue;
        }
        if (trace.path != DeferredRelease || trace.called != stamp || copy.stack != sp || trace.queue != queue) continue;
        if (point == DeleteReturn) {
            if (r[4] != trace.queueIndex) continue;
            if (count == trace.queueCountBefore && Word(queue + 4 * trace.queueIndex) == trace.cache) trace.returned = stamp;
            else trace.failure = ObjectReturn;
            continue;
        }
        if (!trace.returned) continue;
        if (r[1] != count || count >= trace.queueCountBefore || QueueContains(queue, count, trace.cache)) {
            trace.failure = ObjectQueue;
            continue;
        }
        trace.dequeued = stamp;
        trace.queueCountAfter = count;
        CompleteCopy(copy);
        removed = true;
    }
    if (removed) RefreshCopyGuard(stamp);
}

void ObserveDirectDisposal(Point point, const ReplayFrame &f, const u32 *stack) {
    if (!liveCopySlots || Word(DriverSlot) != driver || CurrentMapChange()) return;
    const u32 stamp = Word(driver + 0x6b90), sp = reinterpret_cast<u32>(stack);
    if (!stamp) return;
    const auto &r = f.r;
    const u32 returnSite = point == DirectDelete ? f.lr :
        point == DirectOuterReturn ? 0x1a5dec : point == DirectOuterRefreshReturn ? 0x1a5e28 : 0xacfcd4;
    const bool outer = returnSite == 0x1a5dec || returnSite == 0x1a5e28;
    const u32 ownerSlot = outer ? r[5] + 0x18c : r[6] + 0x1c;
    u32 queue = 0, count = 0;
    for (auto &copy : deferredCopies) {
        auto &trace = copy.trace;
        if (!trace.cache) continue;
        if (point == DirectDelete) {
            if (trace.called || r[0] != trace.cache) continue;
            trace.path = DirectRelease;
            trace.attempted = stamp;
            trace.releaseSite = returnSite;
            if ((!outer && returnSite != 0xacfcd4) || r[1] != CacheDestructor) {
                trace.failure = ObjectDirectCaller;
                return;
            }
            trace.failure = CheckCacheIdentity(copy, copy.identity.disposal, stamp, true);
            if (trace.failure) return;
            trace.useStamp = Word(trace.cache + 4);
            trace.threshold = Word(DeferredThreshold);
            if (int32_t(trace.useStamp) >= int32_t(trace.threshold)) {
                trace.failure = ObjectAge;
                return;
            }
            if (r[outer ? 8 : 9] || ownerSlot != trace.ownerSlot ||
                !Readable(ownerSlot, 4) || Word(ownerSlot) != trace.cache) {
                trace.failure = ObjectOwner;
                return;
            }
            if (!ReadDeferredQueue(queue, count) || QueueContains(queue, count, trace.cache)) {
                trace.failure = ObjectQueue;
                return;
            }
            trace.called = stamp;
            copy.stack = sp;
            return;
        }
        if (trace.path != DirectRelease || trace.failure || trace.called != stamp || trace.releaseSite != returnSite ||
            copy.stack != sp || trace.ownerSlot != ownerSlot) continue;
        // The caller is about to clear its slot. The released object may no longer exist.
        if (r[outer ? 8 : 9] || !Readable(ownerSlot, 4) || Word(ownerSlot) != trace.cache ||
            !ReadDeferredQueue(queue, count) || QueueContains(queue, count, trace.cache)) {
            trace.failure = ObjectReturn;
            return;
        }
        trace.returned = stamp;
        CompleteCopy(copy);
        RefreshCopyGuard(stamp);
        return;
    }
}

void ObserveDisposal(Point point, const ReplayFrame &f, const u32 *stack) {
    const u32 initial = disposalWatch.load(std::memory_order_relaxed);
    if (Word(DriverSlot) != driver) {
        disposalWatch.store(0, std::memory_order_release);
        return;
    }
    const auto &r = f.r;
    if (r[7] != driver || r[5] != driver + 0x6bf0 || r[6] != driver + 0x6bf4 ||
        r[9] != DeferredThreshold) return;
    u32 queue = 0, count = 0;
    const u32 stamp = Word(driver + 0x6b90);
    if (!stamp || !ReadDeferredQueue(queue, count)) return;
    const u32 sp = reinterpret_cast<u32>(stack);
    if (liveCopySlots && !CurrentMapChange()) RetireDeferredCopies(point, f, sp, stamp, queue, count);
    u32 watch = initial;
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(watch & bit)) continue;
        if (stamp - replacements[i].stamp > ReplacementSearchStamps) {
            watch &= ~bit;
            continue;
        }
        const auto &old = copyHolds[i];
        auto &trace = disposals[i];
        if (point == DeleteCall) {
            if (trace.callStamp || r[0] != old.cache || r[1] != CacheTable || r[4] >= count ||
                Word(queue + 4 * r[4]) != old.cache || !Readable(old.cache, 0x1ac) ||
                Word(old.cache) != CacheTable || Word(old.cache + 8) || Word(CacheTable + 4) != CacheDestructor)
                continue;
            const u32 objectStamp = Word(old.cache + 4), threshold = Word(DeferredThreshold);
            if (r[2] != objectStamp || int32_t(objectStamp) >= int32_t(threshold) ||
                Word(old.cache + 0x20) != old.entries || ((Word(old.cache + 0x1a4) >> 19) & 0xfff) != old.entryCount ||
                !Readable(old.entries, 8 * old.entryCount) || Digest(old.entries, 8 * old.entryCount) != oldEntryDigests[i])
                continue;
            trace.callStamp = stamp;
            trace.objectStamp = objectStamp;
            trace.threshold = threshold;
            trace.queue = queue;
            trace.index = r[4];
            trace.countBefore = count;
            deleteStacks[i] = sp;
            continue;
        }
        // The queue entry can be compared after the call. The destroyed object cannot be read.
        if (trace.callStamp != stamp || trace.queue != queue || deleteStacks[i] != sp) continue;
        if (point == DeleteReturn) {
            if (!trace.returnStamp && r[4] == trace.index && count == trace.countBefore &&
                Word(queue + 4 * trace.index) == old.cache) {
                trace.returnStamp = stamp;
                replayWatch.fetch_and(~bit, std::memory_order_release);
            }
        } else if (trace.returnStamp == stamp && r[1] == count && count < trace.countBefore) {
            bool oldAddressRetained = false;
            for (u32 n = 0; n < count; ++n) oldAddressRetained |= Word(queue + 4 * n) == old.cache;
            if (oldAddressRetained) continue;
            trace.removedStamp = stamp;
            trace.countAfter = count;
            pendingDisposals |= bit;
            disposalFollow |= bit;
            watch &= ~bit;
        }
    }
    if (watch != initial) disposalWatch.store(watch, std::memory_order_release);
    if (pendingDisposals) UpdateWatch();
}

void ObserveDeferredPrefix(u32 slots) {
    const u32 queue = Word(driver + 0x6bf0), count = Word(driver + 0x6bf4);
    // shortcut: sample one bounded active deferred prefix at the first handoff after replacement.
    if (count <= 128 && count <= Word(driver + 0x6bf8) && (!count || Readable(queue, 4 * count))) {
        u32 matches = 0;
        for (u32 n = 0; n < count; ++n) {
            const u32 object = Word(queue + 4 * n);
            for (unsigned i = 0; i < SlotCount; ++i)
                if ((slots & (1u << i)) && object == copyHolds[i].cache) matches |= 1u << i;
        }
        if (Word(driver + 0x6bf0) == queue && Word(driver + 0x6bf4) == count)
            for (unsigned i = 0; i < SlotCount; ++i)
                if (slots & (1u << i)) replacements[i].deferred = matches & (1u << i) ? 2 : 1;
    }
}

void ObservePendingGx(u32 stamp, u32 slots, bool afterDisposal) {
    const u32 handles[] = {Word(driver + 0x8a64), Word(driver + 0x8a68)};
    const u32 nodes[] = {LookupNode(handles[0]), LookupNode(handles[1])};
    const u32 selected = Word(Context + 0x9c), active = Word(Context + 0xa0);
    if (!nodes[0] || !nodes[1] || nodes[0] == nodes[1] ||
        (selected != nodes[0] && selected != nodes[1]) ||
        (active && active != nodes[0] && active != nodes[1])) return;
    for (unsigned n = 0; n < 2; ++n) {
        const u32 node = nodes[n], total = Word(node + 0x20), sent = Word(node + 0x24), ack = Word(node + 0x28);
        if (ack > sent || sent > total || total > Limit || total > Word(node + 0x1c) ||
            Word(node + 0x2c) != 0x300) continue;
        Frame pending{};
        pending.node = node;
        if (ack < total) {
            ListScan scan{};
            const u32 storage = Word(node + 4), size = Word(node + 8), used = Word(node + 0xc);
            const u32 finalized = Word(node + 0x14);
            if (!finalized || ((storage | finalized) & 7) || finalized > used || used > size ||
                !Readable(storage, size, 0x30000000) || !ReadOperations(pending, slots, scan, storage, storage + finalized) ||
                scan.uncertain)
                continue;
        }
        if (Word(node + 0x20) != total || Word(node + 0x24) != sent || Word(node + 0x28) != ack ||
            Word(Context + 0x9c) != selected || Word(Context + 0xa0) != active ||
            Word(driver + 0x6b90) != stamp || Word(driver + 0x8a64 + 4 * n) != handles[n]) continue;
        for (unsigned i = 0; i < SlotCount; ++i) {
            const u32 bit = 1u << i;
            if (!(slots & bit)) continue;
            auto &mask = afterDisposal ? disposals[i].pendingNodes : replacements[i].pendingNodes;
            auto *receipt = afterDisposal ? disposals[i].pendingGx : replacements[i].pendingGx;
            mask |= 1u << n;
            for (u32 j = ack; j < pending.submitted && !receipt[1]; ++j) {
                const auto &op = pending.ops[j];
                if (!(op.references & bit)) continue;
                const Reference found{stamp, node, j, op.fields[1], op.fields[2]};
                std::memcpy(receipt, &found, sizeof(found));
            }
        }
    }
}

bool OperationMatches(u32 ordinal, u32 record) {
    if (ordinal >= frame.submitted || record != frame.table + ordinal * 28 ||
        !(frame.required & (1u << ordinal)) || Word(frame.node) != frame.handle ||
        Word(frame.node + 0x18) != frame.table || Word(Context + 0xa0) != frame.node) return false;
    for (unsigned i = 0; i < 7; ++i)
        if (Word(record + 4 * i) != frame.ops[ordinal].fields[i]) return false;
    return true;
}

bool BothGxNodesIdle(u32 stamp) {
    const u32 handles[] = {Word(driver + 0x8a64), Word(driver + 0x8a68)};
    const u32 nodes[] = {LookupNode(handles[0]), LookupNode(handles[1])};
    const u32 selected = Word(Context + 0x9c), active = Word(Context + 0xa0);
    if (!nodes[0] || !nodes[1] || nodes[0] == nodes[1] ||
        (selected != nodes[0] && selected != nodes[1]) ||
        (active && active != nodes[0] && active != nodes[1])) return false;
    u32 totals[2];
    for (unsigned i = 0; i < 2; ++i) {
        const u32 node = nodes[i], total = Word(node + 0x20);
        if (total > Limit || total > Word(node + 0x1c) || Word(node + 0x2c) != 0x300 ||
            Word(node + 0x24) != total || Word(node + 0x28) != total) return false;
        totals[i] = total;
    }
    for (unsigned i = 0; i < 2; ++i) {
        const u32 node = nodes[i], total = totals[i];
        if (Word(driver + 0x8a64 + 4 * i) != handles[i] || Word(node + 0x20) != total ||
            Word(node + 0x24) != total || Word(node + 0x28) != total) return false;
    }
    return Word(Context + 0x9c) == selected && Word(Context + 0xa0) == active &&
        Word(driver + 0x6b90) == stamp;
}

struct CompactQueueCheck;
enum QueueTraceOrigin : u32 { QueueObserveOnly, QueueDrawCheck, QueueTerminalCheck };
bool CompactQueueClear(unsigned slot, CompactQueueCheck *trace = nullptr, bool completedIndexed = false,
                       QueueTraceOrigin origin = QueueDrawCheck);
enum RendererBlock : u32 {
    RendererClear = 0, RendererGlyph = 11, RendererCapture, RendererCopy, RendererBusy, RendererLeaseQueue
};
void NoteRendererRefusal(unsigned slot, unsigned stage, u32 reason, bool indexed,
                         u32 depth = ~0u, u32 budget = ~0u, u32 visits = ~0u, u32 roster = 0);
#include "detached_retirement.inc"
#include "native_glyph_observer.inc"

void RememberIndexHolds(u32 slots) {
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        const auto &failure = firstListFailures[i];
        if (!(slots & bit) || indexCompletions[i].stage || failure.check != GxOtherLoaderOverlap ||
            failure.reg != 0x22f || failure.stamp != frame.stamp || failure.node != frame.node ||
            failure.ordinal >= frame.submitted || !(frame.required & (1u << failure.ordinal))) continue;
        const auto &op = frame.ops[failure.ordinal];
        if (op.fields[1] != failure.list || op.fields[2] != failure.bytes) continue;
        indexCompletions[i] = {IndexHeld, detachedGenerations[i], 0};
        pendingIndexCompletions |= bit;
    }
}

void RecordIndexCompletion(u32 ordinal, IndexCompletionStage stage) {
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(pendingIndexCompletions & bit) || firstListFailures[i].ordinal != ordinal) continue;
        auto &receipt = indexCompletions[i];
        if (receipt.stage + 1 != stage) continue;
        receipt.stage = stage;
        if (stage == IndexP3d) {
            receipt.cursor = ordinal + 1;
            pendingIndexCompletions &= ~bit;
        }
    }
}

void SuspendPendingIndexes() {
    if (!sceneIdle || frame.root) return;
    const u32 pending = wakingSources | liveCopySlots | awaitingCopyGx | cacheFollow | awaitingOwnerSlot |
        pendingReplacements | replacementFollow | pendingDisposals | disposalFollow;
    // A suspended backing is still unavailable. The next use has to drain and reset before rescanning it.
    suspendedIndexedBackings |= pendingIndexedBackings & closed & ~(blocked | qualified | pending);
}

void TraceCompletedBank(u32 depth);

void Complete() {
    pendingIndexCompletions = 0;
    const u32 hits = frame.references & ~blocked;
#ifdef NATIVE123_WIDE_FRAME
    qualified &= ~hits;
#endif
    referenced |= hits & (~frame.indexedReferences | frame.directReferences);
    quiet[0] &= ~hits;
    quiet[1] &= ~hits;
    const u32 queueDepth = Word(driver + 0x6bf4);
    if (!queueDepth) {
        quiet[frame.bank] |= frame.closed & ~hits;
        if (!copySlots) qualified |= closed & referenced & quiet[0] & quiet[1] &
            ~(blocked | liveCopySlots | awaitingCopyGx | wakingSources);
    }
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!(frame.afterClose & (1u << i))) continue;
        auto &seen = copyObservations[i];
        if (!seen.frames || seen.lastFrame != frame.stamp) ++seen.frames;
        seen.lastFrame = frame.stamp;
    }
    TraceCompletedBank(queueDepth);
    pendingIndexedBackings &= ~qualified;
    frame.root = 0;
    SuspendPendingIndexes();
    UpdateWatch();
}

void RecordHandoffOverlap(u32 stamp, u32 slots) {
    if (firstHandoffOverlap.previousRoot) return;
    auto &out = firstHandoffOverlap;
    out.stamp = stamp;
    out.root = Word(driver + 0x6bb4);
    out.node = Word(Context + 0x9c);
    out.slots = slots;
    out.previousStamp = frame.stamp;
    out.previousRoot = frame.root;
    out.previousNode = frame.node;
    out.previousHandle = frame.handle;
    out.previousTable = frame.table;
    out.submitted = frame.submitted;
    out.required = frame.required;
    out.published = frame.published;
    out.acked = frame.acked;
    out.bytes = frame.bytes;
    out.drained = frame.drained;
    if (Readable(frame.node, 0x44) && Word(frame.node) == frame.handle && RegistryNode(frame.node, frame.handle)) {
        out.nodeValid = 1;
        out.liveTable = Word(frame.node + 0x18);
        out.liveCount = Word(frame.node + 0x20);
        out.liveSent = Word(frame.node + 0x24);
        out.liveAck = Word(frame.node + 0x28);
        out.liveBytes = Word(frame.node + 0x10);
    }
    for (u32 i = 0; i < frame.submitted && i < Limit; ++i) {
        const u32 bit = 1u << i;
        const auto &op = frame.ops[i];
        if (frame.acked & bit) {
            out.completedOrdinal = i + 1;
            out.completedList = op.fields[1];
            out.completedBytes = op.fields[2];
        } else if ((frame.required & bit) && !out.pendingOrdinal) {
            out.pendingOrdinal = i + 1;
            out.pendingList = op.fields[1];
            out.pendingBytes = op.fields[2];
        }
    }
}

#include "r32_cache_lifecycle.inc"
// Diagnostics only. Capture bounded object contents at the render handoff. The
// completion callback reads only the queue header and address list.
struct QueueEntrySample {
    u32 address, type, useStamp, storage, entries, count, bindingCheck, wrapper, physical;
};
struct QueueBankSample {
    u32 contact, stamp, bank, node, handle, generation;
    u32 queue, depth, stable, completed, endQueue, endDepth, sameMembers;
    u32 closedMask, references, indexed, direct, waking, withdrawal, quietA, quietB, qualifiedMask;
    u32 required, published, acked;
    Reference lastSlot2;
    QueueEntrySample objects[3];
};
static_assert(sizeof(QueueBankSample) == 57 * sizeof(u32), "queue bank trace layout");
QueueBankSample queueBankSamples[2][2]{};
u32 queueTraceContacts[2], queueWaitStamp, queueWaitContact;

void TraceQueueObject(QueueEntrySample &sample, u32 &budget) {
    const u32 object = sample.address;
    if (!Readable(object,4)) return;
    sample.type = Word(object);
    if (sample.type != CacheTable || !Readable(object,0x1ac)) return;
    sample.useStamp = Word(object+4);
    sample.storage = Word(object+0x10);
    sample.entries = Word(object+0x20);
    sample.count = (Word(object+0x1a4) >> 19) & 0xfff;
    if (!sample.count) sample.bindingCheck = CopyEmptyMetadata;
    else if (sample.count <= budget) {
        budget -= sample.count;
        CacheIncident input{};
        static CacheIncident matches[SlotCount]; // stateLock covers both producers
        matches[2] = {};
        input.entries = sample.entries;
        input.entryCount = sample.count;
        const auto scan = ScanCacheBindings(input,4,matches);
        const auto &match = matches[2];
        sample.bindingCheck = match.output ? u32(CopyVertexAlias) : scan.output;
        sample.wrapper = match.wrapper;
        sample.physical = match.physical;
    }
    if (Word(object) != sample.type || Word(object+4) != sample.useStamp ||
        Word(object+0x10) != sample.storage || Word(object+0x20) != sample.entries ||
        ((Word(object+0x1a4) >> 19) & 0xfff) != sample.count) sample.bindingCheck = CopyInterrupted;
}

bool SameQueueMembers(const QueueBankSample &row) {
    u32 address = 0, count = 0;
    if (!ReadDeferredQueue(address,count) || count > 3 || count != row.depth || address != row.queue) return false;
    for (u32 i=0; i<count; ++i)
        if (Word(address+4*i) != row.objects[i].address) return false;
    return Word(driver+0x6bf0) == address && Word(driver+0x6bf4) == count;
}

// Diagnostic snapshots only. The P3D callback never dereferences a queued object.
constexpr unsigned QueuePointers = 8, QueueEvents = 8;
struct QueueSnapshot {
    u32 address, count, stable, members[QueuePointers];
};
struct QueueEvent {
    u32 point, stamp, cache, useStamp, storage, entries, count, index;
    QueueSnapshot queue;
};
struct QueueCompletion {
    u32 stamp, generation, handoffSerial, completionSerial;
    QueueSnapshot drain, completed;
    u32 saved[21], savedAcked, savedPossible, savedStable, worker;
    u32 nodes[2][6];
    u32 eventCount, omitted;
    QueueEvent events[QueueEvents];
};
static_assert(sizeof(QueueCompletion) == 217 * sizeof(u32), "queue completion layout");
QueueCompletion completionWitnesses[2][2]{};
QueueCompletion *activeQueueWitness;
u32 queueWitnessSerial;

void ReadQueueMembers(QueueSnapshot &out) {
    out = {};
    if (!ReadDeferredQueue(out.address,out.count) || out.count > QueuePointers) return;
    for (u32 i=0; i<out.count; ++i) out.members[i] = Word(out.address+4*i);
    for (u32 i=0; i<out.count; ++i)
        if (out.members[i] != Word(out.address+4*i)) return;
    out.stable = out.address == Word(driver+0x6bf0) && out.count == Word(driver+0x6bf4);
}

void TraceQueueLifecycle(Point point, const ReplayFrame &f) {
    auto *row = activeQueueWitness;
    if (!row || !frame.root || row->stamp != frame.stamp || Word(DriverSlot) != driver ||
        !lifecycleActive.load(std::memory_order_relaxed)) return;
    const auto &r = f.r;
    if (r[7] != driver || r[5] != driver+0x6bf0 || r[6] != driver+0x6bf4 ||
        r[9] != DeferredThreshold) return;
    if (row->eventCount == QueueEvents) { ++row->omitted; return; }
    auto &event = row->events[row->eventCount++];
    event.point = point;
    event.stamp = Word(driver+0x6b90);
    event.index = r[4];
    ReadQueueMembers(event.queue);
    if (point != DeleteCall || !event.queue.stable || r[4] >= event.queue.count ||
        event.queue.members[r[4]] != r[0]) return;
    event.cache = r[0];
    if (r[1] == CacheTable && Readable(r[0],0x1ac) && Word(r[0]) == CacheTable &&
        Word(r[0]+4) == r[2] && !Word(r[0]+8)) {
        event.useStamp = r[2];
        event.storage = Word(r[0]+0x10);
        event.entries = Word(r[0]+0x20);
        event.count = (Word(r[0]+0x1a4) >> 19) & 0xfff;
    }
}

void TraceQueueDrain() {
    if (activeQueueWitness && activeQueueWitness->stamp == frame.stamp)
        ReadQueueMembers(activeQueueWitness->drain);
}

void TraceQueueCompletion(QueueCompletion &row, u32 depth) {
    if (activeQueueWitness != &row) return;
    activeQueueWitness = nullptr;
    ReadQueueMembers(row.completed);
    if (row.completed.count != depth) row.completed.stable = 0;
    const u32 saved = driver+0x6f10+0xc38;
    row.worker = Word(driver+0x8a60);
    for (unsigned i=0; i<21; ++i) row.saved[i] = Word(saved+4*i);
    for (unsigned bank=0; bank<2; ++bank) {
        auto &node = row.nodes[bank];
        node[0] = Word(driver+0x8a64+4*bank);
        node[1] = LookupNode(node[0]);
        if (!Readable(node[1],0x2c)) continue;
        node[2] = Word(node[1]+0x20);
        node[3] = Word(node[1]+0x24);
        node[4] = Word(node[1]+0x28);
        node[5] = Word(node[1]+0x18);
    }
    row.savedStable = row.worker == Word(driver+0x8a60);
    for (unsigned i=0;i<21;++i) row.savedStable &= row.saved[i] == Word(saved+4*i);
    if (row.savedStable && row.saved[20] <= 10) {
        for (unsigned n=0; n<row.saved[20]; ++n) {
            const u32 address = row.saved[2*n], bytes = row.saved[2*n+1] & 0x3fffffffu;
            if (bytes < 16 || ((address | bytes) & 7)) continue;
            for (unsigned i=0; i<frame.submitted; ++i) {
                const auto &op = frame.ops[i];
                if (!(frame.acked & (1u<<i)) || (op.fields[0]&255) != 1 ||
                    address < op.fields[1] || op.fields[2] < bytes ||
                    address-op.fields[1] > op.fields[2]-bytes) continue;
                row.savedAcked |= 1u<<n;
                if (op.references & 4) row.savedPossible |= 1u<<n;
            }
        }
    }
    row.completionSerial = ++queueWitnessSerial;
}

// Diagnostic only. The completion callbacks inspect command metadata, never cache objects.
struct QueueFollow {
    u32 stamp, generation, node, table, required, terminal[7];
    u32 transferStamp, transferSerial, savedSame, savedDrained;
    u32 followingStamp, resetStamp, matchingStamp, matchingMask, matchingReferences, matchingSavedSuffix;
    u32 survivor, inspectionStamp, inspectionSource;
    QueueEntrySample binding;
};
static_assert(sizeof(QueueFollow) == 34 * sizeof(u32), "queue follow layout");
QueueFollow queueFollow[2][2]{};

bool FollowingQueueFrame(const QueueFollow &row, u32 stamp) {
    return row.stamp && stamp - row.stamp <= 3 && row.generation == detachedGenerations[2];
}

// Completion records carry addresses only. Typed reads happen at native CPU callbacks.
constexpr unsigned FollowMembers = 3, FollowFrames = 8;
struct QueueMemberFollow {
    u32 address, inspectionStamp, inspectionSource;
    QueueEntrySample inspection, destruction;
    u32 deleteStamp, returnStamp, compactedStamp, queue, index, count, stack;
    Reference lastAtCompaction;
};
struct QueueMembersFollow {
    u32 stamp, generation, depth, observed, lastFrame;
    Reference lastReference;
    QueueMemberFollow members[FollowMembers];
};
static_assert(sizeof(QueueMembersFollow) == 109*sizeof(u32), "queue member trace layout");
QueueMembersFollow queueMembersFollow[2][2]{};

bool FollowingQueueMembers(const QueueMembersFollow &row, u32 stamp) {
    return row.stamp && stamp-row.stamp <= FollowFrames && row.generation == detachedGenerations[2];
}

void TraceQueueMembers(u32 stamp, Point point = Handoff, const ReplayFrame *call = nullptr) {
    if (!lifecycleActive.load(std::memory_order_relaxed) || !driver || Word(DriverSlot) != driver) return;
    const u32 *regs = call ? call->r : nullptr;
    const u32 stack = call ? reinterpret_cast<u32>(call+1) : 0;
    if (call && (regs[7] != driver || regs[5] != driver+0x6bf0 || regs[6] != driver+0x6bf4 ||
                 regs[9] != DeferredThreshold)) return;
    QueueSnapshot current{};
    bool haveQueue = false;
    u32 budget = 128;
    for (unsigned i=0;i<2;++i) for (unsigned bank=0;bank<2;++bank) {
        auto &row = queueMembersFollow[i][bank];
        if (!FollowingQueueMembers(row,stamp)) continue;
        for (auto &member : row.members) {
            if (!member.address || member.compactedStamp) continue;
            if (point == Handoff && member.inspectionStamp) continue;
            if (point == DeleteCall && (member.deleteStamp || regs[0] != member.address || regs[1] != CacheTable))
                continue;
            if ((point == DeleteReturn || point == QueueCompacted) &&
                (member.deleteStamp != stamp || !member.deleteStamp || member.stack != stack ||
                 (point == QueueCompacted && !member.returnStamp))) continue;
            if (!haveQueue) {
                ReadQueueMembers(current);
                if (!current.stable) return;
                haveQueue = true;
            }
            if (point == QueueCompacted) {
                if (member.queue != current.address || regs[1] != current.count || current.count >= member.count) continue;
                bool present = false;
                for (u32 n=0;n<current.count;++n) present |= current.members[n] == member.address;
                if (!present) {
                    member.compactedStamp = stamp;
                    member.lastAtCompaction = lastReference[2];
                }
                continue;
            }
            if (point == DeleteReturn) {
                if (member.queue == current.address && member.index == regs[4] && member.count == current.count &&
                    current.members[member.index] == member.address) member.returnStamp = stamp;
                continue;
            }
            u32 index = 0;
            while (index < current.count && current.members[index] != member.address) ++index;
            if (index == current.count || (point == DeleteCall && index != regs[4])) continue;
            QueueEntrySample sample{};
            sample.address = member.address;
            TraceQueueObject(sample,budget);
            if (Word(driver+0x6bf0) != current.address || Word(driver+0x6bf4) != current.count ||
                Word(current.address+4*index) != member.address) sample.bindingCheck = CopyInterrupted;
            if (point == DeleteCall && sample.type == CacheTable && sample.useStamp == regs[2] &&
                sample.bindingCheck != CopyInterrupted && Readable(member.address,0x1ac) && !Word(member.address+8)) {
                member.destruction = sample;
                member.deleteStamp = stamp;
                member.queue = current.address;
                member.index = index;
                member.count = current.count;
                member.stack = stack;
            }
            if (!member.inspectionStamp) {
                member.inspection = sample;
                member.inspectionStamp = stamp;
                member.inspectionSource = call ? 2 : 1;
                auto &old = queueFollow[i][bank];
                if (old.survivor == member.address) {
                    old.binding = sample;
                    old.inspectionStamp = stamp;
                    old.inspectionSource = member.inspectionSource;
                }
            }
        }
    }
}

void TraceQueueMemberP3d() {
    for (auto &banks : queueMembersFollow) for (auto &row : banks) {
        if (!FollowingQueueMembers(row,frame.stamp)) continue;
        row.lastFrame = frame.stamp;
        row.lastReference = lastReference[2];
    }
}

void SeedQueueMembers(unsigned sample, unsigned bank, const QueueCompletion &completion) {
    auto &row = queueMembersFollow[sample][bank];
    row.stamp = completion.stamp;
    row.generation = completion.generation;
    row.depth = completion.completed.count;
    row.lastFrame = frame.stamp;
    row.lastReference = lastReference[2];
    if (!completion.completed.stable) return;
    row.observed = row.depth < FollowMembers ? row.depth : FollowMembers;
    for (unsigned i=0;i<row.observed;++i) row.members[i].address = completion.completed.members[i];
}


void TraceFollowingLists() {
    for (unsigned sample=0; sample<2; ++sample) for (unsigned bank=0; bank<2; ++bank) {
        auto &row = queueFollow[sample][bank];
        if (!FollowingQueueFrame(row,frame.stamp) || row.stamp == frame.stamp) continue;
        row.followingStamp = frame.stamp;
        if (frame.reset && !row.resetStamp) row.resetStamp = frame.stamp;
        const auto &previous = completionWitnesses[sample][bank];
        if (!previous.savedStable || previous.saved[20] != 1 || row.matchingStamp) continue;
        const u32 bytes = previous.saved[1]&0x3fffffffu;
        for (unsigned i=0;i<frame.submitted;++i) {
            const auto &op = frame.ops[i];
            if (!(frame.acked & (1u<<i)) || (op.fields[0]&255) != 1 ||
                previous.saved[0] != op.fields[1] || bytes != op.fields[2]) continue;
            row.matchingStamp = frame.stamp;
            row.matchingMask |= 1u<<i;
            row.matchingReferences |= op.references;
            if (op.fields[3]&2) row.matchingSavedSuffix |= 1u<<i;
        }
    }
}

void TraceQueueTail() {
    if (!lifecycleActive.load(std::memory_order_relaxed)) return;
    for (unsigned sample=0; sample<2; ++sample) for (unsigned bank=0; bank<2; ++bank) {
        auto &row = queueFollow[sample][bank];
        if (!row.stamp || row.transferSerial || row.stamp != frame.stamp ||
            row.node != settledAdmission.node || row.table != frame.table ||
            row.generation != detachedGenerations[2] || row.required != frame.required) continue;
        row.transferStamp = settledAdmission.stamp;
        row.transferSerial = settledAdmission.serial;
        const auto &previous = completionWitnesses[sample][bank];
        row.savedSame = previous.savedStable && !(Word(driver+0x8a60)&0xffff);
        for (unsigned i=0;i<21;++i)
            row.savedSame &= previous.saved[i] == Word(driver+0x6f10+0xc38+4*i);
        row.savedDrained = drainedSaved.serial == settledAdmission.serial;
    }
}

// A bounded diagnostic for one contact that is waiting on a waking backing 2.
constexpr unsigned CensusFrames = 4, CensusMembers = 8, CensusQueueLimit = 16;
struct CensusSnapshot { u32 address, count, stable, members[CensusQueueLimit]; };
struct CensusFrame {
    u32 stamp, waitDepth, bank, flags, atHandoff, atP3d;
    u32 handoff[CensusQueueLimit], p3d[CensusQueueLimit];
    u32 references, waking, withdrawal, quietA, quietB, lastSlot2;
};
struct CensusMember {
    u32 firstFrame, lastFrame;
    QueueMemberFollow trace;
};
struct QueueCensus {
    u32 contact, generation, count, skipped, members, memberOverflow;
    CensusFrame frames[CensusFrames];
    CensusMember objects[CensusMembers];
};
static_assert(sizeof(QueueCensus) == 462*sizeof(u32), "queue census layout");
static_assert(sizeof(QueueCensus) + sizeof(FirstSourceAudit) <= 7590*sizeof(u32), "wake audit diagnostic budget");
QueueCensus queueCensus{};

bool CensusInScope() {
    return lifecycleActive.load(std::memory_order_relaxed) && queueCensus.contact &&
        queueCensus.generation == detachedGenerations[2] && driver && Word(DriverSlot) == driver;
}

CensusFrame *CensusAt(u32 stamp) {
    if (!CensusInScope() || !queueCensus.count) return nullptr;
    auto &row = queueCensus.frames[queueCensus.count-1];
    return row.stamp == stamp ? &row : nullptr;
}

void TraceCensusWait(u32 stamp, u32 contact) {
    if (!contact || !stamp) return;
    if (!queueCensus.contact && (wakingSources & 4)) {
        queueCensus.contact = contact;
        queueCensus.generation = detachedGenerations[2];
    }
    if (!CensusInScope() || queueCensus.contact != contact || CensusAt(stamp)) return;
    if (queueCensus.count == CensusFrames) { ++queueCensus.skipped; return; }
    auto &row = queueCensus.frames[queueCensus.count++];
    row.stamp = stamp;
    row.waitDepth = Word(driver+0x6bf4);
}

CensusMember *CensusAddress(u32 address, u32 stamp, bool create) {
    if (!address) return nullptr;
    for (unsigned i=queueCensus.members;i>0;--i) {
        auto &object = queueCensus.objects[i-1];
        if (object.trace.address == address && !object.trace.compactedStamp) {
            object.lastFrame = stamp;
            return &object;
        }
    }
    if (!create) return nullptr;
    if (queueCensus.members == CensusMembers) { ++queueCensus.memberOverflow; return nullptr; }
    auto &object = queueCensus.objects[queueCensus.members++];
    object.firstFrame = object.lastFrame = stamp;
    object.trace.address = address;
    return &object;
}

void ReadCensusMembers(CensusSnapshot &out) {
    out = {};
    if (!ReadDeferredQueue(out.address,out.count) || out.count > CensusQueueLimit) return;
    for (u32 i=0;i<out.count;++i) out.members[i] = Word(out.address+4*i);
    for (u32 i=0;i<out.count;++i)
        if (out.members[i] != Word(out.address+4*i)) return;
    out.stable = out.address == Word(driver+0x6bf0) && out.count == Word(driver+0x6bf4);
}

// E5A4D8 has a resource table and a separately retained child. Keep raw identities.



void CensusBinding(QueueEntrySample &sample, const CensusSnapshot &queue, u32 index, u32 &budget) {
    sample.address = queue.members[index];
    TraceQueueObject(sample,budget);
    if (Word(driver+0x6bf0) != queue.address || Word(driver+0x6bf4) != queue.count ||
        Word(queue.address+4*index) != sample.address) sample.bindingCheck = CopyInterrupted;
}

void TraceCensusFrame(bool completed, u32 depth = 0) {
    auto *row = CensusAt(frame.stamp);
    if (!row || (completed ? (row->flags&2) : (row->flags&1))) return;
    CensusSnapshot queue{};
    ReadCensusMembers(queue);
    row->bank = frame.bank;
    if (completed) {
        row->flags |= 2;
        row->atP3d = depth;
        row->references = frame.references;
        row->waking = wakingSources;
        row->withdrawal = savedWithdrawalSlots;
        row->quietA = quiet[0];
        row->quietB = quiet[1];
        row->lastSlot2 = lastReference[2].stamp;
        if (queue.count != depth) queue.stable = 0;
    } else {
        row->flags |= 1;
        row->atHandoff = queue.count;
    }
    if (!queue.stable) return;
    row->flags |= completed ? 8 : 4;
    auto *members = completed ? row->p3d : row->handoff;
    u32 budget = 512;
    for (unsigned i=0;i<queue.count;++i) {
        members[i] = queue.members[i];
        auto *object = CensusAddress(members[i],frame.stamp,true);
        if (!object || completed || object->trace.inspectionStamp) continue;
        CensusBinding(object->trace.inspection,queue,i,budget);
        object->trace.inspectionStamp = frame.stamp;
        object->trace.inspectionSource = 1;

    }
}

void TraceCensusDelete(Point point, const ReplayFrame &call) {
    if (!CensusInScope() || !queueCensus.count) return;
    const u32 stamp = Word(driver+0x6b90);
    if (stamp-queueCensus.frames[queueCensus.count-1].stamp > 1) return;
    const auto &r = call.r;
    if (r[7] != driver || r[5] != driver+0x6bf0 || r[6] != driver+0x6bf4 || r[9] != DeferredThreshold)
        return;
    const u32 stack = reinterpret_cast<u32>(&call+1);
    CensusSnapshot queue{};
    if (point == DeleteCall) {
        auto *object = CensusAddress(r[0],stamp,false);
        if (!object || object->trace.deleteStamp) return;
        ReadCensusMembers(queue);
        if (!queue.stable || r[4] >= queue.count || queue.members[r[4]] != r[0] ||
            !Readable(r[0],8) || Word(r[0]) != r[1] || Word(r[0]+4) != r[2] ||
            (r[1] == CacheTable && (!Readable(r[0],0x1ac) || Word(r[0]+8)))) return;
        auto &trace = object->trace;
        u32 budget = 64;
        QueueEntrySample sample{};
        CensusBinding(sample,queue,r[4],budget);
        if (sample.type != r[1] || sample.bindingCheck == CopyInterrupted) return;
        if (sample.type != CacheTable) sample.useStamp = r[2];
        if (sample.useStamp != r[2]) return;
        trace.destruction = sample;

        trace.deleteStamp = stamp;
        trace.queue = queue.address;
        trace.index = r[4];
        trace.count = queue.count;
        trace.stack = stack;
        return;
    }
    bool haveQueue = false;
    for (unsigned i=0;i<queueCensus.members;++i) {
        auto &object = queueCensus.objects[i];
        auto &trace = object.trace;
        if (trace.deleteStamp != stamp || trace.stack != stack || trace.compactedStamp ||
            (point == DeleteReturn && trace.index != r[4]) || (point == QueueCompacted && !trace.returnStamp)) continue;
        if (!haveQueue) {
            ReadCensusMembers(queue);
            if (!queue.stable) return;
            haveQueue = true;
        }
        if (trace.queue != queue.address) continue;
        if (point == DeleteReturn) {
            if (queue.count == trace.count && queue.members[trace.index] == trace.address)
                trace.returnStamp = stamp;
            continue;
        }
        if (queue.count != r[1] || queue.count >= trace.count) continue;
        bool present = false;
        for (unsigned n=0;n<queue.count;++n) present |= queue.members[n] == trace.address;
        if (!present) {
            trace.compactedStamp = stamp;
            trace.lastAtCompaction = lastReference[2];
            object.lastFrame = stamp;
        }
    }
}

// Correlate a late contact and its fade with existing validated GX receipts.
constexpr unsigned PresentationLimit = 24;
struct LatePresentationFrame {
    u32 stamp, renderStamp, contact, slot, generation, source;
    u32 node, handle, table, references, direct, required, published, acked;
    u32 transferStamp, serial, terminalOrdinal, fadePose, fadeRange;
    u32 terminal[7];
};
static_assert(sizeof(LatePresentationFrame) == 26*sizeof(u32), "presentation trace layout");
// The diagnostic wire exports only the final four of the capped capture.
constexpr u32 PresentationRetained = 4;
LatePresentationFrame presentation[PresentationRetained]{};
u32 presentationContact, presentationCount, presentationOmitted;

LatePresentationFrame *PresentationAt(u32 stamp) {
    const u32 count = std::min(presentationCount,PresentationRetained);
    for (u32 i = 0; i < count; ++i) {
        auto &row = presentation[(presentationCount-1-i)%PresentationRetained];
        if (row.stamp == stamp) return &row;
    }
    return nullptr;
}

LatePresentationFrame *NewPresentation(u32 stamp, u32 renderStamp, u32 contact, u32 slot, u32 source) {
    if (presentationCount == PresentationLimit) { ++presentationOmitted; return nullptr; }
    auto &row = presentation[presentationCount++%PresentationRetained];
    row = {};
    row.stamp = stamp;
    row.renderStamp = renderStamp;
    row.contact = contact;
    row.slot = slot;
    row.generation = detachedGenerations[slot];
    row.source = source;
    return &row;
}

void TracePresentationAdmission() {
    if (!presentationContact || !lifecycleActive.load(std::memory_order_relaxed)) return;
    auto *row = PresentationAt(frame.stamp);
    if (!row) {
        const auto *fade = FadeAt(frame.stamp);
        if (!fade || fade->contact != presentationContact || !(fade->pose&(FadeFresh|FadeReplay)) ||
            (fade->pose>>24) >= SlotCount) return;
        row = NewPresentation(frame.stamp,fade->renderStamp,fade->contact,fade->pose>>24,2);
        if (!row) return;
        row->fadePose = fade->pose;
        row->fadeRange = fade->range;
    }
    if (row->generation != detachedGenerations[row->slot]) return;
    row->node = frame.node;
    row->handle = frame.handle;
    row->table = frame.table;
    row->references = frame.references;
    row->direct = frame.directReferences;
    row->required = frame.required;
    row->terminalOrdinal = frame.submitted-1;
    std::memcpy(row->terminal,frame.ops[row->terminalOrdinal].fields,sizeof(row->terminal));
}

void TracePresentationP3d() {
    if (!presentationContact || !lifecycleActive.load(std::memory_order_relaxed)) return;
    auto *row = PresentationAt(frame.stamp);
    if (!row || row->node != frame.node || row->handle != frame.handle || row->table != frame.table ||
        row->generation != detachedGenerations[row->slot]) return;
    row->published = frame.published;
    row->acked = frame.acked;
}

void TracePresentationTransfer() {
    if (!presentationContact || !lifecycleActive.load(std::memory_order_relaxed)) return;
    auto *row = PresentationAt(frame.stamp);
    if (!row || !row->acked || row->acked != row->required || row->node != settledAdmission.node ||
        row->table != frame.table || row->handle != frame.handle || row->terminal[0] != 3 ||
        row->generation != detachedGenerations[row->slot]) return;
    row->transferStamp = settledAdmission.stamp;
    row->serial = settledAdmission.serial;
}


// Diagnostic ring keyed by the observed GX frame. Never read by retirement decisions.
constexpr unsigned DrawTraceCapacity = 14, DrawTraceWords = 16;
struct DrawTraceRow {
    u32 stamp, render, first, last, state, age, gates, qualification, sources, wake, queueDepth, drift2;
    u32 node, cursor, list, bytes;
};
static_assert(sizeof(DrawTraceRow)==DrawTraceWords*sizeof(u32), "draw trace layout");
DrawTraceRow drawTrace[DrawTraceCapacity]{};
u32 drawTraceTotal, drawTraceLatest, drawTraceDriver;

struct QueueDrawClaim { u32 driver, stamp, slot, generation, count, checks[2]; };
struct QueueDraw {
    u32 stamp, claim, generation, checks[2];
    u32 node, cursor, list, bytes;
};
static_assert(sizeof(QueueDraw)==9*sizeof(u32), "slot-five receipt layout");
QueueDrawClaim queueDrawPending{};
QueueDrawClaim *queueDrawChecking;
constexpr unsigned QueueDrawKeep = 4;
QueueDraw queueDraws[QueueDrawKeep]{};
u32 queueDrawTotals;
struct RendererRefusal {
    u32 driver, claim, observed, generation, detail, depth, budget, visits;
    Reference lastCompleted;
};
static_assert(sizeof(RendererRefusal)==13*sizeof(u32), "renderer refusal layout");
RendererRefusal rendererRefusals[2]{};
u32 rendererAttemptStamp, rendererAttemptInfo;

// The first reuse attempt is followed until its draw completes or the display goes idle.
enum Qd22Phase : unsigned {
    Qd22Begin, Qd22Gap, Qd22ProbeDenied, Qd22ClaimDenied, Qd22RendererFirst, Qd22RendererChange,
    Qd22OldP3d, Qd22Reuse, Qd22Draw, Qd22DrawP3d, Qd22Idle, Qd22Park, Qd22Phases
};
struct Qd22Event {
    u32 sequence, stamp, generation, detail, extra, state, serial;
    Reference gx;
};
struct Qd22Trace {
    u32 driver, first, generation, sequence;
    Qd22Event event[Qd22Phases];
};
Qd22Trace qd22Trace{};
static_assert(sizeof(Qd22Trace)==148*sizeof(u32),"qd22 trace layout");

bool Qd22InSession(u32 stamp, bool afterFade=false) {
    if (!stamp || !driver || Word(DriverSlot)!=driver || (!afterFade && sceneIdle)) return false;
    auto &trace=qd22Trace;
    if (trace.driver!=driver) {
        if (afterFade) return false;
        trace={};
    }
    if (!trace.first) {
        if (afterFade) return false;
        trace.driver=driver;
        trace.first=stamp;
    }
    return s32(stamp-trace.first)>=0;
}

__attribute__((noinline,noclone))
void Qd22Keep(Qd22Phase phase, u32 stamp, u32 generation, u32 detail, u32 extra,
              Reference gx={}, u32 serial=0) {
    auto &trace=qd22Trace;
    auto &row=trace.event[phase];
    constexpr u32 bit=1u<<5;
    const u32 state=u32(bool(qualified&bit)) | (u32(bool(wakingSources&bit))<<1) |
        (u32(bool(savedWithdrawalSlots&bit))<<2) | (u32(bool(pendingIndexedBackings&bit))<<3) |
        (u32(bool(idleBackings&bit))<<4);
    if (phase==Qd22RendererChange) {
        const auto &prior=row.sequence ? row : trace.event[Qd22RendererFirst];
        if (prior.detail==detail && prior.extra==extra && prior.state==state) return;
    } else if (row.sequence) return;
    row={++trace.sequence,stamp,generation,detail,extra,state,serial,gx};
}

bool Qd22Target(u32 stamp, u32 generation) {
    if (!generation || !Qd22InSession(stamp) || qd22Trace.event[Qd22Reuse].sequence) return false;
    if (!qd22Trace.generation) qd22Trace.generation=generation;
    return qd22Trace.generation==generation;
}

__attribute__((noinline,noclone))
void Qd22Renderer(const RendererRefusal &row) {
    if (row.driver!=driver || row.claim!=row.observed || !Qd22Target(row.observed,row.generation)) return;
    Qd22Keep(Qd22RendererFirst,row.observed,row.generation,row.detail,row.depth,row.lastCompleted);
    Qd22Keep(Qd22RendererChange,row.observed,row.generation,row.detail,row.depth,row.lastCompleted);
}

__attribute__((noinline,noclone))
void Qd22Gate(Qd22Phase phase, u32 stamp, u32 code) {
    const u32 generation=detachedGenerations[5];
    if (!Qd22Target(stamp,generation)) return;
    Qd22Keep(phase,stamp,generation,code,0,lastReference[5]);
}

__attribute__((noinline,noclone))
void Qd22DrawEvent(u32 stamp, u32 state, u32 first, u32 last) {
    if (!Qd22InSession(stamp)) return;
    const u32 generation=detachedGenerations[5];
    Qd22Keep(Qd22Begin,stamp,generation,first,last);
    if (state&0x20) Qd22Keep(Qd22Gap,stamp,generation,first,last);
    const auto &reuse=qd22Trace.event[Qd22Reuse];
    if (reuse.sequence && generation==reuse.generation+1 &&
        (state&0x40) && ((state>>12)&7)==5)
        Qd22Keep(Qd22Draw,stamp,generation,first,last);
}

__attribute__((noinline,noclone))
void Qd22P3d(const Reference &receipt, bool saved, u32 serial) {
    if (!qd22Trace.generation || !serial || !Qd22InSession(receipt.stamp)) return;
    const u32 generation=detachedGenerations[5];
    const auto &reuse=qd22Trace.event[Qd22Reuse];
    if (!reuse.sequence && generation==qd22Trace.generation && saved)
        Qd22Keep(Qd22OldP3d,receipt.stamp,generation,receipt.ordinal+1,saved,receipt,serial);
    const auto &draw=qd22Trace.event[Qd22Draw];
    if (draw.sequence && draw.stamp==receipt.stamp && draw.generation==generation)
        Qd22Keep(Qd22DrawP3d,receipt.stamp,generation,receipt.ordinal+1,saved,receipt,serial);
}


__attribute__((noinline,noclone))
void StartRendererAttempt(bool claim) {
    if (!driver || sceneIdle || !lifecycleActive.load(std::memory_order_relaxed)) return;
    rendererAttemptStamp = Word(driver+0x6b90);
    rendererAttemptInfo = u32(claim)<<12;
}

__attribute__((noinline,noclone))
void NoteRendererRefusal(unsigned slot, unsigned stage, u32 reason, bool indexed,
                         u32 depth, u32 budget, u32 visits, u32 roster) {
    if (!rendererAttemptStamp || slot!=5) return;
    const u32 detail = reason | (u32(indexed)<<8) | ((stage ? stage : rendererAttemptInfo&3)<<9) |
        (rendererAttemptInfo&0x1000) | (roster<<16);
    if (depth==~0u) depth = Word(driver+0x6bf4);
    rendererRefusals[0] = {driver,rendererAttemptStamp,Word(driver+0x6b90),detachedGenerations[5],
                           detail,depth,budget,visits,lastReference[5]};
    if (depth>=4 && depth<=16) rendererRefusals[1] = rendererRefusals[0];
    Qd22Renderer(rendererRefusals[0]);
}

void NoteQueueDrawCheck(unsigned depth, bool repeat, unsigned repeats) {
    auto *claim = queueDrawChecking;
    if (claim && claim->count < 2) claim->checks[claim->count++] = depth | (u32(repeat)<<8) | (repeats<<16);
}

__attribute__((noinline,noclone))
void NoteQueueDrawP3d(unsigned slot, const Reference &receipt) {
    if (drawTraceDriver != driver) return;
    for (auto &draw : queueDraws) {
        if (draw.stamp != receipt.stamp || ((draw.checks[0]>>12)&7)!=slot ||
            draw.generation != detachedGenerations[slot]) continue;
        draw.node = receipt.node;
        draw.cursor = receipt.ordinal+1;
        draw.list = receipt.address;
        draw.bytes = receipt.bytes;
        return;
    }
}

void TraceDrawP3d(unsigned slot, const Reference &receipt) {
    auto &row = drawTrace[receipt.stamp % DrawTraceCapacity];
    if (drawTraceDriver != driver || row.stamp != receipt.stamp || !(row.state & 0xc0) ||
        ((row.state >> 12) & 7) != slot) return;
    row.node = receipt.node;
    row.cursor = receipt.ordinal + 1;
    row.list = receipt.address;
    row.bytes = receipt.bytes;
    if ((FullWakeSlots & (1u<<slot)) && (row.state & 0x40)) NoteQueueDrawP3d(slot,receipt);
}


constexpr u32 CompactWakeSlots = (1u<<2) | (1u<<3) | (1u<<4);
static_assert(DamageDisplay::IsFullFrameBacking(0) && DamageDisplay::IsFullFrameBacking(1) &&
              DamageDisplay::IsFullFrameBacking(5), "full wake slots");
static_assert(!DamageDisplay::IsFullFrameBacking(2) && !DamageDisplay::IsFullFrameBacking(3) &&
              !DamageDisplay::IsFullFrameBacking(4), "compact wake slots");

enum CompactQueueFailure : u32 {
    QueueScope = 1, QueueRoster, QueueHeader, QueueLayout, QueueBudget, QueuePacket,
    QueueBinding, QueueWrapper, QueueAlias, QueueChanged
};

struct CompactQueueCheck {
    u32 reason, address, useStamp, original, replay, budget, entry, phase;
};

struct QueueBindingObject { u32 address, header[8]; };
enum QueueHeaderCause : u32 { HeaderOK, HeaderUnreadable, HeaderType, HeaderDestructor, HeaderUseStamp };
struct QueueHeaderRefusal {
    RendererRefusal attempt;
    u32 scan, queue, index, object, type, use, destructor, cause;
};
static_assert(sizeof(QueueHeaderRefusal)==21*sizeof(u32), "queue header refusal layout");
QueueHeaderRefusal queueHeaderRefusal{};
// Two distinct backing-five refusals, followed while their generation is active.
constexpr u32 AlternateType = 0xe5a4d8, AlternateDestructor = 0x6154b4;
constexpr unsigned AlternateEntries = 12, AlternateMembers = 2+AlternateEntries;
struct AlternateBinding {
    u32 entries, count, check, wrapper, physical, bytes;
};
struct AlternateMember {
    u32 address, type, use, identity, seenAfterCompaction;
    AlternateBinding original, replay, atReplay;
    u32 replayFrame, replayCaller, deleteFrame, returnFrame, compactFrame, deleteQueue, deleteIndex, deleteStack;
};
struct AlternateTrace {
    QueueHeaderRefusal origin;
    u32 table, count, heap, child, captured, flags, members, captureEnd;
    Span ranges[2];
    u32 entries[3*AlternateEntries];
    u32 childTable, selectorMask, selectors[4][4];
    Reference latest, savedReplay;
    AlternateMember member[AlternateMembers];
};
static_assert(sizeof(AlternateMember)==31*sizeof(u32), "alternate member layout");
static_assert(sizeof(AlternateTrace)==531*sizeof(u32), "alternate trace layout");
constexpr unsigned AlternateKeep = 2;
AlternateTrace alternateTraces[AlternateKeep]{};
u32 alternateTotal, alternateDriver, alternateLastStamp;

enum AlternateFlags : u32 {
    AlternateHeader = 1, AlternateTable = 2, AlternateTruncated = 4, AlternateStable = 8, AlternateStopped = 16
};
enum AlternateBindingStatus : u32 { AlternateEmpty = 1, AlternateScanned, AlternateOverlap, AlternateIncomplete, AlternateCapped };

__attribute__((noinline,noclone))
void ReadAlternateBinding(AlternateBinding &out, u32 entries, u32 count, u32 &budget) {
    out = {entries,count,AlternateEmpty,0,0,0};
    if (!count) return;
    if (count > budget) {
        out.check = AlternateCapped;
        return;
    }
    budget -= count;
    CacheIncident input{};
    static CacheIncident matches[SlotCount];
    input.entries = entries;
    input.entryCount = count;
    matches[5] = {};
    const auto checked = ScanCacheBindings(input,1u<<5,matches);
    const auto &match = matches[5];
    if (match.output==CopyVertexAlias)
        out = {entries,count,AlternateOverlap,match.wrapper,match.physical,match.bytes};
    else
        out.check = checked.output==CopyNoBindingMatch ? AlternateScanned : AlternateIncomplete;
}

void AddAlternateMember(AlternateTrace &trace, u32 address, u32 &budget) {
    if (!address || trace.members==AlternateMembers) return;
    for (unsigned i=0;i<trace.members;++i) if (trace.member[i].address==address) return;
    auto &member = trace.member[trace.members++];
    member.address = address;
    if (!Readable(address,8)) return;
    member.type = Word(address);
    member.use = Word(address+4);
    member.identity = 1;
    if (member.type==0xe5a6dc || member.type==0xe5a468) {
        auto &binding = member.original;
        binding.wrapper = address;
        if (!WrapperExtent(address,binding.physical,binding.bytes)) binding.check = AlternateIncomplete;
        else binding.check = Overlap(binding.physical,u64(binding.physical)+binding.bytes,1u<<5) ?
            AlternateOverlap : AlternateScanned;
        return;
    }
    if (member.type!=CacheTable || !Readable(address,0x1ac)) return;
    const u32 counts = Word(address+0x1a4);
    const u32 original = Word(address+0x1c), replay = Word(address+0x20);
    ReadAlternateBinding(member.original,original,(counts>>7)&0xfff,budget);
    ReadAlternateBinding(member.replay,replay,(counts>>19)&0xfff,budget);
    if (Word(address)!=member.type || Word(address+4)!=member.use ||
        Word(address+0x1a4)!=counts || Word(address+0x1c)!=original || Word(address+0x20)!=replay)
        member.identity = 2;
}

__attribute__((noinline,noclone))
void StartAlternateTrace(AlternateTrace &trace, u32 stamp, u32 queue, u32 index,
                         const QueueBindingObject &item, const RendererRefusal &attempt) {
    trace.origin = {attempt,stamp,queue,index,item.address,item.header[0],item.header[1],0,HeaderType};
    trace.ranges[0] = vertices[5][0];
    trace.ranges[1] = vertices[5][1];
    trace.latest = attempt.lastCompleted;
    const u32 parent = item.address;
    if (!Readable(parent,0x70) || Word(parent)!=AlternateType || Word(parent+4)!=item.header[1] ||
        Word(AlternateType+4)!=AlternateDestructor) return;
    trace.flags = AlternateHeader;
    trace.count = Word(parent+0x18)&0x1ff;
    trace.table = Word(parent+0x30);
    trace.heap = Word(parent+0x68);
    trace.child = Word(parent+0x6c);
    trace.captured = trace.count < AlternateEntries ? trace.count : AlternateEntries;
    if (trace.count>AlternateEntries) trace.flags |= AlternateTruncated;
    if (!trace.captured || Readable(trace.table,12*trace.captured)) {
        trace.flags |= AlternateTable;
        for (unsigned i=0;i<3*trace.captured;++i) trace.entries[i] = Word(trace.table+4*i);
    } else trace.captured = 0;
    if (trace.child && Readable(trace.child,0x14)) {
        trace.childTable = Word(trace.child+0x10);
        for (unsigned i=0;i<4;++i) {
            auto &row = trace.selectors[i];
            row[0] = Word(parent+0x48+8*i);
            const int index = static_cast<s16>(row[0]);
            if (index<0 || !Readable(trace.childTable,8+4*index)) continue;
            row[1] = Word(trace.childTable+4+4*index);
            if (!Readable(row[1],0x14)) continue;
            row[2] = (Word(row[1]+4)>>2)&0xffff;
            if (row[2]) row[3] = Word(row[1]+0x10);
            if (Word(parent+0x48+8*i)==row[0] && Word(trace.child+0x10)==trace.childTable &&
                Word(trace.childTable+4+4*index)==row[1] && ((Word(row[1]+4)>>2)&0xffff)==row[2] &&
                (!row[2] || Word(row[1]+0x10)==row[3])) trace.selectorMask |= 1u<<i;
        }
    }
    u32 budget = 48;
    AddAlternateMember(trace,parent,budget);
    AddAlternateMember(trace,trace.child,budget);
    for (unsigned i=0;i<trace.captured;++i) {
        const u32 kind = trace.entries[3*i]&15;
        if (kind==2 || kind==3) AddAlternateMember(trace,trace.entries[3*i+1],budget);
    }
    bool stable = Word(parent)==AlternateType && Word(parent+4)==item.header[1] &&
        (Word(parent+0x18)&0x1ff)==trace.count && Word(parent+0x30)==trace.table &&
        Word(parent+0x68)==trace.heap && Word(parent+0x6c)==trace.child;
    if (stable) for (unsigned i=0;i<3*trace.captured;++i) stable &= trace.entries[i]==Word(trace.table+4*i);
    trace.captureEnd = Word(driver+0x6b90);
    if (stable && trace.captureEnd==stamp && Word(driver+0x6bf0)==queue &&
        Word(driver+0x6bf4)==attempt.depth && Word(queue+4*index)==parent) trace.flags |= AlternateStable;
}

bool FollowingAlternate(const AlternateTrace &trace, u32 stamp) {
    const auto &origin = trace.origin;
    return !sceneIdle && (trace.flags&(AlternateStable|AlternateStopped))==AlternateStable &&
        origin.attempt.driver==driver && origin.attempt.generation==detachedGenerations[5] &&
        stamp-origin.scan<=64;
}

void TraceAlternateTextureP3d(unsigned slot, const Reference &receipt);

__attribute__((noinline,noclone))
void TraceAlternateP3d(const Reference &receipt, bool saved) {
    for (auto &trace : alternateTraces) {
        if (!FollowingAlternate(trace,receipt.stamp)) continue;
        trace.latest = receipt;
        if (saved) {
            trace.savedReplay = receipt;
            TraceAlternateTextureP3d(&trace-alternateTraces,receipt);
        }
    }
}

__attribute__((noinline,noclone))
void TraceAlternateQueueEntry(AlternateTrace &trace, Point point, const ReplayFrame &f, u32 stamp) {
    const auto &r = f.r;
    const u32 stack = reinterpret_cast<u32>(&f+1);
    if (point==ReplayAppend) {
        const u32 caller = Word(stack+20);
        if (r[5]!=driver+0xa0 || (caller!=OuterReplayReturn && caller!=0xacfd9c && caller!=0xaed600) ||
            CurrentMapChange()) return;
        for (unsigned i=0;i<trace.members;++i) {
            auto &m = trace.member[i];
            if (m.address!=r[4] || m.type!=CacheTable || m.identity!=1 || m.deleteFrame ||
                !Readable(m.address,0x1ac) || Word(m.address)!=m.type || Word(m.address+4)!=m.use) continue;
            const u32 entries = Word(m.address+0x20), count = (Word(m.address+0x1a4)>>19)&0xfff;
            const u32 used = Word(r[5]+0x38), stream = Word(r[5]+0x34);
            if (!count || count>48 || used>0x10000-count || used+count!=r[0] ||
                !Readable(entries,8*count) || !Readable(stream,8*r[0]) ||
                std::memcmp(reinterpret_cast<const void *>(entries),
                            reinterpret_cast<const void *>(stream+8*used),8*count)) return;
            u32 budget = 48;
            ReadAlternateBinding(m.atReplay,entries,count,budget);
            if (Word(driver+0x6b90)!=stamp || Word(m.address)!=m.type || Word(m.address+4)!=m.use ||
                Word(m.address+0x20)!=entries || ((Word(m.address+0x1a4)>>19)&0xfff)!=count) {
                m.atReplay.check = AlternateIncomplete;
                return;
            }
            m.replayFrame = stamp;
            m.replayCaller = caller;
            return;
        }
        return;
    }
    if (r[7]!=driver || r[5]!=driver+0x6bf0 || r[6]!=driver+0x6bf4 || r[9]!=DeferredThreshold) return;
    u32 queue, count;
    if (point==QueueCompacted) {
        bool pending = false;
        for (unsigned i=0;i<trace.members;++i) {
            const auto &m = trace.member[i];
            pending |= m.returnFrame==stamp && m.deleteStack==stack && !m.compactFrame;
        }
        if (!pending || !ReadDeferredQueue(queue,count) || count!=r[1] || count>32) return;
        const auto presence = [&] {
            u32 mask = 0;
            for (u32 j=0;j<count;++j) {
                const u32 address = Word(queue+4*j);
                for (unsigned i=0;i<trace.members;++i)
                    if (address==trace.member[i].address) mask |= 1u<<i;
            }
            return mask;
        };
        const u32 present = presence();
        if (present!=presence() || Word(driver+0x6bf0)!=queue ||
            Word(driver+0x6bf4)!=count || Word(driver+0x6b90)!=stamp) return;
        for (unsigned i=0;i<trace.members;++i) {
            auto &m = trace.member[i];
            if (present&(1u<<i)) m.seenAfterCompaction = stamp;
            else if (m.returnFrame==stamp && m.deleteStack==stack && m.deleteQueue==queue && !m.compactFrame)
                m.compactFrame = stamp;
        }
        return;
    }
    for (unsigned i=0;i<trace.members;++i) {
        auto &m = trace.member[i];
        if (point==DeleteCall) {
            if (m.address!=r[0] || m.identity!=1 || m.deleteFrame || m.type!=r[1] || m.use!=r[2]) continue;
            if (!ReadDeferredQueue(queue,count) || r[4]>=count || Word(queue+4*r[4])!=m.address ||
                !Readable(m.address,8) || Word(m.address)!=m.type || Word(m.address+4)!=m.use) return;
            m.deleteFrame = stamp;
            m.deleteQueue = queue;
            m.deleteIndex = r[4];
            m.deleteStack = stack;
        } else if (point==DeleteReturn && m.deleteFrame==stamp && m.deleteStack==stack &&
                   m.deleteIndex==r[4] && ReadDeferredQueue(queue,count) && queue==m.deleteQueue &&
                   r[4]<count && Word(queue+4*r[4])==m.address)
            m.returnFrame = stamp;
    }
}


void TraceAlternateQueue(Point point, const ReplayFrame &f) {
    if (!alternateTotal || !driver || sceneIdle || Word(DriverSlot)!=driver) return;
    const u32 stamp = Word(driver+0x6b90);
    for (auto &trace : alternateTraces)
        if (FollowingAlternate(trace,stamp)) TraceAlternateQueueEntry(trace,point,f,stamp);
}

// Each retained refusal has its own command and replacement evidence.
constexpr u32 ChildPacketType = 0xe5b1d0;
constexpr unsigned ChildKeyLimit = 4, ChildSwapLimit = 2;
struct ChildResource {
    u32 pointer, type, use, physical, bytes, flags;
};
struct ChildPacket {
    u32 address, key, header, readable, captured, stable;
    u32 body[3];
    struct Key { u32 tick; ChildResource resource; } keys[ChildKeyLimit];
};
struct ChildSwap {
    u32 beforeStamp, afterStamp, stack, row, key, requested, beforeMeta, afterMeta, flags, packet;
    ChildResource before, after;
};
// Descriptor execution is separate from the existing typed cache replay.
enum ChildDispatchFlags : u32 {
    ChildBound = 1, ChildBefore = 2, ChildAfter = 4, ChildSameFrame = 8, ChildChanged = 16
};
constexpr unsigned ChildDispatchWords = 8;
struct ChildDispatch {
    u32 start, finish, stack, packet, row, target, destination, requested, count, flags;
    u32 before[ChildDispatchWords], after[ChildDispatchWords], tag, key;
};
static_assert(sizeof(ChildDispatch)==28*sizeof(u32), "child dispatch layout");

struct EarlyChildIdentity {
    u32 driver, object, use, generation, table, child, descriptor, first, queue, depth, enqueued, enqueueIndex;
};
static_assert(sizeof(EarlyChildIdentity)==12*sizeof(u32), "early child identity");
struct ChildPacketTrace {
    u32 stamp, endStamp, descriptor, childTable, selector, count, captured, stable, swapCount;
    ChildPacket packets[2];
    ChildSwap swaps[ChildSwapLimit];
    ChildDispatch dispatch[2];
    EarlyChildIdentity early;
};
static_assert(sizeof(ChildPacketTrace)==195*sizeof(u32), "child packet trace layout");
ChildPacketTrace childPacketTraces[AlternateKeep]{};
bool childSwapAttached;
std::atomic<bool> childSwapArmed{false};

ChildResource ReadChildResource(u32 pointer) {
    ChildResource result{pointer,0,0,0,0,0};
    if (!pointer || !Readable(pointer,8)) return result;
    result.type = Word(pointer);
    result.use = Word(pointer+4);
    result.flags = 1;
    if ((result.type==0xe5a6dc || result.type==0xe5a468) &&
        WrapperExtent(pointer,result.physical,result.bytes)) {
        result.flags |= 2;
        if (Overlap(result.physical,u64(result.physical)+result.bytes,1u<<5)) result.flags |= 4;
    }
    return result;
}

__attribute__((noinline,noclone))
void CaptureChildPackets(const AlternateTrace &trace, ChildPacketTrace &out, u32 stamp) {
    if (!FollowingAlternate(trace,stamp) || trace.origin.scan!=stamp ||
        !trace.child || !trace.selectorMask || !Readable(trace.child,0x14) ||
        Word(trace.child)!=ChildPacketType || Word(trace.child+0x10)!=trace.childTable) return;
    const u32 use = Word(trace.child+4);
    unsigned selector = 0;
    while (!(trace.selectorMask&(1u<<selector))) ++selector;
    const u32 *selected = trace.selectors[selector];
    const u32 descriptor = selected[1], count = selected[2];
    const u32 captured = count<2 ? count : 2;
    if (!Readable(descriptor,0x10+4*captured)) return;
    out.stamp = stamp;
    out.descriptor = descriptor;
    out.childTable = trace.childTable;
    out.selector = selector;
    out.count = count;
    out.captured = captured;
    for (unsigned i=0;i<captured;++i) {
        auto &row = out.packets[i];
        const u32 pointer = Word(descriptor+0x10+4*i);
        row.address = pointer;
        if (!Readable(pointer,8)) continue;
        row.key = Word(pointer);
        row.header = Word(pointer+4);
        row.readable = 1;
        const u32 tag = row.header&15;
        const u32 count = row.header>>8;
        if (tag==3) {
            const u32 limit = count<ChildKeyLimit ? count : ChildKeyLimit;
            if (Readable(pointer,8+8*limit)) {
                row.captured = limit;
                for (unsigned j=0;j<limit;++j) {
                    row.keys[j].tick = Word(pointer+8+8*j);
                    row.keys[j].resource = ReadChildResource(Word(pointer+12+8*j));
                }
            }
        } else if (tag<7 && count) {
            const u32 limit = tag==0 || tag==5 ? 2 : 3;
            if (Readable(pointer,8+4*limit)) {
                row.captured = limit;
                for (unsigned j=0;j<limit;++j) row.body[j] = Word(pointer+8+4*j);
            }
        }
        bool stable = Word(descriptor+0x10+4*i)==pointer && Word(pointer)==row.key && Word(pointer+4)==row.header;
        if (tag==3) for (unsigned j=0;j<row.captured;++j)
            stable &= row.keys[j].tick==Word(pointer+8+8*j) && row.keys[j].resource.pointer==Word(pointer+12+8*j);
        else for (unsigned j=0;j<row.captured;++j) stable &= row.body[j]==Word(pointer+8+4*j);
        row.stable = stable;
    }
    out.endStamp = Word(driver+0x6b90);
    const u32 entry = out.childTable+4+4*(selected[0]&0xffff);
    out.stable = out.endStamp==stamp && Word(trace.origin.object)==AlternateType &&
        Word(trace.origin.object+4)==trace.origin.use && Word(trace.origin.object+0x6c)==trace.child &&
        Word(trace.origin.object+0x48+8*selector)==selected[0] &&
        Word(trace.child)==ChildPacketType && Word(trace.child+4)==use &&
        Word(trace.child+0x10)==out.childTable && Readable(entry,4) && Word(entry)==descriptor &&
        ((Word(descriptor+4)>>2)&0xffff)==count;
    if (out.stable) childSwapArmed.store(true,std::memory_order_release);
}

__attribute__((noinline,noclone))
void ObserveChildSwapEntry(const AlternateTrace &trace, ChildPacketTrace &out,
                           const ReplayFrame &f, unsigned point, u32 stamp) {
    if (!trace.members || trace.member[0].deleteFrame) return;
    const auto &r = f.r;
    const u32 stack = reinterpret_cast<u32>(&f+1);
    const bool lookup = point>=2;
    const u32 packet = Word(stack+12);
    if (point&1) {
        for (unsigned i=0;i<out.swapCount;++i) {
            auto &event = out.swaps[i];
            if (event.afterStamp || event.stack!=stack || event.packet!=packet || event.row!=r[4] ||
                event.requested!=r[5] || !Readable(event.row,12)) continue;
            const u32 parent = trace.origin.object;
            if (!Readable(parent,0x70) || Word(parent)!=AlternateType || Word(parent+4)!=trace.origin.use ||
                Word(parent+0x30)!=trace.table || Word(parent+0x6c)!=trace.child ||
                (Word(parent+0x18)&0x1ff)!=trace.count) return;
            event.after = ReadChildResource(Word(event.row+4));
            event.afterMeta = Word(event.row+8);
            event.afterStamp = stamp;
            if (event.beforeStamp==stamp && Word(driver+0x6b90)==stamp) event.flags |= 1;
            if (event.before.pointer!=event.after.pointer || event.beforeMeta!=event.afterMeta) event.flags |= 2;
            return;
        }
        return;
    }
    const u32 parent = trace.origin.object;
    const u32 row = r[4];
    const ChildPacket *matched = nullptr;
    for (unsigned i=0;i<out.captured;++i) {
        const auto &command = out.packets[i];
        if (command.stable && command.address==packet && (command.header&15)==(lookup ? 5 : 3) &&
            (lookup || command.key==r[6]) && Readable(packet,8) && Word(packet)==command.key &&
            Word(packet+4)==command.header) matched = &command;
    }
    if (!matched) return;
    if (r[lookup ? 3 : 12]!=parent || !Readable(parent,0x70) ||
        Word(parent)!=AlternateType || Word(parent+4)!=trace.origin.use ||
        Word(parent+0x30)!=trace.table || Word(parent+0x6c)!=trace.child ||
        (Word(parent+0x18)&0x1ff)!=trace.count || row<trace.table ||
        row-trace.table>=12*trace.count || (row-trace.table)%12 || !Readable(row,12) ||
        (Word(row)&15)!=(lookup ? 2 : 3) || Word(row)>>20!=(matched->key&0xfff)) return;
    unsigned slot = 0;
    while (slot<out.swapCount && out.swaps[slot].packet!=packet) ++slot;
    if (slot==out.swapCount) {
        if (slot==ChildSwapLimit) return;
        ++out.swapCount;
    } else if (!out.swaps[slot].afterStamp || (out.swaps[slot].flags&2)) return;
    auto &event = out.swaps[slot];
    event = {};
    event.beforeStamp = stamp;
    event.stack = stack;
    event.row = row;
    event.key = matched->key;
    event.requested = r[5];
    event.packet = packet;
    event.before = ReadChildResource(Word(row+4));
    event.beforeMeta = Word(row+8);
}

void ObserveChildSwap(const ReplayFrame &f, unsigned point) {
    if (!driver || sceneIdle || Word(DriverSlot)!=driver) return;
    const u32 stamp = Word(driver+0x6b90);
    bool following = false;
    for (unsigned i=0;i<AlternateKeep;++i) {
        const auto &trace = alternateTraces[i];
        auto &child = childPacketTraces[i];
        if (!child.stable || !FollowingAlternate(trace,stamp)) continue;
        following = true;
        ObserveChildSwapEntry(trace,child,f,point,stamp);
    }
    if (!following) childSwapArmed.store(false,std::memory_order_release);
}

bool DispatchRow(u32 table, u32 count, u32 kind, u32 key, u32 &row) {
    if (count>AlternateEntries) count = AlternateEntries;
    if (!count || !Readable(table,12*count)) return false;
    for (unsigned i=0;i<count;++i) {
        const u32 at = table+12*i, field = Word(at);
        if ((field&15)!=kind || field>>20!=(key&0xfff)) continue;
        row = at;
        return true;
    }
    return false;
}

void ResolveChildDispatch(u32 table, u32 rows, u32 packet, u32 key, u32 header,
                          u32 tick, ChildDispatch &event) {
    const u32 tag = header&15;
    if (tag==3) {
        const u32 keys = header>>8;
        if (!keys || keys>ChildKeyLimit || !Readable(packet,8+8*keys) ||
            !DispatchRow(table,rows,3,key,event.row)) return;
        unsigned chosen = 0;
        for (unsigned i=0;i<keys && Word(packet+8+8*i)<=tick;++i) chosen=i;
        event.requested = Word(packet+12+8*chosen);
        event.destination = event.row+4;
        event.count = 2;
    } else {
        if (!(header>>8) || !Readable(packet,12) ||
            !DispatchRow(table,rows,1,key,event.row)) return;
        event.target = Word(packet+8);
        event.requested = Word(event.row+4)&~15u;
        const unsigned bits = (event.target>>10)&3;
        const unsigned width = ((bits+1)/2)*2+((bits&1)^1);
        if (!event.requested || !width) return;
        const unsigned count = width + (tag==6 ? 4*((event.target>>8)&3) : 0);
        const u64 address = u64(event.requested)+4*((event.target>>12)&0x3ff);
        if (count>ChildDispatchWords || address>0xffffffffu) return;
        event.count = count;
        event.destination = u32(address);
    }
    event.flags |= ChildBound;
}

void BeginChildDispatch(u32 table, u32 rows, u32 packet, u32 key, u32 header,
                        u32 tick, u32 stack, u32 stamp, ChildDispatch &event) {
    event.start = stamp;
    event.stack = stack;
    event.packet = packet;
    event.tag = header&15;
    event.key = key;
    ResolveChildDispatch(table,rows,packet,key,header,tick,event);
    if (!(event.flags&ChildBound) || !Readable(event.destination,4*event.count)) return;
    for (unsigned j=0;j<event.count;++j) event.before[j] = Word(event.destination+4*j);
    if (Word(driver+0x6b90)==stamp) event.flags |= ChildBefore;
}

void FinishChildDispatch(u32 table, u32 rows, u32 tag, u32 key, ChildDispatch &event, u32 stamp) {
    event.finish = stamp;
    if (event.start==stamp) event.flags |= ChildSameFrame;
    if (!(event.flags&ChildBefore)) return;
    u32 row = 0;
    if (!DispatchRow(table,rows,tag==3 ? 3 : 1,key,row) || row!=event.row ||
        (tag!=3 && (Word(row+4)&~15u)!=event.requested) || !Readable(event.destination,4*event.count)) return;
    for (unsigned j=0;j<event.count;++j) event.after[j] = Word(event.destination+4*j);
    if (Word(driver+0x6b90)!=stamp) { event.flags &= ~ChildSameFrame; return; }
    event.flags |= ChildAfter;
    if (std::memcmp(event.before,event.after,4*event.count)) event.flags |= ChildChanged;
}

__attribute__((noinline,noclone))
void ObserveChildDispatch(const ReplayFrame &f, bool after) {
    if (!driver || sceneIdle || Word(DriverSlot)!=driver) return;
    const u32 stamp = Word(driver+0x6b90);
    const u32 stack = reinterpret_cast<u32>(&f+1);
    const u32 parent = Word(stack+0x120);
    const auto &r = f.r;
    const u32 index = r[11], descriptor = r[8];
    if (index>=2) return;
    for (unsigned i=0;i<AlternateKeep;++i) {
        const auto &trace = alternateTraces[i];
        auto &child = childPacketTraces[i];
        if (child.early.first || !child.stable || index>=child.captured || child.descriptor!=descriptor ||
            parent!=trace.origin.object || !FollowingAlternate(trace,stamp) ||
            !trace.members || trace.member[0].deleteFrame || !Readable(parent,0x70) ||
            Word(parent)!=AlternateType || Word(parent+4)!=trace.origin.use ||
            Word(parent+0x30)!=trace.table || Word(parent+0x6c)!=trace.child ||
            (Word(parent+0x18)&0x1ff)!=trace.count) continue;
        const auto &packet = child.packets[index];
        auto &event = child.dispatch[index];
        const u32 tag = packet.header&15;
        if (!packet.stable || (tag!=1 && tag!=3 && tag!=6) ||
            !Readable(descriptor,0x14+4*index) || Word(descriptor+0x10+4*index)!=packet.address ||
            !Readable(packet.address,8) || Word(packet.address)!=packet.key ||
            Word(packet.address+4)!=packet.header) continue;
        if (after) {
            if (!event.start || event.finish || event.stack!=stack || event.packet!=packet.address) continue;
            FinishChildDispatch(trace.table,trace.captured,tag,packet.key,event,stamp);
            continue;
        }
        if (event.start || r[0]!=descriptor+4*index) continue;
        BeginChildDispatch(trace.table,trace.captured,packet.address,packet.key,packet.header,
                           r[5],stack,stamp,event);
    }
}

// Pending observations are separate from the two retained refusal records.
constexpr unsigned EarlyKeep = 4;
struct EarlyChildTrace {
    EarlyChildIdentity id;
    ChildDispatch dispatch[2];
    u32 appendSerial;
};
EarlyChildTrace earlyChildren[EarlyKeep]{};
unsigned earlyChildNext;

void ResetAlternateTraces();

void ResetEarlyChildren() {
    std::memset(earlyChildren,0,sizeof(earlyChildren));
    earlyChildNext = 0;
}

EarlyChildTrace *FindEarlyChild(u32 parent, u32 use, u32 stamp) {
    for (auto &entry : earlyChildren) {
        const auto &id = entry.id;
        if (id.driver==driver && id.object==parent && id.use==use &&
            id.generation==detachedGenerations[5] && stamp-id.first<=64) return &entry;
    }
    return nullptr;
}

bool EarlyQueueAbsent(u32 parent, u32 stamp, u32 &queue, u32 &depth) {
    if (!ReadDeferredQueue(queue,depth) || depth>32 || (depth && QueueContains(queue,depth,parent))) return false;
    return Word(driver+0x6bf0)==queue && Word(driver+0x6bf4)==depth &&
        Word(driver+0x6b90)==stamp && (!depth || !QueueContains(queue,depth,parent));
}

__attribute__((noinline,noclone))
void ObserveEarlyChildDispatch(const ReplayFrame &f, bool after) {
    if (!driver || sceneIdle || Word(DriverSlot)!=driver) return;
    const u32 stamp = Word(driver+0x6b90), stack = reinterpret_cast<u32>(&f+1);
    const u32 parent = Word(stack+0x120);
    const auto &r = f.r;
    const u32 index = r[11], descriptor = r[8];
    if (!stamp || index>=2 || !Readable(parent,0x70) || Word(parent)!=AlternateType ||
        !Readable(descriptor,0x14+4*index)) return;
    if (alternateDriver!=driver || (alternateLastStamp && s32(stamp-alternateLastStamp)<0)) {
        if (after) return;
        ResetAlternateTraces();
    }
    const u32 use = Word(parent+4), table = Word(parent+0x30), child = Word(parent+0x6c);
    const u32 packet = Word(descriptor+0x10+4*index);
    if (!Readable(child,0x14) || Word(child)!=ChildPacketType || !Readable(packet,8)) return;
    const u32 key = Word(packet), header = Word(packet+4), tag = header&15;
    if (tag!=1 && tag!=3 && tag!=6) return;
    auto *entry = FindEarlyChild(parent,use,stamp);
    if (entry && (entry->id.child!=child || entry->id.table!=table ||
                  entry->id.descriptor!=descriptor || entry->id.enqueued)) return;
    const u32 count = Word(parent+0x18)&0x1ff;
    if (after) {
        if (!entry) return;
        auto &event = entry->dispatch[index];
        if (!event.start || event.finish || event.stack!=stack || event.packet!=packet ||
            event.key!=key || event.tag!=tag) return;
        FinishChildDispatch(table,count,tag,key,event,stamp);
        return;
    }
    if (r[0]!=descriptor+4*index || (entry && entry->dispatch[index].start)) return;
    u32 queue,depth;
    if (!EarlyQueueAbsent(parent,stamp,queue,depth)) return;
    if (!entry) {
        entry = &earlyChildren[earlyChildNext++%EarlyKeep];
        *entry = {};
        entry->id = {driver,parent,use,detachedGenerations[5],table,child,descriptor,stamp,queue,depth,0,0};
    }
    auto &event = entry->dispatch[index];
    BeginChildDispatch(table,count,packet,key,header,r[5],stack,stamp,event);
}

struct ObservedAppend {
    u32 driver, object, use, generation, table, child, stamp, queue, index, serial;
};
constexpr unsigned AppendKeep = 8;
ObservedAppend observedAppends[AppendKeep]{};
u32 observedAppendNext;

void ResetObservedAppends() {
    std::memset(observedAppends,0,sizeof(observedAppends));
    observedAppendNext = 0;
}

enum PrequeueMatch : u32 {
    NotRetained, Matched, UseChanged, GenerationChanged, ResourcesChanged, TooOld,
    QueueChangedAtRefusal, DifferentAppend, UnstableRefusal,
};
struct PrequeueAssociation {
    u32 commandState, appendState, flags, commandStamp, commandUse, commandGeneration;
    u32 appendStamp, appendUse, appendGeneration, appendTable, appendChild, appendQueue, appendIndex;
};
static_assert(sizeof(PrequeueAssociation)==13*sizeof(u32), "prequeue association layout");
PrequeueAssociation prequeueAssociations[AlternateKeep]{};

__attribute__((noinline,noclone))
void ObserveEarlyAppend(const ReplayFrame &f) {
    const auto &r = f.r;
    const u32 object = r[5];
    if (!driver || sceneIdle || r[4]!=driver || Word(DriverSlot)!=driver ||
        r[0]!=driver+0x6bf4 || !Readable(object,0x70) || Word(object)!=AlternateType) return;
    const u32 stamp = Word(driver+0x6b90);
    u32 queue, count;
    if (!stamp || !ReadDeferredQueue(queue,count) || !count || r[2]!=queue ||
        r[1]!=count-1 || r[3]!=count) return;
    const u32 member = queue+4*r[1];
    if (Word(member)!=object) return;
    const u32 use = Word(object+4), table = Word(object+0x30), child = Word(object+0x6c);
    if (Word(driver+0x6b90)!=stamp || Word(driver+0x6bf0)!=queue ||
        Word(driver+0x6bf4)!=count || Word(member)!=object || Word(object)!=AlternateType ||
        Word(object+4)!=use || Word(object+0x30)!=table || Word(object+0x6c)!=child) return;
    if (alternateDriver!=driver || (alternateLastStamp && s32(stamp-alternateLastStamp)<0))
        ResetAlternateTraces();
    auto &append = observedAppends[observedAppendNext%AppendKeep];
    append = {driver,object,use,detachedGenerations[5],table,child,stamp,queue,r[1],++observedAppendNext};
    auto *entry = FindEarlyChild(object,use,stamp);
    if (!entry || entry->id.enqueued || entry->id.table!=table || entry->id.child!=child) return;
    entry->id.enqueued = stamp;
    entry->id.enqueueIndex = r[1];
    entry->id.queue = queue;
    entry->appendSerial = append.serial;
}

PrequeueMatch CheckAssociation(const AlternateTrace &trace, u32 stamp, u32 observed,
                              u32 use, u32 generation, u32 table, u32 child) {
    if (!(trace.flags&AlternateStable)) return UnstableRefusal;
    if (stamp-observed>64) return TooOld;
    if (use!=trace.origin.use) return UseChanged;
    if (generation!=trace.origin.attempt.generation) return GenerationChanged;
    if (table!=trace.table || child!=trace.child) return ResourcesChanged;
    return Matched;
}

__attribute__((noinline,noclone))
void JoinEarlyChild(const AlternateTrace &trace, ChildPacketTrace &out,
                    PrequeueAssociation &match, u32 stamp) {
    match = {};
    match.flags = (earlyChildNext>EarlyKeep ? 1u : 0u) | (observedAppendNext>AppendKeep ? 2u : 0u);
    const ObservedAppend *append = nullptr;
    for (unsigned i=0; i<AppendKeep && i<observedAppendNext; ++i) {
        const auto &candidate = observedAppends[(observedAppendNext-1-i)%AppendKeep];
        if (candidate.driver!=driver || candidate.object!=trace.origin.object ||
            s32(stamp-candidate.stamp)<0) continue;
        append = &candidate;
        match.appendStamp = candidate.stamp;
        match.appendUse = candidate.use;
        match.appendGeneration = candidate.generation;
        match.appendTable = candidate.table;
        match.appendChild = candidate.child;
        match.appendQueue = candidate.queue;
        match.appendIndex = candidate.index;
        match.appendState = CheckAssociation(trace,stamp,candidate.stamp,candidate.use,
                                            candidate.generation,candidate.table,candidate.child);
        if (match.appendState==Matched && candidate.queue!=trace.origin.queue)
            match.appendState = QueueChangedAtRefusal;
        break;
    }
    for (unsigned i=0; i<EarlyKeep && i<earlyChildNext; ++i) {
        const auto &entry = earlyChildren[(earlyChildNext-1-i)%EarlyKeep];
        const auto &id = entry.id;
        if (id.driver!=driver || id.object!=trace.origin.object || s32(stamp-id.first)<0) continue;
        match.commandStamp = id.first;
        match.commandUse = id.use;
        match.commandGeneration = id.generation;
        match.commandState = CheckAssociation(trace,stamp,id.first,id.use,id.generation,id.table,id.child);
        if (match.commandState!=Matched) return;
        if (append && (match.appendState!=Matched || entry.appendSerial!=append->serial)) {
            match.commandState = DifferentAppend;
            return;
        }
        // A missing append stays missing even when the command's identity fields agree.
        out.early = id;
        if (!append) {
            out.early.enqueued = 0;
            out.early.enqueueIndex = 0;
        }
        std::memcpy(out.dispatch,entry.dispatch,sizeof(out.dispatch));
        return;
    }
}

constexpr u32 AlternateTextureType = 0xe5b0e8;
constexpr u32 TextureHeader = 1, TextureBaseInBacking = 2, TextureChanged = 4;
constexpr u32 TextureScanned = 8, TextureWrite = 16, TextureP3d = 32, TextureBudgetSkipped = 64;
struct AlternateTexture {
    u32 resource, use, tableRow, dimensions, format, address, sizeWord, flags, command;
    Reference publication;
    u32 examinedBytes, examinedLists;
};
static_assert(sizeof(AlternateTexture)==16*sizeof(u32), "alternate texture layout");
AlternateTexture alternateTextures[AlternateKeep]{};

bool CurrentAlternateTexture(const AlternateTexture &t) {
    const u32 p = t.resource;
    return Readable(p,0x68) && Word(p)==AlternateTextureType && Word(p+4)==t.use &&
        Word(p+0x54)==t.dimensions && Word(p+0x60)==t.format &&
        Word(p+0x64)==t.address && Word(p+0x14)==t.sizeWord;
}

void CaptureAlternateTexture(unsigned slot) {
    const auto &trace = alternateTraces[slot];
    const auto &child = childPacketTraces[slot];
    auto &out = alternateTextures[slot];
    out = {};
    if (!(trace.flags&AlternateStable) || !child.stable || Word(AlternateTextureType+4)!=0x61fde0 ||
        Word(0x61edb8)!=0xe5840064) return;
    for (unsigned i=0; i<child.captured; ++i) {
        const auto &packet = child.packets[i];
        if (!packet.stable || (packet.header&15)!=3) continue;
        for (unsigned j=0; j<trace.captured; ++j) {
            if ((trace.entries[3*j]&15)!=3 || trace.entries[3*j]>>20!=(packet.key&0xfff)) continue;
            const u32 p = trace.entries[3*j+1];
            for (unsigned k=0; k<packet.captured; ++k) {
                const auto &r = packet.keys[k].resource;
                if (p!=r.pointer || r.type!=AlternateTextureType || !Readable(p,0x68)) continue;
                AlternateTexture next{p,r.use,trace.table+12*j,Word(p+0x54),Word(p+0x60),
                                      Word(p+0x64),Word(p+0x14),TextureHeader,0,{},0,0};
                if (!CurrentAlternateTexture(next) || Word(next.tableRow+4)!=p ||
                    Word(driver+0x6b90)!=trace.origin.scan) return;
                const u32 physical = next.address<<3;
                if (next.address && next.address<=0x1fffffff)
                    for (const auto &span : trace.ranges)
                        if (physical>=span.begin && physical<span.end) next.flags |= TextureBaseInBacking;
                out = next;
                return;
            }
        }
    }
}

// The optional second walk shares the existing frame byte ceiling.
__attribute__((noinline,noclone))
void TraceAlternateTexturePublication(const Reference &ref, const u32 *snapshot) {
    const u32 words = ref.bytes/4;
    for (unsigned slot=0; slot<AlternateKeep; ++slot) {
        auto &t = alternateTextures[slot];
        if (!t.address || t.address>0x1fffffff || (t.flags&(TextureWrite|TextureChanged)) ||
            !FollowingAlternate(alternateTraces[slot],ref.stamp)) continue;
        if (!CurrentAlternateTexture(t)) { t.flags |= TextureChanged; continue; }
        if (ref.bytes>textureFrameBytes || ref.bytes>0x40000-t.examinedBytes) {
            t.flags |= TextureBudgetSkipped;
            continue;
        }
        textureFrameBytes -= ref.bytes;
        t.examinedBytes += ref.bytes;
        ++t.examinedLists;
        t.flags |= TextureScanned;
        t.publication = ref;
        for (u32 i=0; i+2<=words;) {
            const u32 header = snapshot[i+1], extra = (header>>20)&0x7ff;
            const u32 length = 2+extra+(extra&1);
            const u32 first = header&0xffff, step = header>>31;
            if (length>words-i || first==0x10) break;
            if ((header&0xf0000)==0xf0000 && first<=0x9d && first+step*extra>=0x85)
                for (u32 k=0; k<=extra; ++k) {
                    const u32 reg = first+step*k;
                    const u32 word = i+(k ? k+1 : 0);
                    if ((reg==0x85 || reg==0x95 || reg==0x9d) && snapshot[word]==t.address) {
                        t.flags |= TextureWrite;
                        t.command = (reg<<16)|word;
                        break;
                    }
                }
            if (t.flags&TextureWrite) break;
            i += length;
        }
    }
}

void TraceAlternateTextureP3d(unsigned slot, const Reference &receipt) {
    auto &t = alternateTextures[slot];
    if ((t.flags&TextureWrite) && !std::memcmp(&t.publication,&receipt,sizeof(receipt)))
        t.flags |= TextureP3d;
}

// Included in the qd21 candidate only. This recorder has no retirement outputs.
constexpr unsigned Qd21Owners=4, Qd21Resources=8;
struct Qd21Resource {
    u32 address, type, use, status, words[6];
};
struct Qd21Packet {
    u32 address, key, header, captured, words[8];
};
struct Qd21Object {
    u32 address, use, index, status, table, count, child, childUse, childTable, resources;
    u32 rows[3*AlternateEntries], selectors[4][3];
    Qd21Packet packets[4][2];
    Qd21Resource binding[Qd21Resources];
};
void Qd21Binding(Qd21Object &object, u32 address) {
    if (!address) return;
    for (unsigned i=0; i<object.resources; ++i)
        if (object.binding[i].address==address) return;
    if (object.resources==Qd21Resources) { object.status |= 2; return; }
    auto &row=object.binding[object.resources++];
    row.address=address;
    if (!Readable(address,8)) { object.status |= 4; return; }
    row.type=Word(address);
    row.use=Word(address+4);
    row.status=1;
    const u32 *offsets=nullptr;
    u32 size=0;
    static constexpr u32 texture[]={0x14,0x18,0x20,0x54,0x60,0x64};
    static constexpr u32 material[]={0x50,0x54,0x58,0x5c,0x60,0x64};
    static constexpr u32 cache[]={0x10,0x14,0x1c,0x20,0x1a4,0x1a8};
    if (row.type==AlternateTextureType) { offsets=texture; size=0x68; }
    if (row.type==0xe5a6a8) { offsets=material; size=0x68; }
    if (row.type==CacheTable) { offsets=cache; size=0x1ac; }
    if (row.type==0xe5a6dc || row.type==0xe5a468) {
        if (WrapperExtent(address,row.words[0],row.words[1])) {
            u32 physical=0, bytes=0;
            if (WrapperExtent(address,physical,bytes) && row.words[0]==physical && row.words[1]==bytes)
                row.status=2;
        }
    } else if (offsets && Readable(address,size)) {
        for (unsigned i=0; i<6; ++i) row.words[i]=Word(address+offsets[i]);
        bool stable=true;
        for (unsigned i=0; i<6; ++i) stable &= row.words[i]==Word(address+offsets[i]);
        row.status=stable ? 2 : 3;
    }
    if (row.type!=Word(address) || row.use!=Word(address+4)) row.status=3;
    if (row.status!=2) object.status |= 4;
}

void Qd21Child(Qd21Object &out, unsigned i) {
    auto &selector=out.selectors[i];
    selector[0]=Word(out.address+0x48+8*i);
    const int index=static_cast<s16>(selector[0]);
    if (index<0) return;
    if (!Readable(out.childTable,8+4*index)) { out.status |= 4; return; }
    selector[1]=Word(out.childTable+4+4*index);
    if (!Readable(selector[1],0x14)) { out.status |= 4; return; }
    selector[2]=(Word(selector[1]+4)>>2)&0xffff;
    const unsigned count=selector[2]>2 ? 2 : selector[2];
    if (count!=selector[2]) out.status |= 2;
    if (!Readable(selector[1],0x10+4*count)) { out.status |= 4; return; }
    for (unsigned j=0; j<count; ++j) {
        auto &packet=out.packets[i][j];
        const u32 entry=selector[1]+0x10+4*j;
        packet.address=Word(entry);
        if (!Readable(packet.address,8)) { out.status |= 4; continue; }
        packet.key=Word(packet.address);
        packet.header=Word(packet.address+4);
        const u32 tag=packet.header&15, keys=packet.header>>8;
        if (tag==3 && keys>4) out.status |= 2;
        if (tag>=7) out.status |= 4;
        const u32 words=tag==3 ? 2*(keys>4 ? 4 : keys) :
            tag<7 && keys ? (tag==0 || tag==5 ? 2 : 3) : 0;
        if (!Readable(packet.address,8+4*words)) { out.status |= 4; continue; }
        packet.captured=words;
        for (unsigned k=0; k<words; ++k) packet.words[k]=Word(packet.address+8+4*k);
        if (tag==3)
            for (unsigned k=1; k<words; k+=2) Qd21Binding(out,packet.words[k]);
        for (unsigned k=0; k<words; ++k)
            if (packet.words[k]!=Word(packet.address+8+4*k)) out.status |= 8;
        if (Word(entry)!=packet.address || Word(packet.address)!=packet.key ||
            Word(packet.address+4)!=packet.header) out.status |= 8;
    }
    if (Word(out.address+0x48+8*i)!=selector[0] || Word(out.childTable+4+4*index)!=selector[1] ||
        ((Word(selector[1]+4)>>2)&0xffff)!=selector[2]) out.status |= 8;
}

__attribute__((noinline,noclone))
void Qd21ReadOwner(Qd21Object &out, u32 parent, u32 use, u32 index) {
    out.address=parent;
    out.use=use;
    out.index=index;
    if (!Readable(parent,0x70) || Word(parent)!=AlternateType || Word(parent+4)!=use) {
        out.status=8;
        return;
    }
    out.status=1;
    out.table=Word(parent+0x30);
    out.count=Word(parent+0x18)&0x1ff;
    out.child=Word(parent+0x6c);
    const unsigned count=out.count>AlternateEntries ? AlternateEntries : out.count;
    if (count!=out.count) out.status |= 2;
    if (count && !Readable(out.table,12*count)) out.status |= 4;
    else {
        for (unsigned i=0; i<3*count; ++i) out.rows[i]=Word(out.table+4*i);
        for (unsigned i=0; i<count; ++i) {
            const u32 type=out.rows[3*i]&15;
            if (type==2 || type==3) Qd21Binding(out,out.rows[3*i+1]);
        }
        for (unsigned i=0; i<3*count; ++i)
            if (out.rows[i]!=Word(out.table+4*i)) out.status |= 8;
    }
    if (out.child) {
        if (!Readable(out.child,0x14) || Word(out.child)!=ChildPacketType) out.status |= 4;
        else {
            out.childUse=Word(out.child+4);
            out.childTable=Word(out.child+0x10);
            for (unsigned i=0; i<4; ++i) Qd21Child(out,i);
            if (Word(out.child)!=ChildPacketType || Word(out.child+4)!=out.childUse ||
                Word(out.child+0x10)!=out.childTable) out.status |= 8;
        }
    }
    if (Word(parent)!=AlternateType || Word(parent+4)!=use || Word(parent+0x30)!=out.table ||
        (Word(parent+0x18)&0x1ff)!=out.count || Word(parent+0x6c)!=out.child) out.status |= 8;
}

void ResetAlternateTraces() {
    ResetEarlyChildren();
    ResetObservedAppends();
    std::memset(prequeueAssociations,0,sizeof(prequeueAssociations));
    std::memset(alternateTextures,0,sizeof(alternateTextures));
    std::memset(alternateTraces,0,sizeof(alternateTraces));
    std::memset(childPacketTraces,0,sizeof(childPacketTraces));
    alternateTotal = alternateLastStamp = 0;
    alternateDriver = driver;
    childSwapArmed.store(false,std::memory_order_release);
}

__attribute__((noinline,noclone))
void RetainAlternateRefusal(u32 stamp, u32 queue, u32 index, const QueueBindingObject &item,
                           const RendererRefusal &attempt) {
    if (sceneIdle || !driver || attempt.driver!=driver || !stamp ||
        attempt.claim!=stamp || attempt.observed!=stamp || attempt.generation!=detachedGenerations[5]) return;
    if (alternateDriver!=driver || s32(stamp-alternateLastStamp)<0) ResetAlternateTraces();
    alternateLastStamp = stamp;
    for (const auto &trace : alternateTraces)
        if ((trace.flags&AlternateStable) && trace.origin.object==item.address &&
            trace.origin.use==item.header[1] && trace.origin.attempt.generation==attempt.generation) return;
    const unsigned slot = alternateTotal%AlternateKeep;
    // A repeated unstable observation can be retried rather than using both records.
    const unsigned previous = (alternateTotal-1)%AlternateKeep;
    const bool retry = alternateTotal && !(alternateTraces[previous].flags&AlternateStable) &&
        alternateTraces[previous].origin.object==item.address &&
        alternateTraces[previous].origin.use==item.header[1] &&
        alternateTraces[previous].origin.attempt.generation==attempt.generation;
    const unsigned selected = retry ? previous : slot;
    if (!retry) ++alternateTotal;
    alternateTraces[selected] = {};
    childPacketTraces[selected] = {};
    StartAlternateTrace(alternateTraces[selected],stamp,queue,index,item,attempt);
    CaptureChildPackets(alternateTraces[selected],childPacketTraces[selected],stamp);
    JoinEarlyChild(alternateTraces[selected],childPacketTraces[selected],prequeueAssociations[selected],stamp);
    CaptureAlternateTexture(selected);
}

__attribute__((noinline,noclone))
void NoteQueueHeaderRefusal(u32 stamp, u32 queue, u32 index, const QueueBindingObject &item,
                            u32 destructor, QueueHeaderCause cause) {
    const auto &attempt = rendererRefusals[0];
    if (cause==HeaderType && item.header[0]==AlternateType) {
        if (driver && Word(DriverSlot)==driver && attempt.driver==driver && stamp &&
            attempt.claim==stamp && attempt.observed==stamp &&
            attempt.generation==detachedGenerations[5])
            RetainLaterHeader(stamp,item.address,item.header[1],attempt.generation,savedWithdrawalSlots,
                              attempt.lastCompleted);
        RetainAlternateRefusal(stamp,queue,index,item,attempt);
    }
    const auto &previous = queueHeaderRefusal.attempt;
    // Retain the extended-depth witness across shallower checks in this driver epoch.
    if (attempt.depth<4 && previous.depth>=4 && previous.driver==attempt.driver &&
        s32(attempt.observed-previous.observed)>=0) return;
    queueHeaderRefusal = {attempt,stamp,queue,index,item.address,
                          cause==HeaderUnreadable ? 0 : item.header[0],
                          cause==HeaderUnreadable ? 0 : item.header[1],destructor,cause};
    if (cause==HeaderType && item.header[0]==AlternateType && PerfTrace::Armed())
        PerfTrace::Mh4gPerfStage(5,stamp,attempt.generation,index);
}
#include "queue_budget_diagnostic.inc"
// Included after the existing queue binding readers.
constexpr unsigned Qd25Objects=7, Qd25Caches=3, Qd25Entries=192, Qd25Resources=16;
enum Qd25CaptureStatus : u32 { Qd25Complete=1, Qd25Unreadable, Qd25Capped, Qd25Changed };
struct Qd25Cache {
    u32 address, index, status, first, count, header[8];
};
struct Qd25Binding {
    u32 entry[2], packetTag, binding, wrappers[2][3];
};
struct Qd25Lifetime {
    u32 address, type, use, appended, stream, replayCount, replayStatus;
    u32 deleted, returned, compacted, deleteStack, queue, index, stillPresent;
};
struct Qd25Resource {
    u32 address, type, use, owners, beforeMask, afterMask, before[4], after[4];
};
struct Qd25Roster {
    u32 stamp, driver, generation, queue, captured, status, bindingCount, resourceCount;
    Qd21Object alternate[4];
    Qd25Cache cache[Qd25Caches];
    Qd25Binding bindings[Qd25Entries];
    Qd25Lifetime life[Qd25Objects];
    Qd25Resource resources[Qd25Resources];
};
Qd25Roster qd25Roster{};
static_assert(sizeof(Qd25Roster)==3225*sizeof(u32), "qd25 roster layout");

bool Qd25Current() {
    return qd25Roster.stamp && !sceneIdle && driver && qd25Roster.driver==driver &&
        Word(DriverSlot)==driver && qd25Roster.generation==detachedGenerations[5];
}

void Qd25AddResource(u32 address, u32 type, u32 use, unsigned owner) {
    auto &r=qd25Roster;
    if (!address) return;
    for (unsigned i=0;i<r.resourceCount;++i) {
        auto &row=r.resources[i];
        if (row.address!=address) continue;
        if (row.type!=type || row.use!=use) r.status=Qd25Changed;
        else row.owners |= 1u<<owner;
        return;
    }
    if (r.resourceCount==Qd25Resources) {
        if (r.status==Qd25Complete) r.status=Qd25Capped;
        return;
    }
    r.resources[r.resourceCount++]={address,type,use,1u<<owner,0,0,{},{}};
}

bool Qd25ReadBinding(u32 entry, const u32 (&header)[8], u32 prefix, Qd25Binding &out) {
    QueueDiagnosticEntry input{};
    if (!ReadQueueDiagnosticEntry(entry,header,prefix,input)) return false;
    out.entry[0]=input.entry[0];
    out.entry[1]=input.entry[1];
    out.packetTag=input.packet[0];
    out.binding=input.packet[4];
    for (unsigned k=0;k<2;++k) {
        auto &row=out.wrappers[k];
        row[0]=input.binding[k*4];
        if (!row[0]) continue;
        const auto &words=input.wrappers[k];
        if (!WrapperExtent({words[0],(words[4]>>8)&255,words[5],words[6]},row[1],row[2]))
            return false;
    }
    return true;
}

__attribute__((noinline,noclone))
u32 Qd25ReadCache(Qd25Cache &out, bool compare) {
    auto &r=qd25Roster;
    u32 h[8];
    if (!Readable(out.address,0x1ac)) return Qd25Unreadable;
    ReadQueueBindingHeader(out.address,h);
    if (h[0]!=CacheTable || h[1]!=r.life[out.index].use || Word(CacheTable+4)!=CacheDestructor ||
        !h[3] || h[3]>0x80000 || h[4]!=h[2] || h[5]<=h[2] ||
        ((h[5]-h[2])&7) || !Readable(h[2],h[3])) return Qd25Unreadable;
    const u32 capacity=(h[5]-h[2])/8, original=(h[6]>>7)&0xfff, replay=(h[6]>>19)&0xfff;
    const u32 prefix=16*capacity+4*((capacity+31)/32);
    if (!original || original>capacity || replay>original || capacity>CacheScanLimit ||
        h[7]!=h[5]+8*capacity || prefix>h[3]) return Qd25Unreadable;
    if (!compare) {
        std::memcpy(out.header,h,sizeof(h));
        out.first=r.bindingCount;
        if (original+replay>Qd25Entries-out.first) return Qd25Capped;
    } else if (std::memcmp(h,out.header,sizeof(h))) return Qd25Changed;
    for (unsigned pass=0;pass<2;++pass) {
        for (unsigned j=0;j<(pass ? replay : original);++j) {
            Qd25Binding item{};
            if (!Qd25ReadBinding(h[4+pass]+8*j,h,prefix,item))
                return compare ? Qd25Changed : Qd25Unreadable;
            if (compare) {
                const unsigned index=(pass ? original : 0)+j;
                if (index>=out.count || std::memcmp(&item,&r.bindings[out.first+index],sizeof(item)))
                    return Qd25Changed;
            } else {
                r.bindings[r.bindingCount++]=item;
                ++out.count;
            }
        }
    }
    return Qd25Complete;
}

__attribute__((noinline,noclone))
bool Qd25Capture(const FirstSourceFrame &row) {
    auto &r=qd25Roster;
    const auto &queue=row.queue;
    if (!queue.stable || queue.depth!=Qd25Objects || CurrentMapChange()) return false;
    unsigned a=0,c=0;
    for (unsigned i=0;i<Qd25Objects;++i) {
        for (unsigned j=0;j<i;++j)
            if (queue.members[i][0]==queue.members[j][0]) return false;
        a+=queue.members[i][1]==AlternateType;
        c+=queue.members[i][1]==CacheTable;
    }
    if (a!=Qd21Owners || c!=Qd25Caches) return false;
    r.stamp=row.stamp;
    r.driver=row.driver;
    r.generation=row.owner.generation;
    r.queue=queue.queue;
    r.status=Qd25Complete;
    a=c=0;
    for (unsigned i=0;i<Qd25Objects;++i) {
        const auto &id=queue.members[i];
        auto &life=r.life[i];
        life.address=id[0];
        life.type=id[1];
        life.use=id[2];
        if (life.type==CacheTable) {
            auto &cache=r.cache[c++];
            cache.address=life.address;
            cache.index=i;
            cache.status=Qd25ReadCache(cache,false);
            if (cache.status==Qd25Complete) cache.status=Qd25ReadCache(cache,true);
            if (cache.status!=Qd25Complete && r.status==Qd25Complete) r.status=cache.status;
            continue;
        }
        auto &parent=r.alternate[a];
        Qd21ReadOwner(parent,life.address,life.use,i);
        if (parent.status!=1 && r.status==Qd25Complete)
            r.status=parent.status&8 ? Qd25Changed : parent.status&2 ? Qd25Capped : Qd25Unreadable;
        if (parent.child && parent.status==1)
            Qd25AddResource(parent.child,ChildPacketType,parent.childUse,a);
        for (unsigned j=0;j<parent.resources;++j) {
            const auto &resource=parent.binding[j];
            if (resource.status==2) Qd25AddResource(resource.address,resource.type,resource.use,a);
        }
        ++a;
    }
    for (unsigned i=0;i<Qd25Objects;++i) {
        const auto &life=r.life[i];
        if (Word(r.queue+4*i)!=life.address || !Readable(life.address,8) ||
            Word(life.address)!=life.type || Word(life.address+4)!=life.use) r.status=Qd25Changed;
    }
    r.captured=Word(DriverSlot)==r.driver && Word(driver+0x6b90)==r.stamp &&
        Word(driver+0x6bf0)==r.queue && Word(driver+0x6bf4)==Qd25Objects &&
        detachedGenerations[5]==r.generation && !CurrentMapChange();
    if (!r.captured) r.status=Qd25Changed;
    Qd26Start();
    return true;
}

// The qd25 roster supplies the address and backing generation for each row.
enum Qd26Sample : u32 { Qd26Unreadable=1, Qd26Changed, Qd26Live, Qd26Queued, Qd26Dispatched };
struct Qd26Resource {
    u32 identity[2], initialCount, initialValid;
    u32 append, direct, deleteCall, deleteReturn, removed;
    u32 compactStatus, compactCount;
    u32 p3dStatus, p3dCount, p3dUse;
    u32 bindings[8]; // CPU source, donor, child arrays/count, packed table and auxiliary bindings.
};
struct Qd26Trace {
    u32 compactFrame;
    Reference receipt;
    u32 serial;
    Qd26Resource rows[Qd25Resources];
};
Qd26Trace qd26Trace{};
u32 qd26DeleteStack[Qd25Resources], qd26DeleteIndex[Qd25Resources], qd26DeleteQueue[Qd25Resources];
static_assert(sizeof(Qd26Trace)==359*sizeof(u32), "qd26 resource layout");

bool Qd26Active() {
    return Qd25Current() && qd25Roster.captured && !CurrentMapChange();
}

u32 Qd26Read(unsigned i, bool initial, u32 &count, u32 &use, u32 *bindings=nullptr) {
    const auto &resource=qd25Roster.resources[i];
    auto &row=qd26Trace.rows[i];
    const u32 address=resource.address, type=resource.type;
    const bool texture=type==0xe5b0e8;
    const u32 bytes=texture ? 0x8c : type==ChildPacketType ? 0x14 : 0x68;
    if (!Readable(address,bytes)) return Qd26Unreadable;
    if (Word(address)!=type) return Qd26Changed;
    const auto identity = [&](unsigned k) -> u32 {
        if (texture) return Word(address+(k ? 0x20 : 0x18));
        if (type==ChildPacketType) return k ? 0 : Word(address+0x10);
        return Word(address+(k ? 0x54 : 0x50));
    };
    const u32 id0=identity(0), id1=identity(1), current=Word(address+8), stamp=Word(address+4);
    constexpr u32 offsets[]={0x18,0x30,0x34,0x38,0x3c,0x50,0x84,0x88};
    u32 bound[8]{};
    if (texture && bindings)
        for (unsigned k=0;k<8;++k) bound[k]=Word(address+offsets[k]);
    if (Word(address)!=type || Word(address+8)!=current || Word(address+4)!=stamp ||
        identity(0)!=id0 || identity(1)!=id1 || (initial && stamp!=resource.use) ||
        (!initial && (!row.initialValid || row.identity[0]!=id0 || row.identity[1]!=id1)))
        return Qd26Changed;
    if (texture && bindings) {
        for (unsigned k=0;k<8;++k)
            if (Word(address+offsets[k])!=bound[k]) return Qd26Changed;
        std::memcpy(bindings,bound,sizeof(bound));
    }
    if (initial) {
        row.identity[0]=id0;
        row.identity[1]=id1;
    }
    count=current;
    use=stamp;
    return Qd26Live;
}

__attribute__((noinline,noclone))
void Qd26Start() {
    if (!Qd26Active()) return;
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        auto &row=qd26Trace.rows[i];
        u32 use;
        row.initialValid=Qd26Read(i,true,row.initialCount,use)==Qd26Live;
    }
    if (Word(driver+0x6b90)!=qd25Roster.stamp)
        std::memset(&qd26Trace,0,sizeof(qd26Trace));
}

u32 Qd26SampleResource(unsigned i, u32 &count, u32 &use, u32 *bindings=nullptr) {
    const auto &row=qd26Trace.rows[i];
    if (row.direct || row.deleteCall) return Qd26Dispatched;
    const u32 status=Qd26Read(i,false,count,use,bindings);
    if (status==Qd26Live && row.append) {
        u32 queue,depth;
        const auto address=qd25Roster.resources[i].address;
        if (ReadDeferredQueue(queue,depth) && QueueContains(queue,depth,address) &&
            Word(driver+0x6bf0)==queue && Word(driver+0x6bf4)==depth) return Qd26Queued;
    }
    return status;
}

__attribute__((noinline,noclone))
void Qd26Route(Point point, const ReplayFrame &f) {
    if (!Qd26Active()) return;
    const auto &r=f.r;
    const u32 stamp=Word(driver+0x6b90);
    if (s32(stamp-qd25Roster.stamp)<0) return;
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        const auto &resource=qd25Roster.resources[i];
        auto &row=qd26Trace.rows[i];
        const u32 address=resource.address;
        if (point==DeleteReturn) {
            u32 queue,depth;
            if (row.deleteCall==stamp && qd26DeleteStack[i]==reinterpret_cast<u32>(&f+1) &&
                qd26DeleteIndex[i]==r[4] && ReadDeferredQueue(queue,depth) &&
                queue==qd26DeleteQueue[i] && r[4]<depth && Word(queue+4*r[4])==address)
                row.deleteReturn=stamp;
            continue;
        }
        if (row.direct || row.deleteCall || (point==DeleteCall && !row.append) ||
            r[0]!=address) continue;
        u32 count,use;
        if (Qd26Read(i,false,count,use)!=Qd26Live || count) continue;
        if (point==DirectDelete && !row.append && r[1]==Word(resource.type+4)) {
            row.direct=stamp;
        } else if (point==DeleteCall && r[1]==resource.type && r[2]==use) {
            u32 queue,depth;
            if (!ReadDeferredQueue(queue,depth) || r[4]>=depth || Word(queue+4*r[4])!=address) continue;
            row.deleteCall=stamp;
            qd26DeleteStack[i]=reinterpret_cast<u32>(&f+1);
            qd26DeleteIndex[i]=r[4];
            qd26DeleteQueue[i]=queue;
        }
    }
}

__attribute__((noinline,noclone))
void Qd26Append(const ReplayFrame &f) {
    if (!Qd26Active()) return;
    const auto &r=f.r;
    if (r[4]!=driver || r[0]!=driver+0x6bf4) return;
    u32 queue,depth;
    if (!ReadDeferredQueue(queue,depth) || !depth || r[2]!=queue ||
        r[1]!=depth-1 || r[3]!=depth || Word(queue+4*r[1])!=r[5]) return;
    const u32 stamp=Word(driver+0x6b90);
    if (s32(stamp-qd25Roster.stamp)<0) return;
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        auto &row=qd26Trace.rows[i];
        if (r[5]!=qd25Roster.resources[i].address || row.append || row.direct || row.deleteCall) continue;
        u32 count,use;
        if (Qd26Read(i,false,count,use)==Qd26Live && !count &&
            Word(driver+0x6b90)==stamp && Word(driver+0x6bf0)==queue &&
            Word(driver+0x6bf4)==depth && Word(queue+4*r[1])==r[5]) row.append=stamp;
    }
}

void Qd26Compacted(u32 stamp, u32 queue, u32 depth, u32 stack) {
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        auto &row=qd26Trace.rows[i];
        if (row.removed || row.deleteReturn!=stamp || qd26DeleteQueue[i]!=queue ||
            qd26DeleteStack[i]!=stack) continue;
        bool present=false;
        for (unsigned j=0;j<depth;++j) present |= Word(queue+4*j)==qd25Roster.resources[i].address;
        if (!present && Word(driver+0x6bf0)==queue && Word(driver+0x6bf4)==depth &&
            Word(driver+0x6b90)==stamp) row.removed=stamp;
    }
    if (qd26Trace.compactFrame) return;
    for (const auto &life:qd25Roster.life)
        if (!life.compacted) return;
    qd26Trace.compactFrame=stamp;
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        auto &row=qd26Trace.rows[i];
        u32 use;
        row.compactStatus=Qd26SampleResource(i,row.compactCount,use);
    }
}

__attribute__((noinline,noclone))
void Qd26P3d(unsigned ordinal, u32 serial) {
    const auto &last=qd25Last;
    if (!qd26Trace.compactFrame || !serial || last.serial!=serial ||
        last.receipt.stamp!=frame.stamp || last.receipt.node!=frame.node || last.receipt.ordinal!=ordinal ||
        last.driver!=driver || last.generation!=qd25Roster.generation || !Qd25Current() ||
        s32(frame.stamp-qd26Trace.compactFrame)<0) return;
    const auto clear = [] {
        qd26Trace.receipt={};
        qd26Trace.serial=0;
        for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
            auto &row=qd26Trace.rows[i];
            row.p3dStatus=row.p3dCount=row.p3dUse=0;
            std::memset(row.bindings,0,sizeof(row.bindings));
        }
    };
    clear();
    if (Word(driver+0x6b90)!=frame.stamp || CurrentMapChange()) return;
    for (unsigned i=0;i<qd25Roster.resourceCount;++i) {
        auto &row=qd26Trace.rows[i];
        row.p3dStatus=Qd26SampleResource(i,row.p3dCount,row.p3dUse,row.bindings);
    }
    if (Word(driver+0x6b90)!=frame.stamp || !Qd26Active()) {
        clear();
        return;
    }
    qd26Trace.receipt=last.receipt;
    qd26Trace.serial=serial;
}

void Qd25ResourceBoundary(unsigned index, bool after) {
    auto &r=qd25Roster;
    for (unsigned a=0;a<Qd21Owners;++a) {
        if (r.alternate[a].index!=index) continue;
        for (unsigned j=0;j<r.resourceCount;++j) {
            auto &entry=r.resources[j];
            if (!(entry.owners&(1u<<a))) continue;
            u32 refs,use;
            const u32 status=Qd26SampleResource(j,refs,use);
            if (status!=Qd26Live && status!=Qd26Queued) continue;
            if (after) {
                entry.after[a]=refs;
                entry.afterMask |= 1u<<a;
            } else {
                entry.before[a]=refs;
                entry.beforeMask |= 1u<<a;
            }
        }
        return;
    }
}

__attribute__((noinline,noclone))
void Qd25QueuePoint(Point point, const ReplayFrame &f) {
    if (!Qd25Current() || !qd25Roster.captured) return;
    auto &r=qd25Roster;
    const u32 stamp=Word(driver+0x6b90), stack=reinterpret_cast<u32>(&f+1);
    if (s32(stamp-r.stamp)<0) return;
    const auto &regs=f.r;
    if (point==ReplayAppend) {
        const u32 caller=Word(stack+20);
        if (regs[5]!=driver+0xa0 || (caller!=OuterReplayReturn && caller!=0xacfd9c && caller!=0xaed600) ||
            CurrentMapChange()) return;
        for (auto &cache:r.cache) {
            auto &life=r.life[cache.index];
            if (life.address!=regs[4] || life.deleted || !Readable(life.address,0x1ac) ||
                Word(life.address)!=CacheTable || Word(life.address+4)!=life.use) continue;
            u32 h[8];
            ReadQueueBindingHeader(life.address,h);
            const u32 count=(h[6]>>19)&0xfff, used=Word(regs[5]+0x38), root=Word(regs[5]+0x34);
            if (!count || count>CacheScanLimit || used>0x10000-count || used+count!=regs[0] ||
                !Readable(h[5],8*count) || !Readable(root,8*regs[0]) ||
                std::memcmp(reinterpret_cast<const void *>(h[5]),reinterpret_cast<const void *>(root+8*used),
                            8*count)) return;
            life.appended=stamp;
            life.stream=root+8*used;
            life.replayCount=count;
            // Recheck the captured binding rows only within their own frame.
            life.replayStatus=stamp==r.stamp && cache.status==Qd25Complete ?
                Qd25ReadCache(cache,true) : 0;
            return;
        }
        return;
    }
    if (regs[7]!=driver || regs[5]!=driver+0x6bf0 || regs[6]!=driver+0x6bf4 ||
        regs[9]!=DeferredThreshold) return;
    if (point==DeleteCall || point==DeleteReturn) Qd26Route(point,f);
    u32 queue,count;
    if (point==QueueCompacted) {
        if (!ReadDeferredQueue(queue,count) || count!=regs[1] || count>32) return;
        const auto presence = [&] {
            u32 mask=0;
            for (unsigned i=0;i<count;++i) {
                const u32 address=Word(queue+4*i);
                for (unsigned j=0;j<Qd25Objects;++j)
                    if (address==r.life[j].address) mask |= 1u<<j;
            }
            return mask;
        };
        const u32 present=presence();
        if (present!=presence() || Word(driver+0x6bf0)!=queue ||
            Word(driver+0x6bf4)!=count || Word(driver+0x6b90)!=stamp) return;
        for (unsigned i=0;i<Qd25Objects;++i) {
            auto &life=r.life[i];
            if (life.returned!=stamp || life.deleteStack!=stack || life.queue!=queue || life.compacted) continue;
            if (present&(1u<<i)) life.stillPresent=stamp;
            else life.compacted=stamp;
        }
        if (Qd26Active()) Qd26Compacted(stamp,queue,count,stack);
        return;
    }
    for (unsigned i=0;i<Qd25Objects;++i) {
        auto &life=r.life[i];
        if (point==DeleteCall) {
            if (life.address!=regs[0] || life.type!=regs[1] || life.use!=regs[2] || life.deleted) continue;
            if (!ReadDeferredQueue(queue,count) || regs[4]>=count || Word(queue+4*regs[4])!=life.address ||
                !Readable(life.address,8) || Word(life.address)!=life.type || Word(life.address+4)!=life.use) return;
            life.deleted=stamp;
            life.deleteStack=stack;
            life.queue=queue;
            life.index=regs[4];
            if (life.type==AlternateType) Qd25ResourceBoundary(i,false);
        } else if (point==DeleteReturn && life.deleted==stamp && life.deleteStack==stack &&
                   life.index==regs[4] && ReadDeferredQueue(queue,count) && queue==life.queue &&
                   regs[4]<count && Word(queue+4*regs[4])==life.address) {
            life.returned=stamp;
            if (life.type==AlternateType) Qd25ResourceBoundary(i,true);
        }
    }
}

void Qd25ResetRoster() {
    std::memset(&qd25Roster,0,sizeof(qd25Roster));
    std::memset(&qd26Trace,0,sizeof(qd26Trace));
}


// Count each exactly shared entry once. A replay entry that cannot be matched
// against the already checked original sequence needs its own binding check.
struct QueueBindingProof {
    u32 wrappers[2];
    WrapperFields fields[2];
};
static_assert(sizeof(QueueBindingProof) == 10*sizeof(u32), "exact wrapper inputs");

__attribute__((noinline,noclone))
bool CheckQueueBindings(u32 backing, u32 queue, u32 count, QueueBindingObject *objects, CompactQueueCheck *trace, QueueTraceOrigin origin, bool RepeatBindings = false) {
    CompactQueueCheck current{};
    const u32 stamp = Word(driver+0x6b90);
    u32 examined = 0;
    u32 budget = 128;
    u32 visits = 160;
    const auto reject = [&](CompactQueueFailure reason) {
        if (backing==(1u<<5) && origin==QueueDrawCheck && rendererAttemptStamp)
            NoteRendererRefusal(5,0,reason,rendererAttemptInfo&256,count,budget,RepeatBindings ? visits : ~0u);
        if (reason==QueueBudget && origin!=QueueObserveOnly)
            CaptureQueueBudget(backing,queue,count,stamp,objects,examined,current,origin==QueueTerminalCheck);
        if (trace) {
            current.reason = reason;
            *trace = current;
        }
        return false;
    };
    // A repeat still costs a bounded descriptor visit. Only exact repeated
    // bindings can avoid spending an additional full range check.
    if (RepeatBindings && MapChange(Word(0x010380e8),Word(0x010380ec),Word(0x010621b8)))
        return reject(QueueChanged);
    for (u32 i=0; i<count; ++i) {
        QueueBindingProof previous;
        if (RepeatBindings) previous = {};
        auto &item = objects[i];
        item.address = Word(queue+4*i);
        current = {};
        current.address = item.address;
        current.budget = budget;
        auto headerFailure = HeaderUnreadable;
        u32 destructor = 0;
        const auto &h = item.header;
        if (Readable(item.address,0x1ac)) {
            ReadQueueBindingHeader(item.address,item.header);
            examined=i+1;
            current.useStamp = h[1];
            current.original = (h[6]>>7)&0xfff;
            current.replay = (h[6]>>19)&0xfff;
            headerFailure = HeaderType;
            if (h[0]==CacheTable) {
                destructor = Word(CacheTable+4);
                headerFailure = destructor!=CacheDestructor ? HeaderDestructor : h[1] ? HeaderOK : HeaderUseStamp;
            }
        }
        if (headerFailure!=HeaderOK) {
            const bool rejected = reject(QueueHeader);
            if (backing==(1u<<5) && origin==QueueDrawCheck && rendererAttemptStamp)
                NoteQueueHeaderRefusal(stamp,queue,i,item,destructor,headerFailure);
            return rejected;
        }
        if (!h[3] || h[3]>0x80000 || h[4]!=h[2] || h[5]<=h[2] ||
            ((h[5]-h[2])&7) || !Readable(h[2],h[3])) return reject(QueueLayout);
        const u32 capacity = (h[5]-h[2])/8;
        if (!current.original || current.original>capacity || current.replay>current.original ||
            capacity>CacheScanLimit || h[7]!=h[5]+8*capacity) return reject(QueueLayout);
        const u32 prefix = 16*capacity+4*((capacity+31)/32);
        if (prefix>h[3]) return reject(QueueLayout);
        const auto within = [&](u32 ptr,u32 bytes) {
            return !(ptr&3) && ptr>=h[2]+prefix && bytes<=h[3] && ptr-h[2]<=h[3]-bytes;
        };
        const auto check = [&](u32 entry) {
            current.budget = budget;
            if (RepeatBindings) {
                if (!visits) {
                    current.budget = 0;
                    return reject(QueueBudget);
                }
                --visits;
            } else {
                if (!budget) return reject(QueueBudget);
                --budget;
            }
            const u32 packet = Word(entry+4);
            if (!within(packet,28)) return reject(QueuePacket);
            const u32 tag = (Word(packet)>>24)&15;
            if (tag>1 || (tag==1 && !within(packet,32))) return reject(QueuePacket);
            const u32 binding = Word(packet+16);
            if (!within(binding,28)) return reject(QueueBinding);
            if (RepeatBindings) {
                QueueBindingProof next{};
                next.wrappers[0] = Word(binding);
                next.wrappers[1] = Word(binding+16);
                if (!next.wrappers[0]) return reject(QueueBinding);
                for (unsigned n=0; n<2; ++n)
                    if (next.wrappers[n] && !ReadWrapperFields(next.wrappers[n],next.fields[n]))
                        return reject(QueueWrapper);
                // Each candidate entry has just been validated inside this
                // object's buffer. Never carry a proof to another object or check.
                if (std::memcmp(&next,&previous,sizeof(next)) == 0) return true;
                if (!budget) return reject(QueueBudget);
                --budget;
                for (unsigned n=0; n<2; ++n) {
                    if (!next.wrappers[n]) continue;
                    u32 physical, bytes;
                    if (!WrapperExtent(next.fields[n],physical,bytes)) return reject(QueueWrapper);
                    if (Overlap(physical,u64(physical)+bytes,backing)) return reject(QueueAlias);
                }
                previous = next;
                return true;
            }
            if (!Word(binding)) return reject(QueueBinding);
            for (u32 offset : {0u,16u}) {
                const u32 wrapper = Word(binding+offset);
                if (!wrapper) continue;
                u32 physical, bytes;
                if (!WrapperExtent(wrapper,physical,bytes)) return reject(QueueWrapper);
                if (Overlap(physical,u64(physical)+bytes,backing)) return reject(QueueAlias);
            }
            return true;
        };
        u32 matched = 0;
        for (u32 j=0; j<current.original; ++j) {
            current.entry = j;
            const u32 entry = h[4]+8*j;
            if (!check(entry)) return false;
            if (matched<current.replay && SameEntry(entry,h[5]+8*matched)) ++matched;
        }
        current.phase = 1;
        for (u32 j=matched; j<current.replay; ++j) {
            current.entry = j;
            if (!check(h[5]+8*j)) return false;
        }
    }
    for (u32 i=0; i<count; ++i) {
        const auto &item = objects[i];
        current = {};
        current.address = item.address;
        current.useStamp = item.header[1];
        u32 header[8];
        if (Word(queue+4*i)!=item.address || !Readable(item.address,0x1ac)) return reject(QueueChanged);
        ReadQueueBindingHeader(item.address,header);
        for (unsigned j=0; j<8; ++j) if (header[j]!=item.header[j]) return reject(QueueChanged);
    }
    if (Word(driver+0x6bf0)!=queue || Word(driver+0x6bf4)!=count || Word(driver+0x6b90)!=stamp)
        return reject(QueueChanged);
    if (RepeatBindings && MapChange(Word(0x010380e8),Word(0x010380ec),Word(0x010621b8)))
        return reject(QueueChanged);
    if (queueDrawChecking && origin==QueueDrawCheck)
        NoteQueueDrawCheck(count,RepeatBindings,RepeatBindings ? (160-visits)-(128-budget) : 0);
    return true;
}

// Only the completed-indexed claim path uses this scratch while holding stateLock.
__attribute__((noinline)) bool CheckCompletedIndexedQueue(u32 backing, u32 queue, u32 count, CompactQueueCheck *trace, QueueTraceOrigin origin) {
    static QueueBindingObject objects[FullWakeQueueLimit];
    return CheckQueueBindings(backing,queue,count,objects,trace,origin);
}

bool CompactQueueClear(unsigned slot, CompactQueueCheck *trace, bool completedIndexed, QueueTraceOrigin origin) {
    const bool observed = slot==5 && origin==QueueDrawCheck && rendererAttemptStamp;
    if (observed) {
        ++rendererAttemptInfo;
        if (completedIndexed) rendererAttemptInfo |= 256;
    }
    const u32 initialDepth = Word(driver+0x6bf4);
    if (!initialDepth) {
        if (queueDrawChecking && origin==QueueDrawCheck) NoteQueueDrawCheck(0,false,0);
        return true;
    }
    const auto reject = [&](CompactQueueFailure reason) {
        if (trace) *trace = {reason,0,0,0,0,0,0,0};
        return false;
    };
    if (slot >= SlotCount || !((CompactWakeSlots | FullWakeSlots) & (1u<<slot)) || sceneIdle ||
        !vertices[slot][0].begin || !vertices[slot][1].begin ||
        !disposalAttached.load(std::memory_order_acquire)) {
        if (observed) NoteRendererRefusal(5,0,QueueScope,completedIndexed,initialDepth);
        return reject(QueueScope);
    }
    u32 queue, count, capacity = 0;
    const auto rosterReject = [&](QueueRosterCause cause) {
        if (observed) NoteRendererRefusal(5,0,QueueRoster,completedIndexed,count,~0u,~0u,cause);
        NoteQueueRoster(slot,origin,cause,queue,count,capacity,completedIndexed);
        return reject(QueueRoster);
    };
    const auto roster = ReadDeferredQueueDetail(queue,count,capacity);
    if (roster!=RosterOK) return rosterReject(roster);
    if (!count) return rosterReject(RosterEmptied);
    const u32 backing = 1u<<slot;
    if (count > 3) {
        if (!completedIndexed) return rosterReject(RosterNeedsCompletion);
        if (!(backing & FullWakeSlots)) return rosterReject(RosterBackingClass);
        if (count > FullWakeQueueLimit) return rosterReject(RosterFullLimit);
        return CheckCompletedIndexedQueue(backing,queue,count,trace,origin);
    }
    QueueBindingObject objects[3];
    if (completedIndexed && count==3 && (slot==1 || slot==5) && origin==QueueDrawCheck)
        return CheckQueueBindings(backing,queue,count,objects,trace,origin,true);
    return CheckQueueBindings(backing,queue,count,objects,trace,origin);
}

struct TerminalWake {
    u32 serial, mask, generations[SlotCount];
};
TerminalWake terminalWake{};
u32 terminalWakeCredits[4]{};
enum WakeGate : u32 {
    WakeReceipt, WakeContext, WakeMap, WakeWorker, WakeNodes, WakeSaved, WakeCapture,
    WakeEligibility, WakeQueue, WakeQueueChanged, WakeRecheck, WakeGranted, WakeGateCount
};
struct WakeBankRecord {
    u32 frame, node, serial, lastGate, gateCounts[WakeGateCount];
    u32 queueFrame, queueNode;
    CompactQueueCheck queue;
};
static_assert(sizeof(WakeBankRecord)==26*sizeof(u32), "wake bank record layout");
WakeBankRecord wakeBanks[2]{};

enum BurstGate : u32 {
    BurstNoTail=1, BurstProjection, BurstSelected, BurstRange, BurstBinding, BurstPose, BurstPrefix,
    BurstNoFade, BurstOwner, BurstPrevious, BurstMaterial, BurstNodes, BurstSaved, BurstQueue,
    BurstRecheck, BurstFlush, BurstWritable, BurstSubmit, BurstReturned
};
constexpr unsigned BurstTraceCapacity = 20;
struct BurstTraceRow {
    u32 stamp, gate, slot, generation, previousWrite, tailAddress, tailBytes;
    u32 savedCount, savedList, savedBytes, queueDepth, queueReason, object, objectStamp;
    u32 gxFrame, gxNode, gxTable, required, acked;
    Reference last;
    u32 flags;
};
static_assert(sizeof(BurstTraceRow)==25*sizeof(u32), "burst trace layout");
BurstTraceRow burstTrace[BurstTraceCapacity]{};
u32 burstTraceDriver, burstTraceLatest, burstTraceTotal;

BurstTraceRow *BurstTraceAt(u32 stamp) {
    auto &row = burstTrace[stamp % BurstTraceCapacity];
    return stamp && row.stamp == stamp && burstTraceDriver == driver ? &row : nullptr;
}

extern "C" void NativeBurstTraceStart(u32 renderer, u32 stamp, u32 slot, u32 gate) {
    const Lock lock(stateLock);
    if (sceneIdle || !driver || Word(DriverSlot)!=driver || driver+0xa0!=renderer ||
        Word(driver+0x6b90)!=stamp || !stamp || slot>=SlotCount) return;
    if (burstTraceDriver!=driver || s32(stamp-burstTraceLatest)<0) {
        std::memset(burstTrace,0,sizeof(burstTrace));
        burstTraceTotal = 0;
        burstTraceDriver = driver;
    }
    auto &row = burstTrace[stamp % BurstTraceCapacity];
    if (row.stamp==stamp) return;
    row = {};
    row.stamp = burstTraceLatest = stamp;
    row.gate = gate;
    row.slot = slot;
    ++burstTraceTotal;
}

extern "C" void NativeBurstTraceGate(u32 stamp, u32 gate) {
    const Lock lock(stateLock);
    if (auto *row = BurstTraceAt(stamp)) row->gate = gate;
}

// Runs under stateLock after the existing native display completion receipt.
__attribute__((noinline)) void TraceBurstCompletion() {
    if (sceneIdle) return;
    auto *row = BurstTraceAt(frame.stamp);
    if (!row || !frame.node || !frame.required || frame.published != frame.required ||
        frame.acked != frame.required) return;
    row->gxFrame = frame.stamp;
    row->gxNode = frame.node;
    row->gxTable = frame.table;
    row->required = frame.required;
    row->acked = frame.acked;
    const auto &last = lastReference[row->slot];
    if (last.stamp==frame.stamp && last.node==frame.node) row->last = last;
    row->flags |= 128;
}

extern "C" void NativeBurstFadeTrace(u32 *out) {
    const Lock lock(stateLock);
    out[0] = burstTraceTotal;
    out[1] = burstTraceLatest;
    std::memcpy(out+2,burstTrace,sizeof(burstTrace));
}

void RememberTerminalWake() {
    terminalWake.mask = 0;
    if (sceneIdle || !frame.reset || !frame.drained || frame.bank > 1 ||
        !frame.required || frame.published != frame.required || frame.acked != frame.required) return;
    const u32 mask = frame.closed & (wakingSources | ((CompactWakeSlots | FullWakeSlots) & ~qualified)) & closed & referenced & ~frame.references & ~blocked;
    if (!mask || !settledAdmission.serial) return;
    terminalWake.serial = settledAdmission.serial;
    terminalWake.mask = mask;
    std::memcpy(terminalWake.generations, detachedGenerations, sizeof(detachedGenerations));
}

bool TerminalSavedCurrent(u32 serial) {
    if (drainedSaved.serial == serial && SameDrainedSavedCommands()) return true;
    const u32 saved = driver + 0x7b48;
    for (unsigned i = 0; i < 21; ++i)
        if (Word(saved + 4*i)) return false;
    return true;
}

u32 CompletedBackingsToPark(u32 pending) {
    const u32 serial = settledAdmission.serial;
    if (!serial || submittedDisplay.serial != serial || admissionSerial.load(std::memory_order_acquire) != serial ||
        submittedDisplay.stamp != frame.stamp || submittedDisplay.node != frame.node ||
        submittedDisplay.table != frame.table || settledAdmission.node != frame.node ||
        frame.root || !frame.reset || !frame.drained || !frame.required ||
        frame.published != frame.required || frame.acked != frame.required ||
        !driver || Word(DriverSlot) != driver || CurrentMapChange()) return 0;
    const u32 stamp = Word(driver+0x6b90);
    if (stamp-settledAdmission.stamp > 1 || (Word(driver+0x8a60)&0xffff) ||
        !RetirementContextQuiet() || !BothGxNodesIdle(stamp) || !TerminalSavedCurrent(serial)) return 0;
    const u32 candidates = WatchingSlots() & closed & referenced & mixedSourceBound &
        ~(idleBackings | pending | waitingHandoff | mixedBankDrift);
    u32 parked = 0;
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if ((candidates & bit) && !detachedLeases[i].generation && lastReference[i].node &&
            frame.stamp-lastReference[i].stamp < 0x80000000u && !DetachedMaterialRetains(bit) &&
            SameDetachedBanks(mixedSourceBanks[i])) parked |= bit;
    }
    if (!parked || (Word(driver+0x8a60)&0xffff) || !TerminalSavedCurrent(serial) ||
        !RetirementContextQuiet() || !BothGxNodesIdle(stamp) ||
        admissionSerial.load(std::memory_order_acquire) != serial) return 0;
    return parked;
}

void ParkReadyBackings() {
    if (!sceneIdle) return;
    const u32 pending = liveCopySlots | awaitingCopyGx | cacheFollow | awaitingOwnerSlot |
        pendingReplacements | replacementFollow | pendingDisposals | disposalFollow |
        replayWatch.load(std::memory_order_relaxed) | disposalWatch.load(std::memory_order_relaxed) |
        (unprovedScopes & ~detachedLeasedSlots) | detachedUnknownSource | captureReceipt.touched;
    const u32 eligible = GxWatchingSlots() & qualified & quiet[0] & quiet[1];
    if (glyphCall || captureWindow.renderer || copySlots) {
        ReuseDenied(eligible,true,ReuseRenderer);
        return;
    }
    const u32 before = idleBackings;
    const bool queued = Word(driver+0x6bf4) != 0;
    const u32 candidates = queued ? 0 : eligible & ~(pending | wakingSources);
    for (unsigned slot = 0; slot < SlotCount; ++slot) {
        const u32 bit = 1u << slot;
        if ((candidates & bit) && ReusableLocked(slot,true)) idleBackings |= bit;
    }
    // An immutable backing can park with its wake debt intact.
    const u32 asleep = CompletedBackingsToPark(pending);
    idleBackings |= asleep;
    qualified &= ~asleep;
    quiet[0] &= ~asleep;
    quiet[1] &= ~asleep;
    if ((eligible & ~idleBackings) && !candidates)
        ReuseDenied(eligible & ~idleBackings,true,queued ? ReuseRenderer : ReuseParkPending,pending | wakingSources);
    const u32 parked = idleBackings & ~before;
    if (parked & 4) {
        backing2ParkStamp = Word(driver+0x6b90);
        if (!backing2FirstPark) backing2FirstPark = backing2ParkStamp;
    }
    if (parked) UpdateWatch();
    if ((parked&(1u<<5)) && driver && Qd22InSession(Word(driver+0x6b90),true))
        Qd22Keep(Qd22Park,Word(driver+0x6b90),detachedGenerations[5],idleBackings,
                 watching.load(std::memory_order_relaxed),lastReference[5]);
}

void RecheckTerminalWake() {
    if (!terminalWake.mask) return;
    const u32 serial = terminalWake.serial;
    const auto record = [&](WakeGate gate, const CompactQueueCheck *queue = nullptr) {
        if (sceneIdle || frame.bank>1 || !(terminalWake.mask&CompactWakeSlots)) return;
        auto &row = wakeBanks[frame.bank];
        row.frame = frame.stamp;
        row.node = frame.node;
        row.serial = serial;
        row.lastGate = gate;
        ++row.gateCounts[gate];
        if (queue) {
            row.queueFrame = frame.stamp;
            row.queueNode = frame.node;
            row.queue = *queue;
        }
    };
    if (sceneIdle || serial != admissionSerial.load(std::memory_order_acquire) ||
        serial != settledAdmission.serial || frame.node != settledAdmission.node || frame.root ||
        !driver || Word(DriverSlot) != driver || Word(driver+0x6b90)-settledAdmission.stamp > 1) {
        record(WakeReceipt);
        terminalWake.mask = 0;
        return;
    }
    if (!RetirementContextQuiet()) { record(WakeContext); return; }
    if (CurrentMapChange()) { record(WakeMap); return; }
    ++terminalWakeCredits[0];
    const auto quietWorker = [] { return !(Word(driver+0x8a60)&0xffff); };
    const bool queued = Word(driver+0x6bf4) != 0;
    if (!quietWorker()) { record(WakeWorker); return; }
    if (!BothGxNodesIdle(Word(driver+0x6b90))) { record(WakeNodes); return; }
    if (!TerminalSavedCurrent(serial)) { record(WakeSaved); return; }
    if (glyphCall || captureWindow.renderer || copySlots || frame.bank > 1) { record(WakeCapture); return; }
    // Credit a completed indexed use only on a subsequent, reference-free terminal frame.
    const u32 full = frame.required && frame.published == frame.required && frame.acked == frame.required &&
        submittedDisplay.serial == serial && submittedDisplay.stamp == frame.stamp &&
        submittedDisplay.node == frame.node && submittedDisplay.table == frame.table ? FullWakeSlots : 0;
    const u32 pending = awaitingCopyGx | liveCopySlots | cacheFollow | awaitingOwnerSlot | pendingReplacements |
        replacementFollow | pendingDisposals | disposalFollow | waitingHandoff |
        (pendingIndexedBackings & ~full) | suspendedIndexedBackings | detachedUnknownSource |
        captureReceipt.touched | replayWatch.load(std::memory_order_relaxed) | disposalWatch.load(std::memory_order_relaxed);
    const u32 permitted = (queued ? CompactWakeSlots : wakingSources & ~FullWakeSlots) | full;
    const u32 eligible = terminalWake.mask & permitted & closed & referenced &
        ~(blocked | frame.references | idleBackings | pending | unprovedScopes | mixedBankDrift);
    u32 accepted = 0;
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i, age = frame.stamp-lastReference[i].stamp;
        if ((eligible & bit) && terminalWake.generations[i] == detachedGenerations[i] &&
            !detachedLeases[i].generation && lastReference[i].node && age && age < 0x80000000u &&
            !DetachedMaterialRetains(bit) && (mixedSourceBound & bit) && SameDetachedBanks(mixedSourceBanks[i]))
            accepted |= bit;
    }
    if (!accepted) { record(WakeEligibility); return; }
    CompactQueueCheck queueCheck{};
    if (queued) {
        // Award one slot per proof so earlier roster reads cannot qualify a different slot.
        const u32 candidates = accepted & (wakingSources | ~quiet[frame.bank]);
        accepted = 0;
        if (!candidates) { record(WakeEligibility); return; }
        for (unsigned slot : DamageDisplay::FrameSelectionOrder) {
            const u32 bit = 1u<<slot;
            if ((candidates & bit) && CompactQueueClear(slot,&queueCheck,false,QueueTerminalCheck)) {
                accepted = bit;
                break;
            }
        }
        if (!accepted) { record(WakeQueue,&queueCheck); return; }
    }
    if ((Word(driver+0x6bf4) != 0) != queued) { record(WakeQueueChanged); return; }
    if (!quietWorker() || !TerminalSavedCurrent(serial) || !RetirementContextQuiet() ||
        !BothGxNodesIdle(Word(driver+0x6b90))) { record(WakeRecheck); return; }
    if ((accepted & FullWakeSlots) && serial != admissionSerial.load(std::memory_order_acquire)) {
        record(WakeReceipt);
        return;
    }
    record(WakeGranted);
    // The verified native reset withdrew the old saved list. A new list must be part of this disjoint submission.
    const u32 waking = wakingSources & accepted;
    wakingSources &= ~accepted;
    savedWithdrawalSlots &= ~accepted;
    qualified &= ~waking;
    quiet[0] &= ~waking;
    quiet[1] &= ~waking;
    quiet[frame.bank] |= accepted;
    qualified |= accepted & quiet[0] & quiet[1];
    pendingIndexedBackings &= ~(accepted & qualified & FullWakeSlots);
    terminalWake.mask &= ~accepted;
    ++terminalWakeCredits[1];
    terminalWakeCredits[2] = settledAdmission.stamp;
    terminalWakeCredits[3] = accepted;
    UpdateWatch();
}


void TraceWaitingBank() {
    TraceCensusFrame(false);
    TraceQueueMembers(frame.stamp);
    activeQueueWitness = nullptr;
    if (!queueWaitContact || frame.stamp != queueWaitStamp || frame.bank > 1 ||
        !(frame.closed & 4) || !lifecycleActive.load(std::memory_order_relaxed)) return;
    for (unsigned i=0; i<2; ++i) {
        if (queueTraceContacts[i] && queueTraceContacts[i] != queueWaitContact) continue;
        queueTraceContacts[i] = queueWaitContact;
        auto &row = queueBankSamples[i][frame.bank];
        if (row.stamp) return;
        row.contact = queueWaitContact;
        row.stamp = frame.stamp;
        row.bank = frame.bank;
        row.node = frame.node;
        row.handle = frame.handle;
        row.generation = detachedGenerations[2];
        activeQueueWitness = &completionWitnesses[i][frame.bank];
        activeQueueWitness->stamp = row.stamp;
        activeQueueWitness->generation = row.generation;
        activeQueueWitness->handoffSerial = ++queueWitnessSerial;
        if (!ReadDeferredQueue(row.queue,row.depth) || row.depth > 3) return;
        u32 budget = 96;
        for (u32 j=0; j<row.depth; ++j) row.objects[j].address = Word(row.queue+4*j);
        for (u32 j=0; j<row.depth; ++j) TraceQueueObject(row.objects[j],budget);
        row.stable = SameQueueMembers(row);
        return;
    }
}

void TraceCompletedBank(u32 depth) {
    if (frame.bank > 1 || !lifecycleActive.load(std::memory_order_relaxed)) return;
    TraceFollowingLists();
    TraceQueueMemberP3d();
    TraceCensusFrame(true,depth);
    for (unsigned i=0; i<2; ++i) {
        auto &row = queueBankSamples[i][frame.bank];
        if (!row.stamp || row.completed || row.stamp != frame.stamp || row.node != frame.node ||
            row.handle != frame.handle || row.generation != detachedGenerations[2]) continue;
        row.completed = 1;
        row.endQueue = Word(driver+0x6bf0);
        row.endDepth = depth;
        row.sameMembers = row.stable && row.depth == depth && row.queue == row.endQueue && SameQueueMembers(row);
        row.closedMask = frame.closed;
        row.references = frame.references;
        row.indexed = frame.indexedReferences;
        row.direct = frame.directReferences;
        row.waking = wakingSources;
        row.withdrawal = savedWithdrawalSlots;
        row.quietA = quiet[0];
        row.quietB = quiet[1];
        row.qualifiedMask = qualified;
        row.required = frame.required;
        row.published = frame.published;
        row.acked = frame.acked;
        row.lastSlot2 = lastReference[2];
        const auto &completion = completionWitnesses[i][frame.bank];
        TraceQueueCompletion(completionWitnesses[i][frame.bank],depth);
        SeedQueueMembers(i,frame.bank,completion);
        auto &follow = queueFollow[i][frame.bank];
        follow.stamp = frame.stamp;
        follow.generation = row.generation;
        follow.node = frame.node;
        follow.table = frame.table;
        follow.required = frame.required;
        std::memcpy(follow.terminal,frame.ops[frame.submitted-1].fields,sizeof(follow.terminal));
        if (completion.completed.stable && completion.completed.count == 1)
            follow.survivor = completion.completed.members[0];
    }
}


void Observe(Point point, const ReplayFrame &f, u32 serial) {
    u32 slots = GxWatchingSlots();
    const auto *stack = reinterpret_cast<const u32 *>(&f + 1);
    const auto &r = f.r;
    if (point == ReplayAppend) {
        ObserveReplayAppend(f, stack);
        return;
    }
    if (point >= DirectDelete) {
        ObserveDirectDisposal(point, f, stack);
        return;
    }
    if (point >= DeleteCall) {
        ObserveDisposal(point, f, stack);
        return;
    }
    if (point == CopyDone || point == Copy) {
        const u32 copyCandidates = WatchingSlots();
        if (point == CopyDone || copyCandidates || copySlots) ObserveCopy(point, f, stack, copyCandidates);
        return;
    }
    if (!frame.root && !(slots | (cacheFollow & closed) | awaitingOwnerSlot | replacementFollow | disposalFollow)) return;
    if (Word(DriverSlot) != driver) {
        cacheFollow = 0;
        awaitingOwnerSlot = 0;
        pendingReplacements = 0;
        replacementFollow = 0;
        pendingDisposals = disposalFollow = 0;
        replayWatch.store(0, std::memory_order_release);
        disposalWatch.store(0, std::memory_order_release);
        UpdateWatch();
        Reject(DriverChanged);
        return;
    }
    if (point == Handoff) {
        if (copySlots) {
            pendingCopy.phase = CopyInterrupted;
            HoldCopy(pendingCopy);
            return;
        }
        const u32 stamp = Word(driver + 0x6b90);
        if (r[4] != driver || r[7] != driver + 0xa0 || r[0]) {
            awaitingOwnerSlot = 0;
            pendingReplacements = 0;
            pendingDisposals = 0;
            UpdateWatch();
            Reject(HandoffRegisters);
            return;
        }
        // shortcut: sample the owner slot at the first handoff and follow up to eight stamps after fade.
        for (unsigned i = 0; i < SlotCount; ++i) {
            const u32 bit = 1u << i;
            if (awaitingOwnerSlot & bit) {
                const auto &copy = copyHolds[i];
                if (stamp - copy.stamp <= CacheFollowStamps && Readable(copy.ownerSlot, 4) &&
                    Word(copy.ownerSlot) == copy.cache && Readable(copy.cache, 0x1ac) &&
                    Word(copy.cache) == CacheTable && Word(copy.cache + 0x20) == copy.entries &&
                    ((Word(copy.cache + 0x1a4) >> 19) & 0xfff) == copy.entryCount) {
                    copyObservations[i].ownerSlotFrame = stamp;
                    if (copy.caller == 0x1a5e90 && copy.entryCount && copy.entryCount <= CacheScanLimit &&
                        Readable(copy.entries, 8 * copy.entryCount)) {
                        oldEntryDigests[i] = Digest(copy.entries, 8 * copy.entryCount);
                        replayWatch.fetch_or(bit, std::memory_order_release);
                    }
                }
            }
            if ((cacheFollow & closed & bit) && stamp - followStart[i] > CacheFollowStamps)
                cacheFollow &= ~bit;
            if ((replacementFollow & bit) && stamp - replacements[i].stamp > CacheFollowStamps) {
                replacementFollow &= ~bit;
                pendingReplacements &= ~bit;
            }
            if ((disposalFollow & bit) && stamp - disposals[i].removedStamp > CacheFollowStamps) {
                disposalFollow &= ~bit;
                pendingDisposals &= ~bit;
            }
        }
        awaitingOwnerSlot = 0;
        if ((pendingReplacements | pendingDisposals) && !CurrentMapChange()) {
            if (pendingReplacements) {
                ObserveDeferredPrefix(pendingReplacements);
                ObservePendingGx(stamp, pendingReplacements, false);
            }
            if (pendingDisposals && stamp) {
                for (unsigned i = 0; i < SlotCount; ++i)
                    if (pendingDisposals & (1u << i)) disposals[i].snapshotStamp = stamp;
                ObservePendingGx(stamp, pendingDisposals, true);
            }
        }
        pendingReplacements = 0;
        pendingDisposals = 0;
        UpdateWatch();
        if (!(slots | (cacheFollow & closed) | replacementFollow | disposalFollow)) return;
        if (frame.root) {
            RecordHandoffOverlap(stamp, slots);
            Reject(HandoffOverlap);
            return;
        }
        if (waitingHandoff && drawStamp != stamp) { Reject(FrameStamp); return; }
        const u32 root = Word(driver + 0x6bb4), count = Word(driver + 0x6bb8);
        const u32 node = Word(Context + 0x9c), hud = Word(HudSlot);
        if (!count || count > 0x1000 || root != Word(r[7] + 0x34) || !Readable(root, 8 * count)) {
            Reject(HandoffStream); return;
        }
        if (!Readable(node, 0x44) || !RegistryNode(node, Word(node))) { Reject(HandoffNode); return; }
        if (!Readable(hud, 0x104) || Word(hud + 0xd8) > 1) { Reject(HandoffHud); return; }
#ifdef NATIVE123_WIDE_FRAME
        ParkReadyBackings();
        slots = GxWatchingSlots();
        if (!(slots | (cacheFollow & closed) | replacementFollow | disposalFollow)) return;
#endif
        const u32 candidates = awaitingCopyGx & closed & slots;
        const u32 waking = wakingSources & closed & slots;
        if ((candidates | waking) && !Byte(driver + 0x8a61) && !Word(driver + 0x6bf4) && !CurrentMapChange() &&
            BothGxNodesIdle(stamp)) {
            // Count quiet banks only after both native submission nodes have drained.
            awaitingCopyGx &= ~candidates;
            wakingSources &= ~waking;
            quiet[0] &= ~(candidates | waking);
            quiet[1] &= ~(candidates | waking);
            for (unsigned i = 0; i < SlotCount; ++i) {
                if (!(candidates & (1u << i))) continue;
                ++reuseProgress[i].drains;
                reuseProgress[i].lastDrainStamp = stamp;
            }
        }
        frame = {};
        frame.root = root;
        frame.size = 8 * count;
        frame.stamp = stamp;
        frame.node = node;
        frame.handle = Word(node);
        frame.bank = Word(hud + 0xd8);
        frame.closed = closed & slots;
        if (firstSourceActive || laterHeaderAudit.frames) JoinFirstSourceHandoff();
        TraceWaitingBank();
        frame.afterClose = cacheFollow & closed;
        frame.replacementFollow = replacementFollow;
        frame.disposalFollow = disposalFollow;
        frame.follow = frame.afterClose | frame.replacementFollow | frame.disposalFollow;
        waitingHandoff = 0;
        UpdateWatch();
        return;
    }
    if (point == Admission) {
        const u32 node = r[0];
        if (r[1] != Context || r[2] != 1 || r[4] != driver ||
            (f.lr != 0xbdc760 && f.lr != 0xbde964) || Word(Context + 0x9c) != node ||
            Word(Context + 0xa0) != node || !Readable(node, 0x44) || !RegistryNode(node, Word(node))) {
            Reject(AdmissionIdentity); return;
        }
        const u32 count = Word(node + 0x20);
        // D63930–3C returns without dispatch when the cursor is already at the end.
        if (count <= Limit && count == Word(node + 0x24) && count == Word(node + 0x28)) return;
        if (!frame.root) {
            if (waitingHandoff) Reject(AdmissionBeforeHandoff);
            return;
        }
        if (node != frame.node) { Reject(AdmissionIdentity); return; }
        if (Word(driver + 0x6b90) - frame.stamp > 1) { Reject(FrameStamp); return; }
        if (frame.submitted) { Reject(AdmissionRepeat); return; }
        if (!frame.drained || Byte(driver + 0x8a61)) { Reject(AdmissionBeforeDrain); return; }
        if (Word(driver + 0x6bb4) != frame.root || Word(driver + 0x6bb8) * 8 != frame.size) {
            Reject(AdmissionRoot); return;
        }
        for (unsigned i = 0; i < SlotCount; ++i) {
            if ((slots & (1u << i)) && (!vertices[i][0].begin || !vertices[i][1].begin)) {
                Reject(BackingUnregistered); return;
            }
        }
        if (const u32 changed = CurrentMapChange()) { Reject(changed); return; }
        const PerfTrace::StageTimer measure(PerfTrace::GxAdmission, frame.stamp, serial);
        ListScan scan{};
        scan.firstFailures = firstListFailures;
        if (!ReadAdmission(node, slots, scan, lifecycleActive.load(std::memory_order_relaxed))) {
            SaveListFailure(firstListFailures, slots, scan.at);
            Reject(List);
        } else {
            RememberIndexHolds(scan.uncertain | scan.indexedReferences);
            if (scan.uncertain) {
                frame.closed &= ~scan.uncertain;
                HoldSlots(List, scan.uncertain);
            }
            pendingIndexedBackings |= scan.indexedReferences & ~blocked;
            RecordSubmittedDisplay(f,serial);
            const u32 indexedWake = scan.indexedReferences & FullWakeSlots & ~scan.directReferences;
            if (indexedWake) {
                indexedWakeSerial = serial;
                for (unsigned slot = 0; slot < SlotCount; ++slot)
                    indexedWakeGenerations[slot] = indexedWake & (1u<<slot) ? detachedGenerations[slot] : 0;
            }
            if (firstSourceActive) AdmitFirstSource(serial);
            TracePresentationAdmission();
        }
        return;
    }
    if (!frame.root) {
        // The empty admission can arm native dispatch later. A real submission still needs a handoff.
        if (point == Publish && waitingHandoff && stack[0x3c / 4] == 0xd6b068 && stack[0x2c / 4] == Context)
            Reject(AdmissionBeforeHandoff);
        return;
    }
    const u32 backend = driver + 0x6f10;
    if (point == Reset || point == Drain) {
        const u32 control = driver + 0x8a61;
        const auto require = [&](WorkerCheck check, u32 actual, u32 expected, unsigned detail = 0) {
            if (actual == expected) return true;
            if (slots && !workerTrace.failure) {
                // Preserve the first failure through later draws and holds.
                workerTrace.stamp = frame.stamp;
                workerTrace.failure = check | (point << 8) | (slots << 16) | (detail << 24);
                workerTrace.observed = actual;
                workerTrace.expected = expected;
            }
            Reject(Worker);
            return false;
        };
        if (!require(DriverRegister, r[9], driver) ||
            !require(BackendRegister, r[6], backend) ||
            !require(ControlRegister, r[7], driver + 0x8a00) ||
            !require(ControlStack, stack[0x2c / 4], control) ||
            !require(PublishedRoot, Word(driver + 0x6bb4), frame.root) ||
            !require(PublishedSize, Word(driver + 0x6bb8) * 8, frame.size) ||
            !require(BackendEnd, Word(backend + 8), frame.root + frame.size)) return;
        if (point == Reset) {
            if (!require(ResetRepeated, frame.reset, 0) ||
                !require(ResetInitialized, Byte(control), 0) ||
                !require(ResetCursor, Word(backend + 4), frame.root)) return;
            for (unsigned i = 0; i < 21; ++i)
                if (!require(ResetDescriptor, Word(backend + 0xc38 + 4 * i), 0, i)) return;
            ObserveDetachedBankReset(slots,frame.stamp);
            frame.reset = 1;
            if (slots) ++workerTrace.resets;
        } else {
            const u32 caller = stack[0x6c / 4], cursor = Word(backend + 4), end = Word(backend + 8);
            if (!require(DrainMissingReset, frame.reset != 0, 1) ||
                !require(DrainRepeated, frame.drained, 0) ||
                !require(DrainResult, r[0], 0) ||
                !require(DrainControl, r[1], control) ||
                !require(DrainState, r[8], backend + 0xc00) ||
                !require(DrainInitialized, Byte(control), 1) ||
                !require(DrainDepth, Word(backend + 0xc00), 0) ||
                (cursor != end + 8 && !require(DrainCursor, cursor, end)) ||
                !require(DrainAccounting, Word(backend + 0xc08), Word(backend + 0xc0c)) ||
                (caller != 0xbdbf80 && caller != 0xbdc518 && !require(DrainCaller, caller, 0xbe065c))) return;
            frame.drained = 1;
            CaptureDrainedSavedCommands(backend);
            TraceQueueDrain();
            if (slots) ++workerTrace.drains;
        }
        return;
    }
    if (point == Publish) {
        if (stack[0x3c / 4] != 0xd6b068 || stack[0x2c / 4] != Context) return;
        const u32 node = stack[0x28 / 4];
        if (node != frame.node || !frame.submitted || r[0]) { Reject(Publication); return; }
        const u32 ordinal = Word(node + 0x24), record = stack[0x24 / 4];
        const PerfTrace::StageTimer measure(PerfTrace::GxPublication, frame.stamp,
                                            admissionSerial.load(std::memory_order_relaxed), ordinal + 1);
        if (!OperationMatches(ordinal, record) || (frame.published & (1u << ordinal))) {
            Reject(Publication); return;
        }
        const auto &op = frame.ops[ordinal];
        if ((stack[0] & 255) != 1 || op.fields[1] != stack[1] || op.fields[2] != stack[2] ||
            !PublicationFingerprint(ordinal,op,stack[1],stack[2])) { Reject(Publication); return; }
        for (unsigned i = 0; i < SlotCount; ++i)
            if ((op.references & (1u << i)) && detachedLeases[i].generation && !DetachedPublished(op, stack))
                detachedLeases[i].unresolved = true;
        frame.published |= 1u << ordinal;
        if ((op.references & (1u<<5)) && (op.fields[3]&2) && alternateTotal &&
            (frame.snapshotMask & (1u<<ordinal)))
            TraceAlternateTexturePublication({frame.stamp,frame.node,ordinal,op.fields[1],op.fields[2]},
                                             publicationSources[ordinal]);
        if (firstSourceActive) FirstSourceBoundary(ordinal,false,admissionSerial.load(std::memory_order_relaxed));
        TracePresentationP3d();
        if (pendingIndexCompletions) RecordIndexCompletion(ordinal, IndexPublished);
        TraceLifecycleGx(LifeGx, ordinal, op);
        if (lifecycleActive.load(std::memory_order_relaxed)) TraceFadeGx(false, ordinal, op);
        return;
    }
    if (!frame.submitted || r[4] != frame.node) return;
    if (r[9] != 5) {
        if (Word(r[4] + 0x28) && Word(r[4] + 0x28) <= frame.submitted &&
            (frame.required & (1u << (Word(r[4] + 0x28) - 1)))) Reject(Notification);
        return;
    }
    const u32 cursor = Word(r[4] + 0x28), receiver = Word(Listener), sp = reinterpret_cast<u32>(stack);
    if (!cursor || cursor != r[0] || stack[5] != 0x559c50 || stack[0] != receiver ||
        sp < receiver + 0x78 || sp > receiver + 0x1078 - 0x18 || Word(receiver + 0x24) != 0xd6adb0 ||
        !OperationMatches(cursor - 1, r[8])) { Reject(Notification); return; }
    const u32 bit = 1u << (cursor - 1);
    if (!(frame.published & bit) || (frame.acked & bit) ||
        (frame.required & (bit - 1)) != frame.acked) { Reject(Notification); return; }
    const auto &op = frame.ops[cursor - 1];
    if (!(op.fields[3] & 2)) frame.bytes += op.fields[2];
    if (frame.bytes != Word(frame.node + 0x10)) { Reject(Notification); return; }
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(op.references & bit)) continue;
        const Reference receipt{frame.stamp, frame.node, cursor - 1, op.fields[1], op.fields[2]};
        if (frame.disposalFollow & bit)
            std::memcpy(disposals[i].completedGx, &receipt, sizeof(receipt));
        if (frame.replacementFollow & bit)
            std::memcpy(replacements[i].completedGx, &receipt, sizeof(receipt));
        if (frame.afterClose & bit) postCopyReference[i] = receipt;
        if (!(blocked & bit)) {
            lastReference[i] = receipt;
            DetachedAck(i, op, receipt);
            if (lifecycleActive.load(std::memory_order_relaxed)) {
                TraceDrawP3d(i,receipt);
                if (i==5) Qd22P3d(receipt,op.fields[3]&2,admissionSerial.load(std::memory_order_relaxed));
                NoteQueueBudgetP3d(i,receipt,op,cursor);
                if (i==5 && alternateTotal) TraceAlternateP3d(receipt,op.fields[3]&2);
            }
        }
    }
    frame.acked |= bit;
    const u32 completionSerial=admissionSerial.load(std::memory_order_relaxed);
    if (firstSourceActive) FirstSourceBoundary(cursor-1,true,completionSerial);
    if (laterHeaderAudit.frames) {
        Qd25KeepLast(cursor-1,completionSerial);
        Qd26P3d(cursor-1,completionSerial);
    }
    TracePresentationP3d();
    if (pendingIndexCompletions) RecordIndexCompletion(cursor - 1, IndexP3d);
    TraceLifecycleGx(LifeP3d, cursor - 1, op);
    if (lifecycleActive.load(std::memory_order_relaxed)) TraceFadeGx(true, cursor - 1, op);
    if (frame.acked == frame.required) Complete();
}
}

#define RETIRE_HOOK_IMPL(name, index, original, continuation, replay) \
    extern "C" __attribute__((naked, used)) void RetireContinue##name() { \
        asm volatile(original "\nldr pc, =" #continuation "\n"); \
    } \
    replay(RetireHook##name, index, NativeRetirementPolicy)

#define RETIRE_HOOK(name, index, original, continuation) \
    RETIRE_HOOK_IMPL(name, index, original, continuation, FRAME_REPLAY)

RETIRE_HOOK(Copy, 0, "push {r0-r2, r4-r11, lr}", 0x6154e4)
RETIRE_HOOK(Handoff, 1, "str r0, [r9]", 0xbdbd40)
RETIRE_HOOK(Reset, 2, "ldr r1, [sp, #44]", 0xbe07d0)
RETIRE_HOOK(Drain, 3, "strb r0, [r1]", 0xbe0940)
RETIRE_HOOK(Admission, 4, "bxge lr", 0xd63940)
RETIRE_HOOK(Publish, 5, "add sp, sp, #36", 0x559744)
RETIRE_HOOK(Ack, 6, "ldr r1, [r4, #56]", 0xd6aec0)
RETIRE_HOOK(CopyDone, 7, "mov r0, r4", 0x6162b4)
RETIRE_HOOK(ReplayAppend, 8, "str r0, [r5, #56]", 0x61624c)
RETIRE_HOOK_IMPL(DeleteCall, 9, "ldr r1, [r1, #4]", 0xbdb96c, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(DeleteReturn, 10, "ldr r0, [r5]", 0xbdb974, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(QueueCompacted, 11, "ldrsb r0, [r7, #16]", 0xbdb9c0, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(DirectDelete, 12, "bx r1", 0x622d80, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(DirectOuterReturn, 13, "str r8, [r5, #396]", 0x1a5df0, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(DirectOuterRefreshReturn, 14, "str r8, [r5, #396]", 0x1a5e2c, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(DirectHudReturn, 15, "str r9, [r6, #28]", 0xacfcd8, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(CaptureBegin, 16, "ldr r1, [r0, #56]", 0x5cda64, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(CaptureEnd, 17, "subs r5, r1, r0", 0x5cd61c, FRAME_REPLAY_INTEGER)

RETIRE_HOOK_IMPL(MaterialBegin, 18, "ldr r0, [r7, #0x10]", 0xbcbc04, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialEnd, 19, "str r6, [sp, #4]", 0xbcbd90, FRAME_REPLAY_INTEGER)

#include "native_glyph_hooks.inc"
RETIRE_HOOK_IMPL(MaterialCapture, 22, "mov r0, r4", 0xbcbcb8, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialCopy, 23, "ldr r1, [sp, #4]", 0xbcbd5c, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialLoadBegin, 24, "ldr r0, [r0, #0x10]", 0xbcc5a0, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialLoadEnd, 25, "ldr r0, [r4, #0x7c]", 0xbcc66c, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialDestroy, 26, "push {r4-r11, lr}", 0xbcc704, FRAME_REPLAY_INTEGER)
RETIRE_HOOK_IMPL(MaterialDestroyEnd, 27, "add sp, sp, #36", 0xbccf08, FRAME_REPLAY_INTEGER)

namespace {
struct HookSite { u32 site, expected; void (*enter)(); void (*resume)(); };
const HookSite sites[PointCount] = {
    {0x6154e0, 0xe92d4ff7, RetireHookCopy, RetireContinueCopy},
    {0xbdbd3c, 0xe5890000, RetireHookHandoff, RetireContinueHandoff},
    {0xbe07cc, 0xe59d102c, RetireHookReset, RetireContinueReset},
    {0xbe093c, 0xe5c10000, RetireHookDrain, RetireContinueDrain},
    {0xd6393c, 0xa12fff1e, RetireHookAdmission, RetireContinueAdmission},
    {0x559740, 0xe28dd024, RetireHookPublish, RetireContinuePublish},
    {0xd6aebc, 0xe5941038, RetireHookAck, RetireContinueAck},
    {CacheReturn, 0xe1a00004, RetireHookCopyDone, RetireContinueCopyDone},
    {0x616248, 0xe5850038, RetireHookReplayAppend, RetireContinueReplayAppend},
    {0xbdb968, 0xe5911004, RetireHookDeleteCall, RetireContinueDeleteCall},
    {0xbdb970, 0xe5950000, RetireHookDeleteReturn, RetireContinueDeleteReturn},
    {0xbdb9bc, 0xe1d701d0, RetireHookQueueCompacted, RetireContinueQueueCompacted},
    {0x622d7c, 0xe12fff11, RetireHookDirectDelete, RetireContinueDirectDelete},
    {0x1a5dec, 0xe585818c, RetireHookDirectOuterReturn, RetireContinueDirectOuterReturn},
    {0x1a5e28, 0xe585818c, RetireHookDirectOuterRefreshReturn, RetireContinueDirectOuterRefreshReturn},
    {0xacfcd4, 0xe586901c, RetireHookDirectHudReturn, RetireContinueDirectHudReturn},
    {0x5cda60, 0xe5901038, RetireHookCaptureBegin, RetireContinueCaptureBegin},
    {0x5cd618, 0xe0515000, RetireHookCaptureEnd, RetireContinueCaptureEnd},
    {0xbcbc00, 0xe5970010, RetireHookMaterialBegin, RetireContinueMaterialBegin},
    {0xbcbd8c, 0xe58d6004, RetireHookMaterialEnd, RetireContinueMaterialEnd},
    {0xbe0b28, 0xe5951000, RetireHookGlyphGeometry, RetireContinueGlyphGeometry},
    {0xbe10b4, 0xe2860b03, RetireHookGlyphTransfer, RetireContinueGlyphTransfer},
    {0xbcbcb4, 0xe1a00004, RetireHookMaterialCapture, RetireContinueMaterialCapture},
    {0xbcbd58, 0xe59d1004, RetireHookMaterialCopy, RetireContinueMaterialCopy},
    {0xbcc59c, 0xe5900010, RetireHookMaterialLoadBegin, RetireContinueMaterialLoadBegin},
    {0xbcc668, 0xe594007c, RetireHookMaterialLoadEnd, RetireContinueMaterialLoadEnd},
    {0xbcc700, 0xe92d4ff0, RetireHookMaterialDestroy, RetireContinueMaterialDestroy},
    {0xbccf04, 0xe28dd024, RetireHookMaterialDestroyEnd, RetireContinueMaterialDestroyEnd},
};

bool AttachSites(unsigned first, unsigned end) {
    for (unsigned i = first; i < end; ++i) {
        const auto &site = sites[i];
        for (const auto &other : SharedAdapter::inventory)
            if (site.site == other.site) return false;
        if (!SharedAdapter::NativeWord(site.site, site.expected)) return false;
    }
    for (unsigned i = first; i < end; ++i) {
        const auto &site = sites[i];
        if (SharedAdapter::AttachReplay(hooks[i], site.site, site.expected, reinterpret_cast<u32>(site.enter)) &&
            CTRPluginFramework::Process::Read32(site.site, installed[i]) && (installed[i] >> 24) == 0xea)
            continue;
        for (unsigned j = first; j <= i; ++j) {
            if (hooks[j].IsEnabled()) hooks[j].Disable();
            installed[j] = 0;
        }
        return false;
    }
    return true;
}
}

extern "C" __attribute__((naked, used)) void ChildSwapBeforeContinue() {
    asm volatile("ldr r0, [r4, #4]\nldr pc, =0x6200a8\n");
}
extern "C" __attribute__((naked, used)) void ChildSwapAfterContinue() {
    asm volatile("mov r0, #1\nldr pc, =0x620118\n");
}
extern "C" __attribute__((naked, used)) void ChildLookupBeforeContinue() {
    asm volatile("cmp r0, r5\nldr pc, =0x62259c\n");
}
extern "C" __attribute__((naked, used)) void ChildLookupAfterContinue() {
    asm volatile("pop {r4-r8, pc}\n");
}
extern "C" void NativeChildSwapPolicy(ReplayFrame *frame, unsigned point) {
    static void (*const resume[])() = {
        ChildSwapBeforeContinue, ChildSwapAfterContinue, ChildLookupBeforeContinue, ChildLookupAfterContinue
    };
    frame->next = reinterpret_cast<u32>(resume[point]);
    if (!lifecycleActive.load(std::memory_order_relaxed) ||
        !childSwapArmed.load(std::memory_order_acquire)) return;
    // Match the native descriptor dispatch before acquiring the diagnostic lock.
    if (Word(reinterpret_cast<u32>(frame+1)+20)!=(point>=2 ? 0x6204ac : 0x620cb8)) return;
    const Lock lock(stateLock);
    if (childSwapAttached) ObserveChildSwap(*frame,point);
}
FRAME_REPLAY(ChildSwapBefore, 0, NativeChildSwapPolicy)
FRAME_REPLAY(ChildSwapAfter, 1, NativeChildSwapPolicy)
FRAME_REPLAY(ChildLookupBefore, 2, NativeChildSwapPolicy)
FRAME_REPLAY(ChildLookupAfter, 3, NativeChildSwapPolicy)

extern "C" __attribute__((naked, used)) void ChildDispatchBeforeContinue() {
    asm volatile("ldr r7, [r0, #0x10]\nldr pc, =0x62042c\n");
}
extern "C" __attribute__((naked, used)) void ChildDispatchAfterContinue() {
    asm volatile("ldr r0, [sp, #0xbc]\nldr pc, =0x6214bc\n");
}
extern "C" void NativeChildDispatchPolicy(ReplayFrame *frame, unsigned after) {
    frame->next = reinterpret_cast<u32>(after ? ChildDispatchAfterContinue : ChildDispatchBeforeContinue);
    if (!lifecycleActive.load(std::memory_order_relaxed)) return;
    const u32 parent = Word(reinterpret_cast<u32>(frame+1)+0x120);
    if (parent<0x08000000 || parent>=0x38000000 || (parent&3) || Word(parent)!=AlternateType) return;
    if (LightLock_TryLock(&stateLock)) return;
    if (childSwapAttached) {
        ObserveEarlyChildDispatch(*frame,after!=0);
        if (childSwapArmed.load(std::memory_order_acquire)) ObserveChildDispatch(*frame,after!=0);
    }
    LightLock_Unlock(&stateLock);
}
FRAME_REPLAY(ChildDispatchBefore, 0, NativeChildDispatchPolicy)
FRAME_REPLAY(ChildDispatchAfter, 1, NativeChildDispatchPolicy)

extern "C" __attribute__((naked, used)) void EarlyAppendContinue() {
    asm volatile("ldrsb r0, [r4, #0x10]\nldr pc, =0xbdf4c4\n");
}
extern "C" void NativeEarlyAppendPolicy(ReplayFrame *frame, unsigned) {
    frame->next = reinterpret_cast<u32>(EarlyAppendContinue);
    if (!lifecycleActive.load(std::memory_order_relaxed) || LightLock_TryLock(&stateLock)) return;
    if (childSwapAttached) {
        ObserveEarlyAppend(*frame);
        if (qd25Roster.stamp) Qd26Append(*frame);
    }
    LightLock_Unlock(&stateLock);
}
FRAME_REPLAY_INTEGER(EarlyAppend, 0, NativeEarlyAppendPolicy)

namespace {
Hook childSwapHooks[7];

void DetachChildSwap() {
    for (auto &hook : childSwapHooks) if (hook.IsEnabled()) hook.Disable();
    childSwapAttached = false;
}

void AttachChildSwap() {
    struct Site { u32 address, original; void (*entry)(); };
    const Site sites[] = {
        {0x6200a4,0xe5940004,ChildSwapBefore}, {0x620114,0xe3a00001,ChildSwapAfter},
        {0x622598,0xe1500005,ChildLookupBefore}, {0x6225f0,0xe8bd81f0,ChildLookupAfter},
        {0x620428,0xe5907010,ChildDispatchBefore}, {0x6214b8,0xe59d00bc,ChildDispatchAfter},
        {0xbdf4c0,0xe1d401d0,EarlyAppend},
    };
    for (const auto &other : SharedAdapter::inventory)
        for (const auto &site : sites) if (other.site==site.address) return;
    if (!SharedAdapter::NativeWord(AlternateType+0x54,0x620050) ||
        !SharedAdapter::NativeWord(AlternateType+0x40,0x622534) ||
        !SharedAdapter::NativeWord(0x620054,0xe92d41f0) ||
        !SharedAdapter::NativeWord(0x620cb4,0xe12fff33) ||
        !SharedAdapter::NativeWord(0x622534,0xe92d41f0) ||
        !SharedAdapter::NativeWord(0x6204a8,0xe12fff33) ||
        !SharedAdapter::NativeWord(0x6200ac,0x0a000018) ||
        !SharedAdapter::NativeWord(0x6200fc,0xe5845004) || !SharedAdapter::NativeWord(0x620110,0xe5840008) ||
        !SharedAdapter::NativeWord(0x620118,0xe8bd81f0) || !SharedAdapter::NativeWord(0x62259c,0x0a000013) ||
        !SharedAdapter::NativeWord(0x6225ec,0xe5845004) ||
        !SharedAdapter::NativeWord(0x620424,0xe088010b) ||
        !SharedAdapter::NativeWord(0x62042c,0xe5970004) ||
        !SharedAdapter::NativeWord(0x6214bc,0xe28bb001) ||
        !SharedAdapter::NativeWord(AlternateType+0x4c,0x614ad0) ||
        !SharedAdapter::NativeWord(AlternateType+0x50,0x62264c) ||
        !SharedAdapter::NativeWord(0xcddf74,0xe3550001) ||
        !SharedAdapter::NativeWord(0xcddf88,0xe3c0000f) ||
        !SharedAdapter::NativeWord(0x622d68,0xea16f1c3) ||
        !SharedAdapter::NativeWord(0xbdf4b8,0xe5803000) ||
        !SharedAdapter::NativeWord(0xbdf4bc,0xe7825101)) return;
    for (const auto &site : sites)
        if (!SharedAdapter::NativeWord(site.address,site.original)) return;
    for (unsigned i=0;i<sizeof(sites)/sizeof(sites[0]);++i) {
        const auto &site = sites[i];
        if (!SharedAdapter::AttachReplay(childSwapHooks[i],site.address,site.original,reinterpret_cast<u32>(site.entry))) {
            DetachChildSwap();
            return;
        }
    }
    childSwapAttached = true;
}
}

extern "C" void NativeRetirementPolicy(ReplayFrame *framePtr, unsigned point) {
    framePtr->next = reinterpret_cast<u32>(sites[point].resume);
    if (point == GlyphGeometry || point == GlyphTransfer) {
        const u32 wanted = wantedGlyph.load(std::memory_order_acquire);
        if (wanted && (point == GlyphTransfer || framePtr->r[5] == wanted)) {
            const Lock lock(stateLock);
            if (point == GlyphGeometry) MarkNativeGlyph(*framePtr);
            else if (glyphSource.geometry && framePtr->r[6] == driver+0x6f10 &&
                     framePtr->r[9] == driver && LastUpperTransfer(*framePtr,framePtr->r[6])) {
                lastCutResult = SplitCurrentGlyph(*framePtr);
                ++cutAttempts;
                if (lastCutResult == CutSaved) ++cutSavedRefusals;
                wantedGlyph.store(0,std::memory_order_release);
            }
        }
        return;
    }
    if (point == MaterialLoadBegin || point == MaterialLoadEnd ||
        point == MaterialDestroy || point == MaterialDestroyEnd) {
        const Lock lock(stateLock);
        ObserveMaterialLifetime(static_cast<Point>(point),*framePtr);
        return;
    }
    if (point == MaterialBegin || point == MaterialEnd ||
        point == MaterialCapture || point == MaterialCopy) {
        const Lock lock(stateLock);
        DetachedMaterial(static_cast<Point>(point), *framePtr);
        return;
    }
    if (point == CaptureBegin || point == CaptureEnd) {
        if (disposalAttached.load(std::memory_order_acquire)) {
            const Lock lock(stateLock);
            if (point == CaptureBegin) TouchMaterialPublications();
            ObserveCapture(static_cast<Point>(point), *framePtr);
        }
        return;
    }
    if (point==DirectDelete && lifecycleActive.load(std::memory_order_relaxed) &&
        !LightLock_TryLock(&stateLock)) {
        if (qd25Roster.stamp) Qd26Route(DirectDelete,*framePtr);
        LightLock_Unlock(&stateLock);
    }
    u32 serial = 0, emptySerial = 0;
    if (point == Admission) {
        serial = admissionSerial.fetch_add(1,std::memory_order_acq_rel) + 1;
        // Equality is the only return that can prove a valid empty bank.
        if ((framePtr->cpsr & 0x40000000u) && framePtr->r[3] == framePtr->r[12] &&
            copyWatch.load(std::memory_order_acquire)) emptySerial = serial;
    }
    if (lifecycleActive.load(std::memory_order_relaxed) &&
        point >= ReplayAppend && point <= QueueCompacted) {
        const Lock lock(stateLock);
        if (lifecycleActive.load(std::memory_order_relaxed))
            ObserveLifecycle(static_cast<Point>(point), *framePtr);
        if (point >= DeleteCall)
            TraceQueueLifecycle(static_cast<Point>(point), *framePtr);
        if (point >= DeleteCall && driver)
            TraceQueueMembers(Word(driver+0x6b90),static_cast<Point>(point),framePtr);
        if (point >= DeleteCall) TraceCensusDelete(static_cast<Point>(point),*framePtr);
        if (alternateTotal) TraceAlternateQueue(static_cast<Point>(point),*framePtr);
        if (qd25Roster.stamp) Qd25QueuePoint(static_cast<Point>(point),*framePtr);
    }
    if (point == ReplayAppend) {
        if (!replayWatch.load(std::memory_order_acquire) && !deferredCopyWatch.load(std::memory_order_acquire)) return;
    } else if (point >= DirectDelete) {
        if (!deferredCopyWatch.load(std::memory_order_acquire)) return;
    } else if (point >= DeleteCall) {
        if (!disposalWatch.load(std::memory_order_acquire) && !deferredCopyWatch.load(std::memory_order_acquire)) return;
#ifdef NATIVE123_WIDE_FRAME
    } else if (point == Copy) {
        if (!copyWatch.load(std::memory_order_acquire)) return;
#endif
    } else if (point != CopyDone && !emptySerial && !watching.load(std::memory_order_acquire)) return;
    const Lock lock(stateLock);
    if (point == Handoff || point == Copy || point == Admission) TouchMaterialPublications();
    if (emptySerial) {
        RecordEmptyAdmission(*framePtr,emptySerial);
        if (!watching.load(std::memory_order_relaxed)) return;
    }
    if (point == Handoff) RecheckTerminalWake();
    Observe(static_cast<Point>(point), *framePtr, serial);
    if (point == Ack) {
        const u32 before = transferMarkerReceipts;
        RecordDisplayCompletion(*framePtr);
        if (transferMarkerReceipts != before) {
            TraceQueueTail();
            TracePresentationTransfer();
            TraceBurstCompletion();
            RememberTerminalWake();
            auto *row=firstSourceActive;
            if (row && CurrentFirstSource(*row) && row->serial==settledAdmission.serial &&
                submittedDisplay.serial==row->serial && submittedDisplay.stamp==row->stamp &&
                submittedDisplay.node==row->node && submittedDisplay.table==row->table &&
                frame.required==frame.acked && frame.required==row->required)
                row->transferred=frame.stamp;
        }
    }
}

namespace NativeRetirement {
static bool DisposalPreimages() {
    if (!SharedAdapter::NativeWord(0xbdb950, 0xe5902004) ||
        !SharedAdapter::NativeWord(0xbdb958, 0xaa000006) ||
        !SharedAdapter::NativeWord(0xbdb96c, 0xe12fff31) ||
        !SharedAdapter::NativeWord(0xbdb974, 0xe780a104) ||
        !SharedAdapter::NativeWord(0xbdb9b8, 0xe5861000) ||
        !SharedAdapter::NativeWord(0x622d3c, 0xe3540001) ||
        !SharedAdapter::NativeWord(0x622d54, 0xba000004) ||
        !SharedAdapter::NativeWord(0x622d78, 0xe8bd4070) ||
        !SharedAdapter::NativeWord(0x1a5de8, 0xeb11f3c9) ||
        !SharedAdapter::NativeWord(0x1a5e24, 0xeb11f3ba) ||
        !SharedAdapter::NativeWord(0xacfcd0, 0xebed4c0f) ||
        !SharedAdapter::NativeWord(CacheTable + 4, CacheDestructor) ||
        !SharedAdapter::NativeWord(CacheDestructor, 0xe92d41f0) ||
        !SharedAdapter::NativeWord(0x61634c, 0xe12fff32) ||
        !SharedAdapter::NativeWord(0x616368, 0xe12fff12) ||
        !SharedAdapter::NativeWord(0x1a5e44, 0xeb109f05) ||
        !SharedAdapter::NativeWord(0x1a5e8c, 0xeb109ddc) ||
        !SharedAdapter::NativeWord(0xacfcdc, 0xebebf75f) ||
        !SharedAdapter::NativeWord(0xacfd0c, 0xebebf63c) ||
        !SharedAdapter::NativeWord(0x5cda64, 0xe58010f0) ||
        !SharedAdapter::NativeWord(0x5cd614, 0xe59000f0) ||
        !SharedAdapter::NativeWord(0xbe0b04,0xebffedd4) || !SharedAdapter::NativeWord(0xbe0b14,0xebfff1cb) ||
        !SharedAdapter::NativeWord(0xbe0b24,0xebffed49) || !SharedAdapter::NativeWord(0xbe0c70,0xeafffedb) ||
        !SharedAdapter::NativeWord(0xbe10c8,0x1b060a08) || !SharedAdapter::NativeWord(0xbe10d0,0xe5861c0c) ||
        !SharedAdapter::NativeWord(0xbdc4e4,0xe5840c0c) || !SharedAdapter::NativeWord(0xd638fc,0xe5810000) ||
        !SharedAdapter::NativeWord(0xbcbc0c,0xea000013) || !SharedAdapter::NativeWord(0xbcbc74,0xeb065b61) ||
        !SharedAdapter::NativeWord(0xbcbc80,0xeb065b11) || !SharedAdapter::NativeWord(0xbcbc8c,0xeb0658e2) ||
        !SharedAdapter::NativeWord(0xbcbc98,0xeb06599f) || !SharedAdapter::NativeWord(0xbcbca4,0xeb065978) ||
        !SharedAdapter::NativeWord(0xbcbcb0,0xeb065fd8) || !SharedAdapter::NativeWord(0xbcbcbc,0xeb066083) ||
        !SharedAdapter::NativeWord(0xbcbcc8,0xeb0660d4) || !SharedAdapter::NativeWord(0xbcbcec,0xeb066002) ||
        !SharedAdapter::NativeWord(0xbcbcfc,0xeb065b3f) || !SharedAdapter::NativeWord(0xbcbd14,0xeb0658c0) ||
        !SharedAdapter::NativeWord(0xbcbd28,0xebfffee9) || !SharedAdapter::NativeWord(0xbcbd68,0xeb0659a5) ||
        !SharedAdapter::NativeWord(0xbcba24,0xe92d4ff0) || !SharedAdapter::NativeWord(0xbcba28,0xe24dd024) ||
        !SharedAdapter::NativeWord(0xbcba2c,0xe1a05001) || !SharedAdapter::NativeWord(0xbcba30,0xe1a0a000) ||
        !SharedAdapter::NativeWord(0xbcba48,0xe5950004) || !SharedAdapter::NativeWord(0xbcba4c,0xe59a1078) ||
        !SharedAdapter::NativeWord(0xbcba50,0xe0800080) || !SharedAdapter::NativeWord(0xbcba54,0xe0817180) ||
        !SharedAdapter::NativeWord(0xbcbc04,0xe3500000) || !SharedAdapter::NativeWord(0xbcbc08,0x1a000057) ||
        !SharedAdapter::NativeWord(0xbcbd4c,0xe5870010) || !SharedAdapter::NativeWord(0xbcbd54,0xe5872014) ||
        !SharedAdapter::NativeWord(0xbcbdec,0x010ec22c) || !SharedAdapter::NativeWord(0xbccf0c,0x010ec22c) ||
        !SharedAdapter::NativeWord(0xbcc590,0xe5841078) || !SharedAdapter::NativeWord(0xbcc598,0xe584107c) ||
        !SharedAdapter::NativeWord(0xbcc5c0,0xe7801105) || !SharedAdapter::NativeWord(0xbcc64c,0xe1a00004) ||
        !SharedAdapter::NativeWord(0xbcc650,0xebfffcf3) || !SharedAdapter::NativeWord(0xbcc664,0x8affffcf) ||
        !SharedAdapter::NativeWord(0xbcc7f4,0xe5941010) || !SharedAdapter::NativeWord(0xbcc7f8,0xe12fff32) ||
        !SharedAdapter::NativeWord(0xbcc7fc,0xe5846014) || !SharedAdapter::NativeWord(0xbccefc,0xe5880078) ||
        !SharedAdapter::NativeWord(0xbcbd5c, 0xebd50c20) || !SharedAdapter::NativeWord(0xbcbd78, 0xe5850008) ||
        !SharedAdapter::NativeWord(0xbcbd88, 0xe585000c) || !SharedAdapter::NativeWord(0x5cd61c, 0xe5840038)) return false;
    return true;
}

bool AttachForEnable() {
    if (!SharedAdapter::NativeWord(0xd63928,0xe58100a0) || !SharedAdapter::NativeWord(0xd6392c,0xe5c12012) ||
        !SharedAdapter::NativeWord(0xd63930,0xe5903028) || !SharedAdapter::NativeWord(0xd63934,0xe590c020) ||
        !SharedAdapter::NativeWord(0xd63938,0xe153000c) || !SharedAdapter::NativeWord(0xd63940,0xe5c12011) ||
        !SharedAdapter::NativeWord(0xbe07a0,0xe5d71061) || !SharedAdapter::NativeWord(0xbe07bc,0x1a000005) ||
        !SharedAdapter::NativeWord(0xbe07c8,0xebfff8ba) || !SharedAdapter::NativeWord(0xbe07d4,0xe5c10000) ||
        !SharedAdapter::NativeWord(0xbe0838,0x1a000040) || !SharedAdapter::NativeWord(0xbe0940,0xe28dd04c) ||
        !SharedAdapter::NativeWord(0xbe0944,0xe8bd8ff0) || !SharedAdapter::NativeWord(0xbdeac4,0xe59f10e8) ||
        !SharedAdapter::NativeWord(0xbdeacc,0xebdc8638) || !SharedAdapter::NativeWord(0xbdebb4,0x00000da8) ||
        !SharedAdapter::NativeWord(0xbe1408,0xeb06029b) || !SharedAdapter::NativeWord(0xbe1470,0xeb060281) ||
        !SharedAdapter::NativeWord(0x559208,0xe59f0078) || !SharedAdapter::NativeWord(0x559260,0xe584001c) ||
        !SharedAdapter::NativeWord(0x559288,StaticGxListener) || !SharedAdapter::NativeWord(0xd635e8,0x00d6ae7c) || !SharedAdapter::NativeWord(0xd6ae7c,0xea000002) ||
        !SharedAdapter::NativeWord(0xd6ae8c,0xe92d41f0) || !SharedAdapter::NativeWord(0xd6ae98,0xe59540a0) ||
        !SharedAdapter::NativeWord(0xd6aea8,0xe0818100) || !SharedAdapter::NativeWord(0xd6aeb8,0xe5840028) ||
        !SharedAdapter::NativeWord(0xd6aef4,0xe5d82002) || !SharedAdapter::NativeWord(0xd6af00,0x0a00000b) ||
        !SharedAdapter::NativeWord(0xd6af34,0xe5942020) || !SharedAdapter::NativeWord(0xd6af38,0xe1500002) ||
        !SharedAdapter::NativeWord(0xd6af3c,0xa5c51011) ||
        !SharedAdapter::NativeWord(0x6162ac, 0xebfffc8b) ||
        !SharedAdapter::NativeWord(0x5cd654, 0xea0122ff) ||
        !SharedAdapter::NativeWord(0x1a5e94, 0xe585018c) ||
        !SharedAdapter::NativeWord(0xacfd10, 0xe586001c) ||
        !SharedAdapter::NativeWord(0x615544, 0xe584001c) ||
        !SharedAdapter::NativeWord(0x615560, 0xe584c020) ||
        !SharedAdapter::NativeWord(0x61556c, 0xe58431a8) ||
        !SharedAdapter::NativeWord(0x615bd8, 0xe58401a4) ||
        !SharedAdapter::NativeWord(0x6160a4, 0xe200707f) ||
        !SharedAdapter::NativeWord(0x616180, 0xe3100102) ||
        !SharedAdapter::NativeWord(0x616190, 0xe58401a4) ||
        !SharedAdapter::NativeWord(0x6161bc, 0xe1130612) ||
        !SharedAdapter::NativeWord(0x6161ec, 0xe5836004) ||
        !SharedAdapter::NativeWord(0x6161f0, 0xe583c000) ||
        !SharedAdapter::NativeWord(0x616200, 0xe58431a4) ||
        !SharedAdapter::NativeWord(0x616228, 0xe1a03a23) ||
        !SharedAdapter::NativeWord(0x616234, 0xebebe2ea) ||
        !SharedAdapter::NativeWord(0x616244, 0xe0800a21) ||
        !SharedAdapter::NativeWord(0x1a5f88, 0xe595118c) ||
        !SharedAdapter::NativeWord(0x1a5f94, 0xeb11c01c) ||
        !SharedAdapter::NativeWord(0xacfd50, 0xeaed18ad) ||
        !SharedAdapter::NativeWord(0xacfd98, 0xebed189b)) return false;
    // The caller holds the title entrypoint or the paused plugin menu.
    if (!DisposalPreimages() || !AttachSites(0, PointCount)) return false;
    AttachChildSwap();
    disposalAttached.store(true, std::memory_order_release);
    return true;
}

void RollbackInstall() {
    DetachChildSwap();
    for (unsigned i = 0; i < PointCount; ++i) {
        if (hooks[i].IsEnabled()) hooks[i].Disable();
        installed[i] = 0;
    }
    disposalAttached.store(false, std::memory_order_release);
}

bool DisposalAttached() {
    return disposalAttached.load(std::memory_order_acquire);
}

#include "detached_submit.inc"
extern "C" void NativeRecordFadeMotion(u32 renderer, u32 renderStamp, u32 serial, u32 contact, u32 pose, u32 range, const void *motion) {
    const Lock lock(stateLock);
    if (!lifecycleActive.load(std::memory_order_relaxed) || !driver || Word(DriverSlot) != driver ||
        driver + 0xa0 != renderer || Word(renderer + 0x6af0) != renderStamp) return;
    const u32 stamp = Word(driver + 0x6b90), slot = pose >> 24;
    if (!stamp || FadeAt(stamp)) return;
    if (fadeCount == FadeRows) { ++fadeOmitted; return; }
    if (motion) std::memcpy(fadeMotion[fadeCount], motion, sizeof(fadeMotion[0]));
    auto &row = fadeRows[fadeCount++];
    row.stamp = stamp;
    row.renderStamp = renderStamp;
    row.serial = serial;
    row.contact = contact;
    row.pose = pose;
    if (slot < SlotCount && (pose & (FadeFresh | FadeReplay)) && (range & 0xffff) < (range >> 16) &&
        (range >> 16) <= DamageDisplay::FrameGlyphCapacity(slot)) {
        row.range = range;
        if (tracked & (1u << slot)) row.generation = detachedGenerations[slot];
    }
}

// Keep the historical fixture entry beside its live implementation.
extern "C" __attribute__((used, section(".text.NativeRecordFadeMotion"))) void NativeRecordFadeFrame(
    u32 renderer, u32 renderStamp, u32 serial, u32 contact, u32 pose, u32 range) {
    NativeRecordFadeMotion(renderer, renderStamp, serial, contact, pose, range, nullptr);
}

constexpr unsigned Backing2WaitCapacity = 80;
u32 backing2WaitCount, backing2WaitMissed, backing2Wait[Backing2WaitCapacity][7];

extern "C" bool NativeFadeTailWritable(unsigned slot, u32 renderer, u32 stamp) {
    if (slot >= SlotCount) return false;
    const Lock lock(stateLock);
    const u32 bit = 1u<<slot;
    return driver && Word(DriverSlot) == driver && driver+0xa0 == renderer && stamp == drawStamp &&
        Word(driver+0x6b90) == stamp && (tracked & waitingHandoff & bit) && !((blocked|closed|referenced)&bit) &&
        (!frame.root || !(frame.references & bit));
}

extern "C" bool NativeBurstTailSeed(unsigned slot, u32 renderer, u32 stamp, u32 &generation) {
    if (slot < 2 || slot > 4) return false;
    const Lock lock(stateLock);
    const u32 bit = 1u<<slot;
    if (!driver || Word(DriverSlot) != driver || driver+0xa0 != renderer ||
        stamp != drawStamp || Word(driver+0x6b90) != stamp || !(tracked & waitingHandoff & bit) ||
        ((blocked|closed|referenced|unprovedScopes)&bit) || (frame.root && (frame.references&bit)))
        return false;
    generation = detachedGenerations[slot];
    return true;
}

extern "C" bool NativeBurstTailWritable(unsigned slot, u32 renderer, u32 stamp, u32 generation, u32 previous,
                                      u32 payload, u32 offset, u32 bytes) {
    if (slot < 2 || slot > 4) return false;
    const Lock lock(stateLock);
    auto *trace = BurstTraceAt(stamp);
    const auto gate = [&](u32 why) {
        if (trace) trace->gate = why;
        return false;
    };
    if (trace) {
        trace->generation = generation;
        trace->previousWrite = previous;
        trace->tailAddress = payload+mapDelta+offset;
        trace->tailBytes = bytes;
        trace->last = lastReference[slot];
        trace->gxFrame = frame.stamp;
        trace->gxNode = frame.node;
        trace->gxTable = frame.table;
        trace->required = frame.required;
        trace->acked = frame.acked;
    }
    const u32 bit = 1u<<slot;
    const u32 pending = blocked | closed | wakingSources | waitingHandoff | mixedBankDrift |
        pendingIndexedBackings | suspendedIndexedBackings | unprovedScopes | detachedUnknownSource |
        awaitingCopyGx | liveCopySlots | cacheFollow | awaitingOwnerSlot | pendingReplacements |
        replacementFollow | pendingDisposals | disposalFollow | captureReceipt.touched |
        replayWatch.load(std::memory_order_relaxed) | disposalWatch.load(std::memory_order_relaxed);
    if (!driver || Word(DriverSlot) != driver || driver+0xa0 != renderer || Word(driver+0x6b90) != stamp ||
        detachedGenerations[slot] != generation || glyphCall != bit || scopeRenderer != renderer ||
        !(tracked & bit) || (pending & bit) || detachedLeases[slot].generation ||
        sceneIdle || frame.root || captureWindow.renderer || copySlots ||
        !RetirementContextQuiet() || CurrentMapChange() || (Word(driver+0x8a60)&0xffff))
        return gate(BurstOwner);
    const auto &last = lastReference[slot];
    const u32 physical = payload+mapDelta, age = stamp-last.stamp;
    if ((physical != vertices[slot][0].begin && physical != vertices[slot][1].begin) ||
        !last.node || !age || age >= 0x80000000u || (previous && last.stamp-previous >= 0x80000000u))
        return gate(BurstPrevious);
    if (DetachedMaterialRetains(bit)) return gate(BurstMaterial);
    if (!BothGxNodesIdle(stamp)) return gate(BurstNodes);
    if (trace) trace->flags |= 1;
    const auto savedClear = [&] {
        for (unsigned i = 0; i < 21; ++i)
            if (Word(driver+0x7b48+4*i)) return DrainedSavedReady(slot);
        return true;
    };
    if (trace) {
        trace->savedCount = Word(driver+0x7b48+80);
        trace->savedList = Word(driver+0x7b48);
        trace->savedBytes = Word(driver+0x7b48+4);
        trace->flags |= 2;
    }
    if (!savedClear()) return gate(BurstSaved);
    if (trace) trace->flags |= 4;
    u32 queue, count, capacity = 0;
    const auto roster = ReadDeferredQueueDetail(queue,count,capacity);
    if (roster!=RosterOK) {
        NoteQueueRoster(slot,QueueObserveOnly,roster,queue,count,capacity,false);
        if (trace) {
            trace->flags |= 8;
            trace->queueDepth = count;
            trace->queueReason = QueueRoster;
        }
        return gate(BurstQueue);
    }
    CompactQueueCheck queueCheck{};
    const bool queueClear = !count || CompactQueueClear(slot,&queueCheck,false,QueueObserveOnly);
    if (trace) {
        trace->flags |= 8;
        trace->queueDepth = count;
        trace->queueReason = queueCheck.reason;
        trace->object = queueCheck.address;
        trace->objectStamp = queueCheck.useStamp;
    }
    if (!queueClear) return gate(BurstQueue);
    if (trace) trace->flags |= 16;
    if (Word(driver+0x6bf0)!=queue || Word(driver+0x6bf4)!=count ||
        (Word(driver+0x8a60)&0xffff) || !BothGxNodesIdle(stamp) || !savedClear() ||
        Word(DriverSlot)!=driver || Word(driver+0x6b90)!=stamp) return gate(BurstRecheck);
    if (trace) {
        trace->gate = BurstWritable;
        trace->flags |= trace->flags & 32 ? 64 : 32;
    }
    return true;
}

u32 firstWakingWait[33];

void TraceWakingSources(u32 stamp, u32 contact, u32 deferred) {
    constexpr u32 SavedOffset = 0x6f10 + 0xc38;
    firstWakingWait[0] = stamp;
    firstWakingWait[1] = contact;
    firstWakingWait[2] = deferred;
    for (unsigned i = 0; i < 21; ++i) firstWakingWait[4+i] = Word(driver+SavedOffset+4*i);
    for (unsigned i = 0; i < 2; ++i) {
        const u32 node = LookupNode(Word(driver+0x8a64+4*i));
        if (!node || !Readable(node,0x2c)) continue;
        u32 *receipt = firstWakingWait+25+4*i;
        receipt[0] = node;
        receipt[1] = Word(node+0x20);
        receipt[2] = Word(node+0x24);
        receipt[3] = Word(node+0x28);
    }
    for (unsigned i = 0; i < 21; ++i)
        if (firstWakingWait[4+i] != Word(driver+SavedOffset+4*i)) return;
    for (unsigned i = 0; i < 2; ++i) {
        const u32 *receipt = firstWakingWait+25+4*i;
        const u32 node = receipt[0];
        if (!node || node != LookupNode(Word(driver+0x8a64+4*i)) ||
            Word(node+0x20) != receipt[1] || Word(node+0x24) != receipt[2] ||
            Word(node+0x28) != receipt[3]) return;
    }
    firstWakingWait[3] = Word(DriverSlot) == driver && Word(driver+0x6b90) == stamp;
}

u32 desertWait[2][14];

extern "C" void NativeTraceDesertWait(u32 renderer, u32 stamp, u32 contact) {
    const Lock lock(stateLock);
    if (!lifecycleActive.load(std::memory_order_relaxed) || !driver || Word(DriverSlot) != driver ||
        driver+0xa0 != renderer || Word(driver+0x6b90) != stamp) return;
    queueWaitStamp = stamp;
    queueWaitContact = contact;
    TraceCensusWait(stamp,contact);
    const u32 values[] = {stamp,contact,blocked,idleBackings,wakingSources,savedWithdrawalSlots,qualified,
                         quiet[0],quiet[1],Word(driver+0x6bf4),frame.root,lastReference[2].stamp,
                         lastReference[3].stamp,lastReference[4].stamp};
    if (desertWait[0][1] != contact) std::memcpy(desertWait[0],values,sizeof(values));
    std::memcpy(desertWait[1],values,sizeof(values));
}








struct SourceGapSample {
    u32 stamp, gxStamp, node, table, serial, required, published, acked;
    u32 savedSerial, savedCount, savedState, queue, depth, stable, generations[2];
    Reference last[2];
    struct Member { u32 address, useStamp, storage; } members[3];
};
static_assert(1+5*sizeof(SourceGapSample)/sizeof(u32) <= 185, "source gap diagnostic budget");
SourceGapSample sourceGapSamples[5]{};
u32 sourceGapCount;

static void TraceSourceGap(u32 stamp) {
    const u32 index = sourceGapCount++;
    if (index % 16) return;
    auto &row = sourceGapSamples[(index/16)%5];
    row = {};
    row.stamp = stamp;
    row.gxStamp = frame.stamp;
    row.node = frame.node;
    row.table = frame.table;
    row.serial = settledAdmission.serial;
    row.required = frame.required;
    row.published = frame.published;
    row.acked = frame.acked;
    row.savedSerial = drainedSaved.serial;
    row.savedCount = Word(driver+0x7b98);
    row.savedState = u32(bool(frame.reset)) | (u32(bool(frame.drained))<<1) |
                     (u32(TerminalSavedCurrent(row.serial))<<2);
    for (unsigned i=0; i<2; ++i) {
        row.generations[i] = detachedGenerations[i+3];
        row.last[i] = lastReference[i+3];
    }
    if (!ReadDeferredQueue(row.queue,row.depth) || row.depth>3) return;
    for (unsigned i=0; i<row.depth; ++i) {
        auto &member = row.members[i];
        member.address = Word(row.queue+4*i);
        if (!Readable(member.address,0x14)) return;
        member.useStamp = Word(member.address+4);
        member.storage = Word(member.address+0x10);
    }
    for (unsigned i=0; i<row.depth; ++i) {
        const auto &member = row.members[i];
        if (Word(row.queue+4*i)!=member.address || Word(member.address+4)!=member.useStamp ||
            Word(member.address+0x10)!=member.storage) return;
    }
    row.stable = Word(driver+0x6bf0)==row.queue && Word(driver+0x6bf4)==row.depth &&
                 Word(driver+0x6b90)==stamp;
}

extern "C" void NativeTraceDrawFrame(u32 renderer, u32 renderStamp, u32 first, u32 last, u32 state, u32 age, u32 driftBits) {
    const Lock lock(stateLock);
    if (!lifecycleActive.load(std::memory_order_relaxed) || !driver || Word(DriverSlot)!=driver ||
        renderer != driver+0xa0 || Word(renderer+0x6af0)!=renderStamp) return;
    const u32 stamp = Word(driver+0x6b90);
    if (!stamp) return;
    if (drawTraceDriver != driver || s32(stamp-drawTraceLatest) < 0) {
        for (auto &refusal : rendererRefusals)
            if (refusal.driver!=driver || s32(stamp-refusal.observed)<0) refusal = {};
        if (alternateDriver!=driver || s32(stamp-alternateLastStamp)<0) ResetAlternateTraces();
        const auto &header = queueHeaderRefusal.attempt;
        if (header.driver!=driver || s32(stamp-header.observed)<0) queueHeaderRefusal = {};
        std::memset(queueDraws,0,sizeof(queueDraws));
        queueDrawTotals = 0;
        std::memset(drawTrace,0,sizeof(drawTrace));
        drawTraceDriver = driver;
        drawTraceTotal = 0;
        std::memset(sourceGapSamples,0,sizeof(sourceGapSamples));
        sourceGapCount = 0;
    }
    if (stamp==drawTraceLatest && drawTraceTotal) return;
    drawTraceLatest = stamp;
    ++drawTraceTotal;
    Qd22DrawEvent(stamp,state,first,last);
    u32 wake = 0;
    for (unsigned bank = 0; bank < 2; ++bank) {
        const u32 sample = wakeBanks[bank].frame;
        if (sample && stamp-sample<=1) {
            wake |= (wakeBanks[bank].lastGate+1) << (bank*4);
            if (stamp != sample) wake |= 1u << (8+bank);
        }
    }
    if (drawGateStamp == stamp) wake |= drawSourceCodes << 10;
    if (state & 0x20) {
        const u32 references = (frame.references >> 3) & 3;
        const u32 indexed = (frame.indexedReferences >> 3) & 3;
        const u32 direct = (frame.directReferences >> 3) & 3;
        const u32 age = stamp-frame.stamp;
        if (frame.node && age <= 1)
            wake |= ((age+1)<<20) | (references<<22) | (indexed<<24) | (direct<<26);
        TraceSourceGap(stamp);
    }
    const u32 depth = Word(driver+0x6bf4);
    NoteHitQueue(stamp,renderStamp,first,last,(state>>18)&127,depth);
    drawTrace[stamp % DrawTraceCapacity] = {stamp,renderStamp,first,last,state,age,
        drawGateStamp == stamp ? drawGateCodes : 0,
        qualified | (blocked<<6) | (quiet[0]<<12) | (quiet[1]<<18) | (closed<<24),
        wakingSources | (savedWithdrawalSlots<<6) | (waitingHandoff<<12) |
        ((liveCopySlots | awaitingCopyGx)<<18) | (idleBackings<<24),
        wake,depth,driftBits,0,0,0,0};
    const unsigned slot = (state>>12)&7;
    if ((state & 0x40) && queueDrawPending.count==2 && queueDrawPending.slot==slot &&
        queueDrawPending.driver==driver && queueDrawPending.generation==detachedGenerations[slot] &&
        s32(stamp-queueDrawPending.stamp)>=0) {
        queueDraws[queueDrawTotals++%QueueDrawKeep] = {stamp,queueDrawPending.stamp,queueDrawPending.generation,
            {queueDrawPending.checks[0] | (slot<<12),queueDrawPending.checks[1]},0,0,0,0};
        queueDrawPending = {};
    }
}

extern "C" void NativeQueueDrawTrace(u32 *out) {
    const Lock lock(stateLock);
    *out++ = queueDrawTotals;
    std::memcpy(out,queueDraws,sizeof(queueDraws));
    std::memcpy(out+QueueDrawKeep*9,rendererRefusals,sizeof(rendererRefusals));
    std::memcpy(out+QueueDrawKeep*9+26,&queueHeaderRefusal,sizeof(queueHeaderRefusal));
    out += QueueDrawKeep*9+47;
    *out++ = alternateTotal;
    *out++ = childSwapAttached;
    const u32 retained = alternateTotal < AlternateKeep ? alternateTotal : AlternateKeep;
    for (u32 i=0;i<AlternateKeep;++i) {
        const unsigned slot = (alternateTotal-retained+i)%AlternateKeep;
        std::memcpy(out,&alternateTraces[slot],sizeof(AlternateTrace));
        out += sizeof(AlternateTrace)/sizeof(u32);
        std::memcpy(out,&childPacketTraces[slot],sizeof(ChildPacketTrace));
        out += sizeof(ChildPacketTrace)/sizeof(u32);
        std::memcpy(out,&prequeueAssociations[slot],sizeof(PrequeueAssociation));
        out += sizeof(PrequeueAssociation)/sizeof(u32);
        std::memcpy(out,&alternateTextures[slot],sizeof(AlternateTexture));
        out += sizeof(AlternateTexture)/sizeof(u32);
    }
}

extern "C" void NativeFlushQueueBudgetTrace(u32 build, u32 bootLow, u32 bootHigh) {
    constexpr const char *paths[] = {
        "/luma/plugins/000400000011D700/MH4GHitQueue.diag",
        "/luma/plugins/000400000011D700/MH4GQueueBudget1.diag",
        "/luma/plugins/000400000011D700/MH4GQueueBudget5.diag",
    };
    for (unsigned i=0; i<2; ++i) {
        u32 ready = 1;
        if (!queueBudgetState[i].compare_exchange_strong(ready,2,std::memory_order_acq_rel)) continue;
        auto &record = queueBudgetRecords[i];
        record.magic=QueueDiagnosticMagic;
        record.version=3;
        record.build=build;
        record.bootLow=bootLow;
        record.bootHigh=bootHigh;
        const u32 bytes = offsetof(QueueDiagnosticRecord,entries)+record.packetCount*sizeof(QueueDiagnosticEntry);
        record.size=bytes+sizeof(u32);
        u32 checksum = 2166136261u;
        const auto *raw = reinterpret_cast<const u8 *>(&record);
        for (u32 j=0; j<bytes; ++j) checksum=(checksum^raw[j])*16777619u;
        using CTRPluginFramework::File;
        File file;
        bool written = false;
        if (!File::Open(file,paths[record.slot==5 ? 2 : record.slot],File::RWC|File::TRUNCATE|File::SYNC)) {
            written = !file.Write(&record,bytes) && !file.Write(&checksum,sizeof(checksum)) &&
                      file.Tell()==record.size;
            if (file.Close()) written=false;
        }
        queueBudgetState[i].store(written ? 3 : 4,std::memory_order_release);
    }
}

extern "C" void NativeQueueRosterTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,queueRosterTrace,sizeof(queueRosterTrace));
    std::memcpy(out+sizeof(queueRosterTrace)/sizeof(u32),&queueHitTransition,sizeof(queueHitTransition));
}

extern "C" void NativeTerminalWakeTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,terminalWakeCredits,sizeof(terminalWakeCredits));
    std::memcpy(out+4,wakeBanks,sizeof(wakeBanks));
}

extern "C" void NativeDrawFrameTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memset(out,0,185*sizeof(u32));
    out[0] = sourceGapCount;
    std::memcpy(out+1,sourceGapSamples,sizeof(sourceGapSamples));
    out[185] = drawTraceTotal;
    out[186] = drawTraceLatest;
    std::memcpy(out+187,drawTrace,sizeof(drawTrace));
}

extern "C" void NativeTraceLateDraw(u32 renderer, u32 renderStamp, u32 contact, u32 slot) {
    const Lock lock(stateLock);
    if (presentationContact || !contact || slot >= SlotCount || !lifecycleActive.load(std::memory_order_relaxed) ||
        !driver || Word(DriverSlot) != driver || renderer != driver+0xa0 ||
        Word(renderer+0x6af0) != renderStamp) return;
    const u32 stamp = Word(driver+0x6b90);
    if (!stamp) return;
    presentationContact = contact;
    NewPresentation(stamp,renderStamp,contact,slot,1);
}

extern "C" void NativeLatePresentationTrace(u32 *out) {
    const Lock lock(stateLock);
    const u32 count = std::min(presentationCount,PresentationRetained);
    std::memset(out,0,124*sizeof(u32));
    out[0] = count;
    out[1] = presentationOmitted+presentationCount-count;
    for (u32 i = 0; i < count; ++i) {
        const auto &row = presentation[(presentationCount-count+i)%PresentationRetained];
        std::memcpy(out+2+26*i,&row,sizeof(row));
    }
}

extern "C" u32 NativeMenuTraceWatch() {
    return watching.load(std::memory_order_acquire);
}

extern "C" void NativeQueueCensusTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,&queueCensus,sizeof(queueCensus));
    constexpr unsigned censusWords = sizeof(QueueCensus)/sizeof(u32);
    constexpr unsigned lastEnd=censusWords+sizeof(Qd25LastFrame)/sizeof(u32);
    constexpr unsigned headerEnd=lastEnd+(sizeof(FirstSourceAudit)+FirstSourceBytes)/sizeof(u32);
    constexpr unsigned rosterEnd=headerEnd+sizeof(Qd25Roster)/sizeof(u32);
    constexpr unsigned trace=rosterEnd+sizeof(Qd26Trace)/sizeof(u32);
    std::memcpy(out+censusWords,&qd25Last,offsetof(Qd25LastFrame,indices)+qd25Last.bytes);
    std::memset(reinterpret_cast<u8 *>(out+lastEnd)-Qd25LastBytes+qd25Last.bytes,
                0,Qd25LastBytes-qd25Last.bytes);
    const u32 retained=laterHeaderAudit.frames ? laterHeaderAudit.bytes : 0;
    if (laterHeaderAudit.frames) {
        std::memcpy(out+lastEnd,&laterHeaderAudit,sizeof(FirstSourceAudit));
        std::memcpy(reinterpret_cast<u8 *>(out+headerEnd)-FirstSourceBytes,laterHeaderIndices,retained);
    } else std::memset(out+lastEnd,0,sizeof(FirstSourceAudit));
    std::memset(reinterpret_cast<u8 *>(out+headerEnd)-FirstSourceBytes+retained,0,FirstSourceBytes-retained);
    std::memcpy(out+headerEnd,&qd25Roster,sizeof(qd25Roster));
    std::memcpy(out+rosterEnd,&qd26Trace,sizeof(qd26Trace));
    std::memcpy(out+trace,&qd22Trace,sizeof(qd22Trace));
    static_assert(trace+sizeof(Qd22Trace)/sizeof(u32)==8291,"qd26 census layout");
}

extern "C" void NativeQueueMembersTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,queueMembersFollow,sizeof(queueMembersFollow));
}

extern "C" void NativeQueueFollowTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,queueFollow,sizeof(queueFollow));
}

extern "C" void NativeQueueCompletionTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,completionWitnesses,sizeof(completionWitnesses));
}

extern "C" void NativeQueueBankTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,queueBankSamples,sizeof(queueBankSamples));
}

extern "C" void NativeIndexCompletionTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,indexCompletions,sizeof(indexCompletions));
}

extern "C" void NativeDesertWaitTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,desertWait,sizeof(desertWait));
}

extern "C" void NativeBacking2WakeTrace(u32 *out) {
    const Lock lock(stateLock);
    std::memcpy(out,firstWakingWait,sizeof(firstWakingWait));
}

extern "C" void NativeTraceBacking2Wait(u32 renderer, u32 stamp, u32 contact) {
    const Lock lock(stateLock);
    if (!lifecycleActive.load(std::memory_order_relaxed) || !driver || Word(DriverSlot) != driver ||
        driver+0xa0 != renderer || Word(driver+0x6b90) != stamp) return;
    if (backing2WaitCount == Backing2WaitCapacity) { ++backing2WaitMissed; return; }
    const u32 masks[] = {tracked,closed,blocked,qualified,referenced,quiet[0],quiet[1],idleBackings,
                         liveCopySlots,awaitingCopyGx,wakingSources,savedWithdrawalSlots,waitingHandoff};
    u32 flags = 0;
    for (unsigned i = 0; i < sizeof(masks)/sizeof(*masks); ++i) flags |= ((masks[i]>>2)&1u)<<i;
    const u32 values[] = {stamp,contact,flags,Word(driver+0x6bf4),lastReference[2].stamp,frame.root,
                          reuseGates[0].stamp == stamp && (reuseGates[0].slots & 4) ? reuseGates[0].gate : 0};
    std::memcpy(backing2Wait[backing2WaitCount++],values,sizeof(values));
    if ((wakingSources & 4) && !firstWakingWait[0]) TraceWakingSources(stamp,contact,values[3]);
}

extern "C" void NativeBacking2WaitTrace(u32 *out) {
    const Lock lock(stateLock);
    out[0] = backing2WaitCount;
    out[1] = backing2WaitMissed;
    out[2] = backing2FirstPark;
    out[3] = backing2ParkStamp;
    out[4] = backing2WakeStamp;
    std::memcpy(out+5,backing2Wait,sizeof(backing2Wait));
}

void CopyFadeRows(u32 *out, unsigned capacity) {
    const unsigned count = fadeCount < capacity ? fadeCount : capacity;
    out[0] = count;
    out[1] = fadeOmitted + fadeCount - count;
    out[2] = lifecycleLaterInspections;
    out[3] = lifecycleLargeInspections;
    std::memcpy(out + FadeHeaderWords, fadeRows, capacity * sizeof(FadeRow));
}

extern "C" __attribute__((used, section(".text.NativeFadeMotionTrace"))) void NativeFadeFramesTrace(u32 *out) {
    const Lock lock(stateLock);
    CopyFadeRows(out, LegacyFadeRows);
}

extern "C" void NativeFadeMotionTrace(u32 *out) {
    const Lock lock(stateLock);
    CopyFadeRows(out, FadeRows);
    std::memcpy(out + FadeHeaderWords + FadeRows * FadeRowWords, fadeMotion, sizeof(fadeMotion));
}

extern "C" void NativeCacheLifecycleTrace(u32 *out) {
    const Lock lock(stateLock);
    out[0] = lifecycleHead;
    out[1] = lifecycleActive.load(std::memory_order_relaxed);
    std::memcpy(out + 2, lifecycleRows, sizeof(lifecycleRows));
    std::memcpy(reinterpret_cast<u8 *>(out + 2) + sizeof(lifecycleRows), lifecycleLastGx, sizeof(lifecycleLastGx));
    out[602] = lifecycleDisjoint;
    out[603] = lifecycleSkipped;
    out[604] = lifecycleCapacityMiss;
}
extern "C" void NativeGlyphReplayTrace(u32 *out) {
    const Lock lock(stateLock);
    const u32 values[] = {cutAttempts, cutCount, cutSavedRefusals, lastCutResult,
                          savedClaimHolds, savedWithdrawalSlots, matchedLongTails, divergentLongTails,
                          materialExportObserved, unsafeMaterialSpans, detachedLeasedSlots,
                          materialFallbacks, pendingLeaseFallbacks, fullBackingFallbacks, mixedBankDrift, materialOpen, materialIsolated, materialOpaque, materialRepublished};
    std::memcpy(out, values, sizeof(values));
    out[19] = emptyMarkerReceipts;
    out[20] = transferMarkerReceipts;
    std::memcpy(out+21,reuseGates,sizeof(reuseGates));
    out[31] = drainedSavedReceipts;
    out[32] = drainedSavedClaims;
}
extern "C" u32 NativeGlyphCutStatus(u32 *issued) {
    const Lock lock(stateLock);
    *issued = cutCount;
    return lastCutResult;
}

// A completed possible read still counts as a reference. Its own display
// receipt can qualify a write once the saved and deferred sources are withdrawn.
bool CompletedIndexedWake(unsigned slot) {
    const u32 bit = 1u << slot;
    const u32 pending = awaitingCopyGx | liveCopySlots | cacheFollow | awaitingOwnerSlot | pendingReplacements |
        replacementFollow | pendingDisposals | disposalFollow | waitingHandoff | suspendedIndexedBackings |
        unprovedScopes | mixedBankDrift | detachedUnknownSource | captureReceipt.touched |
        replayWatch.load(std::memory_order_relaxed) | disposalWatch.load(std::memory_order_relaxed);
    if (!(bit & FullWakeSlots & savedWithdrawalSlots & pendingIndexedBackings & tracked & closed &
          frame.closed & referenced & frame.references & frame.indexedReferences & mixedSourceBound) ||
        ((pending | blocked | idleBackings | frame.directReferences) & bit) || sceneIdle || glyphCall ||
        captureWindow.renderer || copySlots || detachedLeases[slot].generation || !detachedGenerations[slot] ||
        !disposalAttached.load(std::memory_order_acquire) || frame.root || !frame.reset || !frame.drained ||
        !frame.required || frame.published != frame.required || frame.acked != frame.required ||
        frame.bank > 1 || !driver || Word(DriverSlot) != driver || CurrentMapChange()) return false;
    const auto &done = submittedDisplay;
    const auto &last = lastReference[slot];
    const u32 stamp = Word(driver+0x6b90);
    if (!done.serial || done.serial != indexedWakeSerial || indexedWakeGenerations[slot] != detachedGenerations[slot] ||
        done.serial != settledAdmission.serial ||
        done.serial != admissionSerial.load(std::memory_order_acquire) || done.stamp != frame.stamp ||
        done.node != frame.node || done.handle != frame.handle || done.table != frame.table ||
        done.count != frame.submitted || done.node != settledAdmission.node || done.count != settledAdmission.count ||
        stamp-frame.stamp > 1 || last.stamp != frame.stamp || last.node != frame.node ||
        last.ordinal >= frame.submitted || last.ordinal >= Limit || !RetirementContextQuiet() ||
        !BothGxNodesIdle(stamp) || !DrainedSavedReady(slot,true)) return false;
    const auto &op = frame.ops[last.ordinal];
    const u32 record = frame.table+28*last.ordinal;
    return (op.references & bit) && op.fields[0] == 1 && op.fields[1] == last.address &&
        op.fields[2] == last.bytes && Readable(record,28) && OperationMatches(last.ordinal,record);
}

static bool ReusableLocked(unsigned slot, bool parking, bool claim) {
    const u32 bit = 1u << slot;
    const bool completedIndexed = !parking && (pendingIndexedBackings & FullWakeSlots & bit) &&
        ((wakingSources | ~qualified) & bit) && CompletedIndexedWake(slot);
    const bool masked = !completedIndexed && ((mixedBankDrift | wakingSources | suspendedIndexedBackings) & bit);
    const bool material = !masked && DetachedMaterialRetains(bit);
    if (masked || material) {
        if (!parking) {
            const u32 cause=u32(bool(mixedBankDrift & bit)) | (u32(bool(wakingSources & bit)) << 1) |
                            (u32(bool(suspendedIndexedBackings & bit)) << 2) |
                            (u32(material) << 3) | (u32(!masked) << 4);
            if (slot==3 || slot==4) drawSourceCause=cause;
        }
        return ReuseDenied(bit,parking,ReuseSource,mixedBankDrift | wakingSources);
    }
    const unsigned end = disposalAttached.load(std::memory_order_acquire) ? PointCount : DeleteCall;
    for (unsigned i = 0; i < end; ++i)
        if (Word(sites[i].site) != installed[i]) {
            qualified = 0;
            Reject(HookChanged, tracked);
            return false;
        }
    if (!(qualified & bit) && !completedIndexed) return false;
    if (copySlots || captureWindow.renderer || ((liveCopySlots | awaitingCopyGx) & bit))
        return ReuseDenied(bit,parking,ReuseCopy);
    const u32 changed = Word(DriverSlot) != driver ? u32(DriverChanged) : CurrentMapChange();
    if (changed) {
        qualified &= ~bit;
        HoldSlots(changed, bit);
        return false;
    }
#ifdef NATIVE123_WIDE_FRAME
    if (frame.root) return ReuseDenied(bit,parking,ReuseWorker,frame.root);
    if ((waitingHandoff | idleBackings) & bit) return ReuseDenied(bit,parking,ReuseHandoff,waitingHandoff | idleBackings);
    if (!(closed & referenced & bit) || !lastReference[slot].node) return ReuseDenied(bit,parking,ReuseReference);
    if (!BothGxNodesIdle(Word(driver + 0x6b90))) return ReuseDenied(bit,parking,ReuseNodes);
    if (!DetachedReusable(slot,parking,completedIndexed)) return false;
    if (completedIndexed) {
        if (!CompletedIndexedWake(slot)) return false;
        if (claim) {
            // AcquireLocked consumes this qualification under the same retirement lock.
            wakingSources &= ~bit;
            savedWithdrawalSlots &= ~bit;
            qualified |= bit;
        }
    }
#endif
    return true;
}

bool Reusable(unsigned slot) {
    const Lock lock(stateLock);
    RecheckTerminalWake();
    drawReuseGate = 14;
    if (slot==5) StartRendererAttempt(false);
    const bool accepted = ReusableLocked(slot);
    rendererAttemptStamp = 0;
    RecordDrawGate(slot,accepted ? 15 : drawReuseGate);
    if (slot==5 && !accepted && driver)
        Qd22Gate(Qd22ProbeDenied,Word(driver+0x6b90),drawReuseGate);
    return accepted;
}

static void AcquireLocked(unsigned slot) {
    const u32 bit = 1u << slot;
    if (qualified & bit) {
        lastClaim = lastReference[slot];
        if (seenCopySlots & bit) ++reuseAfterCopy;
    }
    if (glyphSource.slot == slot) {
        wantedGlyph.store(0,std::memory_order_release);
        glyphSource = {};
    }
    detachedLeases[slot] = {};
    detachedUnknownSource &= ~bit;
    detachedLeasedSlots &= ~bit;
    savedWithdrawalSlots &= ~bit;
    mixedSourceBound &= ~bit;
    mixedSourceBanks[slot][0] = {};
    mixedSourceBanks[slot][1] = {};
    for (auto &owner : detachedOwners) owner.slots &= ~bit;
    ++detachedGenerations[slot];
    seenCopySlots &= ~bit;
    unprovedScopes &= ~bit;
    lastReference[slot] = {};
    postCopyReference[slot] = {};
    copyHolds[slot] = {};
    copyObservations[slot] = {};
    replacements[slot] = {};
    disposals[slot] = {};
    deleteStacks[slot] = 0;
    oldEntryDigests[slot] = 0;
    replayWatch.fetch_and(~bit, std::memory_order_release);
    disposalWatch.fetch_and(~bit, std::memory_order_release);
    pendingReplacements &= ~bit;
    replacementFollow &= ~bit;
    pendingDisposals &= ~bit;
    disposalFollow &= ~bit;
    cacheFollow &= ~bit;
    awaitingOwnerSlot &= ~bit;
    tracked &= ~bit;
    closed &= ~bit;
    pendingIndexedBackings &= ~bit;
    suspendedIndexedBackings &= ~bit;
    blocked &= ~bit;
    qualified &= ~bit;
    referenced &= ~bit;
    quiet[0] &= ~bit;
    quiet[1] &= ~bit;
    vertices[slot][0] = vertices[slot][1] = {};
    UpdateWatch();
}

#ifdef NATIVE123_WIDE_FRAME
void SetIdle(bool idle) {
    const Lock lock(stateLock);
    if (idle) childSwapArmed.store(false,std::memory_order_release);
    if (idle && !sceneIdle) {
        ResetEarlyChildren();
        ResetObservedAppends();
    }
    if (idle) for (auto &trace : alternateTraces)
        if (trace.origin.attempt.driver) trace.flags |= AlternateStopped;
    if (idle) {
        wantedGlyph.store(0,std::memory_order_release);
        queueDrawPending = {};
    }
    if (idle && !sceneIdle && driver && Qd22InSession(Word(driver+0x6b90),true))
        Qd22Keep(Qd22Idle,Word(driver+0x6b90),detachedGenerations[5],idleBackings,0);
    if (!idle && sceneIdle) {
        qd22Trace={};
        std::memset(&firstSourceAudit,0,sizeof(firstSourceAudit));
        firstSourceActive=nullptr;
        firstHeaderStamp=firstHeaderDriver=firstHeaderGeneration=0;
        Qd25ResetRoster();
        std::memset(&qd25Last,0,offsetof(Qd25LastFrame,indices));
        std::memset(&laterHeaderAudit,0,sizeof(laterHeaderAudit));
    }
    if (idle && !sceneIdle && queueHitTransition.highFrame && !queueHitTransition.lastActiveFrame) {
        const u32 floor = queueHitTransition.lowFrame ? queueHitTransition.lowFrame : queueHitTransition.highFrame;
        queueHitTransition.lastActiveFrame = driver==queueBudgetRecords[1].driver &&
            drawTraceLatest && s32(drawTraceLatest-floor)>=0 ? drawTraceLatest : floor;
    }
    sceneIdle = idle;
    lifecycleActive.store(!idle, std::memory_order_relaxed);
    if (idle) {
        lifecycleDelete = {};
        activeQueueWitness = nullptr;
    }
    if (idle) SuspendPendingIndexes();
    else ResumeBackings(idleBackings | suspendedIndexedBackings);
    UpdateWatch();
}

u32 IdleBackings() {
    const Lock lock(stateLock);
    return idleBackings;
}

bool Claim(unsigned slot, bool previouslyUsed) {
    const Lock lock(stateLock);
    if (previouslyUsed) RecheckTerminalWake();
    if (slot >= SlotCount || detachedGenerations[slot] == UINT32_MAX) return false;
    drawReuseGate = 14;
    QueueDrawClaim observation{};
    if (previouslyUsed && (FullWakeSlots & (1u<<slot))) queueDrawChecking = &observation;
    if (slot==5 && previouslyUsed) StartRendererAttempt(true);
    const bool accepted = previouslyUsed ? ReusableLocked(slot,false,true) : !(tracked & (1u << slot));
    rendererAttemptStamp = 0;
    queueDrawChecking = nullptr;
    RecordDrawGate(slot,accepted ? 15 : drawReuseGate);
    if (slot==5 && previouslyUsed && driver)
        Qd22Gate(accepted ? Qd22Reuse : Qd22ClaimDenied,Word(driver+0x6b90),accepted ? 15 : drawReuseGate);
    if (!accepted) return false;
    if (previouslyUsed && !detachedLeases[slot].generation && DrainedSavedReady(slot)) ++drainedSavedClaims;
    AcquireLocked(slot);
    const unsigned firstDepth = observation.checks[0]&255;
    const unsigned secondDepth = observation.checks[1]&255;
    const unsigned minimumDepth = slot==0 ? 4 : slot==1 ? 3 : 0;
    // Preserve the other check's depth if the roster changed between the two checks.
    if (observation.count==2 && (firstDepth>=minimumDepth || secondDepth>=minimumDepth)) {
        observation.driver = driver;
        observation.stamp = driver ? Word(driver+0x6b90) : 0;
        observation.slot = slot;
        observation.generation = detachedGenerations[slot];
        queueDrawPending = observation;
    }
    return true;
}
#else
void Acquire(unsigned slot) {
    const Lock lock(stateLock);
    AcquireLocked(slot);
}
#endif

bool HoldBacking(unsigned slot, BackingCheck check, unsigned object) {
    const Lock lock(stateLock);
    const u32 bit = 1u << slot;
    qualified &= ~bit;
    HoldSlots(check, bit, object);
    return false;
}

void BeginGlyphCall(unsigned slot, u32 renderer) {
    const Lock lock(stateLock);
    TouchMaterialPublications();
    StartGlyphSource(slot,renderer);
    glyphCall = 1u << slot;
    if (captureWindow.renderer == renderer) captureWindow.touched |= glyphCall;
}

void EndGlyphCall(bool restored) {
    const Lock lock(stateLock);
    if (!restored) {
        LoseCaptureScope(ScopeRestore, 0);
        HoldSlots(CacheCopy, WatchingSlots() | glyphCall);
    }
    FinishGlyphSource(restored);
    glyphCall = 0;
}

bool BeginDraw(unsigned slot, u32 renderer, u32 firstPayload, u32 secondPayload) {
    if (slot >= SlotCount) return false;
#ifdef NATIVE123_WIDE_FRAME
    static_assert(SlotCount == DamageDisplay::FrameBackingCount, "frame backing inventory");
    const u32 vertexBytes = DamageDisplay::FrameVertexBytes(slot);
#else
    constexpr u32 vertexBytes = 800;
#endif
    const Lock lock(stateLock);
    const u32 bit = 1u << slot;
    if (!(unprovedScopes & bit) && (glyphCall != bit || scopeRenderer != renderer)) {
        unprovedScopes |= bit;
        detachedUnknownSource |= bit;
        RecordScopeFailure(ScopeInitialization, bit, 0);
    }
    const u32 current = Word(DriverSlot);
    if (!driver && current + 0xa0 == renderer && Readable(current, 0x8a68)) driver = current;
    if (driver != current || current + 0xa0 != renderer || !driver || (closed & bit)) {
        HoldSlots(DriverChanged, bit);
        return false;
    }
    const u32 start = Word(0x010380e8), length = Word(0x010380ec), delta = Word(0x010621b8);
    if (mapLength) {
        if (const u32 changed = MapChange(start, length, delta)) {
            Reject(changed, bit);
            return false;
        }
    }
    const u32 payloads[] = {firstPayload, secondPayload};
    Span spans[2];
    for (unsigned i = 0; i < 2; ++i) {
        const u32 payload = payloads[i], physical = payload + delta;
        if (length < vertexBytes || payload < start || payload - start > length - vertexBytes) {
            HoldSlots(VertexVirtualRange, bit, i + 1); return false;
        }
        if (physical < 0x20000000 || physical > 0x28000000 - vertexBytes) {
            HoldSlots(VertexPhysicalRange, bit, i + 1); return false;
        }
        const u32 previous = vertices[slot][i].begin;
        if (previous && previous != physical) {
            HoldSlots(VertexAddressChanged, bit, i + 1); return false;
        }
        spans[i] = {physical, physical + vertexBytes};
        if (!previous && Overlap(spans[i].begin, spans[i].end, tracked & ~bit)) {
            HoldSlots(VertexOverlap, bit, i + 1); return false;
        }
    }
    if (spans[0].begin < spans[1].end && spans[1].begin < spans[0].end) {
        HoldSlots(VertexOverlap, bit, 2); return false;
    }
    mapStart = start;
    mapLength = length;
    mapDelta = delta;
    vertices[slot][0] = spans[0];
    vertices[slot][1] = spans[1];
    tracked |= bit;
    TouchMaterialPublications(bit);
    if (!(blocked & bit)) {
        const u32 stamp = Word(driver + 0x6b90);
        if (waitingHandoff && drawStamp != stamp) Reject(FrameStamp, bit);
        else {
            waitingHandoff |= bit;
            drawStamp = stamp;
        }
    }
    UpdateWatch();
    return true;
}

void Close(unsigned slot) {
    const Lock lock(stateLock);
    const u32 bit = 1u << slot;
    if (cacheFollow & ~closed & bit) {
        if (Word(DriverSlot) == driver) followStart[slot] = Word(driver + 0x6b90);
        else cacheFollow &= ~bit;
    }
    closed |= bit;
    UpdateWatch();
}

u32 Status(u32 *claim) {
    const Lock lock(stateLock);
    if (claim) std::memcpy(claim, &lastClaim, sizeof(lastClaim));
    return (backingObject << 24) | (qualified << 16) |
        ((blocked | liveCopySlots | awaitingCopyGx) << 8) | reason;
}

void ReadGxBudgetFrames(GxBudgetFrames &out) {
    const Lock lock(stateLock);
    out = gxBudgetFrames;
}

void ReadGxBudgetTrace(GxBudgetTrace &out) {
    const Lock lock(stateLock);
    out = gxBudget;
}

void ReadWorkerTrace(WorkerTrace &out) {
    const Lock lock(stateLock);
    out = workerTrace;
}

void ReadCacheTrace(CacheTrace &out) {
    const Lock lock(stateLock);
    out.empty = emptyCopies;
    out.held = heldCopies;
    out.pending = copySlots;
    out.liveCopies = liveCopySlots;
    out.awaitingGx = awaitingCopyGx;
    out.disposedCopies = disposedCopies;
    out.reuseAfterCopy = reuseAfterCopy;
    for (unsigned i = 0; i < SlotCount; ++i) {
        auto &slot = out.slots[i];
        slot.vertex[0] = vertices[i][0].begin;
        slot.vertex[1] = vertices[i][1].begin;
        std::memcpy(slot.gx, &lastReference[i], sizeof(lastReference[i]));
        slot.hold = copyHolds[i];
        std::memcpy(slot.postCopyGx, &postCopyReference[i], sizeof(postCopyReference[i]));
        slot.postCloseFrames = copyObservations[i].frames;
        slot.postCloseStamp = copyObservations[i].lastFrame;
        slot.ownerSlotStamp = copyObservations[i].ownerSlotFrame;
        out.replacements[i] = replacements[i];
        out.disposals[i] = disposals[i];
    }
    out.objectHistoryCount = objectHistoryCount;
    std::memcpy(out.objectHistory, objectHistory, sizeof(objectHistory));
    out.hardHeld = blocked;
    out.closed = closed;
    out.referenced = referenced;
    std::memcpy(out.quiet, quiet, sizeof(quiet));
    std::memcpy(out.gxFailures, firstListFailures, sizeof(firstListFailures));
    std::memcpy(out.reuseProgress, reuseProgress, sizeof(reuseProgress));
    std::memcpy(out.historyReplays, replayHistory, sizeof(replayHistory));
    std::memcpy(out.historyIdentities, identityHistory, sizeof(identityHistory));
    std::memcpy(out.indexBounds, firstIndexBounds, sizeof(firstIndexBounds));
    out.firstHandoffOverlap = firstHandoffOverlap;
    out.scope = scopeTrace;
    out.scope.unprovedSlots = unprovedScopes;
    u32 queue = 0, count = 0;
    const bool queueReadable = liveCopySlots && Word(DriverSlot) == driver &&
        ReadDeferredQueue(queue, count);
    u32 prefix[128];
    if (queueReadable)
        for (u32 i = 0; i < count; ++i) prefix[i] = Word(queue + 4 * i);
    for (unsigned i = 0; i < CacheObjectLimit; ++i) {
        auto &row = out.liveObjects[i];
        row = deferredCopies[i].trace;
        out.liveReplays[i] = deferredCopies[i].replay;
        out.liveIdentities[i] = deferredCopies[i].identity;
        if (!row.id) continue;
        // Sample addresses only. The address can already belong to a different generation.
        if (Readable(row.ownerSlot, 4))
            row.ownerAddressState = Word(row.ownerSlot) == row.cache ? AddressPresent : AddressAbsent;
        if (queueReadable) {
            row.queueAddressState = AddressAbsent;
            for (u32 j = 0; j < count; ++j)
                if (prefix[j] == row.cache) { row.queueAddressState = AddressPresent; break; }
        }
    }
    if (queueReadable && (Word(DriverSlot) != driver || queue != Word(driver + 0x6bf0) ||
                          count != Word(driver + 0x6bf4))) {
        for (auto &row : out.liveObjects) row.queueAddressState = AddressUnobserved;
    }
}
}
