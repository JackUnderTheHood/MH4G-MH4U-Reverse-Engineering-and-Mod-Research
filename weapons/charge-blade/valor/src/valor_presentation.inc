constexpr u32 valorEffectSite = 0x00bed3b8;
constexpr u32 valorEffectUnregisterSite = 0x00c2ec90, valorEffectUnregisterWord = 0xebfef9b5;
constexpr u32 valorSweepSite = 0x003870d8, valorSweepWord = 0xeb21a458;
constexpr u32 sheatheMorphFlashSite = 0x00ca8afc, sheatheMorphFlashWord = 0xebfd1747;
constexpr u32 slideSurfaceSite = 0x00387168, slideSurfaceWord = 0xeb21a1b8;
constexpr u16 valorEffectIndex = 0x1d;
constexpr u32 swordModel = 0x5bf8, shieldModel = 0x6cf0, weaponModelVtable = 0x00e3f33c;
constexpr char valorActivationEffect[] = "effect\\efl\\wp\\gaxe\\valor_activation";
constexpr char valorWeaponEffect[] = "effect\\efl\\wp\\gaxe\\valor_weapon";
constexpr char valorEndEffect[] = "effect\\efl\\wp\\gaxe\\valor_end";
constexpr char valorSheatheCue[] = "effect\\efl\\qe\\valor_sheathe";
constexpr char valorSheatheLayeredCue[] = "effect\\efl\\qe\\valor_sheathe_layered";
constexpr char valorSheatheChargeCue[] = "effect\\efl\\wp\\gaxe\\valor_sheathe_charge";
constexpr char valorSheatheBurst[] = "effect\\efl\\qe\\valor_sheathe_burst";
constexpr char valorSheatheSweep[] = "effect\\efl\\wp\\gaxe\\valor_sheathe_sweep";
constexpr char valorSheatheAttack[] = "effect\\efl\\wp\\gaxe\\valor_sheathe_attack";
constexpr char valorSlideStartDust[] = "effect\\efl\\qe\\valor_slide_start_dust";
constexpr char valorSlideEndDust[] = "effect\\efl\\qe\\valor_slide_end_dust";

Hook valorEffectUnregisterHook, valorSweepHook, slideSurfaceHook, sheatheMorphFlashHook;
// Only the game thread publishes a request. The effect hook can run on other threads.
bool InterceptAxeFlash(const ParticleRequest&);
void SawAffinity(SharedAdapter::ReplayFrame* frame);
std::atomic<u32> valorEffectRequest{0};
std::atomic<const char*> valorEffectPath{nullptr};
std::atomic<u32> valorHud{0};
std::atomic<u32> valorHudOwner{0};
// Only the blue half publishes an owner. Never set either Valor meter flag.
std::atomic<u32> hybridTintOwner{0};
bool MixedRed(const Actor& actor);

u32 SubmitPrivateValorEffect(u32 particles, ParticleRequest& request, const char* path, bool world = false) {
    request.category = 0x10;
    request.index = valorEffectIndex;
    valorEffectPath.store(path, std::memory_order_relaxed);
    valorEffectRequest.store(u32(&request), std::memory_order_release);
    const u32 effect = world ? Native<0x00bee570, u32>(particles, &request)
                             : Native<0x00bee820, u32>(particles, &request);
    valorEffectRequest.store(0, std::memory_order_release);
    return effect;
}

u32 SubmitValorEffect(u32 parent, bool model, const char* path) {
    const u32 particles = Field(0x01037c24);
    if (!Heap(particles)) return 0;
    ParticleRequest request{};
    Native<0x00bf2ed4>(&request);
    request.flags = 1;
    request.variant = 1;
    for (auto& axis : request.scale) axis = model ? 1.0f : 0.8f;
    request.selector = model ? 0 : 1;
    request.parent = parent;
    request.tail[0] = model ? 0 : 1;
    return SubmitPrivateValorEffect(particles, request, path);
}

u32 SubmitSheatheCue(u32 player, const char* path, u32 variant, float height, float scale,
                     u32 flags = 0x6001, u8 joint = 2, u8 selector = 1) {
    const u32 particles = Field(0x01037c24);
    if (!Heap(particles)) return 0;
    ParticleRequest request{};
    Native<0x00bf29d8>(&request);
    request.flags = flags;
    request.variant = variant;
    request.localOffset[1] = height;
    for (auto& axis : request.scale) axis = scale;
    request.selector = selector;
    request.parameters[0] = 1;
    request.parent = player;
    request.tail[0] = joint;
    return SubmitPrivateValorEffect(particles, request, path);
}

constexpr u32 sheatheTransformUpdate = 0x8000u;

struct SheatheCueOwner {
    u32 manager, effect, index, serial;
    bool fading;
    bool ownsTransformUpdate;
    bool stoppedAttackEmitters;
    bool worldHeight;
};

SheatheCueOwner TrackValorStateCue(u32 effect, u32 parent) {
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager) || !Heap(effect) || Field(effect) != 0x00e4cb28 ||
        Field(effect + 0x30) != parent) return {};
    return {manager, effect, Field(effect + 0x214), Field(effect + 0x1e8), false, false, false, false};
}

