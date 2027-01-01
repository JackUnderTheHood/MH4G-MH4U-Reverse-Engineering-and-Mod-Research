#pragma once

namespace Whetstone {

constexpr unsigned Delta(unsigned item, unsigned current, unsigned limit,
                         unsigned native, unsigned mode) {
    return mode == 0 && ((item == 0xa8 && native == 150) || (item == 0x305 && native == 100))
        && current < limit && limit < 0x8000 && limit - current > native
        ? limit - current : native;
}

static_assert(Delta(0xa8, 91, 300, 150, 0) == 209, "ordinary whetstone");
static_assert(Delta(0x305, 231, 450, 100, 0) == 219, "portable whetstone");
static_assert(Delta(0xa8, 250, 300, 150, 0) == 150, "keep native clamp");
static_assert(Delta(0xa8, 301, 300, 150, 0) == 150, "reject invalid current");
static_assert(Delta(0x305, 231, 0xffff, 100, 0) == 100, "reject invalid signed limit");
static_assert(Delta(0x305, 231, 450, 150, 0) == 150, "reject mismatched item delta");
static_assert(Delta(0xa9, 91, 300, 150, 0) == 150, "reject unrelated item");
static_assert(Delta(0xa8, 91, 300, 150, 1) == 150, "reject other native mode");

}  // namespace Whetstone
