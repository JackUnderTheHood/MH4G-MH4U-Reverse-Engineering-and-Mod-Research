#pragma once

#include <stdint.h>

namespace GpFragmentOverride {

constexpr uint32_t TargetWords = 60;
constexpr uint32_t BlockWords = 270;
constexpr uint32_t InsertWords = BlockWords * 2;
static_assert(BlockWords == 2 + 130 + 130 + 8, "fragment block layout changed");

enum Reject : uint32_t {
    None = 0,
    InvalidRange = 1,
    NoCapacity = 2,
    WrongSignature = 4,
};

struct Result {
    uint32_t reject = None;
    uint32_t old_cursor = 0;
    uint32_t new_cursor = 0;
    uint32_t old_target = 0;
    uint32_t new_target = 0;
    uint32_t restore = 0;
};

constexpr uint32_t MhxxLut[256] = {
    0x00827FFFu, 0x00826FB1u, 0x00826F64u, 0x00825F17u, 0x00824ECCu, 0x00824E83u, 0x00823E3Au, 0x00823DF3u,
    0x00822DACu, 0x00822D67u, 0x00821D23u, 0x00820CE0u, 0x00820C9Eu, 0x0081FC5Du, 0x0081FC1Eu, 0x0081EBDFu,
    0x0081EBA1u, 0x0081DB64u, 0x0081DB29u, 0x0081CAEEu, 0x0081CAB4u, 0x0081BA7Cu, 0x0081BA44u, 0x0081AA0Du,
    0x0081A9D7u, 0x0081A9A2u, 0x0081996Eu, 0x0081993Bu, 0x00818909u, 0x008188D7u, 0x008178A7u, 0x00817877u,
    0x00817848u, 0x0081681Au, 0x008167EDu, 0x008157C1u, 0x00815795u, 0x0081576Au, 0x00814740u, 0x00814717u,
    0x008136EFu, 0x008136C7u, 0x008136A0u, 0x00812679u, 0x00812654u, 0x0081262Fu, 0x0081160Bu, 0x008115E7u,
    0x008115C4u, 0x008105A2u, 0x00810581u, 0x00810560u, 0x0080F53Fu, 0x0080F520u, 0x0080F501u, 0x0080E4E2u,
    0x0080E4C5u, 0x0080E4A7u, 0x0080E48Bu, 0x0080D46Fu, 0x0080D453u, 0x0080D438u, 0x0080C41Eu, 0x0080C404u,
    0x0080C3EBu, 0x0080C3D2u, 0x0080B3BAu, 0x0080B3A2u, 0x0080B38Bu, 0x0080B374u, 0x0080A35Du, 0x0080A348u,
    0x0080A332u, 0x0080A31Du, 0x0080A309u, 0x008092F5u, 0x008092E1u, 0x008092CEu, 0x008092BBu, 0x008082A9u,
    0x00808297u, 0x00808286u, 0x00808275u, 0x00808264u, 0x00807254u, 0x00807244u, 0x00807234u, 0x00807225u,
    0x00807216u, 0x00807208u, 0x008061F9u, 0x008061EBu, 0x008061DEu, 0x008061D1u, 0x008061C4u, 0x008061B7u,
    0x008051ABu, 0x0080519Fu, 0x00805194u, 0x00805188u, 0x0080517Du, 0x00805172u, 0x00805168u, 0x0080415Eu,
    0x00804154u, 0x0080414Au, 0x00804141u, 0x00804137u, 0x0080412Eu, 0x00804126u, 0x0080411Du, 0x00804115u,
    0x0080310Du, 0x00803105u, 0x008030FDu, 0x008030F6u, 0x008030EFu, 0x008030E8u, 0x008030E1u, 0x008030DAu,
    0x008030D4u, 0x008030CEu, 0x008020C8u, 0x008020C2u, 0x008020BCu, 0x008020B7u, 0x008020B1u, 0x008020ACu,
    0x008020A7u, 0x008020A2u, 0x0080209Eu, 0x00802099u, 0x00802095u, 0x00802090u, 0x0080208Cu, 0x00801088u,
    0x00801084u, 0x00801080u, 0x0080107Du, 0x00801079u, 0x00801076u, 0x00801073u, 0x0080106Fu, 0x0080106Cu,
    0x00801069u, 0x00801067u, 0x00801064u, 0x00801061u, 0x0080105Fu, 0x0080105Cu, 0x0080105Au, 0x00801058u,
    0x00801055u, 0x00801053u, 0x00800051u, 0x0080004Fu, 0x0080004Du, 0x0080004Cu, 0x0080004Au, 0x00800048u,
    0x00800047u, 0x00800045u, 0x00800044u, 0x00800042u, 0x00800041u, 0x0080003Fu, 0x0080003Eu, 0x0080003Du,
    0x0080003Cu, 0x0080003Bu, 0x0080003Au, 0x00800039u, 0x00800038u, 0x00800037u, 0x00800036u, 0x00800035u,
    0x00800035u, 0x00800034u, 0x00800033u, 0x00800032u, 0x00800032u, 0x00800031u, 0x00800031u, 0x00800030u,
    0x00800030u, 0x0080002Fu, 0x0080002Fu, 0x0080002Eu, 0x0080002Eu, 0x0080002Du, 0x0080002Du, 0x0080002Du,
    0x0080002Cu, 0x0080002Cu, 0x0080002Cu, 0x0080002Cu, 0x0080002Bu, 0x0080002Bu, 0x0080002Bu, 0x0080002Bu,
    0x0080002Au, 0x0080002Au, 0x0080002Au, 0x0080002Au, 0x0080002Au, 0x0080002Au, 0x0080002Au, 0x0080002Au,
    0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u,
    0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u,
    0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800029u, 0x00800028u,
    0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u,
    0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u,
    0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00800028u, 0x00000028u, 0x00000028u, 0x00000028u,
};

inline uint32_t EmitBlock(uint32_t *out, bool mhxx) {
    uint32_t cursor = 0;
    out[cursor++] = 0x00000300u;
    out[cursor++] = 0x000F01C5u;
    for (uint32_t chunk = 0; chunk < 2; ++chunk) {
        const uint32_t first = chunk * 128;
        out[cursor++] = mhxx ? MhxxLut[first] : 0x00000FFFu;
        out[cursor++] = 0x07FF01C8u;
        for (uint32_t index = 1; index < 128; ++index)
            out[cursor++] = mhxx ? MhxxLut[first + index] : 0x00000FFFu;
        out[cursor++] = 0;
    }
    const uint32_t values[4] = {
        mhxx ? 0xFFE5E5E5u : 0xFFFDFDFDu,
        mhxx ? 0x00000001u : 0x00010001u,
        mhxx ? 0x006F594Bu : 0x00351B19u,
        mhxx ? 0x00FDBCDEu : 0x00F93D5Cu,
    };
    const uint32_t registers[4] = {0x0C3u, 0x0DAu, 0x0E1u, 0x0E8u};
    for (uint32_t index = 0; index < 4; ++index) {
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

} // namespace GpFragmentOverride
