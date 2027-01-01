#pragma once

struct ImpactShakeTrace {
    u32 cleanFrames, sourceFallbacks, poseFallbacks;
};
static_assert(sizeof(ImpactShakeTrace) == 12, "diagnostic layout");
ImpactShakeTrace impactShakeTrace{};

bool UseUnshakenImpactView(u32 record, u32 index, ImpactCamera &out) {
    constexpr u32 vibrationSlot = 0x0103851c, vibrationTable = 0x00e3c07c;
    constexpr u32 unitTable = 0x00e4cad0, unitView = 0x00b59c8c;
    constexpr u32 shakeView = 0x00cb9498, lookAt = 0x00b59c9c;
    const u32 vibration = Word(vibrationSlot);
    if (!vibration) return false;
    const u32 slot = vibration + index * 0x28;
    if (vibration < 0x08000000 || vibration > 0x38000000 - 0x678 || (vibration & 3) ||
        !Mapped(vibration, slot + 0x55c - vibration, MEMPERM_READ) || Word(vibration) != vibrationTable) {
        ++impactShakeTrace.sourceFallbacks;
        return false;
    }
    if (!(Word(vibration + 0x4c) & 0xff00) || !(Word(slot + 0x53c) & 255)) return false;

    // AD8108 publishes the shaken view using sVibration+28. CB9498 first computes
    // the ordinary uMhCamera view, then applies that viewport's eye and aim deltas.
    const u32 unit = Word(record + 4);
    if (((Word(record + 0x14) >> 8) & 255) == 0x0a ||
        unit < 0x08000000 || unit > 0x38000000 - 0x70 || (unit & 3) ||
        !Mapped(unit, 0x70, MEMPERM_READ) || Word(unit) != unitTable ||
        Word(unitTable + 0x48) != unitView || Word(vibrationTable + 0x28) != shakeView ||
        Word(0x00ad8150) != 0xe12fff3c || Word(shakeView) != 0xe92d40f0 ||
        Word(0x00cb94bc) != 0xe5902048 || Word(0x00cb9758) != 0xebfa814f ||
        Word(unitView) != 0xe2813050 || Word(unitView + 4) != 0xe2812060 ||
        Word(unitView + 8) != 0xe2811040 || Word(lookAt) != 0xed2d8b06) {
        ++impactShakeTrace.sourceFallbacks;
        return false;
    }

    u32 pose[12];
    for (unsigned i = 0; i < 12; ++i) pose[i] = Word(unit + 0x40 + i * sizeof(u32));
    // The two exact native math entries write their output and stack only for this getter.
    // Match the published view before using the clean pose, including when the camera moved.
    using ShakeView = void (*)(float *, u32, u32, u32);
    float reproduced[16];
    reinterpret_cast<ShakeView>(shakeView)(reproduced, vibration, index, unit);
    if (std::memcmp(out.view, reproduced, sizeof(reproduced)) != 0 ||
        Word(vibrationSlot) != vibration || Word(record + 4) != unit ||
        Word(vibration) != vibrationTable || Word(unit) != unitTable ||
        !(Word(vibration + 0x4c) & 0xff00) || !(Word(slot + 0x53c) & 255)) {
        ++impactShakeTrace.poseFallbacks;
        return false;
    }
    for (unsigned i = 0; i < 12; ++i) {
        if (pose[i] != Word(unit + 0x40 + i * sizeof(u32))) {
            ++impactShakeTrace.poseFallbacks;
            return false;
        }
    }

    using LookAt = void (*)(float *, const float *, const float *, const float *);
    float vectors[12], clean[16];
    std::memcpy(vectors, pose, sizeof(vectors));
    reinterpret_cast<LookAt>(lookAt)(clean, vectors, vectors + 8, vectors + 4);
    for (float element : clean) {
        if (!__builtin_isfinite(element)) {
            ++impactShakeTrace.poseFallbacks;
            return false;
        }
    }
    if ((clean[0] == 0 && clean[4] == 0 && clean[8] == 0) ||
        (clean[1] == 0 && clean[5] == 0 && clean[9] == 0) ||
        (clean[2] == 0 && clean[6] == 0 && clean[10] == 0)) {
        ++impactShakeTrace.poseFallbacks;
        return false;
    }
    std::memcpy(out.view, clean, sizeof(clean));
    return true;
}
