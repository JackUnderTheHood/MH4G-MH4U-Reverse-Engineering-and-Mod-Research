// A fresh generation owns the entire registered allocation. The already queued
// draw uses only the prefix. Leave a fetch margin and a separate cache line.
constexpr unsigned FadeVertexStride = 80, FadeFetchMargin = 4, FadeLevelsMax = 31;

unsigned EvenFadeDrop(unsigned base, unsigned index, unsigned levels) {
    return ((base - 1) * index + levels / 2) / levels;
}

bool CanSealFadeTail() {
    if (timeline.Size() != 1 || impactPlacements[0].kind != PlacementKind::World ||
        (!timeline.At(0).drawn && !SingleDesertHit())) return false;
    // The entrance has settled once both scales have returned to 100.
    const auto pose = WidePose(0);
    return pose.alpha && pose.scaleX == 100 && pose.scaleY == 100;
}

__attribute__((noinline))
void SealFadeTail(u32 renderer, u32 page, u32 stream, u32 index) {
    fadeSealResult = 1;
    if (draftSlot >= PlaybackLimit || !CanSealFadeTail()) return;
    fadeSealResult = 2;
    const auto &entry = timeline.At(0);
    const auto &scene = damageScenes[draftSlot];
    if (page != scene.descriptor[1] || scene.numberCount != 1 || scene.numbers[0] != entry.serial ||
        !stream || index >= 4096 || Word(renderer+0x34) != stream || Word(renderer+0x38) != index+1 ||
        !Mapped(stream+8*index,8,MEMPERM_READ)) return;
    fadeSealResult = 3;
    const unsigned count = scene.glyphEnds[1], baseAlpha = sealedAnimationPoses[draftSlot][0].alpha;
    if (!count || (count & 1) || count > 10 || baseAlpha < 3 || scene.glyphEnds[0] ||
        Word(page+0x3fb0) != count || baseAlpha != WidePose(0).alpha) return;
    fadeSealResult = 4;
    const u32 packet = Word(stream+8*index+4);
    if (!packet || !Mapped(packet,28,MEMPERM_READ) || (Word(packet)>>24) != 0x30 ||
        Word(packet+20) != count || Word(packet+24)) return;
    fadeSealResult = 5;
    const u32 binding = Word(packet+16);
    if (!binding || !Mapped(binding,28,MEMPERM_READ) || Word(binding+4) != FadeVertexStride) return;
    fadeSealResult = 6;
    const u32 wrapper = Word(binding);
    const unsigned bank = wrapper == scene.wrappers[0] ? 0 : 1;
    const u32 payload = scene.payloads[bank];
    const unsigned capacity = DamageDisplay::FrameGlyphCapacity(draftSlot);
    if (!payload || !wrapper || wrapper != scene.wrappers[bank] || !Mapped(wrapper,44,MEMPERM_READ) ||
        Word(wrapper+24) != payload || Word(wrapper+20) != capacity*FadeVertexStride ||
        !Mapped(payload,capacity*FadeVertexStride,MEMPERM_READWRITE) ||
        !NativeFadeTailWritable(draftSlot,renderer,lastBatchStamp)) return;

    fadeSealResult = 7;
    unsigned first = count+FadeFetchMargin;
    first += ((payload+first*FadeVertexStride) & 31u) != 0;
    const unsigned available = (capacity-first)/count;
    if (available < 2) return;
    const unsigned limit = available < FadeLevelsMax ? available : FadeLevelsMax;
    const bool sealedLift = UsesSealedLift(entry);
    const unsigned step = sealedLift ? 0 : (baseAlpha-2)/limit+1;
    const unsigned levels = sealedLift ? std::min(limit, baseAlpha-1) : (baseAlpha-2)/step+1;
    const auto *input = reinterpret_cast<const u32 *>(payload);
    const auto *glyphs = reinterpret_cast<const WideGlyph *>(page+GlyphOffset);
    fadeSealResult = 8;
    for (unsigned i = 0; i < count; ++i) {
        const auto *vertex = input+20*i;
        if (std::memcmp(vertex,glyphs[i].words+4,12) || std::memcmp(vertex+8,glyphs[i].words+16,16)) return;
        for (unsigned j = 8; j < 12; ++j)
            if ((vertex[j]>>24) != baseAlpha) return;
    }
    auto *tail = reinterpret_cast<u32 *>(payload+first*FadeVertexStride);
    for (unsigned i = 0; i < levels; ++i) {
        const unsigned decrement = sealedLift ? EvenFadeDrop(baseAlpha,i+1,levels) : (i+1)*step;
        const unsigned alpha = decrement >= baseAlpha ? 1u : baseAlpha-decrement;
        const float lift = sealedLift ? SealedFadeLift(baseAlpha, alpha) : 0.0f;
        auto *variant = tail+20*count*i;
        std::memcpy(variant,input,FadeVertexStride*count);
        for (unsigned j = 0; j < count; ++j) {
            if (sealedLift) {
                auto *height = variant + 20*j + 1;
                float y;
                std::memcpy(&y, height, sizeof(y));
                y += lift;
                std::memcpy(height, &y, sizeof(y));
            }
            for (unsigned k = 8; k < 12; ++k) {
                auto &color = variant[20*j+k];
                color = (color & 0xffffffu) | (alpha << 24);
            }
        }
    }
    fadeSealResult = 9;
    if (R_FAILED(svcFlushProcessDataCache(Process::GetHandle(), reinterpret_cast<u32>(tail),
                                         FadeVertexStride*count*levels)) ||
        !NativeFadeTailWritable(draftSlot,renderer,lastBatchStamp)) return;
    fadeSealResult = 10;
    fadeTails[draftSlot] = {payload, wrapper, static_cast<u16>(first), static_cast<u8>(step), static_cast<u8>(levels)};
}

