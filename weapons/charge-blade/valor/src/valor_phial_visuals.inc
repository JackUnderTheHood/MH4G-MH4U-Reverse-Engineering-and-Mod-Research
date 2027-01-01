// Reuse the local MH4G W14 shells and their contact positions. The hit service is never replaced.
constexpr char valorPhialMarker[] = "effect\\efl\\wp\\gaxe\\valor_blast";
constexpr char valorPhialShock[] = "effect\\efl\\wp\\gaxe\\valor_shock";
constexpr char valorPhialColumn[] = "effect\\efl\\wp\\gaxe\\valor_phial";
constexpr u32 phialFxSites[] = {0x00c607c0, 0x00c61180, 0x00c605cc, 0x00c3a754};
constexpr u32 phialFxWords[] = {0xebfe3786, 0xebfe34fa, 0xebfe37e7, 0xebfecf85};
Hook phialFxHooks[4];

struct PhialMarker {
    Actor actor;
    SheatheCueOwner owner;
    u32 shell, epoch;
    float left;
    bool suppressed;
};
PhialMarker phialMarkers[8]{};

// Skip later stock flashes only after a successful first effect or an explicit empty source slot.
struct BurstSequence {
    Actor actor;
    u32 shell, epoch;
    u8 type, next;
    float left;
};
BurstSequence burstSequences[8]{};

// These two masks share the same game-thread lifetime as the fixed pools.
// Index 0 is the high bit so CLZ visits owners in native creation-slot order.
// They never contain an effect pointer, a shell address or a cached pose.
u32 liveMarkers{}, liveSequences{};
u32 MarkerBit(const PhialMarker& marker) {
    return 0x80000000u >> (&marker - phialMarkers);
}
u32 SequenceBit(const BurstSequence& sequence) {
    return 0x80000000u >> (&sequence - burstSequences);
}
void ForgetSequence(BurstSequence& seq) {
    liveSequences &= ~SequenceBit(seq);
    seq = {};
}
void ForgetMarker(PhialMarker& marker) {
    liveMarkers &= ~MarkerBit(marker);
    marker = {};
}

bool RepeatedBurst(const Actor& actor, u32 shell, u8 type, u8 first, u8 remaining) {
    for (u32 bits = liveSequences; bits;) {
        const u32 index = __builtin_clz(bits);
        bits &= ~(0x80000000u >> index);
        auto& seq = burstSequences[index];
        if (seq.shell != shell) continue;
        if (remaining == first || remaining != seq.next || !Same(seq.actor, actor) || type != seq.type ||
            seq.epoch != valorEpoch.load(std::memory_order_acquire)) {
            ForgetSequence(seq);
            return false;
        }
        if (--seq.next == 0) ForgetSequence(seq);
        return true;
    }
    return false;
}

void RecordBurst(const Actor& actor, u32 shell, u8 type, u8 count) {
    if (count <= 1) return;
    for (auto& seq : burstSequences) {
        if (seq.shell) continue;
        seq = {actor, shell, valorEpoch.load(std::memory_order_acquire), type, u8(count - 1), 96.0f};
        liveSequences |= SequenceBit(seq);
        return;
    }
}

void CloseMarker(PhialMarker& marker) {
    StopSheatheCue(marker.owner);
    ForgetMarker(marker);
}

void TickPhialMarkers(u32 player) {
    if (!(liveMarkers | liveSequences) || !player || player != Field(localPlayer)) return;
    const float step = Field<float>(player + 0x14);
    for (u32 bits = liveSequences; bits;) {
        const u32 index = __builtin_clz(bits);
        bits &= ~(0x80000000u >> index);
        auto& seq = burstSequences[index];
        if (step > 0.0f) seq.left -= step;
        if (seq.left <= 0.0f || seq.actor.player != player || seq.epoch != valorEpoch.load(std::memory_order_acquire))
            ForgetSequence(seq);
    }
    for (u32 bits = liveMarkers; bits;) {
        const u32 index = __builtin_clz(bits);
        bits &= ~(0x80000000u >> index);
        auto& slot = phialMarkers[index];
        if (!slot.suppressed && !OwnsSheatheCue(slot.owner)) {
            ForgetMarker(slot);
            continue;
        }
        if (step > 0.0f) slot.left -= step;
        // Only inspect the registered effect. A target can be freed before the detonation callback.
        if ((!slot.suppressed && Field(slot.owner.effect + 0x30) != slot.shell) || slot.left <= 0.0f ||
            !enabled.load(std::memory_order_acquire) || slot.epoch != valorEpoch.load(std::memory_order_acquire) ||
            !Same(slot.actor, Blade(player)) || Field<s16>(slot.actor.body + health) <= 0)
            CloseMarker(slot);
    }
}

