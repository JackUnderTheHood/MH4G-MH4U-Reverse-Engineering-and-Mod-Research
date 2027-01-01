#include <CTRPluginFramework.hpp>
#include <atomic>
#include <math.h>
#include "charge_blade_gp.hpp"
#include "gp_circular_effect.hpp"
#include "diagnostics_v057.hpp"
#include "gp_opening_detector.hpp"
#include "gp_trigger_v829.hpp"

#include "gp_native_preflight.hpp"
#include "gp_native_abi_v048.hpp"
#include "gp_native_transaction_v068.hpp"
#include "gp_native_dispatch.hpp"
#include "gp_hook_policy.hpp"
#include "gp_consumer_attribution.hpp"
#include "gp_nested_consumer.hpp"
#include "gp_fragment_override_v044.hpp"
#include "gp_row_dependency_snapshot_v050.hpp"
#include "gp_five_event_feed_v061.hpp"
#include "gp_matrix_chain_v069.hpp"
#include "gp_writer_inputs_v070.hpp"
#include "gp_per_age_draw_v817_r1.hpp"
#include "gp_submit_boundary_v819.hpp"
#include "gp_sustained_basis_v820.hpp"
#include "gp_native_role_v822.hpp"
#include "gp_native_position_v825.hpp"
#include "gp_native_parent_v827.hpp"
#include "gp_dynamic_basis_v815.hpp"
#include "gp_order_route_v076.hpp"
#include "gp_sort_inputs_v792.hpp"
#include "gp_arc_placement_v077.hpp"
#include "gp_shell_basis_v079.hpp"
#include "gp_common_mount_v080.hpp"
#include "gp_five_event_partial_v062.hpp"
#include "gp_five_scope_batch_v064.hpp"
#include "gp_five_scope_close_v065.hpp"
#include "gp_b_native_list.hpp"

namespace CTRPluginFramework {
namespace {
// Traffic totals have no runtime readers. Keep event sequence numbers,
// guard failures, attribution and all restoration tokens live in every build.
inline __attribute__((always_inline)) void CountGpTraffic(std::atomic<u32>& counter) {
#ifdef MH4G_GP_TRACE_COUNTS
    counter.fetch_add(1,std::memory_order_relaxed);
#else
    (void)counter;
#endif
}
ProbeDiag::Record diag;
GpTriggerV829::Controller gpDetector;

std::atomic<u32> lifecycleGeneration{0};
// Runtime action identity must advance even after the first recorder closes.
std::atomic<u32> sustainGeneration{0};
void LifecycleBegin(u32 generation);
Hook managerHook, drawHook, submitHook, scopeOpenHook, scopeCloseHook, publicationHook, tag1Hook;
Hook writerObserverHook, composerObserverHook;
Hook privateEflPreloadHook;
std::atomic<u32> hookCallbacks{0}, hookManager{0}, hookThreadId{0};
std::atomic<u32> hookReentries{0}, hookThreadFailures{0}, hookManagerMismatches{0}, hookThreadMismatches{0};
std::atomic<u32> hookGpValidSamples{0}, hookGpReadFailures{0}, hookGpEdges{0};
std::atomic<u32> hookGpPlayer{0}, hookGpAnimation{0}, hookGpPackedTag{0}, hookGpFlags{0};
std::atomic<bool> nativeDispatchReady{false};
std::atomic<u32> nativeAttempts{0}, nativePasses{0}, nativeStage{0}, nativeRejectBits{0}, nativeDetailBits{0};
std::atomic<u32> nativePostStageLow{0}, nativePostStageHigh{0};
std::atomic<u32> nativeResource{0}, nativeOwner{0}, nativeRegisterReturn{0}, nativeDisposition{0};
std::atomic<u32> nativeFollowSamples{0}, nativeLinkedSamples{0}, nativeUnlinkedSamples{0};
std::atomic<u32> nativeOwnerStateFirst{0}, nativeOwnerStateLast{0}, nativeOwnerF0Last{0}, nativeOwner118Last{0};
std::atomic<u32> nativeRecordCountLast{0}, nativeRecordSerialFirst{0}, nativeRecordSerialLast{0};
std::atomic<u32> nativeGenerator{0}, nativeGeneratorVptr{0}, nativeGeneratorRow{0};
std::atomic<u32> nativeGeneratorStateFirst{0}, nativeGeneratorStateLast{0};
std::atomic<u32> nativeGeneratorSuccessMax{0}, nativeInstanceHead{0}, nativeInstanceSeen{0};
std::atomic<u32> nativeGenerator14{0}, nativeGenerator2C{0}, nativeGenerator30{0};
std::atomic<u32> nativeGenerator34{0}, nativeGenerator38{0}, nativeGenerator3C{0};
std::atomic<u32> nativeGeneratorF0{0}, nativeGeneratorF4{0};
std::atomic<u32> nativeGenerator138{0}, nativeGenerator13C{0}, nativeGenerator140{0}, nativeGenerator144{0};
std::atomic<u32> nativeInstanceCaptured{0}, nativeInstancePtr{0}, nativeInstanceOrdinal{0};
std::atomic<u32> nativeInstanceFlags{0}, nativeInstanceUpdate{0};
std::atomic<u32> nativeInstance20X{0}, nativeInstance20Y{0}, nativeInstance20Z{0};
std::atomic<u32> nativeInstance30X{0}, nativeInstance30Y{0}, nativeInstance30Z{0};
std::atomic<u32> nativeInstance40{0}, nativeInstance44{0}, nativeInstance48{0};
std::atomic<u32> nativeInstanceD0X{0}, nativeInstanceD0Y{0}, nativeInstanceD0Z{0};
std::atomic<u32> nativeInstanceE0X{0}, nativeInstanceE0Y{0}, nativeInstanceE0Z{0};
std::atomic<u32> nativeInstanceF0{0}, nativeInstanceF4{0}, nativeInstance104{0};
std::atomic<u32> nativeResourceRows{0}, nativeResourceRow0_0{0}, nativeResourceRow0_1{0};
std::atomic<u32> nativeResourceRow0_2{0}, nativeResourceRow0_3{0};
std::atomic<u32> postSetupCaptured{0}, postSetupOwnerVptr{0}, postSetupOwnerState{0};
std::atomic<u32> postSetupOwnerParent{0}, postSetupOwnerLogicalIndex{0}, postSetupOwnerResource{0};
std::atomic<u32> postSetupOwnerF0{0}, postSetupOwner118{0}, postSetupRecordCount{0};
std::atomic<u32> postSetupRecordArray{0}, postSetupGenerator{0}, postSetupOwner228{0};
std::atomic<u32> postSetupResourcePayload{0}, postSetupResourceRows{0};
std::atomic<u32> postSetupFrameworkMagic{0}, postSetupFrameworkStatus{0};
std::atomic<u32> postSetupFrameworkSavedOwner{0}, postSetupResidentMagic{0};
u32 dependencyDescriptorBase=0, dependencyRecordBase=0, dependencyCounts=0;
u32 dependencyFirstNonreadyRow=GpRowDependency::NoRow, dependencyFirstNonreadyStatus=0;
u32 dependencyDescriptors[GpRowDependency::DescriptorWords]{};
u32 dependencyRecords[GpRowDependency::RecordWords]{};
std::atomic<u32> dependencySnapshotResult{0};
std::atomic<u32> namePreloadSlot{0}, namePreloadAttempts{0}, namePreloadSuccessMask{0};
std::atomic<u32> namePreloadResults[ProbeDiag::PrivatePreloadCount];
std::atomic<u32> earlyCallbacks{0}, earlyTargetCallbacks{0}, earlyReentries{0};
std::atomic<u32> earlyThreadId{0}, earlyThreadFailures{0};
std::atomic<u32> earlyObject{0}, earlyStream{0}, earlyOriginalResult{0};
std::atomic<u32> earlyManager{0}, earlyOrder{0};
std::atomic_flag earlyBusy=ATOMIC_FLAG_INIT;
std::atomic<u32> nativeOwnerXFirst{0}, nativeOwnerYFirst{0}, nativeOwnerZFirst{0};
std::atomic<u32> nativeRecordXFirst{0}, nativeRecordYFirst{0}, nativeRecordZFirst{0};
std::atomic<u32> nativeOwnerXLast{0}, nativeOwnerYLast{0}, nativeOwnerZLast{0};
std::atomic<u32> nativeRecordXLast{0}, nativeRecordYLast{0}, nativeRecordZLast{0};
std::atomic<u32> nativeOwner180{0}, nativeOwner184{0}, nativeOwner188{0}, nativeOwner18C{0};
std::atomic<u32> nativeOwner190{0}, nativeOwner194{0}, nativeOwner198{0}, nativeOwner19C{0};
std::atomic<u32> nativeTransform00{0}, nativeTransform04{0}, nativeTransform08{0}, nativeTransform0C{0};
std::atomic<u32> nativeTransform10{0}, nativeTransform14{0}, nativeTransform18{0}, nativeTransform1C{0};
std::atomic<u32> nativeTransform20{0}, nativeTransform24{0}, nativeTransform28{0}, nativeTransform2C{0};
std::atomic<u32> nativeTransform30{0}, nativeTransform34{0}, nativeTransform38{0}, nativeTransform3C{0};
std::atomic<u32> nativeTransform80{0}, nativeTransform84{0}, nativeTransform88{0}, nativeTransform8C{0};
std::atomic<u32> nativeTransformE0{0}, nativeTransformE4{0}, nativeTransformE8{0};
std::atomic<u32> nativeTransformFC{0}, nativeTransform10C{0}, nativeTransform110{0};
std::atomic<u32> nativeTransformCaptured{0};
std::atomic<u32> nativeShield{0}, nativeShieldVptr{0}, nativeShieldTransformCaptured{0};
std::atomic<u32> nativeShieldB0_00{0}, nativeShieldB0_04{0}, nativeShieldB0_08{0}, nativeShieldB0_0C{0};
std::atomic<u32> nativeShieldB0_10{0}, nativeShieldB0_14{0}, nativeShieldB0_18{0}, nativeShieldB0_1C{0};
std::atomic<u32> nativeShieldB0_20{0}, nativeShieldB0_24{0}, nativeShieldB0_28{0}, nativeShieldB0_2C{0};
std::atomic<u32> nativeShieldB0_30{0}, nativeShieldB0_34{0}, nativeShieldB0_38{0}, nativeShieldB0_3C{0};
std::atomic<u32> drawHookCallbacks{0}, drawTargetCallbacks{0}, drawTargetReentries{0};
std::atomic<u32> drawTargetThreadId{0}, drawTargetThreadFailures{0}, drawTargetThreadMismatches{0};
std::atomic<u32> drawTargetCaptured{0}, drawTargetGenerator{0}, drawTargetContext{0};
std::atomic<u32> drawTargetAlpha{0}, drawTargetOwner{0};
std::atomic<u32> submitHookCallbacks{0}, submitTargetCallbacks{0};
std::atomic<u32> submitTargetThreadFailures{0}, submitTargetThreadMismatches{0};
std::atomic<u32> submitTargetCaptured{0}, submitTargetContext{0}, submitTargetType{0};
std::atomic<u32> submitTargetColor{0}, submitTargetContext1BC{0}, submitTargetParam{0};
std::atomic<u32> submitActiveThread{0};
std::atomic<u32> scopeActiveThread{0}, scopeActiveContext{0};
std::atomic<u32> scopePendingThread{0}, scopePendingContext{0};
std::atomic<u32> scopeOpenCallbacks{0}, scopeCloseCallbacks{0};
std::atomic<u32> scopeTargetOpenCallbacks{0}, scopeTargetCloseCallbacks{0};
std::atomic<u32> scopeThreadFailures{0}, scopeThreadMismatches{0};
std::atomic<u32> scopeContextMismatches{0}, scopePairMismatches{0};
std::atomic<u32> scopeCaptured{0};
struct ScopeSnapshot {
    u32 pair=0, context=0, openLr=0, closeLr=0;
    u32 openPreFlags=0, openPostFlags=0, openCursor=0, openEnd=0, listBase=0;
    u32 openCount=0, openBaseline=0, closeFlags=0, closeCursor=0, closeCount=0, closeBaseline=0;
    u32 selectorWord=0, routeFlags=0, registry=0, binding=0, subbinding=0;
    u32 state1A0=0, state1B8=0, state1C0=0, state1C8=0;
    u32 state1CC=0, state1D0=0, state1D4=0, state1D8=0;
    u32 listWord0=0, listWord1=0, command[8]{}, cycle=0, thread=0;
} scopeSnapshot;
std::atomic<u32> consumerHookCallbacks{0}, consumerReentries{0};
std::atomic<u32> consumerThreadFailures{0}, consumerThreadMismatches{0};
std::atomic<u32> consumerCycleMismatches{0}, consumerContextMismatches{0};
std::atomic<u32> consumerInvalidActiveRanges{0};
std::atomic<u32> consumerTargetCallbacks{0}, consumerCaptured{0};
std::atomic<u32> consumerCallbackClaimed{0};
struct ConsumerSnapshot {
    u32 cycle=0, thread=0, manager=0, context=0, listBase=0, listCount=0, listValid=0;
    u32 entry=0, entryWord0=0, entryWord1=0, pointerMatches=0, exactMatches=0;
    u32 gate8A60=0, gate8A61=0, returned=0, postGate8A60=0, postGate8A61=0;
    u32 activeIndex=0, activeDescriptor=0, activeCursor=0, activeEnd=0, activeValid=0;
    u32 activeEntryWord0=0, activeEntryWord1=0, activePointerMatch=0, activeExactMatch=0;
    u32 postActiveIndex=0, postActiveCursor=0;
    u32 contextMatch=0, activeMatchEntry=0, lr=0, publicationGeneration=0;
} consumerSnapshot;
GpNestedConsumer::Result nestedConsumerSnapshot;
std::atomic<u32> tag1ObserveActive{0}, tag1ExpectedCommand{0}, tag1ExpectedThread{0};
std::atomic<u32> tag1ExpectedManager{0}, tag1ExpectedStateCache{0}, tag1ExpectedState{0}, tag1ExpectedCycle{0};
std::atomic<u32> tag1BeforeCallbacks{0}, tag1AfterCallbacks{0};
std::atomic<u32> tag1ThreadFailures{0}, tag1ThreadMismatches{0};
std::atomic<u32> tag1TargetCallbacks{0}, tag1AfterTargetCallbacks{0};
std::atomic<u32> tag1Captured{0}, tag1Pending{0}, tag1PendingMismatches{0};
std::atomic<u32> tag1StreamCaptured{0}, tag1StreamPending{0};
std::atomic<u32> fragmentOverrideAttempts{0}, fragmentOverridePasses{0}, fragmentOverrideReject{0};
std::atomic<u32> fragmentOverrideOldCursor{0}, fragmentOverrideNewCursor{0};
std::atomic<u32> fragmentOverrideOldTarget{0}, fragmentOverrideNewTarget{0}, fragmentOverrideRestore{0};
struct Tag1Snapshot {
    u32 callback=0, thread=0, callSite=0, consumerCycle=0, manager=0;
    u32 stateCache=0, state=0, command=0, commandWord0=0;
    u32 cacheBefore=0, cursorBefore=0, cacheAfter=0, cursorAfter=0;
    u32 expectedCommand=0, expectedThread=0, returned=0, cacheHit=0;
    u32 drawBlockStraightLine=0;
    u32 streamBase=0, streamWords[60]{};
} tag1Snapshot;
std::atomic<u32> publicationHookCallbacks{0}, publicationReentries{0};
std::atomic<u32> publicationThreadFailures{0}, publicationContextMismatches{0};
std::atomic<u32> publicationCaptured{0};
struct PublicationSnapshot {
    u32 returned=0, generation=0, thread=0, manager=0, context=0;
    u32 listBase=0, listCount=0, listValid=0;
    u32 entry=0, entryWord0=0, entryWord1=0, pointerMatches=0, exactMatches=0;
    u32 consumerWatermark=0;
} publicationSnapshot;
std::atomic<u32> normalizerHookCallbacks{0}, normalizerReentries{0};
std::atomic<u32> normalizerThreadFailures{0}, normalizerContextMismatches{0};
std::atomic<u32> normalizerTargetCallbacks{0}, normalizerCaptured{0};
struct TargetListState {
    u32 flags=0, base=0, count=0, valid=0, pointerMatches=0, exactMatches=0;
};
struct NormalizerSnapshot {
    u32 callback=0, thread=0, lr=0, publicationGeneration=0, context=0;
    TargetListState entry, exit;
    u32 returned=0, transitionAtEntry=0, transitionAtExit=0;
} normalizerSnapshot;
std::atomic<u32> batchCompileCallbacks{0}, batchCompileReentries{0};
std::atomic<u32> batchCompileThreadFailures{0}, batchCompileThreadMismatches{0};
std::atomic<u32> batchCompileContextMismatches{0}, batchCompileTargetCallbacks{0};
std::atomic<u32> batchCompileCaptured{0};
struct BatchOutputState {
    u32 base=0, count=0, valid=0, matches=0, entry=0, entryWord0=0, entryWord1=0;
    u32 command[8]{};
};
struct BatchCompileSnapshot {
    u32 callback=0, thread=0, lr=0, context=0, listBase=0, currentCount=0, baseline=0;
    u32 suffixStart=0, suffixCount=0, suffixValid=0, targetOrdinal=0, targetEntry=0;
    u32 targetEntryWord0=0, targetEntryWord1=0, pointerMatches=0, exactMatches=0;
    u32 returned=0, batch=0;
    BatchOutputState output;
} batchCompileSnapshot;
std::atomic<u32> batchReemitCallbacks{0}, batchReemitReentries{0};
std::atomic<u32> batchReemitThreadFailures{0}, batchReemitThreadMismatches{0};
std::atomic<u32> batchReemitContextMismatches{0}, batchReemitBatchMismatches{0};
std::atomic<u32> batchReemitTargetCallbacks{0}, batchReemitCaptured{0};
struct BatchReemitSnapshot {
    u32 callback=0, thread=0, lr=0, context=0, batch=0, beforeCount=0, afterCount=0;
    BatchOutputState output;
    u32 returned=0;
} batchReemitSnapshot;
std::atomic<bool> nativeFollowClosed{false};
std::atomic_flag hookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag drawHookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag consumerHookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag publicationHookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag normalizerHookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag batchCompileHookBusy=ATOMIC_FLAG_INIT;
std::atomic_flag batchReemitHookBusy=ATOMIC_FLAG_INIT;
std::atomic<bool> nativeAttempted{false};
File traceFile;
bool traceOpen = false;

// V061 is a parallel, read-only observer.  It reuses the existing hook owners
// and never calls ApplyFragmentOverride or writes the guest command stream.
GpFiveEventV061::Trace fiveEventTrace;
std::atomic<u32> fiveEventStates[GpFiveEventV061::Capacity];
std::atomic<u32> fiveActiveSlot{0}, fiveTag1PendingSlot{0};
std::atomic<u32> fiveTag1PendingThread{0}, fiveTag1SuppressedDepth{0};
std::atomic<u32> fiveModelSerial{0}, fiveModelCallbacks{0};
std::atomic<u32> fiveTraceEpoch{0}, fiveSnapshotSequence{0};
std::atomic_flag fiveTraceSnapshotBusy=ATOMIC_FLAG_INIT;
std::atomic<u32> fiveClaimedMask{0}, fiveCommandMask{0}, fiveListedMask{0}, fiveDrawBlockMask{0};
std::atomic<u32> fiveRejectedRowIdentity{0}, fiveRejectedThread{0}, fiveRejectedReentry{0};
std::atomic<u32> fiveRejectedDuplicate{0}, fiveRejectedScope{0}, fiveRejectedCommand{0};
std::atomic<u32> fiveRejectedTag1{0}, fiveRejectedDrawBlock{0};
File fiveEventFile;
bool fiveEventTraceOpen = false;
void SaveFiveEventTrace();
GpMatrixChainV069::Trace matrixChainTrace;
std::atomic<u32> matrixChainStates[GpMatrixChainV069::Capacity];
std::atomic<u32> matrixChainPreMask{0}, matrixChainSubmitMask{0}, matrixChainPostMask{0};
std::atomic<u32> matrixChainRejectedIdentity{0}, matrixChainSnapshotSequence{0};
File matrixChainFile;
bool matrixChainTraceOpen = false;
void SaveMatrixChainTrace();
GpWriterInputsV070::Trace writerInputTrace;
std::atomic<u32> writerInputStates[GpWriterInputsV070::Capacity];
std::atomic<u32> writerInputPreMask{0},writerInputSubmitMask{0},writerInputCompleteMask{0};
std::atomic<u32> writerInputRejectedIdentity{0},writerInputSnapshotSequence{0};
File writerInputFile;
bool writerInputTraceOpen=false;
GpPerAgeDrawV817R1::Trace perAgeTrace;
GpPerAgeDrawV817R1::Trace perAgeSnapshot;
std::atomic<u32> perAgeWriterCount{0},perAgeComposerCount{0},perAgeDrawCount{0};
std::atomic<u32> perAgeWriterOverflow{0},perAgeComposerOverflow{0},perAgeDrawOverflow{0};
std::atomic<u32> perAgeRejectedIdentity{0},perAgeSnapshotSequence{0},perAgeSequence{0};
std::atomic<u32> perAgeWriterStates[GpPerAgeDrawV817R1::Capacity];
std::atomic<u32> perAgeComposerStates[GpPerAgeDrawV817R1::Capacity];
std::atomic<u32> perAgeDrawStates[GpPerAgeDrawV817R1::Capacity];
std::atomic<u32> perAgeActiveDrawToken{0};
std::atomic_flag perAgeSnapshotBusy=ATOMIC_FLAG_INIT;
File perAgeFile;
bool perAgeTraceOpen=false;
void SavePerAgeTrace();
GpDynamicBasisV815::Trace dynamicBasisTrace;
std::atomic<u32> dynamicBasisAttemptsMask{0},dynamicBasisAppliedMask{0};
std::atomic<u32> dynamicBasisCompleteMask{0},dynamicBasisRejectedMask{0};
std::atomic<u32> dynamicBasisSequence{0},dynamicBasisAnchorReady{0};
u32 dynamicBasisAnchor[9]{};
u32 dynamicBasisTranslationAnchor[3]{};
std::atomic_flag dynamicBasisSaveBusy=ATOMIC_FLAG_INIT;
File dynamicBasisFile;
bool dynamicBasisTraceOpen=false;
void SaveDynamicBasisTrace();
GpCommonMountV080::Trace commonMountTrace;
std::atomic<u32> commonMountState{GpCommonMountV080::Empty};
std::atomic<u32> commonMountAppliedMask{0},commonMountCompleteMask{0};
File commonMountFile;
bool commonMountTraceOpen=false;
void SaveCommonMountTrace();
GpOrderRouteV076::Trace orderRouteTrace;
std::atomic<u32> orderRouteMask{0}, orderRouteCompleteMask{0};
std::atomic<u32> orderRouteSequence{0}, orderRouteRejectedDuplicate{0};
File orderRouteFile;
bool orderRouteTraceOpen=false;
void SaveOrderRouteTrace();
GpSortInputsV792::Trace sortInputTrace;
GpSortInputsV792::Trace sortInputSnapshot;
std::atomic<u32> sortCurrentSlot{GpSortInputsV792::Invalid};
std::atomic<u32> sortActionCount{0},sortOverflowActions{0};
std::atomic<u32> sortSnapshotSequence{0},sortLockContentions{0};
std::atomic<u32> sortKeyBuilderIdentity{0},sortDeferredSnapshots{0};
std::atomic_flag sortInputBusy=ATOMIC_FLAG_INIT;
File sortInputFile;
bool sortInputTraceOpen=false;
void SaveSortInputTrace();
GpArcPlacementV077::Trace arcPlacementTrace;
std::atomic<u32> arcPlacementAttemptsMask{0},arcPlacementAppliedMask{0};
std::atomic<u32> arcPlacementCompleteMask{0},arcPlacementRejectedMask{0};
std::atomic<u32> arcPlacementSequence{0},arcPlacementAnchorReady{0};
std::atomic<u32> arcPlacementTokens[GpFiveEventV061::Capacity];
std::atomic<u32> shellBasisTokens[GpShellBasisV079::Capacity];
u32 arcPlacementAnchor[3]{};
std::atomic_flag arcPlacementSaveBusy=ATOMIC_FLAG_INIT;
File arcPlacementFile;
bool arcPlacementTraceOpen=false;
void SaveArcPlacementTrace();
GpShellBasisV079::Trace shellBasisTrace;
std::atomic<u32> shellBasisCapturedMask{0},shellBasisCompletedMask{0};
std::atomic<u32> shellBasisRejectedMask{0},shellBasisRejectedIdentity{0};
std::atomic<u32> shellBasisStates[GpShellBasisV079::Capacity];
std::atomic<u32> shellBasisSequence{0};
File shellBasisFile;
bool shellBasisTraceOpen=false;
void SaveShellBasisTrace();

void SaveWriterInputTrace();


struct FivePublicationAtomic {
    std::atomic<u32> attempts{0}, sourceMask{0};
    std::atomic<u32> postPublicationAttempts{0}, preConsumerAttempts{0};
    std::atomic<u32> globalValidAttempts{0}, activeValidAttempts{0};
    std::atomic<u32> lastGeneration{0}, lastManager{0};
    std::atomic<u32> lastGlobalListBase{0}, lastGlobalListCount{0}, lastGlobalValid{0};
    std::atomic<u32> lastActiveIndex{GpFiveEventV061::Invalid};
    std::atomic<u32> lastActiveCursor{0}, lastActiveEnd{0}, lastActiveValid{0};
    std::atomic<u32> globalEntriesScanned{0}, activeEntriesScanned{0};
    std::atomic<u32> globalPointerMatches{0}, globalContentMatches{0};
    std::atomic<u32> globalKeyMatches{0}, globalExactMatches{0};
    std::atomic<u32> activePointerMatches{0}, activeContentMatches{0};
    std::atomic<u32> activeKeyMatches{0}, activeExactMatches{0};
    std::atomic<u32> commandSelfChangedMask{0};
    std::atomic<u32> firstGlobalKeyEntry{0}, firstGlobalKeyCommand{0};
    std::atomic<u32> firstGlobalKeyChangedMask{0};
    std::atomic<u32> firstActiveKeyEntry{0}, firstActiveKeyCommand{0};
    std::atomic<u32> firstActiveKeyChangedMask{0};
    std::atomic<u32> originalCommandHash{0}, lastCommandHash{0};
    std::atomic<u32> globalHashMatches{0}, activeHashMatches{0};

    void Reset() {
        attempts.store(0,std::memory_order_relaxed);
        sourceMask.store(0,std::memory_order_relaxed);
        postPublicationAttempts.store(0,std::memory_order_relaxed);
        preConsumerAttempts.store(0,std::memory_order_relaxed);
        globalValidAttempts.store(0,std::memory_order_relaxed);
        activeValidAttempts.store(0,std::memory_order_relaxed);
        lastGeneration.store(0,std::memory_order_relaxed);
        lastManager.store(0,std::memory_order_relaxed);
        lastGlobalListBase.store(0,std::memory_order_relaxed);
        lastGlobalListCount.store(0,std::memory_order_relaxed);
        lastGlobalValid.store(0,std::memory_order_relaxed);
        lastActiveIndex.store(GpFiveEventV061::Invalid,std::memory_order_relaxed);
        lastActiveCursor.store(0,std::memory_order_relaxed);
        lastActiveEnd.store(0,std::memory_order_relaxed);
        lastActiveValid.store(0,std::memory_order_relaxed);
        globalEntriesScanned.store(0,std::memory_order_relaxed);
        activeEntriesScanned.store(0,std::memory_order_relaxed);
        globalPointerMatches.store(0,std::memory_order_relaxed);
        globalContentMatches.store(0,std::memory_order_relaxed);
        globalKeyMatches.store(0,std::memory_order_relaxed);
        globalExactMatches.store(0,std::memory_order_relaxed);
        activePointerMatches.store(0,std::memory_order_relaxed);
        activeContentMatches.store(0,std::memory_order_relaxed);
        activeKeyMatches.store(0,std::memory_order_relaxed);
        activeExactMatches.store(0,std::memory_order_relaxed);
        commandSelfChangedMask.store(0,std::memory_order_relaxed);
        firstGlobalKeyEntry.store(0,std::memory_order_relaxed);
        firstGlobalKeyCommand.store(0,std::memory_order_relaxed);
        firstGlobalKeyChangedMask.store(0,std::memory_order_relaxed);
        firstActiveKeyEntry.store(0,std::memory_order_relaxed);
        firstActiveKeyCommand.store(0,std::memory_order_relaxed);
        firstActiveKeyChangedMask.store(0,std::memory_order_relaxed);
        originalCommandHash.store(0,std::memory_order_relaxed);
        lastCommandHash.store(0,std::memory_order_relaxed);
        globalHashMatches.store(0,std::memory_order_relaxed);
        activeHashMatches.store(0,std::memory_order_relaxed);
    }

