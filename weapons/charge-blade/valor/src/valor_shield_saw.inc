// W14 7151 uses a PMA hit list. It is an attack, never an evasion carrier.
struct SawState {
    u8 issued, reload; // 0 undecided, 1 insufficient energy, 3/5 ordinary, 5/10 capacity
    bool guard, loaded, red;
    // Use the byte before the aligned target array. Reset with the rest of SawState.
    u8 contacts, affinities, nextLight;
    u32 targets[8], affinityTargets[8];
    u32 table;
    SheatheCueOwner lights[4];
};
static_assert(__builtin_offsetof(SawState, targets) == 8, "Keep the contact table layout");
SawState saw{};
constexpr const u8* sawShapes[] = {sawShape};

bool SawPlaying(u32 player) {
    return player && artPlayback.motion == sawMotion && artPlayback.actor.player == player &&
        Field<u16>(player + 0x244) == sawMotion && ArtsOn() &&
        artPlayback.epoch == artGeneration.load(std::memory_order_acquire);
}

// XX cm100_001 uses the same target point, scale and orientation for the
// dedicated flash and the two affinity rows.
u32 EmitSawImpact(const Actor& actor, u32 record, u32 variant, const char* path) {
    const u32 player = actor.player, manager = Field(0x01037c24);
    if (!Heap(manager) || !Heap(Field(player + 0x224)) || !Heap(Field(player + 0x228))) return 0;
    const u32 joint = Native<0x00aee278, u32>(player, 1u);
    if (!Heap(joint)) return 0;
    ParticleRequest request{};
    Native<0x00bf29d8>(&request);
    request.flags = 0x100;
    request.variant = variant;
    float d[3];
    for (unsigned i = 0; i < 3; ++i) {
        // BCFD74..94 saves the exact world point used by BD15C4.
        const float point = Field<float>(record + 0x20 + 4*i);
        d[i] = Field<float>(joint + 4*i) - point;
        if (!__builtin_isfinite(d[i])) return 0;
        request.localOffset[i] = point;
        request.scale[i] = 0.8f; // XX C58DDC[14]
    }
    // A0BAD0 aims from impact to the attacker's joint 1. G BD980C
    // selects the victim for that mode, so use the same G angle primitive
    // with the attacker and convert angle units to G request radians.
    const float radius2 = d[0]*d[0] + d[2]*d[2];
    if (!__builtin_isfinite(radius2)) return 0;
    float radius;
    asm("vsqrt.f32 %0, %1" : "=t"(radius) : "t"(radius2));
    constexpr float rad = 6.2831853071795864769f / 65536.f;
    const float angles[] = {Native<0x00555364, u32>(-d[1], radius) * rad,
                            Native<0x00555364, u32>(d[0], d[2]) * rad, 0.f};
    __builtin_memcpy(request.transformEnd + 4, angles, sizeof(angles));
    return SubmitPrivateValorEffect(manager, request, path, true);
}

