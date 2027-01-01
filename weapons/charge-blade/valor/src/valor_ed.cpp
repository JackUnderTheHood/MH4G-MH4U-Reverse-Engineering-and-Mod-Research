#include "valor_ed.hpp"
#include "charge_blade_gp.hpp"
#include "gp_circular_policy.hpp"
#include "shared_action_setter.hpp"
#include "shared_adapter.hpp"
#include "shared_gp_window.hpp"
#include "valor_hit_data.hpp"
#include "valor_saw_data.hpp"
#include "valor_gauge_data.hpp"
#include "valor_step_commands.hpp"
#include "valor_sheathe_shape_data.hpp"
#include "ed_chain.inc"
#include <atomic>
#include <cstddef>

namespace ValorED {
using namespace CTRPluginFramework;
// Byte atomics keep the original switch layout and acquire/release ordering.
static std::atomic<u8> installed{0}, rejectedKit{0};
static_assert(sizeof(installed) == 1, "One byte per Valor switch");
namespace {
constexpr u32 commandSite = 0x00afd720, commandNext = 0x00afd724;
constexpr u32 updateSite = 0x00caa490;
constexpr u32 updatePrologue = 0xe92d4ff0;
constexpr u32 rowSite = 0x00caa4bc, stockRow = 0x0102b494;
constexpr u32 localPlayer = 0x0106c3f4;
constexpr u32 nativeCommandReturn = 0x00af9570;
constexpr u32 nativeResultReturn = 0x00b0ca48;
constexpr u32 plainA = 2, resolvedB = 0x10;
constexpr u32 heldBits = 0x3a0;
constexpr u32 pendingBurst = 0xace0;
constexpr u32 hitSlot = 0x358, hitStride = 0x98;
constexpr u8 axeForm = 0, chargeBlade = 14;
constexpr u16 normalSwing = 0x0586, openingIII = 0x05c0, swingIII = 0x05be;
constexpr u16 recoveryIII = 0x05df, openingReturnII = 0x05bd;
constexpr u16 slamReady = 0x0590;

constexpr u32 aerialMorphSite = 0x00cabed8, aerialMorphWord = 0xe59fa2d8;
constexpr u16 aerialMorphMotion = 0x05da;
constexpr bool AerialSwordMorph(u32 action) {
    return action == 0x00320400u || action == 0x004d0400u;
}
constexpr u32 landingSite = 0x00cac07c, landingWord = 0xe3a01e5a;
Hook commandHook, updateHook, rowHook, aerialMorphHook, landingHook;
std::atomic<u8> enabled{0}, redMode{0};
std::atomic<u32> phialLightGeneration{1};
// Separate session generation. No saved or Turf bit is repurposed.
std::atomic<u32> spinLightGeneration{1};
bool PhialLightOn() {
    return installed.load(std::memory_order_acquire) &&
           (phialLightGeneration.load(std::memory_order_acquire) & 1u);
}
inline __attribute__((always_inline)) bool RedModeOn() {
    return redMode.load(std::memory_order_acquire) && installed.load(std::memory_order_acquire);
}

struct Actor {
    u32 player, body, weapon;
};
struct Session {
    Actor actor;
    State chain;
    bool returning;
    u8 axeEffects;
    u16 slamMotion;
};
// Only the game thread owns the action state. The menu writes enabled.
Session session{};
Actor sheatheDischarge{};

template<class T = u32>
volatile T& Field(u32 address) {
    return *reinterpret_cast<volatile T*>(address);
}

template<u32 Address, class Result = void, class... Args>
Result Native(Args... args) {
    return reinterpret_cast<Result(*)(Args...)>(Address)(args...);
}

inline __attribute__((always_inline)) bool Heap(u32 address) {
    // Unsigned subtraction folds both range checks. Rotating both alignment
    // bits to the top admits exactly aligned addresses in [08000000,3FFF0000).
    const u32 relative = address - 0x08000000u;
    return ((relative >> 2) | (relative << 30)) < ((0x3fff0000u - 0x08000000u) >> 2);
}

Actor Blade(u32 player) {
    if (!Heap(player) || Field(localPlayer) != player || Field(player) != 0x00e4f8f8)
        return {};
    const auto body = Field(player + 0xe30), weapon = Field(player + 0xa29c);
    if (!Heap(body) || !Heap(weapon) || Field<u8>(body + 0x31) != chargeBlade)
        return {};
    return {player, body, weapon};
}

Actor ArtActor(u32 player) {
    if (!Heap(player) || Field(localPlayer) != player) return {};
    const auto body = Field(player + 0xe30), weapon = Field(player + 0xa29c);
    if (!Heap(body) || !Heap(weapon)) return {};
    const u32 id = Field<u8>(body + 0x31);
    if (id == chargeBlade) return Field(player) == 0x00e4f8f8 ? Actor{player, body, weapon} : Actor{};
    // Match the local equipment category and the exact regional Q15 player constructor.
    static constexpr u32 hunterTypes[] = {
        0x00e4e7b8, 0x00e4e928, 0x00e4ea98, 0x00e4ec08, 0x00e4ed78, 0x00e4ed78, 0x00e4eee8,
        0x00e4f058, 0x00e4f1c8, 0x00e4f338, 0x00e4f4a8, 0x00e4f618, 0x00e4f788, 0x00e4f8f8,
    };
    const u32 category = u32(Field<u8>(body + 0x1c0)) - 7u;
    if (id > 15u || category >= 13u || Field(player) != hunterTypes[category]) return {};
    return {player, body, weapon};
}
u32 ArtKind(const Actor& actor) { return Field<u8>(actor.body + 0x31); }
bool BladeArt(const Actor& actor) { return ArtKind(actor) == chargeBlade; }


inline __attribute__((always_inline)) bool Same(const Actor& a, const Actor& b) {
    return a.player && a.player == b.player && a.body == b.body && a.weapon == b.weapon;
}

inline __attribute__((always_inline)) bool HasSecondDischarge(const Actor& actor) {
    if (!actor.player || Field<u8>(actor.weapon) != axeForm) return false;
    const u32 action = Field(actor.body + 0x370);
    // All three native variants enter the same handler and use motion 0x0586.
    return action == 0x00070400 || action == 0x00130400 || action == 0x001d0400;
}

bool InAxeII(const Actor& actor) { return HasSecondDischarge(actor); }

// Share this check across action transitions while keeping tick checks inline.
__attribute__((noinline)) bool SameTransition(const Actor& a, const Actor& b) {
    return Same(a, b);
}

void ClearContact(const Actor& actor) {
    Field(actor.weapon + 0x98c) = 0;
    Field(actor.weapon + 0x990) = 0;
}

void ClearSwing(const Actor& actor) {
    Field<u8>(actor.player + pendingBurst) = 0;
    for (u32 slot = actor.weapon + hitSlot; slot <= actor.weapon + hitSlot + hitStride; slot += hitStride) {
        Field<u8>(slot + 5) = 0;
        Field<u8>(slot + 6) = 0xff; // The native action setter clears both slot latches.
    }
    ClearContact(actor);
}

void Finish(const Actor& actor) {
    ClearSwing(actor);
    session = {};
    Native<0x00aff5a4>(actor.player); // Stock end-of-action route, including axe idle.
}

struct MotionRow {
    u32 first, option0, start0, second, option1, start1, commands;
    u8 effectPhase, commandPhase;
    s16 effect;
};
static_assert(sizeof(MotionRow) == 32, "MH4G native motion row");
constexpr MotionRow returnRow{openingReturnII, 0, 0, normalSwing, 0, 12, 0x0102bf86, 1, 1, 0};
constexpr MotionRow sheatheDischargeRow{0x05bc, 0x8000000au, 0, normalSwing, 0, 48, 0x0102bf86, 1, 1, 0};
constexpr MotionRow sheatheDischargeReady{0x058d, 0, 18, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow openRow{openingIII, 0, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow swingRow{swingIII, 0, 16, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow recoverRow{recoveryIII, 0, 148, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow slamOpeningRow{openingReturnII, 0x8000000a, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow slamReadyRow{slamReady, 0x80000008, 8, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
constexpr MotionRow slamImpactRow{0xffff, 0, 0, 0x0585, 4, 24, 0x0102bed6, 1, 1, 8};

bool Play(const Actor& actor, const MotionRow& row) {
    Native<0x00b0cfd0>(actor.player, &row, 0u, 0u);
    return Field<u16>(actor.player + 0x244) == row.first;
}

bool HasValorMotions(u32 player) {
    const u32 bank = Field(player + 0xc18); // Bank 5 used by native motion setter 0x941334.
    if (!Heap(bank)) return false;
    for (const auto& clip : {openRow, swingRow, recoverRow, returnRow}) {
        const u32 header = Native<0x00cbc69c, u32>(bank, clip.first & 0xff);
        if (!Heap(header) || Field(header + 4) != 21 || Field(header + 8) <= clip.start0)
            return false;
    }
    return true;
}

inline __attribute__((always_inline)) bool InputAvailable() {
    const u32 input = Field(0x00f9fb1c);
    return input && !Native<0x0069d624, u32>(input, 5u) && !Native<0x0069d2c8, u32>(input);
}

u32 Step(const Actor& actor, Event event, const InputSample* input = nullptr) {
    return valor_ed_step(&session.chain, event, 1, &Field<u8>(actor.weapon + 0x514), input);
}

bool InIISwing(const Actor& actor) {
    return Field<u8>(actor.body + 5) == 2 && Field<u16>(actor.player + 0x244) == normalSwing;
}

void Bind(const Actor& actor) {
    if (!SameTransition(session.actor, actor)) {
        session = {};
        session.actor = actor;
    }
}

struct ParticleRequest {
    u8 header[6];
    u16 category, index;
    u8 reserved[2];
    u32 flags, variant;
    u8 transformStart[0x14];
    float localOffset[3];
    u8 transformEnd[0x14];
    float scale[3];
    float transformPadding;
    u8 selector;
    u8 parameters[3];
    u32 parent;
    u8 tail[8];
};
static_assert(offsetof(ParticleRequest, localOffset) == 0x28 && offsetof(ParticleRequest, scale) == 0x48 &&
              offsetof(ParticleRequest, parent) == 0x5c && sizeof(ParticleRequest) == 0x68,
              "MH4G native particle request");

bool IsSheatheFollowup(u32 player);
struct ArtWindow { u16 buffer, first, last; };
#include "valor_art_data.hpp"
#include "valor_equipment.hpp"
// Bit zero is the session switch. The remaining bits distinguish an
// off/on cycle even when both changes occur between two player updates.
std::atomic<u32> artGeneration{1}, artHud{0}, artHudOwner{0}, sawHud{0};
constexpr u32 artLimit = 3;
static_assert(sizeof(artCosts)/sizeof(artCosts[0]) == artLimit + 1, "Missing Hunter Art cost");
inline __attribute__((always_inline)) bool ArtsOn() {
    return (artGeneration.load(std::memory_order_acquire) & 1u) &&
           installed.load(std::memory_order_acquire);
}
void ResetArtMeter();
void PublishArt(const Actor& actor);
void RecordArt(const Actor& actor, u32 slot, u16 serial, u16 points);
void CreditArt(const Actor& actor, u16 serial);
void GainArt(const Actor& actor, u32 points);
constexpr u16 sawMotion = 0x05b7;
bool SawPlaying(u32 player);
void SawContact(const Actor& actor, u32 record, u16 serial);
bool ArtProtected(u32 player);
void ArtReplaced(u32 player);
std::atomic<u32> equippedArt{9};  // Up Evasion, Right Readiness
// A single writer on the settings thread publishes four two-bit slots.
// Slot order is Up, Right, Down, Left for layout 0. Layouts 1 and 2 use
// three slots. The high two bits carry the layout, bits 8..29 the revision.
u32 ArtStyle(u32 map) { return map >> 30; }
u32 Revised(u32 map) { return (map & 0xc0000000u) | ((map + 256) & 0x3fffffffu); }
constexpr u32 directionMask = 0x3c00;
constexpr u32 directions[] = {0x2000, 0x0400, 0x1000, 0x0800};
constexpr u32 emptySlot = 4;

u32 SlotType(u32 map, u32 slot) {
    return slot < 4 ? (map >> (2 * slot)) & 3u : 0;
}

u32 FindSlot(u32 map, u32 type) {
    if (SlotType(map, 0) == type) return 0;
    if (SlotType(map, 1) == type) return 1;
    if (SlotType(map, 2) == type) return 2;
    return SlotType(map, 3) == type ? 3 : emptySlot;
}

bool ArtLoadout(u32 map) {
    if (ArtStyle(map) > 2 || (ArtStyle(map) && SlotType(map, 3))) return false;
    unsigned used = 0, seen = 0;
    for (unsigned slot = 0; slot < 4; ++slot) {
        const u32 type = SlotType(map, slot);
        if (!type) continue;
        if ((seen & (1u << type)) || ++used > artLimit) return false;
        seen |= 1u << type;
    }
    return true;
}

void SelectArt(u32 slot, u32 pick) {
    if (slot >= 4 || pick > artLimit + 1) return;
    const u32 previous = equippedArt.load(std::memory_order_relaxed);
    if (slot == 3 && ArtStyle(previous)) return;
    // The native menu passes an explicit selection. Retain the direct cycle
    // request used by older settings clients.
    const u32 next = pick ? pick-1 : (SlotType(previous, slot)+1)%(artLimit+1);
    if (next == SlotType(previous, slot)) return;
    u32 map = Revised(previous) & ~(3u << (2 * slot));
    if (next) {
        const u32 old = FindSlot(map, next);
        if (old < 4) map &= ~(3u << (2 * old));
        map |= next << (2 * slot);
    }
    if (!ArtLoadout(map)) return;
    equippedArt.store(map, std::memory_order_release);
    artHud.store(0, std::memory_order_release);
}

void CycleArtLayout() {
    // Preserve custom bindings independently. On first use, move a type-1
    // Left assignment into the first free button without duplicating it.
    static u32 saved[] = {~0u, ~0u, ~0u};
    const u32 old = equippedArt.load(std::memory_order_relaxed);
    const u32 current = ArtStyle(old);
    if (current > 2) return;
    saved[current] = old & 255u;
    const u32 next = (current + 1) % 3;
    u32 slots = saved[next];
    if (slots == ~0u) {
        slots = old & 63u;
        const u32 extra = SlotType(old, 3);
        if (extra) {
            const u32 free = FindSlot(slots, 0);
            if (free < 3) slots |= extra << (2 * free);
        }
    }
    if (!ArtLoadout((next << 30) | slots)) return;
    equippedArt.store((next << 30) | (Revised(old) & 0x3fffff00u) | slots, std::memory_order_release);
    artHud.store(0, std::memory_order_release);
}

// Filter only the current gameplay view. Equipment, style and slot numbers are persistent.
u32 ActiveArts(u32 map, const Actor& actor) {
    if (!actor.player) return 0;
    if (BladeArt(actor)) return map;
    const u32 saw = map & (map >> 1) & 0x55u;
    return map & ~(saw * 3u);
}

bool RouteArtPad(u32 player, u32 map) {
    return (map & 255u) && ArtsOn() && (ActiveArts(map, ArtActor(player)) & 255u);
}

constexpr u32 artPadSite = 0x00b05d80, artPadWord = 0xe3a05000;
constexpr u32 artTouchSite = 0x00b72d28, artTouchWord = 0xe92d4070;
Hook artPadHook, artTouchHook;
struct DirectionPress { u32 player, body, revision, key; };
DirectionPress artPress{}; // Produced and consumed only on the player update thread.

// Only the game thread writes these. Suppress the remainder of a chord
// until release, even if its modifier is released one update earlier.
struct ArtCapture { u32 player, body, revision, consumed; };
ArtCapture artCapture{};

u32 ArtShoulderAlias(bool right, u32 physical) {
    // Reconstruct 67E3A0/67E3C4 from this game's input settings. Keep
    // genuine L/R and D-pad presses even when both buttons share an alias.
    const u32 config = Field(0x00f976b8);
    const u32 mode = Heap(config) && Field<u8>(config + 0x7d) ? Field<u8>(config + 0x7e) : 0xff;
    static constexpr u16 logical[][2] = {{8, 0x80}, {0x800, 0x400}, {0x2000, 0x1000}, {4, 16}};
    static constexpr u16 direct[][2] = {{0x100, 0x200}, {0x80, 0x20}, {0x10, 0x40}, {0, 0}};
    const u32 index = mode < 3 ? mode : 3;
    return (physical & direct[index][right]) ? 0 : logical[index][right];
}

void ReadArtButtons(u32 player, u32 pad, u32 map) {
    const auto body = pad - heldBits;
    const u32 style = ArtStyle(map);
    const u32 held = Field(pad), edge = Field(pad+4);
    u32 key = 0, mask = 0;
    if (artCapture.player != player || artCapture.body != body || artCapture.revision != map)
        artCapture = {player, body, map, 0};
    const u32 tail = artCapture.consumed;
    artCapture.consumed &= held;
    if (!style) {
        key = edge & directionMask;
        mask = directionMask;
    } else {
        constexpr u32 zl = 0x400, zr = 0x800, r = 0x80, a = 0x20, b = 0x40, x = 0x100;
        const u32 input = Field(0x01037c4c);
        if (!Heap(input)) return;
        // 59EA38/48 retain extra shoulders before the Circle Pad Pro
        // aliases. Reading them never clears the game's global input.
        const u32 physical = Field(input+0x8c);
        const u32 previous = Field(input+0x90);
        const u32 down = Field(input+0x94) & physical;
        if ((physical | previous) & zl) mask |= ArtShoulderAlias(false, physical);
        if (style == 1) {
            if ((physical | previous) & zr) mask |= ArtShoulderAlias(true, physical);
            constexpr u32 triple = r | a | b;
            if (SlotType(map, 0) && ((held & ~mask) & triple) == triple) {
                if ((edge & triple) && !(tail & triple)) key |= directions[0];
                artCapture.consumed |= triple;
            }
            if (down & zl) key |= directions[1];
            if (down & zr) key |= directions[2];
        } else if (style == 2 && (physical & zl)) {
            const u32 trigger = held & edge &
                ((SlotType(map, 0) ? x : 0u) | (SlotType(map, 1) ? a : 0u) | (SlotType(map, 2) ? b : 0u));
            if (trigger & x) key |= directions[0];
            if (trigger & a) key |= directions[1];
            if (trigger & b) key |= directions[2];
            artCapture.consumed |= trigger;
        }
    }
    mask |= tail | artCapture.consumed;
    if (key && style == 1 && !(key & (key - 1)))
        for (unsigned i = 0; i < 3; ++i)
            if (key == directions[i] && !SlotType(map, i)) key = 0;
    if (key) artPress = {player, body, map, key};
    if (!mask) return;
    // This player record belongs to the input update. Leave already clear lanes alone.
    if (held & mask) Field(pad) = held & ~mask;
    if (edge & mask) Field(pad+4) = edge & ~mask;
    const u32 both = mask | (mask << 16);
    const auto clear = [both](u32 p) __attribute__((always_inline)) {
        const auto old = Field(p);
        if (old & both) Field(p) = old & ~both;
    };
    clear(pad+8); clear(pad+12); clear(pad+16); clear(pad+20);
}

extern "C" __attribute__((used, noinline))
void ValorArtPadPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[5] = 0;
    frame->next = artPadSite + 4;
    const u32 player = frame->r[6], pad = frame->r[4];
    if (player != Field(localPlayer)) return;
    if (artPress.key) artPress = {};
    const u32 map = equippedArt.load(std::memory_order_acquire);
    const auto actor = ArtActor(player);
    const u32 active = ActiveArts(map, actor);
    if (!(active & 255u) || !ArtsOn() || pad - heldBits != actor.body || !InputAvailable()) {
        if (artCapture.player) artCapture = {};
        return;
    }
    ReadArtButtons(player, pad, active);
}
FRAME_REPLAY(ValorArtPadReplay, 0, ValorArtPadPolicy)

extern "C" __attribute__((naked, used)) void ValorArtTouchNative() {
    asm volatile("push {r4,r5,r6,lr}\nldr pc, =0x00b72d2c\n");
}

extern "C" __attribute__((used, noinline))
void ValorArtTouchPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorArtTouchNative);
    // Both touch cross layouts enter here, including the alternate PAD writer.
    if (frame->r[0] == 0x8000 || !(frame->r[1] & directionMask)) return;
    const u32 map = equippedArt.load(std::memory_order_acquire);
    if (!ArtStyle(map) && RouteArtPad(Field(localPlayer), map) && InputAvailable()) frame->next = frame->lr;
}
FRAME_REPLAY(ValorArtTouchReplay, 0, ValorArtTouchPolicy)

#include "valor_presentation.inc"
void TickSheatheCue(u32 player);
void TickSheatheChargeCue(u32 player);
void TickSheatheAttackCue(u32 player);
#include "valor_state.inc"
#include "valor_steps.inc"
#include "valor_sheathe.inc"
#include "valor_high_output.inc"
#include "valor_motion_routes.inc"
#include "valor_hunter_arts.inc"

constexpr u32 fastMorphSite = 0x00cac540, fastMorphWord = 0xe3550000;
constexpr u32 guardStrengthSite = 0x00b280e0, guardStrengthWord = 0xe59000f0;
constexpr u32 guardSharpnessSite = 0x00b01da0, guardSharpnessWord = 0xeb014875;
constexpr u32 guardStrengthFlag = 0x2000;
constexpr u16 fastMorphMotion = 0x0583;
constexpr float fastMorphGuardEnd = 28.0f;
Hook fastMorphHook, guardStrengthHook, guardSharpnessHook;

bool IsFastMorph(const Actor& actor) {
    return actor.player && Field<u8>(actor.weapon) == axeForm &&
        Field<u16>(actor.player + 0x244) == fastMorphMotion &&
        GpCircularEffectPolicy::FamilyFor(Field(actor.body + 0x370)) == GpCircularEffectPolicy::Fast;
}

extern "C" __attribute__((naked, used))
void ValorFastMorphNative() {
    asm volatile("cmp r5, #0\nldr pc, =0x00cac544\n");
}

extern "C" __attribute__((used, noinline))
void ValorFastMorphPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&ValorFastMorphNative);
    if (frame->r[5] != 1) return;
    const auto actor = Blade(frame->r[4]);
    if (!IsFastMorph(actor)) return;
    // The fast variant can use the native morph window latch. The action setter resets it.
    auto& phase = Field<u8>(actor.body + 7);
    if (phase > 1) return;
    const bool full = enabled.load(std::memory_order_acquire);
    const bool hybrid = !full && MixedRed(actor) &&
        (ChargeBladeGp::Settings() & GpCircularEffectPolicy::Fast);
    if (!phase) {
        // Shared GP opens at gate 1. Some native guard transitions still
        // have the action-setter bit at that point. Claim only this missed
        // case, respecting the GP switch and leaving existing windows alone.
        if (hybrid) {
            if (Field(actor.weapon + 0xf0) != 0x20000003u) return;
        } else if (!ValorActive(actor)) return;
    }
    if ((!full && !hybrid) || Field<float>(actor.player + 0x290) >= fastMorphGuardEnd) {
        Native<0x00b039b0>(actor.player, GpCircularEffectPolicy::WindowMask);
        phase = 2;
    } else if (!phase) {
        Native<0x00b56160>(actor.player, GpCircularEffectPolicy::WindowMask);
        phase = 1;
    }
}

// W14 06/1B and the mapped Y cancels guard through the first clip only.
bool NormalMorphGuard(const Actor& actor) {
    if (!actor.player || Field<u8>(actor.weapon) != axeForm ||
        Field<u16>(actor.player + 0x244) != 0x0592) return false;
    const auto action = Field(actor.body + 0x370);
    constexpr u32 mask = GpCircularEffectPolicy::WindowMask;
    return (action == 0x00060400 || action == 0x001b0400) &&
           (Field(actor.weapon + 0xf0) & mask) == mask;
}

bool FastMorphGuard(const Actor& actor) {
    constexpr u32 window = GpCircularEffectPolicy::WindowMask;
    return IsFastMorph(actor) && Field<u8>(actor.body + 7) <= 1 && Field<float>(actor.player + 0x290) < fastMorphGuardEnd &&
        (Field(actor.weapon + 0xf0) & window) == window;
}

extern "C" __attribute__((used, noinline))
void ValorGuardStrengthPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[0] = Field(frame->r[0] + 0xf0);
    frame->next = guardStrengthSite + 4;
    const auto actor = Blade(frame->r[6]);
    if (!enabled.load(std::memory_order_acquire)) {
        if (MixedRed(actor) && SwordStepGuard(actor)) frame->r[0] |= guardStrengthFlag;
        return;
    }
    // Let the native score helper apply the bonus and clamp without changing the GP window.
    if (ValorActive(actor)) {
        if (SwordStepGuard(actor) || SawGuard(actor)) frame->r[0] |= guardStrengthFlag;
    } else if (FastMorphGuard(actor) || NormalMorphGuard(actor)) {
        frame->r[0] &= ~guardStrengthFlag;
    }
}

extern "C" __attribute__((used, noinline))
void ValorGuardSharpnessPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = guardSharpnessSite + 4;
    if (!ValorActive(Blade(frame->r[0]))) {
        frame->lr = frame->next;
        frame->next = 0x00b53f7c;
    }
}

bool KeepValorGuardAction(SharedAdapter::ReplayFrame& frame) {
    if (frame.lr != nativeResultReturn || frame.r[1] != 5 || frame.r[2] - 3 > 1 || frame.r[3])
        return false;
    const auto actor = Blade(frame.r[0]);
    if (!SawGuard(actor)) {
        if (enabled.load(std::memory_order_acquire)) {
            if (!SwordStepGuard(actor) && !FastMorphGuard(actor) && !NormalMorphGuard(actor)) return false;
        } else {
            // Preserve native recoil on BOTH morph families regardless of tier.
            if (!MixedRed(actor) || !SwordStepGuard(actor)) return false;
        }
    }
    if (!Field<u8>(actor.weapon + 0x490)) return false;
    // This is the accepted result, after the native guard flag check.
    // Merely opening the GP or testing a direction must not inhibit X.
    // SwitchGroundCommands drops a pending 4:4C before the next evaluation.
    if (stepping.direction && SwordStepGuard(actor)) stepping.blocked = true;
    // Skipping recoil moves the guard stamina debit and sword charge credit to contact.
    Native<0x00b23b48>(actor.player);
    Native<0x00b1d2e8>(actor.player, ExtraRoutes(actor) ? 4 : 3);
    frame.next = frame.lr;
    return true;
}

bool UpdateSheatheDischarge(u32 player) {
    if (!player || sheatheDischarge.player != player) return false;
    const auto actor = Blade(player);
    if (SameTransition(sheatheDischarge, actor) && InAxeII(actor)) {
        if (!Field<u8>(actor.body + 5)) return false; // Run the native entry and its phial debit.
        if (Field<u16>(player + 0x244) == sheatheDischargeRow.first) {
            if (!Native<0x00af1d90, u32>(player)) return true;
            sheatheDischarge = {};
            return Play(actor, sheatheDischargeReady);
        }
    }
    sheatheDischarge = {};
    return false;
}

constexpr u32 guardSite = 0x00ca84a0, guardWord = 0xe5d11005;
constexpr u32 firstGuardCommand = 0xb9, weakReturnVariant = 3;
constexpr MotionRow weakReturnSlash{0xffff, 0, 0, 0x056c, 6, 4, 0x0102c5a0, 1, 1, 25};
constexpr MotionRow weakLandingSlash{0xffff, 0, 0, 0x056c, 14, 0, 0x0102c5a0, 1, 1, 25};
constexpr MotionRow guardOpenings[] = {
    {0x056a, 4, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0},
    {0x0570, 4, 10, 0xffff, 0, 0, 0, 0xff, 0xff, 0},
    {0x056a, 14, 10, 0xffff, 0, 0, 0, 0xff, 0xff, 0},
};
struct GuardSequence {
    Actor actor;
    u32 variant;
    bool started;
    float elapsed;
};
Hook guardHook;
GuardSequence guardSequence{};

bool PlayTimedWeakSlash(const Actor& actor, const MotionRow& row) {
    Native<0x00b0b4cc>(actor.player, 0u, 1u, 0u);
    Field<u8>(actor.body + 5) = Native<0x00b0cfd0, u32>(actor.player, &row, 0u, 0u);
    guardSequence = {};
    return true;
}

bool UpdateGuardSequence(u32 player) {
    if (!player || guardSequence.actor.player != player) return false;
    const auto actor = Blade(player);
    if (!SameTransition(actor, guardSequence.actor) || Field<u8>(actor.weapon) != 1 ||
        (Field(actor.body + 0x370) & 0xffffff00u) != 0x00330400u) {
        guardSequence = {};
        return false;
    }

    if (guardSequence.variant == weakReturnVariant) return PlayTimedWeakSlash(actor, weakReturnSlash);
    const auto& row = guardOpenings[guardSequence.variant];
    if (!guardSequence.started) {
        Native<0x00b0b4cc>(player, 0u, 1u, 0u);
        if (Play(actor, row)) {
            guardSequence.started = true;
            Field<u8>(actor.body + 5) = guardSequence.variant == 1 ? 1 : 2;
            return true;
        }
    } else if (Field<u16>(player + 0x244) == row.first) {
        const bool ready = guardSequence.variant == 1
            ? Native<0x00af31fc, u32>(player, 1u, 0u, 12.0f, 0.0f)
            : guardSequence.elapsed > 10.0f;
        if (!ready) {
            guardSequence.elapsed += Field<float>(player + 0x14);
            return true;
        }
        if (guardSequence.variant == 1) return PlayTimedWeakSlash(actor, weakLandingSlash);
    }

    guardSequence = {};
    Field<u8>(actor.body + 5) = 0; // Let the native W14 slash publish its own hit and commands.
    return false;
}

extern "C" __attribute__((used, noinline))
void ValorGuardPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    if (UpdateGuardSequence(frame->r[0])) {
        frame->next = 0x00ca84d0; // The W14 dispatcher has already saved its registers.
    } else {
        frame->r[1] = Field<u8>(frame->r[1] + 5);
        frame->next = guardSite + 4;
    }
}
FRAME_REPLAY(ValorGuardReplay, 0, ValorGuardPolicy)

