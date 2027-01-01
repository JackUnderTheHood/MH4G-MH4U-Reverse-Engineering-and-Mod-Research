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
constexpr u32 PalicoImpactSource = 4, PalicoBombImpactSource = 5;
u32 impactLastSource = 0, impactPalicoFirstDraws = 0;
Placement impactPlacements[DamageDisplay::BurstTimeline::Capacity]{};
Placement shownPlacements[DamageDisplay::BurstTimeline::Capacity]{};

#include "siege_draw_trace.hpp"
#include "impact_shake.hpp"
#include "impact_vertical_pose.hpp"

ImpactView ReadImpactCamera(u32 sp, u32 renderer, ImpactCamera &out) {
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
    impactTrace.cameraStamp = lastBatchStamp;
    impactTrace.transitionBits = transitionBits;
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
    impactTrace.cameraInput = out;
    if (!out.OrdinaryPerspective()) return ImpactView::Matrix;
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

bool PlaceImpactFrame(u32 sp, u32 renderer, bool &continued, bool &worldVisible, bool &clipped) {
    ImpactCamera camera;
    ImpactView view = ImpactView::Unused;
    bool anyVisible = false;
    continued = worldVisible = clipped = false;
    for (unsigned i = 0; i < timeline.Size(); ++i) {
        const auto &entry = timeline.At(i);
        auto &place = impactPlacements[i];
        place = {0, 0, PlacementKind::Hidden};
        if (entry.end && entry.end <= batchMs) continue;
        if (!entry.hit.point.valid) {
            place.kind = PlacementKind::Fixed;
        } else {
            if (view == ImpactView::Unused) view = ReadImpactCamera(sp, renderer, camera);
            auto *trace = entry.drawn ? nullptr : FindPendingSiegeTrace(entry.hit.contact);
            DamageDisplay::ImpactClip sample;
            if (view == ImpactView::Ready) {
                place = camera.Project(entry.hit.point, trace ? &sample : nullptr);
                clipped |= place.kind == PlacementKind::Hidden;
            }
            if (trace) {
                if (!trace->lastProjectionStamp) trace->firstProjectionStamp = lastBatchStamp;
                trace->lastProjectionStamp = lastBatchStamp;
                trace->lastView = static_cast<u32>(view);
                if (view != ImpactView::Ready) ++trace->cameraRefusals;
                else {
                    trace->clipStamp = lastBatchStamp;
                    trace->clip[0] = sample.x;
                    trace->clip[1] = sample.y;
                    trace->clip[2] = sample.w;
                    trace->projectionFlags |= sample.flags;
                    if (place.kind == PlacementKind::Hidden) ++trace->clippedFrames;
                    else if (!trace->visibleFrames++) trace->firstVisibleStamp = lastBatchStamp;
                }
            }
        }
        if (place.kind == PlacementKind::Hidden) continue;
        anyVisible = true;
        worldVisible |= place.kind == PlacementKind::World;
        continued |= entry.drawn;
    }
    if (view != ImpactView::Unused) {
        impactTrace.view = view;
        if (view != ImpactView::Ready) ++impactTrace.unavailableFrames;
    }
    if (clipped) ++impactTrace.clippedFrames;
    return anyVisible;
}

enum class ReplayRejection : u32 { None, NoGlyphs, PlacementKind, PoseAge, WorldDrift };
u32 replayRejections[4]{};
constexpr u64 MaxReplayAgeMs = 64;

ReplayRejection CheckImpactReplay(const DamageScene &scene, const ShownFrame &frame, bool &nearby) {
    constexpr float MaxDriftPixels = 3.0f;
    nearby = false;
    if (!frame.end || frame.gap) return ReplayRejection::NoGlyphs;
    for (unsigned i = 0; i < scene.numberCount; ++i) {
        const unsigned index = frame.indices[i];
        if (index == DamageDisplay::BurstTimeline::Capacity) continue;
        const auto &previous = shownPlacements[i];
        const auto &current = impactPlacements[index];
        if (previous.kind == PlacementKind::Hidden || previous.SameAs(current)) continue;
        // Keep the sealed page visible briefly while a new placement is prepared.
        if (previous.kind != PlacementKind::World || current.kind != PlacementKind::World)
            return ReplayRejection::PlacementKind;
        if (batchMs - shownBatchMs > MaxReplayAgeMs) return ReplayRejection::PoseAge;
        const float dx = current.x - previous.x, dy = current.y - previous.y;
        if (!(dx * dx + dy * dy <= MaxDriftPixels * MaxDriftPixels)) return ReplayRejection::WorldDrift;
        nearby = true;
    }
    return ReplayRejection::None;
}

void RecordImpactDraw(const SharedAdapter::DamageEvent &hit, unsigned index) {
    const auto &place = impactPlacements[index];
    if (place.kind != PlacementKind::World) return;
    if (auto *trace = FindPendingSiegeTrace(hit.contact)) {
        trace->firstDrawStamp = lastBatchStamp;
        pendingSiegeTrace &= ~(1u << (trace - siegeDrawTrace));
    }
    ++impactTrace.projectedFirstDraws;
    impactTrace.lastContact = hit.contact;
    impactLastSource = hit.style == SharedAdapter::DamageStyle::FixedGold ? 0 : static_cast<u32>(hit.style);
    if (hit.palico) impactLastSource = hit.palicoBomb ? PalicoBombImpactSource : PalicoImpactSource;
    impactPalicoFirstDraws += hit.palico;
    impactTrace.lastX = hit.point.x;
    impactTrace.lastY = hit.point.y;
    impactTrace.lastZ = hit.point.z;
    impactTrace.lastScreenX = 200.0f - place.x;
    impactTrace.lastScreenY = 120.0f - place.y;
}
