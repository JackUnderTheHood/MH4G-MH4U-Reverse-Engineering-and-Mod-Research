#pragma once

namespace {

enum class RoomRefillResult : u32 {
    None, Applied, Owner, Arena, Entries, Budget, Mapping, Changed, Reservation, RoomCheck
};

struct RoomRefillTrace {
    u32 checks, applied;
    RoomRefillResult result;
    u32 stamp, localBytes, arenaUsed, arenaLimit;
};

u32 Word(u32 address);
bool Mapped(u32 address, u32 bytes, u32 permissions, u32 *detail);

RoomRefillResult RefillCommandRoom(u32 renderer, u32 stamp, u32 cursor, u32 end,
                                  RoomRefillTrace &trace) {
    constexpr u32 driverSlot = 0x01037c38, rendererOffset = 0xa0;
    constexpr u32 frameStamp = 0x6b90, arenaBase = 0x6b98, arenaUsed = 0x6b9c, arenaLimit = 0x6ba0;
    constexpr u32 entryBase = 0x6bb0, entryCount = 0x6bbc, driverExtent = 0x8ab4;
    constexpr u32 nativeReserve = 0x00bde85c, nativeChunk = 0x1000, flushCutoff = 0x8000;
    constexpr u32 heapBegin = 0x08000000, heapEnd = 0x38000000;

    // The caller has passed the exact upper-camera stack check in native123_tail.
    const u32 driver = Word(driverSlot);
    if (!stamp || driver < heapBegin || driver > heapEnd - driverExtent ||
        renderer != driver + rendererOffset ||
        !Mapped(driver + frameStamp, entryCount + 4 - frameStamp, MEMPERM_READWRITE, nullptr) ||
        Word(driver + frameStamp) != stamp)
        return RoomRefillResult::Owner;

    const u32 base = Word(driver + arenaBase), used = Word(driver + arenaUsed);
    const u32 limit = Word(driver + arenaLimit);
    trace.arenaUsed = used;
    trace.arenaLimit = limit;
    // Only abandon the end of the current native window when it belongs to
    // this arena's live allocation frontier. Existing packets keep their addresses.
    if (base < heapBegin || base >= heapEnd || limit > heapEnd - base ||
        !used || used > limit || ((base | used | limit) & 15) ||
        cursor < base || end != base + used || cursor > end ||
        (base < driver + driverExtent && driver < base + limit))
        return RoomRefillResult::Arena;

    const u32 entries = Word(renderer + 0x34), written = Word(renderer + 0x38);
    const u32 boundary = Word(renderer + 0x3c), half = Word(renderer + 0x40);
    const u32 total = Word(driver + entryCount);
    if (entries < heapBegin || entries >= heapEnd || (entries & 7) ||
        entries != Word(driver + entryBase) || half != total / 2 ||
        half > (heapEnd - entries) / 16 || Word(renderer + 0x44) != entries + half * 8 ||
        boundary > half || written > boundary || boundary - written < 2 ||
        (base < entries + half * 16 && entries < base + limit))
        return RoomRefillResult::Entries;

    // Leave one stock chunk available. Preserve the native BDBD64 flush
    // branch when this reservation alone would push the cursor over its cutoff.
    if (limit - used < 2 * nativeChunk || (used <= flushCutoff && flushCutoff - used < nativeChunk))
        return RoomRefillResult::Budget;
    if (!Mapped(base, limit, MEMPERM_READWRITE, nullptr) ||
        !Mapped(entries + written * 8, 16, MEMPERM_READWRITE, nullptr))
        return RoomRefillResult::Mapping;

    const auto current = [&]() {
        return Word(driverSlot) == driver && Word(driver + frameStamp) == stamp &&
               Word(driver + arenaBase) == base && Word(driver + arenaLimit) == limit &&
               Word(renderer + 0x14) == cursor && Word(renderer + 0x18) == end &&
               Word(driver + entryBase) == entries && Word(driver + entryCount) == total &&
               Word(renderer + 0x34) == entries && Word(renderer + 0x38) == written &&
               Word(renderer + 0x3c) == boundary && Word(renderer + 0x40) == half &&
               Word(renderer + 0x44) == entries + half * 8;
    };
    if (!current() || Word(driver + arenaUsed) != used) return RoomRefillResult::Changed;

    // 5C7C6C normally calls this allocator, then publishes the renderer window.
    // Keep the original window intact if the reserve is short or unexpected.
    u32 actual = 0;
    using Reserve = u32 (*)(u32, u32, u32 *);
    const u32 start = reinterpret_cast<Reserve>(nativeReserve)(driver, nativeChunk, &actual);
    if (start != end || actual != nativeChunk ||
        !current() || Word(driver + arenaUsed) != used + nativeChunk)
        return RoomRefillResult::Reservation;
    *reinterpret_cast<volatile u32 *>(renderer + 0x14) = start;
    *reinterpret_cast<volatile u32 *>(renderer + 0x18) = start + actual;
    return RoomRefillResult::Applied;
}

}
