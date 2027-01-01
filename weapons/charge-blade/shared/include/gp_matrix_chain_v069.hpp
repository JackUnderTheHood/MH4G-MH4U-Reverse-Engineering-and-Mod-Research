#pragma once

#include <stdint.h>

namespace GpMatrixChainV069 {

constexpr uint32_t Magic = 0x434D5047; // "GPMC" in little endian.
constexpr uint32_t Version = 69;
constexpr uint32_t Capacity = 5;
constexpr uint32_t MatrixWords = 16;

enum State : uint32_t {
    PreModel = 1u << 0,
    AtSubmit = 1u << 1,
    PostModel = 1u << 2,
};

enum Readable : uint32_t {
    Transform14 = 1u << 0,
    StagedF8Pre = 1u << 1,
    StagedF8Submit = 1u << 2,
    EffectiveSubmit = 1u << 3,
    StagedF8Post = 1u << 4,
};

// Every matrix is retained exactly as sixteen guest uint32_t words.  These are
// MH4G CPU row-major/row-vector matrices.  The observer performs no PICA wzyx,
// transpose, handedness, scale or 0.25 conversion.
struct Record {
    uint32_t state = 0;
    uint32_t readable = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t operationalRow = 0xFFFFFFFF;
    uint32_t modelDrawSerial = 0;
    uint32_t generator = 0;
    uint32_t generatorState0C = 0;
    uint32_t generatorControl4C = 0;
    uint32_t generatorModeE0 = 0;
    uint32_t generatorBasisE4 = 0;
    uint32_t transformPointer14 = 0;
    uint32_t submitMatrixPointer = 0;
    uint32_t preTransform14[MatrixWords]{};
    uint32_t preStagedF8[MatrixWords]{};
    uint32_t submitStagedF8[MatrixWords]{};
    uint32_t effectiveSubmit[MatrixWords]{};
    uint32_t postStagedF8[MatrixWords]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000069;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t preMask = 0;
    uint32_t submitMask = 0;
    uint32_t postMask = 0;
    uint32_t rejectedIdentity = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved = 0;
    Record records[Capacity]{};
};

static_assert(sizeof(Record) == 94 * sizeof(uint32_t), "matrix-chain record layout");
static_assert(sizeof(Trace) == 16 * sizeof(uint32_t) + Capacity * sizeof(Record),
              "matrix-chain trace layout");

} // namespace GpMatrixChainV069