void RetireSheatheCue(u32 effect, bool emissionStopped = false) {
    // Close the native draw gate before retiring any queued generators.
    Field(effect + 0xf0) |= 0x80000u;
    Native<0x00c2cd2c>(effect, 0.0f);
    if (!emissionStopped) Native<0x00c2cf0c>(effect, 0u);
    Native<0x00c2bfdc>(effect);
    for (u32 generator = Field(effect + 0x1f0); generator; generator = Field(generator + 8)) {
        const u32 type = Field(generator);
        // Hide buffered strips. Native retirement owns the linked particle pools.
        if (type == 0x00e3f73c || type == 0x00e43578) Field<u16>(generator + 0x1f2) = 0;
    }
    Native<0x00611254>(effect, 0u);
    // For the private cue, also leave the scheduler when the type flag makes the stop virtual only.
    if (!Native<0x0024b2ec, u32>(effect)) Native<0x00611210>(effect);
}

// XX 2AC284 adds the height to joint 2 after rotation. G 24A064 rotates the local
// height with the joint. Shift the private, translation-only groups once instead.
constexpr float shoulderHeight = 20.0f;

bool PlaceShoulderLight(u32 effect, u32 player) {
    if (!Heap(effect) || Field(effect) != 0x00e4cb28 || Field(effect + 0x30) != player ||
        Field(effect + 0x34) != 2 || (Field(effect + 0x114) >> 28) != 2 ||
        Field<float>(effect + 0x164) != shoulderHeight) return false;
    const auto groups = Field(effect + 0x1f4);
    const auto count = Field<u16>(effect + 0x1e4);
    const float scale = Field<float>(effect + 0x64);
    if (!Heap(groups) || count < 2 || count > 3 || scale != 0.8f) return false;
    for (unsigned i = 0; i < count; ++i) {
        const auto group = groups + 0x130 * i;
        const auto y = Field<float>(group + 0xf4);
        if (Field(group + 0x100) != effect || !(y >= 0.25f && y <= 1.0f) ||
            Field<float>(group + 0x84) != 0.0f) return false;
    }
    Field<float>(effect + 0x164) = 0.0f;
    for (unsigned i = 0; i < count; ++i) {
        const auto group = groups + 0x130 * i;
        Field<float>(group + 0x84) = shoulderHeight / (scale * Field<float>(group + 0xf4));
    }
    return true;
}

SheatheCueOwner StartSheatheCue(u32 player) {
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager)) return {};
    const char* const paths[] = {valorSheatheLayeredCue, valorSheatheCue};
    for (const char* path : paths) {
        const u32 effect = SubmitSheatheCue(player, path, 0x10, shoulderHeight, 0.8f);
        if (!effect) continue;
        if (!Heap(effect) || Field(effect) != 0x00e4cb28 || Field(effect + 0x30) != player) return {};
        const u32 index = Field(effect + 0x214);
        if (index >= 0x100 || Field(manager + 0x1f8 + 4 * index) != effect) {
            // BED388 can return the newly activated owner when its slot table is full.
            RetireSheatheCue(effect);
            return {};
        }
        // AE54C4 latches native generator readiness before BED388 returns the registered owner.
        if ((Field(effect + 0x118) & 0x01000000) && Field(effect + 0x1f0))
            return {manager, effect, index, Field(effect + 0x1e8), false, false, false,
                    PlaceShoulderLight(effect, player)};
        RetireSheatheCue(effect);
    }
    return {};
}

bool OwnsSheatheCue(const SheatheCueOwner& owner) {
    const u32 effect = owner.effect;
    if (!effect || Field(0x01037c24) != owner.manager) return false;
    if (owner.index >= 0x100 || Field(owner.manager + 0x1f8 + 4 * owner.index) != effect) {
        // Native transient effects can clear slot zero while this owner is still scheduled.
        const u32 scheduler = Field(0x01037c64);
        if (!Heap(scheduler) || !Native<0x0062f6ec, u32>(scheduler, effect)) return false;
    }
    return Field(effect) == 0x00e4cb28 && Field(effect + 0x1e8) == owner.serial;
}

// Use only inside ownership-checked code before any native call or
// scheduling boundary. Do not carry that validation into another update.
void FadeOwnedSheatheCue(SheatheCueOwner& owner, float strength) {
    if (!owner.fading) {
        Native<0x00c2cf0c>(owner.effect, 0u);
        owner.fading = true;
    }
    // AE5F34 consumes the one-update transform request. Refresh it for each
    // fading pose so C2CF0C's 0x4000 cannot freeze the private cue in space.
    if (!(Field(owner.effect + 0xf0) & sheatheTransformUpdate)) {
        Native<0x00ae6a38>(owner.effect, 1u);
        owner.ownsTransformUpdate = true;
    }
    Native<0x00c2cd2c>(owner.effect, strength);
}

