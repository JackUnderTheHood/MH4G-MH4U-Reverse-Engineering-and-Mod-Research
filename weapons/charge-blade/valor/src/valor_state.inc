constexpr u32 valorHitSite = 0x00bd1adc, valorHitWord = 0xe5d40066;
constexpr u32 valorAttackSite = 0x00b55e08, valorAttackWord = 0xe59f018c;
constexpr u32 valorInitSite = 0x00cadf30, valorInitWord = 0xe5802000;
constexpr u32 valorPowerGateSite = 0x00ca7e54, valorPowerGateWord = 0xe1d126fe;
constexpr u32 valorPowerTierSite = 0x00ca7f0c, valorPowerTierWord = 0xe1d006fe;
constexpr u32 shieldChargeSite = 0x00caaed4, shieldChargeWord = 0xe5940e30;
constexpr u32 stockW14Profiles = 0x0102ace0;
constexpr u32 drawnWeapon = 0x6f9, health = 0x34c;
Hook valorHitHook, valorAttackHook, valorInitHook;
Hook valorPowerGateHook, valorPowerTierHook, shieldChargeHook;
std::atomic<u32> valorEpoch{0};

struct ValorHit {
    u16 serial, points;
};
struct ValorGauge {
    Actor actor;
    u32 epoch, charge;
    float decay, activation, weaponStart;
    u16 cancelAction;
    bool active;
    ValorHit hits[2];
    SheatheCueOwner startCues[2];
    u32 blueParts[2];
};
ValorGauge valorGauge{};

#include "valor_blue_shield.inc"
#include "valor_phial_visuals.inc"
#include "valor_axe_light.inc"

void StopValorStartCues() {
    for (auto& cue : valorGauge.startCues) StopSheatheCue(cue);
}

void ClearValor() {
    ResetBlueShield();
    StopValorStartCues();
    valorGauge = {};
    valorHud.store(0, std::memory_order_release);
}

bool ValorActive(const Actor& actor) {
    return enabled.load(std::memory_order_acquire) && valorGauge.active &&
        Same(valorGauge.actor, actor) && valorGauge.epoch == valorEpoch.load(std::memory_order_acquire);
}

// Native 4G owns the timer, tier, charge, guard result, and damage.
// Never set enabled or synthesize a blue gauge for this optional mode.
u32 RedMaterialSlot(const Actor& actor) {
    if (!actor.player) return 0;
    const u32 tier = Field<s16>(actor.body + 0x36e);
    return tier - 3u < 2 && Field<float>(actor.weapon + 0x60) > 0.f &&
           Field<s16>(actor.body + health) > 0 ? tier - 2 : 0;
}
bool NativeRed(const Actor& actor) { return RedMaterialSlot(actor) != 0; }
bool MixedRed(const Actor& actor) { return RedModeOn() && NativeRed(actor); }
bool ExtraRoutes(const Actor& actor) { return ValorActive(actor) || MixedRed(actor); }

bool SyncValor(const Actor& actor) {
    const u32 epoch = valorEpoch.load(std::memory_order_acquire);
    if (!enabled.load(std::memory_order_acquire) || !actor.player ||
        Field<s16>(actor.body + health) <= 0) {
        ClearValor();
        return false;
    }
    if (!Same(valorGauge.actor, actor) || valorGauge.epoch != epoch) {
        ClearValor();
        valorGauge.actor = actor;
        valorGauge.epoch = epoch;
    }
    return true;
}

void PublishValor() {
    const u32 state = hudVisible | (valorGauge.active ? hudBlueShield : 0) | valorGauge.charge;
    if (state == valorHud.load(std::memory_order_relaxed) &&
        valorGauge.actor.player == valorHudOwner.load(std::memory_order_relaxed)) return;
    valorHudOwner.store(valorGauge.actor.player, std::memory_order_relaxed);
    valorHud.store(state, std::memory_order_release);
}

void AddValor(const Actor& actor, u16 points) {
    if (!points || !SyncValor(actor)) return;
    auto& gauge = valorGauge;
    if (gauge.active) {
        const auto scaled = static_cast<u16>(points * valorActiveGain);
        points = scaled ? scaled : 1;
    }
    const u32 total = gauge.charge + points;
    gauge.charge = total < valorCapacity ? total : valorCapacity;
    gauge.decay = valorDecayPeriod;
    if (!gauge.active && gauge.charge == valorCapacity) {
        gauge.active = true;
        gauge.activation = valorActivationClock;
        gauge.weaponStart = valorWeaponStartClock;
    }
    PublishValor();
}

