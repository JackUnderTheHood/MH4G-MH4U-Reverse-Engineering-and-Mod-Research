#include "damage_adapter.hpp"
#include "peer_label.hpp"
#include "native123/d5_life.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include <atomic>
#include <cstring>

using CTRPluginFramework::Hook;
using CTRPluginFramework::Process;

namespace {
constexpr uint32_t Site = 0x0090b7e4;
constexpr uint32_t Native = 0xe1d010b4;
constexpr uint32_t Caller = 0x00bd1e04;
constexpr uint32_t ExplosionStyle = uint32_t(SharedAdapter::DamageStyle::ShellOrPhial) << 23;
constexpr uint32_t PalicoSource = 1u << 25, PalicoBombSource = 1u << 26;
constexpr uint32_t FixedGoldSource = 1u << 27, DirectHunterSource = 1u << 28;
Hook damageHook;
uint32_t installedWord = 0;
LightLock pendingLock = 1;
std::atomic<uint32_t> captureGeneration{0};
#ifdef NATIVE123_RETAINED_REUSE
constexpr unsigned PendingCapacity = SharedAdapter::DamageQueueCapacity;
#else
constexpr unsigned PendingCapacity = SharedAdapter::DamageSceneLimit;
#endif
using DamageDisplay::ImpactPoint;
struct PendingDamage { uint32_t packed, contact; ImpactPoint point; };
PendingDamage pending[PendingCapacity]{};
unsigned pendingHead = 0, pendingCount = 0;
#ifdef NATIVE123_RETAINED_REUSE
using namespace SharedAdapter;
SharedAdapter::DamageCaptureCounts captureCounts{};
DamagePathTrace damagePath{};
constexpr uint32_t ContactSite = 0x00bcfd98, ContactNative = 0xe5973e28;
constexpr uint32_t ContactCaller = 0x00bd49e0, UnknownModel = 256;
Hook contactHook;
uint32_t installedContactWord = 0;
struct ObjectContact { uint32_t hunterState, identity; ImpactPoint point; };
struct PeerKey { uint32_t actor, state, emitter, tag; };
struct ContactKey {
    uint32_t resolverStack, source, serial;
    ImpactPoint point;
    uint32_t objectHunterState, objectIdentity;
    PeerKey peer;
};
ContactKey contactKeys[8]{};

bool WordObject(uint32_t address, uint32_t lastOffset) {
    return address && !(address & 3) && address <= UINT32_MAX - lastOffset;
}

__attribute__((noinline,noclone)) ImpactPoint ReadPoint(uint32_t source) {
    uint32_t bits[3]{};
    for (unsigned i = 0; i < 3; ++i) {
        if (!Process::Read32(source + 0x20 + 4 * i, bits[i]) ||
            (bits[i] & 0x7f800000u) == 0x7f800000u)
            return {};
    }
    ImpactPoint point{};
    std::memcpy(&point, bits, sizeof(bits));
    point.valid = 1;
    return point;
}

#ifdef NATIVE123_WIDE_FRAME
#include "peer_damage.inc"
#include "hunter_barrels.inc"
#include "siege_damage.inc"
#include "palico_projectiles.inc"
#include "palico_damage.inc"
#endif

DamageContactTrace *ContactRow(uint32_t serial) {
    if (!serial) return nullptr;
    auto &row = damagePath.recent[(serial - 1) % RecentDamageContacts];
    return row.serial == serial ? &row : nullptr;
}

// Read only the just-consumed association. The caller owns the lock and serial check.
__attribute__((noinline,noclone)) bool P7Matches(const ContactKey& matched,const DamageContactTrace& row,
        uint32_t source,uint32_t victim,uint32_t ledger,const ObjectContact& object,const PeerKey& peer) {
        if (matched.source != source || row.victim != victim ||
            row.state + 0x4b0 != ledger || matched.objectHunterState != object.hunterState ||
            matched.objectIdentity != object.identity)
            return false;
        if (matched.peer.actor != peer.actor) return false;
        if (peer.actor) {
            if (matched.peer.state != peer.state || matched.peer.emitter != peer.emitter ||
                matched.peer.tag != peer.tag || !matched.point.valid || object.identity) return false;
        }
        if (object.identity) {
            if (matched.point.x != object.point.x || matched.point.y != object.point.y ||
                matched.point.z != object.point.z) return false;
        }
    return true;
}

// At the existing producer, SP is the resolver SP minus the stock six-register push.
DamageContactTrace *JoinDamageContact(const ReplayFrame &frame, const uint32_t *saved,
                                     uint32_t stack, DamageEntry check, ImpactPoint &point,
                                     const ObjectContact &object, const PeerKey &peer) {
    if (saved[5] != Caller) return nullptr;
    const uint32_t resolverStack = stack + 0x18;
    for (auto &key : contactKeys) {
        if (key.resolverStack != resolverStack) continue;
        auto *row = ContactRow(key.serial);
        // Consume before validating. A subsequent ledger visit cannot reuse the slot.
        const auto &matched = key;
        key.resolverStack = 0;
        if (!row || !P7Matches(matched,*row,saved[0],frame.r[8],frame.r[5],object,peer)) return nullptr;
        if (peer.actor || object.identity) check = DamageEntry::Eligible;
        point = matched.point;
        ++damagePath.linkedEntries;
        row->entry = check;
        row->resolverAmount = *reinterpret_cast<const volatile int32_t *>(resolverStack + 0x24);
        row->ledgerAmount = static_cast<int32_t>(frame.r[4]);
        row->ledgerSlot = frame.r[6];
        return row;
    }
    return nullptr;
}

enum class ExplosionKind { Other, ElementPhial, ImpactPhial, Shell, FixedGold };
struct ExplosionSource { ExplosionKind kind; bool aed; };

__attribute__((noinline,noclone)) ExplosionSource ReadExplosion(uint32_t event) {
    constexpr uint32_t ImmediatePhial = 0x00e4d8c8, BurstPhial = 0x00e4cdd8, GunlanceShell = 0x00e4d158;
    uint32_t object = 0, vtable = 0, identity = 0;
    if (!Process::Read32(event + 0x0c, object) || !WordObject(object, 0xff) ||
        !Process::Read32(object, vtable) ||
        (vtable != ImmediatePhial && vtable != BurstPhial && vtable != GunlanceShell && vtable != 0x00e4d628) ||
        !Process::Read32(object + 0xfc, identity)) return {};

    const uint8_t type = identity >> 16, subtype = identity >> 8;
    // These final-source ranges match the JPN resolver. Admission already requires positive damage.
    if (vtable == GunlanceShell && type == 0x0b && subtype <= 6)
        return {ExplosionKind::Shell, false};
    if (vtable == ImmediatePhial && type == 0x1c && subtype <= 5)
        return {subtype & 1 ? ExplosionKind::ImpactPhial : ExplosionKind::ElementPhial,
                subtype == 2 || subtype == 3};
#ifdef NATIVE123_WIDE_FRAME
    // Mode-1 JUMP/anti-dragon explosions and the secondary Dragon Fuel shot
    // already reach the shared ledger. Their stock source only changes the palette.
    if (WordObject(object, 0x168) && object + 0x168 == event) {
        if (readHunterBarrels && vtable == BurstPhial && type == 3 && (subtype == 0x0e || subtype == 0x0f))
            return {ExplosionKind::FixedGold, false};
        uint32_t flags = 0;
        if (readSiegeDamage && vtable == 0x00e4d628 && type == 0x16 && subtype == 9 &&
            Process::Read32(event + 0x3c, flags) && flags == 0x2001)
            return {ExplosionKind::FixedGold, false};
    }
#endif
    if (vtable == BurstPhial && type == 3) {
        if (subtype == 0xde || subtype == 0xed) return {ExplosionKind::ImpactPhial, false};
        if ((subtype >= 0xdf && subtype <= 0xe4) || subtype == 0xee)
            return {ExplosionKind::ElementPhial, false};
    }
    return {};
}
#endif

bool NativeContext() {
    using SharedAdapter::NativeWord;
    return NativeWord(Site + 4, 0xe0811004) && NativeWord(Site + 8, 0xe1c010b4) &&
           NativeWord(Site + 12, 0xe3a0107e) && NativeWord(Caller - 4, 0xebf4e666) &&
           NativeWord(0x0090b7a0, 0xe92d41f0) && NativeWord(0x00bcfbf0, 0xe1a04001);
}

#ifdef NATIVE123_RETAINED_REUSE
bool NativeContactContext() {
    return NativeWord(0x00bcfbec, 0xe92d4fff) && NativeWord(0x00bcfbf0, 0xe1a04001) &&
           NativeWord(0x00bcfbf4, 0xe1a07002) && NativeWord(0x00bcfbfc, 0xed2d8b10) &&
           NativeWord(0x00bcfc00, 0xe24dd08c) && NativeWord(0x00bcfc58, 0xe5d46010) &&
           NativeWord(0x00bcfd68, 0xe5847090) && NativeWord(0x00bcfd6c, 0xe5c41094) &&
           NativeWord(0x00bcfd74, 0xe59d00d8) && NativeWord(0x00bcfd78, 0xe5902000) &&
           NativeWord(0x00bcfd7c, 0xe5842020) && NativeWord(0x00bcfd80, 0xe59d20d8) &&
           NativeWord(0x00bcfd84, 0xe5922004) && NativeWord(0x00bcfd88, 0xe5842024) &&
           NativeWord(0x00bcfd8c, 0xe59d20d8) && NativeWord(0x00bcfd90, 0xe5922008) &&
           NativeWord(0x00bcfd94, 0xe5842028) && NativeWord(0x00bcfd9c, 0xe5e31480) &&
           NativeWord(0x00bd49d4, 0xe1a02008) && NativeWord(0x00bd49d8, 0xe1a01006) &&
           NativeWord(0x00bd49dc, 0xebffec82) && NativeWord(0x00bd1df0, 0xe59d2024) &&
           NativeWord(0x00bd1e08, 0xe5d001c0);
}
#endif

bool NativeHitzoneRow() {
    using SharedAdapter::NativeWord;
    return NativeWord(0x00bcfc00, 0xe24dd08c) && NativeWord(0x00bcfe30, 0xebf4f181) &&
           NativeWord(0x00bcfe34, 0xe58d004c);
}

bool NativeHitzoneContext() {
    using SharedAdapter::NativeWord;
    return NativeHitzoneRow() && NativeWord(0x00bcffb4, 0xeb001053) &&
           NativeWord(0x00bd0260, 0xeb000fa8) && NativeWord(0x00bd02b0, 0xeb000f94) &&
           NativeWord(0x00bd081c, 0xeb000e39) && NativeWord(0x00bd085c, 0xe5d00002) &&
           NativeWord(0x00bd411c, 0xe5d20000) && NativeWord(0x00bd4120, 0xe5d21001) &&
           NativeWord(0x00bd4254, 0xe5c40000);
}

bool readHitzone = false;

uint32_t ReadHitzoneColumn(uint32_t stack, unsigned column) {
    uint32_t row = 0;
    uint8_t value = 0;
    return Process::Read32(stack + 0x64, row) && row && row <= UINT32_MAX - column &&
        Process::Read8(row + column, value) && value <= 100 ? value : SharedAdapter::UnknownHitzone;
}

__attribute__((noinline,noclone)) uint32_t HitZone(uint32_t stack, uint32_t source, bool cutOrImpactOnly = false) {
    uint32_t flags = 0;
    if (!readHitzone || !Process::Read32(source + 0x30, flags))
        return SharedAdapter::UnknownHitzone;

    // The physical resolver leaves its selected cut/impact channel in its frame.
    uint8_t channel = 2;
    if (flags & 0x18020) {
        if (!Process::Read8(stack + 0x94, channel) || channel > 1)
            return SharedAdapter::UnknownHitzone;
    } else if (cutOrImpactOnly || !(flags & 1)) {
        return SharedAdapter::UnknownHitzone;
    }
    return ReadHitzoneColumn(stack, channel);
}

#ifdef NATIVE123_RETAINED_REUSE
bool NativeElementHitzoneContext() {
    using SharedAdapter::NativeWord;
    return NativeHitzoneRow() && NativeWord(0x00bd0f38, 0xe5940040) &&
           NativeWord(0x00bd0f3c, 0xe3100982) && NativeWord(0x00bd0f50, 0x1a000059) &&
           NativeWord(0x00bd0f54, 0xe3100010) && NativeWord(0x00bd0f70, 0xe5d02003) &&
           NativeWord(0x00bd0fa0, 0xe3100020) && NativeWord(0x00bd0fbc, 0xe5d02004) &&
           NativeWord(0x00bd0fe8, 0xe3100c02) && NativeWord(0x00bd1004, 0xe5d02005) &&
           NativeWord(0x00bd1030, 0xe3100040) && NativeWord(0x00bd104c, 0xe5d02006) &&
           NativeWord(0x00bd1078, 0xe3100080) && NativeWord(0x00bd1094, 0xe5d02007) &&
           NativeWord(0x00bd10ec, 0xe3800202) && NativeWord(0x00bd110c, 0xe5840040);
}

bool readElementHitzone = false;
bool readCritical = false;

uint32_t ElementHitzone(uint32_t stack, uint32_t source, uint32_t &appearance) {
    uint32_t flags = 0;
    if (!readElementHitzone || !Process::Read32(source + 0x40, flags) || (flags & 0x20208000))
        return SharedAdapter::UnknownHitzone;

    switch (flags & 0x2f0) {
    case 0x10: appearance = 1; return ReadHitzoneColumn(stack, 3);
    case 0x20: appearance = 2; return ReadHitzoneColumn(stack, 4);
    case 0x200: appearance = 3; return ReadHitzoneColumn(stack, 5);
    case 0x40: appearance = 4; return ReadHitzoneColumn(stack, 6);
    case 0x80: appearance = 5; return ReadHitzoneColumn(stack, 7);
    default: return SharedAdapter::UnknownHitzone;
    }
}
#endif

__attribute__((noinline,noclone)) SharedAdapter::DamageEntry CheckDamageEntry(const SharedAdapter::ReplayFrame &frame,
                                            const uint32_t *saved, uint8_t &kind) {
    using Check = SharedAdapter::DamageEntry;
    const uint32_t amount = frame.r[4], part = frame.r[6];
    if (!amount || (amount & 0x80000000)) return Check::NonPositive;
    if (amount > 32767) return Check::AmountRange;
    if (!frame.r[8]) return Check::VictimMissing;
    if (part >= 8) return Check::PartRange;
    if (frame.r[0] != frame.r[5] + 2 * part) return Check::LedgerMismatch;
    if (saved[5] != Caller) return Check::CallerMismatch;
    const uint32_t source = saved[0];
    if (!source || source > UINT32_MAX - 0x66) return Check::SourcePointer;
    if (!Process::Read8(source + 0x66, kind)) return Check::SourceUnreadable;
    return kind == 1 ? Check::Eligible : Check::SourceClass;
}
}

