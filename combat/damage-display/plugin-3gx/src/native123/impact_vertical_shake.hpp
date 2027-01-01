#pragma once

ImpactShakeTrace impactVerticalShakeTrace{};

u32 CameraQuakeSlot(u32 camera) {
    const auto *bytes = reinterpret_cast<const volatile u8 *>(camera);
    // CEF5B8 selects the second local quake record in its alternate camera mode.
    const bool alternate = bytes[0x1054] && bytes[0x1055] && !bytes[0x112b] && !bytes[0x1203] &&
                           !bytes[0x15a4] && !bytes[0x1645];
    return camera + (alternate ? 0x16a0 : 0x1670);
}

bool UseVerticalQuakeView(u32 camera, u32 record, ImpactCamera &out) {
    constexpr u32 unitTable = 0x00e4cad0, unitView = 0x00b59c8c, moveCamera = 0x00c2b508;
    const u32 quake = CameraQuakeSlot(camera);
    const auto *offset = reinterpret_cast<const volatile float *>(quake + 0x10);
    const float horizontal = offset[0], vertical = offset[1];
    if (!(Word(quake + 0x2c) & 255) || vertical == 0) return false;

    const u32 unit = Word(camera + 0xe0c);
    if (!__builtin_isfinite(horizontal) || !__builtin_isfinite(vertical) ||
        unit != Word(record + 4) || unit < 0x08000000 || unit > 0x38000000 - 0xd8 || (unit & 3) ||
        !Mapped(unit, 0xd8, MEMPERM_READ) || Word(unit) != unitTable ||
        ((Word(record + 0x14) >> 8) & 255) == 0x0a ||
        !(Word(camera + 0xe38) >> 24) || (Word(camera + 0xd90) & 0xff00) ||
        Word(0x00e4c524 + 0x1c) != 0x00bebc7c || Word(unitTable + 0x48) != unitView ||
        Word(0x00bebec8) != 0xeb00fd8e || Word(moveCamera) != 0xe92d4030 ||
        Word(0x00c2b578) != 0xeb0000c3 || Word(0x00c2b5d4) != 0xedc41a11 ||
        Word(0x00c2b5fc) != 0xed840a01 || Word(unitView) != 0xe2813050 ||
        Word(unitView + 4) != 0xe2812060 || Word(unitView + 8) != 0xe2811040 ||
        Word(unitView + 16) != 0xed2d8b06) {
        ++impactVerticalShakeTrace.sourceFallbacks;
        return false;
    }

    const u32 mode = Word(camera + 0xe30);
    // The C2B508 caller takes the first selected pose in this order.
    constexpr u32 poseChoice[][2] = {{8, 0x1058}, {16, 0x1130}, {0x80, 0x1380},
                                    {0x40, 0x1250}, {0x100, 0x1420}};
    u32 poseAddress = camera + 0x1208;
    for (const auto &choice : poseChoice) {
        if (mode & choice[0]) {
            poseAddress = camera + choice[1];
            break;
        }
    }
    const auto *source = reinterpret_cast<const volatile float *>(poseAddress);
    // Read the eye, aim, roll and projection inputs consumed by C2B88C.
    constexpr unsigned poseFields[] = {0, 1, 2, 4, 5, 6, 12, 13, 14};
    float pose[15]{};
    for (unsigned i : poseFields) {
        pose[i] = source[i];
        if (!__builtin_isfinite(pose[i])) {
            ++impactVerticalShakeTrace.poseFallbacks;
            return false;
        }
    }
    const float x = pose[4] - pose[0], y = pose[5] - pose[1], z = pose[6] - pose[2];
    const float length = x * x + y * y + z * z;
    if (!__builtin_isfinite(length) || length < 0x1p-23f || pose[12] < -360.0f || pose[12] > 360.0f) {
        ++impactVerticalShakeTrace.poseFallbacks;
        return false;
    }

    using ApplyPose = void (*)(float *, const float *, const float *);
    using View = void (*)(float *, const float *);
    const auto apply = reinterpret_cast<ApplyPose>(moveCamera);
    alignas(8) float unitCopy[0xd8 / sizeof(float)]{};
    float quakeInput[6] = {0, 0, 0, 0, horizontal, vertical};
    float reproduced[16];
    // Reproduce the six shifted coordinates and the published matrix on private storage.
    apply(unitCopy, pose, quakeInput);
    reinterpret_cast<View>(unitView)(reproduced, unitCopy);
    if (std::memcmp(reproduced, out.view, sizeof(reproduced)) != 0 ||
        std::memcmp(unitCopy + 16, reinterpret_cast<const void *>(unit + 0x40), 0x30) != 0) {
        ++impactVerticalShakeTrace.poseFallbacks;
        return false;
    }

    const float movedEye[3] = {unitCopy[16], unitCopy[17], unitCopy[18]};
    quakeInput[5] = 0;
    apply(unitCopy, pose, quakeInput);
    const float dx = movedEye[0] - unitCopy[16], dy = movedEye[1] - unitCopy[17], dz = movedEye[2] - unitCopy[18];
    float translated[3];
    for (unsigned i = 0; i < 3; ++i) {
        translated[i] = out.view[12 + i] + (dx * out.view[i] + dy * out.view[4 + i] + dz * out.view[8 + i]);
        if (!__builtin_isfinite(translated[i])) {
            ++impactVerticalShakeTrace.poseFallbacks;
            return false;
        }
    }
    if (Word(camera + 0xe0c) != unit || Word(record + 4) != unit || Word(unit) != unitTable ||
        Word(camera + 0xe30) != mode || CameraQuakeSlot(camera) != quake || !(Word(quake + 0x2c) & 255) ||
        offset[0] != horizontal || offset[1] != vertical) {
        ++impactVerticalShakeTrace.poseFallbacks;
        return false;
    }
    for (unsigned i : poseFields) {
        if (pose[i] != source[i]) {
            ++impactVerticalShakeTrace.poseFallbacks;
            return false;
        }
    }
    std::memcpy(out.view + 12, translated, sizeof(translated));
    return true;
}
