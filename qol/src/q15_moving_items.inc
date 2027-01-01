#include "replay_frame.hpp"
#include "shared_action_setter.hpp"

#include <atomic>

namespace MovingItems {
using namespace CTRPluginFramework;
using SharedAdapter::ReplayFrame;

namespace {
constexpr u32 localPlayer = 0x0106c3f4;
constexpr u32 bodyOffset = 0xe30, workOffset = 0xa29c;
constexpr u32 action = 0x372, motion = 0x244, gait = 0x374;
constexpr u32 primaryFrame = 0x28c, secondaryFrame = 0x3bc;
constexpr u16 noMotion = 0xffff, idleOverlay = 0x01, walkOverlay = 0x04;
constexpr u16 vaultMotion = 0x46, fallMotion = 0x0f, landingMotion = 0x10, stopLandingMotion = 0x3e;
constexpr float walkTravelPerClock = 2.837f;
constexpr float maximumShortDrop = 180.0f;
// Both stock rigs lift the head around frame 18. The gulp stays at the frame 36 pose.
constexpr float bottleCheckPose = 18.0f, sipPose = 36.0f, lastSipPose = 44.0f;
constexpr float bottleCheckClock = 12.0f, sipClock = 30.0f;
constexpr u32 sparkVariant = 0x20, instantSparkVariant = 0x40;
constexpr u16 sparkRow = 13, instantSparkRow = 14;
constexpr float sparkHeight = -4.0f;
constexpr u32 potionGreen = 0x01099188;
constexpr u32 gulpCue = 0x19;
// The single automatic short climb from the stock sheathed command table.
constexpr u16 shortLedge[][11] = {
    {0, 4, 0x0c, 0x8020, 0x31c7, 0x4e39, 0, 5, 0, 0, 0},
    {0xff},
};

template<class T = u32>
volatile T& Field(u32 address) { return *reinterpret_cast<volatile T*>(address); }

template<u32 Address, class Result = void, class... Args>
Result Native(Args... args) { return reinterpret_cast<Result(*)(Args...)>(Address)(args...); }

bool GameObject(u32 address) {
    return !(address & 3u) && address >= 0x08000000 && address < 0x0ffd0000;
}

struct Actor { u32 player, body, work; };

Actor LocalActor(u32 player) {
    if (!GameObject(player) || Field(localPlayer) != player)
        return {};
    const auto body = Field(player + bodyOffset), work = Field(player + workOffset);
    if (!GameObject(body) || !GameObject(work)) return {};
    // Equipment categories 7..20. All four bowgun class paths share one constructor.
    static constexpr u32 hunterTypes[] = {
        0x00e4e7b8, 0x00e4e928, 0x00e4ea98, 0x00e4ec08, 0x00e4ed78, 0x00e4ed78, 0x00e4eee8,
        0x00e4f058, 0x00e4f1c8, 0x00e4f338, 0x00e4f4a8, 0x00e4f618, 0x00e4f788, 0x00e4f8f8,
    };
    const unsigned kind = unsigned(Field<u8>(body + 0x1c0)) - 7u;
    if (kind >= sizeof(hunterTypes) / sizeof(*hunterTypes) || Field(player) != hunterTypes[kind])
        return {};
    return {player, body, work};
}

// Timings use normal-speed 60 Hz game clocks. The native skill rate is applied
// to the whole action. The original item decides the effect and total dose.
struct Timing {
    u16 motion, use, recover, end, fullCheck;
    u8 firstNumerator, firstDenominator;
};
constexpr Timing quickPotion{0x206, 50, 202, 210, 150, 3, 5};
constexpr Timing greatPotion{0x206, 60, 242, 252, 180, 3, 10};
constexpr Timing drink{0x206, 52, 52, 84, 0, 0, 1};
constexpr Timing quickBite{0x206, 60, 60, 96, 0, 0, 1};
constexpr Timing roast{0x210, 110, 110, 150, 0, 0, 1};
// 0211 is the native deodorant toss gesture. Q15 uses only its pose.
constexpr Timing powder{0x211, 64, 64, 98, 0, 0, 1};

const Timing* ItemTiming(u16 item) {
    switch (item) {
        case 8: case 0x301: return &quickPotion;
        case 9: case 0x302: return &greatPotion;
        case 0x0a: case 0x0b: case 0x0c: case 0x0d: case 0x0e: case 0x0f:
        case 0x10: case 0x11: case 0x13: case 0x14: case 0x16: case 0x17:
        case 0x1a: case 0x1f: return &drink;
        case 0x12: case 0x15: case 0x1b: case 0x1c: case 0x1d: case 0x35:
        case 0xb1: case 0xb2: case 0xbd: case 0xbe: case 0xbf:
        case 0xc0: case 0xc1: case 0xc2: case 0xc3:
        case 0xc5: case 0xc6: case 0xc7: case 0xc8:
        case 0xfd: case 0x303: case 0x309: case 0x313: case 0x314: case 0x315: case 0x36d:
        case 0x6c0: case 0x6c7: return &quickBite;
        case 0x2c: case 0x30: case 0x31: case 0x32: case 0x33: case 0x34:
        case 0xe8: case 0xf0: case 0xf1: return &roast;
        case 0x22: case 0x6b3: case 0x6c4: case 0x6c5: return &powder;
        default: return nullptr;
    }
}

struct EffectOwner { u32 manager, object, index, serial, player; };
enum class Climb : u8 { None, Crossing, Resume, Falling, Landing };
struct Use {
    Actor actor;
    const Timing* timing;
    u32 slot, walkSource, idleSource;
    u16 item, actionId, finalPose, overlay = noMotion;
    float clock, skillRate, writtenRate, finish;
    unsigned pending, delivered;
    bool settling, committed, stowing, gulpPlayed;
    EffectOwner sparks;
    float pace, resumePose, originalGaitRate, writtenGaitRate;
    bool ownsGaitRate, customRecovery, openingIssued;
    Climb climb;
    u32 climbSource;
    EffectOwner recoveryPalette;
    u32 recoveryColor;
    bool startedHurt, awaitingBar, starsDone;
    unsigned lastForecast;
    float starBorn;
};
// Actor, animation and effect ownership are confined to the native game thread.
Use use{};
std::atomic<bool> enabled{false};
std::atomic<u32> previewDose{0};
// The HUD only acknowledges the local green pane. It never writes an effect.
std::atomic<u32> pendingBarPlayer{0};
struct MotionMask { u32 clip[0x38 / 4], tracks[21][0x24 / 4]; };
MotionMask villageWalk{}, villageStand{}, climbUpper{};
alignas(4) u8 villageKeys[0x1400];
bool villageLoaded = false;

bool OwnsActor(u32 player) {
    const auto now = LocalActor(player);
    return now.player && now.player == use.actor.player && now.body == use.actor.body
        && now.work == use.actor.work;
}

bool AssetReadable(u32 address, u32 bytes) {
    // Native asset data can reside in the linear heap.
    MemInfo info;
    PageInfo page;
    return address >= 0x100000 && !(address & 3u)
        && R_SUCCEEDED(svcQueryMemory(&info, &page, address)) && info.state != MEMSTATE_FREE
        && (info.perm & MEMPERM_READ) && info.base_addr <= address
        && u64(address) + bytes <= u64(info.base_addr) + info.size;
}

u32 BankClip(u32 bank, unsigned index) {
    if (!AssetReadable(bank, 0x68) || Field(bank) != 0x00e3d6f8) return 0;
    const auto table = Field(bank + 0x64);
    if (!AssetReadable(table, 8 + (index + 1) * 4) || Field(table) != 0x00544d4c
        || Field<u16>(table + 4) != 0x43) return 0;
    const auto clip = Native<0x00cbc69c, u32>(bank, index);
    return AssetReadable(clip, sizeof(MotionMask::clip)) ? clip : 0;
}

u32 Clip(u32 player, u16 id) {
    return BankClip(Field(player + 0xc04 + (id >> 8) * 4), id & 0xffu);
}

bool CopyPose(u32 clip, MotionMask& result) {
    if (!clip || Field(clip + 4) != 21) return false;
    const auto tracks = Field(clip);
    if (!AssetReadable(tracks, sizeof(result.tracks))) return false;
    for (unsigned i = 0; i < 21; ++i)
        for (unsigned j = 0; j < 9; ++j)
            result.tracks[i][j] = Field(tracks + i * 0x24 + j * 4);
    for (unsigned i = 0; i < 0x38 / 4; ++i)
        result.clip[i] = Field(clip + i * 4);
    result.clip[0] = reinterpret_cast<u32>(result.tracks);
    return true;
}

bool MaskGait(u32 clip, MotionMask& result) {
    if (!CopyPose(clip, result)) return false;
    u32 legBones = 0;
    bool adjustedWaist = false;
    for (auto& track : result.tracks) {
        const u32 bone = track[0] >> 24;
        if (bone >= 14 && bone <= 19) {
            legBones |= 1u << (bone - 14);
        } else if (track[0] == 0x01000007 || track[0] == 0x01000006) {
            // Align the item gesture above the village pelvis and planted feet.
            constexpr float uprightWaist[] = {-0.06975647f, 0.0f, 0.0f, 0.99756405f};
            track[0] = 0x01000002;  // Constant rotation.
            track[2] = track[3] = track[8] = 0;
            __builtin_memcpy(track + 4, uprightWaist, sizeof(uprightWaist));
            adjustedWaist = true;
        } else if (bone != 0) {
            track[1] = 0;
        }
    }
    return legBones == 0x3f && adjustedWaist;
}

bool MaskUpper(u32 clip) {
    if (!CopyPose(clip, climbUpper)) return false;
    // Only known item poses with empty motion events may run over the vault.
    const auto events = climbUpper.clip[0x34 / 4];
    if (!AssetReadable(events, 4 * 0x48)) return false;
    for (unsigned i = 0; i < 4; ++i) {
        const auto event = events + i * 0x48;
        const auto keys = Field(event + 0x44);
        if (Field(event + 0x40) != 1 || !AssetReadable(keys, 8)
            || Field(keys) != 0 || Field(keys + 4) != climbUpper.clip[2]) return false;
    }
    for (auto& track : climbUpper.tracks) {
        const u32 bone = track[0] >> 24;
        if (bone == 0 || bone >= 14) track[1] = 0;
    }
    return true;
}

bool CopyVillageKeys() {
    unsigned used = 0;
    const auto copy = [&used](u32& address, unsigned size) {
        if (!size) return address == 0;
        if ((size & 3) || size > sizeof(villageKeys) - used || !AssetReadable(address, size)) return false;
        auto* destination = villageKeys + used;
        __builtin_memcpy(destination, reinterpret_cast<const void*>(address), size);
        address = reinterpret_cast<u32>(destination);
        used += size;
        return true;
    };
    for (auto& track : villageWalk.tracks)
        if (!copy(track[3], track[2]) || !copy(track[8], track[8] ? 32 : 0)) return false;
    auto& eventAddress = villageWalk.clip[0x34 / 4];
    if (!copy(eventAddress, 4 * 0x48)) return false;
    auto* events = reinterpret_cast<u32 (*)[0x48 / 4]>(eventAddress);
    for (unsigned i = 0; i < 4; ++i)
        if (events[i][16] != 1 || !copy(events[i][17], 8)) return false;
    return true;
}

bool LoadVillageWalk() {
    if (villageLoaded) return true;
    const auto manager = Field(0x01037c58);
    // The quest resource manager uses this vtable and the loader at slot +0x38.
    if (!AssetReadable(manager, 4) || Field(manager) != 0x00e4c638) return false;
    const auto archive = Native<0x00bfb74c, u32>(manager, 0x010c63a0u, "data\\pl_mot_lco", 1u);
    if (!archive) return false;
    if (AssetReadable(archive, 0x54) && (Field(archive + 0x50) & 1)) {
        const auto bank = Native<0x00bfb74c, u32>(manager, 0x010c65a0u, "player\\mot\\co\\lco_3", 1u);
        if (bank) {
            const auto clip = BankClip(bank, 2);
            villageLoaded = clip && Field(clip + 8) == 109 && Field(clip + 0xc) == 36
                && Field(clip + 0x18) == 0x434f81f2 && MaskGait(clip, villageWalk) && CopyVillageKeys();
            Native<0x00bc8848>(bank);
        }
    }
    Native<0x00bc8848>(archive);
    return villageLoaded;
}

bool InputAvailable() {
    const auto input = Field(0x00f9fb1c);
    return input && !Native<0x0069d624, u32>(input, 5u) && !Native<0x0069d2c8, u32>(input);
}

void AllowShortLedge(const Actor& actor, bool allow) {
    const auto table = Field(actor.work + 0x100);
    const u32 ours = reinterpret_cast<u32>(shortLedge);
    if (allow && !table) Native<0x00b53cec>(actor.player, shortLedge, 0u);
    if (!allow && table == ours) Native<0x00b53cec>(actor.player, 0u, 0u);
}

void SetGaitRate(float value) {
    auto& rate = Field<float>(use.actor.work + 0xc4);
    if (!use.ownsGaitRate || rate != use.writtenGaitRate) use.originalGaitRate = rate;
    use.ownsGaitRate = true;
    rate = use.writtenGaitRate = value;
}

bool InTerrainAction() {
    return use.climb == Climb::Crossing || use.climb == Climb::Falling || use.climb == Climb::Landing;
}

void SetOverlay(u32 player, u16 clip, float blend, float start) {
    if (!InTerrainAction()) {
        Native<0x00af55b4>(player, unsigned(clip), blend, start);
        return;
    }
    // The stock channel binder also refreshes the primary root delta.
    u32 rootDelta[4];
    for (unsigned i = 0; i < 4; ++i) rootDelta[i] = Field(player + 0xd70 + i * 4);
    Native<0x00af55b4>(player, unsigned(clip), blend, start);
    for (unsigned i = 0; i < 4; ++i) Field(player + 0xd70 + i * 4) = rootDelta[i];
}

void StopWalking(u32 player) {
    AllowShortLedge(use.actor, false);
    auto& rate = Field<float>(use.actor.work + 0xc4);
    if (use.ownsGaitRate && rate == use.writtenGaitRate) rate = use.originalGaitRate;
    use.ownsGaitRate = false;
    if (use.overlay != noMotion && Field<u16>(player + gait) == use.overlay) {
        Native<0x00aee2ac>(player, 0.0f);
        SetOverlay(player, noMotion, 0.0f, 0.0f);
    }
    use.overlay = noMotion;
    use.pace = 0.0f;
}

void StopSparks();

void BeginTerrainAction(Climb step) {
    const auto player = use.actor.player;
    use.resumePose = Field<float>(player + primaryFrame);
    use.climb = step;
    StopWalking(player);
    StopSparks();
}

float Approach(float current, float target, float step) {
    if (target > current + step) return current + step;
    if (target < current - step) return current - step;
    return target;
}

bool TakeShortDrop(const Actor& actor, float beforeY) {
    if (Field<u8>(actor.body + 0x370) != 0) return false;
    // Sample the native floor in front of the proposed position, with a fresh cache.
    auto& valid = Field<u8>(actor.work + 0x6a8);
    valid = 0;
    if (!Native<0x00b29fac, u32>(actor.player, 0u, -60.0f) || !valid) return false;
    const float depth = beforeY - Field<float>(actor.work + 0x6a4);
    if (!(depth > 60.0f && depth <= maximumShortDrop)) return false;
    BeginTerrainAction(Climb::Falling);
    // Native sheathed movement hands the proposed position and heading to step-off.
    Field(actor.work + 0xb0) = Field(actor.body + 0x24);
    Native<0x00b0ca30>(actor.player, 2u, 0u, 0x0cu);
    return true;
}

void Walk(float delta) {
    const auto actor = use.actor;
    const auto player = actor.player;
    const auto currentGait = Field<u16>(player + gait);
    if (currentGait != use.overlay) use.overlay = noMotion;
    if (!InputAvailable() || (use.overlay == noMotion && currentGait != noMotion)) {
        StopWalking(player);
        return;
    }
    const auto stick = Native<0x00b2abc8, u32>(player, 0u);
    const auto raw = Field<u16>(actor.body + 0x3c4);
    const float strength = raw >= 126 ? 1.0f : raw > 50 ? (raw - 50) / 76.0f : 0.0f;
    const float target = stick ? 0.48f + 0.52f * strength : 0.0f;
    use.pace = Approach(use.pace, target, delta * (stick ? 0.11f : 0.1f));
    if (stick) {
        Native<0x00b25eac>(player);
        auto& yaw = Field(actor.body + 0x24);
        const auto wanted = static_cast<u16>(Field(actor.work + 0xb0));
        const auto turn = static_cast<s16>(wanted - static_cast<u16>(yaw));
        const auto limit = static_cast<s32>(2048.0f * delta);
        const auto heading = turn > limit ? limit : turn < -limit ? -limit : turn;
        yaw = static_cast<u16>(yaw + heading);
    }

    bool grounded = false;
    if (use.pace > 0.0f) {
        auto& x = Field<float>(actor.body + 0x10);
        auto& y = Field<float>(actor.body + 0x14);
        auto& z = Field<float>(actor.body + 0x18);
        auto& floor = Field(actor.work + 0x6a4);
        auto& floorValid = Field<u8>(actor.work + 0x6a8);
        const float beforeX = x, beforeY = y, beforeZ = z;
        const u32 beforeFloor = floor;
        const u8 beforeFloorValid = floorValid;
        Native<0x00b13750>(player, walkTravelPerClock * use.pace);
        grounded = !Native<0x00b273cc, u32>(player);
        if (!grounded) {
            if (stick && TakeShortDrop(actor, beforeY)) return;
            x = beforeX;
            y = beforeY;
            z = beforeZ;
            floor = beforeFloor;
            floorValid = beforeFloorValid;
            use.pace = 0.0f;
        }
    }
    // The game evaluates the original heading and terrain tests before selecting the vault.
    AllowShortLedge(actor, grounded && stick && Field<u8>(actor.body + 0x370) == 0);
    const auto next = grounded && stick ? walkOverlay : idleOverlay;
    if (use.overlay != next) {
        if (next == walkOverlay && use.sparks.object && !use.timing->firstNumerator) {
            StopSparks();
        }
        use.overlay = next;
        // The native setter adds two clocks to a timed transition.
        SetOverlay(player, next, next == walkOverlay ? 3.0f : 9.0f, 0.0f);
        if (Field<u16>(player + gait) != next) {
            StopWalking(player);
            return;
        }
    }
    // The player update reads work + C4 when advancing the secondary motion.
    SetGaitRate(next == walkOverlay ? target : 1.0f);
    Native<0x00aee2ac>(player, 1.0f);
}

bool OwnsEffect(const EffectOwner& owner) {
    if (!GameObject(owner.object) || !GameObject(owner.manager) || Field(0x01037c24) != owner.manager)
        return false;
    if (owner.index >= 0x100 || Field(owner.manager + 0x1f8 + 4 * owner.index) != owner.object) {
        // A transient can lose its manager slot while its generators still run.
        const auto scheduler = Field(0x01037c64);
        if (!GameObject(scheduler) || Field(scheduler) != 0x00e4b358
            || !Native<0x0062f6ec, u32>(scheduler, owner.object)) return false;
    }
    return Field(owner.object) == 0x00e4cb28 && Field(owner.object + 0x1e8) == owner.serial
        && Field(owner.object + 0x30) == owner.player;
}

EffectOwner TrackEffect(u32 manager, u32 effect, u32 player) {
    if (!GameObject(effect) || Field(effect) != 0x00e4cb28) return {};
    const EffectOwner owner{manager, effect, Field(effect + 0x214), Field(effect + 0x1e8), player};
    return OwnsEffect(owner) ? owner : EffectOwner{};
}

void RetireEffect(EffectOwner& owner) {
    if (OwnsEffect(owner)) {
        const auto effect = owner.object;
        // Close the draw gate before stopping the generators. The unit list reaps them.
        Native<0x002495e8>(effect, 1u);
        Native<0x00c2cd2c>(effect, 0.0f);
        Native<0x00c2cf0c>(effect, 0u);
        Native<0x00c2bfdc>(effect);
        Native<0x00611254>(effect, 0u);
        if (!Native<0x0024b2ec, u32>(effect)) Native<0x00611210>(effect);
    }
    owner = {};
}

void StopSparks() {
    RetireEffect(use.sparks);
}

void FollowRecoveryColor(const EffectOwner& owner, EffectOwner& palette, u32& color) {
    if (!palette.object) return;
    if (!OwnsEffect(palette)) {
        palette = {};
        return;
    }
    const auto current = Field(palette.object + 0x26c);
    if (current == color) return;
    color = current;
    if (OwnsEffect(owner)) Native<0x00c2c20c>(owner.object, &color, 2u);
}

constexpr u32 openingMask = 0x180u;

// MH4G's active generator list is singly linked. Validate once at creation,
// never during the per-frame movement or palette update.
unsigned RecoveryLayers(u32 effect, u32 variant, u16 row, u32* admitted) {
    if (!effect || Field(effect + 0x1c8) != variant) return 0;
    const unsigned count = Field<u16>(effect + 0x1e0);
    if (!count || count > ((variant & openingMask) ? 8u : 1u)) return 0;
    auto generator = Field(effect + 0x1f0);
    unsigned seen = 0;
    for (unsigned i = 0; i < count; ++i) {
        if (!GameObject(generator) || Field(generator + 4) != effect) return 0;
        const unsigned index = Field<u16>(generator + 0x12);
        if (index == row) {
            if (seen & 1u) return 0;
            if (row == sparkRow) {
                if (Field(generator) != 0x00e43578) return 0;
                admitted[0] = generator;
                seen |= 2u;
            } else if (Field(generator) != 0x00e43e54) return 0;
            const auto metadata = Field(generator + 0x2c);
            if (!AssetReadable(metadata, sizeof(u32)) || Field(metadata) != (variant & ~openingMask))
                return 0;
            seen |= 1;
        } else if (index >= 15 && index <= 21) {
            if ((index == 15 && row == sparkRow) || (seen & (2u << (index - 15)))) return 0;
            admitted[index - 15] = generator;
            seen |= 2u << (index - 15);
        } else return 0;
        generator = Field(generator + 8);
    }
    if (generator || !(seen & 1)) return 0;
    return seen == 0xff ? 7 : 1;
}

// Run only for the first managed opening. All checks precede every stock write.
// The payload offsets identify the single private qe004_001 resource for both owners.
__attribute__((noinline))
void ReplaceRecoveryRim(const EffectOwner& palette, const EffectOwner& opening, const u32* layers) {
    constexpr u32 modelClass = 0x00e43904;
    constexpr u32 ribbonClass = 0x00e43be8;
    constexpr u32 spriteClass = 0x00e43e54;
    if (!OwnsEffect(palette) || !OwnsEffect(opening) || palette.player != opening.player
        || palette.object == opening.object || palette.manager != opening.manager) return;
    const auto stock = palette.object;
    if (Field(stock + 0x1c8) != 1 || Field<u16>(stock + 0x1e0) != 8) return;

    constexpr u32 stripClass = 0x00e43578;
    constexpr u16 offsets[] = {0x4220,0x3420,0x3670,0x38c0,0x3b10,0x3d60,0x3fd0};
    constexpr u32 modes[] = {0x60,0x3b24,0x1961,0x806961};
    constexpr u8 meshCounts[] = {2,5,9,9};
    const u32 anchor = Field(layers[1] + 0x30);
    if (anchor < offsets[1] || anchor > 0xffff0000u) return;
    const auto base = anchor - offsets[1];
    if (!AssetReadable(base + 0xa10, 0x44f0 - 0xa10)
        || Field(anchor + 0x18) != 0x80001004u
        || Field(base + 0x3d60 + 0x38) != 0) return;
    for (unsigned j = 0; j < 7; ++j) {
        const u32 node = layers[j];  // One strip (13 or 15) followed by 16..21.
        const bool modelNode = j >= 1 && j <= 4;
        const u32 data = base + offsets[j];
        const u32 expectedClass = !j ? stripClass : modelNode ? modelClass : spriteClass;
        const u8 expectedKind = !j ? 0x37 : modelNode ? 5 : 0;
        if (Field(node) != expectedClass || Field(node + 4) != opening.object
            || Field(node + 0x30) != data || Field<u8>(node + 0x40) != 1
            || Field<u8>(node + 0x42) != expectedKind) return;
        if (!j && (!Field(node + 0x28) || Field(data + 0x18) != 0x22010u)) return;
        if (!modelNode) continue;
        if (Field(data + 0x100) != modes[j - 1]) return;
        const auto link = Field(node + 0x24);
        if (!AssetReadable(link, 0x1c)) return;
        const auto model = Field(link + 0x18);
        const unsigned count = meshCounts[j - 1];
        if (!AssetReadable(model, 0x7c) || Field(model + 0x78) != count
            || !AssetReadable(Field(model + 0x74), count * 0x40)) return;
    }
    // Only a complete stock-green opening owns the ribbon and delayed plume.
    // Keep the lifetime and palette of this stock instance for the native item.
    const bool potion = use.recoveryColor == 0xff82ff28u;
    const u32 mask = potion ? 0xffu : 0x0du;
    constexpr u16 stockOffsets[] = {0xa10,0xb90,0xdb0,0xf50,0x1120,0x12c0,0x1460,0x1600};
    u32 nodes[8]{};
    unsigned seen = 0;
    auto node = Field(stock + 0x1f0);
    for (unsigned j = 0; j < 8; ++j) {
        if (!GameObject(node) || Field(node + 4) != stock) return;
        const unsigned index = Field<u16>(node + 0x12);
        if (index >= 8 || (seen & (1u << index))) return;
        seen |= 1u << index;
        if (mask & (1u << index)) {
            const u32 cls = index == 0 ? modelClass : index == 1 ? ribbonClass : spriteClass;
            const u8 kind = index == 0 ? 5 : index == 1 ? 2 : 0;
            if (Field(node) != cls || Field(node + 0x30) != base + stockOffsets[index]
                || Field<u8>(node + 0x40) != 1 || Field<u8>(node + 0x42) != kind) return;
            nodes[index] = node;
        }
        node = Field(node + 8);
    }
    if (node || seen != 0xff) return;
    constexpr char name[] = "effect\\base\\qe\\qe001\\qe001_000";
    for (unsigned i = 0; i < sizeof(name); ++i)
        if (Field<u8>(base + 0xa10 + 0x50 + i) != static_cast<u8>(name[i])) return;
    // One byte per admitted stock generator. The separate owner keeps the
    // progressive strip or instant sprite and its one-shot opening.
    for (const auto entry : nodes)
        if (entry) Field<u8>(entry + 0x40) = 0;
}

// Instant health items use the same complete replacement as a Potion.
// Keep their native settlement. Never arm progressive healing or a bar wait.
bool GreenOpening() {
    return use.recoveryColor == 0xff82ff28u || use.item == 0x1c || use.item == 0x1d;
}

void SpawnSparks() {
    const auto manager = Field(0x01037c24);
    if (!GameObject(manager)) return;
    const bool progressive = use.timing->firstNumerator;
    const bool white = progressive || GreenOpening();
    const auto tail = white ? sparkVariant : instantSparkVariant;
    const auto variant = tail | (use.openingIssued ? 0u : white ? 0x100u : 0x80u);
    use.openingIssued = true;
    alignas(4) u8 request[0x68]{};
    Native<0x00bf29d8>(request);
    const auto address = reinterpret_cast<u32>(request);
    Field(address) = 0x00e5ef2c;
    Field<u16>(address + 6) = 1;
    Field<u16>(address + 8) = 0x29;
    Field(address + 0xc) = 0x6001;
    Field(address + 0x10) = variant;
    // Keep the birth cloud near the chest while its lower points reach the legs.
    Field<float>(address + 0x2c) = sparkHeight;
    for (unsigned i = 0; i < 3; ++i) Field<float>(address + 0x48 + 4 * i) = 0.90f;
    Field<u8>(address + 0x58) = 1;
    Field<u8>(address + 0x59) = 1;
    Field(address + 0x5c) = use.actor.player;
    auto owner = TrackEffect(manager, Native<0x00bee820, u32>(manager, request), use.actor.player);
    u32 admitted[7]{};
    const unsigned layers = RecoveryLayers(owner.object, variant, white ? sparkRow : instantSparkRow, admitted);
    if (!layers) {
        RetireEffect(owner);
        use.customRecovery = false;
        return;
    }
    // Leave the model-specific green gradients intact on the first Potion opening.
    // A resumed Potion uses the same white strip without the opening layers.
    if (!GreenOpening())
        Native<0x00c2c20c>(owner.object, &use.recoveryColor, 2u);
    if (layers == 7 && (variant & openingMask)) ReplaceRecoveryRim(use.recoveryPalette, owner, admitted);
    use.sparks = owner;
    if (progressive) use.starBorn = use.clock;
}

void Finish() {
    if (OwnsActor(use.actor.player)) {
        StopWalking(use.actor.player);
        auto& rate = Field<float>(use.actor.body + 0x39c);
        if (use.climb == Climb::None && rate == use.writtenRate) rate = use.skillRate;
    }
    pendingBarPlayer.store(0, std::memory_order_release);
    StopSparks();
    previewDose.store(0, std::memory_order_release);
    use = {};
}

bool HasItem() {
    return Field<u16>(use.actor.work + 0x586) == use.item
        && Field<u16>(use.slot) == use.item && Field<s16>(use.slot + 2) > 0;
}

void SaveTerrainPose(u32 player) {
    if (use.climbSource && Field<u16>(player + gait) == use.overlay)
        use.resumePose = Field<float>(player + secondaryFrame);
    StopWalking(player);
    use.climbSource = 0;
}

void BeforeActionReplace(ReplayFrame& frame) {
    const auto actor = use.actor;
    if (!actor.player || actor.player != frame.r[0]) return;
    const auto group = frame.r[1], next = frame.r[2], argument = frame.r[3];
    if (!OwnsActor(actor.player) || (!use.committed && !HasItem())) { Finish(); return; }
    const auto currentGroup = Field<u8>(actor.body + 0x371);
    const auto currentAction = Field<u16>(actor.body + action);
    const auto primary = Field<u16>(actor.player + motion);
    if (use.climb == Climb::None && frame.lr == 0x00af9570 && group == 0 && next == 4
        && argument == 0x0c && Field(actor.work + 0x100) == reinterpret_cast<u32>(shortLedge)) {
        BeginTerrainAction(Climb::Crossing);
        return;
    }
    if (use.climb == Climb::Falling) {
        if (currentGroup == 0 && currentAction == use.actionId && group == 2 && next == 0
            && argument == 0x0c && frame.lr == 0x00b0ca48) return;
        if (currentGroup == 2 && currentAction <= 1) {
            if (currentAction == 0 && group == 2 && next == 1 && argument == 0) {
                SaveTerrainPose(actor.player);
                return;
            }
            const bool movingLanding = group == 1 && next == 0x18 && argument == 0;
            const bool stopLanding = group == 2 && next == 3 && argument == 2;
            if ((movingLanding || stopLanding) && primary == fallMotion && frame.lr == 0x00b0ca48
                && Field<u8>(actor.body + 0x370) == 0) {
                SaveTerrainPose(actor.player);
                use.climb = Climb::Landing;
                return;
            }
        }
    }
    const bool vault = use.climb == Climb::Crossing && currentGroup == 0 && currentAction == 4
        && primary == vaultMotion;
    const bool landed = use.climb == Climb::Landing
        && ((currentGroup == 1 && currentAction == 0x18 && primary == landingMotion)
            || (currentGroup == 2 && currentAction == 3 && (primary == stopLandingMotion
                || (frame.lr == 0x00b29594 && group == 0 && next == 0))));
    const bool move = group == 1 && (next == 1 || next == 9 || next == 0x0c || (landed && next == 0x17));
    if ((vault || landed) && Field<u8>(actor.body + 0x370) == 0 && argument == 0
        && (move || (group == 0 && next == 0))) {
        SaveTerrainPose(actor.player);
        use.climb = Climb::Resume;
        frame.r[1] = 0;
        frame.r[2] = use.actionId;
        return;
    }
    Finish();
}

float SipCursor() {
    return Field<float>(use.actor.player + (InTerrainAction() ? secondaryFrame : primaryFrame));
}

void Rate(float pose, float clocks) {
    const auto cursor = SipCursor();
    const float change = pose > cursor && clocks > 0.5f ? (pose - cursor) / clocks : 0.02f;
    if (InTerrainAction()) SetGaitRate(change * use.skillRate);
    else Field<float>(use.actor.body + 0x39c) = use.writtenRate = change * use.skillRate;
}

void RefreshRate() {
    const auto& timing = *use.timing;
    if (use.stowing || !timing.firstNumerator) Rate(use.finalPose, use.finish - use.clock);
    else if (use.committed) Rate(lastSipPose, timing.recover - use.clock);
    else if (use.clock < bottleCheckClock) Rate(bottleCheckPose, bottleCheckClock - use.clock);
    else if (use.clock < sipClock) Rate(sipPose, sipClock - use.clock);
    else Rate(sipPose + 1.0f, timing.use - use.clock);
}

u32 ItemSparkFallback(u16 item) {
    // These stock cases can finish without selecting a palette in the common effect.
    switch (item) {
        case 0xb2: case 0xc8: return Field(0x01099190); // Ailment cure palette.
        case 0xc0: case 0xc1: return 0xfff78ebb; // Stock qe008_000 row 1 poison tint.
        case 0x32: return 0xff5488bb; // Burnt Meat.
        case 0xfd: return 0xff78d8a3; // Bitterbug.
        case 0xf0: case 0xf1: return 0xffd8b76b; // Tuna.
        default: return 0;
    }
}

void Commit() {
    const auto actor = use.actor;
    auto& motionRate = Field<float>(actor.body + 0x39c);
    const float savedRate = motionRate;
    use.startedHurt = use.timing->firstNumerator &&
        Field<s16>(actor.body + 0x34c) < Field<s16>(actor.body + 0x34e);
    use.committed = true;
    use.settling = true;
    Native<0x00b21364>(actor.player);
    use.settling = false;
    // Some stock item cases restore their motion rate during settlement.
    if (!use.timing || !OwnsActor(actor.player)) return;
    motionRate = InTerrainAction() ? savedRate : use.writtenRate;
    if (!use.timing->firstNumerator && !use.customRecovery) {
        use.recoveryColor = ItemSparkFallback(use.item);
        use.customRecovery = use.recoveryColor != 0;
    }

}

void Recover() {
    const auto& timing = *use.timing;
    const auto actor = use.actor;
    const int hp = Field<s16>(actor.body + 0x34c), max = Field<s16>(actor.body + 0x34e);
    if (hp < max && use.delivered < use.pending) {
        const float phase = (use.clock - timing.use) / (timing.recover - timing.use);
        const auto due = phase >= 1.0f ? use.pending : static_cast<unsigned>(phase * use.pending);
        if (due > use.delivered) {
            Native<0x00b5418c>(actor.player, due - use.delivered, 0u);
            use.delivered = due;
        }
    }

    const auto missing = static_cast<unsigned>(max > Field<s16>(actor.body + 0x34c)
        ? max - Field<s16>(actor.body + 0x34c) : 0);
    if (!missing) use.delivered = use.pending;
    const auto left = missing && use.pending > use.delivered ? use.pending - use.delivered : 0;
    // The HUD needs one publication per HP transition, including the last clear.
    if (left != use.lastForecast) {
        use.lastForecast = left;
        previewDose.store(left ? (left << 25 | (actor.player - 0x08000000u) >> 2) : 0,
                          std::memory_order_release);
    }
    // Even the last actual HP write can precede the green pane update.
    // A full-health use has no fill to acknowledge and runs until the bottle is stowed.
    if (use.startedHurt && !left && !use.awaitingBar && !use.starsDone && use.customRecovery) {
        pendingBarPlayer.store(actor.player, std::memory_order_release);
        use.awaitingBar = true;
    }
    const bool closing = use.stowing || use.clock >= timing.recover || (!missing && use.clock >= timing.fullCheck);
    if (InTerrainAction()) {
        if (use.sparks.object) StopSparks();
    } else if (use.starsDone) {
        // Rows 16..21 finish by native clock 50. Keep a ten-clock margin.
        // Retire the hidden strip without waiting for a long full-check pose.
        if (use.sparks.object && use.clock - use.starBorn >= 60.0f * use.skillRate)
            StopSparks();
    } else if (use.customRecovery) {
        FollowRecoveryColor(use.sparks, use.recoveryPalette, use.recoveryColor);
        if (!OwnsEffect(use.sparks) || (Field(use.sparks.object + 4) & 7u) >= 3u)
            SpawnSparks();
    }
    if (!use.stowing && closing) {
        use.stowing = true;
        if (!missing && use.clock < timing.recover)
            use.finish = use.clock + timing.end - timing.recover;
        Rate(use.finalPose, use.finish - use.clock);
    }
}

bool Roll() {
    const auto actor = use.actor;
    if (!(Field(actor.body + 0x3a4) & 0x40) || !(Field(actor.body + 0x3d4) & 0x10)
        || !InputAvailable() || !Native<0x00b082c0, u32>(actor.player, 150u)) return false;
    if (Field<u16>(actor.body + 0x3c4) >= 0x32) {
        Native<0x00b25eac>(actor.player);
        Field(actor.body + 0x24) = Field(actor.work + 0xb0);
    }
    Native<0x00b05488>(actor.player, 0u, 6u, 0u);
    return true;
}

void PlayGulp(u32 player) {
    const auto manager = Field(0x00fad88c);
    if (use.gulpPlayed || !GameObject(manager) || !AssetReadable(Field(manager + 0xa0), 4)) return;
    use.gulpPlayed = true;
    // pl_cmn MSS motion 2006, frame 36, common cue pl_nomu.
    Native<0x00305138>(manager, player, gulpCue, 3u, 2u, 0u, 0xffffffffu);
}

bool AdvanceUse(float delta) {
    const auto player = use.actor.player;
    const auto& timing = *use.timing;
    const float previous = use.clock;
    use.clock += delta * use.skillRate;
    if (timing.firstNumerator && !use.committed) {
        if ((previous < bottleCheckClock && use.clock >= bottleCheckClock)
            || (previous < sipClock && use.clock >= sipClock)) RefreshRate();
        // The native sound controller only reads the primary layer during terrain actions.
        if (!use.gulpPlayed && (SipCursor() >= sipPose || use.clock >= timing.use)) PlayGulp(player);
    }
    if (!use.committed && use.clock >= timing.use) {
        Commit();
        if (!OwnsActor(player) || !use.timing) return false;
        if (timing.recover > timing.use) Rate(lastSipPose, timing.recover - use.clock);
    }
    if (use.committed) {
        if (timing.firstNumerator) Recover();
        else if (use.customRecovery && use.clock < use.finish && GreenOpening()) {
            // Neither restart an expired instant burst nor recolor its white stars.
            if (!use.openingIssued && !InTerrainAction()) SpawnSparks();
        } else if (use.customRecovery && use.clock < use.finish && !InTerrainAction()) {
            if (!OwnsEffect(use.sparks)) SpawnSparks();
            else FollowRecoveryColor(use.sparks, use.recoveryPalette, use.recoveryColor);
        }
    }
    return use.clock >= use.finish;
}

void UpdateTerrainAction(u32 player) {
    const auto actor = use.actor;
    const auto group = Field<u8>(actor.body + 0x371);
    const auto current = Field<u16>(actor.body + action);
    const auto primary = Field<u16>(player + motion);
    const bool eligible = use.climb == Climb::Crossing ? group == 0 && current == 4
        : use.climb == Climb::Falling ? group == 2 && current <= 1
        : (group == 1 && current == 0x18) || (group == 2 && current == 3);
    if (!eligible || (!use.committed && !HasItem())) {
        Finish();
        return;
    }
    const auto expected = use.climb == Climb::Crossing ? vaultMotion
        : use.climb == Climb::Falling ? fallMotion : group == 1 ? landingMotion : stopLandingMotion;
    // The new action may have been selected without running its initializer yet.
    if (primary != expected && Field<u8>(actor.body + 5) == 0) return;
    if (primary != expected) { Finish(); return; }
    const auto clip = use.timing->motion;
    if (!use.climbSource) {
        if (Field<u16>(player + gait) != noMotion) return;
        const auto source = Clip(player, clip);
        if (!MaskUpper(source)) return;
        use.climbSource = source;
        use.overlay = clip;
        SetOverlay(player, clip, 0.0f, use.resumePose);
        if (Field<u16>(player + gait) == clip) RefreshRate();
    }
    if (Field<u16>(player + gait) != clip) {
        Finish();
        return;
    }
    use.resumePose = Field<float>(player + secondaryFrame);
    Native<0x00aee2ac>(player, 1.0f);
    SetGaitRate(use.writtenGaitRate);
    const float delta = Field<float>(player + 0x14);
    if (delta > 0.0f && delta <= 8.0f && AdvanceUse(delta)) Finish();
}

bool Update(u32 player) {
    if (!OwnsActor(player)) return false;
    if (use.climb != Climb::None) return false;
    const auto actor = use.actor;
    if (Field<u8>(actor.body + 0x371) != 0 || Field<u16>(actor.body + action) != use.actionId) {
        Finish();
        return false;
    }
    if (Field<u16>(player + motion) != use.timing->motion || (!use.committed && !HasItem())) {
        const auto stance = Field<u8>(actor.body + 0x370);
        Finish();
        Native<0x00b0654c>(player, unsigned(stance), 4u, 0u, 0u);
        return true;
    }
    const float delta = Field<float>(player + 0x14);
    if (!(delta > 0.0f && delta <= 8.0f)) return true;
    if (Roll()) return true;
    if (use.walkSource) Walk(delta);
    if (!use.timing || InTerrainAction()) return true;
    if (AdvanceUse(delta)) {
        const auto stance = Field<u8>(actor.body + 0x370);
        Finish();
        Native<0x00b0654c>(player, unsigned(stance), 4u, 0u, 0u);
    }
    return true;
}

void UpdatePreview(u32 player) {
    const auto greenNode = Field(0x010647a0 + 0x290);
    const auto layout = Field(0x010647a0 + 0x28c);
    if (!GameObject(greenNode) || Field(greenNode) != 0xd14f2595 || !GameObject(layout)) return;
    // Only this HUD callback touches the clean marker. Compare identities only.
    // A newly bound layout or a pending green-bar acknowledgement always visits the pane.
    static u32 cleanNode = 0, cleanGroup = 0;
    const auto dose = previewDose.load(std::memory_order_acquire);
    const auto waiting = pendingBarPlayer.load(std::memory_order_acquire);
    if (!dose && !waiting && cleanNode == greenNode && cleanGroup == layout) return;
    cleanNode = cleanGroup = 0;
    const auto green = Field(greenNode + 8);
    if (!GameObject(green)) return;
    struct Binding { u32 layout, node; } preview{};
    constexpr u32 key[] = {0xbd89c30c, 0}; // ui202_q15_pending
    Native<0x00ace98c>(&preview, layout, key);
    if (preview.layout != layout || !GameObject(preview.node) || Field(preview.node) != key[0]
        || Field(preview.node + 0x14) != greenNode) return;
    const auto pane = Field(preview.node + 8);
    if (!GameObject(pane)) return;

    const auto owner = LocalActor(player);
    // Q15HudNative has updated the green pane. Ignore the pale preview and red damage.
    if (owner.player && waiting == player) {
        const int hp = Field<s16>(owner.body + 0x34c), maximum = Field<s16>(owner.body + 0x34e);
        if (hp > 0 && hp <= maximum) {
            const float unit = maximum < 70 ? 0.7f / maximum : 0.01f;
            const float displayed = Field<float>(green + 0x28);
            const float goal = hp * unit;
            if (displayed >= goal - 0.0001f && displayed <= goal + 0.0001f) {
                u32 expected = player;
                pendingBarPlayer.compare_exchange_strong(expected, 0, std::memory_order_acq_rel);
            }
        }
    }
    float targetScale = 0.0f;
    if (owner.player && (dose >> 25) && (dose & 0x01ffffffu) == (player - 0x08000000u) >> 2) {
        const int hp = Field<s16>(owner.body + 0x34c), maximum = Field<s16>(owner.body + 0x34e);
        const int wanted = dose >> 25;
        const float greenScale = Field<float>(green + 0x28);
        if (hp > 0 && maximum > hp && greenScale > 0.0f && greenScale <= 1.5f) {
            const int remaining = wanted < maximum - hp ? wanted : maximum - hp;
            targetScale = greenScale * (hp + remaining) / hp;
        }
    }
    // The green pane covers this shared-origin fill up to the current HP.
    auto& scale = Field<float>(pane + 0x28);
    if (!dose && !targetScale) {
        cleanNode = greenNode;
        cleanGroup = layout;
    }
    if (scale == targetScale) return;
    scale = targetScale;
    const auto drawCache = Field(preview.node + 0xc);
    if (GameObject(drawCache)) Field<u8>(drawCache + 0x12) = 3;
    else if (!drawCache) Native<0x00acfa2c>(layout, preview.node);
}
}

extern "C" __attribute__((naked, used)) void Q15UseNative(u32, u32) {
    asm volatile("push {r4-r8, lr}\nldr pc, =0x00b40850\n");
}
extern "C" __attribute__((naked, used)) void Q15BindNative() {
    asm volatile("cmp r2, #0\nldr pc, =0x009447ec\n");
}
extern "C" __attribute__((naked, used)) void Q15AfterItemNative() {
    asm volatile("push {r4, lr}\nldr pc, =0x00b30f2c\n");
}
extern "C" __attribute__((naked, used)) void Q15HudNative(u32) {
    asm volatile("push {r4-r6, lr}\nldr pc, =0x00b69450\n");
}
extern "C" __attribute__((naked, used)) void Q15VaultNative(u32, u32) {
    asm volatile("push {r4-r10, lr}\nldr pc, =0x00b38eec\n");
}
extern "C" __attribute__((naked, used)) void Q15FallTickNative() {
    asm volatile("ldr r0, [r4, #0x29c]\nldr pc, =0x00afd910\n");
}

namespace {
bool DrinkMotion(const Actor& actor, const Timing& timing, bool meat, float start, bool resume = false) {
    const auto player = actor.player;
    Q15UseNative(player, unsigned(meat));
    if (Field<u8>(actor.body + 5) != 1 || Field<u16>(player + motion) != (meat ? 0x210u : 0x206u))
        return false;
    // During a resume the upper pose is already at start. Blending again blocks
    // the gait while the native blend counts down at the slow sipping rate.
    if (resume || &timing == &powder)
        Native<0x00af54b4>(player, unsigned(timing.motion), resume ? 0.0f : 4.0f, start);
    if (meat) Native<0x00b25c9c>(player, 1u);
    return Field<u16>(player + motion) == timing.motion;
}
}

extern "C" __attribute__((used, noinline))
void Q15UsePolicy(ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q15UseNative);
    const u32 player = frame->r[0];
    if (use.actor.player && !OwnsActor(use.actor.player)) Finish();
    // Do not adopt a drawn SnS item action or resume a drink after a draw.
    // Keep identity separate so a real interruption can release the old gait.
    if (player && use.actor.player == player && Field<u8>(use.actor.body + 0x6f9)) {
        Finish();
        return;
    }
    if (use.actor.player == player && use.climb == Climb::Resume) {
        const auto actor = use.actor;
        const auto& timing = *use.timing;
        if (Field<u8>(actor.body + 5) == 0 && Field<u8>(actor.body + 0x371) == 0
            && Field<u16>(actor.body + action) == use.actionId && frame->r[1] == unsigned(&timing == &roast)
            && (use.committed || HasItem())) {
            frame->next = frame->lr;
            const float start = use.resumePose < use.finalPose ? use.resumePose : float(use.finalPose);
            if (DrinkMotion(actor, timing, &timing == &roast, start, true)) {
                use.climb = Climb::None;
                RefreshRate();
            } else {
                Finish();
            }
            return;
        }
        Finish();
    }
    if (Update(player)) { frame->next = frame->lr; return; }
    if (!enabled.load(std::memory_order_acquire)) return;
    const auto actor = LocalActor(player);
    if (!actor.player || Field<u8>(actor.body + 0x6f9) || Field<u8>(actor.body + 5) || Field<u8>(actor.body + 0x371)
        || !Native<0x00ce7890, u32>(player)) return;
    const auto item = Field<u16>(actor.work + 0x586);
    const auto* timing = ItemTiming(item);
    const bool meat = timing == &roast;
    // The native selector has already checked the item and skill prerequisites.
    if (!timing || frame->r[1] != unsigned(meat)
        || Field<u16>(actor.body + action) != (meat ? 0x56u : 0x55u)) return;
    // Slow Eating takes the stock repeated-bite branch for meat.
    if (meat && Native<0x00ce7830, u32>(player, 0xd3u)) return;
    if (item == 0x1f && Field<u8>(actor.body + 0x377) == 6) {
        const auto previous = Field<u16>(actor.body + 0x378);
        if (previous == 0x1b || previous == 0x1c) return;
    }
    const unsigned index = Field<u16>(actor.work + 0x584);
    if (index < 8 || index >= 40) return;
    const auto slot = actor.body + 0x236 + index * 4;
    if (Field<u16>(slot) != item || Field<s16>(slot + 2) <= 0) return;
    const auto lmt = Clip(player, timing->motion);
    const auto frames = lmt ? Field(lmt + 8) : 0;
    if (frames < 30 || frames > 200 || Field(lmt + 4) != 21 || (timing->firstNumerator && frames != 77)) return;
    const auto walkSource = Clip(player, walkOverlay);
    const auto idleSource = Clip(player, idleOverlay);
    const bool canWalk = walkSource && idleSource && Field(idleSource + 8) == 199
        && Field(idleSource + 0xc) == 0 && MaskGait(idleSource, villageStand) && LoadVillageWalk();

