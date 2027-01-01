#pragma once

ImpactShakeTrace impactVerticalShakeTrace{};

enum class VerticalPoseFailure : u32 { Input, Matrix, Unit, Reread };

enum class VerticalPoseDetail : u32 {
    None, QuakeInput, PoseField, EyeAimDistance, Roll, Translation,
    UnitIdentity, CameraMode, QuakeRecord, PoseSelection, PoseReadback, ViewportFrame,
};

struct VerticalPoseMatch {
    u32 mode, offset;
};

struct VerticalPoseTrace {
    u32 fallbacks[4];
    u32 alternateFrames, unsupportedRoutes;
    u32 lastStage, lastDetail, lastStamp, lastMode, lastPoseOffset;
    u32 lastMatrixMask, lastUnitMask, lastObserved, lastExpected;
};
static_assert(sizeof(VerticalPoseTrace) == 60, "vertical pose diagnostic layout");

VerticalPoseTrace impactVerticalPoseTrace{};

bool RejectVerticalPose(VerticalPoseFailure stage, VerticalPoseDetail detail,
                        const VerticalPoseMatch &pose, u32 matrixMask = 0, u32 unitMask = 0,
                        u32 observed = 0, u32 expected = 0) {
    auto &trace = impactVerticalPoseTrace;
    const u32 index = static_cast<u32>(stage);
    ++trace.fallbacks[index];
    ++impactVerticalShakeTrace.poseFallbacks;
    trace.lastStage = index + 1;
    trace.lastDetail = static_cast<u32>(detail);
    trace.lastStamp = lastBatchStamp;
    trace.lastMode = pose.mode;
    trace.lastPoseOffset = pose.offset;
    trace.lastMatrixMask = matrixMask;
    trace.lastUnitMask = unitMask;
    trace.lastObserved = observed;
    trace.lastExpected = expected;
    return false;
}

u32 CameraQuakeSlot(u32 camera) {
    const auto *bytes = reinterpret_cast<const volatile u8 *>(camera);
    // CEF5B8 selects the second local quake record in its alternate camera mode.
    const bool alternate = bytes[0x1054] && bytes[0x1055] && !bytes[0x112b] && !bytes[0x1203] &&
                           !bytes[0x15a4] && !bytes[0x1645];
    return camera + (alternate ? 0x16a0 : 0x1670);
}

constexpr u32 cameraProfileSlot = 0x00f976b8;

u32 CameraApplyMode(u32 profile) {
    return *reinterpret_cast<const volatile u8 *>(profile + 0x2b);
}

u32 AlternateCameraPose(u32 camera, u32 &flags) {
    using PickPose = u32 (*)(u32, u32 *);
    return reinterpret_cast<PickPose>(0x00beb4a0)(camera, &flags);
}

u32 PoseDifference(const float *expected, const float *observed, unsigned count,
                   u32 &firstObserved, u32 &firstExpected) {
    u32 mask = 0;
    for (unsigned i = 0; i < count; ++i) {
        u32 a, b;
        std::memcpy(&a, observed + i, sizeof(a));
        std::memcpy(&b, expected + i, sizeof(b));
        if (a != b) {
            if (!mask) {
                firstObserved = a;
                firstExpected = b;
            }
            mask |= 1u << i;
        }
    }
    return mask;
}