    GpFivePartialV062::PublicationDiagnostic Copy(u32 state, u32 actionGeneration,
                                                  u32 row) const {
        using GpFivePartialV062::PublicationDiagnostic;
        PublicationDiagnostic out;
        out.state=state;
        out.actionGeneration=actionGeneration;
        out.operationalRow=row;
        out.publicationAttempts=attempts.load(std::memory_order_acquire);
        out.sourceMask=sourceMask.load(std::memory_order_relaxed);
        out.postPublicationAttempts=postPublicationAttempts.load(std::memory_order_relaxed);
        out.preConsumerAttempts=preConsumerAttempts.load(std::memory_order_relaxed);
        out.globalValidAttempts=globalValidAttempts.load(std::memory_order_relaxed);
        out.activeValidAttempts=activeValidAttempts.load(std::memory_order_relaxed);
        out.lastGeneration=lastGeneration.load(std::memory_order_relaxed);
        out.lastManager=lastManager.load(std::memory_order_relaxed);
        out.lastGlobalListBase=lastGlobalListBase.load(std::memory_order_relaxed);
        out.lastGlobalListCount=lastGlobalListCount.load(std::memory_order_relaxed);
        out.lastGlobalValid=lastGlobalValid.load(std::memory_order_relaxed);
        out.lastActiveIndex=lastActiveIndex.load(std::memory_order_relaxed);
        out.lastActiveCursor=lastActiveCursor.load(std::memory_order_relaxed);
        out.lastActiveEnd=lastActiveEnd.load(std::memory_order_relaxed);
        out.lastActiveValid=lastActiveValid.load(std::memory_order_relaxed);
        out.globalEntriesScanned=globalEntriesScanned.load(std::memory_order_relaxed);
        out.activeEntriesScanned=activeEntriesScanned.load(std::memory_order_relaxed);
        out.globalPointerMatches=globalPointerMatches.load(std::memory_order_relaxed);
        out.globalContentMatches=globalContentMatches.load(std::memory_order_relaxed);
        out.globalKeyMatches=globalKeyMatches.load(std::memory_order_relaxed);
        out.globalExactMatches=globalExactMatches.load(std::memory_order_relaxed);
        out.activePointerMatches=activePointerMatches.load(std::memory_order_relaxed);
        out.activeContentMatches=activeContentMatches.load(std::memory_order_relaxed);
        out.activeKeyMatches=activeKeyMatches.load(std::memory_order_relaxed);
        out.activeExactMatches=activeExactMatches.load(std::memory_order_relaxed);
        out.commandSelfChangedMask=commandSelfChangedMask.load(std::memory_order_relaxed);
        out.firstGlobalKeyEntry=firstGlobalKeyEntry.load(std::memory_order_acquire);
        if (out.firstGlobalKeyEntry==GpFiveEventV061::Invalid) out.firstGlobalKeyEntry=0;
        out.firstGlobalKeyCommand=firstGlobalKeyCommand.load(std::memory_order_relaxed);
        out.firstGlobalKeyChangedMask=firstGlobalKeyChangedMask.load(std::memory_order_relaxed);
        out.firstActiveKeyEntry=firstActiveKeyEntry.load(std::memory_order_acquire);
        if (out.firstActiveKeyEntry==GpFiveEventV061::Invalid) out.firstActiveKeyEntry=0;
        out.firstActiveKeyCommand=firstActiveKeyCommand.load(std::memory_order_relaxed);
        out.firstActiveKeyChangedMask=firstActiveKeyChangedMask.load(std::memory_order_relaxed);
        out.originalCommandHash=originalCommandHash.load(std::memory_order_relaxed);
        out.lastCommandHash=lastCommandHash.load(std::memory_order_relaxed);
        out.globalHashMatches=globalHashMatches.load(std::memory_order_relaxed);
        out.activeHashMatches=activeHashMatches.load(std::memory_order_relaxed);
        return out;
    }
};

GpFivePartialV062::Trace fivePartialTrace;
FivePublicationAtomic fivePublicationDiagnostics[GpFivePartialV062::Capacity][2];
std::atomic<u32> fivePartialCommandMask{0}, fivePartialPublicationAttemptMask{0};
std::atomic<u32> fivePartialPublicationCalls{0}, fivePartialSnapshotSequence{0};
File fivePartialFile;
bool fivePartialTraceOpen=false;
void SaveFivePartialTrace();


GpFiveScopeBatchV064::Trace fiveBatchTrace;
GpFiveScopeBatchV064::Trace fiveBatchSaveCopy;
GpFiveScopeBatchV064::CompileRecord fiveBatchWorking;
std::atomic<u32> fiveBatchReservedSlots{0}, fiveBatchCapturedSlotsMask{0};
std::atomic<u32> fiveBatchTargetCallbacks{0};
std::atomic<u32> fiveBatchEntryScopeOpenMask{0}, fiveBatchEntryPreCommandMask{0};
std::atomic<u32> fiveBatchEntryCommandSnapshotMask{0}, fiveBatchCandidateRowsMask{0};
std::atomic<u32> fiveBatchEntryExactRowsMask{0}, fiveBatchAmbiguousRowsMask{0};
std::atomic<u32> fiveBatchInvalidSuffixes{0}, fiveBatchOverflow{0};
std::atomic<u32> fiveBatchSnapshotSequence{0};
std::atomic<u32> fiveBatchHookCodeOk{0}, fiveBatchHookEnableAttempted{0};
std::atomic<u32> fiveBatchHookEnableResult{0}, fiveBatchHookEnabled{0};
std::atomic<u32> fiveBatchEpochMismatches{0}, fiveBatchPublishContentions{0};
std::atomic_flag fiveBatchPublishBusy=ATOMIC_FLAG_INIT;
File fiveBatchFile;
bool fiveBatchTraceOpen=false;
void SaveFiveBatchTrace();
void SaveFiveBatchTrace();

GpFiveScopeCloseV065::Trace fiveCloseDiffTrace;
GpFiveScopeCloseV065::Trace fiveCloseDiffSaveCopy;
std::atomic<u32> fiveCloseDiffPreMask{0}, fiveCloseDiffPostMask{0};
std::atomic<u32> fiveCloseDiffComparableMask{0}, fiveCloseDiffStableMask{0};
std::atomic<u32> fiveCloseDiffPairChangedRowsMask{0}, fiveCloseDiffBodyChangedRowsMask{0};
std::atomic<u32> fiveCloseDiffScalarChangedRowsMask{0};
std::atomic<u32> fiveCloseDiffReentries{0}, fiveCloseDiffThreadFailures{0};
std::atomic<u32> fiveCloseDiffIdentityFailures{0}, fiveCloseDiffDuplicateRows{0};
std::atomic<u32> fiveCloseDiffEpochMismatches{0}, fiveCloseDiffPostCaptureFailures{0};
std::atomic<u32> fiveCloseDiffSnapshotSequence{0};
std::atomic<u32> fiveCloseDiffActiveMask{0};
File fiveCloseDiffFile;
bool fiveCloseDiffTraceOpen=false;
void SaveFiveCloseDiffTrace();

bool ObjectRange(u32 address, u32 extent) {
    return !(address & 3) && address >= 0x08000000 && address <= 0x40000000 - extent;
}

bool StaticImageRange(u32 address, u32 extent) {
    return !(address & 3) && address >= 0x00100000 && address <= 0x01100000 - extent;
}

u32 ReadMappedWord(u32 address) {
    return *reinterpret_cast<volatile const u32 *>(address);
}


float CommonMountAbs(float value) { return value<0.0f ? -value : value; }

void CommonMountReset(u32 generation,u32 packedTag,u32 flags) {
    using namespace GpCommonMountV080;
    commonMountTrace=Trace();
    const u64 title=Process::GetTitleID();
    commonMountTrace.titleLow=u32(title); commonMountTrace.titleHigh=u32(title>>32);
    commonMountTrace.actionGeneration=generation;
    commonMountTrace.actionPackedTag=packedTag; commonMountTrace.actionFlags=flags;
    commonMountAppliedMask.store(0,std::memory_order_relaxed);
    commonMountCompleteMask.store(0,std::memory_order_relaxed);
    commonMountState.store(Empty,std::memory_order_release);
}

void CommonMountReject(u32 reason) {
    using namespace GpCommonMountV080;
    if(commonMountTrace.reject==None) commonMountTrace.reject=reason;
    commonMountTrace.state=Failed;
    commonMountState.store(Failed,std::memory_order_release);
}

bool CommonMountNormalizeAddress(u32 address,u32 *output) {
    if(!address || !ObjectRange(address,16*sizeof(u32))) return false;
    if(ReadMappedWord(address+3*4)!=0 || ReadMappedWord(address+7*4)!=0 ||
       ReadMappedWord(address+11*4)!=0 || ReadMappedWord(address+15*4)!=0x3F800000) return false;
    union BitsFloat { u32 bits; float value; } source[9],normalized[9];
    static const u32 index[9]={0,1,2,4,5,6,8,9,10};
    for(u32 i=0;i<9;++i) source[i].bits=ReadMappedWord(address+index[i]*4);
    for(u32 r=0;r<3;++r) {
        const float length2=source[r*3+0].value*source[r*3+0].value+
                            source[r*3+1].value*source[r*3+1].value+
                            source[r*3+2].value*source[r*3+2].value;
        if(!(length2>0.000001f && length2<1000000000000.0f)) return false;
        const float inverse=1.0f/sqrtf(length2);
        for(u32 c=0;c<3;++c) normalized[r*3+c].value=source[r*3+c].value*inverse;
    }
    for(u32 a=0;a<3;++a) for(u32 b=0;b<3;++b) {
        const float dot=normalized[a*3+0].value*normalized[b*3+0].value+
                        normalized[a*3+1].value*normalized[b*3+1].value+
                        normalized[a*3+2].value*normalized[b*3+2].value;
        if(CommonMountAbs(dot-(a==b?1.0f:0.0f))>0.001f) return false;
    }
    const float determinant=
        normalized[0].value*(normalized[4].value*normalized[8].value-normalized[5].value*normalized[7].value)-
        normalized[1].value*(normalized[3].value*normalized[8].value-normalized[5].value*normalized[6].value)+
        normalized[2].value*(normalized[3].value*normalized[7].value-normalized[4].value*normalized[6].value);
    if(CommonMountAbs(determinant-1.0f)>0.001f) return false;
    for(u32 i=0;i<9;++i) output[i]=normalized[i].bits;
    return true;
}

bool CommonMountBasisNear(const u32 *left,const u32 *right) {
    union BitsFloat { u32 bits; float value; } a,b;
    for(u32 i=0;i<9;++i) { a.bits=left[i]; b.bits=right[i]; if(CommonMountAbs(a.value-b.value)>0.001f) return false; }
    return true;
}

bool CommonMountPrepare(const GpFiveEventV061::Event &event,const u32 *sourceAnchor,u32 *targetAnchor) {
    using namespace GpCommonMountV080;
    u32 expected=Empty;
    if(!commonMountState.compare_exchange_strong(expected,Claimed,std::memory_order_acq_rel)) {
        CommonMountReject(DuplicatePrepare); return false;
    }
    commonMountTrace.state=Claimed; commonMountTrace.owner=event.owner;
    if(Process::GetTitleID()!=0x000400000011D700ULL) {
        CommonMountReject(WrongTitle); return false;
    }
    if(event.actionGeneration!=commonMountTrace.actionGeneration ||
       !GpTriggerV829::IsSupportedGpActionTag(event.actionPackedTag) || event.actionFlags!=0x00002013) {
        CommonMountReject(WrongAction); return false;
    }
    const u32 player=ReadMappedWord(0x0106C3F4); commonMountTrace.player=player;
    if(!player || !event.owner || !ObjectRange(player,0xF0) || !ObjectRange(event.owner,0x170)) {
        CommonMountReject(InvalidRange); return false;
    }
    if(ReadMappedWord(player)!=0x00E4F8F8) { CommonMountReject(WrongPlayer); return false; }
    if(ReadMappedWord(event.owner+0x30)!=player) { CommonMountReject(WrongParent); return false; }
    if(ReadMappedWord(event.owner+0x34)!=0xFFFFFFFF) { CommonMountReject(WrongLogicalIndex); return false; }
    if(!CommonMountNormalizeAddress(player+0xB0,commonMountTrace.actorBasis) ||
       !CommonMountNormalizeAddress(event.owner+0x120,commonMountTrace.ownerBasis)) {
        CommonMountReject(InvalidBasis); return false;
    }
    if(!CommonMountBasisNear(commonMountTrace.actorBasis,commonMountTrace.ownerBasis)) {
        CommonMountReject(UnexpectedOwnerRelation); return false;
    }
    for(u32 i=0;i<9;++i) commonMountTrace.sourceAnchor[i]=sourceAnchor[i];
    union BitsFloat { u32 bits; float value; } actor[9],common[9],source[9],target[9];
    for(u32 i=0;i<9;++i) { actor[i].bits=commonMountTrace.actorBasis[i]; source[i].bits=sourceAnchor[i]; }
    // C = actor * diag(-1,+1,-1) * transpose(actor): local Y180 in world basis.
    for(u32 r=0;r<3;++r) for(u32 c=0;c<3;++c)
        common[r*3+c].value=-actor[r*3+0].value*actor[c*3+0].value+
                             actor[r*3+1].value*actor[c*3+1].value-
                             actor[r*3+2].value*actor[c*3+2].value;
    for(u32 r=0;r<3;++r) for(u32 c=0;c<3;++c)
        target[r*3+c].value=common[r*3+0].value*source[0*3+c].value+
                            common[r*3+1].value*source[1*3+c].value+
                            common[r*3+2].value*source[2*3+c].value;
    for(u32 i=0;i<9;++i) {
        commonMountTrace.commonWorldLeft[i]=common[i].bits;
        commonMountTrace.targetAnchor[i]=target[i].bits;
        targetAnchor[i]=target[i].bits;
    }
    // A proper rotation multiplied by the admitted positive row0 anchor must stay orthonormal.
    union BitsFloat verify[9];
    for(u32 i=0;i<9;++i) verify[i].bits=targetAnchor[i];
    for(u32 a=0;a<3;++a) for(u32 b=0;b<3;++b) {
        const float dot=verify[a*3+0].value*verify[b*3+0].value+
                        verify[a*3+1].value*verify[b*3+1].value+
                        verify[a*3+2].value*verify[b*3+2].value;
        if(CommonMountAbs(dot-(a==b?1.0f:0.0f))>0.001f) { CommonMountReject(VerificationFailed); return false; }
    }
    commonMountTrace.state=Prepared;
    std::atomic_thread_fence(std::memory_order_release);
    commonMountState.store(Prepared,std::memory_order_release);
    return true;
}

bool CommonMountValidateContinuation(const GpFiveEventV061::Event &event) {
    using namespace GpCommonMountV080;
    if(commonMountState.load(std::memory_order_acquire)!=Prepared ||
       event.actionGeneration!=commonMountTrace.actionGeneration ||
       event.actionPackedTag!=commonMountTrace.actionPackedTag ||
       event.actionFlags!=commonMountTrace.actionFlags ||
       event.owner!=commonMountTrace.owner) {
        CommonMountReject(ContinuationDrift); return false;
    }
    const u32 player=ReadMappedWord(0x0106C3F4);
    if(player!=commonMountTrace.player || !player || !event.owner ||
       !ObjectRange(player,0xF0) || !ObjectRange(event.owner,0x170) ||
       ReadMappedWord(player)!=0x00E4F8F8 ||
       ReadMappedWord(event.owner+0x30)!=player ||
       ReadMappedWord(event.owner+0x34)!=0xFFFFFFFF) {
        CommonMountReject(ContinuationDrift); return false;
    }
    u32 actor[9]{},owner[9]{};
    if(!CommonMountNormalizeAddress(player+0xB0,actor) ||
       !CommonMountNormalizeAddress(event.owner+0x120,owner) ||
       !CommonMountBasisNear(actor,commonMountTrace.actorBasis) ||
       !CommonMountBasisNear(owner,commonMountTrace.ownerBasis)) {
        CommonMountReject(ContinuationDrift); return false;
    }
    return true;
}

void DynamicBasisReset(u32 generation,u32 packedTag,u32 flags) {
    CommonMountReset(generation,packedTag,flags);
    dynamicBasisTrace=GpDynamicBasisV815::Trace();
    const u64 title=Process::GetTitleID();
    dynamicBasisTrace.titleLow=u32(title); dynamicBasisTrace.titleHigh=u32(title>>32);
    dynamicBasisTrace.actionGeneration=generation; dynamicBasisTrace.actionPackedTag=packedTag;
    dynamicBasisTrace.actionFlags=flags;
    dynamicBasisAttemptsMask.store(0,std::memory_order_relaxed);
    dynamicBasisAppliedMask.store(0,std::memory_order_relaxed);
    dynamicBasisCompleteMask.store(0,std::memory_order_relaxed);
    dynamicBasisRejectedMask.store(0,std::memory_order_relaxed);
    dynamicBasisAnchorReady.store(0,std::memory_order_release);
    for(u32 i=0;i<9;++i) dynamicBasisAnchor[i]=0;
    for(u32 i=0;i<3;++i) dynamicBasisTranslationAnchor[i]=0;
}

void DynamicBasisCopy(u32 source,u32 *destination) {
    for(u32 i=0;i<GpDynamicBasisV815::MatrixWords;++i)
        destination[i]=ReadMappedWord(source+i*4);
}

void DynamicBasisRestore(u32 destination,const u32 *source) {
    for(u32 i=0;i<GpDynamicBasisV815::MatrixWords;++i)
        *reinterpret_cast<volatile u32 *>(destination+i*4)=source[i];
}

void DynamicBasisReject(GpDynamicBasisV815::Record &record,u32 reason) {
    CommonMountReject(GpCommonMountV080::RowFailure);
    record.reject=reason;
    if(record.operationalRow<GpDynamicBasisV815::Capacity)
        dynamicBasisRejectedMask.fetch_or(1u<<record.operationalRow,std::memory_order_relaxed);
}

float DynamicBasisAbs(float value) { return value<0.0f ? -value : value; }

__attribute__((unused)) void DynamicBasisApply(const GpFiveEventV061::Event &event,u32 matrix) {
    using namespace GpDynamicBasisV815;
    const u32 row=event.operationalRow;
    if(row>=Capacity) return;
    dynamicBasisAttemptsMask.fetch_or(1u<<row,std::memory_order_relaxed);
    Record &record=dynamicBasisTrace.records[row]; record=Record();
    record.operationalRow=row; record.modelDrawSerial=event.modelDrawSerial;
    record.generator=event.generator; record.matrixPointer=matrix;
    record.actionGeneration=event.actionGeneration; record.actionPackedTag=event.actionPackedTag;
    record.actionFlags=event.actionFlags;
    if(event.actionGeneration!=dynamicBasisTrace.actionGeneration ||
       !GpTriggerV829::IsSupportedGpActionTag(event.actionPackedTag) || event.actionFlags!=0x00002013 ||
       !event.generator || !ObjectRange(event.generator,0xE8) ||
       !matrix || !ObjectRange(matrix,MatrixWords*4)) {
        DynamicBasisReject(record,WrongIdentity); return;
    }
    record.generatorBasisE4=ReadMappedWord(event.generator+0xE4);
    if(record.generatorBasisE4!=ExpectedE4[row]) {
        DynamicBasisReject(record,UnexpectedRoute); return;
    }
    DynamicBasisCopy(matrix,record.before);
    if(record.before[3]!=0 || record.before[7]!=0 || record.before[11]!=0 ||
       record.before[15]!=0x3F800000) {
        DynamicBasisReject(record,UnexpectedAffine); return;
    }
    if(row!=0 && dynamicBasisAnchorReady.load(std::memory_order_acquire)!=1) {
        DynamicBasisReject(record,MissingAnchor); return;
    }
    if(row!=0 && !CommonMountValidateContinuation(event)) {
        DynamicBasisReject(record,WrongIdentity); return;
    }
    union BitsFloat { u32 bits; float value; } source[9],normalized[9],target[9],anchor[9],desired[9],product[9],localTranslation[3],anchorTranslation[3],desiredTranslation[3];
    static const u32 index[9]={0,1,2,4,5,6,8,9,10};
    u32 expectedTranslation[3]{record.before[12],record.before[13],record.before[14]};
    float length[3]{};
    for(u32 i=0;i<9;++i) source[i].bits=record.before[index[i]];
    for(u32 r=0;r<3;++r) {
        const float length2=source[r*3+0].value*source[r*3+0].value+
                            source[r*3+1].value*source[r*3+1].value+
                            source[r*3+2].value*source[r*3+2].value;
        if(!(length2>0.000001f && length2<1000000000000.0f)) {
            DynamicBasisReject(record,InvalidBasis); return;
        }
        length[r]=sqrtf(length2);
        const float inverse=1.0f/length[r];
        for(u32 c=0;c<3;++c) normalized[r*3+c].value=source[r*3+c].value*inverse;
    }
    for(u32 a=0;a<3;++a) for(u32 b=0;b<3;++b) {
        const float dot=normalized[a*3+0].value*normalized[b*3+0].value+
                        normalized[a*3+1].value*normalized[b*3+1].value+
                        normalized[a*3+2].value*normalized[b*3+2].value;
        const float expected=a==b ? 1.0f : 0.0f;
        if(DynamicBasisAbs(dot-expected)>0.001f) {
            DynamicBasisReject(record,InvalidBasis); return;
        }
    }
    const float determinant=
        normalized[0].value*(normalized[4].value*normalized[8].value-normalized[5].value*normalized[7].value)-
        normalized[1].value*(normalized[3].value*normalized[8].value-normalized[5].value*normalized[6].value)+
        normalized[2].value*(normalized[3].value*normalized[7].value-normalized[4].value*normalized[6].value);
    const float expectedDeterminant=ExpectedDeterminantSign[row]<0 ? -1.0f : 1.0f;
    if(DynamicBasisAbs(determinant-expectedDeterminant)>0.001f) {
        DynamicBasisReject(record,InvalidBasis); return;
    }
    if(row==0) {
        u32 sourceAnchor[9]{},targetAnchor[9]{};
        for(u32 i=0;i<9;++i) sourceAnchor[i]=normalized[i].bits;
        if(!CommonMountPrepare(event,sourceAnchor,targetAnchor)) {
            DynamicBasisReject(record,InvalidBasis); return;
        }
        for(u32 i=0;i<9;++i) dynamicBasisAnchor[i]=targetAnchor[i];
        for(u32 i=0;i<3;++i) dynamicBasisTranslationAnchor[i]=record.before[12+i];
        std::atomic_thread_fence(std::memory_order_release);
        dynamicBasisAnchorReady.store(1,std::memory_order_release);
        for(u32 r=0;r<3;++r) for(u32 c=0;c<3;++c) {
            product[r*3+c].bits=targetAnchor[r*3+c];
            product[r*3+c].value*=length[r];
            *reinterpret_cast<volatile u32 *>(matrix+index[r*3+c]*4)=product[r*3+c].bits;
        }
    } else {
        for(u32 i=0;i<9;++i) { anchor[i].bits=dynamicBasisAnchor[i]; target[i].bits=TargetLocal[row][i]; }
        for(u32 r=0;r<3;++r) for(u32 c=0;c<3;++c) {
            desired[r*3+c].value=target[r*3+0].value*anchor[0*3+c].value+
                                 target[r*3+1].value*anchor[1*3+c].value+
                                 target[r*3+2].value*anchor[2*3+c].value;
            product[r*3+c].value=desired[r*3+c].value*length[r];
            *reinterpret_cast<volatile u32 *>(matrix+index[r*3+c]*4)=product[r*3+c].bits;
        }
        for(u32 i=0;i<3;++i) {
            localTranslation[i].bits=TargetLocalTranslation[row][i];
            anchorTranslation[i].bits=dynamicBasisTranslationAnchor[i];
        }
        for(u32 c=0;c<3;++c) {
            desiredTranslation[c].value=anchorTranslation[c].value+
                localTranslation[0].value*anchor[0*3+c].value+
                localTranslation[1].value*anchor[1*3+c].value+
                localTranslation[2].value*anchor[2*3+c].value;
            expectedTranslation[c]=desiredTranslation[c].bits;
            *reinterpret_cast<volatile u32 *>(matrix+(12+c)*4)=expectedTranslation[c];
        }
    }
    DynamicBasisCopy(matrix,record.after);
    bool verified=true;
    for(u32 i=0;i<9;++i) verified=verified && record.after[index[i]]==product[i].bits;
    for(u32 i=0;i<3;++i) verified=verified && record.after[12+i]==expectedTranslation[i];
    verified=verified && record.after[15]==record.before[15];
    verified=verified && record.after[3]==record.before[3] &&
             record.after[7]==record.before[7] && record.after[11]==record.before[11];
    if(!verified) {
        DynamicBasisRestore(matrix,record.before);
        DynamicBasisReject(record,VerificationFailed); return;
    }
    record.state=Claimed|Applied;
    dynamicBasisAppliedMask.fetch_or(1u<<row,std::memory_order_relaxed);
    commonMountAppliedMask.fetch_or(1u<<row,std::memory_order_relaxed);
}

__attribute__((unused)) void DynamicBasisPost(u32 token) {
    using namespace GpDynamicBasisV815;
    if(!token || token>Capacity) return;
    const u32 row=token-1;
    Record &record=dynamicBasisTrace.records[row];
    if(record.reject!=None) return;
    if(record.state!=(Claimed|Applied) || !ObjectRange(record.matrixPointer,MatrixWords*4)) {
        DynamicBasisReject(record,PostMismatch); return;
    }
    u32 current[MatrixWords]{}; DynamicBasisCopy(record.matrixPointer,current);
    for(u32 i=0;i<MatrixWords;++i) if(current[i]!=record.after[i]) {
        DynamicBasisRestore(record.matrixPointer,record.before);
        DynamicBasisReject(record,PostMismatch); return;
    }
    record.state|=Complete;
    dynamicBasisCompleteMask.fetch_or(1u<<row,std::memory_order_release);
    commonMountCompleteMask.fetch_or(1u<<row,std::memory_order_release);
}


void ArcPlacementReset(u32 generation,u32 packedTag,u32 flags) {
    arcPlacementTrace=GpArcPlacementV077::Trace();
    const u64 title=Process::GetTitleID();
    arcPlacementTrace.titleLow=u32(title); arcPlacementTrace.titleHigh=u32(title>>32);
    arcPlacementTrace.actionGeneration=generation;
    arcPlacementTrace.actionPackedTag=packedTag;
    arcPlacementTrace.actionFlags=flags;
    arcPlacementAttemptsMask.store(0,std::memory_order_relaxed);
    arcPlacementAppliedMask.store(0,std::memory_order_relaxed);
    arcPlacementCompleteMask.store(0,std::memory_order_relaxed);
    arcPlacementRejectedMask.store(0,std::memory_order_relaxed);
    arcPlacementAnchorReady.store(0,std::memory_order_release);
    for(u32 i=0;i<GpFiveEventV061::Capacity;++i)
        arcPlacementTokens[i].store(0,std::memory_order_relaxed);
    for(u32 i=0;i<3;++i) arcPlacementAnchor[i]=0;
}

void ArcPlacementReject(GpArcPlacementV077::Record &record,u32 reason) {
    if(record.reject==GpArcPlacementV077::None) record.reject=reason;
    arcPlacementRejectedMask.fetch_or(1u<<1,std::memory_order_relaxed);
}

float ArcPlacementBitsFloat(u32 bits) {
    union BitsFloat { u32 bits; float value; } value{bits};
    return value.value;
}

u32 ArcPlacementFloatBits(float value) {
    union BitsFloat { u32 bits; float value; } result{};
    result.value=value;
    return result.bits;
}

float ArcPlacementDistanceSquared(const u32 *left,const u32 *right) {
    float result=0.0f;
    for(u32 i=0;i<3;++i) {
        const float delta=ArcPlacementBitsFloat(left[i])-ArcPlacementBitsFloat(right[i]);
        result+=delta*delta;
    }
    return result;
}

u32 ArcPlacementApply(const GpFiveEventV061::Event &event,u32 matrix) {
    using namespace GpArcPlacementV077;
    const u32 row=event.operationalRow;
    if(row!=0 && row!=1) return 0;
    arcPlacementAttemptsMask.fetch_or(1u<<row,std::memory_order_relaxed);
    if(!GpTriggerV829::IsSupportedGpActionTag(event.actionPackedTag) || event.actionFlags!=0x00002013 ||
       !event.generator || !ObjectRange(event.generator,0xE8) ||
       !matrix || !ObjectRange(matrix,MatrixWords*4)) {
        if(row==1) {
            Record &record=arcPlacementTrace.record; record=Record();
            record.operationalRow=row; ArcPlacementReject(record,WrongIdentity);
        }
        return 0;
    }
    const u32 expectedE4=row==0 ? 0x00001144 : 0x00000154;
    const u32 actualE4=ReadMappedWord(event.generator+0xE4);
    if(actualE4!=expectedE4) {
        if(row==1) {
            Record &record=arcPlacementTrace.record; record=Record();
            record.operationalRow=row; record.generatorBasisE4=actualE4;
            ArcPlacementReject(record,UnexpectedRoute);
        }
        return 0;
    }
    if(row==0) {
        for(u32 i=0;i<3;++i) arcPlacementAnchor[i]=ReadMappedWord(matrix+(12+i)*4);
        std::atomic_thread_fence(std::memory_order_release);
        arcPlacementAnchorReady.store(1,std::memory_order_release);
        return 0;
    }
    Record &record=arcPlacementTrace.record; record=Record();
    record.state=Claimed; record.operationalRow=row;
    record.modelDrawSerial=event.modelDrawSerial; record.generator=event.generator;
    record.matrixPointer=matrix; record.generatorBasisE4=actualE4;
    record.actionGeneration=event.actionGeneration;
    record.actionPackedTag=event.actionPackedTag; record.actionFlags=event.actionFlags;
    if(arcPlacementAnchorReady.load(std::memory_order_acquire)!=1) {
        ArcPlacementReject(record,MissingAnchor); return 0;
    }
    for(u32 i=0;i<3;++i) {
        record.anchorTranslation[i]=arcPlacementAnchor[i];
        record.beforeTranslation[i]=ReadMappedWord(matrix+(12+i)*4);
    }
    const float beforeDistance=ArcPlacementDistanceSquared(
        record.beforeTranslation,record.anchorTranslation);
    record.preDistanceSquared=ArcPlacementFloatBits(beforeDistance);
    if(!(beforeDistance>399.0f && beforeDistance<401.0f)) {
        ArcPlacementReject(record,UnexpectedPreDistance); return 0;
    }
    for(u32 i=0;i<3;++i)
        *reinterpret_cast<volatile u32 *>(matrix+(12+i)*4)=record.anchorTranslation[i];
    for(u32 i=0;i<3;++i) record.afterTranslation[i]=ReadMappedWord(matrix+(12+i)*4);
    const float afterDistance=ArcPlacementDistanceSquared(
        record.afterTranslation,record.anchorTranslation);
    record.postDistanceSquared=ArcPlacementFloatBits(afterDistance);
    bool verified=afterDistance==0.0f;
    for(u32 i=0;i<3;++i)
        verified=verified && record.afterTranslation[i]==record.anchorTranslation[i];
    if(!verified) {
        for(u32 i=0;i<3;++i)
            *reinterpret_cast<volatile u32 *>(matrix+(12+i)*4)=record.beforeTranslation[i];
        ArcPlacementReject(record,VerificationFailed); return 0;
    }
    record.state=Claimed|Applied;
    arcPlacementAppliedMask.fetch_or(1u<<row,std::memory_order_release);
    return row+1;
}

void ArcPlacementPost(u32 token) {
    using namespace GpArcPlacementV077;
    if(token!=2) return;
    Record &record=arcPlacementTrace.record;
    if(record.reject!=None || record.state!=(Claimed|Applied) ||
       !ObjectRange(record.matrixPointer,MatrixWords*4)) return;
    bool verified=true;
    for(u32 i=0;i<3;++i)
        verified=verified && ReadMappedWord(record.matrixPointer+(12+i)*4)==record.afterTranslation[i];
    if(!verified) {
        for(u32 i=0;i<3;++i)
            *reinterpret_cast<volatile u32 *>(record.matrixPointer+(12+i)*4)=record.beforeTranslation[i];
        ArcPlacementReject(record,PostMismatch); return;
    }
    record.state|=Complete;
    arcPlacementCompleteMask.fetch_or(1u<<1,std::memory_order_release);
}


void ShellBasisCopy(u32 address,u32 *output,u32 words) {
    for(u32 i=0;i<words;++i) output[i]=ReadMappedWord(address+i*4);
}

bool ShellBasisEqual(const u32 *left,const u32 *right,u32 words) {
    for(u32 i=0;i<words;++i) if(left[i]!=right[i]) return false;
    return true;
}

void ShellBasisReset(u32 generation,u32 packedTag,u32 flags) {
    using namespace GpShellBasisV079;
    shellBasisTrace=Trace();
    const u64 title=Process::GetTitleID();
    shellBasisTrace.titleLow=u32(title); shellBasisTrace.titleHigh=u32(title>>32);
    shellBasisTrace.actionGeneration=generation;
    shellBasisTrace.actionPackedTag=packedTag;
    shellBasisTrace.actionFlags=flags;
    shellBasisCapturedMask.store(0,std::memory_order_relaxed);
    shellBasisCompletedMask.store(0,std::memory_order_relaxed);
    shellBasisRejectedMask.store(0,std::memory_order_relaxed);
    shellBasisRejectedIdentity.store(0,std::memory_order_relaxed);
    for(u32 i=0;i<Capacity;++i) {
        shellBasisStates[i].store(0,std::memory_order_relaxed);
        shellBasisTokens[i].store(0,std::memory_order_relaxed);
    }
}

void ShellBasisReject(GpShellBasisV079::Record &record,u32 reason) {
    using namespace GpShellBasisV079;
    if(record.reject==None) record.reject=reason;
    if(record.operationalRow<Capacity)
        shellBasisRejectedMask.fetch_or(1u<<record.operationalRow,std::memory_order_relaxed);
    shellBasisRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
}

u32 ShellBasisCapture(const GpFiveEventV061::Event &event,u32 matrix) {
    using namespace GpShellBasisV079;
    const u32 row=event.operationalRow;
    if(row>=Capacity) return 0;
    u32 expected=0;
    if(!shellBasisStates[row].compare_exchange_strong(expected,0xFFFFFFFF,
        std::memory_order_acq_rel)) {
        shellBasisRejectedMask.fetch_or(1u<<row,std::memory_order_relaxed);
        shellBasisRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    Record &record=shellBasisTrace.records[row]; record=Record();
    record.operationalRow=row; record.modelDrawSerial=event.modelDrawSerial;
    record.generator=event.generator; record.owner=event.owner;
    record.submitMatrixPointer=matrix;
    record.actionGeneration=event.actionGeneration;
    record.actionPackedTag=event.actionPackedTag; record.actionFlags=event.actionFlags;
    if(event.actionGeneration!=shellBasisTrace.actionGeneration ||
       !GpTriggerV829::IsSupportedGpActionTag(event.actionPackedTag) || event.actionFlags!=0x00002013) {
        ShellBasisReject(record,WrongAction); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return 0;
    }
    const u32 player=ReadMappedWord(0x0106C3F4);
    record.player=player;
    if(!player || !event.owner || !matrix || !ObjectRange(player,0xF0) ||
       !ObjectRange(event.owner,0x170) || !ObjectRange(matrix,MatrixWords*4)) {
        ShellBasisReject(record,InvalidRange); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return 0;
    }
    if(ReadMappedWord(player)!=0x00E4F8F8) {
        ShellBasisReject(record,WrongPlayer); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return 0;
    }
    record.parent=ReadMappedWord(event.owner+0x30);
    record.logicalIndex=ReadMappedWord(event.owner+0x34);
    record.rotationOrderWord=ReadMappedWord(event.owner+0x38);
    if(record.parent!=player) {
        ShellBasisReject(record,WrongParent); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return 0;
    }
    if(record.logicalIndex!=0xFFFFFFFF) {
        ShellBasisReject(record,WrongLogicalIndex); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return 0;
    }
    ShellBasisCopy(player+0xB0,record.playerMatrixB0Candidate,MatrixWords);
    ShellBasisCopy(event.owner+0xB0,record.ownerScaledB0,MatrixWords);
    ShellBasisCopy(event.owner+0x120,record.ownerDefault120,MatrixWords);
    ShellBasisCopy(event.owner+0x50,record.ownerQuaternion50,VectorWords);
    ShellBasisCopy(event.owner+0x160,record.ownerLocalOffset160,VectorWords);
    record.state=Captured;
    shellBasisCapturedMask.fetch_or(1u<<row,std::memory_order_release);
    shellBasisStates[row].store(record.state,std::memory_order_release);
    return row+1;
}

void ShellBasisPost(u32 token) {
    using namespace GpShellBasisV079;
    if(!token || token>Capacity) return;
    const u32 row=token-1;
    Record &record=shellBasisTrace.records[row];
    if(shellBasisStates[row].load(std::memory_order_acquire)!=Captured ||
       record.state!=Captured || !ObjectRange(record.player,0xF0) ||
       !ObjectRange(record.owner,0x170)) return;
    ShellBasisCopy(record.player+0xB0,record.postPlayerMatrixB0Candidate,MatrixWords);
    ShellBasisCopy(record.owner+0x120,record.postOwnerDefault120,MatrixWords);
    u32 scaled[MatrixWords]{},quaternion[VectorWords]{},offset[VectorWords]{};
    ShellBasisCopy(record.owner+0xB0,scaled,MatrixWords);
    ShellBasisCopy(record.owner+0x50,quaternion,VectorWords);
    ShellBasisCopy(record.owner+0x160,offset,VectorWords);
    const bool stable=ShellBasisEqual(record.playerMatrixB0Candidate,record.postPlayerMatrixB0Candidate,MatrixWords) &&
        ShellBasisEqual(record.ownerDefault120,record.postOwnerDefault120,MatrixWords) &&
        ShellBasisEqual(record.ownerScaledB0,scaled,MatrixWords) &&
        ShellBasisEqual(record.ownerQuaternion50,quaternion,VectorWords) &&
        ShellBasisEqual(record.ownerLocalOffset160,offset,VectorWords);
    if(!stable) { ShellBasisReject(record,PostMismatch); record.state=Failed; shellBasisStates[row].store(Failed,std::memory_order_release); return; }
    record.state|=Completed;
    shellBasisCompletedMask.fetch_or(1u<<row,std::memory_order_release);
    shellBasisStates[row].store(record.state,std::memory_order_release);
}

void WriterInputsReset(u32 generation,u32 packedTag,u32 flags) {
    writerInputTrace=GpWriterInputsV070::Trace();
    const u64 title=Process::GetTitleID();
    writerInputTrace.titleLow=u32(title); writerInputTrace.titleHigh=u32(title>>32);
    writerInputTrace.actionGeneration=generation; writerInputTrace.actionPackedTag=packedTag;
    writerInputTrace.actionFlags=flags;
    writerInputPreMask.store(0,std::memory_order_relaxed);
    writerInputSubmitMask.store(0,std::memory_order_relaxed);
    writerInputCompleteMask.store(0,std::memory_order_relaxed);
    writerInputRejectedIdentity.store(0,std::memory_order_relaxed);
    for(u32 i=0;i<GpWriterInputsV070::Capacity;++i) writerInputStates[i].store(0,std::memory_order_relaxed);
}

bool WriterInputsSnapshot(u32 owner,u32 generator,u32 transform,GpWriterInputsV070::InputSnapshot &out) {
    if(!ObjectRange(owner+0x1A0,0x14) || !ObjectRange(generator+0xF0,0x58) ||
       !ObjectRange(transform+0xE0,0x30)) return false;
    out.owner=owner;
    out.ownerScaleX=ReadMappedWord(owner+0x1A0); out.ownerScaleY=ReadMappedWord(owner+0x1A4);
    out.ownerScaleZ=ReadMappedWord(owner+0x1A8); out.ownerScalar=ReadMappedWord(owner+0x1B0);
    out.generatorF0=ReadMappedWord(generator+0xF0); out.generatorF4=ReadMappedWord(generator+0xF4);
    out.generatorScaleX=ReadMappedWord(generator+0x138); out.generatorScaleY=ReadMappedWord(generator+0x13C);
    out.generatorScaleZ=ReadMappedWord(generator+0x140); out.generatorScaleW=ReadMappedWord(generator+0x144);
    out.transformE0=ReadMappedWord(transform+0xE0); out.transformE4=ReadMappedWord(transform+0xE4);
    out.transformE8=ReadMappedWord(transform+0xE8); out.transformFC=ReadMappedWord(transform+0xFC);
    out.transform10C=ReadMappedWord(transform+0x10C);
    return true;
}

void WriterInputsClaim(const GpFiveEventV061::Event &event) {
    using namespace GpWriterInputsV070;
    const u32 row=event.operationalRow;
    if(row>=Capacity || !event.generator || !event.owner || !ObjectRange(event.generator,0x148)) {
        writerInputRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return;
    }
    Record &record=writerInputTrace.records[row]; record=Record();
    record.actionGeneration=event.actionGeneration; record.actionPackedTag=event.actionPackedTag;
    record.actionFlags=event.actionFlags; record.operationalRow=row;
    record.modelDrawSerial=event.modelDrawSerial; record.generator=event.generator; record.owner=event.owner;
    record.transformPointer14=ReadMappedWord(event.generator+0x14);
    if(!record.transformPointer14 || !WriterInputsSnapshot(record.owner,record.generator,record.transformPointer14,record.pre)) {
        writerInputRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return;
    }
    record.readable|=PreInputs; record.state=PreModel;
    writerInputPreMask.fetch_or(1u<<row,std::memory_order_relaxed);
    writerInputStates[row].store(record.state,std::memory_order_release);
}

void WriterInputsSubmit(const GpFiveEventV061::Event &event) {
    using namespace GpWriterInputsV070;
    const u32 row=event.operationalRow; if(row>=Capacity) return;
    Record &record=writerInputTrace.records[row];
    if(!(writerInputStates[row].load(std::memory_order_acquire)&PreModel) ||
       record.generator!=event.generator || record.owner!=event.owner ||
       !WriterInputsSnapshot(record.owner,record.generator,record.transformPointer14,record.submit)) {
        writerInputRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return;
    }
    record.readable|=SubmitInputs; record.state|=AtSubmit;
    writerInputSubmitMask.fetch_or(1u<<row,std::memory_order_relaxed);
    writerInputStates[row].store(record.state,std::memory_order_release);
}

void WriterInputsPost(u32 token) {
    using namespace GpWriterInputsV070;
    if(!token || token>Capacity) return;
    const u32 row=token-1;
    const u32 fiveState=fiveEventStates[row].load(std::memory_order_acquire);
    if(!(fiveState&GpFiveEventV061::Command)) { writerInputStates[row].store(0,std::memory_order_release); return; }
    Record &record=writerInputTrace.records[row];
    if((writerInputStates[row].load(std::memory_order_acquire)&(PreModel|AtSubmit))!=(PreModel|AtSubmit)) {
        writerInputRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return;
    }
    record.state|=Complete; writerInputCompleteMask.fetch_or(1u<<row,std::memory_order_relaxed);
    writerInputStates[row].store(record.state,std::memory_order_release);
}

void MatrixChainReset(u32 generation, u32 packedTag, u32 flags) {
    matrixChainTrace=GpMatrixChainV069::Trace();
    const u64 title=Process::GetTitleID();
    matrixChainTrace.titleLow=u32(title);
    matrixChainTrace.titleHigh=u32(title>>32);
    matrixChainTrace.actionGeneration=generation;
    matrixChainTrace.actionPackedTag=packedTag;
    matrixChainTrace.actionFlags=flags;
    matrixChainPreMask.store(0,std::memory_order_relaxed);
    matrixChainSubmitMask.store(0,std::memory_order_relaxed);
    matrixChainPostMask.store(0,std::memory_order_relaxed);
    matrixChainRejectedIdentity.store(0,std::memory_order_relaxed);
    for (u32 i=0;i<GpMatrixChainV069::Capacity;++i)
        matrixChainStates[i].store(0,std::memory_order_relaxed);
}

void MatrixChainCopy(u32 source, u32 *destination) {
    for (u32 i=0;i<GpMatrixChainV069::MatrixWords;++i)
        destination[i]=ReadMappedWord(source+i*4);
}

void MatrixChainClaim(const GpFiveEventV061::Event &event) {
    using namespace GpMatrixChainV069;
    const u32 row=event.operationalRow;
    if (row>=Capacity || !event.generator || !ObjectRange(event.generator,0x138)) {
        matrixChainRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    Record &record=matrixChainTrace.records[row];
    record=Record();
    record.actionGeneration=event.actionGeneration;
    record.actionPackedTag=event.actionPackedTag;
    record.actionFlags=event.actionFlags;
    record.operationalRow=row;
    record.modelDrawSerial=event.modelDrawSerial;
    record.generator=event.generator;
    record.generatorState0C=ReadMappedWord(event.generator+0x0C);
    record.generatorControl4C=ReadMappedWord(event.generator+0x4C);
    record.generatorModeE0=ReadMappedWord(event.generator+0xE0);
    record.generatorBasisE4=ReadMappedWord(event.generator+0xE4);
    record.transformPointer14=ReadMappedWord(event.generator+0x14);
    if (ObjectRange(record.transformPointer14,MatrixWords*4)) {
        MatrixChainCopy(record.transformPointer14,record.preTransform14);
        record.readable|=Transform14;
    }
    MatrixChainCopy(event.generator+0xF8,record.preStagedF8);
    record.readable|=StagedF8Pre;
    record.state=PreModel;
    matrixChainPreMask.fetch_or(1u<<row,std::memory_order_relaxed);
    matrixChainStates[row].store(record.state,std::memory_order_release);
}

void MatrixChainSubmit(const GpFiveEventV061::Event &event, u32 matrix) {
    using namespace GpMatrixChainV069;
    const u32 row=event.operationalRow;
    if (row>=Capacity) return;
    Record &record=matrixChainTrace.records[row];
    if (!(matrixChainStates[row].load(std::memory_order_acquire)&PreModel) ||
        record.generator!=event.generator || !ObjectRange(event.generator,0x138)) {
        matrixChainRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    MatrixChainCopy(event.generator+0xF8,record.submitStagedF8);
    record.readable|=StagedF8Submit;
    record.submitMatrixPointer=matrix;
    if (ObjectRange(matrix,MatrixWords*4)) {
        MatrixChainCopy(matrix,record.effectiveSubmit);
        record.readable|=EffectiveSubmit;
    }
    record.state|=AtSubmit;
    matrixChainSubmitMask.fetch_or(1u<<row,std::memory_order_relaxed);
    matrixChainStates[row].store(record.state,std::memory_order_release);
}

void MatrixChainPost(u32 token) {
    using namespace GpMatrixChainV069;
    if (!token || token>Capacity) return;
    const u32 row=token-1;
    Record &record=matrixChainTrace.records[row];
    // V061 releases and retries a row when the original model draw produced no
    // command.  Never publish PostModel for that retryable attempt: otherwise a
    // snapshot could copy an old completed record while the next claim rewrites
    // it.  Command is the point after which V061 never retries this row.
    const u32 fiveState=fiveEventStates[row].load(std::memory_order_acquire);
    if (!(fiveState&GpFiveEventV061::Command)) {
        matrixChainStates[row].store(0,std::memory_order_release);
        return;
    }
    if (!(matrixChainStates[row].load(std::memory_order_acquire)&PreModel) ||
        !ObjectRange(record.generator,0x138)) {
        matrixChainRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    MatrixChainCopy(record.generator+0xF8,record.postStagedF8);
    record.readable|=StagedF8Post;
    record.state|=PostModel;
    matrixChainPostMask.fetch_or(1u<<row,std::memory_order_relaxed);
    matrixChainStates[row].store(record.state,std::memory_order_release);
}





GpFiveScopeCloseV065::EntryView CloseDiffCopyEntry(u32 entry, bool inRange) {
    GpFiveScopeCloseV065::EntryView out;
    out.entry=entry;
    out.inLogicalRange=inRange ? 1u : 0u;
    if (!ObjectRange(entry,8)) return out;
    out.pairReadable=1;
    out.word0=ReadMappedWord(entry);
    out.command=ReadMappedWord(entry+4);
    if (ObjectRange(out.command,GpFiveScopeCloseV065::CommandWords*4)) {
        out.commandReadable=1;
        for (u32 i=0;i<GpFiveScopeCloseV065::CommandWords;++i)
            out.commandWords[i]=ReadMappedWord(out.command+i*4);
    }
    return out;
}

GpFiveScopeCloseV065::PointSnapshot CloseDiffCapturePoint(
    u32 render, const GpFiveEventV061::Event &event) {
    GpFiveScopeCloseV065::PointSnapshot out;
    if (!ObjectRange(render,0x1E4)) return out;
    out.valid=1;
    out.listBase=ReadMappedWord(render+0x34);
    out.listCount=ReadMappedWord(render+0x38);
    out.scopeBaseline=ReadMappedWord(render+0x50);
    out.compilerBaseline=ReadMappedWord(render+0xF0);
    out.cursor=ReadMappedWord(render+0x14);
    out.routeFlags=ReadMappedWord(render+0x1BC);
    out.valid=out.listCount<=4096 && out.scopeBaseline<=4096 &&
        out.compilerBaseline<=4096 && event.scopeOpenBaseline<=4096;
    if (!out.valid) return out;
    const bool indexInRange=event.scopeOpenBaseline<out.listCount;
    const u32 indexedOffset=event.scopeOpenBaseline<=0x1FFFFFFF ?
        event.scopeOpenBaseline*8 : 0xFFFFFFFF;
    const bool currentAddressOk=indexedOffset!=0xFFFFFFFF &&
        out.listBase<=0xFFFFFFFF-indexedOffset;
    const bool eventAddressOk=indexedOffset!=0xFFFFFFFF &&
        event.scopeListBase<=0xFFFFFFFF-indexedOffset;
    out.currentIndexed=CloseDiffCopyEntry(
        currentAddressOk ? out.listBase+indexedOffset : 0,indexInRange && currentAddressOk);
    out.eventIndexed=CloseDiffCopyEntry(
        eventAddressOk ? event.scopeListBase+indexedOffset : 0,indexInRange && eventAddressOk);
    return out;
}

u32 CloseDiffPairChanged(const GpFiveScopeCloseV065::EntryView &a,
                         const GpFiveScopeCloseV065::EntryView &b) {
    u32 changed=0;
    if (a.entry!=b.entry) changed|=1u<<0;
    if (a.word0!=b.word0) changed|=1u<<1;
    if (a.command!=b.command) changed|=1u<<2;
    if (a.inLogicalRange!=b.inLogicalRange || a.pairReadable!=b.pairReadable ||
        a.commandReadable!=b.commandReadable) changed|=1u<<3;
    return changed;
}

u32 CloseDiffBodyChanged(const GpFiveScopeCloseV065::EntryView &a,
                         const GpFiveScopeCloseV065::EntryView &b) {
    u32 changed=0;
    for (u32 i=0;i<GpFiveScopeCloseV065::CommandWords;++i)
        if (a.commandWords[i]!=b.commandWords[i]) changed|=1u<<i;
    if (a.commandReadable!=b.commandReadable) changed|=1u<<8;
    return changed;
}

u32 CloseDiffScalarChanged(const GpFiveScopeCloseV065::PointSnapshot &a,
                           const GpFiveScopeCloseV065::PointSnapshot &b) {
    u32 changed=0;
    if (a.listBase!=b.listBase) changed|=1u<<0;
    if (a.listCount!=b.listCount) changed|=1u<<1;
    if (a.scopeBaseline!=b.scopeBaseline) changed|=1u<<2;
    if (a.compilerBaseline!=b.compilerBaseline) changed|=1u<<3;
    if (a.cursor!=b.cursor) changed|=1u<<4;
    if (a.routeFlags!=b.routeFlags) changed|=1u<<5;
    return changed;
}

void ResetFiveCloseDiffTraceUnlocked(u64 title, u32 generation, u32 packedTag, u32 flags) {
    fiveCloseDiffTrace=GpFiveScopeCloseV065::Trace();
    fiveCloseDiffTrace.titleLow=u32(title);
    fiveCloseDiffTrace.titleHigh=u32(title>>32);
    fiveCloseDiffTrace.actionGeneration=generation;
    fiveCloseDiffTrace.actionPackedTag=packedTag;
    fiveCloseDiffTrace.actionFlags=flags;
    fiveCloseDiffPreMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffPostMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffComparableMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffStableMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffPairChangedRowsMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffBodyChangedRowsMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffScalarChangedRowsMask.store(0,std::memory_order_relaxed);
    fiveCloseDiffReentries.store(0,std::memory_order_relaxed);
    fiveCloseDiffThreadFailures.store(0,std::memory_order_relaxed);
    fiveCloseDiffIdentityFailures.store(0,std::memory_order_relaxed);
    fiveCloseDiffDuplicateRows.store(0,std::memory_order_relaxed);
    fiveCloseDiffEpochMismatches.store(0,std::memory_order_relaxed);
    fiveCloseDiffPostCaptureFailures.store(0,std::memory_order_relaxed);
    fiveCloseDiffActiveMask.store(0,std::memory_order_release);
}

u32 FiveCloseDiffBegin(u32 render, u32 caller, u32 token, u32 &capturedEpoch) {
    using namespace GpFiveScopeCloseV065;
    u32 expectedActive=0;
    const u32 activeBit=token && token<=Rows ? 1u<<(token-1) : 0;
    if (!activeBit || !fiveCloseDiffActiveMask.compare_exchange_strong(
            expectedActive,activeBit,std::memory_order_acq_rel,std::memory_order_acquire)) {
        fiveCloseDiffReentries.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    if (!token || token>Rows) {
        fiveCloseDiffIdentityFailures.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~activeBit,std::memory_order_release);
        return 0;
    }
    const u32 row=token-1, bit=1u<<row;
    if (fiveCloseDiffPreMask.load(std::memory_order_acquire)&bit) {
        fiveCloseDiffDuplicateRows.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~activeBit,std::memory_order_release);
        return 0;
    }
    const u32 epoch=fiveTraceEpoch.load(std::memory_order_acquire);
    if (epoch&1u) {
        fiveCloseDiffEpochMismatches.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~activeBit,std::memory_order_release);
        return 0;
    }
    const GpFiveEventV061::Event &event=fiveEventTrace.events[row];
    Record &record=fiveCloseDiffTrace.records[row];
    record=Record();
    record.row=row;
    record.actionGeneration=event.actionGeneration;
    record.actionPackedTag=event.actionPackedTag;
    record.actionFlags=fiveCloseDiffTrace.actionFlags;
    record.caller=caller;
    record.context=render;
    record.actionEpochBefore=epoch;
    record.eventStateBefore=fiveEventStates[row].load(std::memory_order_acquire);
    record.scopeIndex=event.scopeOpenBaseline;
    record.eventListBase=event.scopeListBase;
    record.eventCommandPointer=event.commandPointer;
    record.scopePair=event.scopePair;
    record.scopeOpenLr=event.scopeOpenLr;
    record.scopeCloseLr=event.scopeCloseLr;
    record.expectedListKey=event.listKey;
    for (u32 i=0;i<GpFiveScopeCloseV065::CommandWords;++i)
        record.referenceCommandWords[i]=event.commandWords[i];
    record.reentriesBefore=fiveCloseDiffReentries.load(std::memory_order_relaxed);
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE)) {
        record.failureBits|=ThreadFailure;
        fiveCloseDiffThreadFailures.fetch_add(1,std::memory_order_relaxed);
    } else record.thread=thread;
    const bool identity=record.actionGeneration==fiveCloseDiffTrace.actionGeneration &&
        record.actionPackedTag==fiveCloseDiffTrace.actionPackedTag &&
        thread==event.thread && render==event.drawContext &&
        (record.eventStateBefore&GpFiveEventV061::ScopeOpen) &&
        (record.eventStateBefore&GpFiveEventV061::Command);
    if (!identity) {
        record.failureBits|=IdentityMismatch;
        if (thread!=event.thread) record.failureBits|=ThreadMismatch;
        if (render!=event.drawContext) record.failureBits|=ContextMismatch;
        fiveCloseDiffIdentityFailures.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~activeBit,std::memory_order_release);
        return 0;
    }
    record.pre=CloseDiffCapturePoint(render,event);
    if (!record.pre.valid) {
        record.failureBits|=InvalidSnapshot;
        fiveCloseDiffIdentityFailures.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~activeBit,std::memory_order_release);
        return 0;
    }
    record.state|=PreCaptured;
    fiveCloseDiffPreMask.fetch_or(bit,std::memory_order_release);
    capturedEpoch=epoch;
    return token;
}