void UpdateAxeEffects(const Actor& actor) {
    if (!session.chain.spent) return;
    const u32 particles = Field(0x01037c24), sound = Field(0x00fad88c);
    const bool draw = Heap(particles), play = Heap(sound);
    if (!draw && !play) return;
    for (u32 slot = 0; slot < 2; ++slot) {
        const u8 bit = 1u << slot;
        const float frame = hitProfiles[slot][0] | (u32(hitProfiles[slot][1]) << 8);
        if ((session.axeEffects & bit) ||
            !Native<0x00af31fc, u32>(actor.player, 0u, 0u, frame, 0.0f)) continue;

        if (draw) {
            ParticleRequest request{};
            Native<0x00bf2ed4>(&request);
            request.category = 0x10;
            request.index = 0;
            request.flags = 1;
            request.variant = Field<u8>(actor.weapon + 0x16c) == 1 ? 2 : 1;
            request.selector = 0;
            request.parent = actor.body + 0x5bf8;
            Native<0x00bee820>(particles, &request);
        }
        // Stock charged ED II pairs gaxe_001 with request 0x47 in the weapon sound bank.
        if (play)
            Native<0x002f7f48>(sound, 5u, 0x47u, actor.player, 8u, u32(Field<u8>(actor.body + 9)), -2);
        session.axeEffects |= bit;
    }
}

