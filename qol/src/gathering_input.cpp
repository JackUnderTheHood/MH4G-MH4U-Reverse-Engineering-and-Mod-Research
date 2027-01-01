#include "feature_settings.hpp"
#include "gathering_state.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"
#include "shared_action_setter.hpp"
#include <CTRPluginFramework.hpp>
#include <atomic>

namespace GatheringQoL {
using namespace CTRPluginFramework;
using SharedAdapter::ReplayFrame;
std::atomic<bool> gatheringReady{false};
namespace {
std::atomic_flag busy = ATOMIC_FLAG_INIT;
std::atomic<bool> overlap{false};
Session session{};
// Once an automatic action has started, its award may use only this slot.
// Retain the restriction if a pool callback retires the selection mid-action.
struct RepeatAward {
    Owner owner;
    Target target;
    u32 family;
    bool retired;
} repeatAward{};

struct Lock {
    bool held = !busy.test_and_set(std::memory_order_acquire);
    Lock() {
        if (!held)
            overlap.store(true, std::memory_order_release);
        else if (overlap.exchange(false, std::memory_order_acq_rel))
            session.Fail();
    }
    ~Lock() { if (held) busy.clear(std::memory_order_release); }
};

bool Guest(u32 addr) { return addr >= 0x08000000 && addr < 0x0ffec000 && !(addr & 3); }
bool IsLocal(u32 player) {
    u32 root = 0;
    return Guest(player) && Process::Read32(0x0106c3f4, root) && root == player;
}
bool Snapshot(u32 player, Owner& out) {
    out.player = player;
    return IsLocal(player)
        && Process::Read32(player + 0xe30, out.body) && Guest(out.body)
        && Process::Read32(player + 0xa29c, out.state) && Guest(out.state);
}
u16 Buttons(const Owner& owner) {
    u16 input = 0;
    return Process::Read16(owner.body + 0x3a8, input) ? input : 0;
}
constexpr u32 poolRoot = 0x00f9953c;
constexpr u32 worldRoot = 0x00f9fb1c;
constexpr u32 stashPending = 0xd741;
constexpr u32 stashItems = 0xd742;
constexpr u8 stashNodeType = 6;

bool StashHasItems() {
    u32 world = 0;
    u8 pending = 0;
    if (!Process::Read32(worldRoot, world) || !Guest(world)
        || !Process::Read8(world + stashPending, pending) || pending != 1)
        return false;
    for (unsigned i = 0; i < 5; ++i) {
        const u32 entry = world + stashItems + i * 4;
        u16 id = 0, count = 0;
        if (Process::Read16(entry, id) && id && Process::Read16(entry + 2, count)
            && count && count <= 0x7fff)
            return true;
    }
    return false;
}

bool IsCrouchedFamily(u32 family) { return family == 1 || family == 5; }

bool IsRepeatIdle(u32 family, u32 action, bool combo) {
    const bool crouched = IsCrouchedFamily(family);
    if (combo)
        return action == (crouched ? 0x000e0a01u : 0x00000a00u);
    return crouched ? action == 1 || action == 0x00180001 : action == 0;
}

bool MatchesFamily(u32 family, u8 type) {
    // Monster mining and bug catching use aliases of the stock tool families.
    // Type 0x1c combat drops and type 0x12 cannonballs only get a single pickup.
    switch (family) {
        case 0:
        case 1: return type == 0;
        case 2: return type == 2 || type == 0x1d;
        case 3: return type == 3 || type == 0x1b;
        case 4:
        case 5: return type == 1;
        case StashFamily: return type == stashNodeType;
        default: return false;
    }
}

bool ReadNode(const Owner& owner, u32 node, Target& target) {
    u32 manager = 0, current = 0;
    u16 quantity = 0;
    u8 occupied = 0, region = 0;
    if (!Process::Read32(poolRoot, manager) || !Guest(manager) || node < manager + 0x1c)
        return false;
    const u32 delta = node - manager - 0x1c;
    target.manager = manager;
    target.node = node;
    return delta % 0x94 == 0 && delta / 0x94 < 128
        && Process::Read8(node + 4, occupied) && occupied
        && Process::Read16(node + 0x30, quantity) && quantity
        && Process::Read8(node + 0x54, target.type)
        && Process::Read32(node + 0x28, target.payload)
        && (target.type == stashNodeType ? !target.payload && quantity == 0xffff : target.payload != 0)
        && Process::Read16(node + 0x2c, target.serial)
        && Process::Read8(node + 0x2f, target.region)
        && Process::Read8(owner.body + 9, region) && target.region == region
        && Process::Read32(poolRoot, current) && manager == current;
}

bool SameSelection(const Owner& owner, const Target& target) {
    u32 payload = 0;
    return Process::Read32(owner.state + 0x5a4, payload) && payload == target.payload;
}

bool TargetAvailable(const Owner& owner, const Target& target) {
    Target live{};
    return ReadNode(owner, target.node, live) && live == target;
}

void ObserveCycle(const Owner& owner, u32 family, bool starting, bool normalEnd) {
    if (session.fault || !(owner == session.owner))
        return;
    u8 phase = 0;
    if (starting) {
        if (session.phase != Session::Selected)
            return;
        if (family == session.family && Process::Read8(owner.body + 5, phase) && phase == 0
            && SameSelection(owner, session.target) && TargetAvailable(owner, session.target))
            session.phase = Session::Running;
        else
            session.CancelCycle();
        return;
    }
    session.tool.Retire();
    if (normalEnd && session.phase == Session::Running && session.awarded && family == session.family
        && Process::Read8(owner.body + 7, phase) && phase == 0
        && SameSelection(owner, session.target) && TargetAvailable(owner, session.target))
        session.phase = Session::Complete;
    else
        session.CancelCycle();
}
enum Edge { Begin, Skip, Early, ClearTail, AfterClear, Sample, Normal,
            CycleStart, CycleEnd, CycleInterrupted };
}  // namespace

bool AllowStashReward(u32 player) {
    Lock lock;
    if (!lock.held)
        return false;
    if (!repeatAward.target.node || repeatAward.family != StashFamily || repeatAward.owner.player != player)
        return true;
    Owner owner{};
    return !repeatAward.retired && Snapshot(player, owner) && owner == repeatAward.owner
        && SameSelection(owner, repeatAward.target) && TargetAvailable(owner, repeatAward.target)
        && StashHasItems();
}

#define Q9_NATIVE(name, instruction, continuation) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile(instruction "\nldr pc, =" #continuation "\n"); \
    }
