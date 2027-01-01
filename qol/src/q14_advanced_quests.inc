#include <algorithm>
#include <iterator>

#include "replay_frame.hpp"

namespace QoL {
using namespace CTRPluginFramework;
namespace {
constexpr u32 rotationCheck = 0x00a02578;
constexpr u16 hubAdvancedQuests[] = {
#include "q14_advanced_ids.inc"
};

Hook advancedQuestHook;
std::atomic<bool> advancedQuestsEnabled{false};
}

extern "C" __attribute__((used, noinline))
void Q14RotationPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    u32 rotation = frame->r[7];
    if (rotation && advancedQuestsEnabled.load(std::memory_order_acquire)
        && std::binary_search(std::begin(hubAdvancedQuests), std::end(hubAdvancedQuests), frame->r[5]))
        rotation = 0;

    // Replay CMP r7, #0 with the chosen rotation gate and preserve all registers.
    const u32 negativeOrZero = rotation ? rotation & 0x80000000 : 0x40000000;
    frame->cpsr = (frame->cpsr & 0x0fffffff) | 0x20000000 | negativeOrZero;
    frame->next = rotationCheck + 4;
}

FRAME_REPLAY(Q14RotationCheck, 0, Q14RotationPolicy)

namespace {
void ToggleAdvancedQuests(MenuEntry* entry) {
    const bool enable = !advancedQuestsEnabled.load(std::memory_order_acquire);
    if (enable && (!SharedAdapter::NativeWord(rotationCheck + 4, 0x0a000033)
        || !SharedAdapter::NativeWord(0x00a026a0, 0x00eb93bc)
        || !SharedAdapter::AttachReplay(advancedQuestHook, rotationCheck, 0xe3570000,
                                        reinterpret_cast<u32>(&Q14RotationCheck)))) {
        entry->Name() = "Advanced quests always listed [OFF] (hook refused)";
        return;
    }
    advancedQuestsEnabled.store(enable, std::memory_order_release);
    entry->Name() = enable ? "Advanced quests always listed [ON]" : "Advanced quests always listed [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}

void AppendAdvancedQuests(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("Advanced quests always listed [OFF]", nullptr, ToggleAdvancedQuests,
        "Already unlocked Advanced quests stay available in the Gathering Hall and Elder Hall. Reopen the quest list after changing this setting.");
    FeatureSettings::Track(FeatureSettings::Id::AdvancedQuests, entry, nativePreimages);
    menu.Append(entry);
}
}