// Only the positive and negative affinity rows are replaced here. Native damage,
// elemental flashes, hitzone reactions, sounds and the original roll stay intact.
__attribute__((noinline)) void SawAffinity(SharedAdapter::ReplayFrame* frame) {
    const u32 request = frame->r[4];
    // At BED3B8 the BED388 frame owns 40 bytes. BEE570 saved r4-r6
    // and lr immediately below BD98F4's stack-local world request.
    // No other caller, category or request shape may reach the attack record.
    if (u32(frame + 1) + 56 != request || Field(request - 4) != 0x00bd9b34 ||
        Field<u16>(request + 6) != 1 || Field<u16>(request + 8) != 62) return;
    auto& bits = Field(request + 0x10);
    const u32 variant = bits & 0xc000u;
    if (!variant || variant == 0xc000u || bits != frame->r[5] ||
        Field(request - 12) != bits || valorEffectRequest.load(std::memory_order_acquire)) return;
    const u32 record = Field(request - 16);
    if (!Heap(record) || Field(record + 0x80) != u32(sawShape) ||
        Field<u8>(record + 0x66) != 1 || Field<u8>(record + 0x94) != 1 ||
        Field<u8>(record + 0x4c) != (variant == 0x4000u ? 2 : 1)) return;
    const u32 attacker = Field(record + 0x0c), target = Field(record + 0x90);
    if (!Heap(target) || target != frame->r[10] || attacker != Field(record + 0x68) ||
        !saw.issued || !SawPlaying(attacker)) return;
    const auto actor = Blade(attacker);
    if (!SameTransition(actor, artPlayback.actor) || Field<u16>(actor.weapon + hitSlot + 0x34) !=
        Field<u16>(record + 0x34)) return;
    for (unsigned i = 0; i < 3; ++i)
        if (Field(request + 0x28 + 4*i) != Field(record + 0x20 + 4*i)) return;
    unsigned i = 0;
    while (i < saw.affinities && saw.affinityTargets[i] != target) ++i;
    if (i == saw.affinities) {
        if (i >= sizeof(saw.affinityTargets)/sizeof(saw.affinityTargets[0])) return;
        // Private submissions take the W14 branch, never this common-hit path.
        // Refuse to remove the original on a missing asset or exhausted effect pool.
        if (!EmitSawImpact(actor, record, variant, "effect\\efl\\wp\\gaxe\\vs_crit")) return;
        saw.affinityTargets[saw.affinities++] = target;
    }
    // The unmodified r5 still selects stock sound. Preserve all other visual
    // bits, including the effect owner returned for mixed elemental contacts.
    bits &= ~variant;
    if (!bits) frame->next = 0x00bed430;
}

// MHXX A0A55C adds both high bits for HDP 56. PEL 1/3/5 share this
// one extra model. The normal G hit still handles blood, sound and impact.
void SawContact(const Actor& actor, u32 record, u16 serial) {
    const u32 target = Field(record + 0x90);
    if (!Heap(target) || Field<u8>(record + 0x94) != 1 || !saw.issued ||
        !SameTransition(actor, artPlayback.actor) || !SawPlaying(actor.player) ||
        Field<u16>(actor.weapon + hitSlot + 0x34) != serial) return;
    // A sweep may hit several monsters. Reject a repeated callback for
    // the same monster without merging separate PMA strikes in hitstop.
    for (unsigned i = 0; i < saw.contacts; ++i)
        if (saw.targets[i] == target) return;
    if (saw.contacts < sizeof(saw.targets)/sizeof(saw.targets[0]) &&
        EmitSawImpact(actor, record, 0x80000000u, "effect\\efl\\wp\\gaxe\\vs_hit"))
        saw.targets[saw.contacts++] = target;
}

bool SawGuard(const Actor& actor) {
    return saw.guard && SameTransition(actor, artPlayback.actor) && SawPlaying(actor.player) &&
        (Field(actor.weapon + 0xf0) & GpCircularEffectPolicy::WindowMask) == stepGuard;
}

// These are the same native G action handlers that accept load cancels.
// W14's special versions only change the opening blends and the ED II entry clock.
constexpr MotionRoute sawSlash{0x0102b2f4, {0x0574, 14, 0, 0x0568, 0, 6, 0x0102bc58, 1, 1, 3}};
constexpr MotionRoute sawThrust{0x0102bad8, {0x059c, 14, 0, 0x0578, 0, 10, 0x0102cd1a, 1, 1, 0x1a}};
constexpr MotionRoute sawFirstFull{0x0102b800, {0x057f, 14, 0, 0x0588, 0, 38, 0x0102c25c, 1, 1, 14}};
constexpr MotionRoute sawFirstDry{0x0102b780, {0x057f, 14, 0, 0x0588, 0, 38, 0x0102c196, 1, 1, 14}};
constexpr MotionRoute sawSecond{0x0102b494, {0x057f, 14, 0, 0x0586, 4, 42, 0x0102bf86, 1, 1, 0}};
constexpr MotionRoute sawBoost{0x0102b614, {0x0580, 12, 0, 0x056b, 0, 26, 0x0102cbe6, 1, 1, 13}};

