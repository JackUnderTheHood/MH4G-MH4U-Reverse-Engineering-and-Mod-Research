#pragma once
#include <stdint.h>

namespace DamageDisplay {

constexpr unsigned FrameBackingCount = 6;
constexpr unsigned FullFrameGlyphs = 640;
constexpr unsigned CompactFrameGlyphs = 120; // Twelve five-digit numbers, including their outlines.
constexpr unsigned BytesPerGlyph = 80;

#ifdef GX_ALL_BACKING_SOURCES
constexpr unsigned FullFrameBackingCount = 3;
constexpr unsigned ReserveFullBacking = FrameBackingCount - 1;
constexpr unsigned FrameSelectionOrder[FrameBackingCount] = {2, 3, 4, 0, 1, ReserveFullBacking};
#else
constexpr unsigned FullFrameBackingCount = 2;
#endif

constexpr bool IsFullFrameBacking(unsigned slot) {
#ifdef GX_ALL_BACKING_SOURCES
    return slot < 2 || slot == ReserveFullBacking;
#else
    return slot < FullFrameBackingCount;
#endif
}

constexpr unsigned FrameGlyphCapacity(unsigned slot) {
    return IsFullFrameBacking(slot) ? FullFrameGlyphs : CompactFrameGlyphs;
}

constexpr unsigned FrameVertexBytes(unsigned slot) {
    return BytesPerGlyph * FrameGlyphCapacity(slot);
}

inline unsigned NumberGlyphs(uint32_t amount) {
    if (amount < 10) return 2;
    if (amount < 100) return 4;
    if (amount < 1000) return 6;
    if (amount < 10000) return 8;
    return 10;
}

}
