#pragma once
#include <stdint.h>

struct DetachedBounds {
    uint32_t begin, end, known, charged, stamp, node, ordinal, digest;
};

extern "C" bool CheckDetachedBackground(DetachedBounds *state, const uint32_t *data,
                                        uint32_t bytes, uint32_t suffixBytes);

#ifdef GX_EARLY_SAVED_DENIAL
constexpr unsigned DetachedPrefixBytes = 2048;
bool RejectDetachedPrefix(DetachedBounds limits, const uint32_t *copy);
#endif
