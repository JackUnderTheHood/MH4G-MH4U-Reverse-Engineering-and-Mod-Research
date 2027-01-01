#include "feature_settings.hpp"
#include "qol.hpp"
#include "climate.hpp"
#include "map_info.hpp"
#include <atomic>
#include "shared_adapter.hpp"
#include "whetstone.hpp"

namespace GatheringQoL { void AppendEntry(CTRPluginFramework::MenuFolder&, bool); }

#include "q10_combination_success.inc"

#include "q11_wystone_drive.inc"
#include "q14_advanced_quests.inc"
#include "q16_quest_intro_skip.inc"
#include "q15_moving_items.inc"
namespace QoL { namespace Q12 { bool AttachSharpenCue(); } }
#include "q17_sharpness_hud.inc"
#include "q18_directional_control.inc"
#include "q19_small_monster_retreat.inc"
#include "q20_q21.inc"

namespace QoL {

using namespace CTRPluginFramework;

static Hook whetstoneHook;
static std::atomic<bool> whetstoneEnabled{false};

extern "C" __attribute__((used, noinline))
u32 WhetstoneDelta(u32 player, u32 delta, u32 mode) {
    if (!whetstoneEnabled.load(std::memory_order_acquire) || mode != 0)
        return delta;

    u32 root = 0, state = 0, action = 0;
    u16 item = 0, current = 0, limit = 0;
    if (player < 0x08000000 || player >= 0x3fff0000 || (player & 3)
        || !Process::Read32(0x0106c3f4, root) || root != player
        || !Process::Read32(player + 0x11a8, action) || action != 0x005a0000
        || !Process::Read32(player + 0xa29c, state)
        || state < 0x08000000 || state >= 0x3ffff000 || (state & 3)
        || !Process::Read16(state + 0x586, item)
        || !Process::Read16(state + 0x294, current)
        || !Process::Read16(state + 0x296, limit))
        return delta;
    return Whetstone::Delta(item, current, limit, delta, mode);
}

extern "C" __attribute__((naked, used))
void WhetstoneBefore() {
    // WRAP_SUB expects live native arguments on return. Only r1 may change.
    asm volatile(
        "push {r0, r2-r4, r12, lr}\n"
        "mrs r4, cpsr\n"
        "bl WhetstoneDelta\n"
        "mov r1, r0\n"
        "msr cpsr_f, r4\n"
        "pop {r0, r2-r4, r12, pc}\n");
}

static bool AttachFullSharpness() {
    return whetstoneHook.IsEnabled() ||
           (SharedAdapter::NativeWord(0x00b53f7c, 0xe92d41f0) &&
            SharedAdapter::AttachSubroutine(whetstoneHook, 0x00b4109c, 0xeb004bb6,
                                            reinterpret_cast<u32>(&WhetstoneBefore)));
}

}  // namespace QoL

#include "q12_whetstone.inc"

namespace QoL {

void AppendMenu(PluginMenu& menu, bool nativePreimages) {
    auto* qol = new MenuFolder("QoL");
    Q12::Append(*qol, nativePreimages);
    AppendMapEntries(*qol, nativePreimages);
    AppendClimateEntries(*qol, nativePreimages);
    GatheringQoL::AppendEntry(*qol, nativePreimages);
    AppendCombinationSuccess(*qol, nativePreimages);
    AppendDriveDuration(*qol, nativePreimages);
    AppendAdvancedQuests(*qol, nativePreimages);
    AppendQuestIntroSkip(*qol, nativePreimages);
    MovingItems::Append(*qol, nativePreimages);
    SharpnessHud::Append(*qol, nativePreimages);
    AppendDirectionalControl(*qol, nativePreimages);
    Q19Retreat::AppendSmallMonsterRetreat(*qol, nativePreimages);
    Actions::Append(*qol, nativePreimages);
    menu.Append(qol);
}

}  // namespace QoL
