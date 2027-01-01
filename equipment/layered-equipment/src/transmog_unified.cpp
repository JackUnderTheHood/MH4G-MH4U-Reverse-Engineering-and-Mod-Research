#include "shared_adapter.hpp"
#include "transmog_sites.hpp"
#include "transmog_file.hpp"

namespace CTRPluginFramework {
namespace {
Hook transmogHooks[sizeof(sites) / sizeof(sites[0])];
}

// Boot publishes readiness only once the entire group is attached. A
// shutdown request cannot revoke a running session or change any bank.
extern "C" __attribute__((noinline)) bool SetTransmogEnabled(bool on) {
    if (!on) return false;
    if (Process::GetTitleID() != titleId) return false;
    if (__atomic_load_n(&transmogEnabled, __ATOMIC_ACQUIRE)) return true;
    for (unsigned i = 0; i < sizeof(sites) / sizeof(sites[0]); ++i) {
        const auto& site = sites[i];
        if ((!transmogHooks[i].IsEnabled() && !SharedAdapter::NativeWord(site.address, site.original[0])) ||
            !SharedAdapter::NativeWord(site.address + 4, site.original[1]))
            return false;
    }
    for (const auto& word : native) {
        if (!SharedAdapter::NativeWord(word.address, word.original)) return false;
    }

    // Keep successfully attached wrappers resident on a partial refusal.
    // Inactive wrappers replay stock code. A retry attaches the remainder.
    unsigned i = 0;
    for (const auto& site : sites) {
        if (!SharedAdapter::AttachReplay(transmogHooks[i++], site.address, site.original[0],
                                         reinterpret_cast<u32>(site.target))) return false;
    }
    __atomic_store_n(&transmogEnabled, true, __ATOMIC_RELEASE);
    return true;
}

}  // namespace CTRPluginFramework
