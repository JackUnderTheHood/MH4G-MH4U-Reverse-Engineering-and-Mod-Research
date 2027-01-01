#pragma once
#include <stdint.h>

namespace GpOrderRouteV076 {

constexpr uint32_t Magic = 0x524F5047; // "GPOR"
constexpr uint32_t Version = 76;
constexpr uint32_t Capacity = 5;
constexpr uint32_t CommandWords = 8;
constexpr uint32_t DrawWords = 26;

enum State : uint32_t {
    RouteCaptured = 1u << 0,
    DrawCopied = 1u << 1,
    Complete = RouteCaptured | DrawCopied,
};

struct Record {
    uint32_t state = 0;
    uint32_t operationalRow = 0xFFFFFFFF;
    uint32_t sourceRoleCandidate = 0xFFFFFFFF;
    uint32_t modelDrawSerial = 0;
    uint32_t thread = 0;
    uint32_t actionGeneration = 0;
    uint32_t publicationGeneration = 0;
    uint32_t manager = 0;
    uint32_t nativeDepth = 0;
    uint32_t topBase = 0;
    uint32_t topCount = 0;
    uint32_t traversalOrdinal = 0xFFFFFFFF;
    uint32_t depth = 0xFFFFFFFF;
    uint32_t entry = 0;
    uint32_t indexInParent = 0xFFFFFFFF;
    uint32_t key = 0;
    uint32_t command = 0;
    uint32_t parentEntry = 0;
    uint32_t parentCommand = 0;
    uint32_t childBase = 0;
    uint32_t childCount = 0;
    uint32_t childEnd = 0;
    uint32_t activeIndex = 0xFFFFFFFF;
    uint32_t activeCursor = 0;
    uint32_t activeEnd = 0;
    uint32_t drawBlockBase = 0;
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
    uint32_t buildTag = 0x00000076;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t routeMask = 0;
    uint32_t completeMask = 0;
    uint32_t snapshotSequence = 0;
    uint32_t rejectedDuplicate = 0;
    uint32_t reserved0 = 0;
    uint32_t reserved1 = 0;
    Record records[Capacity]{};
};

static_assert(sizeof(Record) == 60 * sizeof(uint32_t), "order-route record layout");
static_assert(sizeof(Trace) == 1264, "order-route trace layout");

}
