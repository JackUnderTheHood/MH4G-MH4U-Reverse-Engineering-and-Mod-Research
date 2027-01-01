#include "gathering_state.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include <atomic>

namespace GatheringQoL {
using namespace CTRPluginFramework;
using SharedAdapter::ReplayFrame;
extern std::atomic<bool> gatheringReady;

namespace {
constexpr u32 exponentBit = 1u << 23;
std::atomic<u32> pendingFinish{0};

bool UsesScaledRewardDelay(u32 action) {
    // These actions count down in game ticks while the animation runs at 2x.
    const u32 family = GatheringFamily(action);
    return action == 0x004e0001 || action == 0x00540001
        || family == 2 || family == 3 || family == StashFamily;
}
constexpr u32 Exponent(u32 bits) { return (bits >> 23) & 0xff; }
constexpr u32 Twice(u32 bits) {
    return !(bits >> 31) && Exponent(bits) > 0 && Exponent(bits) < 254 ? bits + exponentBit : bits;
}
constexpr u32 HalfDelay(u32 bits) {
    return !(bits >> 31) && Exponent(bits) > 1 && Exponent(bits) < 255 ? bits - exponentBit : bits;
}
static_assert(Twice(0x3f800000) == 0x40000000, "speed x2");
static_assert(Twice(0x7f000000) == 0x7f000000, "reject overflow");
static_assert(HalfDelay(0x42f00000) == 0x42700000, "120 to 60");
static_assert(HalfDelay(0x42200000) == 0x41a00000, "cannon pickup 40 to 20");
static_assert(HalfDelay(0x7f800000) == 0x7f800000, "reject infinite");

bool GuestAddress(u32 addr) { return addr >= 0x08000000 && addr < 0x0ffd0000 && !(addr & 3); }

bool PlayerAction(u32 player, u32& action) {
    u32 root = 0;
    return GuestAddress(player)
        && Process::Read32(0x0106c3f4, root) && root == player
        && Process::Read32(player + 0x11a8, action);
}

bool MatchesRewardFamily(u32 action, u32 family) {
    if (family < 6 || family == StashFamily)
        return GatheringFamily(action) == family;
    return (family == 6 && action == 0x00940000) || (family == 7 && action == 0x00950001);
}

bool PositiveTicks(u32 bits) { return bits && bits < 0x7f800000; }

u32& SavedSingle(ReplayFrame* frame, unsigned n) {
    // FRAME_REPLAY stores d0-d15 immediately below ReplayFrame.
    return *reinterpret_cast<u32*>(reinterpret_cast<u32>(frame) - 128 + 4 * n);
}
}

extern "C" __attribute__((naked, used)) void GatheringNativeSpeed() {
    asm volatile("vldr s1, [r1, #0x39c]\nldr pc, =0x00afd8c0\n");
}
extern "C" __attribute__((naked, used)) void GatheringNativeDelay() {
    asm volatile("vstr s19, [r0, #0x38]\nldr pc, =0x00b3f704\n");
}
extern "C" __attribute__((naked, used)) void GatheringNativeCannonDelay() {
    asm volatile("vstr s0, [r0, #0x38]\nldr pc, =0x00b3f788\n");
}

extern "C" __attribute__((used, noinline))
void GatheringTimingPolicy(ReplayFrame* frame, unsigned route) {
    const auto& r = frame->r;
    const bool rate = route == 0;
    frame->next = reinterpret_cast<u32>(rate ? &GatheringNativeSpeed
        : route == 1 ? &GatheringNativeDelay : &GatheringNativeCannonDelay);
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    u32 action = 0, owner = 0, bits = 0;
    const u32 player = r[rate ? 6 : 4];
    if (!PlayerAction(player, action))
        return;
    if (rate) {
        if ((GatheringFamily(action) != NoFamily || IsCannonPickup(action))
            && Process::Read32(player + 0xe30, owner) && owner == r[1] && GuestAddress(owner)
            && Process::Read32(owner + 0x39c, bits)) {
            SavedSingle(frame, 1) = Twice(bits);
            frame->next = 0x00afd8c0;
        }
        return;
    }
    if (!MatchesRewardFamily(action, r[5]) || !Process::Read32(player + 0xa29c, owner)
        || owner != r[0] || !GuestAddress(owner))
        return;
    pendingFinish.store(0, std::memory_order_relaxed);
    if (route == 2) {
        SavedSingle(frame, 0) = HalfDelay(SavedSingle(frame, 0));
    } else if (UsesScaledRewardDelay(action)) {
        const u32 delay = SavedSingle(frame, 19);
        const u32 half = HalfDelay(delay);
        if (half != delay && Process::Write32(owner + 0x38, half))
            frame->next = 0x00b3f704;
    }
}

extern "C" __attribute__((used, noinline))
void GatheringRewardTimingPolicy(ReplayFrame* frame, unsigned route) {
    enum { FirstPhase, RewardPhase, WorldGate, Finish };
    const auto& r = frame->r;
    const bool zero = frame->cpsr & 0x40000000;
    if (route < WorldGate) {
        frame->lr = route == FirstPhase ? 0x00b3f79c : 0x00b3f468;
        frame->next = 0x00aefe68;
    } else if (route == WorldGate) {
        frame->next = zero ? 0x00b3f494 : 0x00b3fbdc;
        if (!zero)
            return;
    } else {
        frame->next = zero ? 0x00b3fee4 : 0x00b3fdf4;
    }
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    const u32 player = r[4];
    u32 action = 0, state = 0;
    if (!PlayerAction(player, action) || !MatchesRewardFamily(action, r[5])
        || !Process::Read32(player + 0xa29c, state) || !GuestAddress(state))
        return;
    const u32 timer = state + 0x38;
    u32 delay = 0;
    const bool readDelay = Process::Read32(timer, delay);
    const bool pending = readDelay && PositiveTicks(delay);

    if (route == WorldGate) {
        // The original world check allowed the award. Consume its timer before
        // entering the native node/reward path, so one action can award once.
        if (!readDelay || (pending && !Process::Write32(timer, 0))
            || (r[5] == StashFamily && !AllowStashReward(player)))
            frame->next = 0x00b3fbdc;
        return;
    }

    const bool retry = pendingFinish.load(std::memory_order_relaxed) == state;
    if (route == Finish) {
        if (zero && !retry)
            return;
        u32 body = 0;
        u8 phase = 0;
        if (!Process::Read32(player + 0xe30, body) || !GuestAddress(body)
            || !Process::Read8(body + 5, phase) || phase != 2)
            return;
        if (retry) {
            pendingFinish.store(0, std::memory_order_relaxed);
            frame->next = 0x00b3fdf4;
        } else if (pending) {
            // One more native update can finish an award blocked on the last
            // frame. A continuing refusal still takes the normal exit.
            pendingFinish.store(state, std::memory_order_relaxed);
            frame->next = 0x00b3f734;
        }
        return;
    }
    if (!pending || r[0] != player || r[1] != timer)
        return;
    u32 step = 0;
    const bool expires = Process::Read32(player + 0x14, step) && PositiveTicks(step) && step >= delay;
    if (route == FirstPhase) {
        // Rewards cannot run in phase one. Keep a positive deadline until the
        // original phase-two update can consume it.
        if (expires) {
            frame->r[0] = 0;
            frame->next = frame->lr;
        }
        return;
    }

    u16 animation = 0;
    if (expires || retry || (Process::Read16(player + 0x246, animation) && (animation & 4)))
        frame->next = 0x00b3f47c;  // Keep the deadline pending until the native world check succeeds.
}

FRAME_REPLAY(GatheringRateReplay, 0, GatheringTimingPolicy)
FRAME_REPLAY(GatheringDelayReplay, 1, GatheringTimingPolicy)
FRAME_REPLAY(GatheringCannonDelay, 2, GatheringTimingPolicy)
FRAME_REPLAY(GatheringFirstPhaseTick, 0, GatheringRewardTimingPolicy)
FRAME_REPLAY(GatheringRewardTick, 1, GatheringRewardTimingPolicy)
FRAME_REPLAY(GatheringRewardGate, 2, GatheringRewardTimingPolicy)
FRAME_REPLAY(GatheringRewardEnd, 3, GatheringRewardTimingPolicy)
}  // namespace GatheringQoL