    frame->next = frame->lr;
    if (!DrinkMotion(actor, *timing, meat, 0.0f)) return;
    const float skill = Field<float>(actor.body + 0x39c);
    if (!(skill >= 0.5f && skill <= 2.0f)) return;
    use = {};
    use.actor = actor;
    use.timing = timing;
    use.slot = slot;
    if (canWalk) {
        use.walkSource = walkSource;
        use.idleSource = idleSource;
    }
    use.item = item;
    use.actionId = meat ? 0x56 : 0x55;
    use.finalPose = frames - 1;
    use.finish = timing->end;
    use.skillRate = skill;
    RefreshRate();
}

extern "C" __attribute__((used, noinline))
void Q15BindPolicy(ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q15BindNative);
    if (frame->r[1] != 1 || use.overlay == noMotion || !OwnsActor(frame->r[0])) return;
    if (use.overlay == walkOverlay && frame->r[2] == use.walkSource)
        frame->r[2] = reinterpret_cast<u32>(villageWalk.clip);
    if (use.overlay == idleOverlay && frame->r[2] == use.idleSource)
        frame->r[2] = reinterpret_cast<u32>(villageStand.clip);
    if (InTerrainAction() && frame->r[2] == use.climbSource)
        frame->r[2] = reinterpret_cast<u32>(climbUpper.clip);
}

