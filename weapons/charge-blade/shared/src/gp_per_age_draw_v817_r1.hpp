#pragma once

#include <stdint.h>

namespace GpPerAgeDrawV817R1 {

constexpr uint32_t Magic = 0x31525047; // "GPR1" little endian.
constexpr uint32_t Version = 8171;
constexpr uint32_t BuildTag = 0x332;
constexpr uint32_t Capacity = 16;
constexpr uint32_t MatrixWords = 16;
constexpr uint32_t Invalid = 0xFFFFFFFFu;

enum RecordState : uint32_t {
    Empty = 0,
    Claimed = 1u << 0,
    OriginalReturned = 1u << 1,
    Submitted = 1u << 2,
    AdapterReturned = 1u << 3,
    ModelReturned = 1u << 4,
};

enum HookBits : uint32_t {
    WriterIdentity = 1u << 0,
    ComposerIdentity = 1u << 1,
    WriterEnabled = 1u << 2,
    ComposerEnabled = 1u << 3,
};

enum ReadBits : uint32_t {
    OwnerScaleReadable = 1u << 0,
    GeneratorStateReadable = 1u << 1,
    GeneratorAxisReadable = 1u << 2,
    TransformFactorsReadable = 1u << 3,
    InheritedBasisReadable = 1u << 4,
    StagedMatrixReadable = 1u << 5,
    RotationReadable = 1u << 6,
    DirectionReadable = 1u << 7,
    ScaleReadable = 1u << 8,
    OutputBeforeReadable = 1u << 9,
    OutputAfterReadable = 1u << 10,
    InstancePhaseReadable = 1u << 11,
    EnvelopeReadable = 1u << 12,
    PreAdapterReadable = 1u << 13,
    PostAdapterReadable = 1u << 14,
};

#pragma pack(push, 1)
struct Common {
    uint32_t state = 0;
    uint32_t sequence = 0;
    uint32_t tickLow = 0;
    uint32_t tickHigh = 0;
    uint32_t thread = 0;
    uint32_t actionGeneration = 0;
    uint32_t ownerAge = Invalid;
    uint32_t operationalRow = Invalid;
    uint32_t sourceRoleCandidate = Invalid;
    uint32_t owner = 0;
    uint32_t generator = 0;
    uint32_t transform = 0;
};

struct ProducerInputs {
    uint32_t ownerScale[4]{};       // owner +1A0,+1A4,+1A8,+1B0
    uint32_t generator90 = 0;
    uint32_t generator94 = 0;
    uint32_t generatorF0 = 0;
    uint32_t generatorF4 = 0;
    uint32_t generatorAxis[4]{};    // generator +138..+144
    uint32_t transformFactors[5]{}; // transform +E0,+E4,+E8,+FC,+10C
    uint32_t composerControl[3]{};  // generator +4C,+E0,+E4
    uint32_t inheritedBasis[MatrixWords]{}; // generator+14, words +00..+3C
    uint32_t readable = 0;
};

struct WriterRecord {
    Common common;
    ProducerInputs before;
    ProducerInputs after;
    uint32_t readable = 0;
    uint32_t stagedF8[MatrixWords]{};
};

struct ComposerRecord {
    Common common;
    uint32_t output = 0;
    uint32_t flags = 0;
    uint32_t rotation = 0;
    uint32_t direction = 0;
    uint32_t scale = 0;
    uint32_t mode = 0;
    uint32_t readable = 0;
    uint32_t rotationWords[4]{};
    uint32_t directionWords[4]{};
    uint32_t scaleWords[4]{};
    uint32_t stagedF8[MatrixWords]{};
    uint32_t outputBefore[MatrixWords]{};
    uint32_t outputAfter[MatrixWords]{};
};

struct DrawRecord {
    Common common;
    uint32_t modelDrawSerial = 0;
    uint32_t fiveEventToken = 0;
    uint32_t fiveSubmitToken = 0;
    uint32_t drawContext = 0;
    uint32_t instance = 0;
    uint32_t drawAlpha = 0;
    uint32_t submitType = 0;
    uint32_t submitColor = 0;
    uint32_t submitParam = 0;
    uint32_t submitMatrix = 0;
    uint32_t instancePhase[16]{}; // 40/44/48,B8/C0/C4,D0/D4/D8,E0/E4/E8,F0/F4/F8,110
    uint32_t envelope = 0;
    uint32_t envelopeWords[4]{};
    uint32_t activeGeneratorMask = 0;
    uint32_t activeInstanceMask = 0;
    uint32_t readable = 0;
    uint32_t stagedF8[MatrixWords]{};
    uint32_t preAdapterMatrix[MatrixWords]{};
    uint32_t postAdapterMatrix[MatrixWords]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = BuildTag;
    uint32_t hookBits = 0;
    uint32_t writerEnableResult = 0;
    uint32_t composerEnableResult = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t writerCount = 0;
    uint32_t composerCount = 0;
    uint32_t drawCount = 0;
    uint32_t writerOverflow = 0;
    uint32_t composerOverflow = 0;
    uint32_t drawOverflow = 0;
    uint32_t rejectedIdentity = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved[11]{};
    WriterRecord writers[Capacity]{};
    ComposerRecord composers[Capacity]{};
    DrawRecord draws[Capacity]{};
};
#pragma pack(pop)

static_assert(sizeof(Common) == 12 * sizeof(uint32_t), "V817-R1 common ABI drift");
static_assert(sizeof(ProducerInputs) == 37 * sizeof(uint32_t), "V817-R1 input ABI drift");
static_assert(sizeof(WriterRecord) == 103 * sizeof(uint32_t), "V817-R1 writer ABI drift");
static_assert(sizeof(ComposerRecord) == 79 * sizeof(uint32_t), "V817-R1 composer ABI drift");
static_assert(sizeof(DrawRecord) == 94 * sizeof(uint32_t), "V817-R1 draw ABI drift");
static_assert(sizeof(Trace) < 128 * 1024, "V817-R1 trace must remain bounded");

} // namespace GpPerAgeDrawV817R1
