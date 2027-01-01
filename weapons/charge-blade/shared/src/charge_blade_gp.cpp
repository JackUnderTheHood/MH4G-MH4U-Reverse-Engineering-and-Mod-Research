#include "feature_settings.hpp"
#include "charge_blade_gp.hpp"
#include "gp_circular_effect.hpp"
#include "gp_circular_policy.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include "shared_gp_window.hpp"
#include "shared_action_setter.hpp"
#include <atomic>

namespace ChargeBladeGp {
using namespace CTRPluginFramework;
namespace {
constexpr u32 fast = GpCircularEffectPolicy::Fast, charge = GpCircularEffectPolicy::Charge;
using GpCircularEffectPolicy::FamilyFor;
constexpr u32 circular = GpCircularEffectPolicy::Enabled;
constexpr u32 standstillChargeAction = 0x00340400;

std::atomic<u32> gpEnabled{0};
std::atomic<u32> windowSequence{0}, windowPlayer{0}, windowAnimation{0}, windowAction{0};

void PublishWindow(u32 player, u32 state, u32 action) {
    u32 sequence = windowSequence.load(std::memory_order_relaxed);
    if ((sequence & 1) || !windowSequence.compare_exchange_strong(
            sequence, sequence + 1, std::memory_order_acq_rel))
        return;
    windowPlayer.store(player, std::memory_order_relaxed);
    windowAnimation.store(state, std::memory_order_relaxed);
    windowAction.store(action, std::memory_order_relaxed);
    windowSequence.store(sequence + 2, std::memory_order_release);
}
Hook contactHook, nativeWindowHook;

bool PlayerAddress(u32 player) {
    return player >= 0x08000000 && player < 0x3fff0000 && !(player & 3);
}
bool State(u32 player, u32& state) {
    return Process::Read32(player + 0xa29c, state) && state >= 0x08000000
        && state < 0x3ffff000 && !(state & 3);
}
bool RedShield(u32 state) {
    u32 timer = 0;
    return Process::Read32(state + 0x60, timer) && timer != 0;
}
}

extern "C" __attribute__((naked, used)) void FastContactNative() {
    asm volatile("strb r9, [r0, #0x371]\nldr pc, =0x00b0553c\n");
}
extern "C" __attribute__((naked, used)) void ChargeResultContinue() {
    asm volatile("bx lr\n");
}
extern "C" __attribute__((naked, used, noinline))
void ChargeSubmit(u32, u32, u32, u32) {
    asm volatile("push {r4, lr}\n"
                 "mov r4, r3\n"
                 "ldr r3, =0x00340400\n"
                 "ldr ip, [r4, #0x60]\n"
                 "cmp ip, #0\n"
                 "ldr lr, =0x00ca92a8\n"
                 "blx lr\n"
                 "pop {r4, pc}\n");
}

extern "C" __attribute__((used, noinline))
void GpReplayPolicy(SharedAdapter::ReplayFrame* f, unsigned route) {
    auto& r = f->r;
    const u32 settings = Settings();
    if (route == 3) {
        // Replay the native GP helper's tail branch to the original flag setter.
        f->next = 0x00b56160;
        u32 player = 0, state = 0, action = 0, flags = 0;
        if ((settings & circular) && r[1] == 0x2000 &&
            Process::Read32(0x0106c3f4, player) && player == r[0] && PlayerAddress(player) &&
            Process::Read32(player + 0x11a8, action) && FamilyFor(action) == circular &&
            State(player, state) && Process::Read32(state + 0xf0, flags) && flags == 0x13)
            PublishWindow(player, state, action);
        return;
    }
    const u32 mask = settings & (fast | charge);
    const u32 originalR0 = r[0];
    if (route == 1) f->next = reinterpret_cast<u32>(&FastContactNative);
    if (!mask || (route == 1 && !(mask & fast)) || (route == 2 && !(mask & charge)))
        return;
    u32 player = 0, state = 0, action = 0;
    if (!Process::Read32(0x0106c3f4, player) || !PlayerAddress(player))
        return;

    if (route == 1) {
        u8 pending = 0;
        if (originalR0 == player + 0xe38 && r[9] == 5 && r[10] - 3 <= 2
            && Process::Read32(originalR0 + 0x370, action) && FamilyFor(action) == fast
            && State(player, state) && RedShield(state)
            && Process::Read8(state + 0x489, pending))
            Process::Write8(state + 0x489, pending | 2);
        return;
    }
    if (originalR0 != player || !Process::Read32(player + 0x11a8, action))
        return;
    if (FamilyFor(action) != charge || r[1] != 5 || r[2] - 3 > 2 || !State(player, state))
        return;
    const bool standstill = action == standstillChargeAction;
    if (!standstill) {
        // The chained action can enter the shared result setter without a GP.
        constexpr u32 windowMask = GpCircularEffectPolicy::WindowMask;
        u32 flags = 0;
        if (!Process::Read32(state + 0xf0, flags) || (flags & windowMask) != windowMask)
            return;
    }
    if (RedShield(state))
        ChargeSubmit(player, r[1], r[2], state);
    if (r[2] != 5) {
        r[0] = state;
        f->next = reinterpret_cast<u32>(&ChargeResultContinue);
    }
}

WindowOpening ApplySharedWindow(u32 actor, u32 &requested) {
    const u32 settings = Settings();
    const u32 mask = settings & (fast | charge);
    u32 player = 0, state = 0, action = 0, gate = 0;
    if (requested != 2 || !mask || !Process::Read32(0x0106c3f4, player) ||
        player != actor || !PlayerAddress(player) || !Process::Read32(player + 0x11a8, action)) return {};
    const u32 family = FamilyFor(action);
    if (!(family & mask) || !State(player, state) ||
        !Process::Read32(state + 0xf0, gate) || gate != 1) return {};
    requested = 0x2012;
    if (family == charge && (settings & circular)) return {player, state, action};
    return {};
}

void ObserveSharedWindow(const WindowOpening &opening) {
    PublishWindow(opening.player, opening.state, opening.action);
}

FRAME_REPLAY(GpContactReplay, 1, GpReplayPolicy)
FRAME_REPLAY(GpNativeWindowReplay, 3, GpReplayPolicy)
void OnActionSetter(SharedAdapter::ReplayFrame& frame) {
    GpReplayPolicy(&frame, 2);
}

namespace {
bool AttachContact() {
    return SharedAdapter::AttachReplay(contactHook, 0x00b05538, 0xe5c09371,
                                       reinterpret_cast<u32>(&GpContactReplay));
}

bool AttachNativeWindow() {
    return SharedAdapter::AttachReplay(nativeWindowHook, 0x00ca78f8, 0xeafaba18,
                                       reinterpret_cast<u32>(&GpNativeWindowReplay));
}

void Toggle(MenuEntry* entry, u32 bit) {
    const u32 previous = gpEnabled.load(std::memory_order_relaxed);
    const char* label = bit == fast ? "Fast morph slash GP" : "Charged slash GP";
    if (!(previous & bit)
        && ((bit == charge && !SharedAdapter::NativeWord(0x00ca92a8, 0xe92d41f0))
            || !SharedAdapter::AttachGpWindow() ||
            !(bit == fast ? AttachContact() : SharedAdapter::AttachActionSetter()))) {
        entry->Name() = std::string(label) + ": hook refused";
        return;
    }
    gpEnabled.store(previous ^ bit, std::memory_order_release);
    entry->Name() = std::string(label) + ((previous & bit) ? " [OFF]" : " [ON]");
    FeatureSettings::Changed(entry, !(previous & bit));
}
}

u32 Settings() { return gpEnabled.load(std::memory_order_acquire); }

u32 WindowSequence(u32 player, u32 state, u32 action) {
    const u32 sequence = windowSequence.load(std::memory_order_acquire);
    if ((sequence & 1) || player != windowPlayer.load(std::memory_order_relaxed) ||
        state != windowAnimation.load(std::memory_order_relaxed) ||
        action != windowAction.load(std::memory_order_relaxed))
        return 0;
    std::atomic_thread_fence(std::memory_order_acquire);
    return windowSequence.load(std::memory_order_relaxed) == sequence ? sequence : 0;
}

void AppendMenu(PluginMenu& menu, bool nativePreimages) {
    auto* folder = new MenuFolder("Charge Blade GP");
    auto* fastEntry = new MenuEntry("Fast morph slash GP [OFF]", nullptr,
        [](MenuEntry* e) { Toggle(e, fast); });
    auto* chargeEntry = new MenuEntry("Charged slash GP [OFF]", nullptr,
        [](MenuEntry* e) { Toggle(e, charge); });
    FeatureSettings::Track(FeatureSettings::Id::FastMorph, fastEntry, nativePreimages);
    FeatureSettings::Track(FeatureSettings::Id::ChargedSlash, chargeEntry, nativePreimages);
    folder->Append(fastEntry);
    folder->Append(chargeEntry);
    auto* circularEntry = new MenuEntry("GP Circular Effect [OFF]", nullptr, [](MenuEntry* entry) {
        if (!(Settings() & circular) && !AttachNativeWindow()) {
            entry->Name() = "GP Circular Effect: hook refused";
            return;
        }
        const u32 previous = gpEnabled.fetch_xor(circular, std::memory_order_acq_rel);
        entry->Name() = (previous & circular) ? "GP Circular Effect [OFF]" : "GP Circular Effect [ON]";
        FeatureSettings::Changed(entry, !(previous & circular));
    });
    FeatureSettings::Track(FeatureSettings::Id::CircularEffect, circularEntry, nativePreimages && GpCircularEffectReady());
    folder->Append(circularEntry);
    menu.Append(folder);
}
}  // namespace ChargeBladeGp