extern "C" __attribute__((used, noinline))
void Q15VaultPolicy(ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q15VaultNative);
    const auto player = frame->r[0];
    if (frame->r[1] || use.climb != Climb::Crossing || !OwnsActor(player)) return;
    Q15VaultNative(player, 0u);
    frame->next = frame->lr;
    if (use.climb == Climb::Crossing && OwnsActor(player)) UpdateTerrainAction(player);
}

extern "C" __attribute__((used, noinline))
void Q15FallTickPolicy(ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q15FallTickNative);
    const auto player = frame->r[6];
    if ((use.climb == Climb::Falling || use.climb == Climb::Landing) && OwnsActor(player))
        UpdateTerrainAction(player);
}

extern "C" __attribute__((used, noinline))
void Q15AfterItemPolicy(ReplayFrame* frame, unsigned) {
    frame->next = use.settling && OwnsActor(frame->r[0])
        ? frame->lr : reinterpret_cast<u32>(&Q15AfterItemNative);
}

extern "C" __attribute__((used, noinline))
void Q15FinishGesturePolicy(ReplayFrame* frame, unsigned) {
    frame->r[2] = 0;
    frame->next = 0x00af54bc;
    // A few item cases set their stock finish gesture directly during settlement.
    const auto clip = frame->r[1];
    if ((clip == 0x202 || clip == 0x208) && use.settling && use.timing
        && !use.timing->firstNumerator && OwnsActor(frame->r[0])) frame->next = frame->lr;
}