void FadeSheatheCue(SheatheCueOwner& owner, float strength) {
    if (OwnsSheatheCue(owner)) FadeOwnedSheatheCue(owner, strength);
    else owner = {};
}

void StopSheatheCue(SheatheCueOwner& owner) {
    if (OwnsSheatheCue(owner)) {
        if (owner.ownsTransformUpdate) Native<0x00ae6a38>(owner.effect, 0u);
        RetireSheatheCue(owner.effect, owner.fading);
    }
    owner = {};
}

extern "C" __attribute__((naked, used))
void ValorSheatheEffectNative() {
    asm volatile("ldr r2, [r0, r1, lsl #2]\nldr pc, =0x00bed3bc\n");
}

extern "C" __attribute__((used, noinline))
void ValorSheatheEffectPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorSheatheEffectNative);
    // Every game effect reaches this route. Do not acquire the W14
    // publication for unrelated categories or unrelated list indexes.
    if (frame->r[0] != 0x00ed63ec) {
        // Only the local world-hit effect list can contain the saw affinity pair.
        if (frame->r[0] == 0x00ed5ddc && frame->r[1] == 62 && frame->lr == 0x00bee5b4)
            SawAffinity(frame);
        return;
    }
    if (frame->lr == 0x00bee948 && !frame->r[1] &&
        PhialLightOn() &&
        InterceptAxeFlash(*reinterpret_cast<const ParticleRequest*>(frame->r[4]))) {
        frame->next = 0x00bed430;
        return;
    }
    if (frame->r[1] != valorEffectIndex) return;
    const u32 request = valorEffectRequest.load(std::memory_order_acquire);
    if (request && request == frame->r[4]) {
        frame->r[2] = u32(valorEffectPath.load(std::memory_order_relaxed));
        frame->next = valorEffectSite + 4;
    }
}
FRAME_REPLAY(ValorSheatheEffectReplay, 0, ValorSheatheEffectPolicy)

extern "C" __attribute__((used, noinline))
void ValorEffectUnregisterPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 manager = frame->r[0], slot = frame->r[1];
    frame->lr = valorEffectUnregisterSite + 4;
    // C2EC70 also destroys unregistered MEF effects whose index defaults to zero.
    frame->next = Heap(manager) && slot < 0x100 && Field(manager + 0x1f8 + 4 * slot) == frame->r[4]
        ? 0x00bed36c : frame->lr;
}
FRAME_REPLAY(ValorEffectUnregisterReplay, 0, ValorEffectUnregisterPolicy)

extern "C" __attribute__((used, noinline))
void ValorSheatheMorphFlashPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = sheatheMorphFlashSite + 4;
    frame->next = 0x00bee820;
    const u32 player = frame->r[5]; // The stock gaxe_007 emitter retains its actor here.
    if (!IsSheatheFollowup(player)) return;
    const u32 action = Field(Field(player + 0xe30) + 0x370) >> 16;
    const u16 motion = Field<u16>(player + 0x244);
    const bool swordMorph = (action == 0x06 || action == 0x1b) && (motion == 0x0592 || motion == 0x0583);
    const bool axeReturn = action == 0x25 && motion == 0x0579;
    if (!swordMorph && !axeReturn) return;

    // Valor Sheathe morphs use their own W14 effect events.
    frame->r[0] = 0;
    frame->next = frame->lr;
}
FRAME_REPLAY(ValorSheatheMorphFlashReplay, 0, ValorSheatheMorphFlashPolicy)

extern "C" __attribute__((used, noinline))
void ValorSheatheSweepPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = valorSweepSite + 4;
    frame->next = frame->lr;
    const u32 event = frame->r[8];
    const char* path = nullptr;
    const bool attackEvent = event >= 2118 && event <= 2128;
    const u32 player = (attackEvent || event == 2001 || event == 2010) ? Field(frame->r[5] + 4) : 0u;
    const auto actor = event == 2121 ? Blade(player) : Actor{};
    const bool aerial = actor.player &&
        AerialSwordMorph(Field(actor.body + 0x370) & 0xffffff00u) &&
        Field<u8>(actor.body + 5) == 1 && Field<u16>(player + 0x244) == aerialMorphMotion;
    if (!aerial && (attackEvent || event == 2001 || event == 2010)) {
        const bool fromSheathe = IsSheatheFollowup(player);
        if ((attackEvent && !fromSheathe) ||
            (fromSheathe && ((event == 2001 && Field<u16>(player + 0x244) == 0x056b) ||
                            (event == 2010 && Field<u16>(player + 0x244) == 0x0585)))) {
            frame->r[0] = 0;
            return;
        }
    }
    if (aerial) {
        path = valorSheatheAttack;
    } else if (attackEvent) {
        if (event >= 2120 && event <= 2122) {
            frame->r[0] = 0; // Also suppress these private pulses if the previous LMT is still installed.
            return;
        }
        if (event == 2125) path = valorSheatheSweep;
        else if (event == 2126) path = valorSlideStartDust;
        else if (event >= 2127) path = valorSlideEndDust;
        else path = valorSheatheAttack;
    } else if (event >= 2111 && event <= 2113 && frame->r[1] == 0x10 && frame->r[2] == 0xc)
        path = valorSheatheSweep;
    else if (event == 2114 || event == 2115) path = valorSlideStartDust;
    else if (event == 2116) path = valorSlideEndDust;
    if (path && enabled.load(std::memory_order_acquire)) {
        const u32 cache = Field(0x01037c58);
        if (Heap(cache)) {
            const auto load = reinterpret_cast<u32 (*)(u32, u32, const char*, u32)>(Field(Field(cache) + 0x38));
            if (const u32 effect = load(cache, 0x010c6620, path, 1)) {
                frame->r[0] = effect;
                return;
            }
        }
    }
    frame->r[0] = attackEvent ? 0u : Native<0x00bf0240, u32>(frame->r[0], frame->r[1], frame->r[2]);
}
FRAME_REPLAY(ValorSheatheSweepReplay, 0, ValorSheatheSweepPolicy)

