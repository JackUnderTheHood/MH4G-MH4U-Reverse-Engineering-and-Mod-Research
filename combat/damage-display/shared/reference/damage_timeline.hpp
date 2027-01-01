#pragma once
#include "prototype.hpp"

namespace DamageDisplay {
constexpr unsigned HitCapacity = 20;
constexpr uint32_t GoldHitzone = 45;
constexpr uint32_t UnknownHitzone = 255;
constexpr uint32_t WhiteFill = 0xffffffff;
constexpr uint32_t GoldFill = 0xff00d7ff;
constexpr uint32_t DarkOutline = 0xff101010;

struct DrawNumber {
    Prototype::Pose pose;
    char16_t digits[11];
    uint32_t fill, outline;
    unsigned sizeTenths;
    unsigned slot;
};

// Offline timeline for already-copied hits. The caller serializes input,
// supplies one clock domain, and resets the timeline on a scene/session change.
// DrawNumber is a value snapshot with no references to native render backing.
class Timeline {
public:
    bool Add(uint32_t amount, uint32_t hitzone, uint64_t hitMs) {
        if (!amount || amount > 32767 || (hitzone > 100 && hitzone != UnknownHitzone) || hitMs < latestHit)
            return false;
        if (latestFrame >= hitMs && latestFrame - hitMs >= Prototype::LifeMs) return false;
        latestHit = hitMs;
        if (count == HitCapacity) {
            // Expired records can still occupy slots between render callbacks.
            if (hitMs - entries[first].born < Prototype::LifeMs) ++overwritten;
            RemoveOldest();
        }
        const unsigned slot = (first + count) % HitCapacity;
        auto &entry = entries[slot];
        entry.born = hitMs;
        const bool gold = hitzone >= GoldHitzone && hitzone != UnknownHitzone;
        entry.draw = {};
        Prototype::FormatAmount(amount, entry.draw.digits);
        entry.draw.fill = gold ? GoldFill : WhiteFill;
        entry.draw.outline = DarkOutline;
        entry.draw.sizeTenths = gold ? 192 : 140;
        entry.draw.slot = slot;
        ++count;
        return true;
    }

    unsigned Frame(uint64_t nowMs, DrawNumber (&out)[HitCapacity]) {
        if (nowMs < latestFrame) return 0;
        latestFrame = nowMs;
        Expire(nowMs);
        unsigned written = 0;
        for (unsigned i = 0; i < count; ++i) {
            const auto &entry = entries[(first + i) % HitCapacity];
            if (entry.born > nowMs) break;
            auto draw = entry.draw;
            draw.pose = Prototype::Sample(nowMs - entry.born);
            if (draw.pose.alpha) out[written++] = draw;
        }
        return written;
    }

    uint64_t Overwritten() const { return overwritten; }

private:
    struct Entry { uint64_t born; DrawNumber draw; };
    Entry entries[HitCapacity]{};
    uint64_t latestHit = 0, latestFrame = 0, overwritten = 0;
    unsigned first = 0, count = 0;

    void RemoveOldest() {
        first = (first + 1) % HitCapacity;
        --count;
    }

    void Expire(uint64_t nowMs) {
        while (count && nowMs >= entries[first].born && nowMs - entries[first].born >= Prototype::LifeMs)
            RemoveOldest();
    }
};
}