bool BeginIII(const Actor& actor) {
    const u32 player = actor.player;
    if (!Play(actor, openRow)) {
        if (session.chain.spent) ++Field<u8>(actor.weapon + 0x514);
        session.chain = {};
        return false;
    }
    session.returning = false;
    session.axeEffects = 0;
    ClearSwing(actor);
    Field(actor.weapon + 0xe8) &= ~0x20u;
    Native<0x00b53cec>(player, 0u, 0u);
    Field<u8>(actor.body + 6) = session.chain.spent;
    Field<u8>(player + pendingBurst) = session.chain.spent;
    return true;
}

bool BeginSlam(const Actor& actor) {
    if (!Play(actor, slamOpeningRow)) return false;
    ClearSwing(actor);
    Native<0x00b53cec>(actor.player, 0u, 0u);
    session.slamMotion = openingReturnII;
    return true;
}

void AdvanceSlam(const Actor& actor) {
    const u32 player = actor.player;
    if (!Native<0x00af1d90, u32>(player)) return;
    if (session.slamMotion == openingReturnII) {
        if (!Play(actor, slamReadyRow)) {
            Finish(actor);
            return;
        }
        Field<float>(player + 0x294) = 34.0f;
        session.slamMotion = slamReady;
        return;
    }

    // The two Valor lead-ins replace the opening of the native 4:1F slash.
    session = {};
    Native<0x00b05488>(player, 4u, 0x1fu, 0u);
    Native<0x00b0b4cc>(player, 0u, 1u, 0u);
    Native<0x00ca7a40>(player, 1u);
    Native<0x00b039b0>(player, 0x10u);
    Native<0x00b0cfd0>(player, &slamImpactRow, 1u, 0u);
    Field<u8>(actor.body + 5) = 2;
}