extern "C" __attribute__((used, noinline))
void ValorSlideSurfacePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = frame->lr = slideSurfaceSite + 4;
    const u32 surface = Native<0x00bef850, u32>(frame->r[0], frame->r[1]);
    const u32 event = frame->r[8];
    // Neither stock ground carrier has rows for surface 2. Use its neutral rows there.
    const bool privateGround = (event >= 2114 && event <= 2117) || (event >= 2126 && event <= 2128);
    frame->r[0] = privateGround && surface == 2 && enabled.load(std::memory_order_acquire) ? 0 : surface;
}
FRAME_REPLAY(ValorSlideSurfaceReplay, 0, ValorSlideSurfacePolicy)

constexpr u32 hudVisible = 1u << 10, hudBlueShield = 1u << 11;

#include "valor_roster.inc"

// Follow the Q17 visibility bit. Cache only indices and re-check keys and owners.
// Reward, expedition, scope, quest stamp and prompt panels take priority.
// Include the four independent text owners that can remain visible without a panel.
bool ArtAreaClear(u32 layout, const RosterFit& fit, u32 screen, u32& target) {
    const u32 table = Field(layout + 0x154), count = Field(layout + 0x160);
    // FitRoster has already verified the keys, owners and layer of the first
    // eight groups on this update. If any slot was absent, repeat the full lookup.
    static constexpr u32 keys[] = {
        0x0e36bd5e, 0xbb50b96e, 0x107c81aa, 0xa4d1419a,
        0x3f740df5, 0x3ad85dab, 0xcc5789f8, 0xdd372ba5,
        0x4273292c, 0x5881682f, 0x80d3e66f, 0x0043e904,
        0x6035c3b3, 0x1bbcaf6c, 0x239c5893, 0x5bd177ab,
        0x72883e63, 0x3d33374f, 0x13b42193, 0x2d41a5bf,
        0xf87f1b04, 0x4ddf6d3d,
    };
    constexpr u32 panels = sizeof(keys) / sizeof(keys[0]);
    static u32 slots[panels]{};
    for (unsigned i = fit.inspected ? 8u : 0u; i < panels; ++i) {
        const u32 key = keys[i];
        u32 slot = slots[i];
        u32 group = slot < count ? Field(table + 4 * slot) : 0u;
        if (!Heap(group) || Field(group) != key) {
            slot = Native<0x00aed374, u32>(layout, &key);
            slots[i] = slot;
            if (slot >= count) continue;
            group = Field(table + 4 * slot);
            if (!Heap(group) || Field(group) != key) return false;
        }
        if (Field(group + 0x14) != layout + 0x104) return false;
        if (!InHudLayer(group, screen)) continue;
        // B884B4 places the lock arrows and scope on the projected target.
        // Their group is not a full-screen modal panel.
        if (key != 0x2d41a5bf) return false;
        target = group;
    }
    // The four names and four call badges form one contiguous native ui203 block.
    // Use the current per-row origin including any clearance for the Frenzy frame.
    if (fit.rowsChecked) return fit.rowsClear;
    static u32 roster = 0xffffffffu;
    const u32 first = roster < count ? Field(table + 4 * roster) : 0u;
    if (!Heap(first) || Field(first) != rosterKeys[0])
        roster = Native<0x00aed374, u32>(layout, &rosterKeys[0]);
    if (roster >= count) return true;
    if (roster + 8 > count) return false;
    for (unsigned i = 0; i < 8; ++i) {
        const u32 row = Field(table + 4 * (roster + i));
        if (!SameHudGroup(row, rosterKeys[i], layout) || !ArtRowClear(i, row, fit)) return false;
    }
    return true;
}

