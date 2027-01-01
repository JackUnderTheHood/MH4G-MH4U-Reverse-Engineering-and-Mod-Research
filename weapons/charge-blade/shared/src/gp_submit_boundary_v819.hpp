#pragma once
#include "gp_per_age_draw_v817_r1.hpp"

namespace GpSubmitBoundaryV819 {
constexpr uint32_t Version = 819;
constexpr uint32_t Captured = 1u << 5;
constexpr uint32_t Ambiguous = 1u << 6;
constexpr uint32_t ColorReadable = 1u << 15;

constexpr bool Identity(const GpPerAgeDrawV817R1::DrawRecord &r,
                     uint32_t thread, uint32_t generation, uint32_t owner,
                     uint32_t context) {
    return thread && generation && owner && r.common.thread == thread &&
        r.common.actionGeneration == generation && r.common.owner == owner &&
        r.drawContext == context;
}

constexpr bool PostAllowed(const GpPerAgeDrawV817R1::DrawRecord &r,
                        uint32_t matrix, uint32_t fiveToken) {
    return (r.common.state & GpPerAgeDrawV817R1::Submitted) &&
        !(r.common.state & (Captured | Ambiguous | GpPerAgeDrawV817R1::ModelReturned)) &&
        matrix && matrix == r.submitMatrix && fiveToken == r.fiveEventToken;
}
} // namespace GpSubmitBoundaryV819