bool TryChain(const Actor& actor) {
    if (!HasSecondDischarge(actor) || (!enabled.load(std::memory_order_acquire) && !RedModeOn())) return false;
    const u32 player = actor.player;
    if (!ExtraRoutes(actor)) {
        if (SameTransition(session.actor, actor)) session.chain.buffered = false;
        return false;
    }
    const bool ordinary = InIISwing(actor);
    Bind(actor);
    const bool inIII = session.chain.stage == swing && Field<u16>(player + 0x244) == swingIII;
    if (!ordinary && !inIII) return false;

    if (!InputAvailable()) {
        session.chain.buffered = false;
        return false;
    }
    // B has its own command lane even when the native decoder resolves A on the same update.
    const auto buttons = Field<u16>(actor.body + 0x454) & ~resolvedB;
    const bool singleA = buttons == plainA;
    if (!session.chain.buffered && !singleA) return false;

    const u32 table = CommandTable(actor);
    const u32 stock = NativeTable(table);
    const float clock = Field<float>(player + 0x290);
    const bool emptySwing = ordinary ? stock == 0x0102bf86 : !session.chain.spent;
    if (emptySwing && clock >= edIIEmptySteps[0][8] && !Field<u8>(actor.weapon + 0x48a)) {
        const u32 grade = Native<0x00b0889c, u32>(player);
        if (grade <= 1 || grade == 5) return false;
    }

    const auto& highOutputCommand = ordinary ? edIIEmptySteps[1] : edIIIEmptySteps[1];
    if (clock >= highOutputCommand[8] && clock <= highOutputCommand[9]) {
        const bool scopedCache = ordinary ? table != stock && (stock == 0x0102bf86 || stock == 0x01029cb4)
                                          : table == ThirdSwingTable(true) || table == ThirdSwingTable(false);
        const u32 highSlot = ordinary || emptySwing ? 1u : 0u;
        const bool bufferedHighOutput = scopedCache && Field<u8>(actor.weapon + 0x10a + highSlot) == 1;
        const bool freshHighOutput = Field(actor.body + 0x3e4) & (1u << highOutputCommand[4]);
        // The native high-output row precedes the private A branch in both source swings.
        if (bufferedHighOutput || freshHighOutput) return false;
    }
    if (!HasValorMotions(player)) {
        session.chain.buffered = false;
        return false;
    }

    // This site runs before the stock cancel-table evaluator can consume the same A edge.
    const InputSample input{singleA ? (ordinary ? 1u << 31 : 1u << 6) : 0u,
                             clock, ordinary};
    const auto result = Step(actor, commandSample, &input);
    if (result == startIII) return BeginIII(actor);
    if (result == requestII) {
        ClearSwing(actor);
        Native<0x00b05488>(player, 4u, 0x13u, 0u); // Shared Q9, GP, then native setter.
        session.actor = actor;
        session.returning = true;
        return true;
    }
    return false;
}