void NoteValorAction(const Actor& actor, u32 group, u32 action, bool sheatheAttack) {
    if (!Same(valorGauge.actor, actor)) return;
    if (group == 4 && sheatheAttack) {
        valorGauge.cancelAction = action + 1;
    } else if (group == 4 && valorGauge.cancelAction == 0x35 && action == 0x22) {
        valorGauge.cancelAction = 0x23; // Releasing the sword charge enters its native strike handler.
    } else {
        valorGauge.cancelAction = 0;
    }
}

bool IsSheatheFollowup(u32 player) {
    if (player != valorGauge.actor.player || !valorGauge.cancelAction ||
        !enabled.load(std::memory_order_acquire) ||
        valorGauge.epoch != valorEpoch.load(std::memory_order_acquire)) return false;
    const auto actor = Blade(player);
    return Same(valorGauge.actor, actor) &&
        (Field(actor.body + 0x370) & 0xffffff00u) ==
            (((valorGauge.cancelAction - 1u) << 16) | 0x400u);
}

void ClearNativeShield(const Actor& actor) {
    if (Field<s16>(actor.body + 0x36e) || Field<float>(actor.weapon + 0x60) != 0.0f) {
        Field<float>(actor.weapon + 0x60) = 0.0f;
        Native<0x00ca94f0>(actor.player, 0u);
    }
}

#include "valor_event_sound.inc"

bool PlayLocalValorSound(const Actor& actor, u32 request, u32 attachment) {
    const u32 sound = Field(0x00fad88c);
    if (!Heap(sound) || !Field(actor.player + 0xdf4)) return false;
    // Blade already identifies the local actor. Use the native unfiltered
    // selector when the controller's listener slot changes.
    Native<0x002f7f48>(sound, 0u, request, actor.player, attachment, 0xffu);
    return true;
}

void PlayValorActivation(const Actor& actor) {
    const u32 effect = SubmitSheatheCue(actor.player, valorActivationEffect, 1, 0.0f, 0.8f, 0x101);
    valorGauge.startCues[0] = TrackValorStateCue(effect, actor.player);
    if (PlayValorEvent(actor, valorStartSound)) PlayActivationVoice(actor);
    else PlayLocalValorSound(actor, 0x44, 0);
}

u32 ArtOwner();

struct HybridIcon { Actor actor; u32 epoch; float phase; u32 shieldRef, warningRef; };
HybridIcon hybridIcon{};
void SyncHybridShield(const Actor& actor, u32 slot, bool blue, bool release = false) {
    auto& h = hybridIcon;
    const bool warn = slot == 2 && !release && !blue;
    if (!blue && !warn && !h.shieldRef && !h.warningRef) return;
    // Slot 2 is the last 30 seconds' yellow warning (CA7C18, ED5570).
    // Keep the requested red/blue pair, then restore the warning when leaving hybrid.
    const auto model = actor.body + shieldModel;
    if (h.warningRef && !warn && !blue) {
        if (slot == 1) h.warningRef = 0;
        else SyncBluePart(actor, 1, false, h.warningRef, slot);
    }
    SyncBluePart(actor, 1, blue && slot && Field<u8>(actor.weapon) <= 1,
                 h.shieldRef, warn ? 1u : slot);
    // A busy slot or a streaming miss must not orphan the temporary red material.
    if (h.shieldRef) h.warningRef = 0;
    if (warn) {
        const u32 surface = BlueSurface(model);
        if (!surface) { h.warningRef = 0; return; }
        if (h.warningRef && Field(surface + 0x6c) == h.warningRef) return;
        const auto red = Field(model + 0xd84);
        if (!Heap(red) || Field(red) != 0x00e4c3b4 || !Heap(Field(red + 0x68)) ||
            !Heap(Field(red + 0x64)) || Native<0x00bcd068, u32>(red) != 1) return;
        const auto material = Native<0x00bcd05c, u32>(red, 0u);
        if (!Heap(material)) return;
        const auto ref = Field(material + 0x6c);
        if (!ref) return;
        if (Field(surface + 0x6c) != ref)
            Native<0x00af0174>(model, 1u, 9u);
        if (Field(surface + 0x6c) == ref) h.warningRef = ref;
    }
}
void ClearHybridIcon() {
    if (hybridIcon.shieldRef || hybridIcon.warningRef) {
        const auto actor = Blade(hybridIcon.actor.player);
        if (Same(actor, hybridIcon.actor)) SyncHybridShield(actor, RedMaterialSlot(actor), false, true);
    }
    hybridTintOwner.store(0, std::memory_order_release);
    hybridIcon = {};
}
void AdvanceHybridIcon(const Actor& actor, bool mixed) {
    u32 slot = mixed ? RedMaterialSlot(actor) : 0u;
    if (!slot) {
        if (hybridIcon.actor.player) ClearHybridIcon();
        return;
    }
    const u32 epoch = valorEpoch.load(std::memory_order_acquire);
    if (!Same(actor, hybridIcon.actor) || hybridIcon.epoch != epoch) {
        ClearHybridIcon();
        // Cleanup can call a native writer. Re-read the material tier afterwards.
        slot = RedMaterialSlot(actor);
        hybridIcon = {actor, epoch, 0.f, 0, 0};
    }
    // Player time, not HUD redraws or real time. Start each charge in red.
    const float dt = Field<float>(actor.player + 0x14);
    if (!(dt > 0 && dt < 120.f)) return;
    const bool old = hybridIcon.phase >= 60.f;
    hybridIcon.phase += dt;
    if (hybridIcon.phase >= 120.f) hybridIcon.phase -= 120.f;
    const bool blue = hybridIcon.phase >= 60.f;
    SyncHybridShield(actor, slot, blue);
    if (blue != old) hybridTintOwner.store(blue ? actor.player : 0u, std::memory_order_release);
}

