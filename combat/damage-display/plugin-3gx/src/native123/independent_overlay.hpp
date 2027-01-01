#pragma once
#include "damage_adapter.hpp"
#include "prototype.hpp"
#include "peer_label.hpp"

// Inputs are copied values from the existing damage owner.
// One consumer calls Admit and Present serially. The sink owns only the current frame.
namespace IndependentOverlay {
using SharedAdapter::DamageEvent;
using SharedAdapter::DamageStyle;
using DamageDisplay::Placement;
using DamageDisplay::PlacementKind;

struct Number {
    uint32_t contact, amount, rgba;
    float x, y, scaleX, scaleY, critical;
};

inline unsigned DigitCount(uint32_t x) {
    return x<10 ? 1u : x<100 ? 2u : x<1000 ? 3u : x<10000 ? 4u : 5u;
}

inline Number Layout(const DamageEvent &hit, unsigned lane, uint32_t age, Placement p) {
    const auto pose = Prototype::Sample(age);
    const unsigned digits = DigitCount(hit.amount);
    const bool negative = hit.style == DamageStyle::NegativeCritical;
    const bool critical = negative || hit.style == DamageStyle::PositiveCritical;
    const bool small = (hit.style == DamageStyle::Hitzone || critical) &&
        (hit.hitzone < 45 || hit.hitzone == SharedAdapter::UnknownHitzone);
    uint32_t rgb = small ? 0xffffff : 0x00d7ff;
    switch (hit.style) {
        case DamageStyle::ShellOrPhial:
        case DamageStyle::FixedGold:
            rgb = 0x328cff;
            break;
        case DamageStyle::Poison: rgb = 0xff8bd0; break;
        case DamageStyle::Blast: rgb = 0x5ae870; break;
        case DamageStyle::ElementFire:
        case DamageStyle::ElementWater:
        case DamageStyle::ElementIce:
        case DamageStyle::ElementThunder:
        case DamageStyle::ElementDragon: rgb = 0x328cff; break;
        case DamageStyle::NegativeCritical: rgb = 0xff8ab5; break;
        default: break;
    }
    if (hit.style == PeerLabel::Style) rgb = PeerLabel::Ink;
    const unsigned alpha = age < Prototype::FadeMs ? 255 : pose.alpha;
    const float rise = Prototype::CenterY - pose.y;
    const bool poison = hit.style == DamageStyle::Poison;
    constexpr int cols[] = {0, 1, -1, 2, -2}, rows[] = {0, 40, -40};
    const float pitch = 24.f + (digits > 2 ? (digits - 2) * 8.52f : 0.f);
    float x = 200 - p.x - (poison ? 0.f : cols[lane % 5] * pitch);
    float y = 120 - p.y - (poison ? 12 : rows[lane % 3] + 6) - rise;
    if (p.kind == PlacementKind::Fixed) {
        constexpr int fixedX[] = {0, 38, -38, 76, -76, 114, -114, 152};
        constexpr int fixedY[] = {-10, -34, 14, -58, 38, -82, 62, -106};
        x = 200 - fixedX[lane % 4 + 4 * (lane / 32)];
        y = 120 - fixedY[(lane / 4) % 8] - rise;
    }
    // The host's base is 8 logical pixels per em. Keep the 80% small-size ratio.
    const float size = small ? 1.f : 1.25f;
    constexpr unsigned criticalMs = Prototype::LifeMs / 2;
    const float glow = critical && age < criticalMs ? 1.f - float(age) / criticalMs : 0.f;
    return {hit.contact, hit.amount, (alpha << 24) | rgb, x, y, size, size, negative ? -glow : glow};
}

#include "edge_d4.inc"