// The target moves both holders, so a fixed list of shifts can miss a gap
// between the centre mark and a side arrow. Test their actual boundaries.
// This path only runs if none of the normal full-width anchors fits.
__attribute__((noinline))
void FitArtGap(const HudBox* busy, unsigned count, float h, float w,
               float& dx, float& dy, float& scale) {
    float best = 0;
    const float maxUp = 45.f - h;
    for (unsigned level = 0; level <= count+1; ++level) {
        const float up = !level ? 0.f : level == 1 ? maxUp : 237.f - busy[level-2].top;
        if (!(up >= 0 && up <= maxUp) || (level && up == 0)) continue;
        const float bottom = 237.f-up, top = bottom-h;
        // Every free interval ends at the item boundary or an indicator.
        for (unsigned i=0; i<=count; ++i) {
            const float right = i ? busy[i-1].left - .25f : 261.f;
            if (!(right > 8.f+best && right <= 261.f)) continue;
            float left = 8.f;
            for (unsigned j=0; j<count; ++j) {
                const HudBox& b = busy[j];
                if (b.bottom > top && b.top < bottom && b.left < right && b.right+.25f > left)
                    left = b.right+.25f;
            }
            const float room = right-left;
            if (!(room>best)) continue;
            best = room;
            dx = 261.f-right;
            dy = up;
            if (room >= w) return;
        }
        if (!maxUp) break;
    }
    // Keep the name, key and fill in the same proportions. Readability
    // takes priority if malformed bounds leave no usable screen space.
    if (best > 0.f) scale = best >= w*.625f ? best/w : .625f;
}

// Avoid the five actual lock indicators. Never move the native reticle.
// All candidates remain within [8,261) x [192,237), clear of the item strip
// and the mount, restraint and fishing prompts. Try the least change first.
void AvoidArtTarget(u32 target, unsigned rows, float w, float& dx, float& dy, float& scale) {
    if (!target || !rows) return;
    const float h = 13.f + 16.f*(rows-1);
    const HudBox base{261.f-w, 237.f-h, 261.f, 237.f};
    HudBox busy[5];
    unsigned count = 0;
    u32 parent = Field(target + 8);
    bool conflict = false;
    for (unsigned i=0; i<2 && Heap(parent); ++i, parent=Field(parent+0x14)) {
        if (Field(parent) != (i ? 0x4a1e92a5u : 0x3c7ece0eu) || Field<u8>(parent+16) != 1) break;
        const auto holder = Field(parent+8);
        if (!Heap(holder) || !(Field(holder+0x24)&1)) continue;
        u32 node = Field(parent+0x20);
        for (unsigned j=0; j<(i ? 1u : 4u) && Heap(node); ++j, node=Field(node+0x14)) {
            const auto data = Field(node+8);
            if (!Heap(data) || !(Field(data+0x58)&0x80) || Field(node+0x1c)!=parent) continue;
            HudBox box;
            if (!HudBounds(target,node,box) || box.right<=8 || box.left>=261 ||
                box.bottom<=192 || box.top>=237) continue;
            conflict |= Meets(box,base);
            busy[count++] = box;
        }
    }
    if (!conflict) return;
    // A transient arrow usually needs just one row of vertical clearance.
    // Try left-aligned alternatives if three rows already occupy the band.
    constexpr int shifts[][2] = {{0,12},{0,20},{0,32},{70,0},{95,0},{139,0},{139,20},{139,32}};
    unsigned least = count;
    for (const auto& offset : shifts) {
        const float left = float(offset[0]), up = float(offset[1]);
        const HudBox b{base.left-left, base.top-up, base.right-left, base.bottom-up};
        if (b.top<192.f || b.left<8.f) continue;
        unsigned hits = 0;
        for (unsigned i=0; i<count; ++i) hits += Meets(b,busy[i]);
        if (hits < least) {
            least = hits;
            dx = left;
            dy = up;
            if (!hits) return;
        }
    }
    FitArtGap(busy, count, h, w, dx, dy, scale);
}