Q9_NATIVE(Q9InputBeginNative, "push {r4-r11, lr}", 0x00b05b8c)
Q9_NATIVE(Q9InputClearNative, "add sp, sp, #4", 0x00b05c5c)
Q9_NATIVE(Q9InputAfterClearNative, "ldrh r0, [r5, #0x12]", 0x00b05d40)
Q9_NATIVE(Q9InputNormalNative, "ldr r0, [r7, #0x29c]", 0x00b061e4)
Q9_NATIVE(Q9CycleStartNative, "push {r4-r11, lr}", 0x00b3f3dc)
Q9_NATIVE(Q9CycleEndNative, "cmp r5, #10", 0x00b3fe30)
#undef Q9_NATIVE

extern "C" __attribute__((used, noinline))
void GatheringInputPolicy(ReplayFrame* f, unsigned index) {
    const auto pc = [](void (*function)()) { return reinterpret_cast<u32>(function); };
    const auto& r = f->r;
    const auto edge = static_cast<Edge>(index);
    const bool zero = f->cpsr & 0x40000000;
    switch (edge) {
        case Begin: f->next = pc(Q9InputBeginNative); break;
        case Skip:  f->next = zero ? 0x00b05bbc : 0x00b05d74; if (zero) return; break;
        case Early: f->next = zero ? 0x00b061e8 : 0x00b05c30; if (!zero) return; break;
        case ClearTail: f->next = pc(Q9InputClearNative); break;
        case AfterClear: f->next = pc(Q9InputAfterClearNative); break;
        case Sample: f->r[0] = r[6]; f->next = 0x00b05fec; break;
        case Normal: f->next = pc(Q9InputNormalNative); break;
        case CycleStart: f->next = pc(Q9CycleStartNative); break;
        case CycleEnd: f->next = pc(Q9CycleEndNative); break;
        case CycleInterrupted: f->r[0] = r[4]; f->next = 0x00b3fe08; break;
    }
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    if (!lock.held)
        return;
    const auto sp = reinterpret_cast<u32>(f) + sizeof(*f);
    const u32 player = edge == Begin || edge == CycleStart ? r[0]
        : edge == CycleEnd || edge == CycleInterrupted ? r[4] : r[6];
    Owner owner{};
    const bool current = Snapshot(player, owner);
    switch (edge) {
        case Begin:
            if (current) {
                if (repeatAward.target.node && !(repeatAward.owner == owner))
                    repeatAward = {};
                session.Begin(owner, sp);
            }
            break;
        case Normal:
        case Early:
        case ClearTail:
            session.Finish(player, sp + 56, edge == Normal && current && owner == session.owner,
                           edge == Normal && current ? Buttons(owner) : 0);
            break;
        case Skip:
        case AfterClear:
            if (current && owner == session.owner && session.entrySp == sp + 56)
                session.sampleBlocked = true;
            break;
        case Sample: {
            // Preserve the stock L/input-mode cancellation while retaining a
            // selected cycle across a released A or a temporary input clear.
            u8 mode = 0;
            if (current && owner == session.owner && session.entrySp == sp + 56 && !(Buttons(owner) & 0x20)
                && Process::Read8(owner.state + 0x588, mode) && mode)
                session.CancelCycle();
            break;
        }
        case CycleStart:
        case CycleEnd:
        case CycleInterrupted:
            if (current)
                ObserveCycle(owner, edge == CycleStart ? r[1] : r[5],
                             edge == CycleStart, edge == CycleEnd);
            break;
    }
}

FRAME_REPLAY(GatheringInputBegin, 0, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputSkip, 1, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputEarly, 2, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputClear, 3, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputAfterClear, 4, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputSample, 5, GatheringInputPolicy)
FRAME_REPLAY(GatheringInputNormal, 6, GatheringInputPolicy)
FRAME_REPLAY(GatheringCycleStart, 7, GatheringInputPolicy)
FRAME_REPLAY(GatheringCycleEnd, 8, GatheringInputPolicy)
FRAME_REPLAY(GatheringCycleInterrupted, 9, GatheringInputPolicy)

