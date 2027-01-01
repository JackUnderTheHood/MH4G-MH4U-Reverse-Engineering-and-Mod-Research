#pragma once
#include <stdint.h>

#define ProbeDiag ProbeDiagV050
#include "diagnostics_v050.hpp"
#undef ProbeDiag

namespace ProbeDiag {
constexpr uint32_t Magic = 0x3444484D, Build = 0x00000136;
enum Stop : uint32_t { None, Expired, Guard, NoFramesTimeout, Button, Cancelled, Exit, WrongTitle };
enum Fault : uint32_t { Stereo=1, NoLeft=2, Format=4, Bpp=8, ShortStride=16, SplitStride=32, ClockReversed=64 };

constexpr uint32_t PrivatePreloadCount=10;

struct Record : ProbeDiagV050::Record {
    uint32_t name_preload_slot=0, name_preload_attempts=0, name_preload_success_mask=0;
    uint32_t name_preload_results[PrivatePreloadCount]{};
    // Retain the exact v056 prefix extent; the v057 reader reconstructs its checksum here.
    uint32_t v056_checksum_compat=0;
    uint32_t early_hook_code_ok=0, early_hook_enable_attempted=0;
    uint32_t early_hook_enable_result=0, early_hook_enabled=0;
    uint32_t early_callbacks=0, early_target_callbacks=0, early_reentries=0;
    uint32_t early_thread_id=0, early_thread_failures=0;
    uint32_t early_object=0, early_stream=0, early_original_result=0;
    uint32_t early_manager=0, early_order=0;
    uint32_t checksum=0;

    Record() {
        version=49;
        bytes=sizeof(Record);
        build=Build;
    }
};

static_assert(sizeof(Record)==2652, "Diagnostic wire layout changed");
inline uint32_t Checksum(const Record &record) {
    const auto *bytes=reinterpret_cast<const uint8_t *>(&record);
    uint32_t hash=2166136261u;
    for (unsigned i=0; i<sizeof(record)-4; ++i)
        hash=(hash^bytes[i])*16777619u;
    return hash;
}
}