// Each owned Art has its own plate, localized name, direction and live fill.
// D-pad rows stay in [178,261). Longer prompts extend only to the left,
// within [147,261). The native item strip still starts at x=263.
void UpdateArtHud(u32 group, u32 node, bool visible, u32 target, bool& changed) {
    static constexpr u32 keys[] = {0x5074c02c, 0x47212fee, 0x30e61e6e, 0x5cc0e2c8,
                            0x413a93c1, 0x2b812603, 0xc6885685, 0xb0a0fe30,
                            0xc2ad82da, 0x0466a1d8, 0xc5fa1e71, 0xaf06516a};
    u32 sprites[4*artLimit]; // Every entry is checked and assigned before use.
    for (unsigned i = 0; i < 4*artLimit; ++i) {
        if (!Heap(node) || Field(node) != keys[i] || Field<u8>(node + 0x10) != 0) return;
        sprites[i] = Field(node + 8);
        if (!Heap(sprites[i])) return;
        node = Field(node + 0x14);
    }
    const u32 packed = artHud.load(std::memory_order_acquire);
    const u32 layout = (packed >> 28) & 3u;
    const float dx = HudX(group), dy = HudY(group);
    auto set = [&changed](u32 at, u32 value) {
        if (Field(at) != value) { Field(at) = value; changed = true; }
    };
    auto position = [&changed](u32 at, float value) __attribute__((always_inline)) {
        if (Field<float>(at) != value) { Field<float>(at) = value; changed = true; }
    };
    // Hidden or invalid rows need only release their visibility bits.
    if (!visible || layout > 2 || !(dx >= -80 && dx <= 80 && dy >= -60 && dy <= 60)) {
        for (const u32 data : sprites) {
            const u32 flags = Field(data + 0x58);
            if (flags & 0x80u) set(data + 0x58, flags & ~0x80u);
        }
        return;
    }
    const u32 ext = sawHud.load(std::memory_order_acquire);
    const u32 slots[] = {FindSlot(packed,1), FindSlot(packed,2), FindSlot(packed,3)};
    float left = 0, up = 0, scale = 1.f;
    if (target) {
        const unsigned count = (slots[0] < 4) + (slots[1] < 4) + (slots[2] < 4);
        AvoidArtTarget(target, count, !layout ? 83.f : layout == 2 ? 107.f :
                        ((packed & 3u) ? 114.f : 93.f), left, up, scale);
    }
    for (u32 type = 1; type <= artLimit; ++type) {
        const u32 slot = slots[type-1];
        const u32 charge = type == 3 ? (ext >> 8) & 1023u : (packed >> (type == 1 ? 8 : 17)) & 511u;
        const u32 limit = artCosts[type];
        const u32* pane = sprites + 4*(type-1);
        if (slot >= (layout ? 3u : 4u) || charge > limit ||
            (type == 3 && ((ext ^ packed) & 0x300000ffu))) {
            for (unsigned i=0; i<4; ++i) {
                const u32 flags = Field(pane[i] + 0x58);
                if (flags & 0x80u) set(pane[i] + 0x58, flags & ~0x80u);
            }
            continue;
        }
        const unsigned after = (slots[0] > slot && slots[0] < 4) +
                               (slots[1] > slot && slots[1] < 4) +
                               (slots[2] > slot && slots[2] < 4);
        const float top = 224.f - 16.f * after - up;
        // White keycaps with dark lettering use larger cells with the same screen footprint.
        // The last-resort fit changes width only while the target blocks the entire stack.
        struct Legend { float width, plate, u, v, span, ink; };
        static constexpr Legend legends[] = {
            {7.f, 83.f, 264.f, 448.f, 128.f, 14.f},   // D-pad
            {33.5f,114.f,168.f, 368.f, 176.f, 120.f},  // R+A+B
            {9.f, 93.f,264.f, 292.f, 144.f, 32.f},  // ZL / ZR
            {21.5f,107.f,264.f, 312.f, 166.f, 76.f},  // ZL plus X, A or B
        };
        const auto& key = legends[!layout ? 0 : layout == 2 ? 3 : slot ? 2 : 1];
        // The label and fill share an origin. Do not build two temporary
        // float arrays and recompute the four transforms for each child.
        const float y = 120.f - top;
        const float edge = left - dx - 61.f;
        const float nameX = 67.5f*scale + edge;
        position(pane[0]+0x10, key.plate*scale + edge);
        position(pane[0]+0x14, y-6.5f-dy);
        position(pane[1]+0x10, nameX);
        position(pane[1]+0x14, y-7.f-dy);
        position(pane[2]+0x10, (layout ? 75.f+key.width : 81.5f)*scale + edge);
        position(pane[2]+0x14, y-8.5f-dy);
        position(pane[3]+0x10, nameX);
        position(pane[3]+0x14, y-3.f-dy);
        for (unsigned i = 0; i < 4; ++i) {
            const u32 flags = Field(pane[i]+0x58);
            const bool show = i != 3 || charge;
            if (bool(flags & 0x80u) != show) set(pane[i]+0x58, flags ^ 0x80u);
        }
        const u32 glyph = layout ? (layout-1)*3+slot : 0;
        position(pane[0]+0x20, key.plate*scale);
        position(pane[1]+0x20, 62.f*scale);
        position(pane[0]+0x30, key.u/512.f);
        position(pane[0]+0x34, key.v/512.f);
        position(pane[0]+0x38, key.span/512.f);
        static constexpr u8 capStart[][2] = {{177,183},{217,149},{237,149},{198,37},{209,133},{199,83}}; // Two texels per unit.
        position(pane[2]+0x20, key.width*scale);
        position(pane[2]+0x24, layout ? 8.f : 7.f);
        position(pane[2]+0x30, (layout ? float(2u*capStart[glyph][0]) : 445.f + 16.f*slot)/512.f);
        position(pane[2]+0x34, (layout ? float(2u*capStart[glyph][1]) : 469.f)/512.f);
        position(pane[2]+0x38, key.ink/512.f);
        position(pane[2]+0x3c, (layout ? 28.f : 14.f)/512.f);
        position(pane[3]+0x20, 62.f * scale * charge / limit);
        const bool full = charge == limit, playing = ((packed >> 26) & 3u) == type;
        const u32 nameColor = playing ? 0xffffefa4 : 0xffe0e0e0;
        constexpr u32 keyColor = 0xffffffff;
        const u32 fillColor = full ? 0xff2822f8 : 0xff23d6ff; // ABGR, red when ready and yellow while charging.
        // Recheck and repair any changed corner, even with an unchanged meter.
        for (u32 k = 0x40; k < 0x50; k += 4) {
            set(pane[1]+k, nameColor);
            set(pane[2]+k, keyColor);
            set(pane[3]+k, fillColor);
        }
    }
}


