#pragma once

using DamageDisplay::ImpactCamera;
using DamageDisplay::Placement;
using DamageDisplay::PlacementKind;

enum class ImpactView : u32 { Unused, Frame, Mapping, Viewport, Matrix, Ready, Transition };

struct ImpactTrace {
    u32 copied, projectedFirstDraws, unavailableFrames, clippedFrames, suppressedReplays;
    u32 lastContact;
    float lastX, lastY, lastZ, lastScreenX, lastScreenY;
    ImpactView view;
    u32 cameraStamp, transitionBits;
    ImpactCamera cameraInput;
    u32 nearbyReplays;
};
static_assert(sizeof(ImpactTrace) == 200, "diagnostic layout");

ImpactTrace impactTrace{};
#include "impact_shake.hpp"
#include "impact_vertical_pose.hpp"

struct CameraInputs { u32 camera, index, record, table, transitionBits; bool quakeMapped; };
__attribute__((noinline,noclone)) ImpactView CopyCamera(u32 sp,u32 renderer,ImpactCamera& out,
        CameraInputs& data,ImpactTrace& result) {
    constexpr u32 cameraSlot = 0x01037c1c, transitionOffset = 0xd9c;
    const u32 camera = Word(sp + 0x2c), index = Word(sp + 0x28);
    const u32 record = Word(sp + 0x1c);
    if (camera < 0x08000000 || camera > 0x38000000 - transitionOffset - sizeof(float) || (camera & 3) ||
        index >= 8 || camera != Word(cameraSlot) || record != camera + 0x18 + index * 0x1a8 ||
        Word(sp + 0x30) != renderer || ((Word(renderer + 0x1bc) >> 1) & 31) != index)
        return ImpactView::Frame;
    // The upper-camera projection and quake record can share one mapping query.
    const bool quakeMapped = index == 0 && camera <= 0x38000000 - 0x16d0 &&
                             Mapped(camera, 0x16d0, MEMPERM_READ);
    if (!quakeMapped && !Mapped(camera, transitionOffset + sizeof(float), MEMPERM_READ) &&
        (!Mapped(camera, 4, MEMPERM_READ) || !Mapped(record, 0x118, MEMPERM_READ) ||
         !Mapped(camera + transitionOffset, sizeof(float), MEMPERM_READ)))
        return ImpactView::Mapping;

    const u32 table = Word(camera);
    if ((table != 0x00e4b17c && table != 0x00e4c524) || Word(table + 0x28) != 0x00ad7558)
        return ImpactView::Frame;
    if (!(Word(record + 0x10) & 255) || (Word(record + 0x10) & 0xff0000) ||
        (Word(record + 0x14) & 0xff0000) ||
        Word(record + 0x24) != 0 || Word(record + 0x28) != 0 ||
        Word(record + 0x2c) != 240 || Word(record + 0x30) != 400 ||
        Word(renderer + 0x12c) != 0 || Word(renderer + 0x130) != 0 ||
        Word(renderer + 0x134) != 240 || Word(renderer + 0x138) != 400)
        return ImpactView::Viewport;

    // AD97D0 takes record+98/D8 and rebases the view for native renderer geometry.
    // The original view remains the input for the copied hit point.
    // AD9870 loads global 01037C1C through the literal at AD9BF0.
    const u32 transitionBits = Word(camera + transitionOffset);
    float transition;
    std::memcpy(&transition, &transitionBits, sizeof(transition));
    result.cameraStamp = lastBatchStamp;
    result.transitionBits = transitionBits;
    if (!__builtin_isfinite(transition) || transition > 0)
        return ImpactView::Transition;
    const auto *view = reinterpret_cast<const volatile float *>(record + 0x98);
    const auto *projection = reinterpret_cast<const volatile float *>(record + 0xd8);
    const auto *origin = reinterpret_cast<const volatile float *>(renderer + 0xe0);
    for (unsigned i = 0; i < 16; ++i) {
        out.view[i] = view[i];
        out.projection[i] = projection[i];
    }
    for (unsigned i = 0; i < 3; ++i) out.origin[i] = origin[i];
    if (Word(cameraSlot) != camera || Word(renderer + 0x6af0) != lastBatchStamp ||
        Word(camera + transitionOffset) != transitionBits)
        return ImpactView::Frame;
    result.cameraInput = out;
    if (!out.OrdinaryPerspective()) return ImpactView::Matrix;
    data={camera,index,record,table,transitionBits,quakeMapped};
    return ImpactView::Ready;
}
ImpactView ReadImpactCamera(u32 sp, u32 renderer, ImpactCamera &out) {
    constexpr u32 cameraSlot = 0x01037c1c, transitionOffset = 0xd9c;
    CameraInputs data;
    const auto status=CopyCamera(sp,renderer,out,data,impactTrace);
    if (status!=ImpactView::Ready) return status;
    const u32 camera=data.camera, index=data.index, record=data.record;
    const u32 table=data.table, transitionBits=data.transitionBits;
    const bool quakeMapped=data.quakeMapped;
    VerticalPoseMatch match{};
    const bool vertical = quakeMapped && table == 0x00e4c524 && UseVerticalQuakeView(camera, record, out, match);
    if (vertical || UseUnshakenImpactView(record, index, out)) {
        if (Word(cameraSlot) != camera || Word(renderer + 0x6af0) != lastBatchStamp ||
            Word(camera + transitionOffset) != transitionBits || Word(sp + 0x1c) != record ||
            ((Word(renderer + 0x1bc) >> 1) & 31) != index) {
            if (vertical) RejectVerticalPose(VerticalPoseFailure::Reread, VerticalPoseDetail::ViewportFrame, match);
            return ImpactView::Frame;
        }
        ++(vertical ? impactVerticalShakeTrace : impactShakeTrace).cleanFrames;
        if (vertical && match.mode == 1) ++impactVerticalPoseTrace.alternateFrames;
    }
    return ImpactView::Ready;
}
