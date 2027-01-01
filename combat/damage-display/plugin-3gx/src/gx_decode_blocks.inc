constexpr u32 CachedListBytes = 0x10000;
constexpr u32 DecodeBlockBytes = 0x1000;
constexpr u32 LoaderRegisters = 0x2b;

struct GxDecodeOwner {
    u32 driver, node, handle, table, capacity;
    u32 storage, storageBytes, mapStart, mapLength, mapDelta;
    u32 slots, follow;
    u32 operation[7];
    Span watched[SlotCount][2];
};

struct GxDecodeBlock {
    u32 begin, end, word, reg;
    Register entry[LoaderRegisters], exit[LoaderRegisters];
};

struct GxDecodeBank {
    GxDecodeOwner owner;
    u32 stamp, count;
    GxDecodeBlock blocks[CachedListBytes / DecodeBlockBytes];
};

// The third image is staging for the next capture. Only the native banks own history.
alignas(8) u32 gxDecodeImages[3][CachedListBytes / sizeof(u32)];
GxDecodeBank gxDecodeBanks[2];
u32 gxDecodeImageForBank[2] = {0, 1};
u32 gxDecodeStaging = 2;

inline bool SameLoaderState(const Register *a, const Register *b) {
    #pragma GCC unroll 4
    for (unsigned i = 0; i < LoaderRegisters; ++i) {
        if (a[i].value != b[i].value || a[i].known != b[i].known) return false;
    }
    return true;
}

__attribute__((noinline))
bool ReuseGxDecodeBlock(const GxDecodeBlock &block, const u32 *previous, u32 address,
                        u32 offset, u32 bytes, Register *regs, ListScan &scan) {
    if (block.begin != offset || block.end <= offset || block.end >= bytes ||
        !SameLoaderState(block.entry, regs) ||
        !SameGxSnapshot(previous + offset / sizeof(u32), address + offset, block.end - offset)) return false;
    std::memcpy(regs, block.exit, sizeof(block.exit));
    if (block.word != UINT32_MAX) {
        scan.at.word = block.word;
        scan.at.reg = block.reg;
    }
    return true;
}

struct GxDecodeWalk {
    GxDecodeBank &bank;
    const u32 *previous;
    u32 priorCount;
    GxDecodeBlock *pending = nullptr;

    GxDecodeWalk(GxDecodeBank &target, const u32 *raw, u32 valid)
        : bank(target), previous(raw), priorCount(valid) {}

    // Boundaries come from completed groups. The finalizer always runs through ReadList.
    __attribute__((noinline))
    bool Advance(u32 address, u32 cursor, u32 end, Register *regs, u32 references,
                 ListScan &scan, u32 &stop) {
        stop = end;
        if (references || scan.uncertain) return false;
        const u32 offset = cursor - address;
        if (pending) {
            pending->end = offset;
            pending->word = scan.at.word >= pending->begin / 4 && scan.at.word < offset / 4
                ? scan.at.word : UINT32_MAX;
            pending->reg = scan.at.reg;
            std::memcpy(pending->exit, regs, sizeof(pending->exit));
            ++bank.count;
            pending = nullptr;
        }
        if (end - cursor <= DecodeBlockBytes || bank.count == CachedListBytes / DecodeBlockBytes) return false;
        auto &block = bank.blocks[bank.count];
        if (bank.count < priorCount && ReuseGxDecodeBlock(block, previous, address, offset, end - address, regs, scan)) {
            ++bank.count;
            stop = address + block.end;
            return true;
        }
        block.begin = offset;
        std::memcpy(block.entry, regs, sizeof(block.entry));
        pending = &block;
        stop = cursor + DecodeBlockBytes;
        return false;
    }
};

GxDecodeOwner DecodeOwner(const Frame &batch, const Operation &op, u32 slots, u32 capacity,
                          u32 arena, u32 arenaBytes) {
    GxDecodeOwner owner{driver, batch.node, batch.handle, batch.table, capacity,
        arena, arenaBytes, mapStart, mapLength, mapDelta, slots, batch.follow, {}, {}};
    std::memcpy(owner.operation, op.fields, sizeof(owner.operation));
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!((slots | batch.follow) & (1u << i))) continue;
        std::memcpy(owner.watched[i], vertices[i], sizeof(owner.watched[i]));
    }
    return owner;
}
