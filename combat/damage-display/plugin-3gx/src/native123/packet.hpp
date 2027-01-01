#pragma once
#include <stddef.h>
#include <stdint.h>

namespace DigitWire {
constexpr uint32_t Magic = 0x3147444d; // MDG1
constexpr uint32_t Version = 4, Capacity = 64;
enum Weight : uint32_t { Normal, Thin, Bold, ExtraThin, ExtraBold, WeightCount };
struct Number {
    uint32_t contact, amount, rgba;
    float x, y, scaleX, scaleY, critical; // Signed affinity effect intensity.
};
struct Frame {
    uint32_t magic, version, epoch, stamp, count, weight;
    Number numbers[Capacity];
};
constexpr unsigned HeaderBytes = offsetof(Frame, numbers);
static_assert(sizeof(Number) == 32 && HeaderBytes == 24 && sizeof(Frame) == 2072, "wire layout");
constexpr unsigned Bytes(unsigned count) { return HeaderBytes + count * sizeof(Number); }
}