void FiveCloseDiffEnd(u32 render, u32 token, u32 capturedEpoch) {
    using namespace GpFiveScopeCloseV065;
    if (!token || token>Rows) return;
    const u32 row=token-1, bit=1u<<row;
    const u32 epoch=fiveTraceEpoch.load(std::memory_order_acquire);
    if (epoch!=capturedEpoch || (epoch&1u)) {
        fiveCloseDiffEpochMismatches.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~bit,std::memory_order_release);
        return;
    }
    Record &record=fiveCloseDiffTrace.records[row];
    if (record.actionEpochBefore!=capturedEpoch ||
        record.actionGeneration!=fiveCloseDiffTrace.actionGeneration ||
        record.actionPackedTag!=fiveCloseDiffTrace.actionPackedTag) {
        fiveCloseDiffIdentityFailures.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~bit,std::memory_order_release);
        return;
    }
    record.state|=OriginalReturned;
    record.actionEpochAfter=epoch;
    const GpFiveEventV061::Event &event=fiveEventTrace.events[row];
    record.eventStateAfter=fiveEventStates[row].load(std::memory_order_acquire);
    record.reentriesAfter=fiveCloseDiffReentries.load(std::memory_order_relaxed);
    record.post=CloseDiffCapturePoint(render,event);
    if (!record.post.valid) {
        record.failureBits|=InvalidSnapshot;
        fiveCloseDiffPostCaptureFailures.fetch_add(1,std::memory_order_relaxed);
        fiveCloseDiffActiveMask.fetch_and(~bit,std::memory_order_release);
        return;
    }
    record.state|=PostCaptured;
    if (record.reentriesAfter!=record.reentriesBefore)
        record.failureBits|=ReentryDuringOriginal;
    record.scalarChangedMask=CloseDiffScalarChanged(record.pre,record.post);
    record.currentPairChangedMask=CloseDiffPairChanged(
        record.pre.currentIndexed,record.post.currentIndexed);
    record.currentBodyChangedMask=CloseDiffBodyChanged(
        record.pre.currentIndexed,record.post.currentIndexed);
    record.eventPairChangedMask=CloseDiffPairChanged(
        record.pre.eventIndexed,record.post.eventIndexed);
    record.eventBodyChangedMask=CloseDiffBodyChanged(
        record.pre.eventIndexed,record.post.eventIndexed);
    record.state|=Compared;
    const bool comparable=record.pre.currentIndexed.inLogicalRange &&
        record.pre.eventIndexed.inLogicalRange && record.post.currentIndexed.inLogicalRange &&
        record.post.eventIndexed.inLogicalRange && record.pre.currentIndexed.pairReadable &&
        record.pre.currentIndexed.commandReadable && record.pre.eventIndexed.pairReadable &&
        record.pre.eventIndexed.commandReadable && record.post.currentIndexed.pairReadable &&
        record.post.currentIndexed.commandReadable && record.post.eventIndexed.pairReadable &&
        record.post.eventIndexed.commandReadable;
    if (comparable) fiveCloseDiffComparableMask.fetch_or(bit,std::memory_order_relaxed);
    const bool stable=comparable && !record.failureBits && !(record.scalarChangedMask&0x3u) &&
        !record.currentPairChangedMask && !record.currentBodyChangedMask &&
        !record.eventPairChangedMask && !record.eventBodyChangedMask;
    if (stable) {
        record.state|=IdentityStable;
        fiveCloseDiffStableMask.fetch_or(bit,std::memory_order_relaxed);
    }
    if (record.currentPairChangedMask || record.eventPairChangedMask)
        fiveCloseDiffPairChangedRowsMask.fetch_or(bit,std::memory_order_relaxed);
    if (record.currentBodyChangedMask || record.eventBodyChangedMask)
        fiveCloseDiffBodyChangedRowsMask.fetch_or(bit,std::memory_order_relaxed);
    if (record.scalarChangedMask)
        fiveCloseDiffScalarChangedRowsMask.fetch_or(bit,std::memory_order_relaxed);
    fiveCloseDiffPostMask.fetch_or(bit,std::memory_order_release);
    fiveCloseDiffActiveMask.fetch_and(~bit,std::memory_order_release);
}

void ResetFiveBatchTraceUnlocked(u64 title, u32 generation, u32 packedTag, u32 flags) {
    while (fiveBatchPublishBusy.test_and_set(std::memory_order_acquire)) {}
    fiveBatchTrace=GpFiveScopeBatchV064::Trace();
    fiveBatchTrace.titleLow=u32(title);
    fiveBatchTrace.titleHigh=u32(title>>32);
    fiveBatchTrace.actionGeneration=generation;
    fiveBatchTrace.actionPackedTag=packedTag;
    fiveBatchTrace.actionFlags=flags;
    fiveBatchReservedSlots.store(0,std::memory_order_relaxed);
    fiveBatchCapturedSlotsMask.store(0,std::memory_order_relaxed);
    fiveBatchTargetCallbacks.store(0,std::memory_order_relaxed);
    fiveBatchEntryScopeOpenMask.store(0,std::memory_order_relaxed);
    fiveBatchEntryPreCommandMask.store(0,std::memory_order_relaxed);
    fiveBatchEntryCommandSnapshotMask.store(0,std::memory_order_relaxed);
    fiveBatchCandidateRowsMask.store(0,std::memory_order_relaxed);
    fiveBatchEntryExactRowsMask.store(0,std::memory_order_relaxed);
    fiveBatchAmbiguousRowsMask.store(0,std::memory_order_relaxed);
    fiveBatchInvalidSuffixes.store(0,std::memory_order_relaxed);
    fiveBatchOverflow.store(0,std::memory_order_relaxed);
    fiveBatchEpochMismatches.store(0,std::memory_order_relaxed);
    fiveBatchPublishContentions.store(0,std::memory_order_relaxed);
    ResetFiveCloseDiffTraceUnlocked(title,generation,packedTag,flags);
    fiveBatchPublishBusy.clear(std::memory_order_release);
}

bool ScopeBatchWordsEqual(const u32 *a, const u32 *b) {
    for (u32 i=0;i<GpFiveScopeBatchV064::CommandWords;++i)
        if (a[i]!=b[i]) return false;
    return true;
}

GpFiveScopeBatchV064::EntrySnapshot ScopeBatchCopyEntry(u32 entry) {
    GpFiveScopeBatchV064::EntrySnapshot out;
    if (!ObjectRange(entry,8)) return out;
    out.entry=entry;
    out.pairReadable=1;
    out.word0=ReadMappedWord(entry);
    out.command=ReadMappedWord(entry+4);
    if (ObjectRange(out.command,GpFiveScopeBatchV064::CommandWords*4)) {
        out.commandReadable=1;
        for (u32 i=0;i<GpFiveScopeBatchV064::CommandWords;++i)
            out.commandWords[i]=ReadMappedWord(out.command+i*4);
    }
    return out;
}

void ScopeBatchMeasureEntry(const GpFiveScopeBatchV064::CompileRecord &record,
                            GpFiveScopeBatchV064::CompileRecord &measured) {
    for (u32 row=0;row<GpFiveScopeBatchV064::ScopeRows;++row) {
        const u32 bit=1u<<row;
        if (!(record.candidateRowsMask&bit)) continue;
        const GpFiveScopeBatchV064::ScopeOpenRow &scope=record.scopeRows[row];
        u32 pairCount=0, exactCount=0;
        bool indexedPair=false, indexedExact=false;
        for (u32 i=0;i<record.inputStoredCount;++i) {
            const GpFiveScopeBatchV064::EntrySnapshot &entry=record.input[i];
            if (!entry.pairReadable || !scope.pairReadable ||
                entry.word0!=scope.word0 || entry.command!=scope.command) continue;
            ++pairCount;
            const bool exact=entry.commandReadable && scope.commandReadable &&
                ScopeBatchWordsEqual(entry.commandWords,scope.commandWords);
            if (exact) ++exactCount;
            if (entry.entry==scope.listEntry) {
                indexedPair=true;
                indexedExact=exact;
            }
        }
        if (pairCount) measured.inputPairMatchRowsMask|=bit;
        if (pairCount>1) measured.inputPairAmbiguousRowsMask|=bit;
        if (exactCount) measured.inputExactMatchRowsMask|=bit;
        if (exactCount>1) measured.inputExactAmbiguousRowsMask|=bit;
        if (indexedPair) measured.entryPairEqualRowsMask|=bit;
        if (indexedExact && pairCount==1 && exactCount==1 && !record.inputTruncated)
            measured.entryExactRowsMask|=bit;
    }
}

void ScopeBatchJoinLateCommand(GpFiveScopeBatchV064::CompileRecord &record,
                               u32 lateCommandMask, u32 snapshotSequence,
                               u32 actionEpoch) {
    record.lateCommandSnapshotMask=lateCommandMask;
    record.joinSnapshotSequence=snapshotSequence;
    record.lateIdentityRowsMask=0;
    record.latePairEqualRowsMask=0;
    record.lateBodyEqualRowsMask=0;
    record.lateExactRowsMask=0;
    record.latePairAmbiguousRowsMask=0;
    record.lateExactAmbiguousRowsMask=0;
    if (record.entryActionEpoch!=actionEpoch || record.publishActionEpoch!=actionEpoch ||
        (actionEpoch&1u) || record.actionGeneration!=fivePartialTrace.actionGeneration ||
        record.actionPackedTag!=fivePartialTrace.actionPackedTag) return;
    for (u32 row=0;row<GpFiveScopeBatchV064::ScopeRows;++row) {
        const u32 bit=1u<<row;
        if (!(record.candidateRowsMask&bit) || !(lateCommandMask&bit)) continue;
        const u32 rowState=fiveEventStates[row].load(std::memory_order_acquire);
        if (!(rowState&GpFiveEventV061::ScopeOpen) || !(rowState&GpFiveEventV061::Command)) continue;
        const GpFiveEventV061::Event &event=fivePartialTrace.commandEvents[row];
        const GpFiveScopeBatchV064::ScopeOpenRow &scope=record.scopeRows[row];
        if (event.actionGeneration!=record.actionGeneration ||
            event.actionPackedTag!=record.actionPackedTag ||
            event.thread!=record.thread || event.drawContext!=record.context ||
            event.scopeListBase!=record.listBase ||
            event.scopeOpenBaseline!=scope.scopeIndex ||
            scope.thread!=record.thread || scope.context!=record.context ||
            scope.listBase!=record.listBase) continue;
        record.lateIdentityRowsMask|=bit;

        u32 pairCount=0, exactCount=0;
        bool indexedPair=false, indexedExact=false;
        for (u32 i=0;i<record.inputStoredCount;++i) {
            const GpFiveScopeBatchV064::EntrySnapshot &entry=record.input[i];
            if (!entry.pairReadable || entry.word0!=event.listKey ||
                entry.command!=event.commandPointer) continue;
            ++pairCount;
            const bool exact=entry.commandReadable &&
                ScopeBatchWordsEqual(entry.commandWords,event.commandWords);
            if (exact) ++exactCount;
            if (entry.entry==scope.listEntry) {
                indexedPair=true;
                indexedExact=exact;
            }
        }
        if (pairCount>1) record.latePairAmbiguousRowsMask|=bit;
        if (exactCount>1) record.lateExactAmbiguousRowsMask|=bit;
        const bool scopePair=scope.pairReadable && scope.word0==event.listKey &&
            scope.command==event.commandPointer;
        const bool scopeBody=scope.commandReadable &&
            ScopeBatchWordsEqual(scope.commandWords,event.commandWords);
        if (indexedPair && scopePair) record.latePairEqualRowsMask|=bit;
        if (indexedExact && scopeBody) record.lateBodyEqualRowsMask|=bit;
        if (indexedPair && indexedExact && scopePair && scopeBody &&
            pairCount==1 && exactCount==1 && !record.inputTruncated)
            record.lateExactRowsMask|=bit;
    }
}


void ResetFivePartialTraceUnlocked(u64 title, u32 generation, u32 packedTag, u32 flags) {
    fivePartialTrace=GpFivePartialV062::Trace();
    fivePartialTrace.titleLow=u32(title);
    fivePartialTrace.titleHigh=u32(title>>32);
    fivePartialTrace.actionGeneration=generation;
    fivePartialTrace.actionPackedTag=packedTag;
    fivePartialTrace.actionFlags=flags;
    fivePartialCommandMask.store(0,std::memory_order_relaxed);
    fivePartialPublicationAttemptMask.store(0,std::memory_order_relaxed);
    fivePartialPublicationCalls.store(0,std::memory_order_relaxed);
    ResetFiveBatchTraceUnlocked(title,generation,packedTag,flags);
    for (u32 row=0;row<GpFivePartialV062::Capacity;++row)
        for (u32 source=0;source<2;++source)
            fivePublicationDiagnostics[row][source].Reset();
}

void FiveCaptureCommandSnapshot(u32 row, const GpFiveEventV061::Event &event) {
    if (row>=GpFivePartialV062::Capacity) return;
    fivePartialTrace.commandEvents[row]=event;
    fivePartialCommandMask.fetch_or(1u<<row,std::memory_order_release);
}

u32 FiveCommandChangedMask(const GpFiveEventV061::Event &event, u32 command) {
    if (!ObjectRange(command,GpFiveEventV061::CommandWords*4)) return 0xFFFFFFFF;
    u32 changed=0;
    for (u32 i=0;i<GpFiveEventV061::CommandWords;++i)
        if (ReadMappedWord(command+i*4)!=event.commandWords[i]) changed|=1u<<i;
    return changed;
}

u32 FiveCommandHashWords(const u32 *words) {
    u32 value=2166136261u;
    for (u32 i=0;i<GpFiveEventV061::CommandWords;++i) {
        const u32 word=words[i];
        for (u32 byte=0;byte<4;++byte) {
            value^=(word>>(byte*8))&0xFF;
            value*=16777619u;
        }
    }
    return value;
}

u32 FiveCommandHashAt(u32 command) {
    if (!ObjectRange(command,GpFiveEventV061::CommandWords*4)) return 0;
    u32 words[GpFiveEventV061::CommandWords];
    for (u32 i=0;i<GpFiveEventV061::CommandWords;++i)
        words[i]=ReadMappedWord(command+i*4);
    return FiveCommandHashWords(words);
}

void FiveRememberFirstKey(std::atomic<u32> &entrySlot, std::atomic<u32> &commandSlot,
                          std::atomic<u32> &changedSlot, u32 entry, u32 command,
                          u32 changedMask) {
    u32 expected=0;
    if (!entrySlot.compare_exchange_strong(expected,GpFiveEventV061::Invalid,
                                            std::memory_order_acq_rel)) return;
    commandSlot.store(command,std::memory_order_relaxed);
    changedSlot.store(changedMask,std::memory_order_relaxed);
    entrySlot.store(entry,std::memory_order_release);
}


bool SortInputTryLock() {
    if(sortInputBusy.test_and_set(std::memory_order_acquire)) {
        sortLockContentions.fetch_add(1,std::memory_order_relaxed);
        return false;
    }
    return true;
}

void SortInputUnlock() {
    sortInputBusy.clear(std::memory_order_release);
}

u32 SortInputHashWords(const u32 *words,u32 count) {
    u32 value=2166136261u;
    for(u32 i=0;i<count;++i) {
        const u32 word=words[i];
        for(u32 byte=0;byte<4;++byte) {
            value^=(word>>(byte*8))&0xFF;
            value*=16777619u;
        }
    }
    return value;
}

bool SortInputCodeIdentity() {
    // V792 additionally pins the helper whose exact semantics justify reading
    // drawContext+0x420 and aligning the result down to 16 bytes.
    static constexpr u32 addresses[9]={
        0x0060EA34,0x0060F184,0x0060F198,0x0060F1A4,0x0060F1AC,0x0060F1FC,
        0x005C7C60,0x005C7C64,0x005C7C68
    };
    static constexpr u32 expected[9]={
        0xE92D4FFF,0xE0420000,0xE1A00600,0xE5912070,0xE0800002,0xE58401B8,
        0xE5900420,0xE3C0000F,0xE12FFF1E
    };
    for(u32 i=0;i<9;++i)
        if(!StaticImageRange(addresses[i],4) || ReadMappedWord(addresses[i])!=expected[i])
            return false;
    return true;
}


bool ApplyMhxxSortBiasV790(u32 model,u32 sourceRole) {
    u32 target=0;
    switch(sourceRole) {
        case 3: target=0xFFF9C000u; break; // logical0: -100 * 0x1000
        case 2: target=0x00000000u; break; // logical1
        case 0: target=0x00000000u; break; // logical2
        case 1: target=0x00096000u; break; // logical3: +150 * 0x1000
        case 4: target=0x0012C000u; break; // logical4: +300 * 0x1000
        default: return false;
    }
    if(!ObjectRange(model,0x124)) return false;
    const u32 address=model+0x120;
    const u32 current=ReadMappedWord(address);
    if(current==target) return true;
    // The accepted V789 baseline is zero on all five rows.  Do not overwrite
    // any unexpected native or third-party nonzero value.
    if(current!=0) return false;
    *reinterpret_cast<volatile u32 *>(address)=target;
    return ReadMappedWord(address)==target;
}

GpSortInputsV792::Action *SortCurrentActionLocked(u32 generation) {
    const u32 slot=sortCurrentSlot.load(std::memory_order_relaxed);
    if(slot>=GpSortInputsV792::ActionCapacity) return nullptr;
    GpSortInputsV792::Action &action=sortInputTrace.actions[slot];
    return action.actionGeneration==generation ? &action : nullptr;
}

void SortUpdateCompleteLocked(GpSortInputsV792::Action &action) {
    using namespace GpSortInputsV792;
    u32 complete=0,rejected=0;
    for(u32 row=0;row<LayerCapacity;++row) {
        const Record &record=action.records[row];
        if((record.state&(Claimed|SubmitCaptured|CommandCaptured|ModelPostCaptured|
                          RouteCaptured|DrawBlockCaptured))==
                         (Claimed|SubmitCaptured|CommandCaptured|ModelPostCaptured|
                          RouteCaptured|DrawBlockCaptured)) complete|=1u<<row;
        if(record.reject) rejected|=1u<<row;
    }
    action.completeMask=complete;
    action.rejectedMask=rejected;
}

void SortObserverBegin(u32 generation,u32 packedTag,u32 flags) {
    using namespace GpSortInputsV792;
    u32 identity=sortKeyBuilderIdentity.load(std::memory_order_acquire);
    if(!identity) {
        identity=SortInputCodeIdentity() ? 1u : 0u;
        sortKeyBuilderIdentity.store(identity,std::memory_order_release);
    }
    if(!identity) {
        sortCurrentSlot.store(Invalid,std::memory_order_relaxed);
        return;
    }
    if(!SortInputTryLock()) return;
    const u32 count=sortActionCount.load(std::memory_order_relaxed);
    if(count>=ActionCapacity) {
        sortCurrentSlot.store(Invalid,std::memory_order_relaxed);
        sortOverflowActions.fetch_add(1,std::memory_order_relaxed);
        SortInputUnlock();
        return;
    }
    Action &action=sortInputTrace.actions[count];
    action=Action();
    action.state=1;
    action.slot=count;
    action.actionGeneration=generation;
    action.actionPackedTag=packedTag;
    action.actionFlags=flags;
    sortCurrentSlot.store(count,std::memory_order_relaxed);
    sortActionCount.store(count+1,std::memory_order_release);
    SortInputUnlock();
}

void SortObserverClaim(const GpFiveEventV061::Event &event) {
    using namespace GpSortInputsV792;
    if(!SortInputTryLock()) return;
    Action *action=SortCurrentActionLocked(event.actionGeneration);
    const u32 row=event.operationalRow;
    if(!action || row>=LayerCapacity) { SortInputUnlock(); return; }
    Record &record=action->records[row];
    if(record.state!=Empty) record.reject|=DuplicateStage;
    record.state|=Claimed;
    record.actionGeneration=event.actionGeneration;
    record.actionSlot=action->slot;
    record.operationalRow=row;
    record.sourceRoleCandidate=event.sourceRoleCandidate;
    record.modelDrawSerial=event.modelDrawSerial;
    record.thread=event.thread;
    record.owner=event.owner;
    record.generator=event.generator;
    record.model=event.rowModel;
    record.transform=event.transform;
    record.drawContext=event.drawContext;
    if(!ObjectRange(record.model,0x124)) record.reject|=InvalidModelBias;
    else record.modelBias=ReadMappedWord(record.model+0x120);
    if(!ObjectRange(record.owner,0x20C)) record.reject|=InvalidOwnerBias;
    else record.ownerBias=ReadMappedWord(record.owner+0x208);
    if(ObjectRange(record.transform,MatrixWords*4))
        for(u32 i=0;i<MatrixWords;++i)
            record.transformMatrix[i]=ReadMappedWord(record.transform+i*4);
    else record.reject|=InvalidIdentity;
    if(ObjectRange(record.drawContext,DrawContextWords*4)) {
        for(u32 i=0;i<DrawContextWords;++i)
            record.drawContextWords[i]=ReadMappedWord(record.drawContext+i*4);
        record.drawContext1B8Pre=ReadMappedWord(record.drawContext+0x1B8);
    } else record.reject|=InvalidDrawContext;
    action->claimedMask|=1u<<row;
    SortUpdateCompleteLocked(*action);
    SortInputUnlock();
}

void SortObserverSubmit(u32 token,u32 renderer,u32 drawContext,u32 matrix) {
    using namespace GpSortInputsV792;
    if(!token || token>LayerCapacity) return;
    const u32 row=token-1;
    const GpFiveEventV061::Event &event=fiveEventTrace.events[row];
    if(!SortInputTryLock()) return;
    Action *action=SortCurrentActionLocked(event.actionGeneration);
    if(!action) { SortInputUnlock(); return; }
    Record &record=action->records[row];
    if(record.state&SubmitCaptured) record.reject|=DuplicateStage;
    record.renderer=renderer;
    record.drawContext=drawContext;
    record.rendererMatrixPointer=matrix;
    if(ObjectRange(matrix,MatrixWords*4)) {
        for(u32 i=0;i<MatrixWords;++i) record.rendererMatrix[i]=ReadMappedWord(matrix+i*4);
        for(u32 i=0;i<3;++i) record.keyMatrixTranslationWords[i]=record.rendererMatrix[12+i];
    } else record.reject|=InvalidIdentity;

    // V792 observes the exact static key-builder inputs used by
    // 0x0060F0FC..0x0060F184.  The original helper reads drawContext+0x420,
    // aligns the pointer down to 16 bytes, and then consumes words at
    // +0x08/+0x18/+0x28/+0x38 together with the draw-context anchor and the
    // renderer matrix translation.  This block copies only; it writes no
    // guest render, list, command, matrix, material or view state.
    if(ObjectRange(drawContext,0x424)) {
        record.keyAnchorWords[0]=ReadMappedWord(drawContext+0xE0);
        record.keyAnchorWords[1]=ReadMappedWord(drawContext+0xE4);
        record.keyAnchorWords[2]=ReadMappedWord(drawContext+0xE8);
        record.keyViewRawPointer=ReadMappedWord(drawContext+0x420);
        record.keyViewAlignedPointer=record.keyViewRawPointer&~0xFu;
        if(record.keyViewRawPointer && record.keyViewAlignedPointer &&
           ObjectRange(record.keyViewAlignedPointer,KeyViewWords*4)) {
            for(u32 i=0;i<KeyViewWords;++i)
                record.keyViewWords[i]=ReadMappedWord(record.keyViewAlignedPointer+i*4);
            record.keyInputReady=1;
        } else record.reject|=InvalidKeyView;
    } else record.reject|=InvalidKeyView;
    if(ObjectRange(drawContext,0x1C0)) {
        record.renderRouteFlags=ReadMappedWord(drawContext+0x1BC);
        if(0x208u&(record.renderRouteFlags>>16)) record.reject|=AlternateRenderBranch;
    } else record.reject|=InvalidDrawContext;
    if(ObjectRange(renderer,0x74)) {
        record.effectiveBias=ReadMappedWord(renderer+0x70);
        const u32 expected=record.modelBias+record.ownerBias;
        if(expected!=record.effectiveBias) record.reject|=BiasMismatch;
        if(record.effectiveBias&0xFFFu) record.reject|=BiasNotAligned;
        else record.biasAligned=1;
    } else record.reject|=InvalidRendererBias;
    record.state|=SubmitCaptured;
    action->submitMask|=1u<<row;
    SortUpdateCompleteLocked(*action);
    SortInputUnlock();
}

void SortObserverCommand(const GpFiveEventV061::Event &event) {
    using namespace GpSortInputsV792;
    const u32 row=event.operationalRow;
    if(row>=LayerCapacity) return;
    if(!SortInputTryLock()) return;
    Action *action=SortCurrentActionLocked(event.actionGeneration);
    if(!action) { SortInputUnlock(); return; }
    Record &record=action->records[row];
    if(record.state&CommandCaptured) record.reject|=DuplicateStage;
    record.entryKey=event.listKey;
    record.keyPayload=event.listKey&0x07FFFFFFu;
    record.depthCode=record.keyPayload>>12;
    record.effectiveDepthUnits=0x7FFFu-record.depthCode;
    if(record.biasAligned) {
        const s32 bias=static_cast<s32>(record.effectiveBias)/0x1000;
        record.preBiasDepthUnits=static_cast<u32>(static_cast<s32>(record.depthCode)-bias);
    }
    record.commandPointer=event.commandPointer;
    if(ObjectRange(event.commandPointer,CommandWords*4)) {
        for(u32 i=0;i<CommandWords;++i) record.commandWords[i]=event.commandWords[i];
        record.commandHash=SortInputHashWords(record.commandWords,CommandWords);
    } else record.reject|=InvalidCommand;
    record.state|=CommandCaptured;
    action->commandMask|=1u<<row;
    SortUpdateCompleteLocked(*action);
    SortInputUnlock();
}