extern "C" __attribute__((used, noinline))
void Q15HealPolicy(ReplayFrame* frame, unsigned) {
    // Tail-call the same native cap, recoverable HP and event path.
    frame->next = 0x00b5418c;
    if (!use.settling || !OwnsActor(frame->r[0]) || !use.timing->firstNumerator || frame->r[1] > 150) return;
    const auto ret = frame->lr;
    const u32 expected = use.item == 8 ? 0x00b21e3c : use.item == 0x301 ? 0x00b21f48 : 0x00b21a44;
    if (ret != expected) return;
    const unsigned dose = frame->r[1];
    const auto first = dose * use.timing->firstNumerator / use.timing->firstDenominator;
    use.pending = dose - first;
    use.customRecovery = use.pending != 0;
    if (!use.recoveryPalette.object) use.recoveryColor = Field(potionGreen);
    frame->r[1] = first;
}

extern "C" __attribute__((used, noinline))
void Q15RecoveryPalettePolicy(ReplayFrame* frame, unsigned) {
    frame->lr = 0x00b2dcb0;
    frame->next = 0x00c2c20c;
    const auto player = use.actor.player;
    if (!use.settling || !use.timing || !OwnsActor(player) || frame->r[2] != 2) return;
    const auto palette = TrackEffect(Field(0x01037c24), frame->r[0], player);
    if (!palette.object || !AssetReadable(frame->r[1], sizeof(u32))) return;
    const auto variant = Field(palette.object + 0x1c8);
    if (variant != 1 && variant != 0xffffffff) return;
    use.recoveryPalette = palette;
    use.recoveryColor = Field(frame->r[1]);
    use.customRecovery = true;
}

