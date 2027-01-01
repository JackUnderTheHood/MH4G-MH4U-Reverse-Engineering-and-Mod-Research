#pragma once
#include <stddef.h>
#include <stdint.h>
#include "../../shared/reference/prototype.hpp"

namespace DamageService {
constexpr size_t ArenaBytes = 0x4000;
constexpr size_t RecordBytes = 64;
constexpr unsigned Capacity = 32;
struct Contribution {
    uint32_t sequence, epoch, amount, sourceClass, sourceToken, victimToken, part;
};
struct Cursor { uint32_t epoch = 0, sequence = 0; };
struct Batch {
    Contribution events[Capacity];
    unsigned count = 0;
    uint32_t missed = 0;
};
enum class Result { Decoded, BaselineChanged, BadLayout, BadRecord, SequenceRollback };

// The expected sequence and epoch come from the owner receipt, not the record itself.
bool DecodeCopiedRecord(const uint8_t *copy, size_t bytes, uint32_t expectedSequence,
                        uint32_t expectedEpoch, Contribution &out);

// Caller serializes state and supplies a disjoint owned immutable copy; no live acquisition occurs here.
Result ConsumeCopiedArena(const uint8_t *copy, size_t bytes, uint32_t expectedEpoch, Cursor &cursor, Batch &out);

struct Number {
    Contribution event{};
    char text[11]{};
    Prototype::State animation;
};
bool BeginNumber(const Contribution &event, uint64_t nowMs, Number &out);
bool AdvanceNumber(Number &number, uint32_t currentEpoch, uint64_t nowMs, Prototype::Pose &pose);
}