extern "C" __attribute__((used))
void GatheringBeforeActionReplace(const ReplayFrame& f) {
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    if (!lock.held || !IsLocal(f.r[0]))
        return;
    if (repeatAward.owner.player == f.r[0])
        repeatAward = {};
    if (session.owner.player != f.r[0])
        return;
    session.tool.Retire();
    const bool crouched = IsCrouchedFamily(session.family);
    const bool stand = f.r[1] == 0 && f.r[2] == 0 && (f.lr == 0x00b29594 || f.lr == 0x00b291ec);
    const bool squat = f.r[1] == 0 && f.r[2] == 0x18 && crouched && f.lr == 0x00b29638;
    const bool comboStand = !crouched && f.r[2] == 0 && (f.lr == 0x00b292c0 || f.lr == 0x00b29420);
    const bool comboSquat = crouched && f.r[2] == 0xe && f.lr == 0x00b29614;
    const bool combo = f.r[1] == 0xa && (comboStand || comboSquat);
    if (session.phase != Session::Complete || !(stand || squat || combo))
        session.CancelCycle();
}

void RegisterSharedActionObserver() {
    SharedAdapter::SetGatheringActionObserver(GatheringBeforeActionReplace);
}

extern "C" __attribute__((naked, used)) void GatheringNativeAwardNode() {
    asm volatile("ldrb r0, [r4, #0x2e]\nldr pc, =0x0059f9dc\n");
}

extern "C" __attribute__((naked, used)) void GatheringNativeAwardResult() {
    asm volatile("ldr r2, =0x00ee2c04\nldr pc, =0x00af9908\n");
}

extern "C" __attribute__((used, noinline))
void GatheringAwardPolicy(ReplayFrame* f, unsigned route) {
    const u32 sp = reinterpret_cast<u32>(f) + sizeof(*f);
    if (route >= 2) {
        const u32 stashIndex = f->r[4];
        // Resume the original loop increment or the fixed item's NOP.
        if (route == 2)
            ++f->r[4];
        f->next = route == 2 ? 0x00687200 : 0x00687234;
        u32 caller = 0, world = 0;
        if (!gatheringReady.load(std::memory_order_acquire) || f->r[0] > 2
            || !Process::Read32(sp + 0x2c, caller) || caller != 0x00b3f8f0
            || !Process::Read32(worldRoot, world) || world != f->r[5] || !Guest(world))
            return;
        u16 count = 0;
        if (route == 2 && (stashIndex >= 5
            || !Process::Read16(world + stashItems + 4 * stashIndex + 2, count) || !count || count > 0x7fff))
            return;
        Lock lock;
        Owner owner{};
        if (lock.held && session.phase == Session::Running && session.family == StashFamily
            && Snapshot(f->r[8], owner) && owner == session.owner
            && SameSelection(owner, session.target) && TargetAvailable(owner, session.target)) {
            session.matchedAwardNode = true;
            session.awarded = true;
        }
        return;
    }
    if (route == 0) {
        f->next = reinterpret_cast<u32>(&GatheringNativeAwardNode);
    } else {
        f->next = reinterpret_cast<u32>(&GatheringNativeAwardResult);
    }
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    if (route != 0) {
        // B778A4 returns 0 for a new stack, 1 for an addition and 2
        // for a partial addition. A modal or capped stack may deny it.
        if (f->r[0] > 2 || !f->r[4] || !f->r[5])
            return;
        Lock lock;
        u32 caller = 0;
        if (lock.held && session.phase == Session::Running && f->r[7] == session.owner.player
            && session.matchedAwardNode && Process::Read32(sp + 36, caller) && caller == 0x00b3fbb0)
            session.awarded = true;
        return;
    }

    // The native lookup saves the player's r4/r5 and the exact award caller.
    u32 caller = 0, player = 0, family = 0;
    Owner owner{};
    if (!Process::Read32(sp + 0x1c, caller) || caller != 0x00b3f8bc
        || !Process::Read32(sp, player) || !Snapshot(player, owner)
        || !Process::Read32(sp + 4, family))
        return;
    Lock lock;
    if (!lock.held) {
        f->next = 0x0059fb64;
        return;
    }
    const bool automatic = repeatAward.target.node && owner == repeatAward.owner
        && family == repeatAward.family;
    const bool tracking = owner == session.owner && session.phase == Session::Running
        && family == session.family;
    if (!automatic && !tracking)
        return;
    Target candidate{};
    const bool valid = ReadNode(owner, f->r[4], candidate);
    if (automatic && (repeatAward.retired || !valid || !(candidate == repeatAward.target))) {
        // Continue the original search before the foreign slot can lose a use.
        f->next = 0x0059fb64;
        return;
    }
    if (tracking)
        session.matchedAwardNode = valid && candidate == session.target;
}

FRAME_REPLAY(GatheringAwardNode, 0, GatheringAwardPolicy)
FRAME_REPLAY(GatheringAwardResult, 1, GatheringAwardPolicy)
FRAME_REPLAY(GatheringStashReturnedItem, 2, GatheringAwardPolicy)
FRAME_REPLAY(GatheringStashFallbackItem, 3, GatheringAwardPolicy)

extern "C" __attribute__((naked, used)) void Q9NativeConsume() {
    asm volatile("ldr lr, =0x00af97f0\nldr pc, =0x00b25444\n");
}

