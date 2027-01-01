#pragma once

#include <stdint.h>

namespace GpLifecycleV796 {

constexpr uint32_t Magic = 0x36434C47; // "GLC6" little endian.
constexpr uint32_t Version = 796;
constexpr uint32_t BuildTag = 0x31C;
constexpr uint32_t LayerCount = 5;
constexpr uint32_t MaxUpdates = 32;
constexpr uint32_t OwnerBytes = 0x2A8;
constexpr uint32_t GeneratorBytes = 0x198;
constexpr uint32_t TransformBytes = 0x130;
constexpr uint32_t InstanceBytes = 0x140;

enum RecordType : uint32_t {
    Update = 1,
    Terminal = 2,
};

enum RejectBits : uint32_t {
    RejectOwnerRange = 1u << 0,
    RejectOwnerUnlinked = 1u << 1,
    RejectResource = 1u << 2,
    RejectGeneratorCount = 1u << 3,
    RejectGeneratorRange = 1u << 4,
    RejectGeneratorCycle = 1u << 5,
    RejectRowIdentity = 1u << 6,
    RejectTransformRange = 1u << 7,
    RejectInstanceRange = 1u << 8,
};

enum CopyBits : uint32_t {
    CopyGenerator = 1u << 0,
    CopyTransform = 1u << 1,
    CopyInstance = 1u << 2,
};

#pragma pack(push, 1)
struct FileHeader {
    uint32_t magic = Magic;
    uint32_t schemaVersion = Version;
    uint32_t headerBytes = 0;
    uint32_t updateRecordBytes = 0;
    uint32_t terminalRecordBytes = 0;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = BuildTag;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t manager = 0;
    uint32_t player = 0;
    uint32_t animation = 0;
    uint32_t resource = 0;
    uint32_t owner = 0;
    uint32_t startTickLow = 0;
    uint32_t startTickHigh = 0;
    uint32_t updateCount = 0;
    uint32_t flushedUpdates = 0;
    uint32_t overflowUpdates = 0;
    uint32_t fileError = 0;
    uint32_t snapshotSequence = 0;
    uint32_t terminalReason = 0;
    uint32_t lifecycleClosed = 0;
    uint32_t reserved[7]{};
};

struct LayerSnapshot {
    uint32_t operationalRow = 0xFFFFFFFFu;
    uint32_t sourceRoleCandidate = 0xFFFFFFFFu;
    uint32_t identityFlags = 0;
    uint32_t generator = 0;
    uint32_t transform = 0;
    uint32_t instance = 0;
    uint32_t copyMask = 0;
    uint32_t reserved = 0;
    uint32_t generatorWords[GeneratorBytes / 4]{};
    uint32_t transformWords[TransformBytes / 4]{};
    uint32_t instanceWords[InstanceBytes / 4]{};
};

struct UpdateRecord {
    uint32_t type = RecordType::Update;
    uint32_t sequence = 0;
    uint32_t tickLow = 0;
    uint32_t tickHigh = 0;
    uint32_t threadId = 0;
    uint32_t actionGeneration = 0;
    uint32_t manager = 0;
    uint32_t owner = 0;
    uint32_t linked = 0;
    uint32_t ownerState = 0;
    uint32_t ownerStep = 0;
    uint32_t ownerFlags = 0;
    uint32_t ownerMode = 0;
    uint32_t ownerResource = 0;
    uint32_t generatorMask = 0;
    uint32_t instanceMask = 0;
    uint32_t rejectBits = 0;
    uint32_t ownerCopyOk = 0;
    uint32_t ownerWords[OwnerBytes / 4]{};
    LayerSnapshot layers[LayerCount]{};
};

struct TerminalRecord {
    uint32_t type = RecordType::Terminal;
    uint32_t sequence = 0;
    uint32_t tickLow = 0;
    uint32_t tickHigh = 0;
    uint32_t updateCount = 0;
    uint32_t flushedUpdates = 0;
    uint32_t overflowUpdates = 0;
    uint32_t fileError = 0;
    uint32_t lifecycleClosed = 0;
    uint32_t stopReason = 0;
    uint32_t reserved[6]{};
};
#pragma pack(pop)

static_assert(sizeof(FileHeader) == 128, "V796 header ABI drift");
static_assert(sizeof(UpdateRecord) < 8192, "V796 update slot is not bounded");
static_assert(sizeof(TerminalRecord) == 64, "V796 terminal ABI drift");

} // namespace GpLifecycleV796
