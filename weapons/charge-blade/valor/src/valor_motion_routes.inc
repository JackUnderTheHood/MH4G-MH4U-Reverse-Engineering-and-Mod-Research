constexpr u32 motionRowSite = 0x00b0cfd0, motionRowWord = 0xe92d43f8;
constexpr u32 morphWaitSite = 0x00caae64, morphWaitWord = 0xebf91bc9;
constexpr u32 sheatheChargeEffectSite = 0x00caac38, sheatheChargeEffectWord = 0xebfd0ef8;
constexpr u32 thrustChargeSite = 0x00caa958, thrustChargeWord = 0xe92d4ff0;
constexpr u32 axeAdvanceSite = 0x00cacecc, axeAdvanceWord = 0xebf921bc;
Hook motionRowHook, morphWaitHook, sheatheChargeEffectHook, thrustChargeHook, axeAdvanceHook;

struct MotionRoute {
    u32 nativeRow;
    MotionRow row;
};
constexpr MotionRoute loadToII{0x0102b494, {0x0577, 8, 0, 0x0586, 0x80000004u, 38, 0x0102bf86, 1, 1, 0}};
constexpr MotionRoute thrustToCharge{0x0102b594, {0xffff, 0, 0, 0x056a, 4, 0, 0, 1, 1, 0}};
constexpr MotionRoute stepSwordRise{0x0102b414, {0xffff, 0, 0, 0x0567, 0x80000006u, 0, 0x0102bdb8, 1, 1, 0x05}};
constexpr MotionRoute stepShieldThrust{0x0102ba98, {0xffff, 0, 0, 0x0578, 0x80000006u, 0, 0x0102cd1a, 1, 1, 0x1a}};
constexpr MotionRoute sheatheAxeX{0x0102b434, {0xffff, 0, 0, 0x0585, 0x8000000au, 10, 0x0102bed6, 1, 1, 8}};
constexpr MotionRoute sheatheSwordX{0x0102b5b4, {0xffff, 0, 0, 0x05cc, 0x80000008u, 10, 0x0102c9c0, 1, 1, 13}};
constexpr MotionRoute sheatheSwordR{0x0102b840, {0x0592, 0x80000004u, 0, 0x0583, 0, 28, 0x01029ff8, 1, 1, 7}};
constexpr MotionRoute sheatheSwordA{0x0102b554, {0xffff, 0, 0, 0x056a, 10, 40, 0, 1, 1, 0}};
constexpr MotionRoute sheatheSwordARelease{0x0102b820, {0xffff, 0, 0, 0x05cd, 4, 0, 0x0102c3e8, 1, 1, 0}};
constexpr MotionRoute thirdMorph{0x0102b5d4, {0x05bd, 0x8000000au, 0, 0x056b, 0, 26, 0x0102cbe6, 1, 1, 13}};
constexpr MotionRow thirdMorphReady{0x0579, 0x8000000au, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};

struct MotionRouteSession {
    Actor actor;
    u32 action;
    const MotionRoute* route;
    bool chargeCueSubmitted;
    SheatheCueOwner bodyCue;
    u32 cueEpoch;
    float chargeLight;
    float handoffClocks;
};
MotionRouteSession motionRoute{};

void StopAttackEmitters(SheatheCueOwner& cue) {
    if (!cue.effect || !cue.fading || cue.stoppedAttackEmitters) return;
    // Stop births while preserving the moving attachment and existing particles.
    Native<0x00ae8f30>(cue.effect);
    cue.stoppedAttackEmitters = true;
}