const MotionRoute* SawContinuation(u32 action) {
    if (action == 43) return &sawSlash;
    if (action == 73) return &sawThrust;
    if (action == 0x13) return &sawSecond;
    if (action == 0x2f) return Field<u8>(artPlayback.actor.weapon + 0x514) ? &sawFirstFull : &sawFirstDry;
    if (action == 0x39) return &sawBoost;
    return nullptr;
}

struct SawRow { u16 family, move, option, mode, key, x, y, gate, begin, end, buffer; };
constexpr SawRow sawX{4,43,0x1000,25,1,0,0,0,228,236,40};
constexpr SawRow sawXA{4,73,0x8000,25,26,0,0,0,228,236,40};
constexpr SawRow sawI{4,47,0,25,12,0,0,0,228,236,40};
constexpr SawRow sawII{4,19,0x1000,25,6,0,0,0,228,236,40};
constexpr SawRow sawR{4,57,0x1000,25,5,0,0,0,228,236,40};
constexpr SawRow sawEvade(u16 move, u16 key) {
    return SawRow{0,move,0,0x8016,key,0,0,1,228,0,0};
}
constexpr SawRow sawEnd{255,0,0,0,0,0,0,0,0,0,0};
constexpr SawRow sawTables[][8] = {
    {sawXA,sawX,sawEvade(13,49),sawEvade(14,50),sawEvade(6,24),sawEnd},
    {sawXA,sawX,sawII,sawEvade(13,49),sawEvade(14,50),sawEvade(6,24),sawEnd},
    {sawR,sawXA,sawX,sawI,sawEvade(13,49),sawEvade(14,50),sawEvade(6,24),sawEnd},
};

void PrepareSawCommands(const Actor& actor) {
    const u32 branch = saw.reload > 1 ?
        (!enabled.load(std::memory_order_acquire) ? 2 : ValorActive(actor) ? 1 : 0) : 0;
    const u32 next = u32(sawTables[branch]);
    if (saw.table == next && CommandTable(actor) == next) return;
    if (saw.table && CommandTable(actor) == saw.table)
        SwitchGroundCommands(actor, saw.table, next);
    else Native<0x00b53cec>(actor.player, next, 0u);
    saw.table = next;
}

void EndSaw() {
    const auto actor = Blade(artPlayback.actor.player);
    if (SameTransition(actor, artPlayback.actor) && (Field(actor.body + 0x370) & 0xffffff00u) == artCarrier) {
        if (saw.guard) Native<0x00b039b0>(actor.player, stepGuard);
        if (saw.issued) ClearSwing(actor);
        if (saw.table && CommandTable(actor) == saw.table) Native<0x00b53cec>(actor.player, 0u, 0u);
    }
    for (auto& cue : saw.lights) StopSheatheCue(cue);
    saw = {};
}

void TickSawEffects(const Actor& actor, float clock);

