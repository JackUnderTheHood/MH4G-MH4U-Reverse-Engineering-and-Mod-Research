#pragma once
#include <CTRPluginFramework.hpp>

namespace SharedAdapter {
bool AttachNative123Render(u32 callback);
bool Native123RenderCurrent();
void RollbackNative123RenderInstall();
}

namespace Native123 {
void Patch();
void AddTo(CTRPluginFramework::PluginMenu &menu);
void End();
}
