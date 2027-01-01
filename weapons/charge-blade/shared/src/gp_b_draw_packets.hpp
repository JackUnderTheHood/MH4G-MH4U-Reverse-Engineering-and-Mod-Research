#pragma once

#include <stdint.h>
#include <string.h>

namespace GpBDrawPackets {
constexpr uint32_t RoleCount = 5;
constexpr uint32_t FieldCount = 6;
constexpr uint32_t DrawWords = FieldCount * 4;
constexpr uint32_t ExtraWords = RoleCount * DrawWords;
constexpr uint32_t EmissionWords = 16;
constexpr uint32_t BBlend = 0x76760000;
enum ExtraState { Color = FieldCount, VertexBools, TextureUnits,
                  TevSources, TevModifiers, TevOps, TevConstant, BlendMode, AlphaTest,
                  StencilTest, DepthMask, GeometryMode, StateCount };
constexpr uint32_t Registers[StateCount] = {0x040, 0x083, 0x0DA, 0x0F1, 0x0FC, 0x101,
                                           0x0C3, 0x2B0, 0x080, 0x0F8, 0x0F9, 0x0FA,
                                           0x0FB, 0x100, 0x104, 0x105, 0x107, 0x229};
constexpr uint32_t Indices[RoleCount] = {65, 246, 288, 209, 121};

struct Target {
    uint32_t word;
    uint32_t role;
    uint32_t before[StateCount];
    uint32_t knownExtra;
    uint32_t emissionAlpha;
};

inline bool MatchesIndexedDraw(const uint32_t* terminal, uint32_t role) {
    return terminal[-4] == Indices[role] && terminal[-3] == 0x000F0228 &&
           terminal[-2] == 0 && terminal[-1] == 0x00010245 &&
           terminal[0] == 1 && terminal[1] == 0x000F022F;
}

inline bool Unit0Disabled(const Target& draw) {
    return (draw.knownExtra & (1u << TextureUnits)) && !(draw.before[TextureUnits] & 1);
}

inline bool AdmitState(const Target& draw) {
    const auto* v = draw.before;
    const auto sampler = v[1] & ~0x70000000u;
    const auto type = v[1] & 0x70000000u;
    const bool expectedSampler = (sampler == 0x01000026 || v[1] == 0x20101106) &&
                                 (type == 0x10000000 || type == 0x20000000);
    // Disabled unit 0 retains the sampler from an earlier draw.
    return (v[0] == 0 || (draw.role == 4 && v[0] == 2)) &&
           (Unit0Disabled(draw) || expectedSampler) &&
           (v[2] == 1 || v[2] == 0x10001) && (v[3] == 0 || v[3] == 0x200) &&
           (v[4] == 0 || v[4] == 1) &&
           (v[5] == 0x76760000 || (draw.role == 1 && v[5] == 0x16160000));
}

inline uint32_t EmissionAlpha(const Target& draw, const uint32_t (&known)[StateCount]) {
    if (draw.role != 2 && draw.role != 4) return 0;
    const auto* v = draw.before;
    for (uint32_t i = TevSources; i <= DepthMask; ++i) {
        if (known[i] != UINT32_MAX) return 0;
    }
    if (known[GeometryMode] != UINT32_MAX || v[GeometryMode] != 0 ||
        v[BlendMode] != 0x00E40100 || (v[AlphaTest] & 1) || (v[StencilTest] & 1) ||
        v[DepthMask] != 0x00000F51 ||
        v[TevSources] != 0x0EED0FDF || v[TevModifiers] != 0x00000200 ||
        v[TevOps] != 0x00010009) return 0;

    // This TEV stage uses C5 alpha only in the final alpha product.
    return ((v[TevConstant] >> 24) + 2) / 4;
}

inline uint32_t* WriteDraw(uint32_t* out, const Target& draw, uint32_t value, uint32_t header,
                           uint32_t emissionAlpha = 0) {
    const uint32_t role = draw.role;
    const uint32_t* before = draw.before;
    uint32_t registers[FieldCount], restore[FieldCount];
    for (uint32_t i = 0; i < FieldCount; ++i) {
        registers[i] = 0x000F0000 | Registers[i];
        restore[i] = before[i];
    }
    uint32_t after[FieldCount] = {
        role == 4 ? 2u : 0u, (before[1] & ~0x70000000u) | 0x20000000u,
        role == 0 || role == 3 ? 1u : 0x10001u, 0,
        role == 0 || role == 2 || role == 3 ? 1u : 0u, BBlend,
    };
    // MHXX 1549 samples unit 1. Only synchronize the full unused unit-0 sampler when disabled.
    if (Unit0Disabled(draw))
        after[1] = 0x20101106;

    const uint32_t rgb = before[Color] & 0xFFFFFF;
    constexpr uint32_t nativeRGB[] = {0xFFFFFF, 0xE5E5E5, 0xBCBCBC, 0xE5E5E5, 0xFFFFFF};
    const uint32_t wanted = nativeRGB[role];
    if ((draw.knownExtra & (1u << Color)) &&
        ((wanted == 0xFFFFFF && rgb == 0xFDFDFD) ||
         (wanted == 0xE5E5E5 && (rgb == 0xE3E3E3 || rgb == 0xE4E4E4)) ||
         (wanted == 0xBCBCBC && rgb == 0xBBBBBB))) {
        // AdmitState guarantees cull already matches for 0..3 and blend already matches for 4.
        const uint32_t slot = role == 4 ? 5 : 0;
        registers[slot] = 0x000700C3;
        restore[slot] = rgb;
        after[slot] = wanted;
    }
    if ((role == 0 || role == 3) && (draw.knownExtra & (1u << VertexBools)) &&
        (before[VertexBools] & 0xFFFF) == 0x0050) {
        // The highlight blend already matches. Write only the low byte, and restore it after this draw.
        registers[5] = 0x000102B0;
        restore[5] = 0x50;
        after[5] = 0x40;
    }
    for (uint32_t i = 0; i < FieldCount; ++i) {
        *out++ = after[i];
        *out++ = registers[i];
    }
    *out++ = value;
    *out++ = header;
    if (emissionAlpha) {
        // Replay the same coverage and depth test, adding RGB while preserving destination alpha.
        const uint32_t emission[EmissionWords] = {
            1, 0x00010245,
            0x10160000, 0x000F0101,
            emissionAlpha << 24, 0x000800FB,
            1, 0x000F025F,
            0, 0x00010245,
            value, header,
            before[TevConstant], 0x000800FB,
            BBlend, 0x000F0101,
        };
        memcpy(out, emission, sizeof(emission));
        out += EmissionWords;
    }
    for (uint32_t i = 0; i < FieldCount; ++i) {
        *out++ = restore[i];
        *out++ = registers[i];
    }
    return out;
}
// The caller supplies five identity-checked terminal offsets and effective states from one list.
inline uint32_t Compose(const uint32_t* original, uint32_t count, uint32_t* out,
                        uint32_t capacity, const Target (&targets)[RoleCount]) {
    if (!original || !out || count < 12 || (count & 3) ||
        count > capacity || ExtraWords > capacity - count ||
        count > UINT32_MAX / 4 - ExtraWords) return 0;
    const auto srcAddress = reinterpret_cast<uintptr_t>(original);
    const auto dstAddress = reinterpret_cast<uintptr_t>(out);
    if ((srcAddress | dstAddress) & 3) return 0;
    if (srcAddress <= dstAddress ? dstAddress - srcAddress < count * 4
                                 : srcAddress - dstAddress < (count + ExtraWords) * 4) return 0;

    uint32_t previous = 0, roles = 0;
    for (const auto& draw : targets) {
        const uint32_t word = draw.word;
        if (draw.role >= RoleCount || (roles & (1u << draw.role)) || (word & 1) ||
            word < previous + 4 || word > count - 4 || !AdmitState(draw) ||
            !MatchesIndexedDraw(original + word, draw.role)) return 0;
        previous = word + 2;
        roles |= 1u << draw.role;
    }

    const uint32_t* cursor = original;
    for (const auto& draw : targets) {
        const uint32_t* terminal = original + draw.word;
        const auto length = terminal - cursor;
        memcpy(out, cursor, length * sizeof(uint32_t));
        out += length;
        out = WriteDraw(out, draw, terminal[0], terminal[1]);
        cursor = terminal + 2;
    }
    memcpy(out, cursor, (original + count - cursor) * sizeof(uint32_t));
    return count + ExtraWords;
}
} // namespace GpBDrawPackets
