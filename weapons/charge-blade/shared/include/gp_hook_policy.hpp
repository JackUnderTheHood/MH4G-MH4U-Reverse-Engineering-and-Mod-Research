#pragma once
#include <stdint.h>

namespace GpHookPolicy {
constexpr uint32_t NotAttempted=0xFFFFFFFF, Success=0;

enum class State : uint32_t { Refused, EnabledProcessLifetime };

inline State Resolve(bool codeIdentity, bool attempted, uint32_t result) {
    if (!codeIdentity || !attempted || result != Success) return State::Refused;
    return State::EnabledProcessLifetime;
}

inline bool KeepUntilProcessExit(State state) {
    return state == State::EnabledProcessLifetime;
}

inline bool RuntimeCodeIdentity(bool initialIdentity, bool enabled) {
    return initialIdentity && enabled;
}
}