unsigned FadeTailTarget(const DamageScene &scene) {
    constexpr unsigned missing = DamageDisplay::BurstTimeline::Capacity;
    if (scene.numberCount!=1) return missing;
    unsigned cursor = 0;
    const unsigned index = timeline.Find(scene.numbers[0],cursor);
    if (index==missing || !timeline.At(index).drawn) return missing;
    return timeline.Size()==1 || DesertHunterHit(index) ? index : missing;
}

unsigned FadeTailRange(const DamageScene &scene, unsigned first, unsigned end, unsigned &start, unsigned advance = 0) {
    const auto &tail = fadeTails[shownSlot];
    if (!tail.levels || first || !end || end != scene.glyphEnds[1]) return 0;
    const unsigned target = FadeTailTarget(scene);
    if (target==DamageDisplay::BurstTimeline::Capacity) return 0;
    const auto &sealed = sealedAnimationPoses[shownSlot][0];
    const auto current = WidePose(target);
    if (sealed.scaleX != current.scaleX || sealed.scaleY != current.scaleY || !current.alpha || current.alpha >= sealed.alpha)
        return 0;
    const unsigned desiredDrop = sealed.alpha-current.alpha;
    unsigned index = current.alpha == 1 ? tail.levels : tail.step ? desiredDrop/tail.step :
        (desiredDrop*tail.levels+(sealed.alpha-1)/2)/(sealed.alpha-1);
    if (!index) index = 1;
    index += advance;
    if (index > tail.levels) return 0;
    start = tail.first+(index-1)*end;
    const unsigned decrement = tail.step ? index*tail.step : EvenFadeDrop(sealed.alpha,index,tail.levels);
    return decrement >= sealed.alpha ? 1 : sealed.alpha-decrement;
}

namespace {
void PrepareFadeSubmit(unsigned slot, u32 renderer, u32 scratch) {
    auto *range = reinterpret_cast<u32 *>(scratch)+7;
    const unsigned first = range[0], count = range[1];
    unsigned start = first;
    const unsigned alpha = FadeTailRange(damageScenes[slot],first,first+count,start,fadeVariantAdvance);
    if (!alpha) return;
    // ACE82C uses +1d4 for the vertex record. If +180 is dirty, 5CE4D0 copies
    // the staged record at +16c into a new packet before ACE82C reads +1d4.
    const auto &tail = fadeTails[slot];
    const bool staged = Word(renderer+0x180) != 0;
    const u32 binding = staged ? renderer+0x16c : Word(renderer+0x1d4);
    const unsigned capacity = DamageDisplay::FrameGlyphCapacity(slot);
    if ((Word(renderer+0x4c)&0x40) || !binding || !Mapped(binding,28,MEMPERM_READ) ||
        Word(binding) != tail.wrapper || Word(binding+4) != FadeVertexStride ||
        Word(tail.wrapper+24) != tail.payload || start > capacity || count > capacity-start) {
        // The ordinary range already passed the native backing checks.
        ++fadeBindingTrace[1];
        fadeBindingTrace[2] = staged ? 3 : 4;
        return;
    }
    range[0] = start;
    fadeReplayAlpha = alpha;
    fadeReplayLift = tail.step ? 0.0f : SealedFadeLift(sealedAnimationPoses[slot][0].alpha,alpha);
    fadeReplayRange = start | ((start+count) << 16);
    ++fadeBindingTrace[0];
    fadeBindingTrace[2] = staged ? 1 : 2;
}
}

