// Staged after the regional settings registry and linked UI controller.
namespace CTRPluginFramework {
namespace StartMenu {
extern "C" {
bool transmogEnabled = false;
}
struct NativeCheck { u32 site, word; };
struct Binding { u32 site, word, next; void (*callback)(); };
#include "bindings.inc"
static Hook routeHooks[sizeof(bindings) / sizeof(bindings[0])];

extern "C" __attribute__((noinline)) bool InstallWesternMenus(PluginMenu& menu) {
    if (Process::GetTitleID() != expectedTitle) return false;
    if (Read(ready)) return true;
    for (const auto& word : nativeChecks)
        if (!SharedAdapter::NativeWord(word.site, word.word)) return false;
    for (const auto& item : bindings)
        if (!SharedAdapter::NativeWord(item.site, item.word) ||
            !SharedAdapter::NativeWord(item.site+4, item.next)) return false;
    unsigned i = 0;
    for (const auto& item : bindings)
        if (!SharedAdapter::AttachReplay(routeHooks[i++], item.site, item.word,
                                        reinterpret_cast<u32>(item.callback))) return false;
    // No row can bind and START remains stock until the entire set is present.
    menu.Callback(StartModPump);
    __atomic_store_n(&transmogEnabled,true,__ATOMIC_RELEASE);
    Snapshot();
    Publish(ready,1);
    return true;
}
}
}
