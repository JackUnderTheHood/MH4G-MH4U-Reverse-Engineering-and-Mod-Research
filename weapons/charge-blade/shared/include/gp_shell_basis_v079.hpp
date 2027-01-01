#pragma once

#include <stdint.h>

namespace GpShellBasisV079 {

constexpr uint32_t Magic = 0x48535047; // "GPSH" in little endian.
constexpr uint32_t Version = 79;
constexpr uint32_t Capacity = 5;
constexpr uint32_t MatrixWords = 16;
constexpr uint32_t VectorWords = 4;

enum State : uint32_t {
    Captured = 1u << 0,
    Completed = 1u << 1,
    Failed = 1u << 31,
};

enum Reject : uint32_t {
    None = 0,
    WrongAction = 1,
    InvalidRange = 2,
    WrongPlayer = 3,
    WrongParent = 4,
    WrongLogicalIndex = 5,
    DuplicateRow = 6,
    PostMismatch = 7,
};

// Read-only snapshots at the same renderer-boundary event as the existing
// V069 matrix-chain trace.  All matrices remain exact guest uint32_t words;
// the observer performs no transpose, PICA conversion or coordinate mapping.
struct Record {
    uint32_t state = 0;
    uint32_t reject = None;
    uint32_t operationalRow = 0xFFFFFFFF;
    uint32_t modelDrawSerial = 0;
    uint32_t generator = 0;
    uint32_t player = 0;
    uint32_t owner = 0;
    uint32_t parent = 0;
    uint32_t logicalIndex = 0;
    uint32_t rotationOrderWord = 0;
    uint32_t submitMatrixPointer = 0;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t playerMatrixB0Candidate[MatrixWords]{};
    uint32_t ownerScaledB0[MatrixWords]{};
    uint32_t ownerDefault120[MatrixWords]{};
    uint32_t ownerQuaternion50[VectorWords]{};
    uint32_t ownerLocalOffset160[VectorWords]{};
    uint32_t postPlayerMatrixB0Candidate[MatrixWords]{};
    uint32_t postOwnerDefault120[MatrixWords]{};
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000079;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t capturedMask = 0;
    uint32_t completedMask = 0;
    uint32_t rejectedMask = 0;
    uint32_t rejectedIdentity = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved = 0;
    Record records[Capacity]{};
};

static_assert(sizeof(Record) == 102 * sizeof(uint32_t), "shell-basis record layout");
static_assert(sizeof(Trace) == (16 + Capacity * 102) * sizeof(uint32_t),
              "shell-basis trace layout");

} // namespace GpShellBasisV079