void UpdateSaw(const Actor& actor) {
    const u32 player = actor.player;
    const float now = Field<float>(player + 0x28c);
    if (!(now >= 0.f)) return;
    const bool guard = now >= 90.f && now < 160.f;
    if (guard != saw.guard) {
        if (guard) {
            Native<0x00b56160>(player, stepGuard);
            ChargeBladeGp::ObserveSharedWindow({player, actor.weapon, Field(actor.body + 0x370)});
        }
        else Native<0x00b039b0>(player, stepGuard);
        saw.guard = guard;
    }
    if (saw.issued < 6 && now >= float(94 + saw.issued * 10)) {
        // A clock advancing over a whole interval must not stack expired hitboxes.
        do { ++saw.issued; } while (saw.issued < 6 && now >= float(94 + saw.issued * 10));
        if (now < 154.f) {
             saw.contacts = saw.affinities = 0;
             Native<0x00b55dbc>(player, actor.weapon + hitSlot, sawProfile, 0u, sawShapes, 7u);
         }
    }
    if (now >= 180.f && !saw.reload) {
        const u32 level = Native<0x00b2c584, u32>(player);
        const bool capacity = Field<u8>(actor.weapon + 0x515) > 5;
        saw.red = level > 1;
        saw.reload = level < 1 ? 1 : level == 1 ? (capacity ? 5 : 3) : (capacity ? 10 : 5);
        PrepareSawCommands(actor);
    }
    if (!saw.loaded && now >= 216.f && saw.reload > 1) {
        saw.loaded = true;
        Native<0x00b1d2e8>(player, -100);
        const u32 capacity = Field<u8>(actor.weapon + 0x515);
        auto& count = Field<u8>(actor.weapon + 0x514);
        const u32 total = count + saw.reload;
        count = total < capacity ? total : capacity;
    }
    // The clock may pause, rewind or jump. Only light scheduling can sleep.
    // Hit tests, guard transitions and reload above always run.
    if (now >= float(saw.nextLight)) TickSawEffects(actor, now);
}

// The two continuous weapon shells have different cutoffs in XX 5AFD08.
// PSL 1102/1112 follow the grip, whereas shells 22/25 follow the shield model.
struct SawLight { u16 open, close; u32 mask; const char* path; };
constexpr SawLight sawLights[] = {
    {34, 53, 1, "effect\\efl\\wp\\gaxe\\vs_2"},
    {48, 70, 2, "effect\\efl\\wp\\gaxe\\vs_2"},
    {50, 179, 4, "effect\\efl\\wp\\gaxe\\vs_0"},
    {94, 164, 4, "effect\\efl\\wp\\gaxe\\vs_1"}
};

void StartSawLight(const Actor& actor, u32 slot) {
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager)) return;
    const bool gear = slot >= 2;
    const u32 parent = gear ? actor.body + shieldModel : actor.player;
    if (gear && (Field(parent) != weaponModelVtable || !Heap(Field(parent + 0xf0)))) return;
    ParticleRequest request{};
    Native<0x00bf2ed4>(&request);
    // Shell 22 takes the authored group motion. BF165C bit 1 keeps the
    // parent live without forcing the centre model to resample on fractional ticks.
    request.flags = slot == 2 ? 2u : 1u;
    // Shell 25 chooses its variant once at emission. Mask 8 keeps the six
    // supporting generators and excludes just the two cm120_020 arcs.
    request.variant = slot == 3 && !(spinLightGeneration.load(std::memory_order_acquire) & 1u)
        ? 8u : sawLights[slot].mask;
    for (auto& axis : request.scale) axis = gear ? 0.5f : 0.6f;
    request.localOffset[1] = gear ? -15.f : 0.f;
    request.localOffset[2] = gear ? 126.f : 80.f;
    request.selector = 0;
    request.parent = parent;
    request.tail[0] = gear ? 0xff : 8;
    const auto eff = SubmitPrivateValorEffect(manager, request, sawLights[slot].path);
    if (!Heap(eff) || Field(eff) != 0x00e4cb28) return;
    const auto cue = TrackValorStateCue(eff, parent);
    if (cue.manager == manager && cue.index < 256 && Field(manager + 0x1f8 + 4*cue.index) == eff &&
        Field(eff + 0x34) == (gear ? ~0u : 8u) && (Field(eff + 0x118) & 0x01000000) && Field(eff + 0x1f0))
        saw.lights[slot] = cue;
    else RetireSheatheCue(eff);
}

