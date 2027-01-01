#pragma once

#include <stdint.h>

namespace GpFiveScopeCloseV065 {

constexpr uint32_t Magic = 0x35435047; // "GPC5" in little endian.
constexpr uint32_t Version = 65;
constexpr uint32_t Rows = 5;
constexpr uint32_t CommandWords = 8;
constexpr uint32_t EntryWords = 14;
constexpr uint32_t PointWords = 35;
constexpr uint32_t RecordWords = 105;
constexpr uint32_t HeaderWords = 32;

enum RecordState : uint32_t {
    PreCaptured = 1u << 0,
    OriginalReturned = 1u << 1,
    PostCaptured = 1u << 2,
    Compared = 1u << 3,
    IdentityStable = 1u << 4,
};

enum FailureBits : uint32_t {
    InvalidToken = 1u << 0,
    OddEpoch = 1u << 1,
    IdentityMismatch = 1u << 2,
    ThreadFailure = 1u << 3,
    ThreadMismatch = 1u << 4,
    ContextMismatch = 1u << 5,
    InvalidSnapshot = 1u << 6,
    EpochChanged = 1u << 7,
    ReentryDuringOriginal = 1u << 8,
};

struct EntryView {
    uint32_t entry = 0;
    uint32_t inLogicalRange = 0;
    uint32_t pairReadable = 0;
    uint32_t word0 = 0;
    uint32_t command = 0;
    uint32_t commandReadable = 0;
    uint32_t commandWords[CommandWords]{};
};

struct PointSnapshot {
    uint32_t valid = 0;
    uint32_t listBase = 0;
    uint32_t listCount = 0;
    uint32_t scopeBaseline = 0;
    uint32_t compilerBaseline = 0;
    uint32_t cursor = 0;
    uint32_t routeFlags = 0;
    EntryView currentIndexed{};
    EntryView eventIndexed{};
};

struct Record {
    uint32_t state = 0;
    uint32_t row = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t thread = 0;
    uint32_t caller = 0;
    uint32_t context = 0;
    uint32_t actionEpochBefore = 0;
    uint32_t actionEpochAfter = 0;
    uint32_t eventStateBefore = 0;
    uint32_t eventStateAfter = 0;
    uint32_t scopeIndex = 0;
    uint32_t eventListBase = 0;
    uint32_t eventCommandPointer = 0;
    uint32_t scopePair = 0;
    uint32_t scopeOpenLr = 0;
    uint32_t scopeCloseLr = 0;
    uint32_t expectedListKey = 0;
    uint32_t referenceCommandWords[CommandWords]{};
    uint32_t reentriesBefore = 0;
    uint32_t reentriesAfter = 0;
    uint32_t failureBits = 0;
    uint32_t scalarChangedMask = 0;
    uint32_t currentPairChangedMask = 0;
    uint32_t currentBodyChangedMask = 0;
    uint32_t eventPairChangedMask = 0;
    uint32_t eventBodyChangedMask = 0;
    PointSnapshot pre{};
    PointSnapshot post{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t rows = Rows;
    uint32_t commandWords = CommandWords;
    uint32_t pointWords = PointWords;
    uint32_t recordWords = RecordWords;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000065;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t preMask = 0;
    uint32_t postMask = 0;
    uint32_t comparableMask = 0;
    uint32_t indexedIdentityUnchangedMask = 0;
    uint32_t pairChangedRowsMask = 0;
    uint32_t bodyChangedRowsMask = 0;
    uint32_t scalarChangedRowsMask = 0;
    uint32_t reentries = 0;
    uint32_t threadFailures = 0;
    uint32_t identityFailures = 0;
    uint32_t duplicateRows = 0;
    uint32_t epochMismatches = 0;
    uint32_t postCaptureFailures = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved[5]{};
    Record records[Rows]{};
};

static_assert(sizeof(EntryView) == EntryWords * sizeof(uint32_t), "entry view layout");
static_assert(sizeof(PointSnapshot) == PointWords * sizeof(uint32_t), "point layout");
static_assert(sizeof(Record) == RecordWords * sizeof(uint32_t), "record layout");
static_assert(sizeof(Trace) == (HeaderWords + Rows * RecordWords) * sizeof(uint32_t),
              "scope close trace layout");

} // namespace GpFiveScopeCloseV065