bool ValidateLiveTool(u32 player, u32 family, bool consume) {
    if (family != 2 && family != 3)
        return false;
    Owner owner{};
    u8 nativePhase = 0, region = 0;
    u16 action = 0, item = 0;
    if (!Snapshot(player, owner) || !(owner == session.owner)
        || !Process::Read8(owner.body + 5, nativePhase) || nativePhase != 2
        || !Process::Read16(owner.body + 0x372, action) || action != (family == 2 ? 0x51 : 0x52)
        || !Process::Read16(owner.state + 0x586, item) || item != (family == 2 ? 0xa1 : 0xa4)
        || !Process::Read8(owner.body + 9, region)) {
        if (session.owner.player == player)
            session.tool.Retire();
        return false;
    }
    return !session.fault && session.tool.Check(family, region, consume);
}

extern "C" __attribute__((used, noinline))
void GatheringToolPolicy(ReplayFrame* f, unsigned route) {
    const auto& r = f->r;
    if (route < 2) {
        f->r[1] = 0xbc;
        f->next = route == 0 ? 0x00b3f614 : 0x00b3f654;
        if (gatheringReady.load(std::memory_order_acquire)) {
            Lock lock;
            if (lock.held && r[5] == route + 2)
                ValidateLiveTool(r[4], route + 2, false);
        }
        return;
    }
    f->next = 0x00af97f0;
    if (!(f->cpsr & 0x40000000u))
        return;
    f->next = reinterpret_cast<u32>(&Q9NativeConsume);
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    if (!lock.held)
        return;
    const u32 sp = reinterpret_cast<u32>(f) + sizeof(*f);
    u32 caller = 0, family = 0, player = 0;
    if (Process::Read32(sp + 36, caller) && caller == 0x00b3fbb0
        && Process::Read32(sp + 16, family) && Process::Read32(sp + 12, player)
        && player == r[7] && player == r[0] && ValidateLiveTool(player, family, true)) {
        f->next = 0x00af97f0;
        f->lr = 0x00af97f0;
    }
}

FRAME_REPLAY(GatheringMineStart, 0, GatheringToolPolicy)
FRAME_REPLAY(GatheringCatchStart, 1, GatheringToolPolicy)
FRAME_REPLAY(GatheringToolConsume, 2, GatheringToolPolicy)

#define Q9_REPLAY_NATIVE(name, instruction, continuation) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile(instruction "\nldr pc, =" #continuation "\n"); \
    }
Q9_REPLAY_NATIVE(Q9PoolResetNative, "push {r4-r6, lr}", 0x005973a0)
Q9_REPLAY_NATIVE(Q9PoolRemoveNative, "push {r4-r6, lr}", 0x005a01e4)
Q9_REPLAY_NATIVE(Q9PoolRootNoopNative, "str r0, [r4]", 0x005a12dc)
Q9_REPLAY_NATIVE(Q9PoolRootReplaceNative, "str r6, [r0]", 0x005a1328)
Q9_REPLAY_NATIVE(Q9PoolRootOtherNative, "str r0, [r4]", 0x00cdc168)
Q9_REPLAY_NATIVE(Q9PromptNative, "strb r1, [r4, #0x16]", 0x00b742dc)
#undef Q9_REPLAY_NATIVE

extern "C" __attribute__((used, noinline))
void GatheringLifetimePolicy(ReplayFrame* f, unsigned route) {
    void (*const native[])() = {Q9PoolResetNative, Q9PoolRemoveNative,
        Q9PoolRootNoopNative, Q9PoolRootReplaceNative, Q9PoolRootOtherNative, Q9PromptNative};
    f->next = reinterpret_cast<u32>(native[route]);
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    if (!lock.held)
        return;
    const auto& r = f->r;
    if (route < 2) {
        u32 manager = 0;
        const u32 node = r[route];
        if (Process::Read32(poolRoot, manager) && Guest(manager) && (!route || r[0] == manager)) {
            if (repeatAward.target.manager == manager && repeatAward.target.node == node)
                repeatAward.retired = true;
            if (session.scope.repeatTarget.manager == manager && session.scope.repeatTarget.node == node)
                session.scope.repeatRetired = true;
            if (session.target.manager == manager && session.target.node == node)
                session.CancelCycle();
            if (session.scope.selected.manager == manager && session.scope.selected.node == node) {
                session.scope.selected = {};
                session.scope.family = 0;
                session.scope.receipt = false;
            }
        }
        return;
    }
    if (route < 5) {
        // The three native manager stores fence old task-owned state even if
        // the next quest reuses the same player, body and state addresses.
        repeatAward.retired = true;
        session.scope.repeatRetired = true;
        if (session.scope.entrySp) {
            session.ClearInput();
            session.CancelCycle();
            session.scope.selected = {};
            session.scope.family = 0;
            session.scope.receipt = false;
            session.scope.handoffPending = true;
            session.tool.Retire();
        } else {
            session.Handoff({});
        }
        return;
    }

    constexpr u32 prompt = 0x01062f04;
    if (session.fault || r[4] != prompt || (r[1] & 0xff) != 1)
        return;
    u32 player = 0;
    Owner owner{};
    u8 other = 0, stateKind = 0, kind = 0, icon = 0, flags = 0, count = 0;
    if (Process::Read32(0x01062ed4, player) && Snapshot(player, owner)
        && owner == session.owner
        && Process::Read8(owner.state + 0x988, other) && other == 0
        && Process::Read8(owner.state + 0x980, stateKind)
        && Process::Read8(prompt + 0x14, kind) && kind == stateKind && (kind == 2 || kind == 3)
        && Process::Read8(prompt + 0x15, icon) && icon == (kind == 2 ? 21 : 19)
        && Process::Read8(prompt + 0x17, flags) && flags == 1
        && Process::Read8(prompt + 0x19, count) && count == 0
        && Process::Write8(prompt + 0x16, 0))
        f->next = 0x00b742dc;
}

