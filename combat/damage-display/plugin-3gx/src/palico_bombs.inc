bool readPalicoBombs = false;

bool NativePalicoBombContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x0064b0b4, 0xe5cd2004) && NativeWord(0x00c3aa40, 0xe5d52004) &&
           NativeWord(0x00c3ab8c, 0x00e4cdd8) && NativeWord(0x00e4ce30, 0x00c393d0) &&
           NativeWord(0x00c39438, 0xebf56ce8) && NativeWord(0x00992d80, 0x05845068) &&
           NativeWord(0x00992d84, 0x05c4c067) && NativeWord(0x00992e04, 0x05c4307c) &&
           NativeWord(0x00c40394, 0xe5c01139) && NativeWord(0x00c41d1c, 0xe5c01139) &&
           NativeWord(0x00c41d80, 0xe5c01139) && NativeWord(0x00c41fcc, 0x15c01139) &&
           NativeWord(0x00964f54, 0xe5900e30) && NativeWord(0x00964f58, 0xe5d00009) &&
           NativeWord(0x00964f5c, 0xe5c10027) && NativeWord(0x00964fc4, 0xe5d00009) &&
           NativeWord(0x00964fc8, 0xe5c10027);
}

uint32_t PalicoBombOwner(uint32_t source, uint32_t shell, uint8_t mode, uint8_t ownerSelector,
                         uint32_t &owner) {
    uint32_t vtable = 0;
    uint8_t type = 0, subtype = 0, ownerType = 0, origin = 0;
    if (!readPalicoBombs || (mode != 4 && mode != 8) ||
        !WordObject(shell, 0x168) || shell + 0x168 != source ||
        !Process::Read32(shell, vtable) || vtable != 0x00e4cdd8 ||
        !Process::Read8(shell + 0xfe, type) || type != 3 ||
        !Process::Read8(shell + 0xfd, subtype) ||
        !Process::Read8(shell + 0x138, ownerType) ||
        !Process::Read8(source + 0x7c, origin) || origin != 3) return 0;

    if (ownerType == 2 && ownerSelector == 3 && mode == 4) {
        uint32_t nativeOwner = 0;
        if (!Process::Read32(shell + 0x134, nativeOwner) || nativeOwner != owner) return 0;
        switch (subtype) {
        case 0x27: case 0x2f: case 0x30: case 0x31: case 0x32: case 0x4a:
            return LocalPalicoState(owner);
        case 0x7b: case 0x7f: case 0x80: case 0xe5:
        case 0xe7: case 0xe8: case 0xe9: case 0xea:
            return readPalicoCarrierBombs ? LocalPalicoState(owner) : 0;
        default:
            return 0;
        }
    }

    // Stock children copy the parent owner type and the hunter index at creation.
    // The parent can retire before collision handling. Read the copied fields only.
    uint8_t parentType = 0;
    if (ownerType != 3 || ownerSelector != 2 || owner != shell || mode != 8 ||
        !Process::Read8(shell + 0x139, parentType) || parentType != 2) return 0;
    switch (subtype) {
    case 0: case 1: case 2: case 0x0c: case 0x0d: case 0x10:
        break;
    default:
        return 0;
    }

    return LocalBombHunterState(shell, owner);
}
