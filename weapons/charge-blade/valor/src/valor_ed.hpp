#pragma once

#include <CTRPluginFramework.hpp>
#include "replay_frame.hpp"

namespace ValorED {
void Install(bool native);
void RejectKit();
u32 Choice(bool art);
u32 StockLight();
u32 PhialLight();
u32 SpinLight();
u32 RedMode();
u32 ArtsEnabled();
u32 ArtLayout();
u32 ArtSlot(u32 slot);
void ChangeChoice(u32 id);
bool OnActionReplace(SharedAdapter::ReplayFrame& frame);
}
