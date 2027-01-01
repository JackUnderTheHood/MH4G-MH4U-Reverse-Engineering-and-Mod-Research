#pragma once
#include <stdint.h>

namespace GpRowDependency {
constexpr uint32_t ExpectedRows = 5;
constexpr uint32_t DescriptorStride = 0x10;
constexpr uint32_t RecordStride = 0x38;
constexpr uint32_t DescriptorWords = ExpectedRows * DescriptorStride / 4;
constexpr uint32_t RecordWords = ExpectedRows * RecordStride / 4;
constexpr uint32_t ReadyMask = 0x000FFFFF;
constexpr uint32_t NoRow = 0xFFFFFFFF;

inline bool CountsMatch(uint32_t counts) {
    return (counts & 0xFFFF) == ExpectedRows;
}

inline uint32_t Status(uint32_t recordWord0) {
    return recordWord0 & ReadyMask;
}

inline bool Ready(uint32_t recordWord0) {
    return Status(recordWord0) == 0;
}
}