void TickValor(u32 player) {
    const u32 local = Field(localPlayer);
    if (!player || (player != local && player != valorGauge.actor.player && player != ArtOwner())) return;
    const bool full = enabled.load(std::memory_order_acquire);
    const bool mixed = !full && RedModeOn();
    const bool icon = mixed || hybridIcon.actor.player;
    if (!full && !icon && !valorGauge.actor.player && !ArtOwner() && !ArtsOn()) return;
    const auto actor = Blade(player);
    if (icon && player == local) AdvanceHybridIcon(actor, mixed);
    // A style change can retire the Valor meter without touching the
    // local Art meter, its assignments or the native red shield.
    if (player == local || player == ArtOwner())
        PublishArt(actor.player ? actor : ArtActor(player));
    if (player != local && player != valorGauge.actor.player) return;
    if (!full) {
        if (valorGauge.actor.player) ClearValor();
        return;
    }
    if (!SyncValor(actor)) return;
    ClearNativeShield(actor);
    auto& gauge = valorGauge;
    const float step = Field<float>(player + 0x14);
    if (step > 0.0f) {
        if (gauge.active) {
            if (gauge.decay > 0.0f) gauge.decay -= step * valorDecayRate;
            if (gauge.decay <= 0.0f) {
                gauge.charge = gauge.charge > valorActiveDecay ? gauge.charge - valorActiveDecay : 0;
                gauge.active = gauge.charge != 0;
                gauge.decay = valorDecayPeriod;
                if (!gauge.active) {
                    StopValorStartCues();
                    if (gauge.activation <= 0.0f) {
                        SubmitSheatheCue(player, valorEndEffect, 1, 0.0f, 0.8f, 0x101);
                        PlayValorEvent(actor, valorStopSound);
                    }
                }
            }
        }
        if (gauge.active) {
            if (gauge.activation > 0.0f) {
                gauge.activation -= step;
                if (gauge.activation <= 0.0f) PlayValorActivation(actor);
            }
            if (gauge.weaponStart > 0.0f) {
                gauge.weaponStart -= step;
                const auto form = Field<u8>(actor.weapon);
                if (gauge.weaponStart <= 0.0f && Field<u8>(actor.body + drawnWeapon) == 1 && form <= 1) {
                    const u32 shield = actor.body + shieldModel;
                    PlayValorEvent(actor, valorWeaponSound);
                    if (Field(shield) == weaponModelVtable)
                        gauge.startCues[1] = TrackValorStateCue(SubmitValorEffect(shield, true, valorWeaponEffect), shield);
                }
            }
        } else {
            gauge.activation = gauge.weaponStart = 0.0f;
        }
    }
    if (gauge.active || gauge.blueParts[0] || gauge.blueParts[1])
        SyncBlueShield(actor, gauge.active && gauge.weaponStart <= 0.0f);
    PublishValor();
}

