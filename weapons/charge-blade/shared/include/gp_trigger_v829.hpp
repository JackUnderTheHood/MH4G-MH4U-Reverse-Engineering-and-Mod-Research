#pragma once

#include <stdint.h>
#include "gp_opening_detector.hpp"

namespace GpTriggerV829 {

// This helper handles admission and a single bounded pending event only.
// Native owner allocation, activation, sound, and retirement remain in the
// caller and must keep their existing identity/lifetime checks.
struct Sample {
    uint32_t expectedPlayer;
    uint32_t player;
    uint32_t animation;
    uint32_t packedTag;
    uint32_t flags;
    bool readable;

    Sample()
        : expectedPlayer(0), player(0), animation(0), packedTag(0),
          flags(0), readable(false) {}
};

enum class Decision : uint32_t {
    None,
    Seeded,
    Open,
    Queued,
    PendingReady,
    PendingDropped,
    Reset
};

// Exact MH4G JPN v1.2 Charge Blade actions recovered from the read-only GP
// projects. Keep this explicit until a broader local weapon identity is
// independently validated.
inline bool IsSupportedGpActionTag(uint32_t value) {
    return value == 0x00060400 || value == 0x000B0400 ||
           value == 0x001B0400 || value == 0x001C0400 ||
           value == 0x00340400;
}

class Controller {
public:
    Decision Observe(const Sample &sample, bool ownerBusy) {
        if (!sample.readable || !sample.expectedPlayer ||
            sample.player != sample.expectedPlayer || !sample.animation) {
            const bool hadState = seeded_ || pending_;
            Clear();
            return hadState ? Decision::Reset : Decision::None;
        }

        if (!seeded_ || sample.player != player_ || sample.animation != animation_) {
            ClearPending();
            Seed(sample);
            return Decision::Seeded;
        }

        const bool supportedTag = IsSupportedGpActionTag(sample.packedTag);
        const bool maskOpen = (sample.flags & GpRing::OpeningMask) == GpRing::OpeningMask;
        const bool gpOpen = supportedTag && maskOpen;
        const bool newEvent = gpOpen && !previousMaskOpen_;
        const bool pendingSameEvent = pending_ && gpOpen &&
            pendingPlayer_ == sample.player && pendingAnimation_ == sample.animation &&
            pendingTag_ == sample.packedTag;

        Decision decision = Decision::None;
        if (pending_) {
            if (!pendingSameEvent) {
                ClearPending();
                decision = Decision::PendingDropped;
            } else if (!ownerBusy) {
                ClearPending();
                UpdatePrevious(sample);
                return Decision::PendingReady;
            }
        }

        UpdatePrevious(sample);
        if (!newEvent) return decision;

        if (!ownerBusy) return Decision::Open;
        if (pending_) return Decision::PendingDropped;

        pending_ = true;
        pendingPlayer_ = sample.player;
        pendingAnimation_ = sample.animation;
        pendingTag_ = sample.packedTag;
        return Decision::Queued;
    }

    void Clear() {
        seeded_ = false;
        player_ = animation_ = 0;
        previousMaskOpen_ = false;
        ClearPending();
    }

private:
    void Seed(const Sample &sample) {
        seeded_ = true;
        player_ = sample.player;
        animation_ = sample.animation;
        previousMaskOpen_ =
            (sample.flags & GpRing::OpeningMask) == GpRing::OpeningMask;
    }

    void UpdatePrevious(const Sample &sample) {
        previousMaskOpen_ = (sample.flags & GpRing::OpeningMask) == GpRing::OpeningMask;
    }

    void ClearPending() {
        pending_ = false;
        pendingPlayer_ = pendingAnimation_ = pendingTag_ = 0;
    }

    bool seeded_ = false;
    uint32_t player_ = 0;
    uint32_t animation_ = 0;
    bool previousMaskOpen_ = false;

    bool pending_ = false;
    uint32_t pendingPlayer_ = 0;
    uint32_t pendingAnimation_ = 0;
    uint32_t pendingTag_ = 0;
};

}  // namespace GpTriggerV829
