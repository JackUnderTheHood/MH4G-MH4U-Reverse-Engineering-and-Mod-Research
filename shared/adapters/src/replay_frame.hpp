#pragma once
#include <stdint.h>
#include <cstddef>

namespace SharedAdapter {
struct ReplayFrame {
    uint32_t cpsr, fpscr, r[13], lr, next;
};
static_assert(offsetof(ReplayFrame, next) == 64, "assembly frame");
}

// The policy receives the saved frame and selects its continuation.
#define FRAME_REPLAY(name, index, policy) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile("sub sp, sp, #4\n" \
                     "push {r0-r12, lr}\n" \
                     "mrs r1, cpsr\n" \
                     "vmrs r2, fpscr\n" \
                     "push {r1, r2}\n" \
                     "mov r0, sp\n" \
                     "mov r1, #" #index "\n" \
                     "vpush {d0-d15}\n" \
                     "mov r4, sp\n" \
                     "bic sp, sp, #7\n" \
                     "bl " #policy "\n" \
                     "mov sp, r4\n" \
                     "vpop {d0-d15}\n" \
                     "pop {r1, r2}\n" \
                     "vmsr fpscr, r2\n" \
                     "msr cpsr_fs, r1\n" \
                     "pop {r0-r12, lr}\n" \
                     "ldr pc, [sp], #4\n"); \
    }
