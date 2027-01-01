struct ArtHit { u16 serial, points; };
struct ArtMeter {
    Actor actor;
    u32 choice, charge[2];
    ArtHit hits[2];
    u32 queuedTable, resource, queuedType;
    bool resources;
    u32 generation, saw, kind;
    u32& Amount(u32 type) { return type == 3 ? saw : charge[type-1]; }
};
struct ArtPlayback {
    Actor actor;
    u32 choice, epoch, facing;
    u16 motion;
    u16 events;
    SheatheCueOwner wind;
    u32 kind;
};
ArtMeter artMeter{};
ArtPlayback artPlayback{};
constexpr u32 artCarrier = 6u << 16;


constexpr u32 artFullRequest = 0x104;

constexpr char artStartFx[] = "effect\\efl\\wp\\gaxe\\va_start";
constexpr char artWindFx[] = "effect\\efl\\wp\\gaxe\\va_wind";
constexpr char artLandFx[] = "effect\\efl\\wp\\gaxe\\va_land";
constexpr char artFinishFx[] = "effect\\efl\\wp\\gaxe\\va_finish";

void PlayArtSound(const Actor& actor, u32 request) {
    const u32 sound = Field(0x00fad88c);
    if (Heap(sound) && Field(actor.player + 0xe08))
        Native<0x002f7f48>(sound, 5u, request, actor.player, 0u, 0xffu);
}

void FadeArtLight(SheatheCueOwner& cue) {
    if (!cue.fading && OwnsSheatheCue(cue)) {
        // Close both repeating emitters. Keep the already born particles for their own lifetimes.
        Native<0x00c2cf0c>(cue.effect, 0u);
        Native<0x00ae8f30>(cue.effect);
        cue.fading = true;
    }
}

#include "valor_shield_saw.inc"

void EndArtPlayback() {
    if (artPlayback.motion == sawMotion) EndSaw();
    StopSheatheCue(artPlayback.wind);
    artPlayback = {};
}

__attribute__((noinline,used)) void StopArtWind() { FadeArtLight(artPlayback.wind); }

void ArtLanding(u32 player) {
    const u32 manager = Field(0x01037c24);
    if (!Heap(manager)) return;
    // PEL type 2 samples joint -1 once (XX 35403C, 354DFC). CE51FC maps it to the root matrix.
    ParticleRequest request{};
    Native<0x00bf29d8>(&request);
    request.flags = 0x100;
    request.variant = 0x10;
    for (unsigned i = 0; i < 3; ++i) {
        request.localOffset[i] = Field<float>(player + 0xe0 + 4 * i);
        request.scale[i] = 0.7f;
    }
    SubmitPrivateValorEffect(manager, request, artLandFx, true);
}

// The common Art shell and the co_6 wind share a number in different PEL sections.
u32 SubmitTravelWind(const Actor& actor) {
    const auto manager = Field(0x01037c24);
    if (!Heap(manager)) return 0;
    ParticleRequest request{};
    Native<0x00bf29d8>(&request);
    request.flags = 0x101;
    request.variant = 0x800000;
    for (auto& axis : request.scale) axis = 1.0f;
    request.selector = 1;  // Keep request rotation when resolving the joint matrix.
    request.parameters[0] = 1;
    request.parent = actor.player;
    request.tail[0] = 0;
    const float yaw = Field<u16>(actor.body + 0x24) * (6.2831853071795864769f / 65536.f);
    __builtin_memcpy(request.transformEnd + 8, &yaw, sizeof(yaw));
    return SubmitPrivateValorEffect(manager, request, artWindFx);
}

