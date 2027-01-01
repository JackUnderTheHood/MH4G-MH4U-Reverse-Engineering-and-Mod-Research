// Offline experiment for detached GX admission. A false result requires the full decoder.
#include "detached_gx_range.hpp"

namespace {
using u32 = uint32_t;
constexpr u32 MaxOffset = 0x20000;
constexpr u32 MaxStride = 80;
constexpr u32 MaxCount = 0x4000;
constexpr u32 MaxFirst = 0xc000;
constexpr u32 MaxIndexOffset = 0x200000;
// A 16-bit index or the largest allowed nonindexed draw ends inside this extent.
constexpr u32 Reach = MaxOffset + 65535 * MaxStride + 256;
static_assert(MaxFirst + MaxCount - 1 == 65535 && MaxIndexOffset + 2 * MaxCount <= Reach, "range bound");
constexpr u32 LocationsAndConfigs = 0x00ffffff;
constexpr u32 Base = 1u << 24, Count = 1u << 25, First = 1u << 26, Index = 1u << 27;
using Bounds = DetachedBounds;

#ifdef GX_NATIVE_DRAW_GROUPS
constexpr u32 DirectDraw[] = {0x2025e,0x20229,0xf025f,0xf0227,0x30253,0xf0228,0xf022a,0x10245,
                              0xf022e,0x10245,0xf0231,0x8025e,0x8025e,0x10253,0xf0111};
constexpr u32 IndexedDraw[] = {0x2025e,0x20229,0xf025f,0x30253,0xf0227,0xf0228,0x10245,
                               0xf022f,0x10245,0xf0231,0x8025e,0x8025e,0xf0111};

template<unsigned Size>
bool NativeDraw(const u32 *data, const u32 *end, const u32 (&headers)[Size], Bounds &b) {
    if (static_cast<u32>(end - data) < 2 * Size) return false;
    // The first header has already been checked. Validate every remaining header,
    // including the cleanup, before applying the combined input-state transfer.
#pragma GCC unroll 16
    for (unsigned i = 1; i < Size; ++i)
        if (data[2*i+1] != headers[i]) return false;
    const bool indexed = Size == sizeof(IndexedDraw) / sizeof(u32);
    const u32 count = data[10];
    if ((b.known & (Base | LocationsAndConfigs)) != (Base | LocationsAndConfigs) ||
        !count || count > MaxCount || (data[indexed ? 8 : 6] & 0xfffffff) > MaxIndexOffset ||
        (!indexed && data[12] > MaxFirst)) return false;
    b.known |= Count | Index | (indexed ? 0 : First);
    return true;
}
#endif

bool Parameter(Bounds &b, u32 reg, u32 value, u32 mask) {
    if (reg == 0x22e || reg == 0x22f) {
        const u32 required = LocationsAndConfigs | Base | Count | (reg == 0x22e ? First : Index);
        return (b.known & required) == required;
    }
    if (reg == 0x23c || reg == 0x23d) return false;
    if (!mask) return true;
    if (reg >= 0x203 && reg <= 0x226) {
        const u32 n = reg - 0x203;
        if (n % 3 == 1) return true; // Attribute permutation within the conservative 256-byte fetch.
        if (mask != 15) return false;
        if (n % 3 == 0) {
            if ((value & 0xfffffff) > MaxOffset) return false;
            b.known |= 1u << (n / 3);
        } else {
            if ((value >> 28) > 12 || ((value >> 16) & 255) > MaxStride) return false;
            // The glyph's compact binding owns loader zero. The last-list material
            // reconstruction relies only on the other eleven staying disabled.
            if (n >= 3 && (value >> 28)) return false;
            b.known |= 1u << (12 + n / 3);
        }
    } else if (reg == 0x200) {
        if (mask != 15) return false;
        const u32 address = ((value >> 1) & 0xfffffff) << 4;
        if (address < 0x18000000 || address >= 0x28000000) return false;
        if (address < b.end && address + Reach > b.begin) return false;
        b.known |= Base;
    } else if (reg == 0x227) {
        if (mask != 15 || (value & 0xfffffff) > MaxIndexOffset) return false;
        b.known |= Index;
    } else if (reg == 0x228) {
        if (mask != 15 || !value || value > MaxCount) return false;
        b.known |= Count;
    } else if (reg == 0x22a) {
        if (mask != 15 || value > MaxFirst) return false;
        b.known |= First;
    }
    return true;
}

#ifdef GX_EARLY_SAVED_DENIAL
template<bool PrefixOnly = false>
#endif
bool CheckGroups(Bounds &local, const u32 *data, const u32 *end) {
    while (data != end) {
        const u32 header = data[1], first = header & 0xffff;
#ifdef GX_NATIVE_DRAW_GROUPS
        if (header == DirectDraw[0]) {
            if (NativeDraw(data, end, DirectDraw, local)) {
                data += 2 * (sizeof(DirectDraw) / sizeof(u32));
                continue;
            }
            if (NativeDraw(data, end, IndexedDraw, local)) {
                data += 2 * (sizeof(IndexedDraw) / sizeof(u32));
                continue;
            }
        }
        if ((header & 0x7ff00000) == 0) {
            if (first >= 0x300 || first == 0x10) return false;
            if (first >= 0x200 && first <= 0x23d &&
                !Parameter(local, first, data[0], (header >> 16) & 15)) return false;
            data += 2;
            continue;
        }
#endif
        const u32 extra = (header >> 20) & 0x7ff;
        const u32 words = 2 + extra + (extra & 1);
        if (words > static_cast<u32>(end - data)) {
#ifdef GX_EARLY_SAVED_DENIAL
            return PrefixOnly; // An incomplete probe group gives no rejection.
#else
            return false;
#endif
        }
        const u32 last = first + ((header >> 31) ? extra : 0);
        if (last >= 0x300 || (first <= 0x10 && last >= 0x10)) return false;
        if (first <= 0x23d && last >= 0x200) {
            const u32 mask = (header >> 16) & 15;
            for (u32 i = 0; i <= extra; ++i) {
                const u32 reg = first + ((header >> 31) ? i : 0);
                if (!Parameter(local, reg, data[i ? i + 1 : 0], mask)) return false;
            }
        }
        data += words;
    }
    return true;
}
}