#ifdef NATIVE123_RETAINED_REUSE
namespace {
// Pass small results only. Palico, siege and peer objects stay in the original caller.
struct P7Gate {
    uint8_t owner;
    bool haveOwner,catMode,objectMode,matchingCall,weaponContact;
};
__attribute__((noinline,noclone)) P7Gate P7Latch(uint32_t source,uint32_t victim,uint32_t state,const uint32_t* saved) {
    uint32_t latchedVictim = 0;
    uint8_t owner = 0, latch = 0;
    const bool haveOwner = WordObject(source, 0x94) && Process::Read8(source + 0x66, owner);
    bool catMode = false, objectMode = false;
#ifdef NATIVE123_WIDE_FRAME
    catMode = readPalico && PalicoMode(owner);
    objectMode = (readHunterBarrels || readSiegeDamage) && owner == 8;
#endif
    const bool matchingCall = haveOwner && (owner == 1 || catMode || objectMode || (readPeer && owner == 2)) &&
        saved[0xfc / 4] == ContactCaller && saved[0xd0 / 4] == source && saved[0xd4 / 4] == victim;
    const bool weaponContact = matchingCall && owner == 1 &&
        WordObject(state, 0x4b0) && Process::Read32(source + 0x90, latchedVictim) && latchedVictim == victim &&
        Process::Read8(source + 0x94, latch) && latch == 1;
    return {owner,haveOwner,catMode,objectMode,matchingCall,weaponContact};
}
struct P7Origin {
    uint32_t sourceObject,sourceIdentity;
    uint8_t model,selector;
    bool haveModel,haveSelector;
};
__attribute__((noinline,noclone)) P7Origin P7ReadOrigin(uint32_t state,uint32_t source,bool playerContact) {
    uint32_t sourceObject=0,sourceIdentity=0;
    uint8_t model=0,selector=0;
    const bool haveModel = playerContact && Process::Read8(state + 0x1c0, model);
    const bool haveSelector = playerContact && Process::Read8(source + 0x10, selector);
    if (playerContact &&
        (!Process::Read32(source + 0x0c, sourceObject) || !WordObject(sourceObject, 0xff) ||
         !Process::Read32(sourceObject + 0xfc, sourceIdentity))) {
        sourceObject = 0;
        sourceIdentity = 0;
    }

    return {sourceObject,sourceIdentity,model,selector,haveModel,haveSelector};
}

__attribute__((noinline,noclone)) ExplosionSource P7Label(uint32_t stack,uint32_t source,
        uint32_t& hitzone,uint32_t& style,uint32_t& appearance) {
    const auto explosion = ReadExplosion(source);
        if (explosion.kind != ExplosionKind::Other) {
            style = explosion.kind == ExplosionKind::FixedGold ? FixedGoldSource : ExplosionStyle;
            if (explosion.kind == ExplosionKind::ElementPhial) hitzone = ElementHitzone(stack, source, appearance);
        } else
        {
            hitzone = HitZone(stack, source);
            uint8_t critical = 0;
            if (readCritical && Process::Read8(source + 0x4c, critical)) {
                if (critical == 2) appearance = 6;
                else if (critical == 1) appearance = 7;
            }
        }
        return explosion;
}

__attribute__((noinline,noclone)) void P7Decode(const PendingDamage& event,SharedAdapter::DamageEvent& damage) {
    const auto appearance = event.packed >> 29;
    const auto style = (event.packed & PeerLabel::Packed) == PeerLabel::Packed ? PeerLabel::Style : appearance ?
        static_cast<DamageStyle>(uint32_t(DamageStyle::FixedGold) + appearance) :
        (event.packed & FixedGoldSource) ? DamageStyle::FixedGold :
        static_cast<DamageStyle>((event.packed >> 23) & 3);
    damage = {event.packed & 0x7fff, (event.packed >> 15) & 255,
              style, (event.packed & PalicoSource) != 0,
              (event.packed & PalicoBombSource) != 0, (event.packed & DirectHunterSource) != 0, event.contact, event.point};
}
}

