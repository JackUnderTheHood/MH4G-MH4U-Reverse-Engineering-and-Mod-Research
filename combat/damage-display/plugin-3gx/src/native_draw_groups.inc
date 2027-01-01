// These are complete scalar runs emitted by the native vertex dispatcher.
// The caller has read the first header and stops at the saved-list boundary.
inline __attribute__((always_inline)) unsigned NativeDrawGroups(const volatile u32 *p, unsigned available) {
    if (available < 12 || p[3] != 0xf025f) return 0;
    if (p[5] == 0xf0227) {
        if (available >= 14 && p[7] == 0x30253 && p[9] == 0xf0228 && p[11] == 0xf022a &&
            p[13] == 0x10245 && p[15] == 0xf022e && p[17] == 0x10245 && p[19] == 0xf0231 &&
            p[21] == 0x8025e && p[23] == 0x8025e && p[25] == 0x10253 && p[27] == 0xf0111) return 14;
    } else if (p[5] == 0x30253 && p[7] == 0xf0227 && p[9] == 0xf0228 && p[11] == 0x10245 &&
               p[13] == 0xf022f && p[15] == 0x10245 && p[17] == 0xf0231 &&
               p[19] == 0x8025e && p[21] == 0x10253 && p[23] == 0xf0111) return 12;
    return 0;
}

inline void RememberDrawGroup(SavedSuffix &saved, u32 offset) {
    if (saved.count < SparseSavedGroups) {
        savedGroups[saved.count] = static_cast<u16>(offset / 2);
    } else if (saved.count < SavedGroupLimit) {
        if (saved.count == SparseSavedGroups) {
            const u32 first = 2u * savedGroups[0];
            // The recorder visits each aligned group once in increasing order.
            if (2u * savedGroups[SparseSavedGroups-1] == first+2*(SparseSavedGroups-1)) {
                saved.contiguousStart = first;
            } else {
                std::memset(savedGroupBits,0,sizeof(savedGroupBits));
                for (u16 entry : savedGroups) MarkSavedGroup(2u * entry);
            }
        }
        if (saved.contiguousStart != UINT32_MAX && offset != saved.contiguousStart+2*saved.count) {
            const u32 first = saved.contiguousStart / 2, last = first + saved.count - 1;
            std::memset(savedGroupBits,0,sizeof(savedGroupBits));
            std::memset(savedGroupBits+first/32,0xff,(last/32-first/32+1)*sizeof(u32));
            savedGroupBits[first/32] &= UINT32_MAX << (first%32);
            savedGroupBits[last/32] &= UINT32_MAX >> (31-last%32);
            saved.contiguousStart = UINT32_MAX;
        }
        if (saved.contiguousStart == UINT32_MAX) MarkSavedGroup(offset);
    }
    ++saved.count;
}

inline __attribute__((always_inline)) bool ApplyNativeDraw(unsigned groups, const volatile u32 *p, u32 word,
        Register *regs, u32 slots, u32 follow, u32 &references, ListScan &scan, SavedSuffix *saved, u32 relative) {
    const bool indexed = groups == 12;
    const u32 indexWord = indexed ? 6 : 4, drawWord = indexed ? 12 : 14;
    auto &masked = regs[0x29];
    masked.value = (masked.value & ~0xff00u) | (p[0] & 0xff00u);
    masked.known |= 0xff00u;
    regs[0x27] = {p[indexWord], UINT32_MAX};
    regs[0x28] = {p[8], UINT32_MAX};
    if (!indexed) regs[0x2a] = {p[10], UINT32_MAX};
    scan.at.word = word + drawWord + 1;
    scan.at.reg = indexed ? 0x22f : 0x22e;
    if (saved) {
        RememberDrawGroup(*saved, relative);
        RememberDrawGroup(*saved, relative + indexWord);
        RememberDrawGroup(*saved, relative + 8);
        if (!indexed) RememberDrawGroup(*saved, relative + 10);
    }
    if (!ReadDraw(regs,indexed,slots,follow,references,scan)) return false;
    if (saved) RememberDrawGroup(*saved, relative + drawWord);
    return true;
}