void SortObserverPost(u32 token) {
    using namespace GpSortInputsV792;
    if(!token || token>LayerCapacity) return;
    const u32 row=token-1;
    const GpFiveEventV061::Event &event=fiveEventTrace.events[row];
    if(!SortInputTryLock()) return;
    Action *action=SortCurrentActionLocked(event.actionGeneration);
    if(!action) { SortInputUnlock(); return; }
    Record &record=action->records[row];
    if(record.state&ModelPostCaptured) record.reject|=DuplicateStage;
    if(ObjectRange(record.drawContext,0x1BC))
        record.drawContext1B8Post=ReadMappedWord(record.drawContext+0x1B8);
    else record.reject|=InvalidDrawContext;
    if((record.state&CommandCaptured) && record.drawContext1B8Post!=record.entryKey)
        record.reject|=FinalKeyMismatch;
    record.state|=ModelPostCaptured;
    action->postMask|=1u<<row;
    SortUpdateCompleteLocked(*action);
    SortInputUnlock();
}

void SortObserveConsumer(u32 manager,u32 publicationGeneration) {
    using namespace GpSortInputsV792;
    struct Candidate {
        u32 enabled=0,command=0,words[CommandWords]{};
    } candidates[LayerCapacity];
    u32 generation=0,slot=Invalid;
    if(!SortInputTryLock()) return;
    slot=sortCurrentSlot.load(std::memory_order_relaxed);
    if(slot<ActionCapacity) {
        Action &action=sortInputTrace.actions[slot];
        generation=action.actionGeneration;
        ++action.consumerCalls;
        if((action.commandMask&0x1Fu)!=0x1Fu || (action.routeMask&0x1Fu)==0x1Fu) {
            SortInputUnlock();
            return;
        }
        for(u32 row=0;row<LayerCapacity;++row) {
            const Record &record=action.records[row];
            if((record.state&CommandCaptured) && !(record.state&RouteCaptured)) {
                candidates[row].enabled=1;
                candidates[row].command=record.commandPointer;
                for(u32 i=0;i<CommandWords;++i) candidates[row].words[i]=record.commandWords[i];
            }
        }
    }
    SortInputUnlock();
    if(slot>=ActionCapacity || !generation || !ObjectRange(manager,0x7B14)) return;
    const u32 nativeDepth=ReadMappedWord(manager+0x7B10);
    if(nativeDepth>=12) return;
    const u32 descriptor=manager+0x6F10+nativeDepth*12;
    if(!ObjectRange(descriptor,12)) return;
    const u32 cursor=ReadMappedWord(descriptor+4),end=ReadMappedWord(descriptor+8);
    if(cursor>end || (end-cursor)%8 || (end-cursor)/8>GpNestedConsumer::MaxEntries ||
       (cursor!=end && !ObjectRange(cursor,end-cursor))) {
        if(!SortInputTryLock()) return;
        if(Action *action=SortCurrentActionLocked(generation)) {
            for(u32 row=0;row<LayerCapacity;++row)
                if(candidates[row].enabled) action->records[row].reject|=InvalidConsumerRange;
            SortUpdateCompleteLocked(*action);
        }
        SortInputUnlock();
        return;
    }
    struct Frame { u32 base,cursor,end,parentEntry,parentCommand,count,depth; };
    Frame frames[GpNestedConsumer::MaxDepth]={{cursor,cursor,end,0,0,(end-cursor)/8,nativeDepth}};
    u32 frame=0,visited=0;
    u32 pointerMatches[LayerCapacity]{},exactMatches[LayerCapacity]{},matchEntry[LayerCapacity]{};
    u32 ordinal[LayerCapacity]{},depth[LayerCapacity]{},index[LayerCapacity]{};
    u32 parentEntry[LayerCapacity]{},parentCommand[LayerCapacity]{};
    u32 childBase[LayerCapacity]{},childCount[LayerCapacity]{},childEnd[LayerCapacity]{};
    bool complete=true;
    while(true) {
        Frame &current=frames[frame];
        if(current.cursor>=current.end) { if(!frame) break; --frame; continue; }
        if(visited>=GpNestedConsumer::MaxEntries) { complete=false; break; }
        const u32 entry=current.cursor; current.cursor+=8;
        const u32 visitOrdinal=visited++;
        const u32 command=ReadMappedWord(entry+4);
        for(u32 row=0;row<LayerCapacity;++row) {
            if(!candidates[row].enabled || command!=candidates[row].command) continue;
            ++pointerMatches[row];
            if(!ObjectRange(command,CommandWords*4)) continue;
            bool exact=true;
            for(u32 i=0;i<CommandWords;++i)
                if(ReadMappedWord(command+i*4)!=candidates[row].words[i]) exact=false;
            if(!exact) continue;
            ++exactMatches[row];
            if(!matchEntry[row]) {
                matchEntry[row]=entry; ordinal[row]=visitOrdinal; depth[row]=current.depth;
                index[row]=(entry-current.base)/8; parentEntry[row]=current.parentEntry;
                parentCommand[row]=current.parentCommand; childBase[row]=current.base;
                childCount[row]=current.count; childEnd[row]=current.end;
            }
        }
        if(!ObjectRange(command,4) || ((ReadMappedWord(command)>>24)&0xF)!=6) continue;
        if(!ObjectRange(command,16)) { complete=false; break; }
        const u32 nestedBase=ReadMappedWord(command+8),nestedCount=ReadMappedWord(command+12);
        if(nestedCount>GpNestedConsumer::MaxEntries ||
           nestedBase>0xFFFFFFFFu-nestedCount*8u ||
           (nestedCount && !ObjectRange(nestedBase,nestedCount*8u)) ||
           frame+1>=GpNestedConsumer::MaxDepth || visited+nestedCount>GpNestedConsumer::MaxEntries) {
            complete=false; break;
        }
        if(!nestedCount) continue;
        ++frame;
        frames[frame]={nestedBase,nestedBase,nestedBase+nestedCount*8u,
                       entry,command,nestedCount,nativeDepth+frame};
    }
    if(!SortInputTryLock()) return;
    Action *action=SortCurrentActionLocked(generation);
    if(!action) { SortInputUnlock(); return; }
    ++action->consumerWalks;
    for(u32 row=0;row<LayerCapacity;++row) {
        if(!candidates[row].enabled) continue;
        Record &record=action->records[row];
        if(!complete) record.reject|=IncompleteConsumerWalk;
        else if(pointerMatches[row]>1 || exactMatches[row]>1)
            record.reject|=AmbiguousRoute;
        else if(pointerMatches[row]==1 && exactMatches[row]==0)
            record.reject|=InvalidCommand;
        else if(pointerMatches[row]!=1 || exactMatches[row]!=1 || !matchEntry[row])
            continue;
        else {
            record.routeManager=manager;
            record.publicationGeneration=publicationGeneration;
            record.nativeDepth=nativeDepth;
            record.traversalOrdinal=ordinal[row];
            record.routeDepth=depth[row];
            record.indexInParent=index[row];
            record.parentEntry=parentEntry[row];
            record.parentCommand=parentCommand[row];
            record.childBase=childBase[row];
            record.childCount=childCount[row];
            record.childEnd=childEnd[row];
            record.state|=RouteCaptured;
            action->routeMask|=1u<<row;

            // V791 keeps the V790 visual transaction unchanged.  The legacy
            // detailed consumer snapshot is one-shot, so later actions reached
            // the sort observer's exact route walk without re-populating the
            // five-event Listed state used by the tag1/draw-block witness.
            // Mirror only the already exact, generation-qualified route into
            // that observer state; no render/list/command word is modified.
            const u32 fiveEpoch=fiveTraceEpoch.load(std::memory_order_acquire);
            GpFiveEventV061::Event &fiveEvent=fiveEventTrace.events[row];
            const u32 fiveState=fiveEventStates[row].load(std::memory_order_acquire);
            if (!(fiveEpoch&1u) && fiveEvent.actionGeneration==generation &&
                (fiveState&GpFiveEventV061::Command) &&
                !(fiveState&GpFiveEventV061::Listed) &&
                fiveEvent.thread==record.thread &&
                fiveEvent.drawContext==record.drawContext &&
                fiveEvent.commandPointer==record.commandPointer &&
                fiveTraceEpoch.load(std::memory_order_acquire)==fiveEpoch) {
                fiveEvent.listEntry=matchEntry[row];
                fiveEvent.activeListEntry=matchEntry[row];
                fiveEvent.publicationGeneration=publicationGeneration;
                fiveEvent.publicationManager=manager;
                fiveEvent.publicationListBase=cursor;
                fiveEvent.publicationListCount=(end-cursor)/8;
                fiveEvent.state=fiveState|GpFiveEventV061::Listed;
                fiveListedMask.fetch_or(1u<<row,std::memory_order_relaxed);
                fiveEventStates[row].store(fiveEvent.state,std::memory_order_release);
            }
        }
    }
    SortUpdateCompleteLocked(*action);
    SortInputUnlock();
}

void SortCaptureDrawBlocks() {
    using namespace GpSortInputsV792;
    if(!SortInputTryLock()) return;
    const u32 slot=sortCurrentSlot.load(std::memory_order_relaxed);
    if(slot>=ActionCapacity) { SortInputUnlock(); return; }
    Action &action=sortInputTrace.actions[slot];
    for(u32 row=0;row<LayerCapacity;++row) {
        Record &record=action.records[row];
        const GpFiveEventV061::Event &event=fiveEventTrace.events[row];
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        if(record.actionGeneration!=action.actionGeneration || event.actionGeneration!=action.actionGeneration ||
           !(state&GpFiveEventV061::DrawBlock) ||
           (record.state&DrawBlockCaptured)) continue;
        record.drawBlockBase=event.drawBlockBase;
        for(u32 i=0;i<DrawWords;++i) record.drawWords[i]=event.drawWords[i];
        record.drawBlockHash=SortInputHashWords(record.drawWords,DrawWords);
        record.state|=DrawBlockCaptured;
        action.drawBlockMask|=1u<<row;
    }
    SortUpdateCompleteLocked(action);
    SortInputUnlock();
}