void BindMotionRoute(const Actor& actor, const SharedAdapter::ReplayFrame& frame, bool sheatheAttack,
                     bool sheatheChargeRelease) {
    if (!actor.player || (frame.lr != nativeCommandReturn && !sheatheChargeRelease) || frame.r[1] != 4 ||
        !enabled.load(std::memory_order_acquire)) return;
    const u32 action = frame.r[2];
    const MotionRoute* route = nullptr;
    if (sheatheChargeRelease) {
        motionRoute.action = action;
        motionRoute.route = &sheatheSwordARelease;
        return;
    }
    if (sheatheAttack) {
        if (action == 0x08) route = &sheatheAxeX;
        if (action == 0x0d) route = &sheatheSwordX;
        if (action == 0x34) route = &sheatheSwordA;
        if (sheathing.form == 1 && (action == 0x06 || action == 0x1b)) route = &sheatheSwordR;
    } else if (action == 0x25 && Same(session.actor, actor) && session.chain.stage == swing &&
               Field<u16>(actor.player + 0x244) == swingIII &&
               (CommandTable(actor) == ThirdSwingTable(true) || CommandTable(actor) == ThirdSwingTable(false))) {
        route = &thirdMorph;
    } else if (Field<u8>(actor.weapon) == 1) {
        const u32 table = NativeTable(CommandTable(actor));
        if (action == 0x13 && table == 0x0102c808 && ValorActive(actor)) route = &loadToII;
        if (action == 0x38 && table == 0x0102cd1a) route = &thrustToCharge;
        if ((action == 0x47 || action == 0x43) && stepping.form == 1 && MatchesStepAction(actor) &&
            stepping.motion && Field<u16>(actor.player + 0x244) == stepping.motion && IsCurrentStepTable(table))
            route = action == 0x47 ? &stepSwordRise : &stepShieldThrust;
    }
    const bool swordShape = route == &sheatheSwordX || route == &sheatheSwordA;
    const bool cancel = sheatheAttack && (sheathing.form == 1
        ? swordShape || action == 0x06 || action == 0x1b
        : route == &sheatheAxeX || action == 0x13 || action == 0x25 || action == 0x28);
    if (!route && !cancel) return;
    motionRoute = {actor, action, route, false, {}, 0, 0.0f, 0.0f};
    if (!cancel) return;
    PlaySheatheBurst(actor);
    if (OwnsSheatheCue(sheathing.cue) && Field(sheathing.cue.effect + 0x30) == actor.player &&
        Field(sheathing.cue.effect + 0x34) == 2) {
        auto& cue = motionRoute.bodyCue;
        cue = sheathing.cue;
        sheathing.cue = {};
        motionRoute.cueEpoch = valorEpoch.load(std::memory_order_acquire);
        if (!swordShape) {
            // The shared MHXX burst replaces the sustained light at entry.
            FadeSheatheCue(cue, 1.0f);
            StopAttackEmitters(cue);
        }
    }
}

bool MatchesMotionRoute(u32 player) {
    return player && player == motionRoute.actor.player && Same(motionRoute.actor, Blade(player)) &&
        (Field(motionRoute.actor.body + 0x370) & 0xffffff00u) == ((motionRoute.action << 16) | 0x400u);
}

bool IsSheatheCharge(u32 player) {
    return motionRoute.route == &sheatheSwordA && MatchesMotionRoute(player) &&
        enabled.load(std::memory_order_acquire) && Field<u16>(player + 0x244) == sheatheSwordA.row.second;
}

#include "valor_charge_light.inc"

void PlayChargeFlash(u32 player) {
    if (motionRoute.chargeCueSubmitted) return;
    motionRoute.chargeCueSubmitted = true;
    SubmitSheatheCue(player, valorSheatheChargeCue, 1, 0.0f, 0.8f);
    PlayValorEvent(motionRoute.actor, chargeFlashSound);
}

inline __attribute__((always_inline)) void TickSheatheChargeCue(u32 player) {
    if (regularCharge.actor.player) {
        if (regularCharge.actor.player == player) ActiveChargeLight(player);
        else if (player && Field(localPlayer) == player) CloseChargeLight();
    }
    // The charge burst is a one-shot. Its light still deforms below.
    if (!motionRoute.chargeCueSubmitted && motionRoute.route == &sheatheSwordA &&
        player && player == motionRoute.actor.player && Field<float>(player + 0x14) > 0.0f &&
        Field<float>(player + 0x28c) >= 50.0f && IsSheatheCharge(player)) PlayChargeFlash(player);
}

float SheatheLightProgress(float value) {
    if (value <= 0.0f) return 0.0f;
    if (value >= 1.0f) return 1.0f;
    return value * value * (3.0f - 2.0f * value);
}

void DeformSheatheCue(const SheatheCueOwner& cue, float compression, float opening,
                      const float (&stretch)[3], const float (&offset)[3]) {
    const u32 effect = cue.effect;
    struct LayerShape { float fold, spread, stretch, shift; };
    constexpr LayerShape shapes[] = {
        {0.26f, -0.08f, 0.18f, 1.50f}, // Ribbon.
        {0.12f,  0.10f, 0.06f, 0.75f}, // Core and flecks.
        {0.22f,  0.16f, 0.07f, 1.05f}, // Outer model.
    };
    const u32 records = Field(effect + 0x1f4);
    const u16 count = Field<u16>(effect + 0x1e4);
    if (!Heap(records) || count > 3) return;
    for (u32 i = 0; i < count; ++i) {
        const u32 group = records + 0x130 * i;
        const u32 descriptor = Field(group + 0x104);
        if (!Heap(descriptor)) continue;
        const u8 id = Field<u8>(descriptor);
        if (id >= 3) continue;
        const auto& shape = shapes[id];
        const float base = 1.0f - shape.fold * compression + shape.spread * opening;
        for (u32 axis = 0; axis < 3; ++axis) {
            // 0x269AD4 multiplies these per-instance axes by the owner's constant scale.
            Field<float>(group + 0xf0 + 4 * axis) =
                Field<float>(descriptor + 8 + 8 * axis) * (base + shape.stretch * stretch[axis]);
            Field<float>(group + 0x80 + 4 * axis) =
                Field<float>(descriptor + 0x20 + 4 * axis) + shape.shift * offset[axis];
        }
        // Each changing layer has its own Y scale. Keep the common anchor at the same height.
        if (cue.worldHeight) {
            const float y = Field<float>(effect + 0x64) * Field<float>(group + 0xf4);
            if (y > 0.01f) Field<float>(group + 0x84) += shoulderHeight / y;
        }
    }
}


