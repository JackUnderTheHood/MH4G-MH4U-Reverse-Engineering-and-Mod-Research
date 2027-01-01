// Private to the existing JPN 1.2 contact / contribution owner. No polling.
bool readPeer = false, readPeerCarrier = false;

bool NativePeerContext() {
    using SharedAdapter::NativeWord;
    // Direct record constructor, selector cache, monster-local resolver slot,
    // attacker/victim flags and the distinct monster accounting branch.
    return NativeWord(0x91cb08,0xe3a0b002) && NativeWord(0x91cb0c,0xe88d0803) &&
           NativeWord(0x91cb14,0xe1a02005) && NativeWord(0x91cb18,0xe3a01001) &&
           NativeWord(0x91cb20,0xeb08f0a8) && NativeWord(0xb58de4,0xe5c41010) &&
           NativeWord(0xb58de8,0xe584200c) && NativeWord(0xb58dec,0xe5c41067) &&
           NativeWord(0xb58df0,0xe5842068) && NativeWord(0xb58f30,0xe5c47066) &&
           NativeWord(0xbcfc5c,0xe58d6048) && NativeWord(0xbcfc80,0xe5d40066) &&
           NativeWord(0xbcfc88,0xe58d6054) && NativeWord(0xbcfc98,0xe3500002) &&
           NativeWord(0xbcfc9c,0x0a00001d) && NativeWord(0xbcfd18,0xe59d0048) &&
           NativeWord(0xbcfd1c,0xe3500001) && NativeWord(0xbcfd20,0x0594000c) &&
           NativeWord(0xbcfd24,0x0a000003) && NativeWord(0xbcfd28,0xe5d40067) &&
           NativeWord(0xbcfd2c,0xe3500001) && NativeWord(0xbcfd30,0x05940068) &&
           NativeWord(0xbcfd34,0x1a00000a) && NativeWord(0xbcfd38,0xe58d0054) &&
           NativeWord(0xbd16ac,0xe3500002) && NativeWord(0xbd16b0,0x0a000016) &&
           NativeWord(0xbd1724,0xe5970e28) && NativeWord(0xbd1728,0xe59001b4) &&
           NativeWord(0xbd1730,0xe59d0054) && NativeWord(0xbd1734,0xe5900e28) &&
           NativeWord(0xbd1738,0xe59001b4) && NativeWord(0xbd1808,0xe3a01001) &&
           NativeWord(0xbd180c,0xe5d021c2) && NativeWord(0xbd1814,0xebf51f5f) &&
           NativeWord(0x90b7b0,0xe1a07003) && NativeWord(0x90b7cc,0xe3570002) &&
           NativeWord(0x90b7dc,0xc59f4068);
}

bool NativePeerCarrierContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x992d40,0xe5d50138) && NativeWord(0x992d48,0xe3a02001) &&
           NativeWord(0x992d64,0xe3500001) && NativeWord(0x992d8c,0xe5950134) &&
           NativeWord(0x992d90,0xe5c42067) && NativeWord(0x992d98,0xe5840068);
}

// The resolver has already selected the attacker into [sp+54] before
// 00BCFD98. The same local survives until the 00BD1E00 contribution call.
// Use it as an independent check on both reads. Never infer an owner from
// a roster slot, a fixed +1AC8 offset, recent HP changes or mode 2 alone.
__attribute__((noinline,noclone)) PeerKey ReadPeer(
        const uint32_t *sp, uint32_t source, uint32_t victim, uint32_t state) {
    const uint32_t actor = sp[0x54/4], selector = sp[0x48/4];
    if (!readPeer || !actor || actor == victim || (selector != 1 && selector != 2) ||
        sp[0xfc/4] != ContactCaller || sp[0xd0/4] != source || sp[0xd4/4] != victim ||
        !WordObject(source,0x94) || !WordObject(victim,0xe28) ||
        !WordObject(actor,0xe28) || !WordObject(state,0x4c2)) return {};
    uint32_t emitter=0, owner=0, target=0, live=0, attackerState=0;
    uint8_t type=0, ownerType=0, latch=0;
    uint16_t id=0;
    if (!Process::Read8(source+0x10,type) || type != selector ||
        !Process::Read8(source+0x67,ownerType) || ownerType != 1 ||
        !Process::Read32(source+0x68,owner) || owner != actor ||
        !Process::Read32(source+0x0c,emitter) || !WordObject(emitter,0x138)) return {};
    if (selector == 1) {
        if (emitter != actor) return {};
    } else {
        if (!readPeerCarrier || emitter == actor || emitter == victim ||
            !Process::Read8(emitter+0x138,type) || type != 1 ||
            !Process::Read32(emitter+0x134,owner) || owner != actor) return {};
    }
    if (!Process::Read32(source+0x90,target) || target != victim ||
        !Process::Read8(source+0x94,latch) || latch != 1 ||
        !Process::Read16(source+0x34,id) ||
        !Process::Read32(victim+0xe28,live) || live != state ||
        !Process::Read32(actor+0xe28,attackerState) || attackerState == state ||
        !WordObject(attackerState,0x3ec)) return {};
    uint32_t maxHp=0;
    if (!Process::Read32(attackerState+0x3ec,maxHp) || !maxHp || maxHp>INT32_MAX ||
        !Process::Read32(state+0x3ec,maxHp) || !maxHp || maxHp>INT32_MAX) return {};
    return {actor,attackerState,emitter,(selector<<16)|id};
}