namespace {
enum BurstGate : u32 {
    BurstNoTail=1, BurstProjection, BurstSelected, BurstRange, BurstBinding, BurstPose, BurstPrefix,
    BurstNoFade, BurstOwner, BurstPrevious, BurstMaterial, BurstNodes, BurstSaved, BurstQueue,
    BurstRecheck, BurstFlush, BurstWritable, BurstSubmit, BurstReturned, BurstSingleRemaining
};

struct BurstFadeTail {
    u32 payload, wrapper, generation;
    unsigned first, lastWrite;
};
BurstFadeTail burstFadeTails[PlaybackLimit]{};
bool requireBurstFade;

// Capture the unused range while the fresh claim still owns the entire allocation.
__attribute__((noinline))
void SeedBurstFadeTail(u32 renderer, u32 page, u32 stream, u32 index) {
    const auto &scene = damageScenes[draftSlot];
    unsigned phials = 0;
    for (unsigned i = 0; i < scene.numberCount; ++i)
        phials += timeline.At(i).hit.style == SharedAdapter::DamageStyle::ShellOrPhial &&
                  scene.glyphEnds[i] != scene.glyphEnds[i+1];
    if (phials < 2 || draftSlot < 2 || draftSlot > 4 ||
        scene.descriptor[1] != page || !stream || index >= 4096 ||
        Word(renderer+0x34) != stream || Word(renderer+0x38) != index+1 ||
        !Mapped(stream+8*index,8,MEMPERM_READ)) return;
    const unsigned end = scene.glyphEnds[scene.numberCount];
    const u32 packet = Word(stream+8*index+4);
    if (!packet || !Mapped(packet,28,MEMPERM_READ) || (Word(packet)>>24) != 0x30 ||
        Word(packet+20) != end || Word(packet+24) || Word(page+0x3fb0) != end) return;
    const u32 binding = Word(packet+16);
    if (!binding || !Mapped(binding,28,MEMPERM_READ) || Word(binding+4) != FadeVertexStride) return;
    const u32 wrapper = Word(binding);
    if (!wrapper || (wrapper != scene.wrappers[0] && wrapper != scene.wrappers[1]) ||
        !Mapped(wrapper,44,MEMPERM_READ)) return;
    const u32 payload = scene.payloads[wrapper == scene.wrappers[0] ? 0 : 1];
    unsigned first = end+FadeFetchMargin;
    first += ((payload+first*FadeVertexStride)&31u) != 0;
    const unsigned capacity = DamageDisplay::FrameGlyphCapacity(draftSlot);
    if (!payload || Word(wrapper+24) != payload || Word(wrapper+20) != capacity*FadeVertexStride ||
        first > capacity || end > capacity-first) return;
    u32 generation;
    if (!NativeBurstTailSeed(draftSlot,renderer,lastBatchStamp,generation)) return;
    burstFadeTails[draftSlot] = {payload,wrapper,generation,first,0};
}

__attribute__((noinline))
bool PrepareBurstFadeSubmit(unsigned slot, u32 renderer, u32 scratch) {
    const auto deny = [](u32 gate) {
        NativeBurstTraceGate(lastBatchStamp,gate);
        return false;
    };
    auto &tail = burstFadeTails[slot];
    const auto &scene = damageScenes[slot];
    const unsigned capacity = DamageDisplay::FrameGlyphCapacity(slot);
    const u32 page = scene.descriptor[1];
    auto *range = reinterpret_cast<u32 *>(scratch)+7;
    ShownFrame frame;
    MatchShown(scene,frame,impactPlacements,omittedReplayGlyphs);
    if (!tail.payload || frame.gap || frame.first != range[0] || frame.end != frame.first+range[1] ||
        frame.first >= frame.end || frame.end > scene.glyphEnds[scene.numberCount] ||
        tail.first > capacity || range[1] > capacity-tail.first) return deny(BurstRange);
    const bool staged = Word(renderer+0x180) != 0;
    const u32 binding = staged ? renderer+0x16c : Word(renderer+0x1d4);
    if ((Word(renderer+0x4c)&0x40) || !binding || !Mapped(binding,28,MEMPERM_READ) ||
        Word(binding) != tail.wrapper || Word(binding+4) != FadeVertexStride ||
        !Mapped(tail.wrapper,44,MEMPERM_READ) || Word(tail.wrapper+24) != tail.payload ||
        Word(tail.wrapper+20) != capacity*FadeVertexStride ||
        !Mapped(tail.payload,capacity*FadeVertexStride,MEMPERM_READWRITE)) return deny(BurstBinding);

    const auto *input = reinterpret_cast<const u32 *>(tail.payload);
    const auto *glyphs = reinterpret_cast<const WideGlyph *>(page+GlyphOffset);
    unsigned phials = 0;
    bool fading = false;
    for (unsigned i = 0; i < scene.numberCount; ++i) {
        const unsigned first = scene.glyphEnds[i], last = scene.glyphEnds[i+1];
        if (first == last || first < frame.first || last > frame.end) continue;
        const unsigned index = frame.indices[i];
        if (index == DamageDisplay::BurstTimeline::Capacity || !timeline.At(index).drawn) return deny(BurstPose);
        const auto &sealed = sealedAnimationPoses[slot][i];
        const auto current = WidePose(index);
        if (!sealed.alpha || !current.alpha || current.alpha > sealed.alpha || current.y > sealed.y ||
            current.scaleX != sealed.scaleX || current.scaleY != sealed.scaleY) return deny(BurstPose);
        fading |= current.alpha < sealed.alpha;
        phials += timeline.At(index).hit.style == SharedAdapter::DamageStyle::ShellOrPhial;
        for (unsigned j = first; j < last; ++j) {
            const auto *vertex = input+20*j;
            if (std::memcmp(vertex,glyphs[j].words+4,12) || std::memcmp(vertex+8,glyphs[j].words+16,16))
                return deny(BurstPrefix);
        }
    }
    if (phials < 2 || !fading) return deny(BurstNoFade);
    const unsigned offset = tail.first*FadeVertexStride, bytes = range[1]*FadeVertexStride;
    if (!NativeBurstTailWritable(slot,renderer,lastBatchStamp,tail.generation,tail.lastWrite,tail.payload,offset,bytes))
        return false;

    auto *output = reinterpret_cast<u32 *>(tail.payload+tail.first*FadeVertexStride);
    std::memcpy(output,input+20*frame.first,bytes);
    for (unsigned i = 0; i < scene.numberCount; ++i) {
        const unsigned first = scene.glyphEnds[i], last = scene.glyphEnds[i+1];
        if (first == last || first < frame.first || last > frame.end) continue;
        const unsigned index = frame.indices[i];
        const auto pose = WidePose(index);
        const float lift = sealedAnimationPoses[slot][i].y-pose.y;
        for (unsigned j = first; j < last; ++j) {
            auto *vertex = output+20*(j-frame.first);
            float y;
            std::memcpy(&y,vertex+1,sizeof(y));
            y += lift;
            std::memcpy(vertex+1,&y,sizeof(y));
            for (unsigned corner = 8; corner < 12; ++corner)
                vertex[corner] = (vertex[corner]&0xffffffu) | (u32(pose.alpha)<<24);
        }
    }
    if (R_FAILED(svcFlushProcessDataCache(Process::GetHandle(),reinterpret_cast<u32>(output),bytes)))
        return deny(BurstFlush);
    if (!NativeBurstTailWritable(slot,renderer,lastBatchStamp,tail.generation,tail.lastWrite,tail.payload,offset,bytes))
        return false;
    // Treat a later failure to publish as an ambiguous reference until a guarded completion.
    tail.lastWrite = lastBatchStamp;
    range[0] = tail.first;
    NativeBurstTraceGate(lastBatchStamp,BurstSubmit);
    return true;
}

}