bool UpdateIII(u32 player) {
    if (session.chain.stage == native || session.actor.player != player) return false;
    const auto actor = Blade(player);
    if (!SameTransition(session.actor, actor)) {
        session = {};
        return false;
    }
    const u16 motion = session.slamMotion ? session.slamMotion :
        session.chain.stage == opening ? openingIII : session.chain.stage == swing ? swingIII : recoveryIII;
    if (!InAxeII(actor)) {
        ClearSwing(actor);
        session = {};
        return false;
    }
    if ((!enabled.load(std::memory_order_acquire) && !RedModeOn()) || Field<u16>(player + 0x244) != motion) {
        Finish(actor);
        return true;
    }
    if (session.slamMotion) {
        AdvanceSlam(actor);
        return true;
    }

    if (session.chain.stage == swing) {
        UpdateAxeEffects(actor);
        Native<0x00ca875c>(player, 0u);
        if (Native<0x00af31fc, u32>(player, 0u, 0u, 70.0f, 0.0f) &&
            Step(actor, secondBurstWindow) == rearmBurst) {
            ClearContact(actor);
            Field<u8>(player + pendingBurst) = 1;
        }
    }
    if (!Native<0x00af1d90, u32>(player)) return true;
    switch (Step(actor, motionEnd)) {
        case startSwing:
            if (!Play(actor, swingRow)) {
                Finish(actor);
                break;
            }
            for (u32 slot = 0; slot < 2; ++slot) {
                Native<0x00b55dbc>(player, actor.weapon + hitSlot + hitStride * slot, &hitProfiles[0],
                                  slot, &hitShapes[0], session.chain.spent ? 0x87u : 7u);
            }
            break;
        case startRecovery:
            ClearSwing(actor);
            if (!Play(actor, recoverRow)) Finish(actor);
            break;
        case release:
            Finish(actor);
            break;
        default:
            break;
    }
    return true;
}

void Toggle(bool mixed = false) {
    auto& selected = mixed ? redMode : enabled;
    auto& other = mixed ? enabled : redMode;
    const bool next = !selected.load(std::memory_order_relaxed);
    other.store(false, std::memory_order_release);
    valorEpoch.fetch_add(1, std::memory_order_acq_rel);
    hybridTintOwner.store(0, std::memory_order_release);
    valorHud.store(0, std::memory_order_release);
    selected.store(next, std::memory_order_release);
}
}  // namespace

bool OnActionReplace(SharedAdapter::ReplayFrame& frame) {
    const u32 player = frame.r[0];
    const u32 move = frame.r[2];
    const bool manualCharge = move - 0x39 <= 1;
    const bool fastMorph = move == 0x0b || move == 0x1c;
    if (frame.r[1] == 4 && (manualCharge || fastMorph) &&
        enabled.load(std::memory_order_acquire)) {
        const auto actor = Blade(player);
        if (actor.player && (manualCharge || !ValorActive(actor))) {
            frame.next = frame.lr;
            return true;
        }
    }
    if (frame.lr == nativeCommandReturn && frame.r[1] == 4 && move == 0x10 && frame.r[3] == 0x4000 &&
        enabled.load(std::memory_order_acquire)) {
        // With player input locked, the evaluator can still deliver an automatic reaction from a stock table.
        const auto actor = Blade(player);
        const u32 table = actor.player ? CommandTable(actor) : 0;
        if (table == 0x0102c25c || table == 0x01029cb4) {
            frame.next = frame.lr;
            return true;
        }
    }
    if (KeepValorGuardAction(frame)) return true;
    RememberImpact(frame);
    RememberStowedOpening(frame);
    if (player && player == axeLight.actor.player) CloseAxeLight();
    if (player && player == earlyFlash.actor.player) earlyFlash = {};
    const auto* sawFollow = player && player == artPlayback.actor.player &&
        frame.lr == nativeCommandReturn && frame.r[1] == 4 && SawPlaying(player) ?
        SawContinuation(move) : nullptr;
    ArtReplaced(player);
    FinishOrdinaryCharge(player, frame.r[1], move);
    const bool sheatheChargeRelease = frame.r[1] == 4 && move == 0x22 && IsSheatheCharge(player);
    if (sheatheChargeRelease) TickSheatheChargeCue(player);
    if (player == stepAttack.actor.player) stepAttack = {};
    if (player == guardSequence.actor.player) guardSequence = {};
    if (player == sheatheDischarge.player) sheatheDischarge = {};
    if (player == highOutput.actor.player) highOutput = {};
    if (player == motionRoute.actor.player && !sheatheChargeRelease) {
        StopSheatheCue(motionRoute.bodyCue);
        motionRoute = {};
    }
    if (sawFollow) {
        const auto owner = Blade(player);
        if (owner.player) motionRoute = {owner, move, sawFollow, false, {}, 0, 0.f, 0.f};
    }
    const bool fromCommand = frame.lr == nativeCommandReturn;
    const bool swordChargeCommand = fromCommand && frame.r[1] == 4 &&
        (move == 0x0a || move == 0x34 || move == 0x35 || move == 0x38) &&
        enabled.load(std::memory_order_acquire);
    const bool nativeCommand = fromCommand && !frame.r[3];
    const bool hybridLoad = nativeCommand && frame.r[1] == 4 && move == 0x2f && RedModeOn();
    const bool dischargeCommand = nativeCommand && frame.r[1] == 4 && frame.r[2] == 0x29;
    const bool sheatheCommand = nativeCommand && frame.r[1] == 0 &&
        (frame.r[2] == standingSheathe || frame.r[2] == movingSheathe);
    const bool stepCommand = nativeCommand && frame.r[1] == 0 &&
        (frame.r[2] == 6 || frame.r[2] == 0x0d || frame.r[2] == 0x0e || frame.r[2] - firstStepCommand < 3 ||
         (frame.r[2] - 0x9e < 3 && RedModeOn()));
    const bool guardCommand = nativeCommand && frame.r[1] == 0 && frame.r[2] - firstGuardCommand <= weakReturnVariant;
    if (!player || (!dischargeCommand && !stepCommand && !sheatheCommand && !guardCommand && !sheatheChargeRelease &&
                    !swordChargeCommand && !hybridLoad &&
                    player != session.actor.player && player != stepping.actor.player &&
                    player != sheathing.actor.player && player != valorGauge.actor.player)) return false;
    const auto actor = Blade(player);
    if (guardCommand) {
        if (!actor.player || Field<u8>(actor.weapon) != 1 || Field<u8>(actor.body + drawnWeapon) != 1 ||
            !enabled.load(std::memory_order_acquire) || !InputAvailable()) {
            frame.next = frame.lr;
            return true;
        }
        guardSequence = {actor, frame.r[2] - firstGuardCommand, false, 0.0f};
        frame.r[1] = 4;
        frame.r[2] = 0x33;
    }
    if (stepCommand && frame.r[2] == 6 && actor.player && MatchesSheathe(actor) &&
        CommandTable(actor) == u32(sheatheContactRoll))
        Native<0x00ca7a40>(player, 0u);
    const bool sheatheAttack = fromCommand && frame.r[1] == 4 && MatchesSheathe(actor) &&
        CommandTable(actor) && CommandTable(actor) == SheatheCommandTable(actor);
    if (swordChargeCommand && actor.player && Field<u8>(actor.weapon) == 1 &&
        !sheatheAttack && !ValorActive(actor)) {
        // The native short release goes directly to the weak sword slash.
        frame.r[2] = 0x33;
    }
    NoteValorAction(actor, frame.r[1], frame.r[2], sheatheAttack || ContinueSheatheHighOutput(actor, frame));
    BindHighOutput(actor, frame, sheatheAttack);
    // Let the native load table resolve priority and buffer A. Decide at commit,
    // before the setter switches to axe. Never redirect another source of ED I.
    if (hybridLoad && actor.player && !enabled.load(std::memory_order_acquire) &&
        Field<u8>(actor.weapon) == 1 && CommandTable(actor) == 0x0102c808 &&
        Field<u16>(player + 0x244) == 0x0573 && NativeRed(actor) && InputAvailable() &&
        (Field<u16>(actor.body + 0x372) == 3 || Field<u16>(actor.body + 0x372) == 0x23)) {
        constexpr auto& row = overlay102c808[2];
        static_assert(row[0] == 4 && row[1] == 0x13 && row[2] == 0x1000, "Load into ED II");
        frame.r[2] = row[1];
        frame.r[3] = row[2];
        motionRoute = {actor, row[1], &loadToII, false, {}, 0, 0.0f, 0.0f};
    } else {
        BindMotionRoute(actor, frame, sheatheAttack, sheatheChargeRelease);
    }
    if (sheatheAttack && frame.r[1] == 4 && frame.r[2] == 0x13 &&
        Field<u8>(actor.weapon) == axeForm && HasSheatheMotion(actor, sheatheDischargeRow.first, 31))
        sheatheDischarge = actor;
    if (player == sheathing.actor.player && !SameTransition(sheathing.actor, actor)) ClearSheathe();
    if (fromCommand) StowForSheatheClimb(actor, frame);
    if (BindSheathe(actor, sheatheCommand)) frame.r[2] = standingSheathe;
    if (frame.lr == nativeCommandReturn && frame.r[1] == 4 && frame.r[2] == 0x1f &&
        InAxeII(actor) && SameTransition(session.actor, actor) && session.chain.stage == swing &&
        (CommandTable(actor) == ThirdSwingTable(true) || CommandTable(actor) == ThirdSwingTable(false)) &&
        Field<u16>(player + 0x244) == swingIII &&
        (enabled.load(std::memory_order_acquire) || RedModeOn()) && BeginSlam(actor)) {
        frame.next = frame.lr;
        return true;
    }
    // The two ED II tables share this native large-discharge row. Its logical
    // command 19 also accepts chords, so keep the resolved physical gesture.
    if (dischargeCommand && ExtraRoutes(actor)) {
        if (InAxeII(actor) && InIISwing(actor)) {
            // The overlay's high-output row only accepts X+A. The stock row also accepts A.
            const u32 table = CommandTable(actor);
            const auto buttons = Field<u16>(actor.body + 0x454) & ~resolvedB;
            const bool fromA = buttons ? buttons == plainA :
                SameTransition(session.actor, actor) && session.chain.stage == native && session.chain.buffered;
            if ((table == 0x0102bf86 || table == 0x01029cb4) && fromA &&
                InputAvailable() && HasValorMotions(player)) {
                Bind(actor);
                // A native submission shares the same ROMFS-derived timing as the primary route.
                const InputSample input{buttons == plainA ? 1u << 31 : 0u,
                                        Field<float>(player + 0x290), true};
                if (Step(actor, commandSample, &input) == startIII && BeginIII(actor)) {
                    frame.next = frame.lr;
                    return true;
                }
            }
        }
    }
    if (player == stepping.actor.player && !SameTransition(stepping.actor, actor)) stepping = {};
    if (HandleStepReplacement(frame, actor, stepCommand)) return true;
    if (player != session.actor.player) return false;
    if (session.chain.stage != native && SameTransition(session.actor, actor))
        ClearSwing(session.actor);
    session = {};
    return false;
}