FRAME_REPLAY(GatheringPoolReset, 0, GatheringLifetimePolicy)
FRAME_REPLAY(GatheringPoolRemove, 1, GatheringLifetimePolicy)
FRAME_REPLAY(GatheringManagerReset, 2, GatheringLifetimePolicy)
FRAME_REPLAY(GatheringManagerReplace, 3, GatheringLifetimePolicy)
FRAME_REPLAY(GatheringManagerDetach, 4, GatheringLifetimePolicy)
FRAME_REPLAY(GatheringPrompt, 5, GatheringLifetimePolicy)

namespace {
struct GatheringRules {
    u32 address;
    u8 feIndex;
    bool requiresR;
};
constexpr GatheringRules ruleTables[] = {
    {0x00f0f1c8, 20, false}, {0x00f0f4e0, 19, false}, {0x00f0f9f2, 17, false},
    {0x00f10e3a, 18, true}, {0x00f11152, 12, true},
};

const GatheringRules* ActiveTable() {
    u32 table = 0;
    if (Process::Read32(session.owner.state + 0x100, table))
        for (const auto& row : ruleTables)
            if (table == row.address)
                return &row;
    return nullptr;
}

bool IsFdRule(u32 rule) {
    for (const auto& row : ruleTables)
        if (rule == row.address + 22u * (row.feIndex + 1u))
            return true;
    return false;
}

bool ExactRule(u32 rule, bool fd, bool requiresR) {
    const u16 command = requiresR ? (fd ? 0x39 : 0x3a) : (fd ? 2 : 5);
    const u16 record[] = {0x80, u16(fd ? 0xfd : 0xfe), 0, 0x8016,
                          command, 0, 0, 0x51, 0, 0, 0};
    for (unsigned i = 0; i < sizeof(record) / sizeof(record[0]); ++i) {
        u16 half = 0;
        if (!Process::Read16(rule + 2 * i, half) || half != record[i])
            return false;
    }
    return true;
}

bool MatchScope(u32 player, u32 sp) {
    Owner owner{};
    return !session.fault && !session.scope.handoffPending
        && session.scope.entrySp && sp == session.scope.entrySp
        && session.owner.player == player && Snapshot(player, owner) && owner == session.owner;
}

u32 ToolItem(u32 family) { return family == 2 ? 0xa1 : 0xa4; }

u32 CacheAddress(u32 index) { return session.owner.state + 0x10a + index; }

bool RepeatContext(u32 generation, bool fd, bool requiresR) {
    u32 action = 0, commands = 0;
    u8 region = 0;
    const u16 required = requiresR ? 0xa0 : 0x20;
    return session.phase == Session::Complete && generation
        && session.generation == generation && session.committed == generation
        && (session.buttons & required) == required && (Buttons(session.owner) & required) == required
        && Process::Read32(session.owner.player + 0x11a8, action)
        && IsRepeatIdle(session.family, action, requiresR)
        // AFFE48 excludes the R+A tool command when command 1 is active.
        && (!fd || !requiresR || (Process::Read32(session.owner.body + 0x3d4, commands) && !(commands & 2)))
        && Process::Read8(session.owner.body + 9, region) && region == session.target.region;
}

void RetireRepeat(u32 entrySp) {
    auto& scope = session.scope;
    const u32 rule = scope.repeatRule;
    if (!rule)
        return;
    scope.repeatRule = 0;
    scope.queryAccepted = false;
    Owner owner{};
    u8 current = 0;
    if (entrySp != scope.entrySp || !Snapshot(session.owner.player, owner) || !(owner == session.owner))
        return;
    const u32 cache = CacheAddress(scope.repeatIndex);
    if (!Process::Read8(cache, current) || current > 1
        || (current && !Process::Write8(cache, 0)))
        session.Fail();
}

void FinishToolGrant() {
    const auto& scope = session.scope;
    u8 phase = 0, region = 0;
    u16 action = 0, item = 0;
    if (!scope.receipt || !scope.family || !session.scopeSerial
        || session.tool.status == Session::ToolGrant::Pending
        || session.tool.status == Session::ToolGrant::Active
        || !Process::Read8(session.owner.body + 5, phase) || phase
        || !Process::Read16(session.owner.body + 0x372, action) || action != 0x4f + scope.family
        || !Process::Read16(session.owner.state + 0x586, item) || item != ToolItem(scope.family)
        || !Process::Read8(session.owner.body + 9, region) || region != scope.region)
        return;
    session.tool.status = Session::ToolGrant::Pending;
    session.tool.generation = session.scopeSerial;
    session.tool.family = scope.family;
    session.tool.region = region;
}

void RememberSelection(const Target& repeated, bool keepSelection) {
    Owner current{};
    if (!keepSelection && (!repeated.node || !Snapshot(session.owner.player, current) || !(current == session.owner)))
        return;
    session.CancelCycle();
    const auto& selected = session.scope.selected;
    u32 action = 0;
    if (!Process::Read32(session.owner.player + 0x11a8, action))
        return;
    const u32 family = GatheringFamily(action);
    if (repeated.node && MatchesFamily(family, repeated.type))
        repeatAward = {session.owner, repeated, family, session.scope.repeatRetired};
    if (keepSelection && selected.node && MatchesFamily(family, selected.type)
        && SameSelection(session.owner, selected)) {
        session.target = selected;
        session.family = family;
        session.phase = Session::Selected;
    }
}
}  // namespace