void TickArtEffects(const Actor& actor, u16 motion) {
    auto& events = artPlayback.events;
    const u32 relevant = motion == 0x05b4 ? 7u : motion == 0x05b6 ? 2u : 1u;
    if ((events & relevant) == relevant) return;
    const float clock = Field<float>(actor.player + 0x28c);
    if (!(events & 1) && motion != 0x05b6 && clock >= 10.0f) {
        events |= 1;
        // PEL 1:800 uses joint 0 for translation and the travel heading for orientation.
        // Both native games keep yaw fixed during this part of the dash.
        const auto effect = SubmitTravelWind(actor);
        auto cue = TrackValorStateCue(effect, actor.player);
        if (cue.effect) {
            if (cue.index < 256 && Field(cue.manager + 0x1f8 + 4 * cue.index) == cue.effect &&
                (Field(effect + 0x118) & 0x01000000) && Field(effect + 0x1f0))
                artPlayback.wind = cue;
            else RetireSheatheCue(effect);
        }
    }
    if (!(events & 2) && ((motion == 0x05b4 && clock >= 42.0f) || (motion == 0x05b6 && clock >= 1.0f))) {
        events |= 2;
        // The one-update ground pulse has finite emitters. Do not restart it on a repeated clock.
        ArtLanding(actor.player);
    }
    if (!(events & 4) && motion == 0x05b4 && clock >= 60.0f) {
        events |= 4;
        StopArtWind();
    }
}



bool ArtMotions(const Actor& actor) {
    const u32 bank = Field(actor.player + 0xc18);
    if (!Heap(bank)) return false;
    constexpr u32 lengths[] = {79, 43, 37};
    for (u32 slot = 0; slot < 3; ++slot) {
        const auto h = Native<0x00cbc69c, u32>(bank, 0xb4u + slot);
        if (!Heap(h) || Field(h + 4) != 21 || Field(h + 8) != lengths[slot] ||
            Field(h + 12) != 0xffffffff || Field(h + 48) != 0x800000) return false;
    }
    return true;
}

u32 ArtOwner() { return artMeter.actor.player; }

void ResetArtMeter() {
    artMeter = {};
    artHud.store(0, std::memory_order_release);
    sawHud.store(0, std::memory_order_relaxed);
    artHudOwner.store(0, std::memory_order_relaxed);
}

__attribute__((noinline)) bool RefreshArtLoadout(const Actor& actor, u32 generation, u32 resource, u32 map) {
    if (!Same(artMeter.actor, actor) || artMeter.kind != ArtKind(actor) || resource != artMeter.resource || generation != artMeter.generation) {
        ResetArtMeter();
        artMeter.actor = actor;
        artMeter.kind = ArtKind(actor);
        artMeter.generation = generation;
        artMeter.resource = resource;
        artMeter.resources = false;
    }
    if (!artMeter.resources && Heap(resource) && (map & 255u)) artMeter.resources = ArtMotions(actor);
    if (map != artMeter.choice) {
        if (!ArtLoadout(map)) { ResetArtMeter(); return false; }
        for (u32 type = 1; type <= artLimit; ++type)
            if (FindSlot(map, type) == emptySlot || FindSlot(artMeter.choice, type) == emptySlot)
                artMeter.Amount(type) = 0;
        artMeter.queuedTable = 0;
        artMeter.choice = map;
        if (!(map & 255u)) artHud.store(0, std::memory_order_release);
    }
    return artMeter.resources && (map & 255u);
}

bool SyncArt(const Actor& actor) {
    const u32 generation = artGeneration.load(std::memory_order_acquire);
    if (!(generation & 1u) || !installed.load(std::memory_order_acquire) ||
        !actor.player || Field<s16>(actor.body + health) <= 0) {
        if (ArtOwner()) ResetArtMeter();
        return false;
    }
    const u32 map = ActiveArts(equippedArt.load(std::memory_order_acquire), actor);
    const auto bank = Field(actor.player + 0xc18);
    const auto resource = Heap(bank) ? Field(bank + 0x64) : 0u;
    // Resample the current bank each tick, even with an unchanged loadout.
    if (map == artMeter.choice && resource == artMeter.resource &&
        generation == artMeter.generation && artMeter.kind == ArtKind(actor) && artMeter.resources && Same(artMeter.actor, actor))
        return artMeter.resources && (map & 255u);
    return RefreshArtLoadout(actor, generation, resource, map);
}

