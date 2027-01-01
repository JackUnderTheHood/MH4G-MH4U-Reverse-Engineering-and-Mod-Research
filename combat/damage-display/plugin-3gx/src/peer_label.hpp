#pragma once
#include "damage_adapter.hpp"

// This local guest owns both ends of the private queue. Keep the public
// damage event, shared adapter layout and every pre-existing encoding intact.
namespace PeerLabel {
static_assert(unsigned(SharedAdapter::DamageStyle::NegativeCritical) == 11);
constexpr auto Style = static_cast<SharedAdapter::DamageStyle>(12);
constexpr uint32_t Ink = 0xffd683; // RGB #83D6FF, low byte red
// FixedGoldSource used to be mutually exclusive with the two status bits.
constexpr uint32_t Packed = (1u << 27) | (3u << 23);
}