#define Q9_NATIVE(name, instruction, continuation) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile(instruction "\nldr pc, =" #continuation "\n"); \
    }
Q9_NATIVE(Q9RuleEntryNative, "push {r0,r4-r11,lr}", 0x00af653c)
Q9_NATIVE(Q9RuleNextNative, "ldrb r0, [r4,#0x16]!", 0x00af9540)
Q9_NATIVE(Q9RuleFalseNative, "add sp, sp, #0x98", 0x00af9554)
Q9_NATIVE(Q9RuleTrueNative, "add sp, sp, #0x98", 0x00af9574)
Q9_NATIVE(Q9QueryReturnNative, "add sp, sp, #0x20", 0x005a0c00)
Q9_NATIVE(Q9ToolCompareNative, ".word 0xe15a000b", 0x00af8c74)
Q9_NATIVE(Q9ToolLoadInventoryNative, ".word 0xe19210ba", 0x00b110ec)
Q9_NATIVE(Q9ToolLoadOtherNative, ".word 0xe19010ba", 0x00b1110c)
Q9_NATIVE(Q9ToolLoadFinalNative, ".word 0xe19210b1", 0x00af8d04)
#undef Q9_NATIVE

extern "C" __attribute__((used, noinline))
void GatheringNativeRulePolicy(ReplayFrame* f, unsigned edge) {
    void (*const native[])() = {Q9RuleEntryNative, Q9RuleNextNative, Q9RuleFalseNative,
                               Q9RuleTrueNative, Q9QueryReturnNative};
    f->next = reinterpret_cast<u32>(native[edge]);
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    if (!lock.held)
        return;
    const u32 sp = reinterpret_cast<u32>(f) + sizeof(*f);
    if (edge == 0) {
        Owner current{};
        if (!Snapshot(f->r[0], current) || !(current == session.owner) || session.fault)
            return;
        if (session.scope.entrySp || !++session.scopeSerial) {
            session.scope = {};
            session.Fail();
        } else {
            session.scope.entrySp = sp;
        }
        return;
    }
    if (edge < 4) {
        if (sp + 0xe0 != session.scope.entrySp)
            return;
        const Target repeated = session.scope.queryAccepted ? session.scope.repeatTarget : Target{};
        RetireRepeat(sp + 0xe0);
        if (edge == 3) {
            const bool keepSelection = MatchScope(session.owner.player, sp + 0xe0);
            if (keepSelection)
                FinishToolGrant();
            RememberSelection(repeated, keepSelection);
        }
        if (edge == 1) {
            session.scope.selected = {};
            session.scope.family = 0;
            session.scope.receipt = false;
        } else {
            const bool handoff = session.scope.handoffPending;
            session.scope = {};
            if (handoff)
                session.Handoff({});
        }
        return;
    }
    const u32 wrapperSp = sp + 0x44;
    u32 ret = 0, caller = 0, rule = 0, player = 0;
    if (wrapperSp + 0xf4 != session.scope.entrySp
        || !Process::Read32(sp + 0x40, ret) || ret != 0x0059f388
        || !Process::Read32(wrapperSp + 0x10, caller) || (caller != 0x00af8b5c && caller != 0x00af8300)
        || !Process::Read32(wrapperSp, rule))
        return;
    if (!Process::Read32(wrapperSp + 0xcc, player) || !MatchScope(player, wrapperSp + 0xf4))
        return;
    const bool fd = caller == 0x00af8b5c;
    const auto* table = ActiveTable();
    if (!table || rule != table->address + 22u * (table->feIndex + unsigned(fd)))
        return;
    Target selected{};
    const bool valid = ExactRule(rule, fd, table->requiresR) && ReadNode(session.owner, f->r[0], selected);
    auto& scope = session.scope;
    if (scope.repeatRule == rule) {
        if (session.family == StashFamily && !StashHasItems()) {
            session.CancelCycle();
            f->r[0] = 0;
            return;
        }
        if (scope.queryAccepted || !valid || !(selected == session.target)
            || !RepeatContext(scope.repeatGeneration, fd, table->requiresR)) {
            f->r[0] = 0;
            return;
        }
        scope.queryAccepted = true;
    }
    scope.selected = valid ? selected : Target{};
    if (fd) {
        scope.family = 0;
        scope.receipt = false;
        if (valid) {
            if (MatchesFamily(2, selected.type))
                scope.family = 2;
            else if (MatchesFamily(3, selected.type))
                scope.family = 3;
            scope.region = selected.region;
        }
    }
}

