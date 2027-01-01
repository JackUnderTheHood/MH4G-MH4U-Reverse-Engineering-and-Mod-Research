#include "feature_settings.hpp"
#include "climate.hpp"
#include "shared_adapter.hpp"
#include "replay_frame.hpp"
#include <atomic>

namespace QoL {
using namespace CTRPluginFramework;
namespace {
enum Edge { ColdRate, ColdIdle1, ColdIdle2, ColdUi,
            HeatDamage, HeatRecovery, HeatIdle1, HeatIdle2, HeatUi, EdgeCount };
using Frame = SharedAdapter::ReplayFrame;
constexpr u32 negative = 0x80000000, zero = 0x40000000;
constexpr u32 carry = 0x20000000, overflow = 0x10000000;
constexpr u32 coldBit = 0x400, heatBit = 0x200;
constexpr u32 sites[EdgeCount] = {0xb10be8, 0xb29544, 0xb386f8, 0xb83578,
    0xb19550, 0xb545b4, 0xb294b8, 0xb38684, 0xb83668};
constexpr u32 words[EdgeCount] = {0x8a000009, 0xe3110b01, 0xe3100b01, 0xe3100b01,
    0xca000038, 0x0a000048, 0xe3110c02, 0xe3100c02, 0xe3100c02};
constexpr u32 NativeBranch(Edge edge, u32 flags) {
    return edge == ColdRate && (flags & carry) && !(flags & zero) ? 0xb10c14
        : edge == HeatDamage && !(flags & zero) && bool(flags & negative) == bool(flags & overflow) ? 0xb19638
        : edge == HeatRecovery && (flags & zero) ? 0xb546dc
        : sites[edge] + 4;
}
constexpr u32 TstFlags(u32 flags, u32 test) {
    return (flags & ~(negative | zero | carry)) | (test ? 0u : zero);
}
static_assert(NativeBranch(ColdRate, carry) == 0xb10c14, "HI taken");
static_assert(NativeBranch(ColdRate, carry | zero) == 0xb10bec, "HI fallthrough");
static_assert(NativeBranch(HeatDamage, negative | overflow) == 0xb19638, "GT taken");
static_assert(NativeBranch(HeatDamage, overflow) == 0xb19554, "GT fallthrough");
static_assert(NativeBranch(HeatRecovery, zero) == 0xb546dc, "EQ taken");
static_assert(TstFlags(negative | carry | overflow, 0) == (zero | overflow), "native TST");
std::atomic<unsigned> climateEnabled{0};
Hook hooks[EdgeCount];

bool PlayerState(const Frame& f, Edge edge) {
    const auto& r = f.r;
    const unsigned playerReg = edge == ColdUi ? 8 : edge == HeatUi ? 9
        : edge == HeatDamage || edge == HeatRecovery ? 5 : 4;
    const u32 player = r[playerReg];
    u32 root = 0, state = 0, flags = 0;
    if (player < 0x08000000 || player >= 0x3fff0000 || (player & 3)
        || !Process::Read32(0x0106c3f4, root) || root != player
        || !Process::Read32(player + 0xa29c, state)
        || state < 0x08000000 || state >= 0x3ffff000 || (state & 3))
        return false;
    const auto base = player + 0xa000;
    if (edge == ColdRate)
        return r[5] == base && r[0] == state && (r[6] == 3 || r[6] == 4);
    if (edge == HeatDamage)
        return r[4] == base && r[0] == state && (r[6] == 1 || r[6] == 2);
    if (edge == HeatRecovery)
        return true; // Native hot-region path and selector dominate this edge.
    if (!Process::Read32(state + 0x1f4, flags))
        return false;
    if (edge == ColdIdle1 || edge == HeatIdle1)
        return r[7] == base && r[0] == state && r[1] == flags;
    if (edge == ColdIdle2 || edge == HeatIdle2)
        return r[5] == base && r[0] == flags;
    return r[0] == flags && (edge == ColdUi ? (r[9] == 3 || r[9] == 4)
                                           : (r[10] == 1 || r[10] == 2));
}
}  // namespace

extern "C" __attribute__((used, noinline))
void ClimateReplayPolicy(Frame* frame, unsigned route) {
    const auto edge = static_cast<Edge>(route);
    const bool cold = edge < HeatDamage;
    const bool protect = (climateEnabled.load(std::memory_order_acquire) & (cold ? 1u : 2u))
        && PlayerState(*frame, edge);
    frame->next = sites[edge] + 4;
    switch (edge) {
        case ColdRate:
            frame->next = protect ? 0xb10c14 : NativeBranch(edge, frame->cpsr);
            return;
        case HeatDamage:
            frame->next = protect ? 0xb19638 : NativeBranch(edge, frame->cpsr);
            return;
        case HeatRecovery:
            frame->next = protect ? 0xb545b8 : NativeBranch(edge, frame->cpsr);
            return;
        default:
            const u32 tested = frame->r[edge == ColdIdle1 || edge == HeatIdle1 ? 1 : 0]
                & (cold ? coldBit : heatBit);
            frame->cpsr = TstFlags(frame->cpsr, protect ? 1 : tested);
    }
}

FRAME_REPLAY(ClimateColdRate, 0, ClimateReplayPolicy)
FRAME_REPLAY(ClimateColdIdle1, 1, ClimateReplayPolicy)
FRAME_REPLAY(ClimateColdIdle2, 2, ClimateReplayPolicy)
FRAME_REPLAY(ClimateColdUi, 3, ClimateReplayPolicy)
FRAME_REPLAY(ClimateHeatDamage, 4, ClimateReplayPolicy)
FRAME_REPLAY(ClimateHeatRecovery, 5, ClimateReplayPolicy)
FRAME_REPLAY(ClimateHeatIdle1, 6, ClimateReplayPolicy)
FRAME_REPLAY(ClimateHeatIdle2, 7, ClimateReplayPolicy)
FRAME_REPLAY(ClimateHeatUi, 8, ClimateReplayPolicy)

namespace {
void (*const callbacks[EdgeCount])() = {ClimateColdRate, ClimateColdIdle1, ClimateColdIdle2,
    ClimateColdUi, ClimateHeatDamage, ClimateHeatRecovery, ClimateHeatIdle1,
    ClimateHeatIdle2, ClimateHeatUi};

void Toggle(MenuEntry* entry, bool cold) {
    const unsigned bit = cold ? 1 : 2;
    const unsigned previous = climateEnabled.load(std::memory_order_relaxed);
    const char* name = cold ? "Cold protection" : "Heat protection";
    if (!(previous & bit)) {
        for (unsigned i = cold ? ColdRate : HeatDamage; i < (cold ? HeatDamage : EdgeCount); ++i) {
            if (!SharedAdapter::AttachReplay(hooks[i], sites[i], words[i], reinterpret_cast<u32>(callbacks[i]))) {
                entry->Name() = std::string(name) + ": hook refused";
                return;
            }
        }
    }
    climateEnabled.store(previous ^ bit, std::memory_order_release);
    entry->Name() = std::string(name) + ((previous & bit) ? " [OFF]" : " [ON]");
    FeatureSettings::Changed(entry, !(previous & bit));
}
}  // namespace

void AppendClimateEntries(MenuFolder& menu, bool nativePreimages) {
    auto* cold = new MenuEntry("Cold protection [OFF]", nullptr,
        [](MenuEntry* entry) { Toggle(entry, true); });
    auto* heat = new MenuEntry("Heat protection [OFF]", nullptr,
        [](MenuEntry* entry) { Toggle(entry, false); });
    FeatureSettings::Track(FeatureSettings::Id::Cold, cold, nativePreimages);
    FeatureSettings::Track(FeatureSettings::Id::Heat, heat, nativePreimages);
    menu.Append(cold);
    menu.Append(heat);
}
}  // namespace QoL
