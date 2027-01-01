#include <3ds/types.h>
#pragma once

namespace CTRPluginFramework {
extern u32 gpDamageGuardWords[3];
void InstallGpCircularEffect();
bool GpCircularEffectReady();
}
