#pragma once

#include <stdint.h>

namespace ChargeBladeGp {
struct WindowOpening { uint32_t player, state, action; };
WindowOpening ApplySharedWindow(uint32_t actor, uint32_t &requested);
void ObserveSharedWindow(const WindowOpening &opening);
}

namespace SharedAdapter {
bool AttachGpWindow();
}
