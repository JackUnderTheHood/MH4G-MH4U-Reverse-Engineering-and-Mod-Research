#pragma once
#include <stdint.h>

namespace GpRing {
constexpr uint32_t OpeningMask = 0x2010;

struct Sample {
    uint32_t player;
    uint32_t animation;
    uint32_t packedTag;
    uint32_t flags;
    bool readable;
    bool qualified;
    Sample():player(0),animation(0),packedTag(0),flags(0),readable(false),qualified(false) {}
};

enum class Result : uint32_t { None, Seeded, Opening, Reset };

class Detector {
public:
    Result Observe(const Sample &sample) {
        if (!sample.readable) {
            Clear();
            return Result::Reset;
        }
        if (!seeded_ || sample.player != player_ || sample.animation != animation_) {
            player_ = sample.player;
            animation_ = sample.animation;
            previousFlags_ = sample.flags;
            seeded_ = true;
            return Result::Seeded;
        }
        const bool opening = sample.qualified && (previousFlags_ & OpeningMask) != OpeningMask &&
                             (sample.flags & OpeningMask) == OpeningMask;
        previousFlags_ = sample.flags;
        return opening ? Result::Opening : Result::None;
    }

    void Clear() { player_=animation_=previousFlags_=0; seeded_=false; }

private:
    uint32_t player_=0, animation_=0, previousFlags_=0;
    bool seeded_=false;
};

inline bool IsChargeBladeTag(uint32_t value) {
    return value == 0x000B0400 || value == 0x001C0400 || value == 0x00340400;
}
}