__attribute__((always_inline)) inline void PublishSyncedArt(const Actor& actor) {
    // Preserve both 9-bit gauges. The 10-bit extension carries its own slot
    // and style tag so a concurrent reassignment cannot show the old gauge.
    static_assert(artCosts[1] < 512 && artCosts[2] < 512, "HUD charge field overflow");
    const u32 playing = artPlayback.motion && Same(artPlayback.actor, actor) ? artPlayback.choice & 3u : 0;
    const u32 packed = (artMeter.choice & 255u) | (artMeter.charge[0] << 8) |
                       (artMeter.charge[1] << 17) | (playing << 26) | (ArtStyle(artMeter.choice) << 28);
    // A new owner always starts with a zero publication. Avoid two
    // writes on every idle tick when neither bar nor button has changed.
    const u32 ext = (packed & 0x300000ffu) | (artMeter.saw << 8);
    if (ext != sawHud.load(std::memory_order_relaxed)) sawHud.store(ext, std::memory_order_release);
    if (packed != artHud.load(std::memory_order_relaxed)) {
        artHudOwner.store(actor.player, std::memory_order_relaxed);
        artHud.store(packed, std::memory_order_release);
    }
}

void PublishArt(const Actor& actor) {
    if (SyncArt(actor)) PublishSyncedArt(actor);
}

// A hit serial and its meter belong to the same synchronized owner. Only
// the full-meter cue crosses native code and needs a fresh ownership check.
void AwardSyncedArt(const Actor& actor, u32 points) {
    if (Same(artPlayback.actor, actor)) return;
    bool ready = false;
    for (u32 type = 1; type <= artLimit; ++type) {
        if (FindSlot(artMeter.choice, type) == emptySlot) continue;
        u32& charge = artMeter.Amount(type);
        const u32 limit = artCosts[type];
        if (charge >= limit) continue;
        charge += points < limit - charge ? points : limit - charge;
        ready |= charge == limit;
    }
    if (ready) {
        PlayArtSound(actor, artFullRequest);
        PublishArt(actor);
    } else {
        PublishSyncedArt(actor);
    }
}

void GainArt(const Actor& actor, u32 points) {
    if (points && SyncArt(actor)) AwardSyncedArt(actor, points);
}


void RecordArt(const Actor& actor, u32 slot, u16 serial, u16 points) {
    if (SyncArt(actor)) artMeter.hits[slot] = {serial, points};
}

void CreditArt(const Actor& actor, u16 serial) {
    if (!SyncArt(actor)) return;
    for (const auto& hit : artMeter.hits) {
        if (hit.serial == serial && hit.points) {
            AwardSyncedArt(actor, hit.points);
            return;
        }
    }
}

void ArtReplaced(u32 player) {
    if (artPlayback.actor.player == player) EndArtPlayback();
    if (artMeter.actor.player == player) artMeter.queuedTable = 0;
}

bool OwnsArt(const Actor& actor) {
    return Same(artPlayback.actor, actor) && artPlayback.kind == ArtKind(actor) && (Field(actor.body + 0x370) & 0xffffff00u) == artCarrier;
}

bool ArtProtected(u32 player) {
    if (!player || player != artPlayback.actor.player || !artPlayback.motion || artPlayback.motion == sawMotion ||
        !ArtsOn() || artPlayback.epoch != artGeneration.load(std::memory_order_acquire))
        return false;
    const auto actor = ArtActor(player);
    return OwnsArt(actor) && Field<u16>(player + 0x244) == artPlayback.motion &&
           Field<s16>(actor.body + health) > 0;
}

// A unique context per retail table keeps queued inputs inside the same attack.
// Readiness uses the retail X chord resolver. MHXX restores the command
// table after the completion tick. Do not inject a new edge on return.
constexpr u32 weaponArtBase = 0x100;
u32 WeaponArtWindow(const Actor& actor, u32 commands) {
    if (!Field<u8>(actor.body + drawnWeapon)) return 0xff;
    u32 lo = 0, hi = sizeof(otherArtRows)/sizeof(otherArtRows[0]);
    while (lo < hi) {
        const u32 m = (lo + hi) / 2;
        if (otherArtRows[m].table < commands) lo = m + 1;
        else hi = m;
    }
    const u32 id = ArtKind(actor);
    const u32 w = (id == 5 || id == 15) ? 4 : id;
    for (; lo < sizeof(otherArtRows)/sizeof(otherArtRows[0]) && otherArtRows[lo].table == commands; ++lo)
        if (otherArtRows[lo].kind == w) return weaponArtBase + lo;
    return 0xff;
}

