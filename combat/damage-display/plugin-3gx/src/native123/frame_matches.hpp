#pragma once

struct ShownFrame {
    u8 indices[DamageDisplay::BurstTimeline::Capacity];
    u16 first, end;
    unsigned matched;
    bool gap;
};

void MatchShown(const DamageScene &scene, ShownFrame &frame, const DamageDisplay::Placement *view = nullptr, u64 omitted = 0) {
    frame = {};
    if (scene.numberCount > DamageDisplay::BurstTimeline::Capacity) return;
    unsigned cursor = 0;
    for (unsigned i = 0; i < scene.numberCount; ++i) {
        unsigned index = timeline.Find(scene.numbers[i],cursor);
        if (view && index != DamageDisplay::BurstTimeline::Capacity &&
            (view[index].kind == DamageDisplay::PlacementKind::Hidden || (omitted & (u64(1) << i)))) index = DamageDisplay::BurstTimeline::Capacity;
        frame.indices[i] = index;
        if (index == DamageDisplay::BurstTimeline::Capacity) continue;
        ++frame.matched;
        const u16 first = scene.glyphEnds[i], end = scene.glyphEnds[i+1];
        if (first == end) continue;
        if (frame.end) frame.gap |= frame.end != first;
        else frame.first = first;
        frame.end = end;
    }
}
