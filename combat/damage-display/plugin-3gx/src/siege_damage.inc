bool readSiegeDamage = false;
bool readGreatDesertSiege = false;

bool NativeGreatDesertSiegeContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x00685684, 0xe5d60024) && NativeWord(0x006856ac, 0xe5801c8c) &&
           NativeWord(0x006856b4, 0xe5801c90) && NativeWord(0x009947c8, 0xe5911c90) &&
           NativeWord(0x00ae288c, 0xe5d2205a) && NativeWord(0x00ae2898, 0x15900a98) &&
           NativeWord(0x00ae28a8, 0x00f976b8) && NativeWord(0x00ce42e8, 0xe5801000) &&
           NativeWord(0x00ce42f8, 0x00e47c08);
}

uint32_t GreatDesertSiegeHunter(uint32_t shell, uint8_t subtype, uint32_t owner,
                               uint32_t victim, uint32_t state) {
    if (!readGreatDesertSiege || subtype < 2 || subtype > 4) return 0;
    uint32_t victimType = 0, quest = 0, stage = 0, slot = 0, manager = 0, local = 0, hunterState = 0;
    uint8_t model = 0, mode = 0, emitter = 0, hunterSlot = 0;
    // Resolve the local shooter through the same quest slot used by the native shell and player lookup.
    if (!WordObject(victim, 0xe28) || !WordObject(state, 0x1c0) ||
        !Process::Read32(victim, victimType) || victimType != 0x00e47c08 ||
        !Process::Read8(state + 0x1c0, model) || model != 46 ||
        !Process::Read32(0x00f976b8, quest) || !WordObject(quest, 0xc90) ||
        !Process::Read32(quest + 0xc8c, stage) || (stage & 0xff) != 6 ||
        !Process::Read8(quest + 0x5a, mode) || mode == 1 ||
        !Process::Read32(quest + 0xc90, slot) || slot >= 4 ||
        !Process::Read8(shell + 0x130, emitter) || emitter != slot ||
        !Process::Read32(0x00f98f08, manager) || !WordObject(manager, 0xaa4) ||
        !Process::Read32(manager + 0xa98 + slot * 4, local) || local != owner ||
        !WordObject(local, 0xe30) || !Process::Read32(local + 0xe30, hunterState) ||
        !WordObject(hunterState, 9) || !Process::Read8(hunterState + 9, hunterSlot) || hunterSlot != slot)
        return 0;
    return hunterState;
}

bool NativeSiegeContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x0064c8a4, 0xe5dc9009) && NativeWord(0x0064b668, 0xe5cd2004) &&
           NativeWord(0x00c5b574, 0xebf4e4a7) && NativeWord(0x00c5b594, 0xe5c40130) &&
           NativeWord(0x00c5b618, 0x00e4d628) && NativeWord(0x00c5b4b4, 0xebf4e4c9) &&
           NativeWord(0x00c5ac08, 0xebf4e6f4) && NativeWord(0x00c59e94, 0xebf4ea51) &&
           NativeWord(0x00c59ec0, 0xebf4ea46) && NativeWord(0x00c5a0d4, 0xebf4e9c1) &&
           NativeWord(0x00336498, 0xeb0c546e) && NativeWord(0x006a34e0, 0xebfea05c) &&
           NativeWord(0x00992d40, 0xe5d50138) && NativeWord(0x00992d50, 0x05950134) &&
           NativeWord(0x00992d80, 0x05845068) && NativeWord(0x00992e10, 0x05c4c07c);
}

bool ReadSiegeOwner(uint32_t source, uint32_t shell, uint8_t subtype,
                    uint32_t victim, uint32_t state, uint32_t &hunterState) {
    uint32_t attackFlags = 0, owner = 0, nativeOwner = 0;
    uint16_t power = 0;
    uint8_t ownerSelector = 0, ownerType = 0, parentOwner = 0, origin = 0;
    // The same object emits setup, collision and damaging packets at different points in its lifetime.
    if (subtype > 0x0b || subtype == 1 ||
        !Process::Read32(source + 0x3c, attackFlags) || attackFlags != 0x2001 ||
        !Process::Read16(source + 0x38, power) || !power || (power & 0x8000) ||
        !Process::Read8(source + 0x67, ownerSelector) ||
        !Process::Read8(source + 0x7c, origin) ||
        !Process::Read32(source + 0x68, owner) ||
        !Process::Read32(shell + 0x134, nativeOwner) ||
        !Process::Read8(shell + 0x138, ownerType) ||
        !Process::Read8(shell + 0x139, parentOwner)) return false;

    if (ownerType == 0 && parentOwner == 0 && origin == 0 && ownerSelector == 0 && owner == nativeOwner) {
        uint32_t hunter = 0;
        hunterState = LocalBombHunterState(shell, hunter);
        if (hunterState && owner == hunter) return true;
        hunterState = GreatDesertSiegeHunter(shell, subtype, owner, victim, state);
        return hunterState != 0;
    }

    // The two stage dispatchers can launch these packets with no player actor.
    return (subtype == 8 || subtype == 9) && ownerType == 3 && parentOwner == 3 &&
           origin == 2 && ownerSelector == 2 && owner == shell && !nativeOwner;
}

ObjectContact ReadMode8Contact(uint32_t source, uint32_t victim, uint32_t state) {
    uint32_t shell = 0, vtable = 0, identity = 0, target = 0, currentState = 0, hunterState = 0;
    uint8_t selector = 0, latch = 0;
    uint16_t nativeId = 0;
    if (!WordObject(source, 0x94) || !Process::Read8(source + 0x10, selector) || selector != 2 ||
        !Process::Read32(source + 0x0c, shell) || !WordObject(shell, 0x168) || shell + 0x168 != source ||
        !Process::Read32(shell, vtable) || !Process::Read32(shell + 0xfc, identity)) return {};

    const uint8_t type = identity >> 16, subtype = identity >> 8;
    if (readHunterBarrels && type == 3 && vtable == 0x00e4cdd8) {
        hunterState = HunterBarrelState(source, shell, subtype);
        if (!hunterState) return {};
    } else if (!readSiegeDamage || type != 0x16 || vtable != 0x00e4d628 ||
               !ReadSiegeOwner(source, shell, subtype, victim, state, hunterState)) return {};

    if (!WordObject(victim, 0xe28) || !WordObject(state, 0x4b0) ||
        !Process::Read32(victim + 0xe28, currentState) || currentState != state ||
        !Process::Read32(source + 0x90, target) || target != victim ||
        !Process::Read8(source + 0x94, latch) || latch != 1 ||
        !Process::Read16(source + 0x34, nativeId)) return {};
    const auto point = ReadPoint(source);
    if (!point.valid) return {};
    return {hunterState, (uint32_t(type) << 24) | (uint32_t(subtype) << 16) | nativeId, point};
}