u32 ArtContext(const Actor& actor) {
    if (!BladeArt(actor)) {
        const u32 commands = CommandTable(actor);
        const auto slot = WeaponArtWindow(actor, commands);
        if (slot != 0xff) return slot;
        for (const auto& pair : commonArtTables) {
            if (pair.table != commands) continue;
            if (pair.index <= 2 && Field<u8>(actor.body + drawnWeapon)) return 0xff;
            if (pair.index == 0) {
                const u32 action = Field(actor.body + 0x370);
                if (action != 0 && action != 0x10100 && action != 0x20100) return 0xff;
            }
            if (pair.index >= 6 && pair.index <= 11 && !Native<0x00ce7920, u32>(actor.player, 0x180u)) return 0xff;
            return commonArtBase + pair.index;
        }
        return 0xff;
    }
    if (SawPlaying(actor.player) && OwnsArt(actor)) return saw.reload > 1 ? 81 : 80;
    // A phase can change between the last table preparation and this input update.
    if (InAxeII(actor) && Same(session.actor, actor) && session.chain.stage != native && !session.slamMotion) {
        const u16 motion = Field<u16>(actor.player + 0x244);
        if (session.chain.stage == swing && motion == swingIII) return session.chain.spent ? 108 : 107;
        if (session.chain.stage == recovery && motion == recoveryIII) return 109;
        return 0xff;
    }
    const u32 commands = MatchesSheathe(actor) ? SheatheCommandTable(actor) : CommandTable(actor);
    if (!commands) return 0xff;
    if (commands == u32(sheatheContactRoll)) return 96;
    if (commands == u32(sheathe83)) return 83;
    if (commands == u32(sheathe84)) return 84;
    if (commands == u32(sheathe85)) return 85;
    if (commands == u32(sheathe87)) return 87;
    if (commands == u32(sheathe88)) return 88;
    if (commands == u32(sheathe89)) return 89;
    if (MatchesStepAction(actor) && IsCurrentStepTable(commands)) return (stepping.form ? 93 : 90) + stepping.direction;
    const u32 stock = NativeTable(commands);
    for (const auto& pair : artTables)
        if (pair.table == stock) return pair.index;
    for (const auto& pair : commonArtTables) {
        if (pair.table != stock) continue;
        if (pair.index <= 2 && Field<u8>(actor.body + drawnWeapon)) return 0xff;
        if (pair.index == 0) {
            const u32 action = Field(actor.body + 0x370);
            if (action != 0 && action != 0x10100 && action != 0x20100) return 0xff;
        }
        // MHXX command 8013 gate 3 and G's condition 3 both require one of these two state bits.
        if (pair.index >= 6 && pair.index <= 11 && !Native<0x00ce7920, u32>(actor.player, 0x180u))
            return 0xff;
        return commonArtBase + pair.index;
    }
    return 0xff;
}