extern "C" __attribute__((used, noinline))
void ValorTickPlayer(u32 player) {
    if (!player) return;
    TickValor(player);
    TickAxeLight(player);
    if (liveMarkers | liveSequences) TickPhialMarkers(player);
    TickSheatheCue(player);
    TickSheatheChargeCue(player);
    TickSheatheAttackCue(player);
}

extern "C" __attribute__((used, noinline))
void ValorShieldChargePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const auto player = frame->r[4];
    // The switch can be enabled after the native charging animation has started.
    if (enabled.load(std::memory_order_acquire)) {
        const auto actor = Blade(player);
        if (actor.player) {
            ClearNativeShield(actor);
            frame->next = 0x00cab140;
            return;
        }
    }
    frame->r[0] = Field(player + 0xe30);
    frame->next = shieldChargeSite + 4;
}

FRAME_REPLAY(ValorShieldChargeReplay, 0, ValorShieldChargePolicy)

extern "C" __attribute__((used, noinline))
void ValorInitPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 player = frame->r[0];
    Field(player) = frame->r[2];
    frame->next = valorInitSite + 4;
    ArtReplaced(player);
    if (player == ArtOwner()) ResetArtMeter();
    if (player == hybridIcon.actor.player) ClearHybridIcon();
    if (player == valorGauge.actor.player) ClearValor();
}

// Native profile addresses are validated independently for each region.
template<unsigned N> u32 LookupArtRow(u32 delta, const u8 (&points)[N]) {
    return delta < 40*N && !(delta % 40) ? points[delta/40] : 0;
}
u32 WeaponArtPoints(u32 kind, u32 profile) {
    switch (kind) {
    case 0: { static constexpr u8 p[] = {0,48,44,32,24,12,48,10,65,80,100,18,52,48,72,90,120,48,52,60,80,18}; return LookupArtRow(profile - 0x1013bd0u, p); }
    case 1: { static constexpr u8 p[] = {0,14,13,10,20,18,21,14,20,8,16,14,19,24,20,18,20,34}; return LookupArtRow(profile - 0x1014d10u, p); }
    case 2: { static constexpr u8 p[] = {0,15,42,20,90,20,25,20,15,76,20,10,10,40,40,60,20,42,65,70,80,20,40,36,20,15,20,90,60,15,90,10,10,40,20}; return LookupArtRow(profile - 0x1016bd8u, p); }
    case 3: { static constexpr u8 p[] = {0,20,27,25,22,27,20,16,50,30,25,50,50,20,14,16,50}; return LookupArtRow(profile - 0x1018b58u, p); }
    case 5: case 6: case 15: case 4: { static constexpr u8 p[] = {0,2,5}; return LookupArtRow(profile - 0x1019d90u, p); }
    case 7: { static constexpr u8 p[] = {0,26,14,14,26,18,18,24,28,16,30,12,14,34,26,30,16,12,36,8,20,18,30,18,24,10,24,24,24,42,42}; return LookupArtRow(profile - 0x101c1f0u, p); }
    case 8: { static constexpr u8 p[] = {0,50,23,32,19,22,22,22,22,32,25,28,80,50,13,28,55,28,36,40,30,55,50,40,32,25,28,13,28,23,23}; return LookupArtRow(profile - 0x101d9c8u, p); }
    case 9: { static constexpr u8 p[] = {0,21,24,16,25,28,27,28,200,64,80,38,22,40}; return LookupArtRow(profile - 0x101fad0u, p); }
    case 10: { static constexpr u8 p[] = {2,4,4}; return LookupArtRow(profile - 0x1021e48u, p); }
    case 11: { static constexpr u8 p[] = {0,8,7,10,10,13,13,7,18,12,7,7,7,18,18,16,6,8,16,6,8,29,4,4,30,7,7,7,10,9,12,4,8,4,8,12,12,18,6,10,18,6,10,8,8,20,20,16,6,8,16,6,8,18,6,10,18,6,10,8,8,10,13,12,15,15,12,23,23,10,10,7,7,16,16,7,7,7,7,10,20,7,16,10,10,6,6}; return LookupArtRow(profile - 0x1023448u, p); }
    case 12: { static constexpr u8 p[] = {0,33,30,10,30,15,45,30,33,27,45,40,35,35,20,35,30,20,25,36,12,22,27,27}; return LookupArtRow(profile - 0x1026138u, p); }
    case 13: { static constexpr u8 p[] = {0,21,25,23,12,10,21,17,21,17,13,23,27,23,15,9,17,15,27,10,17,15,21,13,11,25,21,35,25,13,15,7,7,25}; return LookupArtRow(profile - 0x1028000u, p); }
    default: return 0;
    }
}

