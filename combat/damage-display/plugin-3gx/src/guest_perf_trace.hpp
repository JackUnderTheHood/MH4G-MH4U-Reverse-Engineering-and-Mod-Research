#pragma once

#include <3ds.h>
#include <atomic>

namespace PerfTrace {
enum Event : u32 { Digits = 1, DigitsIdle, NativeGlow, GreenBound, GreenRefresh, GreenReset };
enum Reason : u32 { Disabled = 1, Busy, Actor, Honing, Handle, Hash, ExistingOwner, Bind };
constexpr bool Armed() { return false; }
inline void Record(Event,u32=0,u32=0,u32=0,u32=0,u32=0,u32=0) {}
}
