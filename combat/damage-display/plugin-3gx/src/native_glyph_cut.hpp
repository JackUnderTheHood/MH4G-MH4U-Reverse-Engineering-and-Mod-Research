#pragma once
#include <stdint.h>

namespace DamageDisplay {
// The native tag-zero worker has already selected shader, samplers, textures
// and vertex input when it reaches BE0B28. BE0C70 follows its 30-word draw.
// Keep the cut in original submission order so both adjacent draws retain
// their actual incoming GPU state.
struct NativeGlyphCut {
    uint32_t prefixBytes, drawBytes, suffixBytes;

    static bool ReadBody(const uint32_t *list, uint32_t bytes, uint32_t offset,
                     uint32_t tag, uint32_t first, uint32_t count, uint32_t capacity,
                     NativeGlyphCut &out) {
        static constexpr uint32_t headers[] = {
            0x2025e,0x20229,0xf025f,0xf0227,0x30253,0xf0228,0xf022a,0x10245,
            0xf022e,0x10245,0xf0231,0x8025e,0x8025e,0x10253,0xf0111
        };
        constexpr uint32_t draw = sizeof(headers)*2;
        if (!list || (reinterpret_cast<uintptr_t>(list) & 7) ||
            ((offset | bytes) & 7) || bytes > 0x40000 ||
            !offset || bytes < draw || offset > bytes-draw ||
            (tag >> 24) != 0x30 || !count || capacity > 640 || first > capacity ||
            count > capacity-first) return false;
        const auto *tail = list+offset/4;
        const uint32_t value[] = {0x300,0,1,tail[6],1,count,first,0,1,1,1,0,0,0,1};
        if (tail[6] != 0x80000000 && tail[6] != 0x80000010) return false;
        for (unsigned i=0; i<sizeof(headers)/sizeof(*headers); ++i)
            if (tail[2*i] != value[i] || tail[2*i+1] != headers[i]) return false;
        out = {offset, draw, bytes-offset-draw};
        return true;
    }
};
}
