#pragma once
#include <3ds/types.h>

// Local build only. Lifetime is one Apply call on its original thread.
struct D5LifeSample {
    u32 run;
    u32 path; // 0 native fallback, 1 refresh, 2 new binding
    u64 start,appearanceBegin,appearanceEnd;
};
constexpr u32 D5Recording() { return 0; }
inline void D5RecordLife(const D5LifeSample*,u64,u32) {}
inline void D8Pulse(u32,u32) {}
inline void D8Hit(u32,u32,u32,u32,u32,u32,u32) {}
