// W14 installs a per-action PSL mask at 015A5E6C. The zero mask in the
// file is replaced before 0063EAD4 walks the intervals. These are motion
// clocks, independent of the hit event and the subsequent shell lifetime.
constexpr char axeLightNormal[] = "effect\\efl\\wp\\gaxe\\valor_axe_010";
constexpr char axeLightStrong[] = "effect\\efl\\wp\\gaxe\\valor_axe_012";
constexpr char axeLightWind[] = "effect\\efl\\wp\\gaxe\\valor_axe_008";
constexpr u16 dischargeMotion = 0x057d;
constexpr u8 dischargeWind = 3; // Owner tag. PEL 555 selects the list with mask 0x400.
struct AxeLight {
    Actor actor;
    SheatheCueOwner owner;
    u32 epoch, move;
    u16 motion;
    u8 variant;
};
AxeLight axeLight{};

void CloseAxeLight() {
    StopSheatheCue(axeLight.owner);
    axeLight = {};
}

bool AxeLightWindow(const Actor& actor, u32 move, u16 motion, float now) {
    if (!(now >= 0.0f) || Field<u8>(actor.weapon) != axeForm ||
        Field<u8>(actor.body + drawnWeapon) != 1 || Field<s16>(actor.body + health) <= 0)
        return false;
    const u8 phase = Field<u8>(actor.body + 5);
    // The 057D release is handled once by TickAxeLight.
    // InterceptAxeFlash never replaces a stock SAED flash.
    // MH4G selects the loaded AED handler separately.
    if (motion == 0x058a)
        return move == 0x002e0400u && phase == 1 && now > 39.f && now <= 64.f;
    const bool second = move == 0x00070400u || move == 0x00130400u || move == 0x001d0400u;
    if (motion == swingIII)
        return second && phase == 2 && Same(actor, session.actor) &&
            session.chain.stage == swing && session.chain.spent && now > 16.f && now <= 82.f;
    // Body +6 latches the debit. Inventory may already be zero or may
    // still be full on a no-debit X step. Never use current stock here.
    if (Field<u8>(actor.body + 6) != 1 || now <= 10.f) return false;
    const bool first = move == 0x00140400u || move == 0x00270400u || move == 0x002f0400u;
    if (phase == 2) {
        if (second && motion == normalSwing) return now <= 101.f;
        return first && motion == 0x0588 && now <= 50.f;
    }
    if (phase != 1) return false;
    if (motion == 0x0577) return (move == 0x002f0400u || move == 0x00130400u) && now <= 38.f;
    if (motion == 0x0594) return move == 0x00270400u && now <= 34.f;
    if (motion == 0x058d) return move == 0x00130400u && now <= 54.f;
    return motion == slamReady && move == 0x00070400u && now <= 40.f;
}

// CA8678 counts down in game updates. ED II may request its flash at
// clock 10, before the first W14 interval opens. Hold only that local
// visual until admission. Native sound 47 stays on its original update.
// No borrowed ParticleRequest or effect-manager pointer is retained.
struct DeferredFlash { Actor actor; u32 move, epoch, variant; };
DeferredFlash earlyFlash{};