FRAME_REPLAY(GatheringRuleEntry, 0, GatheringNativeRulePolicy)
FRAME_REPLAY(GatheringRuleNext, 1, GatheringNativeRulePolicy)
FRAME_REPLAY(GatheringRuleFalse, 2, GatheringNativeRulePolicy)
FRAME_REPLAY(GatheringRuleTrue, 3, GatheringNativeRulePolicy)
FRAME_REPLAY(GatheringToolQuery, 4, GatheringNativeRulePolicy)

extern "C" void GatheringRepeatNativeReturn();

extern "C" __attribute__((used, noinline))
void GatheringRepeatPolicy(ReplayFrame* f, unsigned) {
    f->next = 0x00af67a4;
    if (f->lr == reinterpret_cast<u32>(&GatheringRepeatNativeReturn))
        f->lr = f->next;
    if (f->r[0] || !gatheringReady.load(std::memory_order_acquire))
        return;
    Lock lock;
    const u32 sp = reinterpret_cast<u32>(f) + sizeof(*f);
    if (!lock.held || session.scope.repeatRule || session.phase != Session::Complete)
        return;
    const u32 family = session.family;
    u32 player = 0;
    if (!Process::Read32(sp + 0xb8, player) || !MatchScope(player, sp + 0xe0)
        || f->r[5] != player + 0xa000)
        return;
    const auto* table = ActiveTable();
    if (!table)
        return;
    const bool fd = family == 2 || family == 3;
    const u32 index = table->feIndex + unsigned(fd);
    const u32 expectedRule = table->address + 22u * index;
    const u32 generation = session.committed;
    u8 current = 0;
    if (f->r[4] != expectedRule || f->r[6] != index || !RepeatContext(generation, fd, table->requiresR)
        || !ExactRule(expectedRule, fd, table->requiresR) || !Process::Read8(CacheAddress(index), current) || current)
        return;
    if (!TargetAvailable(session.owner, session.target) || (family == StashFamily && !StashHasItems())) {
        session.CancelCycle();
        return;
    }
    // The selection is spent at native rule success, after stock checks.
    session.scope.repeatRule = expectedRule;
    session.scope.repeatIndex = index;
    session.scope.repeatTarget = session.target;
    session.scope.repeatGeneration = generation;
    session.scope.queryAccepted = false;
    session.scope.repeatRetired = false;
    f->r[0] = 1;
}
FRAME_REPLAY(GatheringRepeatSaved, 0, GatheringRepeatPolicy)

extern "C" __attribute__((naked, used)) void GatheringRepeat() {
    asm volatile("ldr lr, =GatheringRepeatNativeReturn\n"
                 "ldr pc, =0x00b0d78c\n"
                 ".global GatheringRepeatNativeReturn\n"
                 "GatheringRepeatNativeReturn:\n"
                 "b GatheringRepeatSaved\n");
}

extern "C" __attribute__((used, noinline))
void GatheringToolOperandPolicy(ReplayFrame* f, unsigned edge) {
    constexpr u32 fallthrough[] = {0x00af8c74, 0x00b110d8, 0x00b110ec, 0x00b1110c, 0x00af8d04};
    void (*const native[])() = {Q9ToolCompareNative, nullptr, Q9ToolLoadInventoryNative,
                               Q9ToolLoadOtherNative, Q9ToolLoadFinalNative};
    f->next = edge == 1 ? ((f->cpsr & 0x40000000) ? fallthrough[edge] : 0x00b11cc0)
                        : reinterpret_cast<u32>(native[edge]);
    if (!gatheringReady.load(std::memory_order_acquire))
        return;
    const u32 sp = reinterpret_cast<u32>(f) + sizeof(*f);
    const bool outer = edge == 0 || edge == 4;
    u32 player = f->r[7], rule = 0, absentSlot = 0, caller = 0;
    if (outer) {
        if (!IsFdRule(f->r[4]) || f->r[10] != 0xffff || !Process::Read32(sp + 0xb8, player))
            return;
    } else if (!Process::Read32(sp + 100, caller) || caller != 0x00af8cdc
        || !Process::Read32(sp + 68, rule) || !IsFdRule(rule)
        || !Process::Read32(sp + 108, absentSlot) || absentSlot != 0xffff) {
        return;
    }
    // The exact FD no-slot route cannot execute a native inventory load.
    f->next = outer ? 0x00af8e30 : 0x00b111f0;
    Lock lock;
    const u32 entrySp = sp + (outer ? 0xe0 : 0x148);
    u8 region = 0;
    if (!lock.held || !MatchScope(player, entrySp) || !session.scope.family
        || !Process::Read8(session.owner.body + 9, region) || region != session.scope.region)
        return;
    f->next = edge == 0 ? 0x00af8cb0 : fallthrough[edge];
    if (edge >= 2)
        f->r[1] = ToolItem(session.scope.family);
    if (edge == 4)
        session.scope.receipt = true;
}

FRAME_REPLAY(GatheringToolCompare, 0, GatheringToolOperandPolicy)
FRAME_REPLAY(GatheringToolBranch, 1, GatheringToolOperandPolicy)
FRAME_REPLAY(GatheringToolLoadInventory, 2, GatheringToolOperandPolicy)
FRAME_REPLAY(GatheringToolLoadOther, 3, GatheringToolOperandPolicy)
FRAME_REPLAY(GatheringToolLoadFinal, 4, GatheringToolOperandPolicy)

