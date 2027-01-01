// MH4G JPN v1.2. These events use the existing contact and contribution hooks.
enum class PalicoKind : uint8_t { Projectile, Direct, Bomb };
struct PalicoContact {
    uint32_t stack, source, victim, state, cat, catState;
    uint16_t nativeId;
    uint8_t mode;
    PalicoKind kind;
    ImpactPoint point;
};
PalicoContact palicoContacts[8]{};
bool readPalico = false;

uint32_t LargeMonsterState(uint32_t actor);

bool PalicoMode(uint8_t mode) {
    return mode == 2 || mode == 4 || mode == 8;
}

bool NativePalicoContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x00967468, 0xe3a03004) && NativeWord(0x0096749c, 0xe5845068) &&
           NativeWord(0x00b58f30, 0xe5c47066) && NativeWord(0x00994818, 0xe5801134) &&
           NativeWord(0x0099481c, 0xe5c02138) && NativeWord(0x00992d74, 0x05c43067) &&
           NativeWord(0x00992de0, 0xe5840068) && NativeWord(0x00683b5c, 0xe58b9024) &&
           NativeWord(0x00683b68, 0xe5c17025) && NativeWord(0x00683b74, 0xe5c08024) &&
           NativeWord(0x00683ec4, 0x00e45438) && NativeWord(0x00683ec8, 0x00f98e4c) &&
           NativeWord(0x00992ac8, 0x00e4ae04) && NativeWord(0x00ae2898, 0x15900a98) &&
           NativeWord(0x00ae28a8, 0x00f976b8) && NativeWord(0x00c3e2c8, 0x00e4ce48) &&
           NativeWord(0x00c42520, 0x00e4cf28) && NativeWord(0x00c5b618, 0x00e4d628);
}

uint32_t LocalPalicoState(uint32_t cat) {
    uint32_t state = 0, vtable = 0, manager = 0, slotCat = 0;
    uint8_t hunterSlot = 0, catSlot = 0;
    if (!WordObject(cat, 0xe28) || !Process::Read32(cat, vtable) || vtable != 0x00e4ae04 ||
        !Process::Read32(cat + 0xe28, state) || !WordObject(state, 0x25) ||
        !Process::Read8(state + 0x25, catSlot) || catSlot >= 2 ||
        !Process::Read32(0x00f98e4c, manager) || !WordObject(manager, 0x28) ||
        !Process::Read32(manager, vtable) || vtable != 0x00e45438 ||
        !Process::Read32(manager + 0x24 + 4 * catSlot, slotCat) || slotCat != cat ||
        !Process::Read8(state + 0x24, hunterSlot) || hunterSlot >= 4) return 0;

    uint32_t quest = 0, local = 0, hunter = 0;
    uint8_t questMode = 0;
    if (!Process::Read32(0x00f976b8, quest) || !WordObject(quest, 0x5a) ||
        !Process::Read8(quest + 0x5a, questMode) || questMode == 1 ||
        !Process::Read32(0x0106c3f4, local) || !WordObject(local, 0) ||
        !Process::Read32(0x00f98f08, manager) || !WordObject(manager, 0xaa4) ||
        !Process::Read32(manager + 0xa98 + 4 * hunterSlot, hunter) || hunter != local) return 0;
    return state;
}

#include "palico_bombs.inc"

bool CatProjectile(uint32_t source, uint32_t object, uint32_t cat, uint8_t mode) {
    uint32_t vtable = 0, owner = 0;
    uint8_t type = 0, ownerType = 0;
    if (!WordObject(object, 0x168) || object + 0x168 != source ||
        !Process::Read32(object, vtable) || !Process::Read8(object + 0xfe, type) ||
        !Process::Read8(object + 0x138, ownerType) || ownerType != 2 ||
        !Process::Read32(object + 0x134, owner) || owner != cat) return false;
    if (type == 7) {
        uint8_t subtype = 0;
        return readPalicoThrown && vtable == 0x00e4cf98 && mode == 4 &&
               Process::Read8(object + 0xfd, subtype) && subtype <= 7 && (subtype & 1);
    }
    return (mode == 2 && type == 4 && vtable == 0x00e4ce48) ||
           (mode == 4 && type == 6 && vtable == 0x00e4cf28) ||
           (mode == 8 && type == 0x16 && vtable == 0x00e4d628);
}

PalicoContact ReadPalicoContact(uint32_t stack, uint32_t source, uint32_t victim,
                                uint32_t state, uint8_t mode) {
    uint32_t cat = 0, object = 0, target = 0;
    uint8_t selector = 0, ownerSelector = 0, latched = 0;
    uint16_t nativeId = 0;
    if (!WordObject(source, 0x94) || !Process::Read8(source + 0x67, ownerSelector) ||
        !Process::Read8(source + 0x10, selector) || !Process::Read32(source + 0x68, cat) ||
        !Process::Read32(source + 0x0c, object)) return {};
    auto kind = PalicoKind::Projectile;
    uint32_t catState = 0;
    if (selector == 3) {
        if (mode != 4 || ownerSelector != 3 || object != cat) return {};
        kind = PalicoKind::Direct;
    } else if (selector != 2) return {};
    else if (ownerSelector != 3 || !CatProjectile(source, object, cat, mode)) {
        catState = PalicoBombOwner(source, object, mode, ownerSelector, cat);
        if (!catState) return {};
        kind = PalicoKind::Bomb;
    }
    if (!catState) catState = LocalPalicoState(cat);
    if (!catState || !state || LargeMonsterState(victim) != state ||
        !Process::Read32(source + 0x90, target) || target != victim ||
        !Process::Read8(source + 0x94, latched) || latched != 1 ||
        !Process::Read16(source + 0x34, nativeId)) return {};
    const auto point = ReadPoint(source);
    if (!point.valid) return {};
    return {stack, source, victim, state, cat, catState, nativeId, mode, kind, point};
}

// Both callers hold pendingLock. Reusing a native stack retires its previous observation.
void TrackPalicoContact(uint32_t stack, const PalicoContact &contact) {
    PalicoContact *available = nullptr;
    for (auto &key : palicoContacts) {
        if (key.stack == stack) {
            key = contact;
            return;
        }
        if (!key.stack && !available) available = &key;
    }
    if (available && contact.stack) *available = contact;
}

ImpactPoint JoinPalicoContact(uint32_t stack, const PalicoContact &current) {
    for (auto &key : palicoContacts) {
        if (key.stack != stack) continue;
        const auto prior = key;
        key = {};
        if (current.stack && prior.source == current.source && prior.victim == current.victim &&
            prior.state == current.state && prior.cat == current.cat && prior.catState == current.catState &&
            prior.nativeId == current.nativeId && prior.mode == current.mode && prior.kind == current.kind &&
            prior.point.x == current.point.x && prior.point.y == current.point.y &&
            prior.point.z == current.point.z)
            return prior.point;
        break;
    }
    return {};
}