extern "C" __attribute__((used, noinline))
void ValorCommandPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = commandNext;
    if (!(frame->cpsr & (1u << 30))) return; // Original BLEQ at 0xAFD720.
    frame->lr = commandNext;
    if (!TryArt(frame->r[0])) {
        const auto actor = Blade(frame->r[0]);
        if (artPlayback.motion == sawMotion && actor.player && SawPlaying(actor.player) && OwnsArt(actor)) {
            PrepareSawCommands(actor);
            frame->next = 0x00af6538;
            return;
        }
        if (TryChain(actor)) return;
        if (sheathing.actor.player && MatchesSheathe(actor)) {
            PrepareSheatheCommands(actor);
        } else {
            PrepareStepCommands(actor);
        }
        frame->next = 0x00af6538;
    }
}

extern "C" __attribute__((used, noinline))
void ValorAirLaunchPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = airLaunchSite + 4;
    frame->next = frame->r[2];
    if (!enabled.load(std::memory_order_acquire) || !Blade(frame->r[0]).player) return;

    // This shared launch uses the same delayed command table in either weapon form.
    Native<0x00b53cec>(frame->r[0], u32(commonAirLaunch), 10u);
    frame->next = frame->lr;
}

extern "C" __attribute__((used, noinline))
void ValorAerialMorphPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = aerialMorphSite + 4;
    frame->r[10] = 0x05a3;
    const u32 variant = frame->r[7];
    if (variant != 1 && variant != 2) return;
    const auto actor = Blade(frame->r[4]);
    if (!actor.player) return;
    const auto action = Field(actor.body + 0x370) & 0xffffff00u;
    if (!AerialSwordMorph(action) || (variant == 1) != (action == 0x00320400u)) return;

    if (Field<u8>(actor.body + 5) != 0) {
        // Keep the native airborne crossing predicate on the motion already bound.
        if (Field<u16>(actor.player + 0x244) == aerialMorphMotion) frame->r[10] = aerialMorphMotion;
        return;
    }
    // The stowed draw is available before activation. Drawn R still needs blue shield.
    if (!enabled.load(std::memory_order_acquire) || (!StowedAirMorph(actor) && !ValorActive(actor))) return;
    const u32 bank = Field(actor.player + 0xc18);
    const u32 header = Heap(bank) ? Native<0x00cbc69c, u32>(bank, aerialMorphMotion & 0xff) : 0u;
    if (Heap(header) && Field(header + 4) == 21 && Field(header + 8) == 13)
        frame->r[10] = aerialMorphMotion;
}

extern "C" __attribute__((used, noinline))
void ValorLandingPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    // Only the end of the first clip reaches this instruction. MHXX asks the floor first here.
    frame->r[1] = 0x05a0;
    frame->next = landingSite + 4;
    const u32 variant = frame->r[7];
    if (variant > 2 || !enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[4]);
    if (!actor.player || Field<u8>(actor.body + 5) != 1) return;
    constexpr u32 actions[] = {0x00170400, 0x00320400, 0x004d0400};
    const auto motion = Field<u16>(actor.player + 0x244);
    if ((Field(actor.body + 0x370) & 0xffffff00u) != actions[variant] ||
        motion != (variant ? aerialMorphMotion : 0x05a2)) return;
    if (Native<0x00b2a3f4, u32>(actor.player, 0u, 0.0f)) {
        frame->next = 0x00cac0d8;  // Native touch-down, registration and table 25.
        return;
    }
    // Reproduce the native fall start once and continue after the already evaluated floor test.
    Native<0x00af54b4>(actor.player, 0x05a0u, 0.0f, 0.0f);
    if (variant == 2) Field<float>(actor.weapon + 0x1c) = -14.0f;
    Native<0x00b066dc>(actor.player, variant == 2 ? 0x21u : 0x10u, 3u, 0u);
    Field<u8>(actor.body + 6) = 1;
    Field<u8>(actor.body + 7) = 1;
    frame->next = 0x00cac21c;
}
FRAME_REPLAY(ValorLandingReplay, 0, ValorLandingPolicy)

extern "C" __attribute__((used, noinline))
void ValorImpactAirSetupPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = impactAirSetupSite + 4;
    frame->next = 0x00b233a8;
    if (!enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[0]);
    if (!actor.player || !IsLongImpactFlight(actor) || Field<s16>(actor.body + 0x34c) <= 0) return;
    const auto previous = impactReentry;
    impactReentry = {};
    if (SameTransition(previous.actor, actor) && previous.action == Field<u16>(actor.body + 0x372) &&
        previous.epoch == valorEpoch.load(std::memory_order_acquire)) {
        // MHXX 40:8D/8E uses a quarter gravity step, not a second launch impulse.
        // Keep native yaw, horizontal speed and flag setup, skipping only the 60-clock assignment.
        Field<float>(actor.weapon + 0x1c) = Field<float>(actor.weapon + 0x2c) * 0.25f;
        Field<float>(actor.weapon + 0x38) = 15.0f;
        frame->lr = 0x00b32464;
    }
    Native<0x00b53cec>(actor.player, ImpactAirTable(actor), 10u);
}

extern "C" __attribute__((used, noinline))
void ValorImpactAirUpdatePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = impactAirUpdateSite + 4;
    frame->next = frame->r[2];
    if (!enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[0]);
    // Keep the source table across the stock late follow-up refresh.
    if (actor.player && IsImpactAirTable(CommandTable(actor))) frame->next = frame->lr;
}

extern "C" __attribute__((naked, used))
void ValorStepNativeUpdate() {
    asm volatile("push {r4, r5, lr}\nldr pc, =0x00afb588\n");
}

extern "C" __attribute__((used, noinline))
void ValorStepUpdatePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = (UpdateArt(frame->r[0]) || UpdateStep(frame->r[0]) || UpdateSheathe(frame->r[0]))
        ? frame->lr : reinterpret_cast<u32>(&ValorStepNativeUpdate);
}

extern "C" __attribute__((naked, used))
void ValorNativeUpdate(u32, u32) {
    asm volatile("push {r4-r11, lr}\nldr pc, =0x00caa494\n");
}