// Only the local shell owner is eligible. A delayed shot retains its original
// type at +FD, independent of the weapon's next selected pouch slot.
u32 ShellArtPoints(const Actor& actor, u32 record) {
    const u32 src = Field(record + 0xc);
    if (!Heap(src)) return 0;
    const u32 kind = ArtKind(actor);
    if (kind == 13 && Field<u8>(record + 0x10) == 7 && record == src + 0xea0 &&
        Field(src + 0xc2c) == actor.player) {
        const u32 mv = Field<u16>(record + 0x38);
        return mv == 45 ? 22 : mv == 80 ? 60 : 0;
    }
    if (Field<u8>(record + 0x10) != 2 || Field(src + 0x134) != actor.player) return 0;
    const u32 vt = Field(src), type = Field<u8>(src + 0xfd);
    if (vt == 0xe4cd68u && (kind == 4 || kind == 5 || kind == 6 || kind == 15)) {
        static constexpr u8 shot[] = {12,24,10,6,6,5,5,5,5,4,4,4,6,6,6,14,14,14,14,6,0,0,20,30,20,30,20,30,0,0,0,17,21,25,2,0,0,0,0,20,30,20,25,25,8,10};
        return type < sizeof(shot) ? shot[type] : 0;
    }
    if (kind == 10) {
        if (vt == 0xe4d3f8u) {
            static constexpr u8 arrow[] = {24,8,6,4,8,6,6,8,10,12,8,8,8,8,8,12,20};
            return type < sizeof(arrow) ? arrow[type] : 0;
        }
        if (vt == 0xe4d708u) {
            static constexpr u8 arc[] = {18,3,3,3,3,3,3};
            return type < sizeof(arc) ? arc[type] : 0;
        }
    }
    if (kind == 9 && vt == 0xe4d158u && type < 7) {
        const u32 level = Field<u8>(actor.weapon + 0x16c);
        if (level >= 15) return 0;
        if (type == 3) return 50;
        static constexpr u8 fire[] = {20,40,30};
        return fire[level % 3];
    }
    return 0;
}

extern "C" __attribute__((used, noinline))
void ValorAttackPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[0] = Field(0x00b55f9c);
    frame->next = valorAttackSite + 4;
    const auto actor = ArtActor(frame->r[5]);
    const u32 record = frame->r[4];
    if (!actor.player || (record != actor.weapon + hitSlot && record != actor.weapon + hitSlot + hitStride) ||
        Field<s16>(actor.body + health) <= 0) return;
    if (!BladeArt(actor)) {
        if (ArtsOn()) RecordArt(actor, record != actor.weapon + hitSlot, Field<u16>(record + 0x34),
                                WeaponArtPoints(ArtKind(actor), frame->r[7]));
        return;
    }
    const bool full = enabled.load(std::memory_order_acquire) && SyncValor(actor);
    if (!full && !ArtsOn()) return;
    const u32 slot = record != actor.weapon + hitSlot;
    const u32 profile = frame->r[7];
    u16 points = 0, artPoints = 0;
    if (profile >= stockW14Profiles &&
        profile < stockW14Profiles + sizeof(valorHitPoints) / sizeof(valorHitPoints[0]) * 40 &&
        (profile - stockW14Profiles) % 40 == 0) {
        const auto index = (profile - stockW14Profiles) / 40;
        const u32 action = (Field(actor.body + 0x370) >> 16) + 1;
        const bool cancel = full && valorGauge.cancelAction == action;
        artPoints = artProfilePoints[index][cancel];
        points = valorHitPoints[index][cancel];
        if (cancel && action == 0x26 && index == 0x0d) {
            points = valorMorphPoints;
            artPoints = artMorphPoints;
        } else if (!cancel && full && valorGauge.active) {
            // The W14 selector uses HDP 4A..4F only for an ordinary blue-shield terminal.
            // The Y route has its own rows 44..49 even while blue.
            if (action == 0x2f && index == 0x15) artPoints = artBlueAed;
            if (action - 0x3c <= 1 && index - 0x1b <= 3) {
                artPoints = artBlueSaed[index - 0x1b];
                if (index == 0x1d) points = valorBlueEmptySaedFirst;
                if (index == 0x1e) points = valorBlueEmptySaedSecond;
            }
        }
        if (full && !slot && ((action == 0x3c && index == 0x1b) || (action == 0x3d && index == 0x1d))) {
            // MHXX SAED shares ED III's extended axe shape for the first hit.
            Field(record + 0x80) = u32(hitShapes[1]);
        }
    } else if (profile == u32(sawProfile)) {
        points = sawValor;
    } else if (profile == u32(&hitProfiles[slot])) {
        points = valorThirdHitPoints[slot];
        artPoints = artThirdPoints[slot];
    }
    const u16 serial = Field<u16>(record + 0x34);
    if (full) valorGauge.hits[slot] = {serial, points};
    RecordArt(actor, slot, serial, artPoints);
}