__attribute__((noinline)) bool InterceptAxeFlash(const ParticleRequest& stock) {
    if (stock.category != 0x10 || stock.index || stock.flags != 1 ||
        (stock.variant != 1 && stock.variant != 2)) return false;
    const auto actor = Blade(Field(localPlayer));
    if (!actor.player || stock.parent != actor.body + swordModel ||
        stock.variant != 1u + Field<u8>(actor.weapon + 0x16c)) return false;
    const u32 move = Field(actor.body + 0x370);
    const u16 motion = Field<u16>(actor.player + 0x244);
    // The super discharge is an added sweep. Never intercept its native lights.
    if (motion == dischargeMotion) return false;
    const auto epoch = phialLightGeneration.load(std::memory_order_acquire);
    const float now = Field<float>(actor.player + 0x28c);
    if (Same(actor, axeLight.actor) && move == axeLight.move && motion == axeLight.motion &&
        epoch == axeLight.epoch && stock.variant == axeLight.variant)
        return AxeLightWindow(actor, move, motion, now) && OwnsSheatheCue(axeLight.owner);
    if (!(now >= 0.f) || Field<u8>(actor.weapon) != axeForm ||
        Field<u8>(actor.body + drawnWeapon) != 1 || Field<s16>(actor.body + health) <= 0 ||
        Field<u8>(actor.body + 6) != 1) return false;
    // The 05BD return, 05BC sheathe entry and 05B3 step have no active
    // axe list. Their stock countdown can finish before 0586 or 0588
    // is selected. Preserve the debit across that in-action handoff.
    const bool lead = Field<u8>(actor.body + 5) == 1 &&
        ((move == 0x00130400 && (motion == 0x05bd || motion == 0x05bc)) ||
         (move == 0x00140400 && motion == 0x05b3));
    if (!lead && !AxeLightWindow(actor, move, motion, now > 16.f ? now : 17.f)) return false;
    earlyFlash = {actor, move, epoch, stock.variant};
    return true;
}

void RestoreEarlyFlash(const Actor& actor, u32 manager, u32 variant) {
    if (!variant || !Heap(manager)) return;
    ParticleRequest stock{};
    Native<0x00bf2ed4>(&stock);
    stock.category = 0x10;
    stock.index = 0;
    stock.flags = 1;
    stock.variant = variant;
    stock.selector = 0;
    stock.parent = actor.body + swordModel;
    Native<0x00bee820>(manager, &stock);
}