// Use the private Valor sprite in both phases. The stock holder also has
// an animated red outline (ui202_s_kouka), independent of ui202_shield00.
// Preserve every native colour, Wystone transform and holder visibility bit.
bool NativeRed(const Actor&);
u32 HybridShieldOwner() {
    if (!RedModeOn()) return 0;
    const u32 player = Field(localPlayer);
    return NativeRed(Blade(player)) ? player : 0;
}

bool MaskHybridSprites(u32 holder, u32 flash, u32 icon, bool mask, bool& changed) {
    static struct { u32 holder, flash, icon, flashData, iconData, restore; } saved{};
    if (!mask && !saved.holder) return true;
    if (!Heap(flash) || !Heap(icon) || Field(flash) != 0x35e6c12c || Field(icon) != 0xfb65abc5 ||
        Field<u8>(flash + 0x10) || Field<u8>(icon + 0x10) || Field(flash + 0x1c) != holder ||
        Field(icon + 0x1c) != holder || Field(icon + 0x14)) {
        saved = {};
        return false;
    }
    const u32 outline = Field(flash+8), face = Field(icon+8);
    if (saved.holder != holder || saved.flash != flash || saved.icon != icon ||
        saved.flashData != outline || saved.iconData != face) saved = {};
    if (!Heap(outline) || !Heap(face) || face == outline) return false;
    if (!mask && !saved.holder) return true;
    if (!saved.holder) saved = {holder, flash, icon, outline, face, 0};
    for (unsigned i=0; i!=2; ++i) {
        const auto node = i ? icon : flash;
        auto& flags = Field((i ? face : outline) + 0x58);
        const u32 bit = 1u << i;
        if (mask) {
            if (!(flags & 0x80u)) continue;
            saved.restore |= bit;
            flags &= ~0x80u;
        } else {
            if (!(saved.restore & bit) || (flags & 0x80u)) continue;
            flags |= 0x80u;
        }
        const auto cache = Field(node + 0xc);
        if (Heap(cache) && Field(cache + 0xc) == node) Field<u8>(cache + 0x12) = 3;
        changed = true;
    }
    if (!mask) saved = {};
    return true;
}