extern "C" __attribute__((used, noinline))
void ValorHitPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 record = frame->r[4];
    frame->r[0] = Field<u8>(record + 0x66);
    frame->next = valorHitSite + 4;
    if (frame->r[0] != 1 || (frame->r[6] != ArtOwner() && frame->r[6] != valorGauge.actor.player)) return;
    const auto actor = ArtActor(frame->r[6]);
    const auto damage = Field<s32>(u32(frame) + sizeof(*frame) + 0x24);
    if (!actor.player || Field(record + 0x68) != actor.player || damage <= 0) return;
    if (!BladeArt(actor)) {
        if (actor.player != ArtOwner()) return;
        if (Field(record + 0x0c) == actor.player) CreditArt(actor, Field<u16>(record + 0x34));
        else GainArt(actor, ShellArtPoints(actor, record));
        return;
    }
    if (Field(record + 0x0c) != actor.player) return;
    const auto serial = Field<u16>(record + 0x34);
    if (Field(record + 0x80) == u32(sawShape)) SawContact(actor, record, serial);
     if (actor.player == ArtOwner()) CreditArt(actor, serial);
    if (!enabled.load(std::memory_order_acquire) || !Same(valorGauge.actor, actor) ||
        valorGauge.epoch != valorEpoch.load(std::memory_order_acquire)) return;
    for (const auto& hit : valorGauge.hits) {
        if (hit.points && hit.serial == serial) {
            AddValor(actor, hit.points);
            break;
        }
    }
}

// Blue uses the charged branch at the native damage and high-output selectors.
s32 EffectiveShieldTier(u32 player, u32 shieldStatus) {
    return ValorActive(Blade(player)) ? 3 : Field<s16>(shieldStatus + 0x6e);
}

extern "C" __attribute__((used, noinline))
void ValorPowerGatePolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[2] = EffectiveShieldTier(frame->r[4], frame->r[1]);
    frame->next = valorPowerGateSite + 4;
}

extern "C" __attribute__((used, noinline))
void ValorPowerTierPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[0] = EffectiveShieldTier(frame->r[4], frame->r[0]);
    frame->next = valorPowerTierSite + 4;
}

FRAME_REPLAY(ValorInitReplay, 0, ValorInitPolicy)
FRAME_REPLAY(ValorAttackReplay, 0, ValorAttackPolicy)
FRAME_REPLAY(ValorHitReplay, 0, ValorHitPolicy)
FRAME_REPLAY(ValorPowerGateReplay, 0, ValorPowerGatePolicy)
FRAME_REPLAY(ValorPowerTierReplay, 0, ValorPowerTierPolicy)

// Capture stun at the same time as the native phial calculation. Leave
// HP damage, exhaust, shield timers and delayed detonation ownership alone.
constexpr u32 blueImpactSite = 0xc60ab8;
Hook blueImpactHook;
extern "C" __attribute__((used, noinline))
void ValorImpactKOPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 shell = frame->r[4];
    Field(shell + 0x278) = frame->r[7];
    frame->next = blueImpactSite + 4;
    if (!enabled.load(std::memory_order_acquire) || !valorGauge.active) return;
    const u32 type = Field<u8>(shell + 0xfd);
    if ((type != 1 && type != 3) || Field(shell + 0x28c) != 0 ||
        Field<u8>(shell + 0x272) != 30) return;
    if (ValorActive(Blade(Field(shell + 0x134)))) Field<u8>(shell + 0x272) = 40;
}
FRAME_REPLAY(ValorImpactKOReplay, 0, ValorImpactKOPolicy)
