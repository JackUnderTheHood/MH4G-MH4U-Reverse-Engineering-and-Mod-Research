#pragma once

struct SiegeDrawTrace {
    u32 contact, source, amount, admittedStamp, firstProjectionStamp, lastProjectionStamp;
    u32 firstVisibleStamp, firstGlyphStamp, firstDrawStamp;
    u32 cameraRefusals, clippedFrames, visibleFrames, backingWaitFrames, armRefusals, glyphBuilds;
    u32 projectionFlags, lastView, clipStamp;
    float point[3], clip[3];
};
static_assert(sizeof(SiegeDrawTrace) == 24 * sizeof(u32), "siege diagnostic layout");
constexpr unsigned SiegeTraceCapacity = 8;
SiegeDrawTrace siegeDrawTrace[SiegeTraceCapacity]{};
unsigned nextSiegeTrace = 0, pendingSiegeTrace = 0;
u64 lastSiegeDeadline = 0;

SiegeDrawTrace *FindPendingSiegeTrace(u32 contact) {
    if (!contact || !pendingSiegeTrace || batchMs >= lastSiegeDeadline) return nullptr;
    for (unsigned i = 0; i < SiegeTraceCapacity; ++i)
        if ((pendingSiegeTrace & (1u << i)) && siegeDrawTrace[i].contact == contact)
            return &siegeDrawTrace[i];
    return nullptr;
}

void AdmitSiegeTrace(const SharedAdapter::DamageEvent &hit, u32 source) {
    if (!source) return;
    if (batchMs >= lastSiegeDeadline) pendingSiegeTrace = 0;
    const unsigned slot = nextSiegeTrace++ % SiegeTraceCapacity;
    pendingSiegeTrace |= 1u << slot;
    lastSiegeDeadline = batchMs + Prototype::LifeMs;
    auto &record = siegeDrawTrace[slot];
    record = {};
    record.contact = hit.contact;
    record.source = source;
    record.amount = hit.amount;
    record.admittedStamp = lastBatchStamp;
    record.point[0] = hit.point.x;
    record.point[1] = hit.point.y;
    record.point[2] = hit.point.z;
}

void TraceSiegeClaim(bool noBacking) {
    if (!pendingSiegeTrace || batchMs >= lastSiegeDeadline) return;
    for (unsigned i = 0; i < timeline.Size(); ++i) {
        if (impactPlacements[i].kind != PlacementKind::World) continue;
        if (auto *trace = FindPendingSiegeTrace(timeline.At(i).hit.contact)) {
            if (noBacking) ++trace->backingWaitFrames;
            else ++trace->armRefusals;
        }
    }
}