u32 UpdateValorHud() {
    const u32 manager = Field(0x01037ea0);
    if (!Heap(manager)) return 0;
    const u32 layout = Field(manager + 0x100);
    if (!Heap(layout) || Field(layout) != 0x00e4b5ec || !Heap(Field(layout + 0x154)) ||
        Field(layout + 0x160) > 0x600) return 0;

    struct LayoutName { u32 key; const char* name; };
    const u32 screen = (Field<u8>(manager + 0x249) & 15u) << 14;
    // Direct children after the two native health bones. No weapon-specific
    // visibility or party movement is needed for these twelve sprites.
    static constexpr LayoutName hp{0x8293d551, "ui202_tairyoku"};
    const u32 common = Native<0x00bf544c, u32>(manager, &hp);
    if (Heap(common) && Field(common) == hp.key && Field(common + 0x14) == layout + 0x104) {
        u32 node = Field(common + 8);
        for (unsigned i=0; i<2 && Heap(node) && Field<u8>(node+0x10)==1; ++i)
            node = Field(node+0x14);
        bool dirty = false;
        u32 target = 0;
        const bool draw = artHud.load(std::memory_order_acquire) && ArtsOn() &&
            Field(localPlayer) == artHudOwner.load(std::memory_order_relaxed) &&
            InHudLayer(common, screen) && ArtAreaClear(layout, RosterFit{}, screen, target);
        UpdateArtHud(common, node, draw, target, dirty);
        if (dirty) Field<u8>(common + 0x42) |= 3;
    }
    static constexpr LayoutName name{0xaf07386b, "ui202_guard_axe"};
    const u32 group = Native<0x00bf544c, u32>(manager, &name);
    if (!Heap(group) || Field(group) != name.key || Field(group + 0x14) != layout + 0x104) return 0;

    const u32 state = valorHud.load(std::memory_order_acquire);
    const bool visible = (state & hudVisible) && enabled.load(std::memory_order_acquire) &&
                         Field(localPlayer) == valorHudOwner.load(std::memory_order_relaxed);
    u32 trackNode = Field(group + 8), shieldHolder = 0;
    for (unsigned i = 0; i < 7; ++i) {
        if (!Heap(trackNode) || Field<u8>(trackNode + 0x10) != 1) return 0;
        if (i == 6) shieldHolder = trackNode;
        trackNode = Field(trackNode + 0x14);
    }
    if (!Heap(trackNode) || Field(trackNode) != 0xa9cd25cb) return 0;
    const u32 fillNode = Field(trackNode + 0x14);
    if (!Heap(fillNode) || Field(fillNode) != 0xbef928de) return 0;
    const u32 shieldNode = Field(fillNode + 0x14);
    if (!Heap(shieldNode) || Field(shieldNode) != 0xffed0e5d) return 0;
    const u32 track = Field(trackNode + 8), fill = Field(fillNode + 8), shield = Field(shieldNode + 8);
    if (!Heap(track) || !Heap(fill) || !Heap(shield)) return 0;

    const u32 charge = state & (hudVisible - 1);
    const bool blue = state & hudBlueShield;
    const bool host = visible && charge <= 1000 && InHudLayer(group, screen);
    const float outer = Field<float>(track + 0x20);
    const bool known = outer == 70.f || outer == 79.75f || outer == 87.f;

    const RosterFit fit = host && known ? FitRoster(layout, group, screen) : RosterFit{};
    const bool show = fit.draw;
    const float width = gaugeWidth * (charge <= 1000 ? charge : 0u) / 1000.0f;
    bool changed = false;
    const auto set = [&changed](volatile u32& field, u32 value) {
        if (field == value) return;
        field = value;
        changed = true;
    };
    const auto position = [&changed](u32 at, float value) __attribute__((always_inline)) {
        if (Field<float>(at) == value) return;
        Field<float>(at) = value;
        changed = true;
    };
    if (show) {
        // Counter the weapon group's two translations and include the real ui203 holder.
        const float x = 200 - fit.x - HudX(group);
        const float y = 120 - (fit.top + 2.5f) - HudY(group);
        position(track + 0x10, x-18);
        position(track + 0x14, y);
        position(track + 0x20, 70.0f);
        position(track + 0x24, 5);
        position(fill + 0x10, x-22);
        position(fill + 0x14, y);
    }
    position(fill + 0x20, width);
    const u32 top = blue ? 0xffd6d5ff : 0xfffbd18f;
    const u32 bottom = blue ? 0xffa49af7 : 0xffdf9436;
    set(Field(fill + 0x40), top);
    set(Field(fill + 0x44), bottom);
    set(Field(fill + 0x48), top);
    set(Field(fill + 0x4c), bottom);
    set(Field(track + 0x58), (Field(track + 0x58) & ~0x80u) | (show ? 0x80u : 0u));
    set(Field(fill + 0x58), (Field(fill + 0x58) & ~0x80u) | (show && charge ? 0x80u : 0u));
    const u32 hybrid = visible ? 0u : HybridShieldOwner();
    const bool privateIcon = (host && blue) || (hybrid && InHudLayer(group, screen));
    // Both colours use ui202_valor_shield at the exact Q17-adjusted centre.
    // Red uses the captured charged palette on that private 18x16 mask.
    const bool red = hybrid && hybridTintOwner.load(std::memory_order_acquire) != hybrid;
    const u32 tint = red ? 0xff2326ffu : 0xffff6e28u;
    for (u32 k = 0x40; k != 0x50; k += 4)
        set(Field(shield + k), tint);
    bool showShield = false;
    const auto flash = Field(shieldHolder) == 0xec494b0b ? Field(shieldHolder + 0x20) : 0u;
    const auto icon = Heap(flash) ? Field(flash + 0x14) : 0u;
    if (privateIcon) {
        HudBox box;
        if (HudBounds(group, icon, box) && Field(icon) == 0xfb65abc5 &&
            Field(icon + 0x1c) == shieldHolder && box.left >= 0 && box.right <= 400 &&
            box.top >= 0 && box.bottom <= 240) {
            position(shield + 0x10, 200 - HudX(group) - (box.left + box.right)*0.5f);
            position(shield + 0x14, 120 - HudY(group) - (box.top + box.bottom)*0.5f);
            showShield = true;
        }
    }
    if (!MaskHybridSprites(shieldHolder, flash, icon, hybrid && showShield, changed) && hybrid)
        showShield = false;
    set(Field(shield + 0x58), (Field(shield + 0x58) & ~0x80u) | (showShield ? 0x80u : 0u));
    // Batch changes before invalidating caches. No additional draw entry is allocated here.
    if (changed) {
        const u32 nodes[] = {trackNode, fillNode, shieldNode};
        for (auto node : nodes) {
            const u32 cached = Field(node + 0xc);
            if (Heap(cached) && Field(cached + 0xc) == node) Field<u8>(cached + 0x12) = 3;
        }
    }
    if (changed) Field<u8>(group + 0x42) |= 3;
    if (!fit.first && !fit.rest) return 0;
    rosterScreen.store(screen, std::memory_order_relaxed);
    rosterFirstBits.store(RosterBits(fit.first), std::memory_order_relaxed);
    rosterRestBits.store(RosterBits(fit.rest), std::memory_order_relaxed);
    return layout + 0x104;
}

extern "C" __attribute__((used, noinline))
void ValorHudPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    valorRosterOwner.store(UpdateValorHud(), std::memory_order_release);
    frame->r[9] = 0x00f98f08;
    frame->next = valorHudSite + 4;
}
FRAME_REPLAY(ValorHudReplay, 0, ValorHudPolicy)