PhialMarker* MarkerFor(u32 shell, bool create) {
    if (!create && !liveMarkers) return nullptr;
    PhialMarker* empty = nullptr;
    for (auto& slot : phialMarkers) {
        if (slot.shell == shell) return &slot;
        if (!slot.shell && !empty) empty = &slot;
    }
    return create ? empty : nullptr;
}

// W14_003 has four sizes. Both MH4G six-entry timing tables only reach sizes 2 and 3.
// These share an emitter mask but use different scales.
u32 ColumnFamily(u32 shell, u8 type) {
    if (type == 5) return 0;
    if (Field(shell + 0x284)) return 1;
    switch (Field(shell + 0x280)) {
        case 0x10: return 2;   // Fire
        case 0x20: return 3;   // Water
        case 0x40: return 4;   // Thunder
        case 0x200: return 5;  // Ice
        case 0x80: return 6;   // Dragon
        default: return 1;     // Element suppressed
    }
}

u32 SubmitPhialFx(u32 particles, ParticleRequest& request, const char* path, u32 mask, float scale,
                  bool attached, u32 origin = 0, u32 column = 0) {
    // World requests end at +58. Only linked markers carry the extended attachment payload.
    ParticleRequest converted{};
    __builtin_memcpy(&converted, &request, attached ? sizeof(converted) : 0x58);
    converted.category = 0x10;
    converted.index = valorEffectIndex;
    converted.variant = mask;
    for (u32 i = 0; i < 3; ++i) {
        converted.scale[i] = scale;
        if (origin) converted.localOffset[i] = Field<float>(origin + i * 4);
    }
    if (column) {
        // 51540C transforms 270 by launch pitch and yaw. C61640 already added 200 in yaw.
        // 515680 passes the fixed position. Preserve C60580's RNG consumption and native hit sites.
        const auto pitch = u32(Field<u16>(column + 0x110));
        const auto yaw = u32(Field<u16>(column + 0x114));
        const float forward = 270.0f * Native<0x00555290, float>(pitch) - 200.0f;
        converted.localOffset[0] = Field<float>(column + 0x100) + Native<0x005552c8, float>(yaw) * forward;
        converted.localOffset[1] = Field<float>(column + 0x104) - Native<0x005552c8, float>(pitch) * 270.0f;
        converted.localOffset[2] = Field<float>(column + 0x108) + Native<0x00555290, float>(yaw) * forward;
        __builtin_memset(converted.transformEnd + 4, 0, 12);
    }
    valorEffectPath.store(path, std::memory_order_relaxed);
    valorEffectRequest.store(u32(&converted), std::memory_order_release);
    const auto owner = attached ? Native<0x00bee5e0, u32>(particles, &converted)
                                : Native<0x00bee570, u32>(particles, &converted);
    valorEffectRequest.store(0, std::memory_order_release);
    if (!Heap(owner) || Field(owner) != 0x00e4cb28) return 0;
    if (!(Field(owner + 0x118) & 0x01000000) || !Field(owner + 0x1f0)) {
        RetireSheatheCue(owner);
        return 0;
    }
    return owner;
}

