#include "shared_gp_window.hpp"
#include "replay_frame.hpp"
#include "shared_adapter.hpp"

namespace SharedAdapter {
namespace {
CTRPluginFramework::Hook gpWindow;
}

extern "C" void SharedGpWindowPolicy(ReplayFrame *frame, unsigned) {
    const auto opening = ChargeBladeGp::ApplySharedWindow(frame->r[0], frame->r[1]);
    if (opening.player) ChargeBladeGp::ObserveSharedWindow(opening);
    frame->r[0] += 0xa000;
    frame->next = 0x00b56164;
}

FRAME_REPLAY(GpWindowReplay, 0, SharedGpWindowPolicy)

bool AttachGpWindow() {
    return AttachReplay(gpWindow, 0x00b56160, 0xe2800a0a,
                        reinterpret_cast<uint32_t>(&GpWindowReplay));
}
}
