#pragma once

#include <stdint.h>

namespace GpFiveScopeBatchV064 {

constexpr uint32_t Magic = 0x34425047; // "GPB4" in little endian.
constexpr uint32_t Version = 64;
constexpr uint32_t Capacity = 8;
constexpr uint32_t MaxEntries = 24;
constexpr uint32_t ScopeRows = 5;
constexpr uint32_t CommandWords = 8;
constexpr uint32_t BatchWords = 0x1AC / sizeof(uint32_t);
constexpr uint32_t HeaderWords = 41;

enum RecordState : uint32_t {
    Reserved = 1u << 0,
    InputCopied = 1u << 1,
    OriginalReturned = 1u << 2,
    BatchCopied = 1u << 3,
    OutputCopied = 1u << 4,
};

struct EntrySnapshot {
    uint32_t entry = 0;
    uint32_t word0 = 0;
    uint32_t command = 0;
    uint32_t pairReadable = 0;
    uint32_t commandReadable = 0;
    uint32_t commandWords[CommandWords]{};
};

struct ScopeOpenRow {
    uint32_t state = 0;
    uint32_t thread = 0;
    uint32_t context = 0;
    uint32_t listBase = 0;
    uint32_t scopeIndex = 0;
    uint32_t listEntry = 0;
    uint32_t word0 = 0;
    uint32_t command = 0;
    uint32_t pairReadable = 0;
    uint32_t commandReadable = 0;
    uint32_t commandWords[CommandWords]{};
};

struct CompileRecord {
    uint32_t state = 0;
    uint32_t callback = 0;
    uint32_t thread = 0;
    uint32_t lr = 0;
    uint32_t context = 0;
    uint32_t argument = 0;
    uint32_t listBase = 0;
    uint32_t currentCount = 0;
    uint32_t baseline = 0;
    uint32_t suffixStart = 0;
    uint32_t suffixCount = 0;
    uint32_t suffixValid = 0;
    uint32_t entryScopeOpenMask = 0;
    uint32_t entryPreCommandMask = 0;
    uint32_t candidateRowsMask = 0;
    uint32_t entryCommandSnapshotMask = 0;
    uint32_t entryPairEqualRowsMask = 0;
    uint32_t entryExactRowsMask = 0;
    uint32_t inputPairMatchRowsMask = 0;
    uint32_t inputPairAmbiguousRowsMask = 0;
    uint32_t inputExactMatchRowsMask = 0;
    uint32_t inputExactAmbiguousRowsMask = 0;
    uint32_t inputStoredCount = 0;
    uint32_t inputTruncated = 0;
    uint32_t returned = 0;
    uint32_t batch = 0;
    uint32_t batchValid = 0;
    uint32_t outputBase = 0;
    uint32_t outputCount = 0;
    uint32_t outputValid = 0;
    uint32_t outputStoredCount = 0;
    uint32_t outputTruncated = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t entryActionEpoch = 0;
    uint32_t publishActionEpoch = 0;
    uint32_t lateCommandSnapshotMask = 0;
    uint32_t lateIdentityRowsMask = 0;
    uint32_t latePairEqualRowsMask = 0;
    uint32_t lateBodyEqualRowsMask = 0;
    uint32_t lateExactRowsMask = 0;
    uint32_t latePairAmbiguousRowsMask = 0;
    uint32_t lateExactAmbiguousRowsMask = 0;
    uint32_t joinSnapshotSequence = 0;
    ScopeOpenRow scopeRows[ScopeRows]{};
    EntrySnapshot input[MaxEntries]{};
    uint32_t batchWords[BatchWords]{};
    EntrySnapshot output[MaxEntries]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t maxEntries = MaxEntries;
    uint32_t batchWords = BatchWords;
    uint32_t scopeRows = ScopeRows;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000064;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t entryScopeOpenMask = 0;
    uint32_t entryPreCommandMask = 0;
    uint32_t entryCommandSnapshotMask = 0;
    uint32_t lateCommandSnapshotMask = 0;
    uint32_t reservedSlots = 0;
    uint32_t capturedSlotsMask = 0;
    uint32_t candidateRowsMask = 0;
    uint32_t entryExactRowsMask = 0;
    uint32_t lateIdentityRowsMask = 0;
    uint32_t latePairEqualRowsMask = 0;
    uint32_t lateBodyEqualRowsMask = 0;
    uint32_t lateExactRowsMask = 0;
    uint32_t ambiguousRowsMask = 0;
    uint32_t compileCallbacks = 0;
    uint32_t targetCallbacks = 0;
    uint32_t reentries = 0;
    uint32_t threadFailures = 0;
    uint32_t threadMismatches = 0;
    uint32_t contextMismatches = 0;
    uint32_t invalidSuffixes = 0;
    uint32_t overflow = 0;
    uint32_t hookCodeOk = 0;
    uint32_t hookEnableAttempted = 0;
    uint32_t hookEnableResult = 0;
    uint32_t hookEnabled = 0;
    uint32_t snapshotSequence = 0;
    uint32_t epochMismatches = 0;
    uint32_t publishContentions = 0;
    CompileRecord records[Capacity]{};
};

static_assert(sizeof(EntrySnapshot) == 13 * sizeof(uint32_t), "entry snapshot layout");
static_assert(sizeof(ScopeOpenRow) == 18 * sizeof(uint32_t), "scope row layout");
static_assert(sizeof(CompileRecord) ==
              (44 + ScopeRows * 18 + 2 * MaxEntries * 13 + BatchWords) * sizeof(uint32_t),
              "compile record layout");
static_assert(sizeof(Trace) == HeaderWords * sizeof(uint32_t) +
              Capacity * sizeof(CompileRecord), "scope batch trace layout");

} // namespace GpFiveScopeBatchV064
