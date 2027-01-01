#include "shared_action_setter.hpp"
#include "shared_adapter.hpp"
#include "valor_ed.hpp"
#include "shared_player_clock.inc"
#include <atomic>

namespace SharedAdapter {
namespace {
CTRPluginFramework::Hook actionSetter;
std::atomic<BeforeActionReplace> gatheringObserver{nullptr};
std::atomic<ItemActionObserver> itemObserver{nullptr};
}

extern "C" __attribute__((naked, used)) void ActionSetterNative() {
    asm volatile("push {r4-r12, lr}\nldr pc, =0x00b0548c\n");
}

extern "C" __attribute__((used, noinline))
void ActionSetterPolicy(ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<uint32_t>(&ActionSetterNative);
    // The predecessor invalidates an old gather grant before the GP/native setter.
    if (auto observer = gatheringObserver.load(std::memory_order_acquire))
        observer(*frame);
    if (auto observer = itemObserver.load(std::memory_order_acquire))
        observer(*frame);
    if (ValorED::OnActionReplace(*frame)) return;
    ChargeBladeGp::OnActionSetter(*frame);
}

FRAME_REPLAY(GpResultReplay, 0, ActionSetterPolicy)

bool AttachActionSetter() {
    return AttachReplay(actionSetter, 0x00b05488, 0xe92d5ff0,
                        reinterpret_cast<uint32_t>(&GpResultReplay));
}

void SetItemActionObserver(ItemActionObserver observer) {
    itemObserver.store(observer, std::memory_order_release);
}

void SetGatheringActionObserver(BeforeActionReplace observer) {
    gatheringObserver.store(observer, std::memory_order_release);
}
}  // namespace SharedAdapter