extern "C" __attribute__((used, noinline))
void ValorPhialFxPolicy(SharedAdapter::ReplayFrame* frame, unsigned which) {
    frame->lr = phialFxSites[which] + 4;
    frame->next = which ? 0x00bee570 : 0x00bee5e0;
    // C605CC is the native super discharge burst. Keep all positions and variants.
    if (which == 2) return;
    const u32 shell = frame->r[4], manager = frame->r[0];
    if (!Heap(shell) || !Heap(manager) || manager != Field(0x01037c24) ||
        Field(shell) != (which == 3 ? 0x00e4cdd8u : 0x00e4d8c8u)) return;
    const auto type = Field<u8>(shell + 0xfd);
    if ((which == 3 && (type < 0xde || type > 0xe4)) || (which != 3 && type > 5)) return;
    const auto actor = Blade(Field(shell + 0x134));
    bool suppressed = false;
    if (which == 1 && type <= 3) {
        auto* marker = MarkerFor(shell, false);
        if (marker) {
            suppressed = marker->suppressed && Same(marker->actor, actor) &&
                         marker->epoch == valorEpoch.load(std::memory_order_acquire);
            CloseMarker(*marker);
        }
    }
    if (!enabled.load(std::memory_order_acquire)) return;
    if (!actor.player) return;
    auto& request = *reinterpret_cast<ParticleRequest*>(frame->r[1]);
    if (request.category != 0x10) return;
    u32 effect = 0;
    if (which == 3) {
        // The short guard / thrust burst is a distinct shell with no pre-detonation marker.
        if (request.index != (type == 0xde ? 5 : 8)) return;
        if (type == 0xe4) {
            // CA92D4 selects E4 for disabled elements. XX short shell slot 6 has no effect list.
            frame->r[0] = 0;
            frame->next = frame->lr;
            return;
        }
        effect = SubmitPhialFx(manager, request, valorPhialShock, type == 0xde ? 1u : 2u, 0.55f, false);
    } else if (which == 2) {
        if ((type != 4 && type != 5) || request.index != 0x1b) return;
        const auto count = Field<u8>(shell + 0x295);
        const auto remaining = Field<u8>(shell + 0x26e);
        if (!count || count > 6 || !remaining || remaining > count) return;
        if (RepeatedBurst(actor, shell, type, count, remaining)) {
            // MHXX creates one column per super discharge. Keep every native hit and sound.
            frame->r[0] = 0;
            frame->next = frame->lr;
            return;
        }
        if (remaining != count) return;
        if (type == 4 && Field(shell + 0x278) == 0x80000000 &&
            (request.variant == 0x40000000 || request.variant == 0x80000000)) {
            // C60900 records a blocked element in the shell. Keep the entire column silent.
            RecordBurst(actor, shell, type, count);
            frame->r[0] = 0;
            frame->next = frame->lr;
            return;
        }
        const auto family = ColumnFamily(shell, type);
        const unsigned size = count >= 4 ? 2 : 3;
        const u32 mask = 1u << (family ? 10 + (family-1) * 3 : 0);
        constexpr float scales[] = {0.6f, 0.5f, 0.4f, 0.3f};
        effect = SubmitPhialFx(manager, request, valorPhialColumn, mask, scales[size], false, 0, shell);
        if (effect) RecordBurst(actor, shell, type, count);
    } else if (type <= 3) {
        // MH4G alternates element / impact. XX alternates impact / element.
        const u32 mask = (type & 1) ? 1u : 2u;
        if (!which) {
            if (request.index != 1 || request.parent != shell) return;
            auto* marker = MarkerFor(shell, true);
            if (!marker) return;
            if (marker->shell) CloseMarker(*marker);
            if (!(type & 1) && (Field(actor.weapon + 0x1f8) & 0x300)) {
                // C607C4 tests only success and then overwrites r0. A failure would cancel the hit.
                // Remember the launch status even if the ailment expires before the delayed hit.
                *marker = {actor, {}, shell, valorEpoch.load(std::memory_order_acquire), 48.0f, true};
                liveMarkers |= MarkerBit(*marker);
                frame->r[0] = 1;
                frame->next = frame->lr;
                return;
            }
            effect = SubmitPhialFx(manager, request, valorPhialMarker, mask, 0.5f, true);
            auto owner = TrackValorStateCue(effect, shell);
            if (effect && (!owner.effect || !OwnsSheatheCue(owner))) {
                RetireSheatheCue(effect);
                return;
            }
            if (!effect) return;
            // The two original marker delays are 40 and 2. The expiry only guards an aborted shell.
            *marker = {actor, owner, shell, valorEpoch.load(std::memory_order_acquire), 48.0f, false};
            liveMarkers |= MarkerBit(*marker);
        } else {
            constexpr u16 expected[] = {7, 2, 8, 5};
            if (request.index != expected[type]) return;
            const auto remaining = Field<u8>(shell + 0x26e);
            if (type >= 2 && RepeatedBurst(actor, shell, type, 3, remaining)) {
                // XX state 2 repeats hit processing only. Its first shock continues across all three hits.
                frame->r[0] = 0;
                frame->next = frame->lr;
                return;
            }
            if (type >= 2 && remaining != 3) return;
            if (suppressed && !(type & 1)) {
                if (type >= 2) RecordBurst(actor, shell, type, 3);
                frame->r[0] = 0;
                frame->next = frame->lr;
                return;
            }
            effect = SubmitPhialFx(manager, request, valorPhialShock, type >= 2 ? mask << 10 : mask,
                                   type >= 2 ? 0.5f : 0.55f, false, shell + 0x100);
            if (effect && type >= 2) RecordBurst(actor, shell, type, 3);
        }
    }
    if (effect) {
        frame->r[0] = effect;
        frame->next = frame->lr;
    }
}
FRAME_REPLAY(ValorPhialFx0Replay, 0, ValorPhialFxPolicy)
FRAME_REPLAY(ValorPhialFx1Replay, 1, ValorPhialFxPolicy)
FRAME_REPLAY(ValorPhialFx2Replay, 2, ValorPhialFxPolicy)
FRAME_REPLAY(ValorPhialFx3Replay, 3, ValorPhialFxPolicy)

bool PhialFxReady() {
    for (unsigned i = 0; i < 4; ++i)
        if (!SharedAdapter::NativeWord(phialFxSites[i], phialFxWords[i])) return false;
    return true;
}
bool AttachPhialFx() {
    const u32 replay[] = {u32(&ValorPhialFx0Replay), u32(&ValorPhialFx1Replay),
                          u32(&ValorPhialFx2Replay), u32(&ValorPhialFx3Replay)};
    for (unsigned i = 0; i < 4; ++i)
        if (!SharedAdapter::AttachReplay(phialFxHooks[i], phialFxSites[i], phialFxWords[i], replay[i]))
            return false;
    return true;
}
