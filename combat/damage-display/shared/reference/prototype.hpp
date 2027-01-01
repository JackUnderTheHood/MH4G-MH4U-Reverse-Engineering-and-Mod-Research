#pragma once
#include <stdint.h>

namespace Prototype {
// Native-screen center of the old EV517/EV532 placement, measured from the saved quest recording.
constexpr unsigned CenterX = 187, CenterY = 133, Rise = 24;
constexpr uint64_t InMs = 220, HoldMs = 550, OutMs = 330;
constexpr uint64_t FadeMs = InMs + HoldMs, LifeMs = FadeMs + OutMs;
constexpr uint64_t TriggerTimeoutMs = 30000;
enum class Phase { Idle, Pending, Active, Expired, Stopped, Fault };
struct State {
    Phase phase = Phase::Idle;
    uint64_t born = 0, last = 0;
};
struct Pose { unsigned y; uint8_t alpha, scaleX, scaleY; };

template <typename Char>
inline unsigned FormatAmount(uint32_t amount, Char (&text)[11]) {
    unsigned size = 0;
    do { text[size++] = Char('0' + amount % 10); amount /= 10; } while (amount);
    for (unsigned i = 0; i < size / 2; ++i) {
        const Char c = text[i]; text[i] = text[size - 1 - i]; text[size - 1 - i] = c;
    }
    text[size] = '\0';
    return size;
}

inline bool Arm(State &s) {
    if (s.phase != Phase::Idle) return false;
    s.phase = Phase::Pending;
    return true;
}
inline Pose Sample(uint64_t age) {
    if (age >= LifeMs) return {};
    // EV535 maps GUI frames 0..22 to 220 ms. Scale keys are at 0, 6, 8; text alpha at 0 and 6.
    if (age < 60) {
        const unsigned ms = unsigned(age);
        return {CenterY, uint8_t((179 * (60 - ms) + 255 * ms + 30) / 60),
                uint8_t((150 * (60 - ms) + 92 * ms + 30) / 60),
                uint8_t((170 * (60 - ms) + 92 * ms + 30) / 60)};
    }
    if (age < 80) {
        const uint8_t scale = uint8_t(92 + (8 * (unsigned(age) - 60) + 10) / 20);
        return {CenterY, 255, scale, scale};
    }
    if (age < FadeMs) return {CenterY, 255, 100, 100};
    const unsigned elapsed = unsigned(age - FadeMs);
    return {CenterY - unsigned((elapsed * Rise + OutMs / 2) / OutMs),
            uint8_t((255 * (OutMs - elapsed) + OutMs / 2) / OutMs), 100, 100};
}
inline Pose Advance(State &s, uint64_t now) {
    if (s.phase == Phase::Pending) {
        s.born = s.last = now;
        s.phase = Phase::Active;
    }
    if (s.phase != Phase::Active) return {};
    if (now < s.last) { s.phase = Phase::Fault; return {}; }
    s.last = now;
    const uint64_t age = now - s.born;
    if (age >= LifeMs) s.phase = Phase::Expired;
    return Sample(age);
}
inline uint8_t Mix(uint8_t background, uint8_t foreground, uint8_t alpha) {
    return uint8_t((unsigned(background) * (255 - alpha) + unsigned(foreground) * alpha + 127) / 255);
}
}