extern "C" __attribute__((used, noinline))
void ValorUpdatePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 player = frame->r[0];
    frame->next = frame->lr;
    if (UpdateSheatheDischarge(player) || UpdateIII(player)) return;

    const auto actor = Blade(player);
    if (!InAxeII(actor) || Field<u8>(actor.body + 5) != 1) {
        frame->next = reinterpret_cast<u32>(&ValorNativeUpdate);
        return;
    }

    const u16 ready = Field<u16>(player + 0x244);
    const bool fromLoad = ready == loadToII.row.first && motionRoute.route == &loadToII && MatchesMotionRoute(player);
    const bool fromThird = ready == returnRow.first && session.returning && SameTransition(session.actor, actor);
    // A committed load keeps its first hit at 48 if red expires during 0577.
    if ((!enabled.load(std::memory_order_acquire) && !(RedModeOn() && (fromLoad || fromThird))) ||
        (!fromLoad && !fromThird && ready != sheatheDischargeReady.first && ready != slamReady) ||
        !Native<0x00af1d90, u32>(player)) {
        frame->next = reinterpret_cast<u32>(&ValorNativeUpdate);
        return;
    }

    ValorNativeUpdate(player, frame->r[1]);
    if (!SameTransition(actor, Blade(player)) || !InAxeII(actor) || !InIISwing(actor)) return;

    const auto firstHit = actor.weapon + hitSlot;
    if (!Field<u8>(firstHit + 5)) return;
    const float clock = Field<float>(player + 0x290);
    auto& delay = Field<float>(firstHit + 0x54);
    auto& duration = Field<float>(firstHit + 0x58);
    if (fromLoad || fromThird) {
        // Both MHXX transitions start the swing early and register its first hit at clock 48.
        const float start = fromLoad ? loadToII.row.start1 : returnRow.start1;
        if (clock == start && delay == 46.0f - start && duration == 12.0f)
            delay = 48.0f - start;
    } else if (clock == 48.0f && delay == 0.0f && duration == 10.0f) {
        // MH4G clips two clocks when entering the native swing at 48.
        duration = 12.0f;
    }
}

extern "C" __attribute__((naked, used))
void ValorDescriptorNative() {
    asm volatile("str r1, [sp]\nldr pc, =0x00caa4c0\n");
}

extern "C" __attribute__((used, noinline))
void ValorDescriptorPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&ValorDescriptorNative);
    if (frame->r[1] != stockRow) return;
    if (session.returning && frame->r[4] == session.actor.player)
        frame->r[1] = reinterpret_cast<u32>(&returnRow);
    else if (frame->r[4] == sheatheDischarge.player && SameTransition(sheatheDischarge, Blade(frame->r[4])))
        frame->r[1] = reinterpret_cast<u32>(&sheatheDischargeRow);
}

FRAME_REPLAY(ValorCommandReplay, 0, ValorCommandPolicy)
FRAME_REPLAY(ValorAirLaunchReplay, 0, ValorAirLaunchPolicy)
FRAME_REPLAY(ValorAerialMorphReplay, 0, ValorAerialMorphPolicy)
FRAME_REPLAY(ValorImpactAirSetupReplay, 0, ValorImpactAirSetupPolicy)
FRAME_REPLAY(ValorImpactAirUpdateReplay, 0, ValorImpactAirUpdatePolicy)
FRAME_REPLAY(ValorStepUpdateReplay, 0, ValorStepUpdatePolicy)
FRAME_REPLAY(ValorUpdateReplay, 0, ValorUpdatePolicy)
FRAME_REPLAY(ValorDescriptorReplay, 0, ValorDescriptorPolicy)
FRAME_REPLAY(ValorFastMorphReplay, 0, ValorFastMorphPolicy)
FRAME_REPLAY(ValorGuardStrengthReplay, 0, ValorGuardStrengthPolicy)
FRAME_REPLAY(ValorGuardSharpnessReplay, 0, ValorGuardSharpnessPolicy)


// A missing, mismatched or unsupported language pair disables native START.
// Do not leave an inaccessible moveset active after this one-time decision.
void RejectKit() {
    rejectedKit.store(true, std::memory_order_release);
    installed.store(false, std::memory_order_release);
    artHud.store(0, std::memory_order_release);
    enabled.store(false, std::memory_order_release);
    redMode.store(false, std::memory_order_release);
}

// Q17 lays out the upper HUD before the Valor sprite is refreshed.
extern "C" __attribute__((used, noinline)) bool ValorBlueShieldRequested() {
    if (HybridShieldOwner()) return true; // Both custom colours use the same Q17 reservation.
    constexpr u32 mask = hudVisible | hudBlueShield;
    const u32 state = valorHud.load(std::memory_order_acquire);
    return (state & mask) == mask && (state & (hudVisible - 1)) <= 1000 &&
           enabled.load(std::memory_order_acquire) &&
           Field(localPlayer) == valorHudOwner.load(std::memory_order_relaxed);
}

u32 Choice(bool art) {
    if (!installed.load(std::memory_order_acquire)) return ~0u;
    return art ? equippedArt.load(std::memory_order_acquire) & 3u
               : u32(enabled.load(std::memory_order_acquire));
}

u32 StockLight() {
    if (!installed.load(std::memory_order_acquire)) return ~0u;
    return stockLightGeneration.load(std::memory_order_acquire) & 1u;
}

u32 SpinLight() {
    return installed.load(std::memory_order_acquire) ? spinLightGeneration.load(std::memory_order_acquire) & 1u : ~0u;
}

u32 PhialLight() {
    return installed.load(std::memory_order_acquire) ? phialLightGeneration.load(std::memory_order_acquire) & 1u : ~0u;
}

u32 RedMode() {
    return installed.load(std::memory_order_acquire) ? u32(redMode.load(std::memory_order_acquire)) : ~0u;
}

u32 ArtsEnabled() {
    return installed.load(std::memory_order_acquire) ? artGeneration.load(std::memory_order_acquire) & 1u : ~0u;
}

u32 ArtLayout() {
    return installed.load(std::memory_order_acquire) ? ArtStyle(equippedArt.load(std::memory_order_acquire)) : ~0u;
}

u32 ArtSlot(u32 slot) {
    if (!installed.load(std::memory_order_acquire) || slot >= 4) return ~0u;
    return SlotType(equippedArt.load(std::memory_order_acquire), slot);
}

void ChangeChoice(u32 id) {
    if (!installed.load(std::memory_order_acquire)) return;
    if (id == 42) Toggle();
    else if (id == 48) stockLightGeneration.fetch_add(1, std::memory_order_acq_rel);
    else if (id == 49) phialLightGeneration.fetch_add(1, std::memory_order_acq_rel);
    else if (id == 55) spinLightGeneration.fetch_add(1, std::memory_order_acq_rel);
    else if (id == 50) Toggle(true);
    else if (id == 51) CycleArtLayout();
    else if (id == 52) {
        // Invalidate a captured button without changing any slot or layout.
        equippedArt.store(Revised(equippedArt.load(std::memory_order_relaxed)), std::memory_order_release);
        artGeneration.fetch_add(1, std::memory_order_acq_rel);
        artHud.store(0, std::memory_order_release);
    } else SelectArt((id & 255u) - 43, id >> 8);
}