void SaveSortInputTrace() {
    if(!sortInputTraceOpen) return;
    if(!SortInputTryLock()) {
        sortDeferredSnapshots.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    sortInputTrace.actionCount=sortActionCount.load(std::memory_order_relaxed);
    sortInputTrace.currentSlot=sortCurrentSlot.load(std::memory_order_relaxed);
    sortInputTrace.overflowActions=sortOverflowActions.load(std::memory_order_relaxed);
    sortInputTrace.snapshotSequence=sortSnapshotSequence.fetch_add(1,std::memory_order_relaxed)+1;
    sortInputTrace.lockContentions=sortLockContentions.load(std::memory_order_relaxed);
    sortInputTrace.keyBuilderIdentity=sortKeyBuilderIdentity.load(std::memory_order_relaxed);
    sortInputTrace.deferredSnapshots=sortDeferredSnapshots.load(std::memory_order_relaxed);
    sortInputSnapshot=sortInputTrace;
    SortInputUnlock();
    if(sortInputFile.Seek(0,File::SET) || sortInputFile.Write(&sortInputSnapshot,sizeof(sortInputSnapshot)) ||
       sortInputFile.Tell()!=sizeof(sortInputSnapshot)) {
        sortInputTraceOpen=false;
        sortInputFile.Close();
    }
}


u32 PerAgeThread() {
    u32 thread=0;
    return svcGetThreadId(&thread,CUR_THREAD_HANDLE) ? 0u : thread;
}

bool PerAgeIdentity(u32 generator,GpPerAgeDrawV817R1::Common &common) {
    using namespace GpPerAgeDrawV817R1;
    const u32 owner=nativeOwner.load(std::memory_order_acquire);
    const u32 generation=lifecycleGeneration.load(std::memory_order_acquire);
    if(!generation || sustainGeneration.load(std::memory_order_acquire)!=generation) return false;
    if(!owner || !generation || !ObjectRange(owner,0x1F4) || !ObjectRange(generator,0x198) ||
       ReadMappedWord(generator+4)!=owner) {
        perAgeRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return false;
    }
    const u32 resource=ReadMappedWord(owner+0xF4);
    if(!ObjectRange(resource,0x78)) {
        perAgeRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return false;
    }
    const auto identity=GpFiveEventV061::DecodeRowIdentity(
        resource,ReadMappedWord(resource+0x68),ReadMappedWord(resource+0x70),
        ReadMappedWord(resource+0x74)&0xFFFF,ReadMappedWord(generator+0x24));
    if(!identity.valid) {
        perAgeRejectedIdentity.fetch_add(1,std::memory_order_relaxed); return false;
    }
    const u64 tick=svcGetSystemTick();
    common.state=Claimed;
    common.sequence=perAgeSequence.fetch_add(1,std::memory_order_relaxed)+1;
    common.tickLow=u32(tick); common.tickHigh=u32(tick>>32);
    common.thread=PerAgeThread(); common.actionGeneration=generation;
    common.ownerAge=ReadMappedWord(owner+0x10C);
    common.operationalRow=identity.operationalRow;
    common.sourceRoleCandidate=identity.sourceRoleCandidate;
    common.owner=owner; common.generator=generator;
    common.transform=ReadMappedWord(generator+0x14);
    return true;
}

bool PerAgeCopyWords(u32 address,u32 *out,u32 count) {
    if(!ObjectRange(address,count*4)) return false;
    for(u32 i=0;i<count;++i) out[i]=ReadMappedWord(address+i*4);
    return true;
}

void PerAgeInputs(const GpPerAgeDrawV817R1::Common &common,GpPerAgeDrawV817R1::ProducerInputs &out) {
    if(ObjectRange(common.owner+0x1A0,0x14)) {
        out.ownerScale[0]=ReadMappedWord(common.owner+0x1A0);
        out.ownerScale[1]=ReadMappedWord(common.owner+0x1A4);
        out.ownerScale[2]=ReadMappedWord(common.owner+0x1A8);
        out.ownerScale[3]=ReadMappedWord(common.owner+0x1B0);
        out.readable|=GpPerAgeDrawV817R1::OwnerScaleReadable;
    }
    if(ObjectRange(common.generator+0x4C,0xFC)) {
        out.generator90=ReadMappedWord(common.generator+0x90);
        out.generator94=ReadMappedWord(common.generator+0x94);
        out.generatorF0=ReadMappedWord(common.generator+0xF0);
        out.generatorF4=ReadMappedWord(common.generator+0xF4);
        PerAgeCopyWords(common.generator+0x138,out.generatorAxis,4);
        out.composerControl[0]=ReadMappedWord(common.generator+0x4C);
        out.composerControl[1]=ReadMappedWord(common.generator+0xE0);
        out.composerControl[2]=ReadMappedWord(common.generator+0xE4);
        out.readable|=GpPerAgeDrawV817R1::GeneratorStateReadable |
            GpPerAgeDrawV817R1::GeneratorAxisReadable;
    }
    if(ObjectRange(common.transform,GpPerAgeDrawV817R1::MatrixWords*4)) {
        PerAgeCopyWords(common.transform,out.inheritedBasis,GpPerAgeDrawV817R1::MatrixWords);
        out.readable|=GpPerAgeDrawV817R1::InheritedBasisReadable;
    }
    if(ObjectRange(common.transform+0xE0,0x30)) {
        out.transformFactors[0]=ReadMappedWord(common.transform+0xE0);
        out.transformFactors[1]=ReadMappedWord(common.transform+0xE4);
        out.transformFactors[2]=ReadMappedWord(common.transform+0xE8);
        out.transformFactors[3]=ReadMappedWord(common.transform+0xFC);
        out.transformFactors[4]=ReadMappedWord(common.transform+0x10C);
        out.readable|=GpPerAgeDrawV817R1::TransformFactorsReadable;
    }
}

void PerAgeMasks(u32 owner,u32 &generatorMask,u32 &instanceMask) {
    generatorMask=0; instanceMask=0;
    if(!ObjectRange(owner,0x1F4)) return;
    const u32 resource=ReadMappedWord(owner+0xF4);
    if(!ObjectRange(resource,0x78)) return;
    const u32 descriptorBase=ReadMappedWord(resource+0x68);
    const u32 recordBase=ReadMappedWord(resource+0x70);
    const u32 rowCount=ReadMappedWord(resource+0x74)&0xFFFF;
    u32 generator=ReadMappedWord(owner+0x1F0);
    for(u32 ordinal=0;ordinal<5 && ObjectRange(generator,0xAC);++ordinal) {
        const auto identity=GpFiveEventV061::DecodeRowIdentity(
            resource,descriptorBase,recordBase,rowCount,ReadMappedWord(generator+0x24));
        if(!identity.valid || identity.operationalRow>=5) return;
        generatorMask|=1u<<identity.operationalRow;
        if(ReadMappedWord(generator+0xA8)) instanceMask|=1u<<identity.operationalRow;
        generator=ReadMappedWord(generator+8);
    }
    if(generator) { generatorMask=0; instanceMask=0; }
}

u32 PerAgeEnvelope(u32 generator,u32 instance) {
    if(!ObjectRange(generator,0xD4) || !ObjectRange(instance,0x0C)) return 0;
    const u32 pool=ReadMappedWord(generator+0x20);
    const u32 extent=ReadMappedWord(generator+0x1C);
    const u32 base=ReadMappedWord(generator+0xBC);
    const u32 stride=ReadMappedWord(generator+0xD0)&0xFFFF;
    const u32 index=ReadMappedWord(instance+8)&0xFFFF;
    const u32 capacity=ReadMappedWord(generator+0xC8)&0xFFFF;
    if(!pool || !stride || index>=capacity) return 0;
    const u64 relative=u64(base)+u64(stride)*index;
    if(relative>0xFFFFFFFFu || relative+0x10u>extent || u64(pool)+relative>0xFFFFFFFFu) return 0;
    const u32 envelope=pool+u32(relative);
    return ObjectRange(envelope,0x10) ? envelope : 0;
}

void PerAgeReset(u32 generation,u32 packedTag,u32 flags) {
    if(perAgeTrace.actionGeneration) return; // Keep the first action; runtime resets separately.
    const u32 hookBits=perAgeTrace.hookBits;
    const u32 writerResult=perAgeTrace.writerEnableResult;
    const u32 composerResult=perAgeTrace.composerEnableResult;
    perAgeTrace=GpPerAgeDrawV817R1::Trace();
    perAgeTrace.version=832;
    perAgeTrace.titleLow=u32(Process::GetTitleID());
    perAgeTrace.titleHigh=u32(Process::GetTitleID()>>32);
    perAgeTrace.hookBits=hookBits;
    perAgeTrace.writerEnableResult=writerResult;
    perAgeTrace.composerEnableResult=composerResult;
    perAgeTrace.actionGeneration=generation;
    perAgeTrace.actionPackedTag=packedTag;
    perAgeTrace.actionFlags=flags;
    perAgeWriterCount.store(0,std::memory_order_relaxed);
    perAgeComposerCount.store(0,std::memory_order_relaxed);
    perAgeDrawCount.store(0,std::memory_order_relaxed);
    perAgeWriterOverflow.store(0,std::memory_order_relaxed);
    perAgeComposerOverflow.store(0,std::memory_order_relaxed);
    perAgeDrawOverflow.store(0,std::memory_order_relaxed);
    perAgeRejectedIdentity.store(0,std::memory_order_relaxed);
    perAgeSequence.store(0,std::memory_order_relaxed);
    perAgeActiveDrawToken.store(0,std::memory_order_relaxed);
    for(u32 i=0;i<GpPerAgeDrawV817R1::Capacity;++i) {
        perAgeWriterStates[i].store(0,std::memory_order_relaxed);
        perAgeComposerStates[i].store(0,std::memory_order_relaxed);
        perAgeDrawStates[i].store(0,std::memory_order_relaxed);
    }
}

__attribute__((noinline)) u32 PerAgeDrawClaim(u32 generator,u32 drawContext,u32 alpha,u32 serial,u32 fiveEventToken) {
    using namespace GpPerAgeDrawV817R1;
    Common common;
    if(!PerAgeIdentity(generator,common)) return 0;
    const u32 slot=perAgeDrawCount.fetch_add(1,std::memory_order_acq_rel);
    if(slot>=Capacity) { perAgeDrawOverflow.fetch_add(1,std::memory_order_relaxed); return 0; }
    DrawRecord &record=perAgeTrace.draws[slot];
    record=DrawRecord(); record.common=common;
    record.modelDrawSerial=serial; record.fiveEventToken=fiveEventToken; record.drawContext=drawContext;
    record.drawAlpha=alpha; record.instance=ReadMappedWord(generator+0xA8);
    static const u16 offsets[16]={
        0x40,0x44,0x48,0xB8,0xC0,0xC4,0xD0,0xD4,
        0xD8,0xE0,0xE4,0xE8,0xF0,0xF4,0xF8,0x110};
    if(ObjectRange(record.instance,0x114)) {
        for(u32 i=0;i<16;++i) record.instancePhase[i]=ReadMappedWord(record.instance+offsets[i]);
        record.readable|=InstancePhaseReadable;
    }
    record.envelope=PerAgeEnvelope(generator,record.instance);
    if(PerAgeCopyWords(record.envelope,record.envelopeWords,4)) record.readable|=EnvelopeReadable;
    PerAgeMasks(common.owner,record.activeGeneratorMask,record.activeInstanceMask);
    if(PerAgeCopyWords(generator+0xF8,record.stagedF8,MatrixWords)) record.readable|=StagedMatrixReadable;
    perAgeDrawStates[slot].store(Claimed,std::memory_order_release);
    return slot+1;
}

bool PerAgeSubmitIdentity(u32 token,u32 drawContext) {
    using namespace GpPerAgeDrawV817R1;
    if(!token || token>Capacity || perAgeActiveDrawToken.load(std::memory_order_acquire)!=token ||
       sustainGeneration.load(std::memory_order_acquire)!=lifecycleGeneration.load(std::memory_order_acquire)) return false;
    u32 thread=0;
    if(svcGetThreadId(&thread,CUR_THREAD_HANDLE)) return false;
    const DrawRecord &record=perAgeTrace.draws[token-1];
    const Common &c=record.common;
    if(!GpSubmitBoundaryV819::Identity(record,thread,
        lifecycleGeneration.load(std::memory_order_acquire),nativeOwner.load(std::memory_order_acquire),drawContext) ||
        !ObjectRange(c.owner,0x1F4) || !ObjectRange(c.generator,0xAC) ||
        ReadMappedWord(c.owner+0x10C)!=c.ownerAge || ReadMappedWord(c.generator+4)!=c.owner ||
        ReadMappedWord(c.generator+0x14)!=c.transform || ReadMappedWord(c.generator+0xA8)!=record.instance) return false;
    const u32 resource=ReadMappedWord(c.owner+0xF4);
    if(!ObjectRange(resource,0x78)) return false;
    const auto identity=GpFiveEventV061::DecodeRowIdentity(resource,
        ReadMappedWord(resource+0x68),ReadMappedWord(resource+0x70),
        ReadMappedWord(resource+0x74)&0xFFFF,ReadMappedWord(c.generator+0x24));
    return identity.valid && identity.operationalRow==c.operationalRow &&
        identity.sourceRoleCandidate==c.sourceRoleCandidate;
}

void PerAgeDrawSubmit(u32 token,u32 drawContext,u32 type,u32 matrix,u32 color,u32 param) {
    using namespace GpPerAgeDrawV817R1;
    if(!PerAgeSubmitIdentity(token,drawContext)) return;
    const u32 slot=token-1;
    DrawRecord &record=perAgeTrace.draws[slot];
    if(record.common.state & (Submitted | ModelReturned | GpSubmitBoundaryV819::Ambiguous)) {
        record.common.state|=GpSubmitBoundaryV819::Ambiguous;
        perAgeDrawStates[slot].store(record.common.state,std::memory_order_release);
        return;
    }
    record.submitType=type; record.submitMatrix=matrix; record.submitParam=param;
    if(ObjectRange(color,4)) {
        record.submitColor=ReadMappedWord(color);
        record.readable|=GpSubmitBoundaryV819::ColorReadable;
    }
    if(PerAgeCopyWords(matrix,record.preAdapterMatrix,MatrixWords)) record.readable|=PreAdapterReadable;
    record.common.state|=Submitted;
    perAgeDrawStates[slot].store(record.common.state,std::memory_order_release);
}

void PerAgeDrawAdapterPost(u32 token,u32 drawContext,u32 matrix,u32 fiveSubmitToken) {
    using namespace GpPerAgeDrawV817R1;
    if(!PerAgeSubmitIdentity(token,drawContext)) return;
    const u32 slot=token-1;
    DrawRecord &record=perAgeTrace.draws[slot];
    if(!GpSubmitBoundaryV819::PostAllowed(record,matrix,fiveSubmitToken)) return;
    if(!PerAgeCopyWords(matrix,record.postAdapterMatrix,MatrixWords)) return;
    for(u32 i=0;i<MatrixWords;++i) {
        if(ReadMappedWord(matrix+i*4)!=record.postAdapterMatrix[i]) {
            record.common.state|=GpSubmitBoundaryV819::Ambiguous;
            perAgeDrawStates[slot].store(record.common.state,std::memory_order_release);
            return;
        }
    }
    record.fiveSubmitToken=fiveSubmitToken;
    record.readable|=PostAdapterReadable;
    record.common.state|=GpSubmitBoundaryV819::Captured;
    // A zero token records the native-submit boundary, not an adapter execution.
    if(fiveSubmitToken) record.common.state|=AdapterReturned;
    perAgeDrawStates[slot].store(record.common.state,std::memory_order_release);
}

void PerAgeDrawPost(u32 token) {
    using namespace GpPerAgeDrawV817R1;
    if(!token || token>Capacity) return;
    const u32 slot=token-1;
    DrawRecord &record=perAgeTrace.draws[slot];
    record.common.state|=ModelReturned;
    perAgeDrawStates[slot].store(record.common.state,std::memory_order_release);
}

constexpr u32 ModelDrawVptr=0x00E43904;
// Runtime correction is independent of the bounded first-action observation slots.
GpSustainedBasisV820::Reference sustainReferences[5];
struct SustainScopeV820 {
    GpSustainedBasisV820::Identity identity;
    u32 age=0,matrix=0,perAgeToken=0;
    bool submitted=false,modified=false;
    u32 before[16]{},after[16]{},ownerMatrix[16]{};
    u32 builder[16]{},staged[16]{},transformBasis[16]{},facing[16]{};
    u32 composerCalls=0; bool composerReady=false;
};
SustainScopeV820 sustainScope;
GpNativeParentV827::Reference nativeParent;
std::atomic<u32> parentHoldCounters[3],parentHoldFirstCounters[3]; // first-matrix admitted,rejected,busy
bool parentHoldClosed=false,parentHoldReady=false;
u32 parentHoldAge=0,parentHoldOwnerState=0,parentHoldGenerator=0,parentHoldTransforms=0;
std::atomic<u32> sustainActive{0};
std::atomic_flag sustainScopeBusy=ATOMIC_FLAG_INIT;
std::atomic<u32> sustainCounters[8];
std::atomic<u32> sustainFirstCounters[8],sustainFirstGeneration{0}; // learned mask, applied, restored, rejected, post mismatch, submits, seed failure, reentry

bool SustainReset() {
    if(sustainScopeBusy.test_and_set(std::memory_order_acquire)) return false;
    // Freeze first-action counters before resetting the independent runtime state.
    if(perAgeTrace.actionGeneration &&
       sustainGeneration.load(std::memory_order_acquire)==perAgeTrace.actionGeneration) {
        for(u32 i=0;i<8;++i) sustainFirstCounters[i].store(sustainCounters[i].load(std::memory_order_acquire),std::memory_order_relaxed);
        for(u32 i=0;i<3;++i)parentHoldFirstCounters[i].store(parentHoldCounters[i].load(std::memory_order_acquire),std::memory_order_relaxed);
        sustainFirstGeneration.store(perAgeTrace.actionGeneration,std::memory_order_release);
    }
    nativeParent=GpNativeParentV827::Reference();
    sustainGeneration.store(0,std::memory_order_release);
    sustainActive.store(0,std::memory_order_release);
    for(u32 i=0;i<5;++i) sustainReferences[i]=GpSustainedBasisV820::Reference();
    for(u32 i=0;i<8;++i) sustainCounters[i].store(0,std::memory_order_relaxed);
    parentHoldClosed=false;parentHoldReady=false;parentHoldAge=0;
    parentHoldOwnerState=parentHoldGenerator=parentHoldTransforms=0;
    for(u32 i=0;i<3;++i)parentHoldCounters[i].store(0,std::memory_order_relaxed);
    // ResetFiveEventTrace publishes the runtime generation before releasing the gate.
    return true;
}

bool SustainE4Matches(u32 actual,u32 expected) {
    // Native update 003BF708/003DA3A8 swaps bits 8 and 9; all other E4 bits remain exact.
    return actual==expected || actual==(expected^0x300u);
}

bool SustainReadIdentity(u32 generator,u32 context,u32 thread,GpSustainedBasisV820::Identity &id) {
    const u32 owner=nativeOwner.load(std::memory_order_acquire);
    if(!nativePasses.load(std::memory_order_acquire) || parentHoldClosed || !thread || !owner || Process::GetTitleID()!=0x000400000011D700ULL ||
       !ObjectRange(owner,0x1F4) || !ObjectRange(generator,0xE8) || !ObjectRange(context,0x1C0) ||
       ReadMappedWord(generator)!=ModelDrawVptr || ReadMappedWord(generator+4)!=owner) return false;
    const u32 resource=ReadMappedWord(owner+0xF4);
    if(!ObjectRange(resource,0x78)) return false;
    const u32 descriptor=ReadMappedWord(generator+0x24);
    const auto row=GpFiveEventV061::DecodeRowIdentity(resource,ReadMappedWord(resource+0x68),
        ReadMappedWord(resource+0x70),ReadMappedWord(resource+0x74)&0xFFFF,descriptor);
    if(!row.valid || row.operationalRow>=5 ||
       !SustainE4Matches(ReadMappedWord(generator+0xE4),GpDynamicBasisV815::ExpectedE4[row.operationalRow])) return false;
    const u32 transform=ReadMappedWord(generator+0x14),instance=ReadMappedWord(generator+0xA8);
    if(!ObjectRange(transform,0x40) || !ObjectRange(instance,0x114)) return false;
    id.generation=sustainGeneration.load(std::memory_order_acquire);
    if(!id.generation || id.generation!=fiveEventTrace.actionGeneration ||
       !GpCircularEffectPolicy::IsPresentationOpening(fiveEventTrace.actionPackedTag,fiveEventTrace.actionFlags)) return false;
    id.owner=owner; id.generator=generator; id.transform=transform; id.instance=instance;
    id.resource=resource; id.descriptor=descriptor; id.row=row.operationalRow;
    id.role=row.sourceRoleCandidate; id.thread=thread; id.context=context;
    return true;
}

u32 SustainBegin(u32 generator,u32 context,u32 thread) {
    if(sustainScopeBusy.test_and_set(std::memory_order_acquire)) {
        sustainCounters[7].fetch_add(1,std::memory_order_relaxed); return 0;
    }
    GpSustainedBasisV820::Identity id;
    if(!SustainReadIdentity(generator,context,thread,id)) {
        sustainScopeBusy.clear(std::memory_order_release); return 0;
    }
    u32 empty=0;
    if(!sustainActive.compare_exchange_strong(empty,id.row+1,std::memory_order_acq_rel)) {
        sustainCounters[7].fetch_add(1,std::memory_order_relaxed);
        sustainScopeBusy.clear(std::memory_order_release); return 0;
    }
    sustainScope=SustainScopeV820(); sustainScope.identity=id;
    sustainScope.age=ReadMappedWord(id.owner+0x10C);
    return id.row+1;
}

u32 SustainSuspend() {
    if (!sustainActive.load(std::memory_order_acquire)) return 0;
    u32 thread=0;
    if(svcGetThreadId(&thread,CUR_THREAD_HANDLE) || thread!=sustainScope.identity.thread) return 0;
    return sustainActive.exchange(0,std::memory_order_acq_rel);
}

bool SustainIdentityCurrent(u32 context) {
    u32 thread=0; GpSustainedBasisV820::Identity current;
    return !svcGetThreadId(&thread,CUR_THREAD_HANDLE) &&
        SustainReadIdentity(sustainScope.identity.generator,context,thread,current) &&
        GpSustainedBasisV820::Same(current,sustainScope.identity) &&
        ReadMappedWord(current.owner+0x10C)==sustainScope.age;
}

void NativeRoleLatch(u32 generator,u32 output) {
    const u32 token=sustainActive.load(std::memory_order_acquire);
    if(!token || token>5 || generator!=sustainScope.identity.generator ||
       !SustainIdentityCurrent(sustainScope.identity.context)) return;
    ++sustainScope.composerCalls; sustainScope.composerReady=false;
    if(sustainScope.composerCalls!=1 || !ObjectRange(output,64) ||
       !ObjectRange(generator,0x138) || !ObjectRange(sustainScope.identity.transform,0x90) ||
       ReadMappedWord(sustainScope.identity.transform+0x8C)!=0xFFFFFFFF) return;
    DynamicBasisCopy(output,sustainScope.builder);
    DynamicBasisCopy(generator+0xF8,sustainScope.staged);
    DynamicBasisCopy(sustainScope.identity.transform,sustainScope.transformBasis);
    sustainScope.composerReady=true;
}

bool NativeRoleCamera(u32 context,u32 *facing) {
    // Ordinary native helpers, not debugger calls; identity checked again before each use.
    if(!ObjectRange(context,0x424) ||
       ReadMappedWord(0x00AC52A4)!=0xE92D4010 || ReadMappedWord(0x00AC52B0)!=0xEBEC21ED ||
       ReadMappedWord(0x005CDA6C)!=0xE5900420 || ReadMappedWord(0x005CDA70)!=0xE3C0000F ||
       ReadMappedWord(0x005CDA74)!=0xE2800040 || ReadMappedWord(0x005CDA78)!=0xE12FFF1E) return false;
    const u32 view=ReadMappedWord(context+0x420)&~0xFu;
    const u32 origin=ReadMappedWord(0x01037C1C);
    if(!view || !ObjectRange(view,0x80) || !ObjectRange(origin,0xD8C)) return false;
    reinterpret_cast<void(*)(void*,void*)>(0x00AC52A4)(facing,reinterpret_cast<void*>(context));
    return GpSustainedBasisV820::Affine(facing);
}

bool NativeRoleFacing(u32 context,const u32 *position,u32 *facing) {
    if(ReadMappedWord(0x00AC4B68)!=0xE2803030 || ReadMappedWord(0x00AC4B88)!=0xE3520009 ||
       ReadMappedWord(0x00AC4B9C)!=0x0A000141 || !NativeRoleCamera(context,facing)) return false;
    // AC4B68 reads up from row1 and returns matrix+0x20; output remains at the original base.
    reinterpret_cast<void*(*)(void*,const void*,u32)>(0x00AC4B68)(facing,position,9);
    return GpSustainedBasisV820::Affine(facing);
}


bool NativeParentMatches(const GpSustainedBasisV820::Identity &id) {
    const auto &r=nativeParent;
    if(!r.valid || r.generation!=id.generation || r.owner!=id.owner ||
       r.player!=ReadMappedWord(0x0106C3F4) || !ObjectRange(r.player,0xF0) ||
       ReadMappedWord(r.player)!=0x00E4F8F8 || !ObjectRange(id.owner,0x160) ||
       ReadMappedWord(id.owner+0x30)!=r.player || ReadMappedWord(id.owner+0x34)!=0xFFFFFFFF ||
       (ReadMappedWord(id.owner+0x114)>>28)!=3 || (ReadMappedWord(id.owner+0x38)&0xFFFF)!=4)return false;
    for(u32 i=0;i<4;++i)if(ReadMappedWord(id.owner+0x50+i*4)!=r.quaternion[i])return false;
    for(u32 i=0;i<16;++i)if(!GpNativeParentV827::WordNear(i,ReadMappedWord(id.owner+0x120+i*4),r.matrix[i]))return false;
    return true;
}

__attribute__((noinline)) u32 SustainBefore(u32 context,u32 matrix) {
    const u32 token=sustainActive.load(std::memory_order_acquire);
    if(!token || token>5 || sustainScope.submitted || !SustainIdentityCurrent(context) ||
       !ObjectRange(matrix,64)) return 0;
    sustainScope.submitted=true; sustainScope.matrix=matrix;
    sustainScope.perAgeToken=perAgeActiveDrawToken.load(std::memory_order_acquire);
    sustainCounters[5].fetch_add(1,std::memory_order_relaxed);
    const u32 owner=sustainScope.identity.owner;
    if(!NativeParentMatches(sustainScope.identity)) { sustainCounters[3].fetch_add(1,std::memory_order_relaxed); return 0; }
    DynamicBasisCopy(matrix,sustainScope.before); DynamicBasisCopy(owner+0x120,sustainScope.ownerMatrix);
    for(u32 i=0;i<16;++i) if(ReadMappedWord(matrix+i*4)!=sustainScope.before[i] ||
        ReadMappedWord(owner+0x120+i*4)!=sustainScope.ownerMatrix[i]) {
        sustainCounters[3].fetch_add(1,std::memory_order_relaxed); return 0;
    }
    return token;
}

void SustainRecordState(u32 state) {
    const u32 token=sustainScope.perAgeToken;
    if(!token || token>GpPerAgeDrawV817R1::Capacity || !PerAgeSubmitIdentity(token,sustainScope.identity.context)) return;
    auto &record=perAgeTrace.draws[token-1];
    if(record.submitMatrix!=sustainScope.matrix) return;
    record.common.state|=state;
    perAgeDrawStates[token-1].store(record.common.state,std::memory_order_release);
}

__attribute__((noinline)) void SustainCalibrate(u32 token,u32 fiveToken) {
    (void)fiveToken;
    if(!token || sustainActive.load(std::memory_order_acquire)!=token ||
       !SustainIdentityCurrent(sustainScope.identity.context)) return;
    if(!sustainScope.composerReady || sustainScope.composerCalls!=1) {
        sustainCounters[3].fetch_add(1,std::memory_order_relaxed); return;
    }
    const u32 row=token-1;
    u32 *facing=sustainScope.facing;
    const bool hadReference=sustainReferences[row].valid;
    if(row==2 || row==3) {
        const u32 model=ReadMappedWord(sustainScope.identity.generator+0x30);
        if(!ObjectRange(model,0x114) || (ReadMappedWord(model+0x10C)&0x10000000) ||
           ReadMappedWord(model+0x110)!=0) {
            sustainCounters[3].fetch_add(1,std::memory_order_relaxed);return;
        }
    }
    for(u32 i=0;i<16;++i) sustainScope.after[i]=sustainScope.before[i];
    if(((row==2 || row==3) && !NativeRoleCamera(sustainScope.identity.context,facing)) ||
       !GpNativePositionV825::Place(sustainReferences[row],sustainScope.identity,
             sustainScope.before,sustainScope.ownerMatrix,facing,sustainScope.after) ||
       ((row==0 || row==4) && !NativeRoleFacing(sustainScope.identity.context,
                                             sustainScope.after+12,facing)) ||
       !GpNativeRoleV822::Compose(row,sustainScope.builder,sustainScope.staged,
             sustainScope.transformBasis,sustainScope.ownerMatrix,sustainScope.after,facing,sustainScope.after)) {
        if(!hadReference) sustainReferences[row].valid=false;
        sustainCounters[3].fetch_add(1,std::memory_order_relaxed); return;
    }
    DynamicBasisRestore(sustainScope.matrix,sustainScope.after);
    for(u32 i=0;i<16;++i) if(ReadMappedWord(sustainScope.matrix+i*4)!=sustainScope.after[i]) {
        DynamicBasisRestore(sustainScope.matrix,sustainScope.before);
        // Keep restoration ownership if rollback readback fails; SustainPost retries it.
        for(u32 j=0;j<16;++j) if(ReadMappedWord(sustainScope.matrix+j*4)!=sustainScope.before[j]) {
            sustainScope.modified=true;
            sustainCounters[4].fetch_add(1,std::memory_order_relaxed); break;
        }
        sustainReferences[row].valid=false;
        sustainCounters[3].fetch_add(1,std::memory_order_relaxed); return;
    }
    sustainScope.modified=true;
    sustainCounters[0].fetch_or(1u<<row,std::memory_order_relaxed);
    sustainCounters[1].fetch_add(1,std::memory_order_relaxed);
    SustainRecordState(GpSustainedBasisV820::Applied);
}

__attribute__((noinline)) void SustainPost(u32 token) {
    if(!token || sustainActive.load(std::memory_order_acquire)!=token || !sustainScope.modified) return;
    if(!ObjectRange(sustainScope.matrix,64)) {
        sustainCounters[4].fetch_add(1,std::memory_order_relaxed);
        sustainReferences[token-1].valid=false; sustainScope.modified=false; return;
    }
    bool same=true;
    for(u32 i=0;i<16;++i) same=same && ReadMappedWord(sustainScope.matrix+i*4)==sustainScope.after[i];
    // The pointer is still in the synchronous submit caller's live stack here.
    DynamicBasisRestore(sustainScope.matrix,sustainScope.before);
    bool restored=true;
    for(u32 i=0;i<16;++i) restored=restored && ReadMappedWord(sustainScope.matrix+i*4)==sustainScope.before[i];
    if(!same || !restored) {
        sustainCounters[4].fetch_add(1,std::memory_order_relaxed);
        sustainReferences[token-1].valid=false;
    }
    if(restored) { sustainCounters[2].fetch_add(1,std::memory_order_relaxed); SustainRecordState(GpSustainedBasisV820::Restored); }
    sustainScope.modified=false;
}

bool ResetFiveEventTrace(u32 generation, u32 packedTag, u32 flags) {
    if(!SustainReset()) return false;
    LifecycleBegin(generation);
    PerAgeReset(generation,packedTag,flags);
    while (fiveTraceSnapshotBusy.test_and_set(std::memory_order_acquire)) {}
    // Odd means reset/publication is in progress; even means stable.
    fiveTraceEpoch.fetch_add(1,std::memory_order_acq_rel);
    fiveActiveSlot.store(0,std::memory_order_relaxed);
    fiveTag1PendingSlot.store(0,std::memory_order_relaxed);
    fiveTag1PendingThread.store(0,std::memory_order_relaxed);
    fiveTag1SuppressedDepth.store(0,std::memory_order_relaxed);
    for (u32 i=0;i<GpFiveEventV061::Capacity;++i)
        fiveEventStates[i].store(GpFiveEventV061::Empty,std::memory_order_relaxed);
    fiveModelSerial.store(0,std::memory_order_relaxed);
    fiveModelCallbacks.store(0,std::memory_order_relaxed);
    fiveClaimedMask.store(0,std::memory_order_relaxed);
    fiveCommandMask.store(0,std::memory_order_relaxed);
    fiveListedMask.store(0,std::memory_order_relaxed);
    fiveDrawBlockMask.store(0,std::memory_order_relaxed);
    fiveRejectedRowIdentity.store(0,std::memory_order_relaxed);
    fiveRejectedThread.store(0,std::memory_order_relaxed);
    fiveRejectedReentry.store(0,std::memory_order_relaxed);
    fiveRejectedDuplicate.store(0,std::memory_order_relaxed);
    fiveRejectedScope.store(0,std::memory_order_relaxed);
    fiveRejectedCommand.store(0,std::memory_order_relaxed);
    fiveRejectedTag1.store(0,std::memory_order_relaxed);
    fiveRejectedDrawBlock.store(0,std::memory_order_relaxed);
    fiveEventTrace=GpFiveEventV061::Trace();
    SortObserverBegin(generation,packedTag,flags);
    MatrixChainReset(generation,packedTag,flags);
    WriterInputsReset(generation,packedTag,flags);
    DynamicBasisReset(generation,packedTag,flags);
    ArcPlacementReset(generation,packedTag,flags);
    ShellBasisReset(generation,packedTag,flags);
    const u64 title=Process::GetTitleID();
    orderRouteTrace=GpOrderRouteV076::Trace();
    orderRouteTrace.titleLow=u32(title);
    orderRouteTrace.titleHigh=u32(title>>32);
    orderRouteTrace.actionGeneration=generation;
    orderRouteTrace.actionPackedTag=packedTag;
    orderRouteTrace.actionFlags=flags;
    orderRouteMask.store(0,std::memory_order_relaxed);
    orderRouteCompleteMask.store(0,std::memory_order_relaxed);
    orderRouteRejectedDuplicate.store(0,std::memory_order_relaxed);
    fiveEventTrace.titleLow=u32(title);
    fiveEventTrace.titleHigh=u32(title>>32);
    fiveEventTrace.actionGeneration=generation;
    fiveEventTrace.actionPackedTag=packedTag;
    fiveEventTrace.actionFlags=flags;
    ResetFivePartialTraceUnlocked(title,generation,packedTag,flags);
    fiveTraceEpoch.fetch_add(1,std::memory_order_release);
    fiveTraceSnapshotBusy.clear(std::memory_order_release);
    sustainGeneration.store(generation,std::memory_order_release);
    sustainScopeBusy.clear(std::memory_order_release);
    return true;
}

u32 FiveFindGeneratorPrevious(u32 owner, u32 generator, bool &bounded) {
    bounded=false;
    if (!ObjectRange(owner,0x1F4)) return 0;
    u32 previous=0;
    u32 node=ReadMappedWord(owner+0x1F0);
    for (u32 i=0;i<GpFiveEventV061::Capacity && node;++i) {
        if (!ObjectRange(node,0x0C)) return 0;
        if (node==generator) { bounded=true; return previous; }
        previous=node;
        node=ReadMappedWord(node+8);
    }
    return 0;
}

u32 FiveClaimModelEvent(u32 generator, u32 drawContext, u32 alpha, u32 owner, u32 thread) {
    using namespace GpFiveEventV061;
    fiveModelCallbacks.fetch_add(1,std::memory_order_relaxed);
    if (!ObjectRange(owner,0x1F4) || !ObjectRange(generator,0x194)) {
        fiveRejectedRowIdentity.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    const u32 resource=ReadMappedWord(owner+0xF4);
    if (!ObjectRange(resource,0x78)) {
        fiveRejectedRowIdentity.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    const u32 descriptorBase=ReadMappedWord(resource+0x68);
    const u32 recordBase=ReadMappedWord(resource+0x70);
    const u32 rowCount=ReadMappedWord(resource+0x74)&0xFFFF;
    const u32 generatorRecord=ReadMappedWord(generator+0x24);
    const u32 generatorCommon=ReadMappedWord(generator+0x2C);
    const RowIdentity identity=DecodeRowIdentity(resource,descriptorBase,recordBase,rowCount,
                                                 generatorRecord);
    if (!identity.valid || !ObjectRange(identity.descriptor,DescriptorStride) ||
        !ObjectRange(identity.record,RecordStride)) {
        fiveRejectedRowIdentity.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    const u32 row=identity.operationalRow;
    u32 expected=Empty;
    if (!fiveEventStates[row].compare_exchange_strong(expected,Claimed,std::memory_order_acq_rel)) {
        fiveRejectedDuplicate.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    Event &event=fiveEventTrace.events[row];
    event=Event();
    event.state=Claimed;
    event.identityFlags=identity.flags;
    event.actionGeneration=fiveEventTrace.actionGeneration;
    event.actionPackedTag=fiveEventTrace.actionPackedTag;
    event.actionFlags=fiveEventTrace.actionFlags;
    event.modelDrawSerial=fiveModelSerial.fetch_add(1,std::memory_order_relaxed)+1;
    event.thread=thread;
    event.owner=owner;
    event.ownerGeneration=fiveEventTrace.actionGeneration;
    event.resource=resource;
    event.descriptorBase=descriptorBase;
    event.recordBase=recordBase;
    event.operationalRow=row;
    event.sourceRoleCandidate=identity.sourceRoleCandidate;
    event.rowDescriptor=generatorRecord;
    event.rowCommon=generatorCommon;
    if (ObjectRange(generatorCommon,4)) event.identityFlags|=CommonPointerReadable;
    event.rowModel=ReadMappedWord(generator+0x30);
    (void)ApplyMhxxSortBiasV790(event.rowModel,event.sourceRoleCandidate);
    event.generator=generator;
    event.generatorVptr=ReadMappedWord(generator);
    bool chainBounded=false;
    event.generatorPrevious=FiveFindGeneratorPrevious(owner,generator,chainBounded);
    event.generatorNext=ReadMappedWord(generator+8);
    if (chainBounded) event.identityFlags|=OwnerChainBounded;
    event.generatorSuccessGeneration=ReadMappedWord(generator+0x190);
    event.generatorState=ReadMappedWord(generator+0x0C);
    event.drawContext=drawContext;
    event.drawAlpha=alpha;
    event.transform=ReadMappedWord(generator+0x14);
    event.instance=ReadMappedWord(generator+0xA8);
    for (u32 i=0;i<DescriptorWords;++i)
        event.descriptorWords[i]=ReadMappedWord(identity.descriptor+i*4);
    for (u32 i=0;i<RecordWords;++i)
        event.recordWords[i]=ReadMappedWord(identity.record+i*4);
    if (ObjectRange(event.instance,0x108)) {
        static const u16 offsets[InstanceWords]={
            0x08,0x0C,0x14,0x20,0x24,0x28,0x30,0x34,0x38,0x40,0x44,0x48,
            0xD0,0xD4,0xD8,0xE0,0xE4,0xE8,0xF0,0xF4,0xF8,0xFC,0x100,0x104};
        for (u32 i=0;i<InstanceWords;++i)
            event.instanceWords[i]=ReadMappedWord(event.instance+offsets[i]);
        event.instanceSlot=event.instanceWords[0]&0xFFFF;
        event.instanceFlags=event.instanceWords[1];
        event.instanceUpdate=event.instanceWords[2];
        event.identityFlags|=InstanceReadable;
    }
    if (ObjectRange(event.transform,MatrixWords*4))
        for (u32 i=0;i<MatrixWords;++i)
            event.transformMatrix[i]=ReadMappedWord(event.transform+i*4);
    MatrixChainClaim(event);
    WriterInputsClaim(event);
    SortObserverClaim(event);
    event.state=Claimed|Model;
    fiveClaimedMask.fetch_or(1u<<row,std::memory_order_relaxed);
    fiveEventStates[row].store(event.state,std::memory_order_release);
    fiveActiveSlot.store(row+1,std::memory_order_release);
    return row+1;
}

__attribute__((noinline)) u32 FiveCaptureSubmit(u32 drawContext, u32 type, u32 matrix, u32 color, u32 param) {
    using namespace GpFiveEventV061;
    const u32 token=fiveActiveSlot.load(std::memory_order_acquire);
    if (!token || token>Capacity) return 0;
    Event &event=fiveEventTrace.events[token-1];
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE) || thread!=event.thread) {
        fiveRejectedThread.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    if (event.state&Submit) {
        fiveRejectedDuplicate.fetch_add(1,std::memory_order_relaxed);
        return 0;
    }
    if (drawContext!=event.drawContext) return 0;
    event.submitContext=drawContext;
    event.submitType=type;
    event.submitColor=ObjectRange(color,4) ? ReadMappedWord(color) : 0;
    event.submitRouteFlags=ObjectRange(drawContext,0x1C0) ? ReadMappedWord(drawContext+0x1BC) : 0;
    event.submitParam=param;
    event.matrixPointer=matrix;
    if (ObjectRange(matrix,MatrixWords*4))
        for (u32 i=0;i<MatrixWords;++i)
            event.effectiveMatrix[i]=ReadMappedWord(matrix+i*4);
    MatrixChainSubmit(event,matrix);
    WriterInputsSubmit(event);
    const u32 arcPlacementToken=event.operationalRow==0 ? ArcPlacementApply(event,matrix) : 0;
    arcPlacementTokens[token-1].store(arcPlacementToken,std::memory_order_release);
    // V822 composes each live builder after this observation; no star-anchor calibration.
    const u32 shellBasisToken=ShellBasisCapture(event,matrix);
    shellBasisTokens[token-1].store(shellBasisToken,std::memory_order_release);
    event.state|=Submit;
    fiveEventStates[token-1].store(event.state,std::memory_order_release);
    return token;
}

void FiveScopeOpen(u32 render, u32 caller, u32 preFlags) {
    using namespace GpFiveEventV061;
    const u32 token=fiveActiveSlot.load(std::memory_order_acquire);
    if (!token || token>Capacity) return;
    Event &event=fiveEventTrace.events[token-1];
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE) || thread!=event.thread || render!=event.drawContext) {
        fiveRejectedThread.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    if (!ObjectRange(render,0x1E4) || (event.state&ScopeOpen)) return;
    event.scopeOpenLr=caller;
    event.scopeOpenCursor=ReadMappedWord(render+0x14);
    event.scopeListBase=ReadMappedWord(render+0x34);
    event.scopeOpenBaseline=ReadMappedWord(render+0x50);
    event.submitRouteFlags=ReadMappedWord(render+0x1BC);
    event.state|=ScopeOpen;
    (void)preFlags;
    fiveEventStates[token-1].store(event.state,std::memory_order_release);
}

void FiveScopeClose(u32 render, u32 caller) {
    using namespace GpFiveEventV061;
    const u32 token=fiveActiveSlot.load(std::memory_order_acquire);
    if (!token || token>Capacity) return;
    Event &event=fiveEventTrace.events[token-1];
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE) || thread!=event.thread || render!=event.drawContext) {
        fiveRejectedThread.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    if (!(event.state&ScopeOpen) || (event.state&Command)) return;
    const bool first=event.scopeOpenLr==0x0060F2E8 && caller==0x0060F3C8;
    const bool second=event.scopeOpenLr==0x0060FF1C && caller==0x0060FFFC;
    if (!first && !second) {
        fiveRejectedScope.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    event.scopePair=first ? 1 : 2;
    event.scopeCloseLr=caller;
    event.commandPointer=event.scopeOpenCursor;
    const u32 listCount=ReadMappedWord(render+0x38);
    if (listCount>4096 || event.scopeOpenBaseline>=listCount ||
        !ObjectRange(event.scopeListBase,listCount*8)) {
        fiveRejectedScope.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    const u32 entry=event.scopeListBase+event.scopeOpenBaseline*8;
    if (!ObjectRange(entry,8) || !ObjectRange(event.commandPointer,CommandWords*4)) {
        fiveRejectedCommand.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    event.listKey=ReadMappedWord(entry);
    for (u32 i=0;i<CommandWords;++i)
        event.commandWords[i]=ReadMappedWord(event.commandPointer+i*4);
    event.state|=Command;
    SortObserverCommand(event);
    FiveCaptureCommandSnapshot(token-1,event);
    fiveCommandMask.fetch_or(1u<<(token-1),std::memory_order_relaxed);
    fiveEventStates[token-1].store(event.state,std::memory_order_release);
}

void FiveReleaseModelEvent(u32 token) {
    using namespace GpFiveEventV061;
    if (!token || token>Capacity) return;
    const u32 row=token-1;
    fiveActiveSlot.store(0,std::memory_order_release);
    const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
    if (state&Command) return;
    // The first draw callback did not create a command. Roll back this row so
    // a later successful draw can claim it; no ordinal is promoted.
    fiveEventTrace.events[row]=Event();
    fiveClaimedMask.fetch_and(~(1u<<row),std::memory_order_relaxed);
    fiveEventStates[row].store(Empty,std::memory_order_release);
}

bool FiveExactCommand(const GpFiveEventV061::Event &event, u32 command) {
    if (command!=event.commandPointer || !ObjectRange(command,GpFiveEventV061::CommandWords*4))
        return false;
    for (u32 i=0;i<GpFiveEventV061::CommandWords;++i)
        if (ReadMappedWord(command+i*4)!=event.commandWords[i]) return false;
    return true;
}

void FiveCapturePublishedLists(u32 manager, u32 generation, u32 source) {
    using namespace GpFiveEventV061;
    fivePartialPublicationCalls.fetch_add(1,std::memory_order_relaxed);
    if (!ObjectRange(manager,0x8A64)) return;
    const u32 listBase=ReadMappedWord(manager+0x6BB4);
    const u32 listCount=ReadMappedWord(manager+0x6BB8);
    const bool listValid=listCount<=4096 && (!listCount || ObjectRange(listBase,listCount*8));
    const u32 activeIndex=ReadMappedWord(manager+0x7B10);
    u32 activeCursor=0, activeEnd=0;
    bool activeValid=false;
    if (activeIndex<12) {
        const u32 descriptor=manager+0x6F10+activeIndex*12;
        activeCursor=ReadMappedWord(descriptor+4);
        activeEnd=ReadMappedWord(descriptor+8);
        const u32 bytes=activeEnd-activeCursor;
        activeValid=activeCursor<=activeEnd && !(bytes%8) && bytes/8<=4096 &&
            (!bytes || ObjectRange(activeCursor,bytes));
    }
    for (u32 row=0;row<Capacity;++row) {
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        if (!(state&Command) || (state&DrawBlock)) continue;
        Event &event=fiveEventTrace.events[row];
        const u32 sourceIndex=source==1 ? 0 : 1;
        FivePublicationAtomic &diagnostic=fivePublicationDiagnostics[row][sourceIndex];
        diagnostic.attempts.fetch_add(1,std::memory_order_relaxed);
        diagnostic.sourceMask.fetch_or(source,std::memory_order_relaxed);
        if (source==1) diagnostic.postPublicationAttempts.fetch_add(1,std::memory_order_relaxed);
        if (source==2) diagnostic.preConsumerAttempts.fetch_add(1,std::memory_order_relaxed);
        diagnostic.lastGeneration.store(generation,std::memory_order_relaxed);
        diagnostic.lastManager.store(manager,std::memory_order_relaxed);
        diagnostic.lastGlobalListBase.store(listBase,std::memory_order_relaxed);
        diagnostic.lastGlobalListCount.store(listCount,std::memory_order_relaxed);
        diagnostic.lastGlobalValid.store(listValid ? 1u : 0u,std::memory_order_relaxed);
        diagnostic.lastActiveIndex.store(activeIndex,std::memory_order_relaxed);
        diagnostic.lastActiveCursor.store(activeCursor,std::memory_order_relaxed);
        diagnostic.lastActiveEnd.store(activeEnd,std::memory_order_relaxed);
        diagnostic.lastActiveValid.store(activeValid ? 1u : 0u,std::memory_order_relaxed);
        diagnostic.commandSelfChangedMask.fetch_or(
            FiveCommandChangedMask(event,event.commandPointer),std::memory_order_relaxed);
        const u32 originalHash=FiveCommandHashWords(event.commandWords);
        diagnostic.originalCommandHash.store(originalHash,std::memory_order_relaxed);
        diagnostic.lastCommandHash.store(FiveCommandHashAt(event.commandPointer),
                                         std::memory_order_relaxed);

        u32 matches=0, entryFound=0;
        if (listValid) {
            diagnostic.globalValidAttempts.fetch_add(1,std::memory_order_relaxed);
            diagnostic.globalEntriesScanned.fetch_add(listCount,std::memory_order_relaxed);
            for (u32 i=0;i<listCount;++i) {
                const u32 entry=listBase+i*8;
                const u32 key=ReadMappedWord(entry);
                const u32 command=ReadMappedWord(entry+4);
                const bool pointer=command==event.commandPointer;
                const u32 changed=FiveCommandChangedMask(event,command);
                const bool content=changed==0;
                const bool hashMatch=FiveCommandHashAt(command)==originalHash;
                const bool keyMatch=key==event.listKey;
                const bool exact=pointer && content;
                if (pointer) diagnostic.globalPointerMatches.fetch_add(1,std::memory_order_relaxed);
                if (content) diagnostic.globalContentMatches.fetch_add(1,std::memory_order_relaxed);
                if (hashMatch) diagnostic.globalHashMatches.fetch_add(1,std::memory_order_relaxed);
                if (keyMatch) {
                    diagnostic.globalKeyMatches.fetch_add(1,std::memory_order_relaxed);
                    FiveRememberFirstKey(diagnostic.firstGlobalKeyEntry,
                        diagnostic.firstGlobalKeyCommand,diagnostic.firstGlobalKeyChangedMask,
                        entry,command,changed);
                }
                if (exact) {
                    diagnostic.globalExactMatches.fetch_add(1,std::memory_order_relaxed);
                    ++matches;
                    if (!entryFound) entryFound=entry;
                }
            }
        }
        if (matches==1) {
            event.listEntry=entryFound;
            event.publicationGeneration=generation;
            event.publicationManager=manager;
            event.publicationListBase=listBase;
            event.publicationListCount=listCount;
            event.state|=Listed;
            fiveListedMask.fetch_or(1u<<row,std::memory_order_relaxed);
            fiveEventStates[row].store(event.state,std::memory_order_release);
        }
        if (activeValid) {
            diagnostic.activeValidAttempts.fetch_add(1,std::memory_order_relaxed);
            diagnostic.activeEntriesScanned.fetch_add((activeEnd-activeCursor)/8,
                                                       std::memory_order_relaxed);
            for (u32 entry=activeCursor;entry<activeEnd;entry+=8) {
                const u32 key=ReadMappedWord(entry);
                const u32 command=ReadMappedWord(entry+4);
                const bool pointer=command==event.commandPointer;
                const u32 changed=FiveCommandChangedMask(event,command);
                const bool content=changed==0;
                const bool hashMatch=FiveCommandHashAt(command)==originalHash;
                const bool keyMatch=key==event.listKey;
                const bool exact=pointer && content;
                if (pointer) diagnostic.activePointerMatches.fetch_add(1,std::memory_order_relaxed);
                if (content) diagnostic.activeContentMatches.fetch_add(1,std::memory_order_relaxed);
                if (hashMatch) diagnostic.activeHashMatches.fetch_add(1,std::memory_order_relaxed);
                if (keyMatch) {
                    diagnostic.activeKeyMatches.fetch_add(1,std::memory_order_relaxed);
                    FiveRememberFirstKey(diagnostic.firstActiveKeyEntry,
                        diagnostic.firstActiveKeyCommand,diagnostic.firstActiveKeyChangedMask,
                        entry,command,changed);
                }
                if (exact) {
                    diagnostic.activeExactMatches.fetch_add(1,std::memory_order_relaxed);
                    if (!event.activeListEntry) event.activeListEntry=entry;
                }
            }
        }
        fivePartialPublicationAttemptMask.fetch_or(1u<<row,std::memory_order_release);
    }
}


// V067 reuses the existing ConsumerHook and walks the native tag-6 hierarchy
// once.  A V061 row becomes Listed only after a complete bounded traversal
// finds one pointer-and-eight-word-exact child entry for that row.
void __attribute__((noinline)) FiveCaptureNestedConsumerLists(
    u32 manager, u32 publicationGeneration) {
    using namespace GpFiveEventV061;
    if (fiveCommandMask.load(std::memory_order_acquire)==fiveListedMask.load(std::memory_order_acquire) ||
        !ObjectRange(manager,0x7B14)) return;
    const u32 epoch=fiveTraceEpoch.load(std::memory_order_acquire);
    const u32 generation=sustainGeneration.load(std::memory_order_acquire);
    const u32 owner=nativeOwner.load(std::memory_order_acquire);
    if ((epoch&1u) || !generation || !owner) return;
    const u32 nativeDepth=ReadMappedWord(manager+0x7B10);
    if (nativeDepth>=GpNestedConsumer::MaxDepth) return;
    const u32 descriptor=manager+0x6F10+nativeDepth*12;
    const u32 cursor=ReadMappedWord(descriptor+4), end=ReadMappedWord(descriptor+8);
    if (cursor>=end || (end-cursor)%8 || (end-cursor)/8>GpNestedConsumer::MaxEntries ||
        !ObjectRange(cursor,end-cursor)) return;
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE)) return;
    const u32 context=manager+0xA0;
    u32 candidates=0;
    for (u32 row=0;row<Capacity;++row) {
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        const auto& event=fiveEventTrace.events[row];
        if ((state&Command) && !(state&Listed) && !(state&DrawBlock) &&
            event.actionGeneration==generation && event.owner==owner &&
            event.thread==thread && event.drawContext==context)
            candidates|=1u<<row;
    }
    if (!candidates) return;

    struct Frame {
        u32 base, cursor, end, ownerEntry, ownerCommand, childCount, depth;
    };
    Frame frames[GpNestedConsumer::MaxDepth]={
        {cursor,cursor,end,0,0,(end-cursor)/8,nativeDepth}
    };
    u32 frame=0, visited=0;
    u32 pointerMatches[Capacity]{}, exactMatches[Capacity]{}, matchEntries[Capacity]{};
    u32 matchOrdinal[Capacity]{}, matchDepth[Capacity]{}, matchIndex[Capacity]{};
    u32 matchParentEntry[Capacity]{}, matchParentCommand[Capacity]{};
    u32 matchChildBase[Capacity]{}, matchChildCount[Capacity]{}, matchChildEnd[Capacity]{};
    bool complete=true;
    while (true) {
        Frame &current=frames[frame];
        if (current.cursor>=current.end) {
            if (!frame) break;
            --frame;
            continue;
        }
        if (visited>=GpNestedConsumer::MaxEntries) { complete=false; break; }
        const u32 entry=current.cursor;
        current.cursor+=8;
        const u32 ordinal=visited;
        ++visited;
        const u32 command=ReadMappedWord(entry+4);
        for (u32 row=0;row<Capacity;++row) {
            const u32 bit=1u<<row;
            if (!(candidates&bit)) continue;
            const Event &event=fiveEventTrace.events[row];
            if (command!=event.commandPointer) continue;
            ++pointerMatches[row];
            if (!ObjectRange(command,CommandWords*4)) continue;
            bool exact=true;
            for (u32 i=0;i<CommandWords;++i)
                if (ReadMappedWord(command+i*4)!=event.commandWords[i]) exact=false;
            if (!exact) continue;
            ++exactMatches[row];
            if (!matchEntries[row]) {
                matchEntries[row]=entry;
                matchOrdinal[row]=ordinal;
                matchDepth[row]=current.depth;
                matchIndex[row]=(entry-current.base)/8;
                matchParentEntry[row]=current.ownerEntry;
                matchParentCommand[row]=current.ownerCommand;
                matchChildBase[row]=current.base;
                matchChildCount[row]=current.childCount;
                matchChildEnd[row]=current.end;
            }
        }
        if (!ObjectRange(command,4) || ((ReadMappedWord(command)>>24)&0xF)!=6) continue;
        if (!ObjectRange(command,16)) { complete=false; break; }
        const u32 childBase=ReadMappedWord(command+8);
        const u32 childCount=ReadMappedWord(command+12);
        if (childCount>GpNestedConsumer::MaxEntries ||
            childBase>0xFFFFFFFFu-childCount*8u ||
            (childCount && !ObjectRange(childBase,childCount*8u)) ||
            nativeDepth+frame+1>=GpNestedConsumer::MaxDepth ||
            visited+childCount>GpNestedConsumer::MaxEntries) {
            complete=false;
            break;
        }
        if (!childCount) continue;
        ++frame;
        frames[frame]={childBase,childBase,childBase+childCount*8u,
                       entry,command,childCount,nativeDepth+frame};
    }
    if (!complete || fiveTraceEpoch.load(std::memory_order_acquire)!=epoch ||
        sustainGeneration.load(std::memory_order_acquire)!=generation ||
        nativeOwner.load(std::memory_order_acquire)!=owner) return;
    for (u32 row=0;row<Capacity;++row) {
        const u32 bit=1u<<row;
        if (!(candidates&bit) || pointerMatches[row]!=1 || exactMatches[row]!=1 ||
            !ObjectRange(matchEntries[row],8)) continue;
        Event &event=fiveEventTrace.events[row];
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        if (!(state&Command) || (state&Listed) || event.thread!=thread ||
            event.drawContext!=context ||
            !FiveExactCommand(event,ReadMappedWord(matchEntries[row]+4))) continue;
        event.listEntry=matchEntries[row];
        event.activeListEntry=matchEntries[row];
        event.publicationGeneration=publicationGeneration;
        event.publicationManager=manager;
        event.publicationListBase=cursor;
        event.publicationListCount=(end-cursor)/8;
        event.state=state|Listed;
        fiveListedMask.fetch_or(bit,std::memory_order_relaxed);
        fiveEventStates[row].store(event.state,std::memory_order_release);
        GpOrderRouteV076::Record &route=orderRouteTrace.records[row];
        if (route.state) {
            orderRouteRejectedDuplicate.fetch_add(1,std::memory_order_relaxed);
        } else {
            route=GpOrderRouteV076::Record();
            route.state=GpOrderRouteV076::RouteCaptured;
            route.operationalRow=row;
            route.sourceRoleCandidate=event.sourceRoleCandidate;
            route.modelDrawSerial=event.modelDrawSerial;
            route.thread=thread;
            route.actionGeneration=event.actionGeneration;
            route.publicationGeneration=publicationGeneration;
            route.manager=manager;
            route.nativeDepth=nativeDepth;
            route.topBase=cursor;
            route.topCount=(end-cursor)/8;
            route.traversalOrdinal=matchOrdinal[row];
            route.depth=matchDepth[row];
            route.entry=matchEntries[row];
            route.indexInParent=matchIndex[row];
            route.key=ReadMappedWord(matchEntries[row]);
            route.command=ReadMappedWord(matchEntries[row]+4);
            route.parentEntry=matchParentEntry[row];
            route.parentCommand=matchParentCommand[row];
            route.childBase=matchChildBase[row];
            route.childCount=matchChildCount[row];
            route.childEnd=matchChildEnd[row];
            route.activeIndex=nativeDepth;
            route.activeCursor=cursor;
            route.activeEnd=end;
            for (u32 i=0;i<GpOrderRouteV076::CommandWords;++i)
                route.commandWords[i]=event.commandWords[i];
            orderRouteMask.fetch_or(bit,std::memory_order_release);
        }
    }
}

void FiveTag1Before(u32 manager, u32 stateCache, u32 stateValue, u32 command) {
    using namespace GpFiveEventV061;
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE)) return;
    if (fiveTag1PendingSlot.load(std::memory_order_acquire)) {
        if (fiveTag1PendingThread.load(std::memory_order_acquire)==thread)
            fiveTag1SuppressedDepth.fetch_add(1,std::memory_order_acq_rel);
        fiveRejectedReentry.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    for (u32 row=0;row<Capacity;++row) {
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        if (!(state&Listed) || (state&Tag1)) continue;
        Event &event=fiveEventTrace.events[row];
        if (thread!=event.thread || event.publicationManager!=manager || !event.listEntry ||
            !ObjectRange(event.listEntry,8) ||
            !FiveExactCommand(event,ReadMappedWord(event.listEntry+4)) ||
            !FiveExactCommand(event,command)) continue;
        if (!ObjectRange(stateCache,0xC14)) {
            fiveRejectedTag1.fetch_add(1,std::memory_order_relaxed);
            return;
        }
        event.publicationManager=manager;
        event.stateCache=stateCache;
        event.stateValue=stateValue;
        event.cacheBefore=ReadMappedWord(stateCache+0xC98);
        event.cursorBefore=ReadMappedWord(stateCache+0xC08);
        fiveTag1PendingThread.store(thread,std::memory_order_relaxed);
        fiveTag1PendingSlot.store(row+1,std::memory_order_release);
        return;
    }
}

void FiveTag1After() {
    using namespace GpFiveEventV061;
    u32 thread=0;
    if (svcGetThreadId(&thread,CUR_THREAD_HANDLE)) return;
    if (fiveTag1PendingThread.load(std::memory_order_acquire)!=thread) return;
    const u32 suppressed=fiveTag1SuppressedDepth.load(std::memory_order_acquire);
    if (suppressed) {
        fiveTag1SuppressedDepth.fetch_sub(1,std::memory_order_acq_rel);
        return;
    }
    const u32 token=fiveTag1PendingSlot.exchange(0,std::memory_order_acq_rel);
    fiveTag1PendingThread.store(0,std::memory_order_release);
    if (!token || token>Capacity) return;
    Event &event=fiveEventTrace.events[token-1];
    if (thread!=event.thread ||
        !ObjectRange(event.stateCache,0xC14)) {
        fiveRejectedTag1.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    event.cacheAfter=ReadMappedWord(event.stateCache+0xC98);
    event.cursorAfter=ReadMappedWord(event.stateCache+0xC08);
    if (event.cursorAfter<event.cursorBefore) {
        fiveRejectedTag1.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    event.helperWordCount=event.cursorAfter-event.cursorBefore;
    if (event.helperWordCount!=0 && event.helperWordCount!=34) {
        fiveRejectedTag1.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    const u32 base=ReadMappedWord(event.stateCache+0xC04);
    if (!base || base>=0x40000000 || event.cursorAfter>(0x40000000-base)/4) {
        fiveRejectedTag1.fetch_add(1,std::memory_order_relaxed);
        return;
    }
    event.drawBlockBase=base+event.cursorAfter*4;
    event.state|=Tag1;
    fiveEventStates[token-1].store(event.state,std::memory_order_release);
}

void FiveFinalizeDrawBlocks() {
    using namespace GpFiveEventV061;
    for (u32 row=0;row<Capacity;++row) {
        const u32 state=fiveEventStates[row].load(std::memory_order_acquire);
        if (!(state&Tag1) || (state&DrawBlock)) continue;
        Event &event=fiveEventTrace.events[row];
        if (!ObjectRange(event.stateCache,0xC14) || !ObjectRange(event.drawBlockBase,DrawWords*4)) {
            fiveRejectedDrawBlock.fetch_add(1,std::memory_order_relaxed);
            continue;
        }
        const u32 base=ReadMappedWord(event.stateCache+0xC04);
        const u32 cursor=ReadMappedWord(event.stateCache+0xC08);
        if (event.drawBlockBase!=base+event.cursorAfter*4 || cursor<event.cursorAfter+DrawWords) {
            fiveRejectedDrawBlock.fetch_add(1,std::memory_order_relaxed);
            continue;
        }
        for (u32 i=0;i<DrawWords;++i)
            event.drawWords[i]=ReadMappedWord(event.drawBlockBase+i*4);
        event.state|=DrawBlock;
        fiveDrawBlockMask.fetch_or(1u<<row,std::memory_order_relaxed);
        fiveEventStates[row].store(event.state,std::memory_order_release);
    }
}

TargetListState ReadTargetListState(u32 render) {
    TargetListState state;
    if (!ObjectRange(render,0x50)) return state;
    state.flags=ReadMappedWord(render+0x4C);
    state.base=ReadMappedWord(render+0x34);
    state.count=ReadMappedWord(render+0x38);
    state.valid=state.count<=4096 && (!state.count || ObjectRange(state.base,state.count*8));
    if (!state.valid) return state;
    for (u32 i=0;i<state.count;++i) {
        const u32 command=ReadMappedWord(state.base+i*8+4);
        if (command!=scopeSnapshot.openCursor) continue;
        ++state.pointerMatches;
        if (!ObjectRange(command,32)) continue;
        bool exact=true;
        for (u32 j=0;j<8;++j)
            if (ReadMappedWord(command+j*4)!=scopeSnapshot.command[j]) exact=false;
        if (exact) ++state.exactMatches;
    }
    return state;
}

bool TargetListTransition(const TargetListState &state) {
    return !state.valid || state.pointerMatches!=1 || state.exactMatches!=1;
}

BatchOutputState ReadBatchOutput(u32 batch) {
    BatchOutputState state;
    if (!ObjectRange(batch,0x1A8)) return state;
    state.base=ReadMappedWord(batch+0x20);
    state.count=(ReadMappedWord(batch+0x1A4)>>19)&0xFFF;
    state.valid=state.count<=4096 && (!state.count || ObjectRange(state.base,state.count*8));
    if (!state.valid) return state;
    for (u32 i=0;i<state.count;++i) {
        const u32 entry=state.base+i*8;
        const u32 word0=ReadMappedWord(entry);
        const u32 command=ReadMappedWord(entry+4);
        if (word0!=scopeSnapshot.listWord0 || !ObjectRange(command,32) ||
            (ReadMappedWord(command)>>28)!=1) continue;
        ++state.matches;
        if (state.entry) continue;
        state.entry=entry;
        state.entryWord0=word0;
        state.entryWord1=command;
        for (u32 j=0;j<8;++j) state.command[j]=ReadMappedWord(command+j*4);
    }
    return state;
}

GpRing::Sample ReadGpSampleFromHook() {
    GpRing::Sample sample;
    const u32 player=ReadMappedWord(0x0106C3F4);
    if (!ObjectRange(player, 0xA2A0) || ReadMappedWord(player) != 0x00E4F8F8) return sample;
    const u32 animation=ReadMappedWord(player + 0xA29C);
    if (!ObjectRange(animation, 0xF4)) return sample;
    sample.packedTag=ReadMappedWord(player + 0x11A8);
    sample.flags=ReadMappedWord(animation + 0xF0);
    sample.player = player;
    sample.animation = animation;
    sample.readable = true;
    sample.qualified = GpTriggerV829::IsSupportedGpActionTag(sample.packedTag);
    return sample;
}

bool ReadExpected(u32 address, u32 expected) {
    u32 value=0;
    return Process::Read32(address, value) && value == expected;
}

GpNative::Snapshot ReadGpNativePreflight(u32 player, bool dispatchCodeAdmitted) {
    GpNative::Snapshot s;
    s.codeIdentity = dispatchCodeAdmitted && ReadExpected(GpNative::ResourceAcquireByName, 0xE92D5FFF) &&
        ReadExpected(0x00BF3124, 0xE3A01010) && ReadExpected(0x00AE8FBC, 0xE92D40F0) &&
        ReadExpected(0x0062F62C, 0xE92D47F0) && ReadExpected(0x00BC8848, 0xE1A01000) &&
        ReadExpected(0x00C2CF0C, 0xE92D4070) && ReadExpected(0x00C2EC70, 0xE59F104C);
    s.managerValid = Process::Read32(0x01037C64, s.manager) && ObjectRange(s.manager, 0xD20);
    if (s.managerValid) {
        Process::Read32(s.manager, s.managerVptr);
        Process::Read32(s.manager + 0x614, s.groupCount);
        Process::Read32(s.manager + 0xD1C, s.stageCount);
        Process::Read32(s.manager + 0x698, s.stageUsed);
        Process::Read32(s.manager + 0x69C, s.stageCapacity);
        s.stageDataValid = Process::Read32(s.manager + 0x6A4, s.stageData) && s.stageCapacity &&
            s.stageCapacity <= 0x40 && ObjectRange(s.stageData, s.stageCapacity * 4);
    }
    s.contextValid = Process::Read32(player + 0xE30, s.context) && ObjectRange(s.context, 0x6F18);
    if (s.contextValid) {
        s.shield = s.context + 0x6CF0;
        s.shieldValid = ObjectRange(s.shield, 0x228) && Process::Read32(s.shield, s.shieldVptr);
        s.shieldBoneBaseValid = s.shieldValid && Process::Read32(s.shield + 0x224, s.shieldBoneBase) &&
            ObjectRange(s.shieldBoneBase, 4);
    }
    return s;
}

__attribute__((noinline)) GpNative::Snapshot ReadGpNativePreflightDirect(u32 player, u32 manager) {
    GpNative::Snapshot s;
    s.codeIdentity = nativeDispatchReady.load(std::memory_order_acquire) &&
        ReadMappedWord(GpNative::ResourceAcquireByName)==0xE92D5FFF &&
        ReadMappedWord(0x00BF3124)==0xE3A01010 &&
        ReadMappedWord(0x00AE8FBC)==0xE92D40F0 && ReadMappedWord(0x0062F62C)==0xE92D47F0 &&
        ReadMappedWord(0x00BC8848)==0xE1A01000 && ReadMappedWord(0x00C2CF0C)==0xE92D4070 &&
        ReadMappedWord(0x00C2EC70)==0xE59F104C;
    s.manager=manager;
    s.managerValid=ObjectRange(manager,0xD20) && ReadMappedWord(0x01037C64)==manager;
    if (s.managerValid) {
        s.managerVptr=ReadMappedWord(manager);
        s.groupCount=ReadMappedWord(manager+0x614);
        s.stageCount=ReadMappedWord(manager+0xD1C);
        s.stageUsed=ReadMappedWord(manager+0x698);
        s.stageCapacity=ReadMappedWord(manager+0x69C);
        s.stageData=ReadMappedWord(manager+0x6A4);
        s.stageDataValid=s.stageCapacity && s.stageCapacity<=0x40 &&
            ObjectRange(s.stageData,s.stageCapacity*4);
    }
    s.context=ReadMappedWord(player+0xE30);
    s.contextValid=ObjectRange(s.context,0x6F18);
    if (s.contextValid) {
        s.shield=s.context+0x6CF0;
        s.shieldValid=ObjectRange(s.shield,0x228);
        if (s.shieldValid) s.shieldVptr=ReadMappedWord(s.shield);
        if (s.shieldValid) s.shieldBoneBase=ReadMappedWord(s.shield+0x224);
        s.shieldBoneBaseValid=s.shieldValid && ObjectRange(s.shieldBoneBase,4);
    }
    return s;
}

void RejectNative(u32 reject, u32 detail, GpNative::RuntimeStage stage, GpNative::Disposition disposition) {
    nativeRejectBits.store(reject,std::memory_order_relaxed);
    nativeDetailBits.store(detail,std::memory_order_relaxed);
    nativeStage.store(stage,std::memory_order_relaxed);
    nativeDisposition.store(u32(disposition),std::memory_order_release);
}

bool NativeOwnerLinked(u32 manager, u32 owner) {
    u32 node=ReadMappedWord(manager+0x20+GpNative::OwnerGroup*0x18);
    for (u32 i=0; i<0x40 && node; ++i) {
        if (!ObjectRange(node,0x10)) return false;
        if (node==owner) return true;
        node=ReadMappedWord(node+0x0C);
    }
    return false;
}

void LifecycleBegin(u32 generation) {
    u32 expected=0;
    lifecycleGeneration.compare_exchange_strong(expected,generation,std::memory_order_acq_rel);
}

void FollowNativeOwner(u32 manager) {
    if (!nativePasses.load(std::memory_order_acquire) || nativeFollowClosed.load(std::memory_order_relaxed)) return;
    CountGpTraffic(nativeFollowSamples);
    const u32 owner=nativeOwner.load(std::memory_order_relaxed);
    if (!ObjectRange(owner,0x2A8) || !NativeOwnerLinked(manager,owner)) {
        CountGpTraffic(nativeUnlinkedSamples);
        nativeFollowClosed.store(true,std::memory_order_release);
        // The manager no longer owns the prior object.  Close follow state
        // before rearming so a new GP edge cannot overlap a linked owner.
        nativePasses.store(0,std::memory_order_release);
        nativeAttempted.store(false,std::memory_order_release);
        return;
    }

    const u32 linkedBefore=nativeLinkedSamples.fetch_add(1,std::memory_order_relaxed);
    const u32 ownerState=ReadMappedWord(owner+4);
    const u32 recordCount=ReadMappedWord(owner+0x1E4)&0xFFFF;
    const u32 record=ReadMappedWord(owner+0x1F4);
    const u32 generator=ReadMappedWord(owner+0x1F0);
    nativeOwnerStateLast.store(ownerState,std::memory_order_relaxed);
    nativeOwnerF0Last.store(ReadMappedWord(owner+0xF0),std::memory_order_relaxed);
    nativeOwner118Last.store(ReadMappedWord(owner+0x118),std::memory_order_relaxed);
    nativeRecordCountLast.store(recordCount,std::memory_order_relaxed);
    nativeOwnerXLast.store(ReadMappedWord(owner+0x150),std::memory_order_relaxed);
    nativeOwnerYLast.store(ReadMappedWord(owner+0x154),std::memory_order_relaxed);
    nativeOwnerZLast.store(ReadMappedWord(owner+0x158),std::memory_order_relaxed);
    if (!linkedBefore) {
        nativeOwnerStateFirst.store(ownerState,std::memory_order_relaxed);
        nativeOwnerXFirst.store(ReadMappedWord(owner+0x150),std::memory_order_relaxed);
        nativeOwnerYFirst.store(ReadMappedWord(owner+0x154),std::memory_order_relaxed);
        nativeOwnerZFirst.store(ReadMappedWord(owner+0x158),std::memory_order_relaxed);
    }

    if (recordCount && ObjectRange(record,0x11C)) {
        const u32 serial=ReadMappedWord(record+0x118);
        nativeRecordSerialLast.store(serial,std::memory_order_relaxed);
        nativeRecordXLast.store(ReadMappedWord(record+0xC0),std::memory_order_relaxed);
        nativeRecordYLast.store(ReadMappedWord(record+0xC4),std::memory_order_relaxed);
        nativeRecordZLast.store(ReadMappedWord(record+0xC8),std::memory_order_relaxed);
        if (!linkedBefore) {
            nativeRecordSerialFirst.store(serial,std::memory_order_relaxed);
            nativeRecordXFirst.store(ReadMappedWord(record+0xC0),std::memory_order_relaxed);
            nativeRecordYFirst.store(ReadMappedWord(record+0xC4),std::memory_order_relaxed);
            nativeRecordZFirst.store(ReadMappedWord(record+0xC8),std::memory_order_relaxed);
        }
    }

    if (ObjectRange(generator,0x194)) {
        const u32 generatorState=ReadMappedWord(generator+0x0C);
        const u32 success=ReadMappedWord(generator+0x190);
        const u32 instance=ReadMappedWord(generator+0xA8);
        nativeGenerator.store(generator,std::memory_order_relaxed);
        nativeGeneratorVptr.store(ReadMappedWord(generator),std::memory_order_relaxed);
        nativeGeneratorRow.store((ReadMappedWord(generator+0x10)>>16)&0xFFFF,std::memory_order_relaxed);
        nativeGeneratorStateLast.store(generatorState,std::memory_order_relaxed);
        if (!linkedBefore) nativeGeneratorStateFirst.store(generatorState,std::memory_order_relaxed);
        u32 maximum=nativeGeneratorSuccessMax.load(std::memory_order_relaxed);
        while (success>maximum && !nativeGeneratorSuccessMax.compare_exchange_weak(maximum,success,std::memory_order_relaxed)) {}
        nativeInstanceHead.store(instance,std::memory_order_relaxed);
        if (instance) nativeInstanceSeen.store(1,std::memory_order_relaxed);
        if (instance && ObjectRange(instance,0x108) && !nativeInstanceCaptured.load(std::memory_order_relaxed)) {
            const u32 transform=ReadMappedWord(generator+0x14);
            nativeGenerator14.store(transform,std::memory_order_relaxed);
            nativeGenerator2C.store(ReadMappedWord(generator+0x2C),std::memory_order_relaxed);
            nativeGenerator30.store(ReadMappedWord(generator+0x30),std::memory_order_relaxed);
            nativeGenerator34.store(ReadMappedWord(generator+0x34),std::memory_order_relaxed);
            nativeGenerator38.store(ReadMappedWord(generator+0x38),std::memory_order_relaxed);
            nativeGenerator3C.store(ReadMappedWord(generator+0x3C),std::memory_order_relaxed);
            nativeGeneratorF0.store(ReadMappedWord(generator+0xF0),std::memory_order_relaxed);
            nativeGeneratorF4.store(ReadMappedWord(generator+0xF4),std::memory_order_relaxed);
            nativeGenerator138.store(ReadMappedWord(generator+0x138),std::memory_order_relaxed);
            nativeGenerator13C.store(ReadMappedWord(generator+0x13C),std::memory_order_relaxed);
            nativeGenerator140.store(ReadMappedWord(generator+0x140),std::memory_order_relaxed);
            nativeGenerator144.store(ReadMappedWord(generator+0x144),std::memory_order_relaxed);
            nativeInstancePtr.store(instance,std::memory_order_relaxed);
            nativeInstanceOrdinal.store(ReadMappedWord(instance+0x08)&0xFFFF,std::memory_order_relaxed);
            nativeInstanceFlags.store(ReadMappedWord(instance+0x0C),std::memory_order_relaxed);
            nativeInstanceUpdate.store(ReadMappedWord(instance+0x14),std::memory_order_relaxed);
            nativeInstance20X.store(ReadMappedWord(instance+0x20),std::memory_order_relaxed);
            nativeInstance20Y.store(ReadMappedWord(instance+0x24),std::memory_order_relaxed);
            nativeInstance20Z.store(ReadMappedWord(instance+0x28),std::memory_order_relaxed);
            nativeInstance30X.store(ReadMappedWord(instance+0x30),std::memory_order_relaxed);
            nativeInstance30Y.store(ReadMappedWord(instance+0x34),std::memory_order_relaxed);
            nativeInstance30Z.store(ReadMappedWord(instance+0x38),std::memory_order_relaxed);
            nativeInstance40.store(ReadMappedWord(instance+0x40),std::memory_order_relaxed);
            nativeInstance44.store(ReadMappedWord(instance+0x44),std::memory_order_relaxed);
            nativeInstance48.store(ReadMappedWord(instance+0x48),std::memory_order_relaxed);
            nativeInstanceD0X.store(ReadMappedWord(instance+0xD0),std::memory_order_relaxed);
            nativeInstanceD0Y.store(ReadMappedWord(instance+0xD4),std::memory_order_relaxed);
            nativeInstanceD0Z.store(ReadMappedWord(instance+0xD8),std::memory_order_relaxed);
            nativeInstanceE0X.store(ReadMappedWord(instance+0xE0),std::memory_order_relaxed);
            nativeInstanceE0Y.store(ReadMappedWord(instance+0xE4),std::memory_order_relaxed);
            nativeInstanceE0Z.store(ReadMappedWord(instance+0xE8),std::memory_order_relaxed);
            nativeInstanceF0.store(ReadMappedWord(instance+0xF0),std::memory_order_relaxed);
            nativeInstanceF4.store(ReadMappedWord(instance+0xF4),std::memory_order_relaxed);
            nativeInstance104.store(ReadMappedWord(instance+0x104),std::memory_order_relaxed);
            nativeOwner180.store(ReadMappedWord(owner+0x180),std::memory_order_relaxed);
            nativeOwner184.store(ReadMappedWord(owner+0x184),std::memory_order_relaxed);
            nativeOwner188.store(ReadMappedWord(owner+0x188),std::memory_order_relaxed);
            nativeOwner18C.store(ReadMappedWord(owner+0x18C),std::memory_order_relaxed);
            nativeOwner190.store(ReadMappedWord(owner+0x190),std::memory_order_relaxed);
            nativeOwner194.store(ReadMappedWord(owner+0x194),std::memory_order_relaxed);
            nativeOwner198.store(ReadMappedWord(owner+0x198),std::memory_order_relaxed);
            nativeOwner19C.store(ReadMappedWord(owner+0x19C),std::memory_order_relaxed);
            if (ObjectRange(transform,0x114)) {
                nativeTransform00.store(ReadMappedWord(transform+0x00),std::memory_order_relaxed);
                nativeTransform04.store(ReadMappedWord(transform+0x04),std::memory_order_relaxed);
                nativeTransform08.store(ReadMappedWord(transform+0x08),std::memory_order_relaxed);
                nativeTransform0C.store(ReadMappedWord(transform+0x0C),std::memory_order_relaxed);
                nativeTransform10.store(ReadMappedWord(transform+0x10),std::memory_order_relaxed);
                nativeTransform14.store(ReadMappedWord(transform+0x14),std::memory_order_relaxed);
                nativeTransform18.store(ReadMappedWord(transform+0x18),std::memory_order_relaxed);
                nativeTransform1C.store(ReadMappedWord(transform+0x1C),std::memory_order_relaxed);
                nativeTransform20.store(ReadMappedWord(transform+0x20),std::memory_order_relaxed);
                nativeTransform24.store(ReadMappedWord(transform+0x24),std::memory_order_relaxed);
                nativeTransform28.store(ReadMappedWord(transform+0x28),std::memory_order_relaxed);
                nativeTransform2C.store(ReadMappedWord(transform+0x2C),std::memory_order_relaxed);
                nativeTransform30.store(ReadMappedWord(transform+0x30),std::memory_order_relaxed);
                nativeTransform34.store(ReadMappedWord(transform+0x34),std::memory_order_relaxed);
                nativeTransform38.store(ReadMappedWord(transform+0x38),std::memory_order_relaxed);
                nativeTransform3C.store(ReadMappedWord(transform+0x3C),std::memory_order_relaxed);
                nativeTransform80.store(ReadMappedWord(transform+0x80),std::memory_order_relaxed);
                nativeTransform84.store(ReadMappedWord(transform+0x84),std::memory_order_relaxed);
                nativeTransform88.store(ReadMappedWord(transform+0x88),std::memory_order_relaxed);
                nativeTransform8C.store(ReadMappedWord(transform+0x8C),std::memory_order_relaxed);
                nativeTransformE0.store(ReadMappedWord(transform+0xE0),std::memory_order_relaxed);
                nativeTransformE4.store(ReadMappedWord(transform+0xE4),std::memory_order_relaxed);
                nativeTransformE8.store(ReadMappedWord(transform+0xE8),std::memory_order_relaxed);
                nativeTransformFC.store(ReadMappedWord(transform+0xFC),std::memory_order_relaxed);
                nativeTransform10C.store(ReadMappedWord(transform+0x10C),std::memory_order_relaxed);
                nativeTransform110.store(ReadMappedWord(transform+0x110),std::memory_order_relaxed);
                nativeTransformCaptured.store(1,std::memory_order_relaxed);
            }
            const u32 shield=nativeShield.load(std::memory_order_relaxed);
            const u32 shieldVptr=nativeShieldVptr.load(std::memory_order_relaxed);
            if (ObjectRange(shield,0xF0) && shieldVptr && ReadMappedWord(shield)==shieldVptr) {
                nativeShieldB0_00.store(ReadMappedWord(shield+0xB0),std::memory_order_relaxed);
                nativeShieldB0_04.store(ReadMappedWord(shield+0xB4),std::memory_order_relaxed);
                nativeShieldB0_08.store(ReadMappedWord(shield+0xB8),std::memory_order_relaxed);
                nativeShieldB0_0C.store(ReadMappedWord(shield+0xBC),std::memory_order_relaxed);
                nativeShieldB0_10.store(ReadMappedWord(shield+0xC0),std::memory_order_relaxed);
                nativeShieldB0_14.store(ReadMappedWord(shield+0xC4),std::memory_order_relaxed);
                nativeShieldB0_18.store(ReadMappedWord(shield+0xC8),std::memory_order_relaxed);
                nativeShieldB0_1C.store(ReadMappedWord(shield+0xCC),std::memory_order_relaxed);
                nativeShieldB0_20.store(ReadMappedWord(shield+0xD0),std::memory_order_relaxed);
                nativeShieldB0_24.store(ReadMappedWord(shield+0xD4),std::memory_order_relaxed);
                nativeShieldB0_28.store(ReadMappedWord(shield+0xD8),std::memory_order_relaxed);
                nativeShieldB0_2C.store(ReadMappedWord(shield+0xDC),std::memory_order_relaxed);
                nativeShieldB0_30.store(ReadMappedWord(shield+0xE0),std::memory_order_relaxed);
                nativeShieldB0_34.store(ReadMappedWord(shield+0xE4),std::memory_order_relaxed);
                nativeShieldB0_38.store(ReadMappedWord(shield+0xE8),std::memory_order_relaxed);
                nativeShieldB0_3C.store(ReadMappedWord(shield+0xEC),std::memory_order_relaxed);
                nativeShieldTransformCaptured.store(1,std::memory_order_relaxed);
            }
            nativeInstanceCaptured.store(1,std::memory_order_release);
        }
    }

    const u32 resource=ReadMappedWord(owner+0xF4);
    if (ObjectRange(resource,0x78)) {
        const u32 payload=ReadMappedWord(resource+0x68);
        const u32 rows=ReadMappedWord(resource+0x74)&0xFFFF;
        nativeResourceRows.store(rows,std::memory_order_relaxed);
        if (rows && ObjectRange(payload,0x10)) {
            nativeResourceRow0_0.store(ReadMappedWord(payload),std::memory_order_relaxed);
            nativeResourceRow0_1.store(ReadMappedWord(payload+4),std::memory_order_relaxed);
            nativeResourceRow0_2.store(ReadMappedWord(payload+8),std::memory_order_relaxed);
            nativeResourceRow0_3.store(ReadMappedWord(payload+0x0C),std::memory_order_relaxed);
        }
    }
}

GpNative::OwnerReadiness ReadOwnerReadiness(u32 owner, u32 resource, u32 expectedParent, u32 expectedLogicalIndex) {
    GpNative::OwnerReadiness s;
    if (!ObjectRange(owner,0x278)) return s;
    s.vptr=ReadMappedWord(owner);
    s.parent=ReadMappedWord(owner+0x30);
    s.logicalIndex=ReadMappedWord(owner+0x34);
    s.resource=ReadMappedWord(owner+0xF4);
    s.expectedResource=resource;
    s.expectedParent=expectedParent;
    s.expectedLogicalIndex=expectedLogicalIndex;
    s.owner118=ReadMappedWord(owner+0x118);
    s.ownerF0=ReadMappedWord(owner+0xF0);
    s.recordCount=ReadMappedWord(owner+0x1E4)&0xFFFF;
    s.recordArray=ReadMappedWord(owner+0x1F4);
    const u32 generator=ReadMappedWord(owner+0x1F0);

    s.generatorChain=ObjectRange(generator,4);
    if (s.recordCount==GpNative::ExpectedTransformRecords &&
        ObjectRange(s.recordArray,GpNative::ExpectedTransformRecords*GpNative::TransformRecordStride)) {
        s.recordPositionFinite=true;
        for (u32 i=0;i<GpNative::ExpectedTransformRecords;++i) {
            const u32 record=s.recordArray+i*GpNative::TransformRecordStride;
            s.recordPositionFinite=s.recordPositionFinite &&
                GpNative::FiniteWord(ReadMappedWord(record+0xC0)) &&
                GpNative::FiniteWord(ReadMappedWord(record+0xC4)) &&
                GpNative::FiniteWord(ReadMappedWord(record+0xC8));
        }
    }
    return s;
}

u32 CaptureDependencySnapshot(u32 resource) {
    if (!ObjectRange(resource,0x78)) return 0x10;
    const u32 descriptorBase=ReadMappedWord(resource+0x68);
    const u32 recordBase=ReadMappedWord(resource+0x70);
    const u32 counts=ReadMappedWord(resource+0x74);
    dependencyDescriptorBase=descriptorBase;
    dependencyRecordBase=recordBase;
    dependencyCounts=counts;
    u32 result=0;
    if (!GpRowDependency::CountsMatch(counts)) result|=2;
    if (!ObjectRange(descriptorBase,GpRowDependency::ExpectedRows*GpRowDependency::DescriptorStride)) result|=4;
    if (!ObjectRange(recordBase,GpRowDependency::ExpectedRows*GpRowDependency::RecordStride)) result|=8;
    if (result) return result;
    dependencyFirstNonreadyRow=GpRowDependency::NoRow;
    dependencyFirstNonreadyStatus=0;
    for (u32 i=0;i<GpRowDependency::DescriptorWords;++i)
        dependencyDescriptors[i]=ReadMappedWord(descriptorBase+i*4);
    for (u32 i=0;i<GpRowDependency::RecordWords;++i)
        dependencyRecords[i]=ReadMappedWord(recordBase+i*4);
    for (u32 row=0;row<GpRowDependency::ExpectedRows;++row) {
        const u32 status=GpRowDependency::Status(
            dependencyRecords[row*(GpRowDependency::RecordStride/4)]);
        if (status && dependencyFirstNonreadyRow==GpRowDependency::NoRow) {
            dependencyFirstNonreadyRow=row;
            dependencyFirstNonreadyStatus=status;
        }
    }
    return 1;
}

void CapturePostSetupSnapshot(u32 owner, u32 resource) {
    if (!ObjectRange(owner,0x278) || !ObjectRange(resource,0x78)) return;
    postSetupOwnerVptr.store(ReadMappedWord(owner),std::memory_order_relaxed);
    postSetupOwnerState.store(ReadMappedWord(owner+4),std::memory_order_relaxed);
    postSetupOwnerParent.store(ReadMappedWord(owner+0x30),std::memory_order_relaxed);
    postSetupOwnerLogicalIndex.store(ReadMappedWord(owner+0x34),std::memory_order_relaxed);
    postSetupOwnerResource.store(ReadMappedWord(owner+0xF4),std::memory_order_relaxed);
    postSetupOwnerF0.store(ReadMappedWord(owner+0xF0),std::memory_order_relaxed);
    postSetupOwner118.store(ReadMappedWord(owner+0x118),std::memory_order_relaxed);
    postSetupRecordCount.store(ReadMappedWord(owner+0x1E4)&0xFFFF,std::memory_order_relaxed);
    postSetupRecordArray.store(ReadMappedWord(owner+0x1F4),std::memory_order_relaxed);
    postSetupGenerator.store(ReadMappedWord(owner+0x1F0),std::memory_order_relaxed);
    postSetupOwner228.store(ReadMappedWord(owner+0x228),std::memory_order_relaxed);
    postSetupResourcePayload.store(ReadMappedWord(resource+0x68),std::memory_order_relaxed);
    postSetupResourceRows.store(ReadMappedWord(resource+0x74)&0xFFFF,std::memory_order_relaxed);
    if (ObjectRange(0x010FD000,0x60)) {
        postSetupFrameworkMagic.store(ReadMappedWord(0x010FD000),std::memory_order_relaxed);
        postSetupFrameworkStatus.store(ReadMappedWord(0x010FD04C),std::memory_order_relaxed);
        postSetupFrameworkSavedOwner.store(ReadMappedWord(0x010FD05C),std::memory_order_relaxed);
    }
    if (ObjectRange(0x02301C00,4))
        postSetupResidentMagic.store(ReadMappedWord(0x02301C00),std::memory_order_relaxed);
    dependencySnapshotResult.store(CaptureDependencySnapshot(resource),std::memory_order_relaxed);
    postSetupCaptured.store(1,std::memory_order_release);
}

constexpr u32 PrivateEflLoaderEntry=0x0023A85C;

bool ReadPrivateEflEarlyIdentity() {
    return ReadExpected(PrivateEflLoaderEntry,0xE92D5FF0) &&
        ReadExpected(PrivateEflLoaderEntry+4,0xE1A04000) &&
        ReadExpected(PrivateEflLoaderEntry+8,0xE1A06001) &&
        ReadExpected(PrivateEflLoaderEntry+0x0C,0xE3A08000) &&
        ReadExpected(PrivateEflLoaderEntry+0x10,0xE5910000);
}

struct PrivatePreloadRequest { u32 descriptor; const char *name; };
static const PrivatePreloadRequest PrivatePreloadRequests[ProbeDiag::PrivatePreloadCount]={
    {0x010C6600,"effect\\base\\cm120_006_BM_NOMIP"},
    {0x010C6600,"effect\\base\\qe\\qegpc\\qegpc_BM_NOMIP"},
    {0x010C6600,"effect\\base\\qe\\qegpc\\qegpc_001_BM_NOMIP"},
    {0x010C6600,"effect\\base\\qe\\qegp1\\qegp1_BM_NOMIP"},
    {0x010C6540,"effect\\base\\cm125_001"},
    {0x010C6540,"effect\\base\\qe\\qegpc\\qegpc_000"},
    {0x010C6540,"effect\\base\\qe\\qegp1\\qegp1_000"},
    {0x010C6560,"effect\\base\\cm125_001"},
    {0x010C6560,"effect\\base\\qe\\qegpc\\qegpc_000"},
    {0x010C6560,"effect\\base\\qe\\qegp1\\qegp1_000"},
};

__attribute__((noinline)) void PreloadPrivateDependenciesByName(u32 manager, u32 slot) {
    u32 expected=0;
    if (!namePreloadAttempts.compare_exchange_strong(expected,1,std::memory_order_acq_rel)) return;
    namePreloadSlot.store(slot,std::memory_order_relaxed);
    if (slot!=GpNative::ResourceAcquireByName ||
        !ReadExpected(slot,0xE92D5FFF) || !ReadExpected(slot+4,0xE24DDE56) ||
        !ReadExpected(slot+8,0xE1A04000) || !ReadExpected(slot+0x0C,0xE1A06003)) return;
    const auto acquire=GpNative::FunctionAt<GpNative::AcquireByNameFn>(slot);
    u32 mask=0;
    for (u32 i=0;i<ProbeDiag::PrivatePreloadCount;++i) {
        void *result=acquire(GpNative::PointerAt(manager),
            GpNative::PointerAt(PrivatePreloadRequests[i].descriptor),
            PrivatePreloadRequests[i].name,1);
        const u32 address=GpNative::AddressOf(result);
        namePreloadResults[i].store(address,std::memory_order_relaxed);
        if (address) mask|=1u<<i;
    }
    namePreloadSuccessMask.store(mask,std::memory_order_release);
}

u32 PrivateEflEarlyPreloadHook(void *self, u32 stream, u32 arg2, u32 arg3) {
    HookContext &context=HookContext::GetCurrent();
    CountGpTraffic(earlyCallbacks);
    const u32 object=u32(self);
    const bool target=ObjectRange(object+0x58,8) &&
        ReadMappedWord(object+0x58)==GpNative::PrivateNameHash &&
        ReadMappedWord(object+0x5C)==GpNative::EflTypeHash;
    const bool nested=target && earlyBusy.test_and_set(std::memory_order_acquire);
    if (target) {
        CountGpTraffic(earlyTargetCallbacks);
        if (nested) {
            earlyReentries.fetch_add(1,std::memory_order_relaxed);
        } else {
            earlyObject.store(object,std::memory_order_relaxed);
            earlyStream.store(stream,std::memory_order_relaxed);
            u32 threadId=0;
            if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE))
                earlyThreadFailures.fetch_add(1,std::memory_order_relaxed);
            else
                earlyThreadId.store(threadId,std::memory_order_relaxed);
            earlyOrder.store(1,std::memory_order_release);
            const u32 manager=ReadMappedWord(GpNative::ResourceManagerGlobal);
            earlyManager.store(manager,std::memory_order_relaxed);
            if (ObjectRange(manager,4)) {
                const u32 vptr=ReadMappedWord(manager);
                if (StaticImageRange(vptr,0x3C)) {
                    const u32 slot=ReadMappedWord(vptr+0x38);
                    PreloadPrivateDependenciesByName(manager,slot);
                }
            }
            earlyOrder.store(2,std::memory_order_release);
        }
    }
    const u32 result=context.OriginalFunction<u32>(self,stream,arg2,arg3);
    if (target && !nested) {
        earlyOriginalResult.store(result,std::memory_order_relaxed);
        earlyOrder.store(3,std::memory_order_release);
        earlyBusy.clear(std::memory_order_release);
    }
    return result;
}

__attribute__((noinline)) bool NativeParentPrepare(u32 player,u32 owner,u32 generation) {
    nativeParent=GpNativeParentV827::Reference();
    if(!generation || !ObjectRange(player,0xF0) || ReadMappedWord(player)!=0x00E4F8F8 ||
       (ReadMappedWord(player+0x38)&0xFFFF)>=6 || !ObjectRange(owner,0x160) ||
       ReadMappedWord(owner)!=0x00E4CB28 || (ReadMappedWord(owner+0x114)>>28)!=0 ||
       ReadMappedWord(0x00CE3594)!=0xE52DE004 || ReadMappedWord(0x00CE3658)!=0xE5911038 ||
       ReadMappedWord(0x006BDEE0)!=0xE92D47F0 || ReadMappedWord(0x006BDEF4)!=0xE5900038 ||
       ReadMappedWord(0x006BE260)!=0xED940A00 || ReadMappedWord(0x00249B90)!=0xE1510E20 ||
       ReadMappedWord(0x0024A1F8)!=0xE1510E20 || ReadMappedWord(0x00AE9028)!=0xE3C0040F)return false;
    float norm=0;
    for(u32 i=0;i<4;++i){const float f=GpSustainedBasisV820::Float(ReadMappedWord(player+0x50+i*4));
        if(!GpSustainedBasisV820::Finite(f))return false;
        norm+=f*f;}
    if(GpSustainedBasisV820::Abs(norm-1.f)>0.001f)return false;
    u32 actor[16];float angles[4]{},euler[4]{},position[3];
    DynamicBasisCopy(player+0xB0,actor);
    reinterpret_cast<void(*)(float*,const void*)>(0x00CE3594)(angles,reinterpret_cast<void*>(player));
    if(!GpNativeParentV827::Inputs(actor,angles,euler,position))return false;
    // User-requested upright-birth experiment; native universal leveling is unproved.
    euler[0]=0.f;euler[2]=0.f;
    *reinterpret_cast<volatile u32*>(owner+0x38)=(ReadMappedWord(owner+0x38)&0xFFFF0000u)|4u;
    if((ReadMappedWord(owner+0x38)&0xFFFF)!=4)return false;
    reinterpret_cast<void(*)(void*,const float*)>(0x006BDEE0)(reinterpret_cast<void*>(owner),euler);
    u32 q[4];for(u32 i=0;i<4;++i)q[i]=ReadMappedWord(owner+0x50+i*4);
    if(!GpNativeParentV827::Make(nativeParent,generation,owner,player,q,position))return false;
    // Mode3 consumes world40; a valid parent skips SetupOwner's offset-to40 copy.
    for(u32 i=0;i<4;++i)*reinterpret_cast<volatile u32*>(owner+0x40+i*4)=i<3?nativeParent.matrix[12+i]:0;
    *reinterpret_cast<volatile u32*>(owner+0x114)=(ReadMappedWord(owner+0x114)&0x0FFFFFFFu)|0x30000000u;
    for(u32 i=0;i<3;++i)if(ReadMappedWord(owner+0x40+i*4)!=nativeParent.matrix[12+i]){nativeParent.valid=false;return false;}
    if((ReadMappedWord(owner+0x114)>>28)!=3){nativeParent.valid=false;return false;}
    // V830 keeps this preparation and native setup; the first update admits the fixed root.
    return true;
}


// V834 GP audio test uses the game's retained request table and native kind-1 enqueue.
namespace GpAudioV834 {
constexpr u32 RequestId = 0x101;
constexpr u32 PlayerGlobal = 0x0106C3F4;
constexpr u32 SoundManagerGlobal = 0x01037C40;
constexpr u32 EnqueueEntry = 0x00BBF798;
constexpr char Common[] = "sound\\se\\pl\\wp\\gaxe\\com\\snd_wp_gaxe_com";
constexpr char Sample[] = "sound\\se\\pl\\wp\\gaxe\\com\\wave\\gaxe_fx";

struct Read {
    bool operator()(u32 address, u32 &value) const { return Process::Read32(address, value); }
};

template<class R> bool Word(const R &r, u32 address, u32 expected) {
    u32 value = 0;
    return r(address, value) && value == expected;
}
template<class R, unsigned N>
bool PathMatches(const R &r, u32 object, const char (&name)[N]) {
    for (unsigned i = 0; i < N; i += 4) {
        u32 value = 0;
        if (!r(object + 8 + i, value)) return false;
        for (unsigned j = 0; j < 4 && i + j < N; ++j)
            if (((value >> (8*j)) & 0xff) != static_cast<unsigned char>(name[i+j])) return false;
    }
    return true;
}

enum class Outcome : u32 { Idle, WrongOpening, Manager, Request, Bank, Sample, Called };
struct Target { u32 manager, request; };

template<class R>
bool LiveOpening(const R &r, u32 animation, u32 tag, bool valorStep) {
    u32 flags = 0;
    return r(animation + 0xF0, flags) &&
        (valorStep ? GpCircularEffectPolicy::IsPublishedOpening(tag, flags)
                   : GpCircularEffectPolicy::FamilyFor(tag) && flags == GpCircularEffectPolicy::OpeningFlags);
}

template<class R>
Outcome Resolve(const R &r, u32 player, u32 animation, u32 tag, Target &target, bool valorStep) {
    target = {};
    if (!ObjectRange(player, 0xA2A0) ||
        !ObjectRange(animation, 0xF4) || !Word(r, PlayerGlobal, player) ||
        !Word(r, player, 0x00E4F8F8) || !Word(r, player+0x11A8, tag) ||
        !Word(r, player+0xA29C, animation) || !LiveOpening(r, animation, tag, valorStep))
        return Outcome::WrongOpening;

    u32 m = 0, q = 0, table = 0, raw = 0, index = 0, mapCount = 0, rows = 0;
    u32 bank = 0, key = 0, samples = 0, sample = 0, filters = 0, velocities = 0, entryFlags = 0;
    if (!r(SoundManagerGlobal, m) || !ObjectRange(m, 0x9400) ||
        !Word(r, EnqueueEntry, 0xE92D4030) || !Word(r, EnqueueEntry+0x44, 0xEBFFBBB1))
        return Outcome::Manager;

    if (!r(player+0xE08, q) || !ObjectRange(q, 0x90) ||
        !Word(r,q,0x00E4170C) || !Word(r,q+0x5C,0x2618DE3F) ||
        !PathMatches(r,q,Common) || !r(q+0x64,raw) || !ObjectRange(raw,16) ||
        !Word(r,raw,0x51455253) || !Word(r,raw+4,8) ||
        !r(raw+8,rows) || (rows!=32 && rows!=39 && rows!=73 && rows!=76 && rows!=78) || !Word(r,q+0x68,rows) ||
        !r(q+0x6C,table) || table!=raw+16 || !ObjectRange(table,rows*0x5C) ||
        !r(q+0x84,index) || !ObjectRange(index,2*(RequestId+1+rows-32)) ||
        !r(q+0x88,mapCount) || (mapCount & 0xffff)!=RequestId+1+rows-32 ||
        !r(index+2*(RequestId-1),filters) || (filters >> 16)!=31)
        return Outcome::Request;
    const bool arts = rows >= 39;
    const bool landingBank = rows == 78;
    const bool sawBank = rows == 76 || landingBank;
    const bool events = rows == 73 || sawBank;
    const u32 banks = landingBank ? 5 : sawBank ? 4 : events ? 3 : arts ? 2 : 1;
    const u32 waves = landingBank ? 52 : sawBank ? 50 : events ? 47 : arts ? 18 : 14;
    const u32 row = table + 31*0x5C;
    if (arts && (!Word(r,row+0x5C,0x7F020102) || !Word(r,row+0xB8,0x7F020103) ||
                 !Word(r,row+0x114,0x7F050104) || !Word(r,row+0x170,0x7F050105) ||
                 !Word(r,row+0x1CC,0x7F0A0106) || !Word(r,row+0x228,0x7F0A0107) ||
                 !Word(r,row+0x284,0x7F1B0108)))
        return Outcome::Request;
    if (events) {
        constexpr unsigned char selectors[] = {0,1,2,3,0,1,2,3,4,5,6,7,5,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28};
        for (unsigned i=0; i<sizeof(selectors); ++i) {
            const u32 eventRow = table + (39+i)*0x5C;
            if (!Word(r,eventRow,0x7F000109u + i + (u32(selectors[i]) << 16)))
                return Outcome::Request;
        }
    }
    if (sawBank) {
        for (unsigned i=0; i<3; ++i) {
            const u32 eventRow = table + (73+i)*0x5C;
            if (!Word(r,eventRow,0x7F00012Bu + i*0x10001u) ||
                !Word(r,eventRow+0x1C,0x0003FFFFu))
                return Outcome::Request;
        }
    }
    if (landingBank) {
        for (unsigned i=0; i<2; ++i) {
            const u32 eventRow = table + (76+i)*0x5C;
            if (!Word(r,eventRow,0x7F00012Eu + i*0x10001u) ||
                !Word(r,eventRow+0x1C,0x0004FFFFu))
                return Outcome::Request;
        }
    }
    if (!Word(r,row,0x7F480000 | RequestId) || !Word(r,row+8,1) ||
        !Word(r,row+0x1C,0x0000FFFF) || !Word(r,row+0x24,0xC0C00000) ||
        !Word(r,row+0x28,0xC0C00000) || !Word(r,row+0x2C,800))
        return Outcome::Request;
    if (!r(row+0x58,bank) ||
        !ObjectRange(bank,0x88) || !Word(r,bank,0x00E3E9C8) ||
        !Word(r,bank+0x5C,0x14B5C8E6) || !PathMatches(r,bank,Common) ||
        !Word(r,bank+0x64,banks) || !r(bank+0x68,key) || !ObjectRange(key,banks*12) ||
        !Word(r,key,0x801C0000) || !Word(r,key+8,0) ||
        !Word(r,bank+0x6C,waves) || !r(bank+0x70,samples) ||
        !ObjectRange(samples,waves*84) || !Word(r,key+4,samples) ||
        (arts && (!Word(r,key+12,0x80080001) || !Word(r,key+16,samples+14*84) || !Word(r,key+20,0))) ||
        (events && (!Word(r,key+24,0x803A0002) || !Word(r,key+28,samples+18*84) || !Word(r,key+32,0))) ||
        (sawBank && (!Word(r,key+36,0x80060003) || !Word(r,key+40,samples+47*84) || !Word(r,key+44,0))) ||
        (landingBank && (!Word(r,key+48,0x80040004) || !Word(r,key+52,samples+50*84) || !Word(r,key+56,0))))
        return Outcome::Bank;
    const u32 entry = samples + 8*84;
    if (!r(entry,sample) || !ObjectRange(sample,0x60) ||
        !Word(r,entry+4,0x67195A2E) || !r(entry+8,entryFlags) ||
        (entryFlags & 0x00010000) != 0 || !r(entry+0x14,filters) ||
        ((filters>>8)&0xffff)!=0x4848 ||
        !r(entry+0x20,velocities) || (velocities & 0xffff)!=0x7F00 ||
        !Word(r,sample,0x00E42D0C) || !Word(r,sample+0x5C,0x67195A2E) ||
        !PathMatches(r,sample,Sample))
        return Outcome::Sample;

    if (!Word(r,PlayerGlobal,player) || !Word(r,player+0xE08,q) ||
        !Word(r,SoundManagerGlobal,m) || !LiveOpening(r, animation, tag, valorStep))
        return Outcome::WrongOpening;
    target = {m,q};
    return Outcome::Called;
}

std::atomic<u32> attempted{0}, called{0}, outcome{0}, lastGeneration{0};

__attribute__((noinline)) void Submit(const GpRing::Sample &s, u32 generation, bool valorStep) {
    if (generation==lastGeneration.load(std::memory_order_relaxed)) return;
    Target target{};
    const Outcome result=Resolve(Read{},s.player,s.animation,s.packedTag,target,valorStep);
    if (result==Outcome::Called) {
        // The observed native command carried the actor in +8. The kind-1 caller supplies zero stack words.
        using Enqueue=void(*)(u32,u32,u32,u32,u32,u32);
        reinterpret_cast<Enqueue>(EnqueueEntry)(target.manager,target.request,RequestId,s.player,0,0);
        called.fetch_add(1,std::memory_order_relaxed);
    }
    outcome.store(static_cast<u32>(result),std::memory_order_relaxed);
    lastGeneration.store(generation,std::memory_order_relaxed);
    attempted.fetch_add(1,std::memory_order_release);
}


}

__attribute__((noinline)) void RunNativeTransaction(const GpRing::Sample &sample, u32 manager, bool valorStep) {
    const u32 settings = ChargeBladeGp::Settings();
    if (!(valorStep ? GpCircularEffectPolicy::IsPublishedOpening(sample.packedTag, sample.flags) &&
                        (settings & GpCircularEffectPolicy::Enabled) != 0
                    : GpCircularEffectPolicy::Allows(sample.packedTag, settings)) ||
        nativeAttempted.exchange(true,std::memory_order_acq_rel)) return;
    // A prior successful owner can clear the gate only after native unlink.
    // Failure paths remain fail-closed because they may retain unknown state.
    const bool sustainPreviousFollowClosed=nativeFollowClosed.load(std::memory_order_relaxed);
    nativeFollowClosed.store(false,std::memory_order_relaxed);
    const u32 actionGeneration=nativeAttempts.fetch_add(1,std::memory_order_relaxed)+1;
    if(!ResetFiveEventTrace(actionGeneration,sample.packedTag,sample.flags)) {
        nativeFollowClosed.store(sustainPreviousFollowClosed,std::memory_order_relaxed);
        nativeAttempted.store(false,std::memory_order_release); return;
    }
    nativeStage.store(GpNative::RuntimePreflight,std::memory_order_relaxed);

    const auto preflight=ReadGpNativePreflightDirect(sample.player,manager);
    GpDispatch::Snapshot dispatch;
    dispatch.codeIdentity=nativeDispatchReady.load(std::memory_order_acquire);
    dispatch.opening=true;
    dispatch.receiver=manager;
    dispatch.currentManager=preflight.manager;
    dispatch.managerVptr=preflight.managerVptr;
    dispatch.groupCount=preflight.groupCount;
    const u32 dispatchReject=GpDispatch::Validate(dispatch);
    const u32 preflightReject=GpNative::Validate(preflight);
    if (dispatchReject) {
        RejectNative(GpNative::RuntimeDispatchRejected,dispatchReject,GpNative::RuntimePreflight,GpNative::Disposition::Stop);
        return;
    }
    if (preflightReject) {
        RejectNative(GpNative::RuntimePreflightRejected,preflightReject,GpNative::RuntimePreflight,GpNative::Disposition::Stop);
        // Capacity was checked before acquisition. Let the next distinct GP opening try again.
        if (preflightReject == GpNative::StageCapacity)
            nativeAttempted.store(false,std::memory_order_release);
        return;
    }
    nativeShield.store(preflight.shield,std::memory_order_relaxed);
    nativeShieldVptr.store(preflight.shieldVptr,std::memory_order_relaxed);

    const u32 resourceManager=ReadMappedWord(GpNative::ResourceManagerGlobal);
    const bool resourceManagerValid=ObjectRange(resourceManager,4);
    const u32 resourceManagerVptr=resourceManagerValid ? ReadMappedWord(resourceManager) : 0;
    const bool resourceVtableValid=StaticImageRange(resourceManagerVptr,0x3C);
    const u32 resourceAcquireByName=resourceVtableValid ? ReadMappedWord(resourceManagerVptr+0x38) : 0;
    GpNative::ResourceManagerRoute route;
    route.manager=resourceManager;
    route.vptr=resourceManagerVptr;
    route.acquireSlot=resourceAcquireByName;
    route.expectedAcquireSlot=GpNative::ResourceAcquireByName;
    route.managerValid=resourceManagerValid;
    route.vtableValid=resourceVtableValid;
    if (!GpNative::CanAcquireByName(route)) {
        RejectNative(GpNative::RuntimeResourceManagerRejected,
            GpNative::ResourceManagerRejectDetail(route),
            GpNative::RuntimePreflight,GpNative::Disposition::Stop);
        return;
    }
    void *resource=GpNative::AcquirePrivateEfl(
        GpNative::FunctionAt<GpNative::AcquireByNameFn>(resourceAcquireByName),
        GpNative::PointerAt(resourceManager));
    const u32 resourceAddress=GpNative::AddressOf(resource);
    nativeResource.store(resourceAddress,std::memory_order_relaxed);
    if (!ObjectRange(resourceAddress,0x78) || ReadMappedWord(resourceAddress)!=0x00E3D5D4 ||
        ReadMappedWord(resourceAddress+0x58)!=GpNative::PrivateNameHash ||
        ReadMappedWord(resourceAddress+0x5C)!=GpNative::EflTypeHash ||
        (ReadMappedWord(resourceAddress+0x74)&0xFFFF)!=GpNative::ExpectedPrivateRows) {
        RejectNative(GpNative::RuntimeAcquireFailed,resourceAddress,GpNative::RuntimePreflight,GpNative::Disposition::Stop);
        return;
    }
    nativeStage.store(GpNative::RuntimeResource,std::memory_order_relaxed);

    void *owner=GpNative::AllocateOwner(GpNative::FunctionAt<GpNative::AllocateFn>(GpNative::AllocateAddress));
    const u32 ownerAddress=GpNative::AddressOf(owner);
    nativeOwner.store(ownerAddress,std::memory_order_relaxed);
    if (!ownerAddress) {
        GpNative::ReleaseResource(GpNative::FunctionAt<GpNative::ReleaseFn>(GpNative::ReleaseAddress),resource);
        RejectNative(GpNative::RuntimeAllocateFailed,0,GpNative::RuntimeResource,GpNative::Disposition::ReleaseTemporaryResource);
        return;
    }
    if (!ObjectRange(ownerAddress,0x2A8)) {
        RejectNative(GpNative::RuntimeAllocateFailed,ownerAddress,GpNative::RuntimeResource,
            GpNative::Disposition::FreshCleanupCandidateUnqualified);
        return;
    }
    nativeStage.store(GpNative::RuntimeOwner,std::memory_order_relaxed);

    const u32 ownerFlags=ReadMappedWord(ownerAddress+4);
    GpNative::FreshOwnerReadiness freshOwner;
    freshOwner.vptr=ReadMappedWord(ownerAddress);
    freshOwner.parent=ReadMappedWord(ownerAddress+0x30);
    freshOwner.logicalIndex=ReadMappedWord(ownerAddress+0x34);
    freshOwner.resource=ReadMappedWord(ownerAddress+0xF4);
    freshOwner.generator=ReadMappedWord(ownerAddress+0x1F0);
    freshOwner.recordCount=ReadMappedWord(ownerAddress+0x1E4)&0xFFFF;
    freshOwner.recordArray=ReadMappedWord(ownerAddress+0x1F4);
    freshOwner.control=ReadMappedWord(ownerAddress+0x274);
    const u32 freshOwnerReject=GpNative::ValidateFreshOwner(freshOwner);
    if (freshOwnerReject) {
        RejectNative(GpNative::RuntimeOwnerRejected,freshOwnerReject,GpNative::RuntimeOwner,
            GpNative::Disposition::FreshCleanupCandidateUnqualified);
        return;
    }

    GpNative::FreshRegistration fresh;
    fresh.ownerVptr=ReadMappedWord(ownerAddress);
    fresh.encodedGroup=(ownerFlags>>3)&0x7F;
    fresh.next=ReadMappedWord(ownerAddress+0x0C);
    fresh.previous=ReadMappedWord(ownerAddress+0x10);
    fresh.stageLow=ReadMappedWord(ownerAddress+0x18);
    fresh.stageHigh=ReadMappedWord(ownerAddress+0x1C);
    fresh.managerAdmitted=true;
    fresh.ownerReady=!freshOwnerReject;
    if (!GpNative::CanCommit(fresh)) {
        RejectNative(GpNative::RuntimeCommitRejected,0,GpNative::RuntimeOwner,GpNative::Disposition::FreshCleanupCandidateUnqualified);
        return;
    }

    if(!NativeParentPrepare(sample.player,ownerAddress,actionGeneration)) {
        GpNative::ReleaseResource(GpNative::FunctionAt<GpNative::ReleaseFn>(GpNative::ReleaseAddress),resource);
        RejectNative(GpNative::RuntimeOwnerRejected,0x82700001u,GpNative::RuntimeOwner,GpNative::Disposition::FreshCleanupCandidateUnqualified);
        return;
    }
    const u32 groupFirstAddress=manager+0x20+GpNative::OwnerGroup*0x18;
    const u32 groupLastAddress=manager+0x24+GpNative::OwnerGroup*0x18;
    const u32 previousLast=ReadMappedWord(groupLastAddress);
    const u32 usedBefore=ReadMappedWord(manager+0x698);
    const u32 stageData=ReadMappedWord(manager+0x6A4);
    const u32 registered=GpNative::RegisterOwner(GpNative::FunctionAt<GpNative::RegisterFn>(GpNative::RegisterAddress),
        GpNative::PointerAt(manager),owner);
    nativeRegisterReturn.store(registered,std::memory_order_relaxed);
    if (registered!=1) {
        RejectNative(GpNative::RuntimeRegisterFailed,registered,GpNative::RuntimeOwner,GpNative::Disposition::RegisteredHold);
        return;
    }
    nativeStage.store(GpNative::RuntimeRegistered,std::memory_order_relaxed);

    const bool previousLastValid=!previousLast || ObjectRange(previousLast,0x10);
    const bool mainLinks=previousLastValid && ReadMappedWord(groupLastAddress)==ownerAddress && !ReadMappedWord(ownerAddress+0x0C) &&
        ReadMappedWord(ownerAddress+0x10)==previousLast &&
        (previousLast ? ReadMappedWord(previousLast+0x0C)==ownerAddress : ReadMappedWord(groupFirstAddress)==ownerAddress);
    GpNative::CommitPost post;
    post.encodedGroup=(ReadMappedWord(ownerAddress+4)>>3)&0x7F;
    post.stageUsedBefore=usedBefore;
    post.stageUsedAfter=ReadMappedWord(manager+0x698);
    post.stageSlotOwner=ReadMappedWord(stageData+usedBefore*4);
    post.owner=ownerAddress;
    post.stageLow=ReadMappedWord(ownerAddress+0x18);
    post.stageHigh=ReadMappedWord(ownerAddress+0x1C);
    nativePostStageLow.store(post.stageLow,std::memory_order_relaxed);
    nativePostStageHigh.store(post.stageHigh,std::memory_order_relaxed);
    post.mainLinksConsistent=mainLinks;
    const u32 commitReject=GpNative::ValidateCommit(post);
    if (commitReject) {
        RejectNative(GpNative::RuntimePostCommitRejected,commitReject,GpNative::RuntimeRegistered,GpNative::Disposition::RegisteredHold);
        return;
    }

    static const float offset[4]={0.f,100.f,100.f,0.f};
    GpNative::MountInput input;
    input.quaternion=reinterpret_cast<const float*>(nativeParent.quaternion);
    input.parent=GpNative::PointerAt(sample.player);
    input.logicalIndex=-1;
    input.offset=offset;
    nativeStage.store(GpNative::RuntimeSetup,std::memory_order_relaxed);
    GpNative::SetupOwner(GpNative::FunctionAt<GpNative::SetupFn>(GpNative::SetupAddress),owner,resource,input);
    CapturePostSetupSnapshot(ownerAddress,resourceAddress);
    const auto readiness=ReadOwnerReadiness(ownerAddress,resourceAddress,sample.player,0xFFFFFFFFu);
    GpSustainedBasisV820::Identity rootIdentity;rootIdentity.generation=actionGeneration;rootIdentity.owner=ownerAddress;
    const u32 ownerReject=GpNative::ValidateOwner(readiness) | (NativeParentMatches(rootIdentity)?0u:0x82700002u);
    if (ownerReject) {
        if (readiness.resource==resourceAddress)
            GpNative::ReleaseResource(GpNative::FunctionAt<GpNative::ReleaseFn>(GpNative::ReleaseAddress),resource);
        RejectNative(GpNative::RuntimeOwnerRejected,ownerReject,GpNative::RuntimeSetup,
            GpNative::Disposition::RegisteredHold);
        return;
    }
    nativeStage.store(GpNative::RuntimeReady,std::memory_order_relaxed);

    GpNative::ReleaseResource(GpNative::FunctionAt<GpNative::ReleaseFn>(GpNative::ReleaseAddress),resource);
    nativeStage.store(GpNative::RuntimeReleased,std::memory_order_relaxed);
    if (!GpNative::CanActivate(ReadMappedWord(ownerAddress+0x228))) {
        RejectNative(GpNative::RuntimeActivationRejected,ReadMappedWord(ownerAddress+0x228),
            GpNative::RuntimeReleased,GpNative::Disposition::RegisteredHold);
        return;
    }
    GpNative::ActivateOwner(GpNative::FunctionAt<GpNative::ActivateFn>(GpNative::ActivateAddress),owner);
    nativeStage.store(GpNative::RuntimeActivated,std::memory_order_relaxed);
    const u32 recordArray=ReadMappedWord(ownerAddress+0x1F4);
    bool allRecordsEnabled=ObjectRange(recordArray,
        GpNative::ExpectedTransformRecords*GpNative::TransformRecordStride);
    for (u32 i=0;i<GpNative::ExpectedTransformRecords && allRecordsEnabled;++i)
        allRecordsEnabled=(ReadMappedWord(recordArray+i*GpNative::TransformRecordStride+0x110)&0x80)!=0;
    if (!GpNative::ActivationConsistent(ReadMappedWord(ownerAddress+0xF0),allRecordsEnabled)) {
        RejectNative(GpNative::RuntimeActivationPostRejected,0,GpNative::RuntimeActivated,GpNative::Disposition::RegisteredHold);
        return;
    }
    nativeStage.store(GpNative::RuntimeManaged,std::memory_order_relaxed);
    nativeDisposition.store(u32(GpNative::Disposition::NativeManaged),std::memory_order_relaxed);
    parentHoldOwnerState=ReadMappedWord(ownerAddress+4);
    parentHoldGenerator=ReadMappedWord(ownerAddress+0x1F0);
    parentHoldTransforms=ReadMappedWord(ownerAddress+0x1F4);
    parentHoldAge=ReadMappedWord(ownerAddress+0x10C);parentHoldReady=false;
    nativePasses.store(1,std::memory_order_release);
    GpAudioV834::Submit(sample,actionGeneration,valorStep);
}



__attribute__((noinline)) bool NativeParentPoseReady(u32 manager,u32 thread) {
    using namespace GpSustainedBasisV820;
    const u32 owner=nativeOwner.load(std::memory_order_acquire);
    const u32 generation=sustainGeneration.load(std::memory_order_acquire);
    const u32 player=nativeParent.player;
    GpSustainedBasisV820::Identity id;id.owner=owner;id.generation=generation;
    if(Process::GetTitleID()!=0x000400000011D700ULL ||
       !generation || generation!=fiveEventTrace.actionGeneration ||
       !GpCircularEffectPolicy::IsPresentationOpening(fiveEventTrace.actionPackedTag,fiveEventTrace.actionFlags) ||
       !thread || thread!=hookThreadId.load(std::memory_order_acquire) ||
       manager!=hookManager.load(std::memory_order_acquire) ||
       !ObjectRange(manager,0xD20) || !ObjectRange(owner,0x2A8) ||
       ReadMappedWord(owner)!=0x00E4CB28 || !NativeOwnerLinked(manager,owner) ||
       !NativeParentMatches(id) ||
       ((ReadMappedWord(player+4)&7)!=1 && (ReadMappedWord(player+4)&7)!=2) ||
       ((ReadMappedWord(owner+4)&7)!=1 && (ReadMappedWord(owner+4)&7)!=2) ||
       (ReadMappedWord(owner+4)&0x3F8)!=(parentHoldOwnerState&0x3F8) ||
       ReadMappedWord(owner+0x1F0)!=parentHoldGenerator || ReadMappedWord(owner+0x1F4)!=parentHoldTransforms ||
       ReadMappedWord(owner+0xF4)!=nativeResource.load(std::memory_order_acquire) ||
       !ObjectRange(ReadMappedWord(owner+0xF4),0x78) ||
       ReadMappedWord(ReadMappedWord(owner+0xF4))!=0x00E3D5D4 ||
       ReadMappedWord(ReadMappedWord(owner+0xF4)+0x58)!=GpNative::PrivateNameHash ||
       ReadMappedWord(ReadMappedWord(owner+0xF4)+0x5C)!=GpNative::EflTypeHash ||
       (ReadMappedWord(ReadMappedWord(owner+0xF4)+0x74)&0xFFFF)!=GpNative::ExpectedPrivateRows ||
       ReadMappedWord(owner+0x10C)<=parentHoldAge)return false;
    float scale[3];
    for(u32 i=0;i<3;++i) {
        scale[i]=Float(ReadMappedWord(owner+0x60+i*4));
        if(!Finite(scale[i]))return false;
        if(!GpNativeParentV827::WordNear(12+i,ReadMappedWord(owner+0x40+i*4),nativeParent.matrix[12+i]))return false;
    }
    // MH4G SetupOwner composes the pose; admit it only after the first owner step.
    for(u32 i=0;i<16;++i) {
        const u32 expected=i<12?Word(Float(nativeParent.matrix[i])*scale[i/4]):nativeParent.matrix[i];
        if(!GpNativeParentV827::WordNear(i,ReadMappedWord(owner+0xB0+i*4),expected))return false;
    }
    return true;
}

__attribute__((noinline)) void NativeParentHoldAfterUpdate(u32 manager,u32 thread) {
    if(!nativePasses.load(std::memory_order_acquire) || nativeFollowClosed.load(std::memory_order_acquire))return;
    if(sustainScopeBusy.test_and_set(std::memory_order_acquire)) {
        parentHoldCounters[2].fetch_add(1,std::memory_order_relaxed);return;
    }
    if(!parentHoldClosed && !parentHoldReady) {
        if(NativeParentPoseReady(manager,thread)) {
            parentHoldReady=true;
            parentHoldCounters[0].fetch_add(1,std::memory_order_relaxed);
        } else {
            parentHoldClosed=true;
            nativeParent.valid=false;
            parentHoldCounters[1].fetch_add(1,std::memory_order_relaxed);
        }
    }
    sustainScopeBusy.clear(std::memory_order_release);
}

void ManagerUpdateHook(void *manager) {
    HookContext &context=HookContext::GetCurrent();
    const bool nested=hookBusy.test_and_set(std::memory_order_acquire);
    const u32 managerValue=u32(manager);
    u32 firstManager=0;
    if (!hookManager.compare_exchange_strong(firstManager,managerValue,std::memory_order_relaxed) &&
        firstManager!=managerValue)
        hookManagerMismatches.fetch_add(1,std::memory_order_relaxed);
    CountGpTraffic(hookCallbacks);
    u32 threadId=0;
    if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE))
        hookThreadFailures.fetch_add(1,std::memory_order_relaxed);
    else {
        u32 firstThread=0;
        if (!hookThreadId.compare_exchange_strong(firstThread,threadId,std::memory_order_relaxed) &&
            firstThread!=threadId)
            hookThreadMismatches.fetch_add(1,std::memory_order_relaxed);
    }
    if (nested) hookReentries.fetch_add(1,std::memory_order_relaxed);
    if (!nested) {
        const auto sample=ReadGpSampleFromHook();
        if (sample.readable) CountGpTraffic(hookGpValidSamples);
        else hookGpReadFailures.fetch_add(1,std::memory_order_relaxed);
        GpTriggerV829::Sample observed;
        observed.expectedPlayer=ReadMappedWord(0x0106C3F4);
        observed.player=sample.player;observed.animation=sample.animation;
        observed.packedTag=sample.packedTag;observed.flags=sample.flags;observed.readable=sample.readable;
        const u32 motion = sample.readable ? ReadMappedWord(sample.player + 0x244) & 0xffffu : 0;
        const bool swordStep = motion >= 0x050e && motion <= 0x0510 &&
            GpCircularEffectPolicy::IsValorStepOpening(sample.packedTag, sample.flags) &&
            (ReadMappedWord(sample.animation) & 0xff) == 1;
        const bool saw = motion == 0x05b7 && GpCircularEffectPolicy::IsSawOpening(sample.packedTag, sample.flags) &&
            (ReadMappedWord(sample.animation) & 0xff) == 1;
        if (sample.qualified || swordStep || saw)
            observed.windowSequence=ChargeBladeGp::WindowSequence(sample.player, sample.animation, sample.packedTag);
        observed.valorStep = (swordStep || saw) && observed.windowSequence;
        const bool ownerBusy = nativeAttempted.load(std::memory_order_acquire);
        const u32 settings = ChargeBladeGp::Settings();
        const auto decision=gpDetector.Observe(observed, ownerBusy, settings);
        if(decision==GpTriggerV829::Decision::Open || decision==GpTriggerV829::Decision::PendingReady)
            RunNativeTransaction(sample,managerValue,observed.valorStep);
        if(decision==GpTriggerV829::Decision::Open || decision==GpTriggerV829::Decision::Queued) {
            hookGpPlayer.store(sample.player,std::memory_order_relaxed);
            hookGpAnimation.store(sample.animation,std::memory_order_relaxed);
            hookGpPackedTag.store(sample.packedTag,std::memory_order_relaxed);
            hookGpFlags.store(sample.flags,std::memory_order_relaxed);
            hookGpEdges.fetch_add(1,std::memory_order_release);
        }
    }
    context.OriginalFunction<void>(manager);
    if (!nested) {
        NativeParentHoldAfterUpdate(managerValue,threadId);
        FollowNativeOwner(managerValue);
        hookBusy.clear(std::memory_order_release);
    }
}

constexpr u32 WriterEntryV817R1=0x003AD888;
constexpr u32 ComposerEntryV817R1=0x003B3F74;
constexpr u32 WriterEntryWordV817R1=0xE92D4010;
constexpr u32 ComposerEntryWordV817R1=0xE92D4FF0;
constexpr u32 ModelDrawEntry=0x003FAB84;

constexpr u32 RenderSubmitEntry=0x006108B0;
constexpr u32 ScopeOpenEntry=0x005CE31C;
constexpr u32 ScopeCloseEntry=0x005CE2FC;
constexpr u32 ConsumerEntry=0x00BE0784;
constexpr u32 PublicationEntry=0x00BDB9E4;
constexpr u32 Tag1StateCallSite=0x00BE099C;
constexpr u32 Tag1StateEntry=0x00BDC050;
constexpr u32 Tag1HelperWords=34, Tag1DrawWords=26, Tag1StreamWords=60;
constexpr u32 NormalizerEntry=0x005CB364;
constexpr u32 __attribute__((unused)) BatchCompileEntry=0x005CD604;
constexpr u32 __attribute__((unused)) BatchReemitEntry=0x0061600C;

bool ReadModelDrawIdentity() {
    return ReadExpected(ModelDrawEntry,0xE92D4FF7) && ReadExpected(ModelDrawEntry+4,0xE1A06002) &&
        ReadExpected(ModelDrawEntry+8,0xE1A09000) && ReadExpected(ModelDrawEntry+0x0C,0xED2D8B10) &&
        ReadExpected(ModelDrawEntry+0x10,0xE24DDE22);
}

bool ReadRenderSubmitIdentity() {
    return ReadExpected(RenderSubmitEntry,0xE92D4010) && ReadExpected(RenderSubmitEntry+4,0xE24DD018) &&
        ReadExpected(RenderSubmitEntry+8,0xE28D4020) && ReadExpected(RenderSubmitEntry+0x0C,0xE591C1BC) &&
        ReadExpected(RenderSubmitEntry+0x10,0xECD40A06);
}

bool ReadScopeOpenIdentity() {
    return ReadExpected(ScopeOpenEntry,0xE92D4010) && ReadExpected(ScopeOpenEntry+4,0xE1A04000) &&
        ReadExpected(ScopeOpenEntry+8,0xE590004C) && ReadExpected(ScopeOpenEntry+0x0C,0xE3100040) &&
        ReadExpected(ScopeOpenEntry+0x10,0x13A00000);
}

bool ReadScopeCloseIdentity() {
    return ReadExpected(ScopeCloseEntry,0xE590104C) && ReadExpected(ScopeCloseEntry+4,0xE3110040) &&
        ReadExpected(ScopeCloseEntry+8,0x1A000003) && ReadExpected(ScopeCloseEntry+0x0C,0xE3110010) &&
        ReadExpected(ScopeCloseEntry+0x10,0x13C11010);
}

bool __attribute__((unused)) ReadConsumerIdentity() {
    return ReadExpected(ConsumerEntry,0xE92D4FF0) && ReadExpected(ConsumerEntry+4,0xE24DD04C) &&
        ReadExpected(ConsumerEntry+8,0xE2807C8A) && ReadExpected(ConsumerEntry+0x0C,0xE1A09000) &&
        ReadExpected(ConsumerEntry+0x10,0xE2800B1F);
}

bool ReadPublicationIdentity() {
    return ReadExpected(PublicationEntry,0xE92D4FF0) && ReadExpected(PublicationEntry+4,0xE2806B1A) &&
        ReadExpected(PublicationEntry+8,0xE2866FFA) && ReadExpected(PublicationEntry+0x0C,0xE1A04000) &&
        ReadExpected(PublicationEntry+0x10,0xE2809A06);
}

bool ReadTag1StateIdentity() {
    return ReadExpected(Tag1StateCallSite,0xEBFFEDAB) &&
        ReadExpected(Tag1StateCallSite+4,0xE5941000) &&
        ReadExpected(Tag1StateEntry,0xE92D03F0) &&
        ReadExpected(Tag1StateEntry+4,0xE5910C98) &&
        ReadExpected(Tag1StateEntry+8,0xE1500002);
}

bool __attribute__((unused)) ReadNormalizerIdentity() {
    return ReadExpected(NormalizerEntry,0xE92D4FF0) && ReadExpected(NormalizerEntry+4,0xE1A04000) &&
        ReadExpected(NormalizerEntry+8,0xE24DD02C) && ReadExpected(NormalizerEntry+0x0C,0xE590004C) &&
        ReadExpected(NormalizerEntry+0x10,0xE3100040);
}

bool ReadBatchCompileIdentity() {
    return ReadExpected(BatchCompileEntry,0xE92D4070) &&
        ReadExpected(BatchCompileEntry+4,0xE1A06001) &&
        ReadExpected(BatchCompileEntry+8,0xE5901038) &&
        ReadExpected(BatchCompileEntry+0x0C,0xE1A04000) &&
        ReadExpected(BatchCompileEntry+0x10,0xE59000F0);
}

bool __attribute__((unused)) ReadBatchReemitIdentity() {
    return ReadExpected(BatchReemitEntry,0xE1A02001) &&
        ReadExpected(BatchReemitEntry+4,0xE1A01000) &&
        ReadExpected(BatchReemitEntry+8,0xE1A00002) &&
        ReadExpected(BatchReemitEntry+0x0C,0xE1A00000) &&
        ReadExpected(BatchReemitEntry+0x10,0xE92D41F0);
}

bool IsTargetScopeCall(void *renderContext) {
    const u32 activeThread=scopeActiveThread.load(std::memory_order_acquire);
    if (!activeThread) return false;
    u32 threadId=0;
    if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE)) {
        scopeThreadFailures.fetch_add(1,std::memory_order_relaxed);
        return false;
    }
    if (threadId!=activeThread) {
        scopeThreadMismatches.fetch_add(1,std::memory_order_relaxed);
        return false;
    }
    if (u32(renderContext)!=scopeActiveContext.load(std::memory_order_relaxed)) {
        scopeContextMismatches.fetch_add(1,std::memory_order_relaxed);
        return false;
    }
    return true;
}

