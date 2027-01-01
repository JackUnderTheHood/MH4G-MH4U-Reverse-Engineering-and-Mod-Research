#pragma once

#include "gp_fragment_override_v043.hpp"

namespace GpFragmentOverrideV044 {

constexpr uint32_t TargetWords = GpFragmentOverride::TargetWords;
constexpr uint32_t BlockWords = GpFragmentOverride::BlockWords + 2;
constexpr uint32_t InsertWords = BlockWords * 2;
static_assert(BlockWords == 2 + 130 + 130 + 10, "fragment block layout changed");

using Result = GpFragmentOverride::Result;
constexpr uint32_t None = GpFragmentOverride::None;
constexpr uint32_t InvalidRange = GpFragmentOverride::InvalidRange;
constexpr uint32_t NoCapacity = GpFragmentOverride::NoCapacity;
constexpr uint32_t WrongSignature = GpFragmentOverride::WrongSignature;

inline uint32_t EmitBlock(uint32_t *out, bool mhxx) {
    uint32_t cursor = 0;
    out[cursor++] = 0x00000300u;
    out[cursor++] = 0x000F01C5u;
    for (uint32_t chunk = 0; chunk < 2; ++chunk) {
        const uint32_t first = chunk * 128;
        out[cursor++] = mhxx ? GpFragmentOverride::MhxxLut[first] : 0x00000FFFu;
        out[cursor++] = 0x07FF01C8u;
        for (uint32_t index = 1; index < 128; ++index)
            out[cursor++] = mhxx ? GpFragmentOverride::MhxxLut[first + index] : 0x00000FFFu;
        out[cursor++] = 0;
    }
    const uint32_t values[5] = {
        mhxx ? 0xFFE5E5E5u : 0xFFFDFDFDu,
        mhxx ? 0x00000001u : 0x00010001u,
        mhxx ? 0x006F594Bu : 0x00351B19u,
        mhxx ? 0x00FDBCDEu : 0x00F93D5Cu,
        mhxx ? 0x00000001u : 0x00000000u,
    };
    const uint32_t registers[5] = {0x0C3u, 0x0DAu, 0x0E1u, 0x0E8u, 0x0FCu};
    for (uint32_t index = 0; index < 5; ++index) {
        out[cursor++] = values[index];
        out[cursor++] = 0x000F0000u | registers[index];
    }
    return cursor;
}

inline Result Apply(uint32_t *buffer, uint32_t cursor, uint32_t capacity, uint32_t target) {
    Result result;
    result.old_cursor = cursor;
    result.old_target = target;
    if (!buffer || cursor > capacity || target > cursor || TargetWords > cursor - target) {
        result.reject = InvalidRange;
        return result;
    }
    if (InsertWords > capacity - cursor) {
        result.reject = NoCapacity;
        return result;
    }
    if (buffer[target + 2] != 0x76760000u || buffer[target + 8] != 0x00000F51u ||
        buffer[target + 44] != 0x000000D1u || buffer[target + 59] != 0x000F0111u) {
        result.reject = WrongSignature;
        return result;
    }

    const uint32_t targetEnd = target + TargetWords;
    for (uint32_t index = cursor; index > targetEnd; --index)
        buffer[index + BlockWords - 1] = buffer[index - 1];
    EmitBlock(buffer + targetEnd, false);
    cursor += BlockWords;
    for (uint32_t index = cursor; index > target; --index)
        buffer[index + BlockWords - 1] = buffer[index - 1];
    EmitBlock(buffer + target, true);
    cursor += BlockWords;
    result.new_cursor = cursor;
    result.new_target = target + BlockWords;
    result.restore = result.new_target + TargetWords;
    return result;
}

} // namespace GpFragmentOverrideV044