void TickAxeLight(u32 player) {
    if (player != Field(localPlayer) && player != axeLight.actor.player) return;
    // Only skip when no delayed or active flash can need cleanup. This
    // range includes every eligible player motion in AxeLightWindow.
    if (!axeLight.actor.player && !earlyFlash.actor.player) {
        if (!Heap(player)) return;
        const auto motion = Field<u16>(player + 0x244);
        // Only these W14 motions can enter AxeLightWindow. Any pending owner
        // bypasses this filter so an interrupt always runs its restoration.
        constexpr u32 axeMotions = (1u << (0x0577-0x0577)) | (1u << (normalSwing-0x0577)) |
            (1u << (dischargeMotion-0x0577)) | (1u << (0x0588-0x0577)) | (1u << (0x058a-0x0577)) |
            (1u << (0x058d-0x0577)) | (1u << (slamReady-0x0577)) | (1u << (0x0594-0x0577));
        const u32 bit = u32(motion) - 0x0577u;
        if (motion != swingIII && (bit >= 32 || !(axeMotions & (1u << bit)))) return;
        // No owner or deferred stock flash exists. Reject the long lead-in and
        // recovery without walking a weapon or touching the effect manager.
        if (motion == dischargeMotion) {
            const float t = Field<float>(player + 0x28c);
            if (!(t > 40.f && t <= 110.f)) return;
        }
    }
    const auto actor = Blade(player);
    // There is no work left when the live actor cannot be resolved. Never
    // leave an old owner or a captured flash behind when a setting changes.
    if (!actor.player || !installed.load(std::memory_order_acquire)) {
        if (earlyFlash.actor.player) earlyFlash = {};
        if (axeLight.actor.player) CloseAxeLight();
        return;
    }
    const u16 motion = Field<u16>(player + 0x244);
    const bool release = motion == dischargeMotion;
    const auto epoch = (release ? spinLightGeneration : phialLightGeneration).load(std::memory_order_acquire);
    if (!(epoch & 1u)) {
        if (earlyFlash.actor.player) earlyFlash = {};
        if (axeLight.actor.player) CloseAxeLight();
        return;
    }
    const u32 move = Field(actor.body + 0x370);
    if (earlyFlash.actor.player && (release || !Same(actor, earlyFlash.actor) ||
        move != earlyFlash.move || epoch != earlyFlash.epoch)) earlyFlash = {};
    const float now = Field<float>(player + 0x28c);
    // Read the entry snapshot once. A stock debit at 108 cannot change this choice.
    bool tail = false;
    bool wind = false;
    bool live;
    if (release) {
        const bool valid = now > 40.f && Field<u8>(actor.body + 5) == 1 &&
            Field<u8>(actor.weapon) == axeForm && Field<u8>(actor.body + drawnWeapon) == 1 &&
            Field<s16>(actor.body + health) > 0;
        tail = valid && now > 110.f;
        const u8 entry = valid && !tail ? Field<u8>(actor.body + 6) : 0xffu;
        live = entry <= 6 && (move == 0x003b0400u || move == 0x003c0400u);
        wind = entry == 0;
    } else {
        live = AxeLightWindow(actor, move, motion, now);
    }
    const u8 type = live ? Field<u8>(actor.weapon + 0x16c) : 0xffu;
    const u8 variant = type > 1 ? 0 : wind ? dischargeWind : type + 1;

    if (axeLight.actor.player) {
        if (live && variant && Same(actor, axeLight.actor) && epoch == axeLight.epoch &&
            move == axeLight.move && motion == axeLight.motion && variant == axeLight.variant &&
            !axeLight.owner.fading) {
            return;
        }
        // PEL 555 has stop mode zero. Only the normal end gets the native
        // short tail. Interrupted or disabled swings close the draw gate now.
        if (tail && axeLight.variant == dischargeWind &&
            move == axeLight.move && epoch == axeLight.epoch && Same(actor, axeLight.actor) &&
            OwnsSheatheCue(axeLight.owner)) {
            auto& cue = axeLight.owner;
            if ((Field(cue.effect + 4) & 7u) != 3u) {
                if (!cue.fading) {
                    Native<0x00ae8f30>(cue.effect);
                    cue.fading = true;
                }
                return;
            }
            axeLight = {};
            return;
        }
        CloseAxeLight();
    }
    if (!live || !variant) return;
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager)) return;
    // The original scheduler waits for a clock advance on a mid-motion start.
    if (Field<float>(player + 0x28c) <= Field<float>(player + 0x290)) return;
    // PEL 555, 600/601 and 610/611 are oriented at joint 8, the common mount of
    // the assembled blade and shield. This is an offset in the rotating basis.
    const auto fallback = earlyFlash.variant == variant ? earlyFlash.variant : 0u;
    earlyFlash = {};
    axeLight = {actor, {}, epoch, move, motion, variant};
    ParticleRequest request{};
    Native<0x00bf2ed4>(&request);
    request.flags = release ? 2u : 1u;
    request.variant = wind ? 0x400u : variant;
    for (auto& axis : request.scale) axis = 1.0f;
    if (wind) {
        // W14 PEL 555 rotates its elliptical mesh 180 degrees about local Z.
        request.scale[0] = request.scale[2] = 1.2f;
        request.scale[1] = 0.5f;
        const float turn = 3.14159265358979323846f;
        __builtin_memcpy(request.transformEnd + 12, &turn, sizeof(turn));
    }
    request.localOffset[0] = request.localOffset[1] = 10.f;
    request.localOffset[2] = 230.f;
    request.selector = 0;
    request.parent = player;
    request.tail[0] = 8;
    const char* path = wind ? axeLightWind :
        (release || motion == swingIII) ? axeLightStrong : axeLightNormal;
    const u32 effect = SubmitPrivateValorEffect(manager, request, path);
    if (!Heap(effect) || Field(effect) != 0x00e4cb28) {
        RestoreEarlyFlash(actor, manager, fallback);
        return;
    }
    const auto owner = TrackValorStateCue(effect, player);
    if (owner.index >= 256 || Field(manager + 0x1f8 + 4 * owner.index) != effect ||
        owner.manager != manager || Field(effect + 0x34) != 8 ||
        !(Field(effect + 0x118) & 0x01000000u) || !Field(effect + 0x1f0)) {
        RetireSheatheCue(effect);
        RestoreEarlyFlash(actor, manager, fallback);
        return;
    }
    axeLight.owner = owner;
}