void BScopeOpen(u32 render, u32 caller);
void BScopeClose(u32 render, u32 caller);
void BTagBefore(u32 manager, u32 stateCache, u32 command);
void BTagAfter();

u32 ScopeOpenHook(void *renderContext) {
    const u32 caller=u32(__builtin_return_address(0));
    HookContext &context=HookContext::GetCurrent();
    CountGpTraffic(scopeOpenCallbacks);
    const u32 render=u32(renderContext);
    const bool target=IsTargetScopeCall(renderContext) && ObjectRange(render,0x1E4);
    const u32 preFlags=target ? ReadMappedWord(render+0x4C) : 0;
    const u32 result=context.OriginalFunction<u32>(renderContext);
    FiveScopeOpen(render,caller,preFlags);
    BScopeOpen(render,caller);
    if (!target || scopeCaptured.load(std::memory_order_acquire) ||
        scopePendingThread.load(std::memory_order_relaxed)) return result;
    CountGpTraffic(scopeTargetOpenCallbacks);
    u32 threadId=0;
    if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE)) {
        scopeThreadFailures.fetch_add(1,std::memory_order_relaxed);
        return result;
    }
    const u32 selectorWord=ReadMappedWord(render+0x1E0);
    const u32 routeFlags=ReadMappedWord(render+0x1BC);
    const u32 registry=ReadMappedWord(render+0x10);
    const u32 selector=selectorWord&0xFFF;
    const u32 bindingSlot=registry+selector*8;
    const u32 binding=ObjectRange(bindingSlot,4) ? ReadMappedWord(bindingSlot) : 0;
    u32 route=(routeFlags>>8)&0xFF;
    if (route==0xFF) route=0;
    scopeSnapshot.context=render;
    scopeSnapshot.openLr=caller;
    scopeSnapshot.openPreFlags=preFlags;
    scopeSnapshot.openPostFlags=ReadMappedWord(render+0x4C);
    scopeSnapshot.openCursor=ReadMappedWord(render+0x14);
    scopeSnapshot.openEnd=ReadMappedWord(render+0x18);
    scopeSnapshot.listBase=ReadMappedWord(render+0x34);
    scopeSnapshot.openCount=ReadMappedWord(render+0x38);
    scopeSnapshot.openBaseline=ReadMappedWord(render+0x50);
    scopeSnapshot.selectorWord=selectorWord;
    scopeSnapshot.routeFlags=routeFlags;
    scopeSnapshot.registry=registry;
    scopeSnapshot.binding=binding;
    scopeSnapshot.subbinding=binding ? binding+28*(route+1) : 0;
    scopeSnapshot.state1A0=ReadMappedWord(render+0x1A0);
    scopeSnapshot.state1B8=ReadMappedWord(render+0x1B8);
    scopeSnapshot.state1C0=ReadMappedWord(render+0x1C0);
    scopeSnapshot.state1C8=ReadMappedWord(render+0x1C8);
    scopeSnapshot.state1CC=ReadMappedWord(render+0x1CC);
    scopeSnapshot.state1D0=ReadMappedWord(render+0x1D0);
    scopeSnapshot.state1D4=ReadMappedWord(render+0x1D4);
    scopeSnapshot.state1D8=ReadMappedWord(render+0x1D8);
    scopePendingContext.store(render,std::memory_order_relaxed);
    scopePendingThread.store(threadId,std::memory_order_release);
    return result;
}

