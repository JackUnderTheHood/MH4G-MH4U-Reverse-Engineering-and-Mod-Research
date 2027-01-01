#include "replay_frame.hpp"

namespace QoL {
using namespace CTRPluginFramework;
namespace {
using Frame = SharedAdapter::ReplayFrame;
static_assert(sizeof(Frame) == 68, "original SP follows the replay frame");

constexpr u32 displayReturn = 0x0057fbd4;
constexpr u32 rateReturn = 0x0062af94;
constexpr u32 recipeBase = 0x00f0bee2;
Hook displayHook, rateHook;
std::atomic<bool> successEnabled{false};

u32 RateForConsumer(u32 rate, u32 recipe, bool sourceAccepted) {
    const bool validRecipe = recipe >= recipeBase && recipe - recipeBase < 255 * 8
        && !((recipe - recipeBase) & 7);
    return successEnabled.load(std::memory_order_acquire) && sourceAccepted && rate <= 100
        && validRecipe ? 100 : rate;
}
}

extern "C" __attribute__((used, noinline))
void Q10DisplayReturnPolicy(Frame* frame, unsigned) {
    auto* stack = reinterpret_cast<volatile u32*>(frame + 1);
    stack[1] = RateForConsumer(frame->r[0], stack[0], frame->r[8] <= 3);
    frame->next = displayReturn + 4;
}

extern "C" __attribute__((used, noinline))
void Q10RateReturnPolicy(Frame* frame, unsigned) {
    const auto* stack = reinterpret_cast<volatile const u32*>(frame + 1);
    const u32 caller = stack[0x34 / 4];
    const u32 mode = frame->r[7];
    const bool knownSource = (mode == 0 && caller == 0x005d7648) || (mode == 1 && caller == 0x005d7674);
    frame->r[7] = RateForConsumer(frame->r[0], frame->r[5], knownSource);
    frame->next = rateReturn + 4;
}

FRAME_REPLAY(Q10DisplayReturn, 0, Q10DisplayReturnPolicy)
FRAME_REPLAY(Q10RateReturn, 0, Q10RateReturnPolicy)

namespace {
bool AttachRateHooks() {
    const u32 sites[][2] = {
        {0x0057fac8, 0xe92d4fff}, {0x0057facc, 0xe24dd01c}, {0x0057fae0, 0xe5d4800e},
        {0x0057fafc, 0xe58d0000}, {0x0057fbd0, 0xeb02aded},
        {0x005d7644, 0xeb014e3c}, {0x005d7670, 0xeb014e31},
        {0x0062af3c, 0xe92d4fff}, {0x0062af40, 0xe24dd004}, {0x0062af48, 0xe1a0a001},
        {0x0062af54, 0xe59d100c}, {0x0062af74, 0xe1a0000a},
        {0x0062af68, 0xe1b05000}, {0x0062af78, 0xe8920082}, {0x0062af88, 0x0a000002},
        {0x0062af8c, 0xe1a01007}, {0x0062af90, 0xeb000154}, {0x0062afbc, 0x03a07064},
        {0x0062b030, 0xe3a07064}, {0x0062b040, 0xebf20bb6}, {0x0062b058, 0xe0800101},
        {0x0062b05c, 0xe1500007}, {0x0062b060, 0xa3a00000},
        {0x0062b064, 0xa3e07000}, {0x0062b068, 0xaa00000e},
        {0x0062b118, 0xe59d0010}, {0x0062b17c, 0xeb14ac08}, {0x0062b18c, 0xeb14ac04},
        {0x0062b1b8, 0xeb175765}, {0x0062b1d0, 0xeb17575f}, {0x0062b220, 0xeb1755eb},
        {0x0062b23c, 0xeb1766eb}, {0x0062b274, 0xeb1755d6}, {0x0062b290, 0xeb1766d6},
        {0x0062b388, recipeBase}, {0x0062b4e8, 0xe92d5ff0},
        {0x0062b38c, 0xe92d4010}, {0x0062b3ac, 0xea00004d},
        {0x0062b664, 0xe8bd9ff0}, {0x0062b7f0, 0xe8bd9ff0},
    };
    for (const auto& site : sites)
        if (!SharedAdapter::NativeWord(site[0], site[1]))
            return false;
    return SharedAdapter::AttachReplay(displayHook, displayReturn, 0xe58d0004,
                                       reinterpret_cast<u32>(&Q10DisplayReturn))
        && SharedAdapter::AttachReplay(rateHook, rateReturn, 0xe1a07000,
                                       reinterpret_cast<u32>(&Q10RateReturn));
}

void ToggleCombinationSuccess(MenuEntry* entry) {
    const bool enable = !successEnabled.load(std::memory_order_acquire);
    if (enable && !AttachRateHooks()) {
        entry->Name() = "Combination success 100% [refused]";
        return;
    }
    successEnabled.store(enable, std::memory_order_release);
    entry->Name() = enable ? "Combination success 100% [ON]" : "Combination success 100% [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}

void AppendCombinationSuccess(MenuFolder& menu, bool nativePreimages) {
    auto* toggle = new MenuEntry("Combination success 100% [OFF]", nullptr, ToggleCombinationSuccess,
        "Sets valid combinations to 100% success. Ingredient use and output quantity follow the game.");
    FeatureSettings::Track(FeatureSettings::Id::Combination, toggle, nativePreimages);
    menu.Append(toggle);
}
}
