#pragma once
#include "damage_adapter.hpp"
#include "prototype.hpp"

namespace DamageDisplay {

// Logical records never own native commands, pages or vertices.
class BurstTimeline {
public:
    static constexpr unsigned Capacity = 64;
    static constexpr uint64_t PressureFadeMs = 120;
    static constexpr uint64_t BackingGraceMs = 500;

    struct Entry {
        SharedAdapter::DamageEvent hit;
        uint64_t born, end, forcedAt;
        Prototype::Pose forcedPose;
        uint32_t serial;
        bool drawn;
        uint8_t lane;
        bool backingGrace;

        Prototype::Pose Sample(uint64_t now) const {
            if (now >= end || (drawn && now < born)) return {};
            if (!drawn || !forcedPose.alpha || now < forcedAt) {
                const uint64_t age = drawn ? now - born : 0;
                auto pose = Prototype::Sample(age);
                if (age < Prototype::FadeMs) pose.alpha = 255;
                return pose;
            }
            auto pose = forcedPose;
            const unsigned elapsed = unsigned(now - forcedAt);
            constexpr unsigned duration = unsigned(PressureFadeMs);
            constexpr unsigned finishY = Prototype::CenterY - Prototype::Rise;
            pose.y += (finishY - pose.y) * (float(elapsed) * (1.0f / duration));
            pose.alpha = uint8_t((pose.alpha * (duration - elapsed) + duration - 1) / duration);
            return pose;
        }
    };

    unsigned Size() const { return size; }
    const Entry &At(unsigned index) const { return entries[index]; }
    uint32_t Retired() const { return retired; }
    uint32_t MenuDrains() const { return menuDrains; }

    // Native batches and active records are ordered by the original admission serial.
    unsigned Find(uint32_t serial, unsigned &cursor) const {
        while (cursor < size && ((entries[cursor].serial - serial) & 0x80000000u)) ++cursor;
        return cursor < size && entries[cursor].serial == serial ? cursor : Capacity;
    }

    void Expire(uint64_t now) {
        if (!size || now < nextExpiry) return;
        nextExpiry = UINT64_MAX;
        unsigned kept = 0;
        for (unsigned i = 0; i < size; ++i) {
            const auto &entry = entries[i];
            if (entry.end <= now) {
                occupied &= ~(uint64_t(1) << entry.lane);
                ++retired;
            } else {
                if (entry.end < nextExpiry) nextExpiry = entry.end;
                if (kept != i) entries[kept] = entry;
                ++kept;
            }
        }
        size = kept;
    }

    bool ExtendBackingWait(unsigned index) {
        auto &entry = entries[index];
        if (entry.drawn || entry.backingGrace) return false;
        entry.end += BackingGraceMs;
        entry.backingGrace = true;
        return true;
    }

    void CancelBackingWaits() {
        for (unsigned i = 0; i < size; ++i) {
            auto &entry = entries[i];
            if (entry.drawn || !entry.backingGrace) continue;
            entry.end -= BackingGraceMs;
            entry.backingGrace = false;
            if (entry.end < nextExpiry) nextExpiry = entry.end;
        }
    }

    void Discard() {
        ++menuDrains;
        retired += size;
        size = 0;
        occupied = 0;
    }

    bool Admit(const SharedAdapter::DamageEvent &hit, uint64_t now) {
        if (size == Capacity) return false;
        uint8_t lane = 0;
        while (occupied & (uint64_t(1) << lane)) ++lane;
        occupied |= uint64_t(1) << lane;
        const uint64_t end = now + Prototype::LifeMs;
        entries[size] = {hit, 0, end, 0, {}, retired + size, false, lane, false};
        ++size;
        if (size == 1 || end < nextExpiry) nextExpiry = end;
        return true;
    }

    template <typename FirstDraw>
    void ConfirmDrawRange(uint64_t now, const uint32_t *serials, unsigned count,
                          FirstDraw firstDraw, const uint16_t *glyphEnds) {
        unsigned cursor = 0;
        for (unsigned i = 0; i < count; ++i) {
            if (glyphEnds[i] == glyphEnds[i+1]) continue;
            const unsigned index = Find(serials[i],cursor);
            if (index == Capacity) continue;
            auto &entry = entries[index];
            if (entry.drawn || now >= entry.end) continue;
            entry.born = now;
            entry.end = now + Prototype::LifeMs;
            if (entry.end < nextExpiry) nextExpiry = entry.end;
            entry.drawn = true;
            firstDraw(entry.hit,index);
        }
    }

    // A fade already due sooner keeps its deadline.
    unsigned FadeForPending(uint64_t now, unsigned waiting) {
        if (size != Capacity) return 0;
        unsigned shortened = 0;
        const uint64_t deadline = now + PressureFadeMs;
        for (unsigned i = 0; i < waiting && i < size; ++i) {
            auto &entry = entries[i];
            if (!entry.drawn || entry.end <= deadline) continue;
            entry.forcedPose = entry.Sample(now);
            entry.forcedAt = now;
            entry.end = deadline;
            if (deadline < nextExpiry) nextExpiry = deadline;
            ++shortened;
        }
        return shortened;
    }

private:
    Entry entries[Capacity]{};
    uint64_t occupied = 0;
    uint32_t menuDrains = 0;
    unsigned size = 0;
    uint32_t retired = 0;
    uint64_t nextExpiry = 0;
};

}