extern "C" void SharedDamageContactPolicy(SharedAdapter::ReplayFrame *frame, uint32_t) {
    const uint32_t source = frame->r[4], victim = frame->r[7];
    const uint32_t state = *reinterpret_cast<const volatile uint32_t *>(victim + 0xe28);
    frame->r[3] = state;
    frame->next = ContactSite + 4;
    const uint32_t generation = captureGeneration.load(std::memory_order_acquire);
    if (!(generation & 1)) return;
    const auto *saved = reinterpret_cast<const uint32_t *>(frame + 1);
    const uint32_t stack = reinterpret_cast<uint32_t>(saved);
    const auto input=P7Latch(source,victim,state,saved);
    const bool haveOwner=input.haveOwner, matchingCall=input.matchingCall, weaponContact=input.weaponContact;
    const bool catMode=input.catMode, objectMode=input.objectMode;
    const auto owner=input.owner;
    ObjectContact object{};
#ifdef NATIVE123_WIDE_FRAME
    if (matchingCall && objectMode) object = ReadMode8Contact(source, victim, state);
#endif
    const auto peer = matchingCall && owner == 2 ? ReadPeer(saved,source,victim,state) : PeerKey{};
    const bool playerContact = weaponContact || object.identity;
    const ImpactPoint point = object.identity ? object.point :
        (weaponContact || peer.actor) ? ReadPoint(source) : ImpactPoint{};
    const auto info=P7ReadOrigin(state,source,playerContact);
    const auto sourceObject=info.sourceObject,sourceIdentity=info.sourceIdentity;
    const auto model=info.model,selector=info.selector;
    const bool haveModel=info.haveModel,haveSelector=info.haveSelector;
#ifdef NATIVE123_WIDE_FRAME
    const auto cat = matchingCall && catMode && !peer.actor ? ReadPalicoContact(stack, source, victim, state, owner) : PalicoContact{};
#endif
    const CTRPluginFramework::Lock lock(pendingLock);
    if (captureGeneration.load(std::memory_order_relaxed) != generation) return;
#ifdef NATIVE123_WIDE_FRAME
    if (readPalico) TrackPalicoContact(stack, cat);
#endif
    ContactKey *available = nullptr;
    for (auto &key : contactKeys) {
        // A new native invocation at this stack address retires the old association.
        if (key.resolverStack == stack) key = {};
        if (!key.resolverStack && !available) available = &key;
    }
    if (!playerContact && !(peer.actor && point.valid)) {
        if (!haveOwner || owner == 1) ++damagePath.unknownContact;
        return;
    }
    const uint32_t serial = ++damagePath.contacts;
    damagePath.recent[(serial - 1) % RecentDamageContacts] = {
        serial, peer.actor ? peer.actor : sourceObject, victim, state, haveModel ? uint32_t(model) : UnknownModel,
        peer.actor ? peer.tag >> 16 : haveSelector ? uint32_t(selector) : 256,
        peer.actor ? peer.tag & 0xffff : sourceIdentity,
        ContactPhase::Latched, DamageEntry::Eligible, 0, 0, 0,
    };
    if (available) *available = {stack, source, serial, point, object.hunterState, object.identity, peer};
    else ++damagePath.joinOverflow;
}