void ScopeCloseHook(void *renderContext) {
    const u32 caller=u32(__builtin_return_address(0));
    HookContext &context=HookContext::GetCurrent();
    CountGpTraffic(scopeCloseCallbacks);
    const u32 render=u32(renderContext);
    const bool target=IsTargetScopeCall(renderContext);
    if (target) CountGpTraffic(scopeTargetCloseCallbacks);
    const u32 closeDiffToken=fiveActiveSlot.load(std::memory_order_acquire);
    FiveScopeClose(render,caller);
    BScopeClose(render,caller);
    const u32 pendingThread=scopePendingThread.load(std::memory_order_acquire);
    const bool pending=target && pendingThread &&
        scopePendingContext.load(std::memory_order_relaxed)==render;
    u32 threadId=0;
    const bool threadOk=pending && !svcGetThreadId(&threadId,CUR_THREAD_HANDLE);
    if (pending && !threadOk) scopeThreadFailures.fetch_add(1,std::memory_order_relaxed);
    const bool matched=threadOk && pendingThread==threadId;
    if (matched && !scopeCaptured.load(std::memory_order_relaxed) && ObjectRange(render,0x1E4)) {
        const bool first=scopeSnapshot.openLr==0x0060F2E8 && caller==0x0060F3C8;
        const bool second=scopeSnapshot.openLr==0x0060FF1C && caller==0x0060FFFC;
        if (first || second) {
            scopeSnapshot.pair=first ? 1 : 2;
            scopeSnapshot.closeLr=caller;
            scopeSnapshot.closeFlags=ReadMappedWord(render+0x4C);
            scopeSnapshot.closeCursor=ReadMappedWord(render+0x14);
            scopeSnapshot.closeCount=ReadMappedWord(render+0x38);
            scopeSnapshot.closeBaseline=ReadMappedWord(render+0x50);
            const u32 entry=scopeSnapshot.listBase+scopeSnapshot.openBaseline*8;
            if (ObjectRange(entry,8)) {
                scopeSnapshot.listWord0=ReadMappedWord(entry);
                scopeSnapshot.listWord1=ReadMappedWord(entry+4);
            }
            if (ObjectRange(scopeSnapshot.openCursor,32))
                for (u32 i=0;i<8;++i) scopeSnapshot.command[i]=ReadMappedWord(scopeSnapshot.openCursor+i*4);
            scopeSnapshot.cycle=publicationHookCallbacks.load(std::memory_order_acquire);
            scopeSnapshot.thread=threadId;
            scopeCaptured.store(1,std::memory_order_release);
        } else scopePairMismatches.fetch_add(1,std::memory_order_relaxed);
    }
    if (matched) {
        scopePendingThread.store(0,std::memory_order_release);
        scopePendingContext.store(0,std::memory_order_relaxed);
    }
    u32 closeDiffEpoch=0;
    const u32 closeDiffActive=closeDiffToken ?
        FiveCloseDiffBegin(render,caller,closeDiffToken,closeDiffEpoch) : 0;
    context.OriginalFunction<void>(renderContext);
    if (closeDiffActive) FiveCloseDiffEnd(render,closeDiffActive,closeDiffEpoch);
}

