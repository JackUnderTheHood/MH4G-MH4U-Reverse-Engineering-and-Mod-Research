#pragma once
#include <stdint.h>

namespace DamageDisplay {

// The upper transfer has already closed the preceding ordinary GX list.
// Emit into the selected node's next ordinary list so GSP receives a linear VA.
struct DetachedArena {
    uint32_t start, bodyBytes, sealedBytes;

    static bool Reserve(uint32_t base, uint32_t capacity, uint32_t used, uint32_t sealed,
                        uint32_t cursor, uint32_t limit, uint32_t body, DetachedArena &out) {
        if (base < 0x30000000u || base >= 0x38000000u || capacity > 0x38000000u - base ||
            !capacity || used != sealed || sealed > capacity || cursor != base + sealed ||
            ((base | cursor | limit | body) & 7) || limit < cursor || limit > base + capacity ||
            !body || body > 4096 - 32) return false;
        // D63A80 aligns the next ordinary record to 16 bytes and writes its terminal request.
        const uint32_t bytes = body + (((sealed + body) & 8) ? 24u : 32u);
        if (bytes > limit - cursor) return false;
        out = {cursor, body, bytes};
        return true;
    }
};
}