FRAME_REPLAY(SharedDamageContactReplay, 0, SharedDamageContactPolicy)
#endif

extern "C" void SharedDamageReplayPolicy(SharedAdapter::ReplayFrame *frame, uint32_t) {
    const uint32_t ledger = frame->r[0];
    frame->r[1] = *reinterpret_cast<const volatile uint16_t *>(ledger + 4);
    frame->next = Site + 4;

    const uint32_t generation = captureGeneration.load(std::memory_order_acquire);
    const auto recording=D5Recording();
    if (!(generation & 1) && !recording) return;
    const uint32_t stack = reinterpret_cast<uint32_t>(frame + 1);
    const auto *saved = reinterpret_cast<const uint32_t *>(stack);
    uint8_t kind = 0;
    const auto check = CheckDamageEntry(*frame, saved, kind);
    if (recording && check == SharedAdapter::DamageEntry::Eligible) {
        uint32_t obj=0, vt=0, key=0;
        if (!Process::Read32(saved[0]+12,obj) || !WordObject(obj,0xff) ||
            !Process::Read32(obj,vt) || !Process::Read32(obj+0xfc,key)) obj=vt=key=0;
        D8Hit(recording,frame->r[4],frame->r[6],saved[0],obj,vt,key);
    }
    if (!(generation & 1)) return;
#ifdef NATIVE123_RETAINED_REUSE
    ObjectContact object{};
#ifdef NATIVE123_WIDE_FRAME
    if ((readHunterBarrels || readSiegeDamage) && check == SharedAdapter::DamageEntry::SourceClass && kind == 8)
        object = ReadMode8Contact(saved[0], frame->r[8], frame->r[5] - 0x4b0);
#endif
#endif
#if defined(NATIVE123_RETAINED_REUSE) && defined(NATIVE123_WIDE_FRAME)
    const uint32_t resolverStack = stack + 0x18;
    // r7 == 2 substitutes 10000 at 0090B7DC. Never display that synthetic value.
    const auto peer = kind == 2 && check == SharedAdapter::DamageEntry::SourceClass && frame->r[7] != 2 ?
        ReadPeer(saved+6,saved[0],frame->r[8],frame->r[5]-0x4b0) : PeerKey{};
    const auto cat = readPalico && !peer.actor && check == SharedAdapter::DamageEntry::SourceClass && PalicoMode(kind) ?
        ReadPalicoContact(resolverStack, saved[0], frame->r[8], frame->r[5] - 0x4b0, kind) : PalicoContact{};
#endif
    uint32_t hitzone = SharedAdapter::UnknownHitzone;
    uint32_t style = 0, appearance = 0;
#ifdef NATIVE123_RETAINED_REUSE
    ExplosionSource explosion{};
#endif
    if (check == SharedAdapter::DamageEntry::Eligible)
        explosion = P7Label(stack,saved[0],hitzone,style,appearance);
#if defined(NATIVE123_RETAINED_REUSE) && defined(NATIVE123_WIDE_FRAME)
    // Direct uOtomo physical attacks use the same selected row and channel as the hunter.
    if (cat.stack && cat.kind != PalicoKind::Bomb)
        hitzone = HitZone(stack, saved[0], cat.kind == PalicoKind::Direct);
    const bool siegeObject = (object.identity >> 24) == 0x16;
    const uint8_t siegeSubtype = object.identity >> 16;
    const bool ballista = siegeObject && (siegeSubtype == 2 || siegeSubtype == 0x0b);
    if (ballista && readHitzone) hitzone = ReadHitzoneColumn(stack, 2);
#endif
    const CTRPluginFramework::Lock lock(pendingLock);
    // A hit whose native fields were read across a menu toggle belongs to the old capture.
    if (captureGeneration.load(std::memory_order_relaxed) != generation) {
#ifdef NATIVE123_RETAINED_REUSE
        ++damagePath.captureChanged;
#endif
        return;
    }
    uint32_t serial = 0;
    ImpactPoint point{};
#ifdef NATIVE123_RETAINED_REUSE
#ifdef NATIVE123_WIDE_FRAME
    if (readPalico && saved[5] == Caller) point = JoinPalicoContact(resolverStack, cat);
#endif
    const bool palico = point.valid != 0;
#ifdef NATIVE123_WIDE_FRAME
    const bool bomb = palico && cat.kind == PalicoKind::Bomb;
#else
    const bool bomb = false;
#endif
    auto *contact = palico ? nullptr : JoinDamageContact(*frame, saved, stack, check, point, object, peer);
    const bool peerHit = peer.actor && contact;
    if (peerHit) style = PeerLabel::Packed;
    const bool objectHit = object.identity && contact;
#ifdef NATIVE123_WIDE_FRAME
    if (bomb || objectHit) style = FixedGoldSource;
#endif
    if (!palico) ++damagePath.entry[static_cast<unsigned>((objectHit || peerHit) ? SharedAdapter::DamageEntry::Eligible : check)];
#else
    const bool palico = false, bomb = false, objectHit = false;
#endif
    if (check != SharedAdapter::DamageEntry::Eligible && !palico && !objectHit && !peerHit) {
#ifdef NATIVE123_RETAINED_REUSE
        if (contact) contact->phase = ContactPhase::Filtered;
#endif
        return;
    }
#ifdef NATIVE123_RETAINED_REUSE
    ++captureCounts.eligible;
    captureCounts.palico.eligible += palico;
#endif
    if (pendingCount == PendingCapacity) {
#ifdef NATIVE123_RETAINED_REUSE
        ++captureCounts.queueFull;
        if (contact) contact->phase = ContactPhase::QueueFull;
#endif
        return;
    }
#ifdef NATIVE123_RETAINED_REUSE
    if (contact) {
        contact->phase = ContactPhase::Queued;
        serial = contact->serial;
        if (check == DamageEntry::Eligible && !style && !objectHit && !palico && point.valid)
            style = DirectHunterSource;
    }
#endif
    pending[(pendingHead + pendingCount) % PendingCapacity] = {frame->r[4] | (hitzone << 15) | style | (appearance << 29) | (palico ? PalicoSource : 0) |
        (bomb ? PalicoBombSource : 0), serial, point};
    ++pendingCount;
#ifdef NATIVE123_RETAINED_REUSE
    ++captureCounts.queued;
    captureCounts.palico.queued += palico;
    captureCounts.aedElement += explosion.aed && explosion.kind == ExplosionKind::ElementPhial;
    captureCounts.aedImpact += explosion.aed && explosion.kind == ExplosionKind::ImpactPhial;
    if (pendingCount > captureCounts.peakDepth) captureCounts.peakDepth = pendingCount;
#endif
}

