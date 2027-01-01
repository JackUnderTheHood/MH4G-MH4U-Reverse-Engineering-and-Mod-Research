#include "native123_adapter.hpp"
#include "shared_adapter.hpp"

namespace SharedAdapter {
namespace {
constexpr u32 Site = 0x00aed60c;
constexpr u32 Native = 0xe1a02008;
constexpr u32 Next = 0xe1a01007;
CTRPluginFramework::Hook renderHook;
u32 installedWord = 0;
}

bool AttachNative123Render(u32 callback) {
    for (const auto &hook : inventory) {
        if (hook.site == Site || hook.site == Site + 4) return false;
    }
    if (!NativeWord(Site + 4, Next) || !AttachReplay(renderHook, Site, Native, callback))
        return false;
    return CTRPluginFramework::Process::Read32(Site, installedWord) &&
           (installedWord & 0xff000000) == 0xea000000 && Native123RenderCurrent();
}

void RollbackNative123RenderInstall() {
    if (renderHook.IsEnabled()) renderHook.Disable();
    installedWord = 0;
}

bool Native123RenderCurrent() {
    return renderHook.IsEnabled() && (installedWord & 0xff000000) == 0xea000000 &&
           NativeWord(Site, installedWord) && NativeWord(Site + 4, Next);
}
}
