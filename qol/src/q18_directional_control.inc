#include "replay_frame.hpp"

namespace QoL {
using namespace CTRPluginFramework;
namespace {
constexpr u32 cancelDirectionCall = 0x00b0de40;
constexpr u32 orientedStickSector = 0x00b13fb4;
constexpr u32 screenStickSector = 0x00b24124;
constexpr u32 cancelRows[] = {
    0x0102a788, 0x0102a7ca, 0x0102a80c, 0x0102a84e, 0x0102a8bc, 0x0102a92a,
};

Hook directionalControlHook;
std::atomic<bool> directionalControlEnabled{false};

bool IsDischargeCancel(u32 address) {
    for (u32 row : cancelRows) {
        if (address == row) {
            const auto* command = reinterpret_cast<volatile const u16*>(row);
            return command[0] == 4 && command[1] == 0x46 && command[3] == 0x25 && command[4] == 0x1c;
        }
    }
    return false;
}
}

extern "C" __attribute__((used, noinline))
void Q18CancelDirectionPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = cancelDirectionCall + 4;
    frame->next = orientedStickSector;
    const u32 player = frame->r[0];
    if (!directionalControlEnabled.load(std::memory_order_acquire) || !player
        || player != *reinterpret_cast<volatile const u32*>(0x0106c3f4)
        || *reinterpret_cast<volatile const u32*>(player) != 0x00e4f8f8
        || frame->r[1] != 0 || frame->r[2] != 0xa38e || frame->r[3] != 0xdc72
        || !IsDischargeCancel(frame->r[4])) return;

    // The native branch has already checked X. Match the same stick sector without rotating it.
    frame->next = screenStickSector;
}

FRAME_REPLAY(Q18CancelDirectionReplay, 0, Q18CancelDirectionPolicy)

namespace {
bool AttachDirectionalControl() {
    constexpr struct { u32 address, word; } guards[] = {
        {0x00b0d840, 0x00b0de10}, {0x00b0de18, 0xeb001892}, {0x00b0de24, 0x0a000017},
        {0x00b0de44, 0xe3500000}, {0x00b13fb4, 0xe92d41f0},
        {0x00b24124, 0xe5900e30}, {0x00b24134, 0xe35c0032}, {0x00b24158, 0xe1500001},
    };
    for (const auto& guard : guards) {
        if (!SharedAdapter::NativeWord(guard.address, guard.word)) return false;
    }
    return SharedAdapter::AttachReplay(directionalControlHook, cancelDirectionCall, 0xeb00185b,
                                      reinterpret_cast<u32>(&Q18CancelDirectionReplay));
}

void ToggleDirectionalControl(MenuEntry* entry) {
    const bool enable = !directionalControlEnabled.load(std::memory_order_acquire);
    if (enable && !AttachDirectionalControl()) {
        entry->Name() = "SAED Cancel with Circle Pad Down + X [OFF] (hook refused)";
        return;
    }
    directionalControlEnabled.store(enable, std::memory_order_release);
    entry->Name() = enable ? "SAED Cancel with Circle Pad Down + X [ON]"
                           : "SAED Cancel with Circle Pad Down + X [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}

void AppendDirectionalControl(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("SAED Cancel with Circle Pad Down + X [OFF]", nullptr, ToggleDirectionalControl,
        "During a Charge Blade SAED wind-up, pull the Circle Pad down and press X.");
    FeatureSettings::Track(FeatureSettings::Id::DirectionalControl, entry, nativePreimages);
    menu.Append(entry);
}
}