FRAME_REPLAY(SharedDamageReplay, 0, SharedDamageReplayPolicy)

#if defined(NATIVE123_RETAINED_REUSE) && defined(NATIVE123_WIDE_FRAME)
#include "status_damage.inc"
#endif

namespace SharedAdapter {
bool DamagePreimage() {
    for (const auto &hook : inventory)
        if (hook.site >= Site && hook.site <= Site + 12) return false;
    return NativeWord(Site, Native) && NativeContext();
}

bool AttachDamage() {
    if (!DamagePreimage() || !AttachReplay(damageHook, Site, Native,
                                          reinterpret_cast<uint32_t>(SharedDamageReplay)))
        return false;
    readHitzone = NativeHitzoneContext();
#ifdef NATIVE123_RETAINED_REUSE
    readElementHitzone = NativeElementHitzoneContext();
    // The stock resolver writes 2 for the 1.25 multiplier and 1 for the 0.75 multiplier.
    readCritical = NativeWord(0x00bd1224, 0xe5c4004c) && NativeWord(0x00bd12f0, 0xe5c4004c) &&
        NativeWord(0x00bd1290, 0xe3a00001) && NativeWord(0x00bd1304, 0xe3a00002) &&
        NativeWord(0x00bd14e4, 0x3fa00000) && NativeWord(0x00bd14e8, 0x3f400000);
#endif
    if (!Process::Read32(Site, installedWord) || !DamageCurrent()) return false;
#if defined(NATIVE123_RETAINED_REUSE) && defined(NATIVE123_WIDE_FRAME)
    AttachStatusDamage();
#endif
#ifdef NATIVE123_RETAINED_REUSE
    damagePath.observer = ContactObserver::PreimageRejected;
    for (const auto &hook : inventory)
        if (hook.site == ContactSite) return true;
    if (NativeContactContext() && NativeWord(ContactSite, ContactNative)) {
        damagePath.observer = ContactObserver::InstallFailed;
        if (AttachReplay(contactHook, ContactSite, ContactNative, reinterpret_cast<uint32_t>(SharedDamageContactReplay)) &&
            Process::Read32(ContactSite, installedContactWord) && (installedContactWord & 0xff000000) == 0xea000000) {
            damagePath.observer = ContactObserver::Ready;
#ifdef NATIVE123_WIDE_FRAME
            readPeer = NativePeerContext();
            readPeerCarrier = readPeer && NativePeerCarrierContext();
            readPalico = NativePalicoContext();
            readPalicoBombs = readPalico && NativePalicoBombContext();
            readPalicoThrown = readPalico && NativePalicoThrownContext();
            readPalicoCarrierBombs = readPalicoBombs && NativePalicoCarrierBombContext();
            readHunterBarrels = NativeHunterBarrelContext();
            readSiegeDamage = NativeSiegeContext();
            readGreatDesertSiege = readSiegeDamage && NativeGreatDesertSiegeContext();
#endif
        }
    }
#endif
    return true;
}

void RollbackDamageInstall() {
#ifdef NATIVE123_RETAINED_REUSE
    if (contactHook.IsEnabled()) contactHook.Disable();
#ifdef NATIVE123_WIDE_FRAME
    for (auto *hook : {&poisonHook, &poisonDeathHook, &poisonContinueHook, &blastHook})
        if (hook->IsEnabled()) hook->Disable();
#endif
#endif
    if (damageHook.IsEnabled()) damageHook.Disable();
    installedWord = 0;
}

bool DamageCurrent() {
    return damageHook.IsEnabled() && (installedWord & 0xff000000) == 0xea000000 &&
           NativeWord(Site, installedWord) && NativeContext();
}

void SetDamageCapture(bool enabled) {
    const CTRPluginFramework::Lock lock(pendingLock);
    const uint32_t generation = captureGeneration.load(std::memory_order_relaxed);
    pendingHead = pendingCount = 0;
#ifdef NATIVE123_RETAINED_REUSE
    for (auto &key : contactKeys) key = {};
#ifdef NATIVE123_WIDE_FRAME
    ClearLethalPoison();
    for (auto &key : palicoContacts) key = {};
#endif
#endif
    captureGeneration.store(((generation + 2) & ~1u) | uint32_t(enabled), std::memory_order_release);
}

bool TakeDamage(DamageEvent &damage) {
    const CTRPluginFramework::Lock lock(pendingLock);
    if (!pendingCount) return false;
    const auto event = pending[pendingHead];
    pendingHead = (pendingHead + 1) % PendingCapacity;
    --pendingCount;
    P7Decode(event,damage);
    return true;
}
#ifdef NATIVE123_WIDE_FRAME
unsigned PendingDamageCount() {
    const CTRPluginFramework::Lock lock(pendingLock);
    return pendingCount;
}
#endif
#ifdef NATIVE123_RETAINED_REUSE
DamageCaptureCounts DamageCaptureStats(DamagePathTrace &path) {
    DamageCaptureCounts counts;
    {
        const CTRPluginFramework::Lock lock(pendingLock);
        path = damagePath;
        counts = captureCounts;
        counts.depth = pendingCount;
    }
    if (path.observer == ContactObserver::Ready && !NativeWord(ContactSite, installedContactWord))
        path.observer = ContactObserver::Drift;
    return counts;
}

uint32_t ArmSiegeTraceContact(uint32_t serial, bool &impactSaed) {
    impactSaed = false;
    if (!serial) return 0;
    const CTRPluginFramework::Lock lock(pendingLock);
    auto *row = ContactRow(serial);
    if (!row || row->phase != ContactPhase::Queued) return 0;
    row->phase = ContactPhase::Armed;
    impactSaed = (row->sourceIdentity & 0xffffffu) == 0x03ed01u;
    if (((row->sourceIdentity >> 16) & 255) != 0x16) return 0;
    return (1u << 16) | ((row->model & 255) << 8) | ((row->sourceIdentity >> 8) & 255);
}

void AdvanceDamageContact(uint32_t serial, ContactPhase phase) {
    if (!serial) return;
    const CTRPluginFramework::Lock lock(pendingLock);
    auto *row = ContactRow(serial);
    if (!row) return;
    if ((phase == ContactPhase::Armed && row->phase == ContactPhase::Queued) ||
        (phase == ContactPhase::CpuDrawn && row->phase == ContactPhase::Armed))
        row->phase = phase;
}
#endif
}

#include "native123/stock_contact.inc"
