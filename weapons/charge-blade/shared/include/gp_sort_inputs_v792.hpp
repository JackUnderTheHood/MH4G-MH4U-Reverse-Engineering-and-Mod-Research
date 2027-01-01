#pragma once

#include <stdint.h>

namespace GpSortInputsV792 {

constexpr uint32_t Magic = 0x49535047; // "GPSI"
constexpr uint32_t Version = 792;
constexpr uint32_t BuildTag = 0x00000318;
constexpr uint32_t ActionCapacity = 3;
constexpr uint32_t LayerCapacity = 5;
constexpr uint32_t MatrixWords = 16;
constexpr uint32_t KeyViewWords = 16;
constexpr uint32_t DrawContextWords = 128;
constexpr uint32_t CommandWords = 8;
constexpr uint32_t DrawWords = 26;
constexpr uint32_t Invalid = 0xFFFFFFFFu;

enum RecordState : uint32_t {
    Empty = 0,
    Claimed = 1u << 0,
    SubmitCaptured = 1u << 1,
    CommandCaptured = 1u << 2,
    ModelPostCaptured = 1u << 3,
    RouteCaptured = 1u << 4,
    DrawBlockCaptured = 1u << 5,
};

enum Reject : uint32_t {
    None = 0,
    WrongGeneration = 1u << 0,
    InvalidIdentity = 1u << 1,
    InvalidModelBias = 1u << 2,
    InvalidOwnerBias = 1u << 3,
    InvalidRendererBias = 1u << 4,
    BiasMismatch = 1u << 5,
    BiasNotAligned = 1u << 6,
    InvalidDrawContext = 1u << 7,
    InvalidCommand = 1u << 8,
    InvalidConsumerRange = 1u << 9,
    IncompleteConsumerWalk = 1u << 10,
    AmbiguousRoute = 1u << 11,
    DuplicateStage = 1u << 12,
    FinalKeyMismatch = 1u << 13,
    AlternateRenderBranch = 1u << 14,
    InvalidKeyView = 1u << 15,
};

struct Record {
    uint32_t state = Empty;
    uint32_t reject = None;
    uint32_t actionGeneration = 0;
    uint32_t actionSlot = Invalid;
    uint32_t operationalRow = Invalid;
    uint32_t sourceRoleCandidate = Invalid;
    uint32_t modelDrawSerial = 0;
    uint32_t thread = 0;
    uint32_t owner = 0;
    uint32_t generator = 0;
    uint32_t model = 0;
    uint32_t transform = 0;
    uint32_t drawContext = 0;
    uint32_t renderer = 0;
    uint32_t rendererMatrixPointer = 0;
    uint32_t renderRouteFlags = 0;
    uint32_t modelBias = 0;
    uint32_t ownerBias = 0;
    uint32_t effectiveBias = 0;
    uint32_t biasAligned = 0;
    uint32_t entryKey = 0;
    uint32_t keyPayload = 0;
    uint32_t depthCode = 0;
    uint32_t effectiveDepthUnits = 0;
    uint32_t preBiasDepthUnits = 0;
    uint32_t drawContext1B8Pre = 0;
    uint32_t drawContext1B8Post = 0;
    uint32_t commandPointer = 0;
    uint32_t commandHash = 0;
    uint32_t routeManager = 0;
    uint32_t publicationGeneration = 0;
    uint32_t nativeDepth = 0;
    uint32_t traversalOrdinal = Invalid;
    uint32_t routeDepth = Invalid;
    uint32_t indexInParent = Invalid;
    uint32_t parentEntry = 0;
    uint32_t parentCommand = 0;
    uint32_t childBase = 0;
    uint32_t childCount = 0;
    uint32_t childEnd = 0;
    uint32_t drawBlockBase = 0;
    uint32_t drawBlockHash = 0;
    uint32_t transformMatrix[MatrixWords]{};
    uint32_t rendererMatrix[MatrixWords]{};
    uint32_t keyViewRawPointer = 0;
    uint32_t keyViewAlignedPointer = 0;
    uint32_t keyViewWords[KeyViewWords]{};
    uint32_t keyAnchorWords[3]{};
    uint32_t keyMatrixTranslationWords[3]{};
    uint32_t keyInputReady = 0;
    uint32_t drawContextWords[DrawContextWords]{};
    uint32_t commandWords[CommandWords]{};
    uint32_t drawWords[DrawWords]{};
};

struct Action {
    uint32_t state = 0;
    uint32_t slot = Invalid;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t claimedMask = 0;
    uint32_t submitMask = 0;
    uint32_t commandMask = 0;
    uint32_t postMask = 0;
    uint32_t routeMask = 0;
    uint32_t drawBlockMask = 0;
    uint32_t completeMask = 0;
    uint32_t rejectedMask = 0;
    uint32_t consumerCalls = 0;
    uint32_t consumerWalks = 0;
    uint32_t reserved = 0;
    Record records[LayerCapacity]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t actionCapacity = ActionCapacity;
    uint32_t layerCapacity = LayerCapacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = BuildTag;
    uint32_t actionCount = 0;
    uint32_t currentSlot = Invalid;
    uint32_t overflowActions = 0;
    uint32_t snapshotSequence = 0;
    uint32_t lockContentions = 0;
    uint32_t keyBuilderIdentity = 0;
    uint32_t deferredSnapshots = 0;
    uint32_t reserved = 0;
    Action actions[ActionCapacity]{};
};

static_assert(sizeof(Record) == 261 * sizeof(uint32_t), "V792 sort-input record layout");
static_assert(sizeof(Action) == 1321 * sizeof(uint32_t), "V792 sort-input action layout");
static_assert(sizeof(Trace) == 15916, "V792 sort-input trace layout");

}