bool UseVerticalQuakeView(u32 camera, u32 record, ImpactCamera &out, VerticalPoseMatch &match) {
    constexpr u32 unitTable = 0x00e4cad0, unitView = 0x00b59c8c, moveCamera = 0x00c2b508;
    const u32 quake = CameraQuakeSlot(camera);
    const auto *offset = reinterpret_cast<const volatile float *>(quake + 0x10);
    const float horizontal = offset[0], vertical = offset[1];
    if (!(Word(quake + 0x2c) & 255) || vertical == 0) return false;

    const u32 unit = Word(camera + 0xe0c);
    if (unit != Word(record + 4) || unit < 0x08000000 || unit > 0x38000000 - 0xd8 || (unit & 3) ||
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
    using Failure = VerticalPoseFailure;
    using Detail = VerticalPoseDetail;
    if (!__builtin_isfinite(horizontal) || !__builtin_isfinite(vertical))
        return RejectVerticalPose(Failure::Input, Detail::QuakeInput, match);

    const auto unsupportedRoute = [] {
        ++impactVerticalShakeTrace.sourceFallbacks;
        ++impactVerticalPoseTrace.unsupportedRoutes;
        return false;
    };
    // BEBC7C uses the game profile byte to dispatch the two C2B508 callers.
    if (Word(0x00bebd44) != 0xe59f7200 || Word(0x00bebf4c) != cameraProfileSlot ||
        Word(0x00bebdf0) != 0xe5d0002b || Word(0x00bebdfc) != 0x0a000002 ||
        Word(0x00bebe00) != 0xe3500002 || Word(0x00bebe04) != 0x1a000030)
        return unsupportedRoute();
    const u32 profile = Word(cameraProfileSlot);
    if (profile < 0x00100000 || profile > 0x38000000 - 0x2c || (profile & 3) ||
        !Mapped(profile, 0x2c, MEMPERM_READ))
        return unsupportedRoute();

    match.mode = CameraApplyMode(profile);
    const u32 selector = Word(camera + 0xe30);
    u32 alternateTarget = 0, alternateFlags = 0;
    if (match.mode == 2) {
        constexpr u32 choices[][2] = {{8, 0x1058}, {16, 0x1130}, {0x80, 0x1380},
                                      {0x40, 0x1250}, {0x100, 0x1420}};
        match.offset = 0x1208;
        for (const auto &choice : choices) {
            if (selector & choice[0]) {
                match.offset = choice[1];
                break;
            }
        }
    } else if (match.mode == 1) {
        alternateTarget = Word(camera + 0xe18);
        if (!alternateTarget || Word(0x00bebe0c) != 0xe5950e18 || Word(0x00bebe18) != 0x1b0003df ||
            Word(0x00becf68) != 0xebfff94c || Word(0x00becf90) != 0xe3100004 ||
            Word(0x00becf9c) != 0x0a000003 || Word(0x00becfb4) != 0xeb00f953 ||
            Word(0x00beb4a0) != 0xe3a02000 || Word(0x00beb4a4) != 0xe5812000)
            return unsupportedRoute();
        // BEB4A0 reads the camera and writes only its caller's flags word.
        const u32 address = AlternateCameraPose(camera, alternateFlags);
        if (address < camera + 0xe40 || address > camera + 0x16d0 - 0x3c ||
            (address & 3) || (alternateFlags & 4))
            return unsupportedRoute();
        match.offset = address - camera;
    } else {
        return unsupportedRoute();
    }
    const u32 poseAddress = camera + match.offset;
    const auto *source = reinterpret_cast<const volatile float *>(poseAddress);
    // Read the eye, aim, roll and projection inputs consumed by C2B88C.
    constexpr unsigned poseFields[] = {0, 1, 2, 4, 5, 6, 12, 13, 14};
    float pose[15]{};
    for (unsigned i : poseFields) {
        pose[i] = source[i];
        if (!__builtin_isfinite(pose[i]))
            return RejectVerticalPose(Failure::Input, Detail::PoseField, match);
    }
    const float x = pose[4] - pose[0], y = pose[5] - pose[1], z = pose[6] - pose[2];
    const float length = x * x + y * y + z * z;
    if (!__builtin_isfinite(length) || length < 0x1p-23f)
        return RejectVerticalPose(Failure::Input, Detail::EyeAimDistance, match);
    if (pose[12] < -360.0f || pose[12] > 360.0f)
        return RejectVerticalPose(Failure::Input, Detail::Roll, match);

    using ApplyPose = void (*)(float *, const float *, const float *);
    using View = void (*)(float *, const float *);
    const auto apply = reinterpret_cast<ApplyPose>(moveCamera);
    alignas(8) float unitCopy[0xd8 / sizeof(float)]{};
    float quakeInput[6] = {0, 0, 0, 0, horizontal, vertical};
    float reproduced[16];
    apply(unitCopy, pose, quakeInput);
    reinterpret_cast<View>(unitView)(reproduced, unitCopy);
    float publishedPose[12];
    std::memcpy(publishedPose, reinterpret_cast<const void *>(unit + 0x40), sizeof(publishedPose));
    const bool matrixMatches = std::memcmp(reproduced, out.view, sizeof(reproduced)) == 0;
    const bool unitMatches = std::memcmp(unitCopy + 16, publishedPose, sizeof(publishedPose)) == 0;
    if (!matrixMatches || !unitMatches) {
        u32 observed = 0, expected = 0;
        const u32 unitMask = unitMatches ? 0 : PoseDifference(unitCopy + 16, publishedPose, 12, observed, expected);
        const u32 matrixMask = matrixMatches ? 0 : PoseDifference(reproduced, out.view, 16, observed, expected);
        return RejectVerticalPose(matrixMatches ? Failure::Unit : Failure::Matrix, Detail::None,
                                  match, matrixMask, unitMask, observed, expected);
    }

    // Build the native view of the private pose with only vertical quake suppressed.
    // Subtracting its translation from the shaken view would keep basis rounding from the quake.
    quakeInput[5] = 0;
    apply(unitCopy, pose, quakeInput);
    reinterpret_cast<View>(unitView)(reproduced, unitCopy);
    for (float value : reproduced) {
        if (!__builtin_isfinite(value))
            return RejectVerticalPose(Failure::Input, Detail::Translation, match);
    }
    if (reproduced[3] || reproduced[7] || reproduced[11] || reproduced[15] != 1)
        return RejectVerticalPose(Failure::Input, Detail::Translation, match);
    if (Word(camera + 0xe0c) != unit || Word(record + 4) != unit || Word(unit) != unitTable)
        return RejectVerticalPose(Failure::Reread, Detail::UnitIdentity, match);
    if (Word(cameraProfileSlot) != profile || CameraApplyMode(profile) != match.mode ||
        Word(camera + 0xe30) != selector)
        return RejectVerticalPose(Failure::Reread, Detail::CameraMode, match);
    if (CameraQuakeSlot(camera) != quake || !(Word(quake + 0x2c) & 255) ||
        offset[0] != horizontal || offset[1] != vertical)
        return RejectVerticalPose(Failure::Reread, Detail::QuakeRecord, match);
    if (match.mode == 1) {
        u32 flags = 0;
        if (Word(camera + 0xe18) != alternateTarget ||
            AlternateCameraPose(camera, flags) != poseAddress || flags != alternateFlags)
            return RejectVerticalPose(Failure::Reread, Detail::PoseSelection, match);
    }
    for (unsigned i : poseFields) {
        if (pose[i] != source[i])
            return RejectVerticalPose(Failure::Reread, Detail::PoseReadback, match);
    }
    std::memcpy(out.view, reproduced, sizeof(reproduced));
    return true;
}
