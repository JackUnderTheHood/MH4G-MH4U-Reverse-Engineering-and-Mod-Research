#pragma once
#include <CTRPluginFramework.hpp>

namespace ChargeBladeGp {
u32 Settings();
u32 WindowSequence(u32 player, u32 state, u32 action);
void AppendMenu(CTRPluginFramework::PluginMenu& menu, bool nativePreimages);
}