void TickSheatheAttackCue(u32 player) {
    auto& cue = motionRoute.bodyCue;
    if (!cue.effect || !player || (player != motionRoute.actor.player && player != Field(localPlayer))) return;
    if (!MatchesMotionRoute(player) || !enabled.load(std::memory_order_acquire) ||
        motionRoute.cueEpoch != valorEpoch.load(std::memory_order_acquire) ||
        Field<s16>(motionRoute.actor.body + health) <= 0) {
        StopSheatheCue(cue);
        return;
    }
    if (!OwnsSheatheCue(cue)) {
        cue = {};
        return;
    }
    if (Field(cue.effect + 0x30) != player || Field(cue.effect + 0x34) != 2) {
        StopSheatheCue(cue);
        return;
    }
    const auto* route = motionRoute.route;
    if (route != &sheatheSwordX && route != &sheatheSwordA && route != &sheatheSwordARelease) {
        constexpr float overlapClocks = 6.0f;
        const float step = Field<float>(player + 0x14);
        if (step <= 0.0f) return;
        motionRoute.handoffClocks += step;
        if (motionRoute.handoffClocks >= overlapClocks)
            StopSheatheCue(cue);
        else
            FadeSheatheCue(cue, 1.0f - SheatheLightProgress(motionRoute.handoffClocks / overlapClocks));
        return;
    }
    if (Field<u16>(player + 0x244) != route->row.second) {
        if (Field<u8>(motionRoute.actor.body + 5)) StopSheatheCue(cue);
        return;
    }

    const float clock = Field<float>(player + 0x28c);
    const bool charging = route == &sheatheSwordA;
    const bool roundslash = route == &sheatheSwordX;
    const float fadeStart = roundslash ? 30.0f : 37.0f;
    const float fadeEnd = roundslash ? 70.0f : 55.0f;
    if (!charging && clock >= fadeEnd) {
        StopSheatheCue(cue);
        return;
    }
    if (charging)
        motionRoute.chargeLight = motionRoute.chargeCueSubmitted ? 1.0f : SheatheLightProgress((clock - 40.0f) / 10.0f);
    const float fade = charging ? 1.0f : 1.0f - SheatheLightProgress((clock - fadeStart) / (fadeEnd - fadeStart));
    const float firstRise = charging ? 0.0f : SheatheLightProgress(roundslash ? (clock - 10.0f) / 20.0f : clock / 17.0f);
    const float compression = motionRoute.chargeLight * (1.0f - firstRise);
    const float first = charging ? 0.0f :
        firstRise * (roundslash ? fade : 1.0f - SheatheLightProgress((clock - 17.0f) / 10.0f));
    const float second = charging || roundslash ? 0.0f : SheatheLightProgress((clock - 27.0f) / 10.0f) * fade;
    const auto& firstDirection = sheatheSwingDirections[roundslash ? 0 : 1];
    const auto& secondDirection = sheatheSwingDirections[2];
    float stretch[3], offset[3];
    for (u32 axis = 0; axis < 3; ++axis) {
        stretch[axis] = first * __builtin_fabsf(firstDirection[axis]) + second * __builtin_fabsf(secondDirection[axis]);
        offset[axis] = first * firstDirection[axis] + second * secondDirection[axis];
    }
    DeformSheatheCue(cue, compression, first + second, stretch, offset);
    const float strength = (1.0f - 0.50f * compression) * fade;
    if (!charging && clock >= fadeStart)
        FadeOwnedSheatheCue(cue, strength);
    else
        Native<0x00c2cd2c>(cue.effect, strength);
    StopAttackEmitters(cue);
}

extern "C" __attribute__((used, noinline))
void ValorSheatheChargeEffectPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = sheatheChargeEffectSite + 4;
    frame->next = frame->lr;
    const auto player = frame->r[4];
    if (IsSheatheCharge(player)) {
        frame->r[0] = 0;
        return;
    }
    if (ActiveChargeLight(player)) {
        if (regularCharge.pre) {
            frame->r[0] = 0;
            return;
        }
        const auto owner = SubmitSheatheCue(player, chargePreEffect, 1, 0.0f, 0.7f);
        if (owner) {
            regularCharge.confirm = TrackValorStateCue(owner, player);
            regularCharge.pre = true;
            if (!regularCharge.stockGeneration) PlayValorEvent(regularCharge.actor, chargePreSound);
            frame->r[0] = owner;
            return;
        }
    }
    frame->next = 0x00bee820;
}