bool TryArt(u32 player) {
    if (!artPress.key && !artMeter.queuedTable && !artPlayback.actor.player) return false;
    if (!player || !ArtsOn()) return false;
    const auto actor = ArtActor(player);
    if (!actor.player) return false;
    if (OwnsArt(actor) && !SawPlaying(player)) { artPress = {}; return true; }
    const auto edge = Field(actor.body + 0x3a4);
    const u32 pad = artPress.player == player && artPress.body == actor.body &&
        artPress.revision == ActiveArts(equippedArt.load(std::memory_order_acquire), actor) ? artPress.key : 0u;
    artPress = {};
    if (!pad && !artMeter.queuedTable) return false;
    if (!SyncArt(actor)) return false;
    u32 type = artMeter.queuedType;
    const bool pressed = pad != 0;
    if (pressed) {
        artMeter.queuedTable = 0;
        // A simultaneous diagonal is not an ordered pair of requests.
        if (pad & (pad - 1)) return false;
        u32 slot = 0;
        while (slot < 4 && directions[slot] != pad) ++slot;
        type = SlotType(artMeter.choice, slot);
    }
    if ((!pressed && !artMeter.queuedTable) || type < 1 || type > artLimit ||
        artMeter.Amount(type) < artCosts[type]) return false;

    if (type == 3 && (!BladeArt(actor) || !HasSheatheMotion(actor, sawMotion, 311))) return false;
    const auto context = ArtContext(actor);
    const auto queued = artMeter.queuedTable;
    artMeter.queuedTable = 0;
    if (context == 0xff || (!pressed && queued != context + 1) || !InputAvailable() ||
        Field<u8>(actor.body + 0x370) || Field<u8>(actor.weapon + 0x6c0) ||
        Field<float>(actor.weapon + 0x140) > 0.0f || !ArtMotions(actor)) return false;
    auto window = context >= weaponArtBase ?
        otherArtRows[context - weaponArtBase].window : artWindows[context];
    if (context >= weaponArtBase) {
        const u16 end = otherArtRows[context - weaponArtBase].earlyEnd;
        if (end && Field<float>(player + 0x290) <= end) window = {0, 0, end};
    }
    if (window.first == 0xffff) return false;
    const bool terminal = window.first == 999;
    const float clock = Field<float>(player + (terminal ? 0x28c : 0x290));
    const float end = window.last == 999 ?
        Field<float>(player + 0x294) - (Native<0x00af1bc4, u32>(player) ? 0.f : 1.f) : float(window.last);
    const float first = terminal ? end : float(window.first);
    if (clock < first - window.buffer || (window.last && clock > end)) return false;
    const bool open = terminal ? Native<0x00af31fc, u32>(player, 0u, 0u, first, 0.f) != 0 : clock >= first;
    if (!open || Field<float>(player + 0x14) <= 0.0f) {
        artMeter.queuedTable = context + 1;
        artMeter.queuedType = type;

        return pressed || !edge;
    }
    u32 facing = keepStepFacing;
    if (Native<0x00af3870, u32>(player, 0u))
        facing = u16(Native<0x00af9a70, u32>(player) + Field<u16>(actor.body + 0x3c0) - 0x4000u);
    const auto choice = (artMeter.choice << 2) | type;
    if (context == 96) Native<0x00ca7a40>(player, 0u);
    // Enter via the shared action setter so the previous W14 handler drops its hit and guard state.
    Native<0x00b05488>(player, 0u, 6u, 0u);
    if (Field(actor.body + 0x370) != artCarrier) return false;
    artPlayback = {actor, choice, artMeter.generation, facing, 0, 0, {}, ArtKind(actor)};
    return true;
}

bool PlayArt(const Actor& actor, u16 motion, u32 blend) {
    const MotionRow row{motion, blend, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
    if (!Play(actor, row)) return false;
    artPlayback.motion = motion;
    Field<u8>(actor.body + 5) = motion == 0x05b6 ? 2 : 1;
    return true;
}

// Readiness commits only after the native 05B6 completion test.
// The selected slot is an item index, not a shell or coating type.
void ReloadReadiness(const Actor& actor) {
    const u32 w = actor.weapon, kind = ArtKind(actor);
    const u32 idx = Field<u16>(w + 0x51c);
    if (idx >= 46) return;
    const u32 slot = actor.body + 0x236 + idx * 4;
    const u32 item = Field<u16>(slot);
    const s32 qty = item == 0x57 ? 30 : Field<s16>(slot+2);
    if (qty <= 0 || qty > 99) return;
    static constexpr u8 types[] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,21,22,23,24,25,26,27,28,20,37,38,29,30,31,32,34,33,0,255,1,5,2,3,4,7,8,6};
    if (item - 0x57u >= sizeof(types)) return;
    const u32 type = types[item - 0x57u];
    if (kind == 10) {
        if (item <= 0x7c || type >= 9 || Field<u8>(w + 0x57c) == idx) return;
        // Native bow attach, B0B580 and C9BAE0. Never toggle off the same coating.
        Field<u8>(w + 0x57c) = idx;
        Field<u8>(w + 0x519) = type;
        return;
    }
    if (kind != 4 && kind != 5 && kind != 6 && kind != 15) return;
    if (item >= 0x7c || type >= 35 || Field<u8>(w+0x519) != type) return;
    const u32 cap = Field<u8>(w + 0x515);
    if (!cap || cap > 17) return;
    const u32 count = cap < u32(qty) ? cap : u32(qty);
    Field<u16>(w + 0x51e) = qty;
    Field<u16>(w + 0x522) = qty;
    Field<u16>(w + 0x524) = type;
    Field<u8>(w + 0x514) = count;
    Field<u8>(w + 0x526) = count;
    Field<u8>(w + 0x527) = cap;
    Field<u16>(w + 0x52e + 2*type) = count;
    Field<u8>(w + 0x51a) = type;
}

