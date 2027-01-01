bool readHunterBarrels = false;

bool NativeHunterBarrelContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x0064c818, 0xe5911e30) && NativeWord(0x0064c820, 0xe5d11009) &&
           NativeWord(0x0064c824, 0xe5cd1006) && NativeWord(0x00c4233c, 0xe5c40130) &&
           NativeWord(0x0064b0c0, 0xe5cd6006) && NativeWord(0x00c3aaa4, 0xe5c40130) &&
           NativeWord(0x00c41d1c, 0xe5c01139) && NativeWord(0x00c41d80, 0xe5c01139) &&
           NativeWord(0x00c41fcc, 0x15c01139) && NativeWord(0x00c40394, 0xe5c01139) &&
           NativeWord(0x00c39438, 0xebf56ce8) && NativeWord(0x00992d80, 0x05845068) &&
           NativeWord(0x00992d84, 0x05c4c067) && NativeWord(0x00992dec, 0x05c4107c);
}

// Both kinds of inherited bomb keep the native hunter index after the parent retires.
uint32_t LocalBombHunterState(uint32_t shell, uint32_t &hunter) {
    uint32_t quest = 0, local = 0, vtable = 0, state = 0;
    uint8_t questMode = 0, emitterIndex = 0, localIndex = 0;
    if (!Process::Read32(0x00f976b8, quest) || !WordObject(quest, 0x5a) ||
        !Process::Read8(quest + 0x5a, questMode) || questMode == 1 ||
        !Process::Read32(0x0106c3f4, local) || !WordObject(local, 0xe30) ||
        !Process::Read32(local, vtable) || vtable != 0x00e4f8f8 ||
        !Process::Read32(local + 0xe30, state) || !WordObject(state, 9) ||
        !Process::Read8(state + 9, localIndex) || localIndex == 0xff ||
        !Process::Read8(shell + 0x130, emitterIndex) || emitterIndex != localIndex) return 0;
    hunter = local;
    return state;
}

uint32_t HunterBarrelState(uint32_t source, uint32_t shell, uint8_t subtype) {
    uint32_t owner = 0;
    uint8_t origin = 0, ownerSelector = 0, ownerType = 0, parentOwner = 0;
    if (!Process::Read8(source + 0x7c, origin) || origin != 0 ||
        !Process::Read8(source + 0x67, ownerSelector) || ownerSelector != 2 ||
        !Process::Read32(source + 0x68, owner) || owner != shell ||
        !Process::Read8(shell + 0x138, ownerType) || ownerType != 3 ||
        !Process::Read8(shell + 0x139, parentOwner) || parentOwner != 0) return 0;

    switch (subtype) {
    case 0: case 1: case 2: case 0x0c: case 0x10:
        break;
    default:
        return 0;
    }

    uint32_t hunter = 0;
    return LocalBombHunterState(shell, hunter);
}