extern "C" __attribute__((used, noinline))
void Q15GulpPolicy(ReplayFrame* frame, unsigned) {
    constexpr u32 afterSound = 0x003c8c84;
    const auto player = frame->r[1];
    frame->lr = afterSound;
    frame->next = 0x00305138;
    if (frame->r[2] != gulpCue || frame->r[3] != 3 || !use.timing || !use.timing->firstNumerator
        || !OwnsActor(player) || Field<u16>(player + motion) != use.timing->motion) return;
    if (use.gulpPlayed) frame->next = afterSound;
    else use.gulpPlayed = true;
}

extern "C" __attribute__((used, noinline))
void Q15TickPlayer(u32 player) {
    if (!use.awaitingBar || use.actor.player != player ||
        pendingBarPlayer.load(std::memory_order_acquire) || !OwnsActor(player)) return;
    use.awaitingBar = false;
    use.starsDone = true;
    // A small deficit can be filled by the first gulp. Preserve the other opening layers.
    if (!OwnsEffect(use.sparks)) return;
    const auto effect = use.sparks.object;
    const auto variant = Field(effect + 0x1c8);
    if (variant != 0x120u && variant != sparkVariant) return;
    auto node = Field(effect + 0x1f0);
    const unsigned count = Field<u16>(effect + 0x1e0);
    if (count > 7) return;
    for (unsigned i = 0; i < count; ++i) {
        if (!GameObject(node) || Field(node + 4) != effect) return;
        if (Field<u16>(node + 0x12) == sparkRow) {
            if (Field(node) == 0x00e43578 && Field<u8>(node + 0x42) == 0x37 &&
                Field<u8>(node + 0x40) == 1) Field<u8>(node + 0x40) = 0;
            return;
        }
        node = Field(node + 8);
    }
}

