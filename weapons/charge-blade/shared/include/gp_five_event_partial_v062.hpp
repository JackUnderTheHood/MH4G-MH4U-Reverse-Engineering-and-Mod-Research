#pragma once

#include <stdint.h>
#include "gp_five_event_feed_v061.hpp"

namespace GpFivePartialV062 {

constexpr uint32_t Magic = 0x36465047; // "GPF6" in little endian.
constexpr uint32_t Version = 62;
constexpr uint32_t Capacity = GpFiveEventV061::Capacity;

// This record is diagnostic only.  It never promotes a row to the strict
// V061 Listed/Tag1/DrawBlock chain.
struct PublicationDiagnostic {
    uint32_t state = 0;
    uint32_t actionGeneration = 0;
    uint32_t operationalRow = GpFiveEventV061::Invalid;
    uint32_t publicationAttempts = 0;
    uint32_t sourceMask = 0;
    uint32_t postPublicationAttempts = 0;
    uint32_t preConsumerAttempts = 0;
    uint32_t globalValidAttempts = 0;
    uint32_t activeValidAttempts = 0;
    uint32_t lastGeneration = 0;
    uint32_t lastManager = 0;
    uint32_t lastGlobalListBase = 0;
    uint32_t lastGlobalListCount = 0;
    uint32_t lastGlobalValid = 0;
    uint32_t lastActiveIndex = GpFiveEventV061::Invalid;
    uint32_t lastActiveCursor = 0;
    uint32_t lastActiveEnd = 0;
    uint32_t lastActiveValid = 0;
    uint32_t globalEntriesScanned = 0;
    uint32_t activeEntriesScanned = 0;
    uint32_t globalPointerMatches = 0;
    uint32_t globalContentMatches = 0;
    uint32_t globalKeyMatches = 0;
    uint32_t globalExactMatches = 0;
    uint32_t activePointerMatches = 0;
    uint32_t activeContentMatches = 0;
    uint32_t activeKeyMatches = 0;
    uint32_t activeExactMatches = 0;
    uint32_t commandSelfChangedMask = 0;
    uint32_t firstGlobalKeyEntry = 0;
    uint32_t firstGlobalKeyCommand = 0;
    uint32_t firstGlobalKeyChangedMask = 0;
    uint32_t firstActiveKeyEntry = 0;
    uint32_t firstActiveKeyCommand = 0;
    uint32_t firstActiveKeyChangedMask = 0;
    uint32_t originalCommandHash = 0;
    uint32_t lastCommandHash = 0;
    uint32_t globalHashMatches = 0;
    uint32_t activeHashMatches = 0;
    uint32_t reserved = 0;
};

struct Trace {
    uint32_t magic = Magic;
    uint32_t version = Version;
    uint32_t bytes = sizeof(Trace);
    uint32_t capacity = Capacity;
    uint32_t titleLow = 0;
    uint32_t titleHigh = 0;
    uint32_t buildTag = 0x00000062;
    uint32_t actionGeneration = 0;
    uint32_t actionPackedTag = 0;
    uint32_t actionFlags = 0;
    uint32_t commandSnapshotMask = 0;
    uint32_t publicationAttemptMask = 0;
    uint32_t strictListedMask = 0;
    uint32_t strictDrawBlockMask = 0;
    uint32_t modelDrawCallbacks = 0;
    uint32_t publicationCalls = 0;
    uint32_t snapshotSequence = 0;
    uint32_t reserved[15]{};
    GpFiveEventV061::Event commandEvents[Capacity]{};
    PublicationDiagnostic publication[Capacity][2]{};
};

static_assert(sizeof(PublicationDiagnostic) == 40 * sizeof(uint32_t),
              "partial publication diagnostic layout");
static_assert(sizeof(Trace) == 32 * sizeof(uint32_t) +
              Capacity * sizeof(GpFiveEventV061::Event) +
              Capacity * 2 * sizeof(PublicationDiagnostic),
              "partial trace layout");

} // namespace GpFivePartialV062
