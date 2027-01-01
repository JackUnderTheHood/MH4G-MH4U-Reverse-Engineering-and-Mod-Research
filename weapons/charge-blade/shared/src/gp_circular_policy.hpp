#pragma once
#include <stdint.h>

namespace GpCircularEffectPolicy {
constexpr uint32_t Fast = 1;
constexpr uint32_t Charge = 2;
constexpr uint32_t Enabled = 4;
constexpr uint32_t WindowMask = 0x2010;
constexpr uint32_t OpeningFlags = WindowMask | 0x3;

constexpr uint32_t FamilyFor(uint32_t action) {
    return action == 0x000B0400 || action == 0x001C0400 ? Fast
         : action == 0x00340400 || action == 0x000A0400 ||
           action == 0x00350400 || action == 0x00380400 ? Charge
         // Native morph and roundslash branches that reach the original GP gate.
         : action == 0x00060400 || action == 0x001B0400 ||
           action == 0x000D0400 || action == 0x00120400 || action == 0x00250400 ||
           action == 0x00390400 || action == 0x003A0400 || action == 0x003D0400 ||
           action == 0x00400400 || action == 0x004C0400 ? Enabled
         : 0;
}

constexpr bool Allows(uint32_t action, uint32_t settings) {
    return (settings & Enabled) && (settings & FamilyFor(action));
}

// The Valor route publishes its own sword guard window. These checks are only
// for presentation and leave the native GP mechanics families unchanged.
constexpr bool IsValorStepOpening(uint32_t action, uint32_t flags) {
    return (flags & 0x10) &&
           (action == 0x009e0000 || action == 0x009f0000 || action == 0x00a00000);
}

// The attack uses a common action tag. Only the owner can publish this opening.
// The detector also checks the W14 motion before looking up the window sequence.
constexpr bool IsSawOpening(uint32_t action, uint32_t flags) {
    return action == 0x00060000 && (flags & WindowMask) == 0x10;
}

constexpr bool IsPublishedOpening(uint32_t action, uint32_t flags) {
    return IsValorStepOpening(action, flags) || IsSawOpening(action, flags);
}

constexpr bool IsPresentationOpening(uint32_t action, uint32_t flags) {
    return (FamilyFor(action) && flags == OpeningFlags) || IsPublishedOpening(action, flags);
}

constexpr bool AllowsPresentation(uint32_t action, uint32_t flags, uint32_t settings) {
    return Allows(action, settings) || ((settings & Enabled) && IsPublishedOpening(action, flags));
}
}
