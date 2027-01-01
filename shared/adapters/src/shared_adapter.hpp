#pragma once

#include <CTRPluginFramework.hpp>
#include "hook_inventory.hpp"

namespace SharedAdapter {

inline bool NativeWord(uint32_t address, uint32_t expected) {
    uint32_t word = 0;
    return CTRPluginFramework::Process::Read32(address, word) && word == expected;
}

inline bool HasNativePreimages() {
    for (const auto& hook : inventory) {
        if (hook.group == Group::Resident && !NativeWord(hook.site, hook.native))
            return false;
    }
    return true;
}

inline bool AttachSubroutine(CTRPluginFramework::Hook& hook, uint32_t site,
                             uint32_t expected, uint32_t before) {
    return NativeWord(site, expected)
        && hook.InitializeForSubWrap(site, before, 0).Enable()
            == CTRPluginFramework::HookResult::Success;
}

inline bool AttachReplay(CTRPluginFramework::Hook& hook, uint32_t site,
                         uint32_t expected, uint32_t callback) {
    return hook.IsEnabled() || (NativeWord(site, expected)
        && hook.Initialize(site, callback).SetFlags(0).Enable()
            == CTRPluginFramework::HookResult::Success);
}

bool PlayerClockMatches();
bool AttachPlayerClock();
bool EffectPathMatches();
bool AttachEffectPath(uint32_t callback);
}  // namespace SharedAdapter