extern "C" __attribute__((naked, used))
void ValorMotionRowNative() {
    asm volatile("push {r3-r9, lr}\nldr pc, =0x00b0cfd4\n");
}

extern "C" __attribute__((used, noinline))
void ValorMotionRowPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorMotionRowNative);
    const auto* route = motionRoute.route;
    if (!route || frame->r[1] != route->nativeRow || !MatchesMotionRoute(frame->r[0])) return;
    if ((route == &sheatheSwordX || route == &sheatheSwordARelease) &&
        !HasSheatheMotion(motionRoute.actor, route->row.second, 115)) return;
    frame->r[1] = u32(&route->row);
}

extern "C" __attribute__((used, noinline))
void ValorMorphWaitPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 player = frame->r[0];
    frame->lr = morphWaitSite + 4;
    frame->next = 0x00af1d90;
    if (motionRoute.route != &thirdMorph || !MatchesMotionRoute(player) ||
        Field<u16>(player + 0x244) != thirdMorph.row.first) return;
    if (Field<float>(player + 0x290) >= 20.0f && !Play(motionRoute.actor, thirdMorphReady)) return;
    // Keep the native opening phase until the added middle clip has played.
    frame->r[0] = 0;
    frame->next = frame->lr;
}

extern "C" __attribute__((naked, used))
void ValorThrustChargeNative(u32, u32) {
    asm volatile("push {r4-r11, lr}\nldr pc, =0x00caa95c\n");
}

extern "C" __attribute__((used, noinline))
void ValorThrustChargePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorThrustChargeNative);
    const u32 player = frame->r[0];
    const bool afterY = frame->r[1] == 1 && motionRoute.route == &sheatheSwordA;
    const bool afterThrust = frame->r[1] == 3 && motionRoute.route == &thrustToCharge;
    if ((!afterY && !afterThrust) || !MatchesMotionRoute(player)) {
        const auto actor = Blade(player);
        if (actor.player && frame->r[1] < 4 && !Field<u8>(actor.body + 5) &&
            Field<u8>(actor.weapon) == 1 && (ValorActive(actor) || StockLightActive())) {
            frame->next = frame->lr;
            ValorThrustChargeNative(player, frame->r[1]);
            if (Field<u8>(actor.body + 5)) BeginChargeLight(actor);
        }
        return;
    }
    const bool starting = Field<u8>(motionRoute.actor.body + 5) == 0;
    if (!starting && Field<u16>(player + 0x244) != motionRoute.route->row.second) return;
    if (!enabled.load(std::memory_order_acquire)) {
        if (!starting) Native<0x00b53cec>(player, 0x01029d90u, 0u);
        StopSheatheCue(motionRoute.bodyCue);
        motionRoute = {};
        return;
    }
    frame->next = frame->lr;
    if (starting) {
        ValorThrustChargeNative(player, frame->r[1]);
        // The native initializer installs its release table after requesting the motion.
        Native<0x00b53cec>(player, 0u, 0u);
    } else if (afterThrust ? Field<float>(player + 0x290) >= 40.0f
                           : Field<float>(player + 0x14) > 0.0f && Field<float>(player + 0x28c) >= 50.0f) {
        // W14 10:6D and 10:84 each issue effect shell 6 just before the forced strike.
        PlayChargeFlash(player);
        Native<0x00b05488>(player, 4u, 0x22u, 0u);
        Native<0x00ca7fc8>(player);
    }
}

extern "C" __attribute__((used, noinline))
void ValorAxeAdvancePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    // This call site is exclusive to the 4:30 advancing opener. Keep the native continuation.
    frame->lr = axeAdvanceSite + 4;
    frame->next = 0x00af55c4;
    if (frame->r[1] != 0x0582 || !enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[0]);
    if (actor.player && (Field(actor.body + 0x370) & 0xffffff00u) == 0x00300400u)
        frame->next = 0x00af54b4;
}

FRAME_REPLAY(ValorAxeAdvanceReplay, 0, ValorAxeAdvancePolicy)
FRAME_REPLAY(ValorThrustChargeReplay, 0, ValorThrustChargePolicy)
FRAME_REPLAY(ValorMotionRowReplay, 0, ValorMotionRowPolicy)
FRAME_REPLAY(ValorMorphWaitReplay, 0, ValorMorphWaitPolicy)
FRAME_REPLAY(ValorSheatheChargeEffectReplay, 0, ValorSheatheChargeEffectPolicy)