extern "C" __attribute__((used, noinline))
void Q15HudPolicy(ReplayFrame* frame, unsigned) {
    Q15HudNative(frame->r[0]);
    frame->next = frame->lr;
    UpdatePreview(Field(frame->r[0]));
}

FRAME_REPLAY(Q15UseReplay, 0, Q15UsePolicy)
FRAME_REPLAY(Q15BindReplay, 0, Q15BindPolicy)
FRAME_REPLAY(Q15AfterItemReplay, 0, Q15AfterItemPolicy)
FRAME_REPLAY(Q15FinishGestureReplay, 0, Q15FinishGesturePolicy)
FRAME_REPLAY(Q15HealReplay, 0, Q15HealPolicy)
FRAME_REPLAY(Q15HudReplay, 0, Q15HudPolicy)
FRAME_REPLAY(Q15VaultReplay, 0, Q15VaultPolicy)
FRAME_REPLAY(Q15FallTickReplay, 0, Q15FallTickPolicy)
FRAME_REPLAY(Q15GulpReplay, 0, Q15GulpPolicy)
FRAME_REPLAY(Q15RecoveryPaletteReplay, 0, Q15RecoveryPalettePolicy)

namespace {
Hook hooks[10];
bool Attach() {
    constexpr struct { u32 address, word; } guards[] = {
        {0x00afc9fc, 0xea010f92}, {0x00afca14, 0xea010f8c},
        {0x00b21364, 0xe92d4ff0}, {0x00b5418c, 0xe92d4ff0},
        {0x00b25eac, 0xe92d4010}, {0x00b13750, 0xe92d40f0},
        {0x00b273cc, 0xe59f1054}, {0x00b2abc8, 0xe92d4070},
        {0x00b29fac, 0xe92d41f0}, {0x00b0ca30, 0xe92d4070},
        {0x00af55b4, 0xe3a02000}, {0x00aee2ac, 0xe2900e37}, {0x00afd910, 0xed900a31},
        {0x00b53cec, 0xee002a10}, {0x00b13c24, 0xe92d43f0},
        {0x00b0654c, 0xe52de004}, {0x00b25c9c, 0xe92d4070},
        {0x00bf29d8, 0xe59f10a0},
        {0x002495e8, 0xe3510000}, {0x00611210, 0xe5901004}, {0x00611254, 0xe3510000},
        {0x0024b2ec, 0xe92d4010}, {0x0062f6ec, 0xe92d41f0}, {0x00cbc69c, 0xe5900064},
        {0x00c2cd2c, 0xeddf0a1b}, {0x00c2cf0c, 0xe92d4070}, {0x00c2bfdc, 0xe92d4070},
        {0x00ae8ad0, 0xe92d41f0}, {0x00cbc970, 0xe59000f0},
        {0x00bfb74c, 0xe92d5fff}, {0x00bc8848, 0xe1a01000}, {0x00e4c670, 0x00bfb74c},
        {0x00ace98c, 0xe92d4070}, {0x00acfa2c, 0xe52d4004}, {0x00305138, 0xe92d4ff0},
        {0x00bee820, 0xe92d41f0}, {0x00c2c20c, 0xe080c002},
    };
    if (hooks[0].IsEnabled()) return true;
    for (const auto& entry : guards)
        if (!SharedAdapter::NativeWord(entry.address, entry.word)) return false;
    const struct { u32 address, word; void (*replay)(); } plan[] = {
        {0x00b4084c, 0xe92d41f0, Q15UseReplay},
        {0x009447e8, 0xe3520000, Q15BindReplay},
        {0x00b30f28, 0xe92d4010, Q15AfterItemReplay},
        {0x00af54b8, 0xe3a02000, Q15FinishGestureReplay},
        {0x00b0d3c4, 0xea011b70, Q15HealReplay},
        {0x00b6944c, 0xe92d4070, Q15HudReplay},
        {0x00b38ee8, 0xe92d47f0, Q15VaultReplay},
        {0x00afd90c, 0xe594029c, Q15FallTickReplay},
        {0x003c8c80, 0xebfcf12c, Q15GulpReplay},
        {0x00b2dcac, 0xeb03f956, Q15RecoveryPaletteReplay},
    };
    static_assert(sizeof(hooks) / sizeof(hooks[0]) == sizeof(plan) / sizeof(plan[0]), "Q15 hook plan");
    for (const auto& entry : plan)
        if (!SharedAdapter::NativeWord(entry.address, entry.word)) return false;
    if (!SharedAdapter::EffectPathMatches() || !SharedAdapter::PlayerClockMatches() ||
        !SharedAdapter::AttachActionSetter() || !SharedAdapter::AttachPlayerClock()) return false;
    for (unsigned i = 0; i < sizeof(plan) / sizeof(plan[0]); ++i) {
        if (!SharedAdapter::AttachReplay(hooks[i], plan[i].address, plan[i].word,
                                         reinterpret_cast<u32>(plan[i].replay))) {
            while (i) hooks[--i].Disable();
            return false;
        }
    }
    SharedAdapter::SetItemActionObserver(BeforeActionReplace);
    return true;
}

void Toggle(MenuEntry* entry) {
    const bool on = !enabled.load(std::memory_order_acquire);
    if (on && !Attach()) {
        entry->Name() = "Moving item use [OFF] (hook refused)";
        return;
    }
    enabled.store(on, std::memory_order_release);
    entry->Name() = on ? "Moving item use [ON]" : "Moving item use [OFF]";
    FeatureSettings::Changed(entry, on);
}
}

void Append(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("Moving item use [OFF]", nullptr, Toggle,
        "Move while drinking, eating or using powder. Roll to interrupt. Potions restore health over time.");
    FeatureSettings::Track(FeatureSettings::Id::MovingItems, entry, nativePreimages);
    menu.Append(entry);
}
}