bool UpdateArt(u32 player) {
    if (!player || artPlayback.actor.player != player) return false;
    const auto actor = ArtActor(player);
    if (!OwnsArt(actor)) {
        EndArtPlayback();
        return false;
    }
    const auto motion = artPlayback.motion;
    const u32 type = artPlayback.choice & 3u;
    const bool evasion = type == 1;
    const bool attack = type == 3;
    const bool valid = ArtsOn() &&
        artPlayback.epoch == artGeneration.load(std::memory_order_acquire) && Field<s16>(actor.body + health) > 0;
    bool done = false;
    if (!motion) {
        if (valid && (artPlayback.choice >> 2) == (ActiveArts(equippedArt.load(std::memory_order_acquire), actor) & 0x3fffffffu) && ArtMotions(actor) &&
            (!attack || (BladeArt(actor) && HasSheatheMotion(actor, sawMotion, 311))) &&
            PlayArt(actor, attack ? sawMotion : evasion ? 0x05b4 : 0x05b5, attack ? 0 : 4)) {
            if (BladeArt(actor)) ClearSwing(actor);
            Native<0x00b0b4cc>(player, 0u, attack ? 1u : 0u, 0u);
            if (attack) Field<u8>(actor.weapon) = 1;
            if (BladeArt(actor)) Native<0x00ca7a40>(player, evasion ? 0u : 1u);
            else Native<0x00b13380>(player, evasion ? 0u : 1u);
            if (artPlayback.facing != keepStepFacing) {
                Field(actor.body + 0x24) = artPlayback.facing;
                Field(actor.weapon + 0xb0) = artPlayback.facing;
            }
            artMeter.Amount(type) = 0;
            if (attack) PrepareSawCommands(actor);
            // PEL 2:800 has no heading. Keep the independent saw start unchanged.
            SubmitSheatheCue(player, artStartFx, 1, 0.0f, 1.0f, 0x101, attack ? 0xff : 0, 1);
            PlayArtSound(actor, 0x106);
            artMeter.hits[0] = artMeter.hits[1] = {};
            PublishArt(actor);
            return true;
        }
    } else if (valid && Field<u16>(player + 0x244) == motion) {
        if (attack) UpdateSaw(actor);
        else TickArtEffects(actor, motion);
        if (!Native<0x00af1d90, u32>(player)) return true;
        if (motion == 0x05b5) {
            StopArtWind();
            if (ArtMotions(actor) && PlayArt(actor, 0x05b6, 0)) return true;
        } else {
            done = true;
            if (motion == 0x05b6) {
                const u32 category = Field<u8>(actor.body + 0x1c0);
                const bool ranged = !BladeArt(actor) && (category == 11 || category == 12 || category == 16);
                if (ranged) ReloadReadiness(actor);
                else if (Field<s16>(actor.weapon + 0x296) > 0) Native<0x00b53f7c>(player, 10u, 0u);
                // The Readiness finish inherits the chest matrix including its rotation.
                SubmitSheatheCue(player, artFinishFx, 1, 0.0f, 1.0f, 0x101, 2, 0);
                PlayArtSound(actor, 0x108);
            }
        }
    }
    EndArtPlayback();
    if (valid) PublishArt(actor);
    Native<0x00b53cec>(player, 0u, 0u);
    if (done && InputAvailable() && Native<0x00af3870, u32>(player, 0u))
        Native<0x00b05488>(player, 1u, evasion ? 1u : 0u, 0u);
    else if (done && !attack)
        // MHXX 3450B0 and 3453C0 request a ten-frame neutral return.
        Native<0x00b0654c>(player, 0u, 10u, 0u, 0u);
    else Native<0x00aff5a4>(player);
    return true;
}