void Install(bool native) {
    const bool ready = native && SharedAdapter::NativeWord(artPadSite, artPadWord)
        && SharedAdapter::NativeWord(artTouchSite, artTouchWord)
        && SharedAdapter::NativeWord(commandSite, 0x0bffe384)
        && SharedAdapter::NativeWord(updateSite, updatePrologue)
        && SharedAdapter::NativeWord(rowSite, 0xe58d1000)
        && SharedAdapter::NativeWord(airLaunchSite, airLaunchWord)
        && SharedAdapter::NativeWord(aerialMorphSite, aerialMorphWord)
        && SharedAdapter::NativeWord(landingSite, landingWord)
        && SharedAdapter::NativeWord(impactAirSetupSite, impactAirSetupWord)
        && SharedAdapter::NativeWord(impactAirUpdateSite, impactAirUpdateWord)
        && SharedAdapter::NativeWord(stepUpdateSite, stepUpdateWord)
        && SharedAdapter::NativeWord(stepAttackSite, stepAttackWord)
        && SharedAdapter::NativeWord(stepSoundConditionSite, stepSoundConditionWord)
        && SharedAdapter::NativeWord(guardSite, guardWord)
        && SharedAdapter::NativeWord(incomingSite, incomingWord)
        && SharedAdapter::NativeWord(contactProtectSite, contactProtectWord)
        && SharedAdapter::NativeWord(contactDropSite, contactDropWord)
        && SharedAdapter::NativeWord(slideSoundSite, slideSoundWord)
        && SharedAdapter::NativeWord(sheathePartSite, sheathePartWord)
        && SharedAdapter::NativeWord(mountSite, mountWord)
        && SharedAdapter::NativeWord(sheatheWalkSite, sheatheWalkWord)
        && SharedAdapter::EffectPathMatches()
        && SharedAdapter::NativeWord(valorEffectUnregisterSite, valorEffectUnregisterWord)
        && SharedAdapter::NativeWord(valorHudSite, valorHudWord)
        && SharedAdapter::NativeWord(valorRosterSite, valorRosterWord)
        && SharedAdapter::PlayerClockMatches()
        && SharedAdapter::NativeWord(valorAttackSite, valorAttackWord)
        && SharedAdapter::NativeWord(valorHitSite, valorHitWord)
        && SharedAdapter::NativeWord(valorInitSite, valorInitWord)
        && SharedAdapter::NativeWord(valorPowerGateSite, valorPowerGateWord)
        && SharedAdapter::NativeWord(valorPowerTierSite, valorPowerTierWord)
        && SharedAdapter::NativeWord(shieldChargeSite, shieldChargeWord)
        && SharedAdapter::NativeWord(fastMorphSite, fastMorphWord)
        && SharedAdapter::NativeWord(guardStrengthSite, guardStrengthWord)
        && SharedAdapter::NativeWord(guardSharpnessSite, guardSharpnessWord)
        && SharedAdapter::NativeWord(motionRowSite, motionRowWord)
        && SharedAdapter::NativeWord(axeAdvanceSite, axeAdvanceWord)
        && SharedAdapter::NativeWord(thrustChargeSite, thrustChargeWord)
        && SharedAdapter::NativeWord(sheatheChargeEffectSite, sheatheChargeEffectWord)
        && SharedAdapter::NativeWord(sheatheMorphFlashSite, sheatheMorphFlashWord)
        && SharedAdapter::NativeWord(valorSweepSite, valorSweepWord)
        && SharedAdapter::NativeWord(slideSurfaceSite, slideSurfaceWord)
        && SharedAdapter::NativeWord(morphWaitSite, morphWaitWord)
        && PhialFxReady()
        && ChargeSitesReady()
        && HighOutputSitesReady()
        && SharedAdapter::AttachPlayerClock()
        && SharedAdapter::AttachReplay(artPadHook, artPadSite, artPadWord, u32(&ValorArtPadReplay))
        && SharedAdapter::AttachReplay(artTouchHook, artTouchSite, artTouchWord, u32(&ValorArtTouchReplay))
        && SharedAdapter::AttachReplay(commandHook, commandSite, 0x0bffe384, u32(&ValorCommandReplay))
        && SharedAdapter::AttachReplay(updateHook, updateSite, updatePrologue, u32(&ValorUpdateReplay))
        && SharedAdapter::AttachReplay(rowHook, rowSite, 0xe58d1000, u32(&ValorDescriptorReplay))
        && SharedAdapter::AttachReplay(airLaunchHook, airLaunchSite, airLaunchWord, u32(&ValorAirLaunchReplay))
        && SharedAdapter::AttachReplay(aerialMorphHook, aerialMorphSite, aerialMorphWord, u32(&ValorAerialMorphReplay))
        && SharedAdapter::AttachReplay(landingHook, landingSite, landingWord, u32(&ValorLandingReplay))
        && SharedAdapter::AttachReplay(impactAirSetupHook, impactAirSetupSite, impactAirSetupWord,
                                       u32(&ValorImpactAirSetupReplay))
        && SharedAdapter::AttachReplay(impactAirUpdateHook, impactAirUpdateSite, impactAirUpdateWord,
                                       u32(&ValorImpactAirUpdateReplay))
        && SharedAdapter::AttachReplay(stepUpdateHook, stepUpdateSite, stepUpdateWord, u32(&ValorStepUpdateReplay))
        && SharedAdapter::AttachReplay(stepAttackHook, stepAttackSite, stepAttackWord, u32(&ValorStepAttackReplay))
        && SharedAdapter::AttachReplay(stepSoundConditionHook, stepSoundConditionSite, stepSoundConditionWord,
                                       u32(&ValorStepSoundConditionReplay))
        && SharedAdapter::AttachReplay(guardHook, guardSite, guardWord, u32(&ValorGuardReplay))
        && SharedAdapter::AttachReplay(incomingHook, incomingSite, incomingWord, u32(&ValorSheatheIncomingReplay))
        && SharedAdapter::AttachReplay(contactProtectHook, contactProtectSite, contactProtectWord,
                                      u32(&ValorContactProtectReplay))
        && SharedAdapter::AttachReplay(contactDropHook, contactDropSite, contactDropWord, u32(&ValorContactDropReplay))
        && SharedAdapter::AttachReplay(slideSoundHook, slideSoundSite, slideSoundWord, u32(&ValorSlideSoundReplay))
        && SharedAdapter::AttachReplay(mountHook, mountSite, mountWord, u32(&ValorMountReplay))
        && SharedAdapter::AttachReplay(sheathePartHook, sheathePartSite, sheathePartWord, u32(&ValorSheathePartReplay))
        && SharedAdapter::AttachReplay(sheatheWalkHook, sheatheWalkSite, sheatheWalkWord,
                                      u32(&ValorSheatheWalkReplay))
        && SharedAdapter::AttachEffectPath(u32(&ValorSheatheEffectReplay))
        && SharedAdapter::AttachReplay(valorEffectUnregisterHook, valorEffectUnregisterSite, valorEffectUnregisterWord,
                                      u32(&ValorEffectUnregisterReplay))
        && SharedAdapter::AttachReplay(sheatheMorphFlashHook, sheatheMorphFlashSite, sheatheMorphFlashWord,
                                      u32(&ValorSheatheMorphFlashReplay))
        && SharedAdapter::AttachReplay(valorSweepHook, valorSweepSite, valorSweepWord, u32(&ValorSheatheSweepReplay))
        && SharedAdapter::AttachReplay(slideSurfaceHook, slideSurfaceSite, slideSurfaceWord, u32(&ValorSlideSurfaceReplay))
        && SharedAdapter::AttachReplay(valorHudHook, valorHudSite, valorHudWord, u32(&ValorHudReplay))
        && SharedAdapter::AttachReplay(valorRosterHook, valorRosterSite, valorRosterWord, u32(&ValorRosterOriginReplay))
        && SharedAdapter::AttachReplay(valorAttackHook, valorAttackSite, valorAttackWord, u32(&ValorAttackReplay))
        && SharedAdapter::AttachReplay(valorHitHook, valorHitSite, valorHitWord, u32(&ValorHitReplay))
        && SharedAdapter::AttachReplay(valorInitHook, valorInitSite, valorInitWord, u32(&ValorInitReplay))
        && SharedAdapter::AttachReplay(valorPowerGateHook, valorPowerGateSite, valorPowerGateWord,
                                       u32(&ValorPowerGateReplay))
        && SharedAdapter::AttachReplay(valorPowerTierHook, valorPowerTierSite, valorPowerTierWord,
                                       u32(&ValorPowerTierReplay))
        && SharedAdapter::AttachReplay(shieldChargeHook, shieldChargeSite, shieldChargeWord,
                                       u32(&ValorShieldChargeReplay))
        && SharedAdapter::AttachReplay(fastMorphHook, fastMorphSite, fastMorphWord, u32(&ValorFastMorphReplay))
        && SharedAdapter::AttachReplay(guardStrengthHook, guardStrengthSite, guardStrengthWord,
                                       u32(&ValorGuardStrengthReplay))
        && SharedAdapter::AttachReplay(guardSharpnessHook, guardSharpnessSite, guardSharpnessWord,
                                       u32(&ValorGuardSharpnessReplay))
        && SharedAdapter::AttachReplay(motionRowHook, motionRowSite, motionRowWord, u32(&ValorMotionRowReplay))
        && SharedAdapter::AttachReplay(axeAdvanceHook, axeAdvanceSite, axeAdvanceWord, u32(&ValorAxeAdvanceReplay))
        && SharedAdapter::AttachReplay(thrustChargeHook, thrustChargeSite, thrustChargeWord, u32(&ValorThrustChargeReplay))
        && SharedAdapter::AttachReplay(sheatheChargeEffectHook, sheatheChargeEffectSite, sheatheChargeEffectWord,
                                       u32(&ValorSheatheChargeEffectReplay))
        && SharedAdapter::AttachReplay(morphWaitHook, morphWaitSite, morphWaitWord, u32(&ValorMorphWaitReplay))
        && AttachPhialFx()
        && AttachChargeSites()
        && AttachHighOutput()
        && SharedAdapter::AttachActionSetter();
    // A mismatched stun store must not take the existing actions or other modules offline.
    if (ready) SharedAdapter::AttachReplay(blueImpactHook, blueImpactSite, 0xe5847278, u32(&ValorImpactKOReplay));
    // Start with stock controls. Only a saved style may opt in after installation.
    enabled.store(false, std::memory_order_release);
    redMode.store(false, std::memory_order_release);
    installed.store(ready, std::memory_order_release);
    if (rejectedKit.load(std::memory_order_acquire)) RejectKit();
}
}  // namespace ValorED