// PEL placement type 2 samples position AND rotation once. A world emitter
// must not keep following joint 8 as the next action starts.
void SawLoadFlash(u32 player) {
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager) || !Heap(Field(player + 0x224)) || !Heap(Field(player + 0x228))) return;
    const u32 bone = Native<0x00ce51c4, u32>(player, 8u);
    if (!Heap(bone)) return;
    ParticleRequest request{};
    Native<0x00bf29d8>(&request);
    request.flags = 0x100;
    request.variant = saw.reload <= 1 ? 0x404u : saw.red ? 0x100402u : 0x100401u;
    const auto m = reinterpret_cast<const float*>(bone);
    for (unsigned i = 0; i < 3; ++i) {
        request.localOffset[i] = m[12+i] + 10.f*m[i] + 5.f*m[4+i] + 30.f*m[8+i];
        request.scale[i] = 0.5f;
    }
    // Largest component construction also handles a half turn about any axis.
    const float diag[] = {m[0]-m[5]-m[10], m[5]-m[0]-m[10], m[10]-m[0]-m[5], m[0]+m[5]+m[10]};
    unsigned p = 3;
    for (unsigned i = 0; i < 3; ++i) if (diag[i] > diag[p]) p = i;
    const float mag = 1.f + diag[p];
    if (!(mag >= 0.9f && mag <= 4.2f)) return;
    float root;
    asm("vsqrt.f32 %0, %1" : "=t"(root) : "t"(mag));
    const float mul = 0.5f / root;
    float q[4];
    q[p] = 0.5f * root;
    if (p == 3) {
        q[0] = (m[6]-m[9])*mul;
        q[1] = (m[8]-m[2])*mul;
        q[2] = (m[1]-m[4])*mul;
    } else {
        const unsigned j = p == 2 ? 0 : p+1;
        const unsigned k = j == 2 ? 0 : j+1;
        q[j] = (m[4*p+j]+m[4*j+p])*mul;
        q[k] = (m[4*p+k]+m[4*k+p])*mul;
        q[3] = (m[4*j+k]-m[4*k+j])*mul;
    }
    const u32 eff = SubmitPrivateValorEffect(manager, request, "effect\\efl\\wp\\gaxe\\vs_3", true);
    if (Heap(eff) && Field(eff) == 0x00e4cb28 && !Field(eff + 0x30))
        for (unsigned i = 0; i < 4; ++i) Field<float>(eff + 0x50 + 4*i) = q[i];
}

void TickSawEffects(const Actor& actor, float now) {
    u16& events = artPlayback.events;
    if (events == 0x1ff) return;
    u16 next = 216; // The one-shot reload flash is the last event.
    for (unsigned i = 0; i < 4; ++i) {
        const u32 bit = 1u << i;
        if (events & (bit << 4)) continue;
        if (now < sawLights[i].open) {
            if (sawLights[i].open < next) next = sawLights[i].open;
            continue;
        }
        if (now >= sawLights[i].close) {
            events |= bit | (bit << 4);
            auto& cue = saw.lights[i];
            if (i == 2) {
                // XX shell 22 uses PEL stop mode 1. Retire the shield glow at 179.
                StopSheatheCue(cue);
            } else if (i == 3) {
                // Shell 25 stops spawning at 164. Its last arc still follows the
                // shield. C2CF0C(0) would freeze its group in the previous pose.
                if (!cue.fading && OwnsSheatheCue(cue)) {
                    Native<0x00ae8f30>(cue.effect);
                    cue.fading = true;
                }
            } else FadeArtLight(cue);
        } else {
            if (sawLights[i].close < next) next = sawLights[i].close;
            if (!(events & bit)) {
                events |= bit;
                StartSawLight(actor, i);
            }
        }
    }
    saw.nextLight = u8(now >= 216.f ? 255 : next);
    if (now >= 216.f && !(events & 0x100)) {
        events |= 0x100;
        if (now < 228.f) SawLoadFlash(actor.player);
    }
}
