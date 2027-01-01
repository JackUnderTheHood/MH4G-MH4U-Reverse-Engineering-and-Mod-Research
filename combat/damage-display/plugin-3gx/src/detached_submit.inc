// Private worker entry, called at the serialized upper-transfer boundary.
// The producer owns the restored material body until this synchronous copy returns.
// 0 declines before mutation, 1 commits, 2 quarantines an attempted generation.
extern "C" unsigned AppendDetachedDigits(unsigned slot, u32 generation, const u32 *body, u32 bytes,
                                        const u32 *transfer) {
    const Lock lock(stateLock);
    if (slot >= SlotCount || !generation || detachedGenerations[slot] != generation ||
        detachedLeases[slot].generation || (reinterpret_cast<u32>(body) & 7) ||
        !Readable(reinterpret_cast<u32>(body),bytes,0x07000000) || !Readable(reinterpret_cast<u32>(transfer),28,0x07000000) ||
        transfer[0] != 3 || transfer[3] != 0x02000100 || transfer[4] != 0x019000f0 ||
        transfer[5] != 0x10 || transfer[6] || transfer[1] < 0x1f000000 ||
        transfer[1] > 0x1f600000 - 256*512*4 || transfer[2] < 0x1f000000 ||
        transfer[2] > 0x1f600000 - 240*400*4) return 0;
    const u32 bit = 1u << slot;
    if (!(tracked & bit) || DetachedIssueBlocked(slot) ||
        ((liveCopySlots | awaitingCopyGx | awaitingOwnerSlot |
          pendingReplacements | pendingDisposals | blocked | closed | unprovedScopes) & bit) ||
        !frame.root || !frame.reset ||
        frame.drained || frame.submitted || !disposalAttached.load(std::memory_order_acquire) ||
        Word(DriverSlot) != driver || CurrentMapChange() || (Word(Context + 0x10) & 0xffffff00u) ||
        Byte(driver + 0x8a61) != 1 || captureWindow.renderer || copySlots) return 0;
    const u32 node = frame.node;
    DetachedBank banks[2];
    if (!DetachedBanks(banks) || Word(Context+0x9c) != node || Word(Context+0xa0) != node ||
        !RegistryNode(node, frame.handle) || Word(node+0x24) || Word(node+0x28) || Word(node+0x34) ||
        Byte(node+0x3d)) return 0;
    const u32 table = Word(node+0x18), ordinal = Word(node+0x20);
    if (!ordinal || ordinal >= Limit-1 || ordinal+2 > Word(node+0x1c)) return 0;
    DamageDisplay::DetachedArena arena{};
    const u32 cursorPort = 0x01038e18;
    if (!DamageDisplay::DetachedArena::Reserve(Word(node+4), Word(node+8), Word(node+12), Word(node+20),
            Word(cursorPort), Word(cursorPort+4), bytes, arena) ||
        !DetachedRoomUnreferenced(banks,arena.start,arena.start+arena.sealedBytes) ||
        !DetachedSavedBankClear(slot,banks)) return 0;
    const u32 record = table + 28*ordinal;
    for (unsigned i = 0; i < 14; ++i) if (Word(record+4*i)) return 0;
    // The last ordinary record must end exactly where this owner starts.
    const u32 prior = record - 28;
    if (Word(prior) != 1 || Word(prior+12) || Word(prior+4) >= arena.start ||
        Word(prior+8) != arena.start-Word(prior+4)) return 0;
    const u32 src = reinterpret_cast<u32>(body);
    DetachedBank current[2];
    if ((src < arena.start+arena.sealedBytes && arena.start < src+bytes) || Word(driver+0x6b90) != frame.stamp ||
        !DetachedBanks(current) || std::memcmp(banks,current,sizeof(banks))) return 0;
    auto &lease = detachedLeases[slot];
    lease.generation = generation;
    detachedLeasedSlots |= bit;
    lease.original = {frame.stamp, node, ordinal, arena.start, arena.sealedBytes};
    std::memcpy(lease.banks, banks, sizeof(banks));
    // The copy branch advances the ordinary cursor; the native finalizer owns
    // padding, the IRQ and byte accounting exactly as for a game-built list.
    reinterpret_cast<void(*)(const u32 *,u32,u32)>(0xd61e7c)(body, bytes, 1);
    reinterpret_cast<void(*)()>(0xd63a80)();
    if (Word(node+0x20) != ordinal+1 || Word(cursorPort) != arena.start+arena.sealedBytes ||
        Word(record) != 1 || Word(record+4) != arena.start || Word(record+8) != arena.sealedBytes ||
        Word(record+12) || Word(record+16) || Word(record+20) || Word(record+24) ||
        Word(node+12) != Word(node+20) || Word(cursorPort)-Word(node+4) != Word(node+20) ||
        Word(cursorPort) < 8 || Word(Word(cursorPort)-8) != 0x12345678 ||
        Word(Word(cursorPort)-4) != 0x000f0010 || !SameDetachedBanks(lease)) {
        lease.unresolved = true;
        return 2;
    }
    lease.digest = Digest(arena.start, arena.sealedBytes);
    return 1;
}
