#include "damage_consumer.hpp"

namespace DamageService {
namespace {
uint32_t Word(const uint8_t *p, size_t off) {
    return uint32_t(p[off]) | uint32_t(p[off+1]) << 8 | uint32_t(p[off+2]) << 16 | uint32_t(p[off+3]) << 24;
}
bool RecordValid(const uint8_t *p, uint32_t seq, uint32_t epoch) {
    const uint32_t kind = Word(p, 0x24), amount = Word(p, 0x20), victim = Word(p, 0x18);
    return Word(p, 0) == 0x10000 && Word(p, 4) == 0x500 && Word(p, 8) == RecordBytes &&
        Word(p, 0x0c) == seq && Word(p, 0x10) == epoch && Word(p, 0x14) == 0xd001 &&
        victim && Word(p, 0x2c) == victim && Word(p, 0x1c) == kind && (kind == 1 || kind == 2) &&
        amount && amount <= 0x7fffffff && Word(p, 0x28) && Word(p, 0x34) == 0 &&
        Word(p, 0x38) == 0 && Word(p, 0x3c) == 0x32434552;
}
Contribution ReadRecord(const uint8_t *p, uint32_t seq, uint32_t epoch) {
    return {seq, epoch, Word(p,0x20), Word(p,0x24), Word(p,0x28), Word(p,0x18), Word(p,0x30)};
}
}

bool DecodeCopiedRecord(const uint8_t *copy, size_t bytes, uint32_t expectedSequence,
                        uint32_t expectedEpoch, Contribution &out) {
    out = {};
    if (!copy || bytes != RecordBytes || !expectedSequence || !expectedEpoch ||
        !RecordValid(copy, expectedSequence, expectedEpoch)) return false;
    out = ReadRecord(copy, expectedSequence, expectedEpoch);
    return true;
}

Result ConsumeCopiedArena(const uint8_t *copy, size_t bytes, uint32_t expectedEpoch, Cursor &cursor, Batch &out) {
    out.count = 0;
    out.missed = 0;
    if (!copy || bytes != ArenaBytes || !expectedEpoch || Word(copy, 0) != 0x31434444 ||
        Word(copy, 4) != 1 || Word(copy, 0x18) || Word(copy, 0x1c) != expectedEpoch ||
        Word(copy, 0x20) != ArenaBytes || Word(copy, 0x24) != 0x31424752 ||
        Word(copy, 0x2c) != 0x3143444c || Word(copy, 0x30) ||
        Word(copy, 0x50) != Capacity || Word(copy, 0x54) != RecordBytes ||
        Word(copy, 0x5c) != 0x3241544d || Word(copy, 0x3ffc) != 0x32424752)
        return Result::BadLayout;
    const uint32_t produced = Word(copy, 0x58), count = Word(copy, 0x44);
    if (count != (produced < Capacity ? produced : Capacity) || Word(copy, 0x40) != produced % Capacity)
        return Result::BadLayout;
    if (cursor.epoch == expectedEpoch && produced < cursor.sequence) return Result::SequenceRollback;
    const uint32_t first = produced - count;
    for (uint32_t i = 0; i < count; ++i) {
        const uint32_t seq = first + i + 1;
        const uint8_t *p = copy + 0x100 + ((seq - 1) % Capacity) * RecordBytes;
        if (!RecordValid(p, seq, expectedEpoch)) return Result::BadRecord;
    }
    if (cursor.epoch != expectedEpoch) {
        cursor.epoch = expectedEpoch;
        cursor.sequence = produced;
        return Result::BaselineChanged;
    }
    out.missed = first > cursor.sequence ? first - cursor.sequence : 0;
    for (uint32_t i = 0; i < count; ++i) {
        const uint32_t seq = first + i + 1;
        if (seq <= cursor.sequence) continue;
        const uint8_t *p = copy + 0x100 + ((seq - 1) % Capacity) * RecordBytes;
        out.events[out.count++] = ReadRecord(p, seq, expectedEpoch);
    }
    cursor.sequence = produced;
    return Result::Decoded;
}

bool BeginNumber(const Contribution &event, uint64_t nowMs, Number &out) {
    if (!event.sequence || !event.epoch || !event.amount || event.amount > 0x7fffffff || !event.victimToken || !event.sourceToken ||
        (event.sourceClass != 1 && event.sourceClass != 2) || out.animation.phase != Prototype::Phase::Idle) return false;
    out.event = event;
    Prototype::FormatAmount(event.amount, out.text);
    Prototype::Arm(out.animation);
    Prototype::Advance(out.animation, nowMs);
    return true;
}

bool AdvanceNumber(Number &number, uint32_t currentEpoch, uint64_t nowMs, Prototype::Pose &pose) {
    if (!currentEpoch || number.event.epoch != currentEpoch) {
        number.animation.phase = Prototype::Phase::Stopped; pose = {}; return false;
    }
    pose = Prototype::Advance(number.animation, nowMs);
    return pose.alpha != 0;
}
}
