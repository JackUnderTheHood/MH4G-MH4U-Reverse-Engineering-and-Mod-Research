#pragma once

#include <stdint.h>

namespace GpFiveEventV061 {

constexpr uint32_t Magic = 0x35465047; // "GPF5" in little endian.
constexpr uint32_t Version = 61;
constexpr uint32_t Capacity = 5;
constexpr uint32_t Invalid = 0xFFFFFFFF;
constexpr uint32_t DescriptorStride = 0x10;
constexpr uint32_t RecordStride = 0x38;
constexpr uint32_t DescriptorWords = DescriptorStride / 4;
constexpr uint32_t RecordWords = RecordStride / 4;
constexpr uint32_t InstanceWords = 24;
constexpr uint32_t MatrixWords = 16;
constexpr uint32_t CommandWords = 8;
constexpr uint32_t DrawWords = 26;

enum State : uint32_t {
    Empty       = 0,
    Claimed     = 1u << 0,
    Model       = 1u << 1,
    Submit      = 1u << 2,
    ScopeOpen   = 1u << 3,
    Command     = 1u << 4,
    Listed      = 1u << 5,
    Tag1        = 1u << 6,
    DrawBlock   = 1u << 7,
};

enum IdentityFlags : uint32_t {
    ResourceFiveRows = 1u << 0,
    RecordPointerExact = 1u << 1,
    CommonPointerReadable = 1u << 2,
    OwnerChainBounded = 1u << 3,
    InstanceReadable = 1u << 4,
    SourceRoleCandidateOnly = 1u << 5,
};

struct RowIdentity {
    uint32_t valid = 0;
    uint32_t flags = 0;
    uint32_t resource = 0;
    uint32_t descriptorBase = 0;
    uint32_t recordBase = 0;
    uint32_t descriptor = 0;
    uint32_t record = 0;
    uint32_t operationalRow = Invalid;
    uint32_t sourceRoleCandidate = Invalid;
};

// This mapping is the exact private v14 build convention.  It is deliberately
// labelled a candidate in every event because the live resource is not hashed
// in guest memory.  Offline decoding must match the captured row bytes to the
// sealed v14 artifact before promoting it to a source-row identity.
inline uint32_t SourceRoleCandidate(uint32_t operationalRow) {
    static const uint32_t roles[Capacity] = {3, 2, 0, 1, 4};
    return operationalRow < Capacity ? roles[operationalRow] : Invalid;
}

inline RowIdentity DecodeRowIdentity(uint32_t resource, uint32_t descriptorBase,
                                     uint32_t recordBase, uint32_t rowCount,
                                     uint32_t generatorRecord) {
    RowIdentity out;
    out.resource = resource;
    out.descriptorBase = descriptorBase;
    out.recordBase = recordBase;
    out.record = generatorRecord;
    if (rowCount != Capacity || !descriptorBase || !recordBase || !generatorRecord)
        return out;
    out.flags |= ResourceFiveRows;
    if (generatorRecord < recordBase) return out;
    const uint32_t delta = generatorRecord - recordBase;
    if (delta % RecordStride) return out;
    const uint32_t row = delta / RecordStride;
    if (row >= Capacity) return out;
    out.operationalRow = row;
    out.record = recordBase + row * RecordStride;
    out.descriptor = descriptorBase + row * DescriptorStride;
    out.flags |= RecordPointerExact;
    out.sourceRoleCandidate = SourceRoleCandidate(row);
    out.flags |= SourceRoleCandidateOnly;
    out.valid = (out.flags & (ResourceFiveRows | RecordPointerExact)) ==
        (ResourceFiveRows | RecordPointerExact);
    return out;
}

// All fields are uint32_t so the file layout is deterministic on CTR and host
// decoders.  Pointers are evidence only and are meaningful only with the
// action/owner/generator generations in the same record.
struct Event {
    uint32_t state = 0;
    uint32_t identityFlags = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t modelDrawSerial = 0;
    uint32_t thread = 0;
    uint32_t owner = 0;
    uint32_t ownerGeneration = 0;
    uint32_t resource = 0;
    uint32_t descriptorBase = 0;
    uint32_t recordBase = 0;
    uint32_t operationalRow = Invalid;
    uint32_t sourceRoleCandidate = Invalid;
    uint32_t rowDescriptor = 0;
    uint32_t rowCommon = 0;
    uint32_t rowModel = 0;
    uint32_t generator = 0;
    uint32_t generatorVptr = 0;
    uint32_t generatorPrevious = 0;
    uint32_t generatorNext = 0;
    uint32_t generatorSuccessGeneration = 0;
    uint32_t generatorState = 0;
    uint32_t drawContext = 0;
    uint32_t drawAlpha = 0;
    uint32_t instance = 0;
    uint32_t instanceSlot = Invalid;
    uint32_t instanceFlags = 0;
    uint32_t instanceUpdate = 0;
    uint32_t transform = 0;
    uint32_t submitContext = 0;
    uint32_t submitType = 0;
    uint32_t submitColor = 0;
    uint32_t submitRouteFlags = 0;
    uint32_t submitParam = 0;
    uint32_t matrixPointer = 0;
    uint32_t scopePair = 0;
    uint32_t scopeOpenLr = 0;
    uint32_t scopeCloseLr = 0;
    uint32_t scopeOpenCursor = 0;
    uint32_t scopeOpenBaseline = 0;
    uint32_t scopeListBase = 0;
    uint32_t commandPointer = 0;
    uint32_t listKey = 0;
    uint32_t listEntry = 0;
    uint32_t publicationGeneration = 0;
    uint32_t publicationManager = 0;
    uint32_t publicationListBase = 0;
    uint32_t publicationListCount = 0;
    uint32_t activeListEntry = 0;
    uint32_t stateCache = 0;
    uint32_t stateValue = 0;
    uint32_t cacheBefore = 0;
    uint32_t cacheAfter = 0;
    uint32_t cursorBefore = 0;
    uint32_t cursorAfter = 0;
    uint32_t helperWordCount = 0;
    uint32_t drawBlockBase = 0;
    uint32_t descriptorWords[DescriptorWords]{};
    uint32_t recordWords[RecordWords]{};
    uint32_t instanceWords[InstanceWords]{};
    uint32_t transformMatrix[MatrixWords]{};
    uint32_t effectiveMatrix[MatrixWords]{};
    uint32_t commandWords[CommandWords]{};
    uint32_t drawWords[DrawWords]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000061;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t claimedMask = 0;
    uint32_t commandMask = 0;
    uint32_t listedMask = 0;
    uint32_t drawBlockMask = 0;
    uint32_t modelDrawCallbacks = 0;
    uint32_t rejectedRowIdentity = 0;
    uint32_t rejectedThread = 0;
    uint32_t rejectedReentry = 0;
    uint32_t rejectedDuplicate = 0;
    uint32_t rejectedScope = 0;
    uint32_t rejectedCommand = 0;
    uint32_t rejectedTag1 = 0;
    uint32_t rejectedDrawBlock = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved[8]{};
    Event events[Capacity]{};
};

static_assert(sizeof(RowIdentity) == 9 * sizeof(uint32_t), "row identity layout");
static_assert(sizeof(Event) % sizeof(uint32_t) == 0, "event word layout");
static_assert(sizeof(Trace) == 32 * sizeof(uint32_t) + Capacity * sizeof(Event),
              "trace layout");

} // namespace GpFiveEventV061
