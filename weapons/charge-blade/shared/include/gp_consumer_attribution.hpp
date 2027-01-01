#pragma once
#include <atomic>
#include <cstdint>

namespace GpConsumerAttribution {
enum class Decision { ForeignThread, BeforeWatermark, InvalidActiveRange, FirstSameThread, AlreadyClaimed };

inline Decision TryClaim(std::atomic<uint32_t> &claimed, uint32_t scopeThread,
                         uint32_t watermark, uint32_t callback, uint32_t thread,
                         bool activeRangeValid = true) {
    if (thread != scopeThread) return Decision::ForeignThread;
    if (callback <= watermark) return Decision::BeforeWatermark;
    if (!activeRangeValid) return Decision::InvalidActiveRange;
    uint32_t expected = 0;
    return claimed.compare_exchange_strong(expected, 1, std::memory_order_acq_rel) ?
        Decision::FirstSameThread : Decision::AlreadyClaimed;
}

inline bool TryClaimGlobal(std::atomic<uint32_t> &claimed, uint32_t watermark,
                           uint32_t callback) {
    if (callback <= watermark) return false;
    uint32_t expected = 0;
    return claimed.compare_exchange_strong(expected, 1, std::memory_order_acq_rel);
}
}
