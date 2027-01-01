#include "feature_settings.hpp"
#include "life_honing.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include <atomic>

namespace LifeHoning {
using namespace CTRPluginFramework;
using SharedAdapter::ReplayFrame;

namespace {
enum Route { Admission, Rng, Formula, Apply, Cooldown, Update, Count };
constexpr u32 sites[] = {0xbd1af0, 0xbd1bb0, 0xbd1be4, 0xbd1c18, 0xbd1c20, 0xb0134c};
constexpr u32 words[] = {0xe1100001, 0xe59f0294, 0xed9d0a09, 0xebfd6fce, 0xed9f0a8b, 0xeaffbac5};
constexpr u32 lifeHoning = 3, greenHash = 0x97974513;
constexpr u32 offsets[] = {0xd80, 0x22b8, 0x30e0, 0x3f08, 0x4d30};
std::atomic<bool> lifeEnabled{false};
std::atomic_flag ownerBusy = ATOMIC_FLAG_INIT;
Hook hooks[Count];

constexpr unsigned slotCount = sizeof(offsets) / sizeof(offsets[0]);
struct Glow {
    u32 player, state, body, handle, durationBits, previous[slotCount], boundSlots;
    bool shown, needsRebuild;
};
Glow glow{};
struct OwnerLock {
    bool held = !ownerBusy.test_and_set(std::memory_order_acquire);
    ~OwnerLock() { if (held) ownerBusy.clear(std::memory_order_release); }
};

bool Guest(u32 object) { return object >= 0x08000000 && object < 0x0fff8000 && !(object & 3); }
bool Local(u32 player) {
    u32 root = 0;
    return Guest(player) && Process::Read32(0x0106c3f4, root) && root == player;
}
constexpr bool Whitelisted(u32 vtable, u8 type, u8 subtype) {
    return (vtable == 0x00e4cdd8 && type == 3 && (subtype == 0xed || subtype == 0xee))
        || (vtable == 0x00e4d8c8 && type == 0x1c && subtype < 4)
        || (vtable == 0x00e4d158 && type == 0x0b && subtype < 5);
}
static_assert(Whitelisted(0x00e4cdd8, 3, 0xee), "SAED");
static_assert(!Whitelisted(0x00e4cdd8, 3, 0xe0), "exclude GP phial");
static_assert(Whitelisted(0x00e4d8c8, 0x1c, 3), "active phial");
static_assert(Whitelisted(0x00e4d158, 0xb, 4), "gunlance");

bool ExactSource(u32 record) {
    u32 source = 0, vtable = 0;
    u8 owner = 0, type = 0, subtype = 0;
    return Guest(record) && Process::Read8(record + 0x66, owner) && owner == 1
        && Process::Read32(record + 0xc, source) && Guest(source)
        && Process::Read32(source, vtable) && Process::Read8(source + 0xfe, type)
        && Process::Read8(source + 0xfd, subtype) && Whitelisted(vtable, type, subtype);
}

bool CurrentObjects(u32 player, u32& state, u32& body) {
    return Local(player) && Process::Read32(player + 0xa29c, state) && Guest(state)
        && Process::Read32(player + 0xe30, body) && Guest(body);
}

void Appearance(u32 player, u32 reset) {
    reinterpret_cast<void (*)(u32, u32, u32)>(0x00b2eca4)(player, 0, reset);
}

#include "life_green_slots.inc"

bool ApplyGreen(u32 player) {
    OwnerLock lock;
    if (!lock.held)
        return false;
    u32 state = 0, body = 0, weapon = 0, handle = 0, hash = 0;
    if (!CurrentObjects(player, state, body)
        || !Process::Read32(player + 0x1008, weapon) || (weapon >> 30) != lifeHoning
        // Resource allocations can live above the actor heap (observed at 0x323CB330).
        || !Process::Read32(body + 0x6978, handle) || !handle || (handle & 3)
        || handle > UINT32_MAX - 0x5b
        || !Process::Read32(handle + 0x58, hash) || hash != greenHash)
        return false;
    if (glow.player == player && glow.state == state && glow.body == body
        && glow.handle == handle && glow.durationBits) {
        glow.durationBits = 0x42f00000;
        return true;
    }
    if (glow.player == player && glow.state == state && glow.body == body)
        return false;

    return BindGreenSlots(player, state, body, handle);
}

void UpdateGreen(u32 player) {
    OwnerLock lock;
    if (!lock.held || !glow.player)
        return;
    u32 state = 0, body = 0;
    if (!CurrentObjects(player, state, body))
        return;
    if (glow.player != player || glow.state != state || glow.body != body) {
        glow = {};
        return;
    }
    if (glow.durationBits && lifeEnabled.load(std::memory_order_acquire))
        reinterpret_cast<u32 (*)(u32, u32*)>(0x00aefe68)(player, &glow.durationBits);
    else
        glow.durationBits = 0;
    if (glow.durationBits)
        return;
    RestoreGreenSlots();
}
}  // namespace

extern "C" __attribute__((naked, used)) void LifeNativeRng() {
    asm volatile("ldr r0, =0x00f976b8\nldr pc, =0x00bd1bb4\n");
}
extern "C" __attribute__((naked, used)) void LifeNativeFormula() {
    asm volatile("vldr s0, [sp, #36]\nldr pc, =0x00bd1be8\n");
}
extern "C" __attribute__((naked, used)) void LifeNativeApply() {
    asm volatile("ldr lr, =0x00bd1c1c\nldr pc, =0x00b2db58\n");
}
extern "C" __attribute__((naked, used)) void LifeNativeCooldown() {
    asm volatile("vldr s0, 1f\nldr pc, =0x00bd1c24\n1: .word 0x44870000\n");
}
extern "C" __attribute__((naked, used)) void LifeShortCooldown() {
    asm volatile("vldr s0, 1f\nldr pc, =0x00bd1c24\n1: .word 0x41400000\n");
}
extern "C" __attribute__((naked, used)) void LifeReturn() {
    asm volatile("bx lr\n");
}
extern "C" __attribute__((naked, used)) void LifeNativeUpdate() {
    asm volatile("ldr pc, =0x00aefe68\n");
}

extern "C" __attribute__((used, noinline))
void LifeReplayPolicy(ReplayFrame* f, unsigned route) {
    const auto pc = [](void (*function)()) { return reinterpret_cast<u32>(function); };
    const bool enabled = lifeEnabled.load(std::memory_order_acquire);
    auto& r = f->r;
    switch (route) {
        case Admission: {
            const u32 value = r[0] & r[1];
            if (enabled && !value && Local(r[6]) && ExactSource(r[4])) {
                f->next = 0x00bd1af8;
                return;
            }
            f->cpsr = (f->cpsr & ~(0xc0000000u)) | (value & 0x80000000u) | (value ? 0u : 0x40000000u);
            f->next = 0x00bd1af4;
            return;
        }
        case Rng:
            f->next = enabled && Local(r[6]) ? 0x00bd1be4 : pc(LifeNativeRng);
            return;
        case Formula: {
            f->next = pc(LifeNativeFormula);
            if (!enabled || !Local(r[6]))
                return;
            u32 raw = 0;
            const u32 originalSp = reinterpret_cast<u32>(f) + sizeof(*f);
            if (!Process::Read32(originalSp + 36, raw))
                return;
            const auto damage = static_cast<s32>(raw);
            const s32 amount = static_cast<s32>(static_cast<float>(damage) * 0.075f);
            r[0] = r[6];
            r[1] = amount < 1 ? 1 : amount;
            f->next = 0x00bd1c08;
            return;
        }
        case Apply:
            f->next = enabled && ApplyGreen(r[0]) ? 0x00bd1c1c : pc(LifeNativeApply);
            if (f->next == 0x00bd1c1c)
                f->lr = f->next;
            return;
        case Cooldown:
            f->next = enabled && Local(r[6]) ? pc(LifeShortCooldown) : pc(LifeNativeCooldown);
            return;
        case Update: {
            const u32 player = r[0];
            f->next = pc(LifeNativeUpdate);
            if (!Local(player))
                return;
            {
                OwnerLock lock;
                if (!lock.held || !glow.player)
                    return;
            }
            r[0] = reinterpret_cast<u32 (*)(u32, u32)>(0x00aefe68)(player, r[1]);
            UpdateGreen(player);
            f->next = pc(LifeReturn);
            return;
        }
    }
}

FRAME_REPLAY(LifeAdmissionReplay, 0, LifeReplayPolicy)
FRAME_REPLAY(LifeRngReplay, 1, LifeReplayPolicy)
FRAME_REPLAY(LifeFormulaReplay, 2, LifeReplayPolicy)
FRAME_REPLAY(LifeApplyReplay, 3, LifeReplayPolicy)
FRAME_REPLAY(LifeCooldownReplay, 4, LifeReplayPolicy)
FRAME_REPLAY(LifeUpdateReplay, 5, LifeReplayPolicy)

namespace {
void Toggle(MenuEntry* entry) {
    const bool previous = lifeEnabled.load(std::memory_order_relaxed);
    if (!previous) {
        void (*const callbacks[])() = {LifeAdmissionReplay, LifeRngReplay, LifeFormulaReplay,
            LifeApplyReplay, LifeCooldownReplay, LifeUpdateReplay};
        for (unsigned i = 0; i < Count; ++i) {
            if (!SharedAdapter::AttachReplay(hooks[i], sites[i], words[i], reinterpret_cast<u32>(callbacks[i]))) {
                entry->Name() = "Life Honing: hook refused";
                return;
            }
        }
    }
    lifeEnabled.store(!previous, std::memory_order_release);
    entry->Name() = previous ? "Life Honing [OFF]" : "Life Honing [ON]";
    FeatureSettings::Changed(entry, !previous);
}
}

void AppendMenu(PluginMenu& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("Life Honing [OFF]", nullptr, Toggle);
    FeatureSettings::Track(FeatureSettings::Id::LifeHoning, entry, nativePreimages);
    menu.Append(entry);
}
}  // namespace LifeHoning