#ifdef GX_EARLY_SAVED_DENIAL
// The caller supplies a bounded private copy from a longer saved list. Only
// a failure in a complete group is conclusive. Success cannot admit a lease.
bool RejectDetachedPrefix(DetachedBounds limits, const uint32_t *copy) {
    return !CheckGroups<true>(limits, copy, copy + DetachedPrefixBytes / sizeof(*copy));
}
#endif

extern "C" bool CheckDetachedBackground(Bounds *state, const u32 *data, u32 bytes, u32 suffixBytes) {
    if (!state || !data || (reinterpret_cast<uintptr_t>(data) & 7) || ((bytes | suffixBytes) & 7) ||
        bytes < 16 || bytes > 0x40000 || reinterpret_cast<uintptr_t>(data) > UINT32_MAX - bytes ||
        state->charged > 0x80000 - bytes ||
        !state->begin || state->begin >= state->end) return false;
    const u32 *end = data + bytes / 4;
    if (end[-2] != 0x12345678 || end[-1] != 0x000f0010) return false;
    Bounds local = *state;
    if (suffixBytes) {
        if (suffixBytes < 16 || suffixBytes >= bytes) return false;
        const u32 *split = end - suffixBytes / 4;
        if (!CheckGroups(local, data, split)) return false;
        data = split;
    }
    if (!CheckGroups(local, data, end - 2)) return false;
    local.charged += bytes;
    *state = local;
    return true;
}

extern "C" bool ChargeDetachedList(Bounds *state, u32 bytes) {
    if (!state || (bytes & 7) || bytes < 16 || bytes > 0x40000 || state->charged > 0x80000 - bytes) return false;
    state->charged += bytes;
    return true;
}

#ifdef GX_SAVED_SOURCE
// The offline linker provides the exact v0.0.96 copy/fingerprint and byte-match
// routines. A caller serializes this one source within one node admission.
extern "C" uint32_t CopyDetachedSource(uint32_t address, uint32_t bytes);
extern "C" uint32_t *DetachedSourceWords();
extern "C" bool MatchDetachedSource(const uint32_t *snapshot, uint32_t address, uint32_t bytes, uint32_t &digest);
namespace {
struct SourceReceipt {
    u32 stamp, node, parent, begin, end, address, bytes, offset;
};
SourceReceipt saved{};
}

extern "C" bool RememberDetachedSource(Bounds *b, const u32 *data, u32 bytes, u32 suffix) {
    saved.stamp = 0;
    if (!b || !b->stamp || !b->node || !data || (reinterpret_cast<uintptr_t>(data) & 7) ||
        ((bytes | suffix) & 7) || suffix < 16 || suffix >= bytes || bytes > 0x40000 ||
        reinterpret_cast<uintptr_t>(data) > UINT32_MAX - bytes || b->charged > 0x80000 - bytes) return false;
    const u32 address = reinterpret_cast<uintptr_t>(data);
    const u32 hash = CopyDetachedSource(address, bytes);
    if (!CheckDetachedBackground(b, DetachedSourceWords(), bytes, suffix)) return false;
    const u32 offset = bytes - suffix;
    saved = {b->stamp, b->node, b->ordinal, b->begin, b->end, address + offset, suffix, offset};
    b->digest = hash;
    return true;
}

extern "C" bool CheckDetachedSuffix(Bounds *b, const u32 *data, u32 bytes) {
    if (!b || !saved.stamp || saved.stamp != b->stamp || saved.node != b->node || saved.parent >= b->ordinal ||
        saved.begin != b->begin || saved.end != b->end || saved.bytes != bytes ||
        saved.address != reinterpret_cast<uintptr_t>(data) || b->charged > 0x80000 ||
        b->known != (LocationsAndConfigs | Base | Count | First | Index)) return false;
    u32 hash;
    if (!MatchDetachedSource(DetachedSourceWords() + saved.offset / 4, saved.address, bytes, hash)) return false;
    // Every tracked write in the source preserved the same conservative domain.
    // A fully bounded incoming state stays bounded even when individual register values differ.
    saved.stamp = 0;
    b->digest = hash;
    return true;
}
#endif