void __attribute__((unused)) NormalizerHook(void *renderContext) {
    const u32 caller=u32(__builtin_return_address(0));
    HookContext &context=HookContext::GetCurrent();
    const u32 callback=normalizerHookCallbacks.fetch_add(1,std::memory_order_relaxed)+1;
    const bool nested=normalizerHookBusy.test_and_set(std::memory_order_acquire);
    if (nested) normalizerReentries.fetch_add(1,std::memory_order_relaxed);
    bool target=false;
    NormalizerSnapshot snapshot;
    if (!nested && scopeCaptured.load(std::memory_order_acquire) &&
        !publicationCaptured.load(std::memory_order_acquire) &&
        !normalizerCaptured.load(std::memory_order_acquire)) {
        snapshot.context=u32(renderContext);
        if (snapshot.context!=scopeSnapshot.context)
            normalizerContextMismatches.fetch_add(1,std::memory_order_relaxed);
        else {
            CountGpTraffic(normalizerTargetCallbacks);
            if (svcGetThreadId(&snapshot.thread,CUR_THREAD_HANDLE))
                normalizerThreadFailures.fetch_add(1,std::memory_order_relaxed);
            else {
                snapshot.callback=callback;
                snapshot.lr=caller;
                snapshot.publicationGeneration=publicationHookCallbacks.load(std::memory_order_acquire);
                snapshot.entry=ReadTargetListState(snapshot.context);
                snapshot.transitionAtEntry=TargetListTransition(snapshot.entry);
                target=true;
            }
        }
    }
    context.OriginalFunction<void>(renderContext);
    if (target) {
        snapshot.returned=1;
        snapshot.exit=ReadTargetListState(snapshot.context);
        snapshot.transitionAtExit=TargetListTransition(snapshot.exit);
        if (snapshot.transitionAtEntry || snapshot.transitionAtExit) {
            normalizerSnapshot=snapshot;
            normalizerCaptured.store(1,std::memory_order_release);
        }
    }
    if (!nested) normalizerHookBusy.clear(std::memory_order_release);
}

u32 __attribute__((unused)) BatchCompileObserve(void *renderContext, void *argument) {
    const u32 caller=u32(__builtin_return_address(0));
    HookContext &context=HookContext::GetCurrent();
    const u32 callback=batchCompileCallbacks.fetch_add(1,std::memory_order_relaxed)+1;
    const bool nested=batchCompileHookBusy.test_and_set(std::memory_order_acquire);
    if (nested) batchCompileReentries.fetch_add(1,std::memory_order_relaxed);
    bool target=false;
    BatchCompileSnapshot snapshot;
    snapshot.context=u32(renderContext);
    if (!nested && scopeCaptured.load(std::memory_order_acquire) &&
        !batchCompileCaptured.load(std::memory_order_acquire)) {
        if (snapshot.context!=scopeSnapshot.context)
            batchCompileContextMismatches.fetch_add(1,std::memory_order_relaxed);
        else if (!ObjectRange(snapshot.context,0xF4))
            batchCompileContextMismatches.fetch_add(1,std::memory_order_relaxed);
        else if (svcGetThreadId(&snapshot.thread,CUR_THREAD_HANDLE))
            batchCompileThreadFailures.fetch_add(1,std::memory_order_relaxed);
        else if (snapshot.thread!=scopeSnapshot.thread)
            batchCompileThreadMismatches.fetch_add(1,std::memory_order_relaxed);
        else {
            snapshot.callback=callback;
            snapshot.lr=caller;
            snapshot.listBase=ReadMappedWord(snapshot.context+0x34);
            snapshot.currentCount=ReadMappedWord(snapshot.context+0x38);
            snapshot.baseline=ReadMappedWord(snapshot.context+0xF0);
            snapshot.suffixCount=snapshot.currentCount>=snapshot.baseline ?
                snapshot.currentCount-snapshot.baseline : 0xFFFFFFFF;
            snapshot.suffixStart=snapshot.listBase+snapshot.baseline*8;
            snapshot.suffixValid=snapshot.currentCount>=snapshot.baseline &&
                snapshot.currentCount<=4096 && snapshot.baseline<=4096 &&
                (!snapshot.suffixCount || ObjectRange(snapshot.suffixStart,snapshot.suffixCount*8));
            u32 keyMatches=0;
            if (snapshot.suffixValid) for (u32 i=0;i<snapshot.suffixCount;++i) {
                const u32 entry=snapshot.suffixStart+i*8;
                const u32 word0=ReadMappedWord(entry);
                const u32 command=ReadMappedWord(entry+4);
                if (word0==scopeSnapshot.listWord0) {
                    ++keyMatches;
                    if (!snapshot.targetEntry) {
                        snapshot.targetOrdinal=i;
                        snapshot.targetEntry=entry;
                        snapshot.targetEntryWord0=word0;
                        snapshot.targetEntryWord1=command;
                    }
                }
                if (command!=scopeSnapshot.openCursor) continue;
                ++snapshot.pointerMatches;
                if (!ObjectRange(command,32)) continue;
                bool exact=true;
                for (u32 j=0;j<8;++j)
                    if (ReadMappedWord(command+j*4)!=scopeSnapshot.command[j]) exact=false;
                if (!exact) continue;
                ++snapshot.exactMatches;
            }
            if (snapshot.suffixValid && keyMatches==1) {
                target=true;
                CountGpTraffic(batchCompileTargetCallbacks);
            }
        }
    }
    const u32 result=context.OriginalFunction<u32>(renderContext,argument);
    if (target) {
        snapshot.returned=1;
        snapshot.batch=result;
        snapshot.output=ReadBatchOutput(result);
        batchCompileSnapshot=snapshot;
        batchCompileCaptured.store(1,std::memory_order_release);
    }
    if (!nested) batchCompileHookBusy.clear(std::memory_order_release);
    return result;
}

void __attribute__((unused)) BatchReemitObserve(void *renderContext, void *batch, u32 flags) {
    const u32 caller=u32(__builtin_return_address(0));
    HookContext &context=HookContext::GetCurrent();
    const u32 callback=batchReemitCallbacks.fetch_add(1,std::memory_order_relaxed)+1;
    const bool nested=batchReemitHookBusy.test_and_set(std::memory_order_acquire);
    if (nested) batchReemitReentries.fetch_add(1,std::memory_order_relaxed);
    bool target=false;
    BatchReemitSnapshot snapshot;
    snapshot.context=u32(renderContext);
    snapshot.batch=u32(batch);
    if (!nested && batchCompileCaptured.load(std::memory_order_acquire) &&
        !batchReemitCaptured.load(std::memory_order_acquire)) {
        if (snapshot.context!=batchCompileSnapshot.context)
            batchReemitContextMismatches.fetch_add(1,std::memory_order_relaxed);
        else if (snapshot.batch!=batchCompileSnapshot.batch)
            batchReemitBatchMismatches.fetch_add(1,std::memory_order_relaxed);
        else if (svcGetThreadId(&snapshot.thread,CUR_THREAD_HANDLE))
            batchReemitThreadFailures.fetch_add(1,std::memory_order_relaxed);
        else if (snapshot.thread!=batchCompileSnapshot.thread)
            batchReemitThreadMismatches.fetch_add(1,std::memory_order_relaxed);
        else if (!ObjectRange(snapshot.context,0x3C))
            batchReemitContextMismatches.fetch_add(1,std::memory_order_relaxed);
        else {
            snapshot.callback=callback;
            snapshot.lr=caller;
            snapshot.beforeCount=ReadMappedWord(snapshot.context+0x38);
            snapshot.output=ReadBatchOutput(snapshot.batch);
            target=true;
            CountGpTraffic(batchReemitTargetCallbacks);
        }
    }
    context.OriginalFunction<void>(renderContext,batch,flags);
    if (target) {
        snapshot.returned=1;
        snapshot.afterCount=ReadMappedWord(snapshot.context+0x38);
        batchReemitSnapshot=snapshot;
        batchReemitCaptured.store(1,std::memory_order_release);
    }
    if (!nested) batchReemitHookBusy.clear(std::memory_order_release);
}

void PublicationHook(void *manager) {
    // Keep the publication epoch used by the B renderer to validate command ownership.
    publicationHookCallbacks.fetch_add(1,std::memory_order_relaxed);
    HookContext::GetCurrent().OriginalFunction<void>(manager);
}

extern "C" __attribute__((noinline)) void Tag1BeforeObserve(
        u32 manager, u32 stateCache, u32, u32 command) {
    BTagBefore(manager,stateCache,command);
}

extern "C" __attribute__((noinline)) void Tag1AfterObserve() {
    BTagAfter();
}

void ApplyFragmentOverride() {
    fragmentOverrideAttempts.fetch_add(1,std::memory_order_relaxed);
    const u32 stateCache=tag1Snapshot.stateCache;
    if (!ObjectRange(stateCache,0xC14)) {
        fragmentOverrideReject.store(GpFragmentOverrideV044::InvalidRange,std::memory_order_relaxed);
        return;
    }
    const u32 base=ReadMappedWord(stateCache+0xC04);
    const u32 cursor=ReadMappedWord(stateCache+0xC08);
    const u32 mirror=ReadMappedWord(stateCache+0xC0C);
    const u32 capacity=ReadMappedWord(stateCache+0xC10);
    const u32 targetAddress=tag1Snapshot.streamBase;
    if (cursor!=mirror || targetAddress<base || ((targetAddress-base)&3) ||
        !ObjectRange(base,(cursor+GpFragmentOverrideV044::InsertWords)*4)) {
        fragmentOverrideReject.store(GpFragmentOverrideV044::InvalidRange,std::memory_order_relaxed);
        return;
    }
    const u32 target=(targetAddress-base)/4;
    const auto result=GpFragmentOverrideV044::Apply(
        reinterpret_cast<u32 *>(base),cursor,capacity,target);
    fragmentOverrideReject.store(result.reject,std::memory_order_relaxed);
    fragmentOverrideOldCursor.store(result.old_cursor,std::memory_order_relaxed);
    fragmentOverrideNewCursor.store(result.new_cursor,std::memory_order_relaxed);
    fragmentOverrideOldTarget.store(result.old_target,std::memory_order_relaxed);
    fragmentOverrideNewTarget.store(result.new_target,std::memory_order_relaxed);
    fragmentOverrideRestore.store(result.restore,std::memory_order_relaxed);
    if (result.reject) return;
    *reinterpret_cast<volatile u32 *>(stateCache+0xC08)=result.new_cursor;
    *reinterpret_cast<volatile u32 *>(stateCache+0xC0C)=result.new_cursor;
    fragmentOverridePasses.fetch_add(1,std::memory_order_release);
}

extern "C" __attribute__((naked)) void Tag1BeforeWrapper() {
    asm volatile(
        "push {r0-r4, lr}\n"
        "mov r3, r4\n"
        "bl Tag1BeforeObserve\n"
        "pop {r0-r4, lr}\n"
        "bx lr\n");
}

extern "C" __attribute__((naked)) void Tag1AfterWrapper() {
    asm volatile(
        "push {r0-r3, r12, lr}\n"
        "bl Tag1AfterObserve\n"
        "pop {r0-r3, r12, lr}\n"
        "bx lr\n");
}

void WriterObserverV817R1(void *generator) {
    using namespace GpPerAgeDrawV817R1;
    HookContext &context=HookContext::GetCurrent();
    Common common;
    if(!PerAgeIdentity(u32(generator),common)) {
        context.OriginalFunction<void>(generator); return;
    }
    const u32 slot=perAgeWriterCount.fetch_add(1,std::memory_order_acq_rel);
    if(slot>=Capacity) {
        perAgeWriterOverflow.fetch_add(1,std::memory_order_relaxed);
        context.OriginalFunction<void>(generator); return;
    }
    WriterRecord &record=perAgeTrace.writers[slot];
    record=WriterRecord(); record.common=common; PerAgeInputs(record.common,record.before);
    perAgeWriterStates[slot].store(Claimed,std::memory_order_release);
    context.OriginalFunction<void>(generator);
    PerAgeInputs(record.common,record.after);
    if(PerAgeCopyWords(record.common.generator+0xF8,record.stagedF8,MatrixWords))
        record.readable|=StagedMatrixReadable;
    record.common.state|=OriginalReturned;
    perAgeWriterStates[slot].store(record.common.state,std::memory_order_release);
}

void ComposerObserverV817R1(void *output,void *generator,u32 flags,void *rotation,
                            void *direction,void *scale,u32 mode) {
    using namespace GpPerAgeDrawV817R1;
    HookContext &context=HookContext::GetCurrent();
    Common common;
    if(!PerAgeIdentity(u32(generator),common)) {
        context.OriginalFunction<void>(output,generator,flags,rotation,direction,scale,mode);
        NativeRoleLatch(u32(generator),u32(output)); return;
    }
    const u32 slot=perAgeComposerCount.fetch_add(1,std::memory_order_acq_rel);
    if(slot>=Capacity) {
        perAgeComposerOverflow.fetch_add(1,std::memory_order_relaxed);
        context.OriginalFunction<void>(output,generator,flags,rotation,direction,scale,mode);
        NativeRoleLatch(u32(generator),u32(output)); return;
    }
    ComposerRecord &record=perAgeTrace.composers[slot];
    record=ComposerRecord(); record.common=common;
    record.output=u32(output); record.flags=flags; record.rotation=u32(rotation);
    record.direction=u32(direction); record.scale=u32(scale); record.mode=mode;
    if(PerAgeCopyWords(record.rotation,record.rotationWords,4)) record.readable|=RotationReadable;
    if(PerAgeCopyWords(record.direction,record.directionWords,4)) record.readable|=DirectionReadable;
    if(PerAgeCopyWords(record.scale,record.scaleWords,4)) record.readable|=ScaleReadable;
    if(PerAgeCopyWords(record.common.generator+0xF8,record.stagedF8,MatrixWords)) record.readable|=StagedMatrixReadable;
    if(PerAgeCopyWords(record.output,record.outputBefore,MatrixWords)) record.readable|=OutputBeforeReadable;
    perAgeComposerStates[slot].store(Claimed,std::memory_order_release);
    context.OriginalFunction<void>(output,generator,flags,rotation,direction,scale,mode);
        NativeRoleLatch(u32(generator),u32(output));
    if(PerAgeCopyWords(record.output,record.outputAfter,MatrixWords)) record.readable|=OutputAfterReadable;
    record.common.state|=OriginalReturned;
    perAgeComposerStates[slot].store(record.common.state,std::memory_order_release);
}

u32 RenderSubmitHook(void *renderer, void *drawContext, u32 type, void *matrix, void *color, u32 scale,
                     void *particle, void *extra, void *vector, u32 subtype, float param) {
    HookContext &context=HookContext::GetCurrent();
    CountGpTraffic(submitHookCallbacks);
    const u32 activeThread=submitActiveThread.load(std::memory_order_acquire);
    bool target=false;
    if (activeThread) {
        u32 threadId=0;
        if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE))
            submitTargetThreadFailures.fetch_add(1,std::memory_order_relaxed);
        else if (threadId!=activeThread)
            submitTargetThreadMismatches.fetch_add(1,std::memory_order_relaxed);
        else {
            target=true;
            CountGpTraffic(submitTargetCallbacks);
            if (!submitTargetCaptured.load(std::memory_order_relaxed)) {
                union { float value; u32 bits; } paramBits;
                paramBits.value=param;
                const u32 contextValue=u32(drawContext), colorValue=u32(color);
                submitTargetContext.store(contextValue,std::memory_order_relaxed);
                submitTargetType.store(type,std::memory_order_relaxed);
                submitTargetColor.store(ObjectRange(colorValue,4) ? ReadMappedWord(colorValue) : 0,
                                        std::memory_order_relaxed);
                submitTargetContext1BC.store(ObjectRange(contextValue,0x1C0) ?
                    ReadMappedWord(contextValue+0x1BC) : 0,std::memory_order_relaxed);
                submitTargetParam.store(paramBits.bits,std::memory_order_relaxed);
                submitTargetCaptured.store(1,std::memory_order_release);
            }
        }
    }
    // The captured owner is the only path that can acquire submit tokens.
    if (!target)
        return context.OriginalFunction<u32>(renderer,drawContext,type,matrix,color,scale,particle,extra,vector,subtype,param);
    union { float value; u32 bits; } fiveParamBits;
    fiveParamBits.value=param;
    u32 fiveSubmitToken=0, fiveSubmitSuspended=0;
    const u32 sustainToken=target ? SustainBefore(u32(drawContext),u32(matrix)) : 0;
    if (target) {
        PerAgeDrawSubmit(perAgeActiveDrawToken.load(std::memory_order_acquire),u32(drawContext),type,u32(matrix),u32(color),fiveParamBits.bits);
        fiveSubmitToken=FiveCaptureSubmit(u32(drawContext),type,u32(matrix),u32(color),fiveParamBits.bits);
        SustainCalibrate(sustainToken,fiveSubmitToken);
        PerAgeDrawAdapterPost(perAgeActiveDrawToken.load(std::memory_order_acquire),u32(drawContext),u32(matrix),fiveSubmitToken);
        SortObserverSubmit(fiveSubmitToken,u32(renderer),u32(drawContext),u32(matrix));
    }
    if (target && !fiveSubmitToken) {
        const u32 active=fiveActiveSlot.load(std::memory_order_acquire);
        if (active && active<=GpFiveEventV061::Capacity)
            fiveSubmitSuspended=fiveActiveSlot.exchange(0,std::memory_order_acq_rel);
    }
    bool scopeStarted=false;
    if (target && !scopeCaptured.load(std::memory_order_acquire) &&
        !scopeActiveThread.load(std::memory_order_relaxed)) {
        scopeActiveContext.store(u32(drawContext),std::memory_order_relaxed);
        scopeActiveThread.store(activeThread,std::memory_order_release);
        scopeStarted=true;
    }
    const u32 result=context.OriginalFunction<u32>(renderer,drawContext,type,matrix,color,scale,particle,extra,vector,subtype,param);
    if (sustainToken) SustainPost(sustainToken);
    // SustainPost restores every V822 submit, including the first five.
    if(fiveSubmitToken && fiveSubmitToken<=GpFiveEventV061::Capacity)
        ArcPlacementPost(arcPlacementTokens[fiveSubmitToken-1].exchange(0,std::memory_order_acq_rel));
    if(fiveSubmitToken && fiveSubmitToken<=GpShellBasisV079::Capacity)
        ShellBasisPost(shellBasisTokens[fiveSubmitToken-1].exchange(0,std::memory_order_acq_rel));
    if (fiveSubmitSuspended) {
        u32 empty=0;
        if (!fiveActiveSlot.compare_exchange_strong(empty,fiveSubmitSuspended,
            std::memory_order_acq_rel))
            fiveRejectedReentry.fetch_add(1,std::memory_order_relaxed);
    }
    if (scopeStarted) {
        if (scopePendingThread.load(std::memory_order_acquire)==activeThread &&
            scopePendingContext.load(std::memory_order_relaxed)==u32(drawContext)) {
            scopePairMismatches.fetch_add(1,std::memory_order_relaxed);
            scopePendingThread.store(0,std::memory_order_release);
            scopePendingContext.store(0,std::memory_order_relaxed);
        }
        scopeActiveThread.store(0,std::memory_order_release);
        scopeActiveContext.store(0,std::memory_order_relaxed);
    }
    return result;
}

void ModelDrawHook(void *generator, void *drawContext, u32 alpha) {
    HookContext &context=HookContext::GetCurrent();
    CountGpTraffic(drawHookCallbacks);
    const u32 generatorValue=u32(generator);
    const u32 owner=nativeOwner.load(std::memory_order_acquire);
    const bool target=owner && ObjectRange(generatorValue,8) && ReadMappedWord(generatorValue)==ModelDrawVptr &&
        ReadMappedWord(generatorValue+4)==owner;
    bool nested=false;
    u32 activeThread=0;
    if (target) {
        CountGpTraffic(drawTargetCallbacks);
        nested=drawHookBusy.test_and_set(std::memory_order_acquire);
        if (nested) drawTargetReentries.fetch_add(1,std::memory_order_relaxed);
        else {
            u32 threadId=0;
            if (svcGetThreadId(&threadId,CUR_THREAD_HANDLE))
                drawTargetThreadFailures.fetch_add(1,std::memory_order_relaxed);
            else {
                u32 firstThread=0;
                if (!drawTargetThreadId.compare_exchange_strong(firstThread,threadId,std::memory_order_relaxed) &&
                    firstThread!=threadId)
                    drawTargetThreadMismatches.fetch_add(1,std::memory_order_relaxed);
                else activeThread=threadId;
            }
            if (!drawTargetCaptured.load(std::memory_order_relaxed)) {
                drawTargetGenerator.store(generatorValue,std::memory_order_relaxed);
                drawTargetContext.store(u32(drawContext),std::memory_order_relaxed);
                drawTargetAlpha.store(alpha,std::memory_order_relaxed);
                drawTargetOwner.store(owner,std::memory_order_relaxed);
                drawTargetCaptured.store(1,std::memory_order_release);
            }
        }
    }
    if (nested || !target) {
        u32 fiveSuspendedToken=0, perAgeSuspendedToken=0;
        const u32 active=fiveActiveSlot.load(std::memory_order_acquire);
        const u32 activePerAge=perAgeActiveDrawToken.load(std::memory_order_acquire);
        // A draw without a parent token cannot suspend or restore another owner.
        if (!active && !activePerAge && !sustainActive.load(std::memory_order_acquire)) {
            context.OriginalFunction<void>(generator,drawContext,alpha);
            return;
        }
        u32 nestedThread=0;
        const bool haveNestedThread=(active || activePerAge) && !svcGetThreadId(&nestedThread,CUR_THREAD_HANDLE);
        if (haveNestedThread && active && active<=GpFiveEventV061::Capacity &&
            fiveEventTrace.events[active-1].thread==nestedThread) {
            fiveSuspendedToken=fiveActiveSlot.exchange(0,std::memory_order_acq_rel);
            if (fiveSuspendedToken) fiveRejectedReentry.fetch_add(1,std::memory_order_relaxed);
        }
        if (haveNestedThread && activePerAge && activePerAge<=GpPerAgeDrawV817R1::Capacity &&
            perAgeTrace.draws[activePerAge-1].common.thread==nestedThread)
            perAgeSuspendedToken=perAgeActiveDrawToken.exchange(0,std::memory_order_acq_rel);
        // Unowned draws have no postprocessors. Preserve any active
        // parent scopes, including reentry on the matching thread.
        const u32 token=SustainSuspend();
        context.OriginalFunction<void>(generator,drawContext,alpha);
        if (token) {
            u32 empty=0;
            if (!sustainActive.compare_exchange_strong(empty,token,std::memory_order_acq_rel))
                sustainCounters[7].fetch_add(1,std::memory_order_relaxed);
        }
        if (fiveSuspendedToken) {
            u32 empty=0;
            if (!fiveActiveSlot.compare_exchange_strong(empty,fiveSuspendedToken,
                std::memory_order_acq_rel))
                fiveRejectedReentry.fetch_add(1,std::memory_order_relaxed);
        }
        if (perAgeSuspendedToken) {
            u32 empty=0;
            if (!perAgeActiveDrawToken.compare_exchange_strong(empty,perAgeSuspendedToken,
                std::memory_order_acq_rel))
                perAgeRejectedIdentity.fetch_add(1,std::memory_order_relaxed);
        }
        return;
    }
    // We own the busy flag here, including the failed thread check.
    if (!activeThread) {
        context.OriginalFunction<void>(generator,drawContext,alpha);
        drawHookBusy.clear(std::memory_order_release);
        return;
    }
    const u32 fiveToken=FiveClaimModelEvent(generatorValue,u32(drawContext),alpha,owner,activeThread);
    const u32 perAgeToken=PerAgeDrawClaim(generatorValue,u32(drawContext),alpha,
        fiveModelCallbacks.load(std::memory_order_relaxed),fiveToken);
    perAgeActiveDrawToken.store(perAgeToken,std::memory_order_release);
    const u32 sustainToken=SustainBegin(generatorValue,u32(drawContext),activeThread);
    submitActiveThread.store(activeThread,std::memory_order_release);
    context.OriginalFunction<void>(generator,drawContext,alpha);
    if (sustainToken) {
        sustainActive.store(0,std::memory_order_release);
        sustainScopeBusy.clear(std::memory_order_release);
    }
    if (perAgeToken) {
        PerAgeDrawPost(perAgeToken);
        perAgeActiveDrawToken.store(0,std::memory_order_release);
    }
    if (fiveToken) {
        MatrixChainPost(fiveToken);
        WriterInputsPost(fiveToken);
        SortObserverPost(fiveToken);
        FiveReleaseModelEvent(fiveToken);
    }
    submitActiveThread.store(0,std::memory_order_release);
    drawHookBusy.clear(std::memory_order_release);
}

void InstallHooks() {
    diag.hook_code_ok=ReadExpected(GpDispatch::UpdateEntry,GpDispatch::UpdateEntryWord);
    const bool writerIdentity=ReadExpected(WriterEntryV817R1,WriterEntryWordV817R1);
    const bool composerIdentity=ReadExpected(ComposerEntryV817R1,ComposerEntryWordV817R1);
    perAgeTrace.hookBits=(writerIdentity ? u32(GpPerAgeDrawV817R1::WriterIdentity) : 0u) |
        (composerIdentity ? u32(GpPerAgeDrawV817R1::ComposerIdentity) : 0u);
    diag.hook_enable_result=GpHookPolicy::NotAttempted;
    diag.draw_hook_code_ok=ReadModelDrawIdentity();
    diag.draw_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.submit_hook_code_ok=ReadRenderSubmitIdentity();
    diag.submit_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.scope_open_hook_code_ok=ReadScopeOpenIdentity();
    diag.scope_open_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.scope_close_hook_code_ok=ReadScopeCloseIdentity();
    diag.scope_close_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.publication_hook_code_ok=ReadPublicationIdentity();
    diag.publication_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.consumer_hook_code_ok=ReadConsumerIdentity();
    diag.consumer_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.normalizer_hook_code_ok=ReadTag1StateIdentity();
    diag.normalizer_hook_enable_result=GpHookPolicy::NotAttempted;
    diag.early_hook_code_ok=ReadPrivateEflEarlyIdentity();
    fiveBatchHookCodeOk.store(ReadBatchCompileIdentity() ? 1u : 0u,std::memory_order_relaxed);
    diag.early_hook_enable_result=GpHookPolicy::NotAttempted;
    if (!diag.early_hook_code_ok || !diag.hook_code_ok || !diag.draw_hook_code_ok || !diag.submit_hook_code_ok ||
        !diag.scope_open_hook_code_ok || !diag.scope_close_hook_code_ok ||
        !diag.publication_hook_code_ok || !diag.consumer_hook_code_ok ||
        !diag.normalizer_hook_code_ok || !fiveBatchHookCodeOk.load(std::memory_order_relaxed) ||
        !writerIdentity || !composerIdentity) return;
    diag.early_hook_enable_attempted=1;
    auto result=privateEflPreloadHook.InitializeForMitm(
        PrivateEflLoaderEntry,u32(PrivateEflEarlyPreloadHook)).Enable();
    diag.early_hook_enable_result=uint32_t(result);
    diag.early_hook_enabled=GpHookPolicy::Resolve(true,true,diag.early_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.early_hook_enabled) return;
    diag.publication_hook_enable_attempted=1;
    result=publicationHook.InitializeForMitm(PublicationEntry,u32(PublicationHook)).Enable();
    diag.publication_hook_enable_result=uint32_t(result);
    diag.publication_hook_enabled=GpHookPolicy::Resolve(true,true,diag.publication_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.publication_hook_enabled) return;
    diag.normalizer_hook_enable_attempted=1;
    result=tag1Hook.InitializeForSubWrap(
        Tag1StateCallSite,u32(Tag1BeforeWrapper),u32(Tag1AfterWrapper)).Enable();
    diag.normalizer_hook_enable_result=uint32_t(result);
    diag.normalizer_hook_enabled=GpHookPolicy::Resolve(
        true,true,diag.normalizer_hook_enable_result)==GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.normalizer_hook_enabled) return;
    diag.scope_open_hook_enable_attempted=1;
    result=scopeOpenHook.InitializeForMitm(ScopeOpenEntry,u32(ScopeOpenHook)).Enable();
    diag.scope_open_hook_enable_result=uint32_t(result);
    diag.scope_open_hook_enabled=GpHookPolicy::Resolve(true,true,diag.scope_open_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.scope_open_hook_enabled) return;
    diag.scope_close_hook_enable_attempted=1;
    result=scopeCloseHook.InitializeForMitm(ScopeCloseEntry,u32(ScopeCloseHook)).Enable();
    diag.scope_close_hook_enable_result=uint32_t(result);
    diag.scope_close_hook_enabled=GpHookPolicy::Resolve(true,true,diag.scope_close_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.scope_close_hook_enabled) return;
    diag.submit_hook_enable_attempted=1;
    result=submitHook.InitializeForMitm(RenderSubmitEntry,u32(RenderSubmitHook)).Enable();
    diag.submit_hook_enable_result=uint32_t(result);
    diag.submit_hook_enabled=GpHookPolicy::Resolve(true,true,diag.submit_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.submit_hook_enabled) return;
    diag.draw_hook_enable_attempted=1;
    result=drawHook.InitializeForMitm(ModelDrawEntry,u32(ModelDrawHook)).Enable();
    diag.draw_hook_enable_result=uint32_t(result);
    diag.draw_hook_enabled=GpHookPolicy::Resolve(true,true,diag.draw_hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.draw_hook_enabled) return;
    result=writerObserverHook.InitializeForMitm(WriterEntryV817R1,u32(WriterObserverV817R1)).Enable();
    perAgeTrace.writerEnableResult=u32(result);
    if(GpHookPolicy::Resolve(true,true,u32(result))!=GpHookPolicy::State::EnabledProcessLifetime) return;
    perAgeTrace.hookBits|=GpPerAgeDrawV817R1::WriterEnabled;
    result=composerObserverHook.InitializeForMitm(ComposerEntryV817R1,u32(ComposerObserverV817R1)).Enable();
    perAgeTrace.composerEnableResult=u32(result);
    if(GpHookPolicy::Resolve(true,true,u32(result))!=GpHookPolicy::State::EnabledProcessLifetime) return;
    perAgeTrace.hookBits|=GpPerAgeDrawV817R1::ComposerEnabled;
    diag.hook_enable_attempted=1;
    result=managerHook.InitializeForMitm(GpDispatch::UpdateEntry,u32(ManagerUpdateHook)).Enable();
    diag.hook_enable_result=uint32_t(result);
    diag.hook_enabled=GpHookPolicy::Resolve(true,true,diag.hook_enable_result)==
        GpHookPolicy::State::EnabledProcessLifetime;
    if (!diag.hook_enabled) return;
    // Keep the native batch compiler entry so the owner registers reach cache construction.
    nativeDispatchReady.store(GpHookPolicy::RuntimeCodeIdentity(diag.early_hook_code_ok,diag.early_hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.hook_code_ok,diag.hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.draw_hook_code_ok,diag.draw_hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.submit_hook_code_ok,diag.submit_hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.scope_open_hook_code_ok,diag.scope_open_hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.scope_close_hook_code_ok,diag.scope_close_hook_enabled) &&
        GpHookPolicy::RuntimeCodeIdentity(diag.publication_hook_code_ok,diag.publication_hook_enabled) &&
        diag.consumer_hook_code_ok &&
        GpHookPolicy::RuntimeCodeIdentity(diag.normalizer_hook_code_ok,diag.normalizer_hook_enabled),
        std::memory_order_release);
}

#include "gp_b_render.inc"

} // namespace

// Install before the native loader first resolves the private EFL dependencies.
bool GpCircularEffectReady() {
    return nativeDispatchReady.load(std::memory_order_acquire);
}

u32 gpDamageGuardWords[3]{};

void InstallGpCircularEffect() {
    perAgeTrace.version = 832;
    InstallHooks();
    if (diag.scope_close_hook_enabled) gpDamageGuardWords[0] = *reinterpret_cast<volatile u32 *>(ScopeCloseEntry);
    if (diag.scope_open_hook_enabled) gpDamageGuardWords[1] = *reinterpret_cast<volatile u32 *>(ScopeOpenEntry);
    if (diag.normalizer_hook_enabled) gpDamageGuardWords[2] = *reinterpret_cast<volatile u32 *>(Tag1StateCallSite);
    InstallBRender();
}

} // namespace CTRPluginFramework