extern "C" void GatheringRateReplay();
extern "C" void GatheringDelayReplay();
extern "C" void GatheringCannonDelay();
extern "C" void GatheringFirstPhaseTick();
extern "C" void GatheringRewardTick();
extern "C" void GatheringRewardGate();
extern "C" void GatheringRewardEnd();

namespace {
bool AttachGathering() {
    struct Route { u32 site; void (*handler)(); };
    constexpr Route routes[] = {
        {0xb05b88, GatheringInputBegin}, {0xb05bb8, GatheringInputSkip},
        {0xb05c2c, GatheringInputEarly}, {0xb05c58, GatheringInputClear},
        {0xb05d3c, GatheringInputAfterClear}, {0xb05fe8, GatheringInputSample},
        {0xb061e0, GatheringInputNormal}, {0xb3f3d8, GatheringCycleStart},
        {0xb3fe2c, GatheringCycleEnd}, {0xb3fe04, GatheringCycleInterrupted},
        {0xaf6538, GatheringRuleEntry}, {0xaf953c, GatheringRuleNext},
        {0xaf9550, GatheringRuleFalse}, {0xaf9570, GatheringRuleTrue},
        {0x59739c, GatheringPoolReset}, {0x5a01e0, GatheringPoolRemove},
        {0xaf67a0, GatheringRepeat}, {0x5a0bfc, GatheringToolQuery},
        {0x5a12d8, GatheringManagerReset}, {0x5a1324, GatheringManagerReplace},
        {0xcdc164, GatheringManagerDetach}, {0xaf8c70, GatheringToolCompare},
        {0xb110d4, GatheringToolBranch}, {0xb110e8, GatheringToolLoadInventory},
        {0xb11108, GatheringToolLoadOther}, {0xaf8d00, GatheringToolLoadFinal},
        {0xb3f610, GatheringMineStart}, {0xb3f650, GatheringCatchStart},
        {0xaf97ec, GatheringToolConsume}, {0xb742d8, GatheringPrompt},
        {0xafd8bc, GatheringRateReplay}, {0xb3f700, GatheringDelayReplay},
        {0xb3f784, GatheringCannonDelay}, {0xb3f798, GatheringFirstPhaseTick},
        {0xb3f464, GatheringRewardTick}, {0xb3f490, GatheringRewardGate},
        {0xb3fdf0, GatheringRewardEnd}, {0x59f9d8, GatheringAwardNode}, {0xaf9904, GatheringAwardResult},
        {0x6871fc, GatheringStashReturnedItem}, {0x687230, GatheringStashFallbackItem},
    };
    constexpr unsigned count = sizeof(routes) / sizeof(routes[0]);
    static Hook hooks[count];
    u32 words[count]{};
    for (unsigned i = 0; i < count; ++i) {
        for (const auto& row : SharedAdapter::inventory)
            if (row.site == routes[i].site && row.group != SharedAdapter::Group::Resident)
                words[i] = row.native;
        if (!words[i] || (!hooks[i].IsEnabled() && !SharedAdapter::NativeWord(routes[i].site, words[i])))
            return false;
    }
    if (!SharedAdapter::NativeWord(0x005a0c00, 0xe8bd8ff0)
        || !SharedAdapter::NativeWord(0x006871f8, 0xeb13c1a9)
        || !SharedAdapter::NativeWord(0x0068722c, 0xeb13c19c)
        || !SharedAdapter::NativeWord(0x00b3fde8, 0xe3500000)
        || !SharedAdapter::AttachActionSetter())
        return false;
    RegisterSharedActionObserver();
    for (unsigned i = 0; i < count; ++i)
        if (!SharedAdapter::AttachReplay(hooks[i], routes[i].site, words[i],
                                         reinterpret_cast<u32>(routes[i].handler)))
            return false;
    return true;
}

void ToggleGathering(MenuEntry* entry) {
    Lock lock;
    const bool enable = !gatheringReady.load(std::memory_order_acquire);
    u32 player = 0, action = 0;
    if (!lock.held || session.scope.entrySp || session.entrySp
        || !Process::Read32(0x0106c3f4, player)
        || (player && (!IsLocal(player) || !Process::Read32(player + 0x11a8, action)
            || GatheringFamily(action) != NoFamily || IsCannonPickup(action)))) {
        entry->Name() = enable ? "Gathering QoL: OFF (retry while idle)" : "Gathering QoL: ON (retry while idle)";
        return;
    }
    if (enable && !AttachGathering()) {
        entry->Name() = "Gathering QoL: OFF (hook refused)";
        return;
    }
    session = {};
    repeatAward = {};
    gatheringReady.store(enable, std::memory_order_release);
    entry->Name() = enable ? "Gathering QoL [ON]" : "Gathering QoL [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}  // namespace

void AppendEntry(MenuFolder& folder, bool nativePreimages) {
    auto* entry = new MenuEntry("Gathering QoL [OFF]", nullptr, ToggleGathering,
        "Hold A to gather, mine, catch insects, carve, or search Melynx stashes with items. "
        "Mining and catching work without tools. Gathering, cannonball pickups, and stash searches run at x2 speed. "
        "Carry pickups do not repeat. "
        "Change this setting while idle.");
    FeatureSettings::Track(FeatureSettings::Id::Gathering, entry, nativePreimages);
    folder.Append(entry);
}
}  // namespace GatheringQoL
