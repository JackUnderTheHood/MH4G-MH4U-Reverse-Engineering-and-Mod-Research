bool readPalicoThrown = false;
bool readPalicoCarrierBombs = false;

bool NativePalicoThrownContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x0097cae4, 0xebf339c9) && NativeWord(0x0064b260, 0xebfffc10) &&
           NativeWord(0x00c431b4, 0xebf54597) && NativeWord(0x00c43254, 0x00e4cf98) &&
           NativeWord(0x00c42958, 0xe3a00004) && NativeWord(0x00c429d4, 0xebf54781) &&
           NativeWord(0x00c42cd0, 0xe3a01004) && NativeWord(0x00c42cec, 0xebf546bb);
}

bool NativePalicoCarrierBombContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x0097f508, 0xebf33087) && NativeWord(0x0097f524, 0xebf33080) &&
           NativeWord(0x00c5d5c0, 0xebf4dc94) && NativeWord(0x00c5d608, 0x00e4d778) &&
           NativeWord(0x00c5d130, 0xebe7bd5f) && NativeWord(0x00c5d15c, 0xebe7bd54) &&
           NativeWord(0x00c5d484, 0xebe7bc8a) && NativeWord(0x00c5d4c0, 0xebe7bc7b) &&
           NativeWord(0x00c5d4ec, 0xeae9e8e7) && NativeWord(0x00c5d4f4, 0xe5807f7b);
}
