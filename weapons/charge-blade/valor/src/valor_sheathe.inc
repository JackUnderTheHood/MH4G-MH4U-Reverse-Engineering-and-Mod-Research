constexpr u32 slideSoundSite = 0x00392a44, slideSoundWord = 0xebf8314f;
constexpr u32 contactProtectSite = 0x00b52bb8, contactProtectWord = 0xe92d4010;
constexpr u32 contactDropSite = 0x00b0a9f4, contactDropWord = 0xe595029c;
constexpr float contactDropLimit = 300.0f;
constexpr u32 sheatheWalkSite = 0x00aee2b8, sheatheWalkWord = 0xe92d47f0;
constexpr u32 slideWalkMotion = 0x05d2, swordSlideSettle = 0x05d6, axeSlideSettle = 0x05d7;
constexpr u32 incomingSite = 0x00b01458, incomingWord = 0xe1a00004;
constexpr u32 mountSite = 0x00347900, mountWord = 0xe12fff31;
Hook mountHook;
constexpr u32 sheathePartSite = 0x00345f58, sheathePartWord = 0xe92d40f0;
constexpr u32 yButton = 0x200, standingSheathe = 2, movingSheathe = 3;
constexpr u32 sheatheAction = standingSheathe << 16;
constexpr float holdStaminaRate = -3.0f;
constexpr float swordBackClock = 124.0f;
constexpr float axeBackClock = 77.0f;
constexpr u16 axeSheatheCarry = 0x05d8;
constexpr float swordCueReleaseClock = 74.0f, axeCueReleaseClock = 28.0f;
constexpr float cueFadeClocks = 20.0f;
constexpr u32 incomingHit = 0x4bc, redHealth = 0x35c;

Hook incomingHook, contactProtectHook, contactDropHook, sheathePartHook, slideSoundHook, sheatheWalkHook;
struct SheatheWalkMotion { float blend, start; u32 motion; };
constexpr SheatheWalkMotion slideWalk{4.0f, 0.0f, slideWalkMotion};
constexpr SheatheWalkMotion lateSlideWalk{4.0f, 0.0f, 0x0003};
constexpr SheatheWalkMotion axeReleaseWalk{20.0f, 0.0f, 0x0003};
constexpr SheatheWalkMotion swordReleaseWalk{12.0f, 6.0f, 0x0003};
u32 sheatheWalkPlayer;
const SheatheWalkMotion* sheatheWalkMotion;

enum class SheathePhase : u8 { start, ready, hold, evade, landing, release, spent, settle, pant, rest, rise };

struct SheatheMotions {
    u16 ready, hold, transition, tapRelease, readyPositions, holdPositions, loopStart, slide, slidePositions;
    u16 exit, exitPositions, carryStart;
    const u16 (*readyCommands)[11];
    const u16 (*holdCommands)[11];
    const u16 (*releaseCommands)[11];
};
constexpr SheatheMotions sheatheMotions[] = {
    {0x05c3, 0x05c4, 40, 52, 143, 169, 20, 0x0560, 121, 0x05c2, 33, 56, sheathe83, sheathe84, sheathe85},
    {0x05c5, 0x05c6, 62, 62, 165, 179, 38, 0x055f, 119, 0x05cb, 165, 0, sheathe87, sheathe88, sheathe89},
};

struct SheatheSession {
    Actor actor;
    SheathePhase phase;
    u8 form;
    u16 motion;
    float restClocks;
    bool released, heldRelease;
    u8 slideCueIndex;
    SheatheCueOwner cue;
    float nextLoop;
    bool sounding, ownsFieldMotionMask;
};
SheatheSession sheathing{};

void StopSheatheLoop() {
    if (sheathing.sounding && Same(Blade(sheathing.actor.player), sheathing.actor))
        PlayValorEvent(sheathing.actor, valorLoopEnd);
    sheathing.sounding = false;
}

void PlaySheatheBurst(const Actor& actor) {
    StopSheatheLoop();
    PlaceShoulderLight(SubmitSheatheCue(actor.player, valorSheatheBurst, 1, shoulderHeight, 0.8f), actor.player);
    PlayValorEvent(actor, valorBurstSound);
}

// XX 343C68 calls the actor motion reset via +80 and requests the field-motion
// exclusion bit at 343D40. Neither operation disables body/body separation.
constexpr u32 fieldMotionMask = 0x00200000u;
void StartContactMotion(const Actor& actor) {
    // MH4G B53EE4 integrates these two XYZ triples on a drop. Leave padding,
    // the position, and the collision displacement at +308 alone.
    for (u32 index = 0; index != 3; ++index) {
        Field<float>(actor.weapon + 0x18 + index * 4) = 0.0f;
        Field<float>(actor.weapon + 0x28 + index * 4) = 0.0f;
    }
    auto& flags = Field(actor.weapon + 0xf0);
    sheathing.ownsFieldMotionMask = !(flags & fieldMotionMask);
    flags |= fieldMotionMask;
}

void EndContactMotion() {
    if (!sheathing.ownsFieldMotionMask) return;
    const auto actor = Blade(sheathing.actor.player);
    if (Same(actor, sheathing.actor) && (Field(actor.body + 0x370) & 0xffffff00u) == sheatheAction)
        Field(actor.weapon + 0xf0) &= ~fieldMotionMask;
    sheathing.ownsFieldMotionMask = false;
}

void ClearSheathe() {
    EndContactMotion();
    StopSheatheLoop();
    StopSheatheCue(sheathing.cue);
    sheathing = {};
}

bool HoldingY(const Actor& actor) {
    return Field(actor.body + heldBits) & yButton;
}

bool MatchesSheathe(const Actor& actor) {
    return Same(sheathing.actor, actor) &&
        (Field(actor.body + 0x370) & 0xffffff00u) == sheatheAction;
}

u32 SheatheCommandTable(const Actor& actor) {
    if (!enabled.load(std::memory_order_acquire) || !InputAvailable() ||
        Field<u16>(actor.player + 0x244) != sheathing.motion) return 0;
    const auto& motions = sheatheMotions[sheathing.form];
    const auto phase = sheathing.phase;
    if (phase == SheathePhase::evade) {
        const bool grounded = Field<u8>(actor.body + 0x370) == 0 && !Field<u8>(actor.weapon + 0x6c0);
        return grounded && Field<u8>(actor.weapon) == sheathing.form ? u32(sheatheContactRoll) : 0u;
    }
    if (phase == SheathePhase::release) {
        if (sheathing.form && !sheathing.heldRelease)
            return Field<float>(actor.player + 0x290) <= 70.0f ? u32(motions.readyCommands) : 0u;
        if (sheathing.motion == motions.exit) return u32(motions.releaseCommands);
        if (!sheathing.form && sheathing.motion == axeSheatheCarry) return u32(sheathe86);
    }
    if (phase != SheathePhase::ready && phase != SheathePhase::hold) return 0;
    return u32(phase == SheathePhase::hold ? motions.holdCommands : motions.readyCommands);
}

void PrepareSheatheCommands(const Actor& actor) {
    if (sheathing.phase == SheathePhase::start) return;
    if (sheathing.phase <= SheathePhase::hold && !HoldingY(actor)) sheathing.released = true;
    const u32 target = SheatheCommandTable(actor);
    if (CommandTable(actor) != target) Native<0x00b53cec>(actor.player, target, 0u);
}

bool PendingSwordSheatheAttack(const Actor& actor) {
    // AFF754 can resolve an attack edge after the first frame with Y released.
    const u16 pending = Field<u16>(actor.body + 0x45c) & 0x1e0u;
    return Field<float>(actor.body + 0x458) > 0.0f && (pending == 0x20 || pending == 0x100);
}

bool HasSheatheMotion(const Actor& actor, u16 motion, u32 positions, u32 loopStart = 0xffffffff) {
    const u32 bank = Field(actor.player + 0xc18);
    if (!Heap(bank)) return false;
    const u32 header = Native<0x00cbc69c, u32>(bank, motion & 0xff);
    return Heap(header) && Field(header + 4) == 21 &&
        Field(header + 8) == positions && Field(header + 12) == loopStart;
}

// Tables 85 and 89 can transfer directly to the three unarmed climbs.
// Complete the W14 handoff before BindSheathe releases the previous owner.
void StowForSheatheClimb(const Actor& actor, const SharedAdapter::ReplayFrame& frame) {
    if (frame.lr != nativeCommandReturn || frame.r[1] != 0 || frame.r[3] != 12 ||
        (frame.r[2] != 4 && frame.r[2] != 5 && frame.r[2] != 0x1d)) return;
    if (!actor.player || !MatchesSheathe(actor) || sheathing.phase != SheathePhase::release ||
        !enabled.load(std::memory_order_acquire) || Field<s16>(actor.body + health) <= 0 ||
        Field<u8>(actor.body + drawnWeapon) != 1 || Field<u8>(actor.weapon) != sheathing.form ||
        Field<u16>(actor.player + 0x244) != sheathing.motion) return;
    const auto& route = sheatheMotions[sheathing.form];
    if (sheathing.motion == route.exit && CommandTable(actor) == u32(route.releaseCommands))
        Native<0x00ca7a40>(actor.player, 0u);
}

bool BindSheathe(const Actor& actor, bool command) {
    if (sheathing.actor.player == actor.player) ClearSheathe();
    if (!command || !actor.player || !InputAvailable() ||
        !enabled.load(std::memory_order_acquire) || Field<u8>(actor.body + drawnWeapon) != 1)
        return false;
    // Native sheathe commands can consume a buffered Y after release.
    const auto form = Field<u8>(actor.weapon);
    if (form > 1) return false;
    const auto& motions = sheatheMotions[form];
    if (!HasSheatheMotion(actor, motions.ready, motions.readyPositions) ||
        !HasSheatheMotion(actor, motions.hold, motions.holdPositions, motions.loopStart) ||
        !HasSheatheMotion(actor, motions.slide, motions.slidePositions) ||
        !HasSheatheMotion(actor, motions.exit, motions.exitPositions) ||
        (!form && !HasSheatheMotion(actor, axeSheatheCarry, 99))) return false;
    ClearSheathe();
    sheathing = {actor, SheathePhase::start, form, 0, 0.0f, !HoldingY(actor), false, 0, {}, 0.0f, false, false};
    return true;
}

bool PlaySheatheRecovery(const Actor& actor, SheathePhase phase, u16 motion, u32 blend, u32 clock) {
    const MotionRow row{motion, blend, clock, 0xffff, 0, 0, 0, 0xff, 0, 0};
    if (!Play(actor, row)) return false;
    sheathing.phase = phase;
    sheathing.motion = motion;
    return true;
}

bool BeginSheatheExit(const Actor& actor, SheathePhase phase) {
    const bool sword = sheathing.form == 1;
    const bool fromReady = sheathing.phase == SheathePhase::ready;
    const auto& motions = sheatheMotions[sheathing.form];
    const u32 blend = fromReady ? 0u : 0x80000000u | (sword ? 10u : 14u);
    if (fromReady && sword) {
        // The original tap selects the release alias on the following action update.
        sheathing.phase = phase;
    } else if (!PlaySheatheRecovery(actor, phase, motions.exit, blend, sword ? 58u : 0u)) {
        return false;
    }
    sheathing.heldRelease = !fromReady;
    if (phase == SheathePhase::release) PrepareSheatheCommands(actor);
    return true;
}

void UpdateSheatheCue(u32 player) {
    if (!sheathing.cue.effect && !sheathing.sounding) return;
    const auto phase = sheathing.phase;
    if (phase != SheathePhase::release && phase != SheathePhase::spent &&
        phase != SheathePhase::settle) return;

    const bool sword = sheathing.form == 1;
    const float clock = Field<float>(player + 0x28c);
    constexpr float axeExitLast = sheatheMotions[0].exitPositions - 1;
    constexpr float axeCarryStart = sheatheMotions[0].carryStart;
    const float position = sheathing.motion == axeSheatheCarry ? axeExitLast + clock - axeCarryStart : clock;
    const float stow = sword ? swordBackClock : axeExitLast + axeBackClock - axeCarryStart;
    // Released holds have an earlier source stop gate. Taps keep the cue into the stow.
    const float start = sheathing.heldRelease ? (sword ? swordCueReleaseClock : axeCueReleaseClock)
                                             : stow - cueFadeClocks;
    if (position >= start) StopSheatheLoop();
    if (position >= start + cueFadeClocks) {
        StopSheatheCue(sheathing.cue);
    } else if (position >= start) {
        const float progress = (position - start) / cueFadeClocks;
        // XX mode 3 (354BA8) ramps all eight lanes linearly for 20 clocks.
        FadeSheatheCue(sheathing.cue, 1.0f - progress);
    }
}

void TickSheatheCue(u32 player) {
    if ((!sheathing.cue.effect && !sheathing.sounding) || !player || Field(localPlayer) != player) return;
    const auto actor = Blade(player);
    // CA7A40 changes weapon[0] from axe to sword during the normal back-carry handoff.
    // Keep this owner's fade across 05C2 -> 05D8 only. An unrelated form change still interrupts.
    const bool carrying = sheathing.form == 0 && sheathing.motion == axeSheatheCarry &&
        (sheathing.phase == SheathePhase::release || sheathing.phase == SheathePhase::settle);
    if (!enabled.load(std::memory_order_acquire) || !MatchesSheathe(actor) ||
        Field<u16>(player + 0x244) != sheathing.motion ||
        (Field<u8>(actor.weapon) != sheathing.form && !(carrying && Field<u8>(actor.weapon) == 1))) {
        StopSheatheLoop();
        StopSheatheCue(sheathing.cue);
        return;
    }
    UpdateSheatheCue(player);
    const float step = Field<float>(player + 0x14);
    if (sheathing.sounding && step > 0.0f) {
        sheathing.nextLoop -= step;
        if (sheathing.nextLoop <= 0.0f) {
            sheathing.sounding = PlayValorEvent(actor, valorLoopSound);
            sheathing.nextLoop = sheathing.nextLoop > -76.0f ? sheathing.nextLoop + 76.0f : 76.0f;
        }
    }
}

bool SheatheWalkInput(u32 player, float clock) {
    return InputAvailable() && Native<0x00b2abc8, u32>(player, 0u) == 3 &&
        Native<0x00af31fc, u32>(player, 1u, 0u, clock, 0.0f);
}

bool WalkAfterSheathe(u32 player, const SheatheWalkMotion* motion) {
    ClearSheathe();
    Native<0x00ca7a40>(player, 0u);
    Native<0x00b05488>(player, 1u, 1u, 0u);
    sheatheWalkPlayer = player;
    sheatheWalkMotion = motion;
    Native<0x00b4fd90>(player);
    sheatheWalkPlayer = 0;
    sheatheWalkMotion = nullptr;
    // Seed the heading before the first native turn update.
    Native<0x00b25eac>(player);
    return true;
}

bool UpdateSheatheRecovery(const Actor& actor) {
    const u32 player = actor.player;
    if (Field<u16>(player + 0x244) != sheathing.motion) return false;
    const auto phase = sheathing.phase;
    const bool sword = sheathing.form == 1;
    const auto& motions = sheatheMotions[sheathing.form];
    if (sword && phase == SheathePhase::release && sheathing.motion == motions.ready)
        return PlaySheatheRecovery(actor, phase, motions.exit, 0, motions.tapRelease);
    UpdateSheatheCue(player);
    if (sword && (phase == SheathePhase::release || phase == SheathePhase::spent)) {
        const bool done = Native<0x00af1d90, u32>(player);
        if (!done && Field<float>(player + 0x28c) < swordBackClock) return true;
        if (Field<u8>(actor.body + drawnWeapon)) Native<0x00ca7a40>(player, 0u);
        StopSheatheLoop();
        StopSheatheCue(sheathing.cue);
        if (phase == SheathePhase::spent) {
            if (!done && Field<float>(player + 0x290) < 126.0f) return true;
            Native<0x00b139c4>(player, 0u, 2.0f);
            return PlaySheatheRecovery(actor, SheathePhase::pant, 0x0015, 20, 0);
        }
    } else if ((phase == SheathePhase::release || phase == SheathePhase::spent) && sheathing.motion == motions.exit) {
        if (!Native<0x00af1d90, u32>(player)) return true;
        const auto carry = phase == SheathePhase::spent ? SheathePhase::settle : phase;
        if (!PlaySheatheRecovery(actor, carry, axeSheatheCarry, 0, motions.carryStart)) return false;
        Native<0x00b53cec>(player, 0u, 0u);
        Native<0x00ca7a40>(player, 0u);
        return true;
    }
    if (phase == SheathePhase::release) {
        if (SheatheWalkInput(player, sword ? 126.0f : 82.0f))
            return WalkAfterSheathe(player, sword ? &swordReleaseWalk : &axeReleaseWalk);
        if (!Native<0x00af1d90, u32>(player)) return true;
        ClearSheathe();
        Native<0x00aff5a4>(player);
        return true;
    }
    if (phase == SheathePhase::settle) {
        if (!Native<0x00af31fc, u32>(player, 1u, 0u, 82.0f, 0.0f)) return true;
        StopSheatheLoop();
        StopSheatheCue(sheathing.cue);
        Native<0x00b139c4>(player, 0u, 2.0f);
        return PlaySheatheRecovery(actor, SheathePhase::pant, 0x0015, 20, 0);
    }

    Native<0x00b139c4>(player, 0u, 2.0f);
    if (phase == SheathePhase::rest) {
        sheathing.restClocks -= Field<float>(player + 0x14);
        if (sheathing.restClocks > 0.0f) return true;
        return PlaySheatheRecovery(actor, SheathePhase::rise, 0x0006, 4, 0);
    }
    if (!Native<0x00af1d90, u32>(player)) return true;
    if (phase == SheathePhase::pant) {
        sheathing.restClocks = sword ? 278.0f : 287.0f;
        return PlaySheatheRecovery(actor, SheathePhase::rest, 0x0005, 4, 144);
    }
    Native<0x00b139c4>(player, 1u, Field<float>(actor.body + 0x358));
    ClearSheathe();
    Native<0x00aff5a4>(player);
    return true;
}

void PlaySlideCues(const Actor& actor) {
    struct Cue { float clock; u16 ordinary, alternate, fallback, fallbackAlternate; };
    constexpr Cue cues[] = {{5.0f, 0x116, 0x118, 0x0e, 0x3f6}, {35.0f, 0x117, 0x119, 1, 0x3ee}};
    constexpr auto count = sizeof(cues) / sizeof(*cues);
    auto& next = sheathing.slideCueIndex;
    const auto clock = Field<float>(actor.player + 0x28c);
    if (next >= count || !(clock >= cues[next].clock) ||
        !Heap(Field(0x00fad88c))) return;

    // Keep the two player cues independent of the transient MSS request cursor.
    const bool alternate = Native<0x002f4ecc, u32>(0u, actor.player) == 1;
    do {
        const auto& cue = cues[next];
        if (!PlayValorEvent(actor, alternate ? cue.alternate : cue.ordinary) &&
            !PlayLocalValorSound(actor, alternate ? cue.fallbackAlternate : cue.fallback, 0)) return;
        ++next;
    } while (next < count && clock >= cues[next].clock);
}

bool UpdateSheathe(u32 player) {
    if (sheathing.actor.player != player || !player) return false;
    const auto actor = Blade(player);
    if (!MatchesSheathe(actor)) {
        ClearSheathe();
        return false;
    }
    const auto form = sheathing.form;
    const bool valorEnabled = enabled.load(std::memory_order_acquire);
    if (!valorEnabled) {
        StopSheatheLoop();
        StopSheatheCue(sheathing.cue);
    }
    const bool active = valorEnabled && Field<u8>(actor.weapon) == form;
    const bool input = InputAvailable();
    const bool yDown = HoldingY(actor);
    const auto phase = sheathing.phase;
    if (phase <= SheathePhase::hold && !yDown) sheathing.released = true;
    const bool held = active && !sheathing.released;
    const auto& motions = sheatheMotions[form];
    if (phase == SheathePhase::landing && Field<u16>(player + 0x244) == sheathing.motion) {
        if (!Native<0x00af1d90, u32>(player)) return true;
        ClearSheathe();
        Native<0x00aff5a4>(player);
        return true;
    }
    if (phase >= SheathePhase::release) {
        if (UpdateSheatheRecovery(actor)) return true;
    } else if (phase == SheathePhase::evade) {
        if (active && Field<u16>(player + 0x244) == sheathing.motion) {
            PlaySlideCues(actor);
            // A short drop keeps playing the contact slide and defers steering until landing.
            if (Field<u8>(actor.body + 0x370) == 0) {
                if (SheatheWalkInput(player, 100.0f)) return WalkAfterSheathe(player, &lateSlideWalk);
                if (SheatheWalkInput(player, 60.0f)) {
                    const bool earlyMotionReady = HasSheatheMotion(actor, slideWalkMotion, 49);
                    return WalkAfterSheathe(player, earlyMotionReady ? &slideWalk : &lateSlideWalk);
                }
            }
            if (!Native<0x00af1d90, u32>(player)) return true;
            // The common 0024 action advances into an airborne continuation.
            // Keep the neutral contact exit in the grounded recovery instead.
            const u32 slideSettleMotion = form ? swordSlideSettle : axeSlideSettle;
            if (HasSheatheMotion(actor, slideSettleMotion, 25)) {
                // The original common recovery requests a negative four-clock blend (mode 0x13).
                Native<0x00af55c4>(player, slideSettleMotion, -4.0f, 0.0f);
                if (Field<u16>(player + 0x244) == slideSettleMotion) {
                    EndContactMotion();
                    sheathing.phase = SheathePhase::landing;
                    sheathing.motion = slideSettleMotion;
                    Native<0x00ca7a40>(player, 0u);
                    Native<0x00b53cec>(player, 0u, 0u);
                    return true;
                }
            }
            ClearSheathe();
            Native<0x00b05488>(player, 0u, 8u, 0u);
            return false;
        }
    } else if (active) {
        if (phase == SheathePhase::start && input) {
            const u32 blend = form ? 16 : 20;
            const MotionRow row{motions.ready, 0x80000000u | blend, 0, 0xffff, 0, 0,
                                u32(motions.readyCommands), 0xff, 0, 0};
            if (Play(actor, row)) {
                Native<0x00b0b4cc>(player, 0u, 0u, 0u);
                Field<u8>(actor.body + 5) = 1;
                sheathing.phase = SheathePhase::ready;
                sheathing.motion = motions.ready;
                sheathing.cue = StartSheatheCue(player);
                sheathing.sounding = PlayValorEvent(actor, valorLoopSound);
                sheathing.nextLoop = 76.0f;
                return true;
            }
        } else if (phase != SheathePhase::start && Field<u16>(player + 0x244) == sheathing.motion) {
            if (phase == SheathePhase::ready) {
                const u32 boundary = held ? motions.transition : motions.tapRelease;
                if (Field<float>(player + 0x290) < boundary &&
                    !Native<0x00af1d90, u32>(player)) return true;
                if (held) {
                    const u32 blend = form ? 0u : 0x8000000au;
                    const MotionRow row{motions.hold, blend, 0, 0xffff, 0, 0,
                                        u32(motions.holdCommands), 0xff, 0, 0};
                    if (Play(actor, row)) {
                        sheathing.phase = SheathePhase::hold;
                        sheathing.motion = motions.hold;
                    }
                } else if (BeginSheatheExit(actor, SheathePhase::release)) {
                    return true;
                }
            }
            if (sheathing.phase == SheathePhase::hold) {
                const u32 blight = Field(actor.weapon + 0x1f8);
                const float rate = blight & 0x80u ? 3.0f : blight & 0x40u ? 2.0f : 1.0f;
                Native<0x00b139c4>(player, 0u, holdStaminaRate * rate);
                if (Field<float>(actor.body + 0x354) <= 0.0f) {
                    if (BeginSheatheExit(actor, SheathePhase::spent)) return true;
                } else if (held || (form && (Field<float>(player + 0x290) < 30.0f ||
                                              (input && PendingSwordSheatheAttack(actor)))) ||
                           BeginSheatheExit(actor, SheathePhase::release)) {
                    return true;
                }
            }
        }
    }
    Native<0x00b53cec>(player, 0u, 0u);
    Field<u8>(actor.body + 5) = 0;
    ClearSheathe();
    return false;
}

bool ContactSlideActive(u32 player) {
    if (!player || player != sheathing.actor.player || sheathing.phase != SheathePhase::evade ||
        !enabled.load(std::memory_order_acquire)) return false;
    const auto actor = Blade(player);
    return MatchesSheathe(actor) && Field<u16>(player + 0x244) == sheathing.motion &&
        Field<u8>(actor.weapon) == sheathing.form && Field<s16>(actor.body + health) > 0;
}

bool CanEvadeHit(const Actor& actor, u32 hit) {
    if (!MatchesSheathe(actor) || hit != actor.weapon + incomingHit || !Field<u8>(actor.weapon + 0x490)) return false;
    if (!enabled.load(std::memory_order_acquire) ||
        Field<u16>(actor.player + 0x244) != sheathing.motion || Field<u8>(actor.weapon) != sheathing.form) return false;
    const auto phase = sheathing.phase;
    const float clock = Field<float>(actor.player + 0x290);
    const bool sword = sheathing.form == 1;
    // MHXX contact command 0x47 remains active after a Y release while the ready action is playing.
    const bool ready = phase == SheathePhase::ready && clock <= (sword ? 74.0f : 999.0f);
    const bool hold = phase == SheathePhase::hold;
    const bool release = phase == SheathePhase::release && sheathing.motion != axeSheatheCarry &&
        clock <= (sword ? 74.0f : 28.0f);
    if (!(ready || hold || release)) return false;
    const auto type = Field<u8>(hit + 2);
    const auto flags = Field<u16>(hit);
    const u16 angle = Field(actor.body + 0x24) - Field<u16>(hit + 4) + 0x4000u;
    if ((type >= 0x19 && type <= 0x1d) || type == 0x3a || type == 0x43 || type == 0x44 || type == 0x46 ||
        (flags & 0x100u) || (!(flags & 0x40u) && u16(angle - 0x8e3au) < 0x638du)) return false;
    const auto& motions = sheatheMotions[sheathing.form];
    return HasSheatheMotion(actor, motions.slide, motions.slidePositions);
}

extern "C" __attribute__((used, noinline))
void ValorSheatheIncomingPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 player = frame->r[4];
    frame->r[0] = player;
    frame->next = incomingSite + 4;
    const s32 damage = static_cast<s32>(frame->r[6]); // Resolved by collision before the queued-hit dispatch.
    if (!player || damage < 0) return;
    if (ArtProtected(player)) {
        const auto artOwner = ArtActor(player);
        const auto packet = frame->r[11];
        if (packet == artOwner.weapon + incomingHit && Field<u8>(artOwner.weapon + 0x490)) {
            const auto type = Field<u8>(packet + 2);
            if (type != 0x0c && type != 0x0d && type != 0x1e) frame->next = 0x00b015f4;
        }
        return;
    }
    if (player != sheathing.actor.player) return;
    const auto actor = Blade(player);
    const u32 hit = frame->r[11];
    // Collision rejects ordinary contacts during the slide. A packet queued earlier can still reach this dispatcher.
    if (ContactSlideActive(player) && hit == actor.weapon + incomingHit && Field<u8>(actor.weapon + 0x490)) {
        const auto type = Field<u8>(hit + 2);
        if (type != 0x0c && type != 0x0d && type != 0x1e) {
            frame->next = 0x00b015f4;
            return;
        }
    }
    if (!CanEvadeHit(actor, hit) || !Native<0x00ce7890, u32>(player)) return;
    const s32 hp = Field<s16>(actor.body + health);
    if (hp <= 0) return;

    const auto& motions = sheatheMotions[sheathing.form];
    // The source plays this slide through the normal four-clock blend and root-motion path.
    const MotionRow row{motions.slide, 4, 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
    if (!Play(actor, row)) return;

    if (damage) {
        const s32 chip = static_cast<s32>(damage * valorChipRate);
        const s32 loss = chip < hp ? chip : hp - 1;
        u8 terminalFlag = 0;
        if (Native<0x00b039d8, u32>(player, -loss, &terminalFlag)) {
            frame->next = 0x00b015f4;
            return;
        }
    }
    auto& red = Field<s16>(actor.body + redHealth);
    const auto remaining = Field<s16>(actor.body + health);
    if (red < remaining) red = remaining;
    StartContactMotion(actor);
    sheathing.phase = SheathePhase::evade;
    sheathing.motion = motions.slide;
    sheathing.slideCueIndex = 0;
    Native<0x00b53cec>(player, 0u, 0u);
    StopSheatheCue(sheathing.cue);
    PlaySheatheBurst(actor);
    if (Field<u8>(hit + 0x34) == 2) {
        AddValor(actor, valorEvadePoints);
        GainArt(actor, 10);
    }
    frame->next = 0x00b03748; // Acknowledge the hit before normal guard, recoil and status dispatch.
}

FRAME_REPLAY(ValorSheatheIncomingReplay, 0, ValorSheatheIncomingPolicy)

extern "C" __attribute__((naked, used))
void ValorContactProtectNative() {
    asm volatile("push {r4, lr}\nldr pc, =0x00b52bbc\n");
}

extern "C" __attribute__((used, noinline))
void ValorContactProtectPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorContactProtectNative);
    if (ArtProtected(frame->r[0]) || ContactSlideActive(frame->r[0])) {
        frame->r[0] = 1;
        frame->next = frame->lr;
    }
}
FRAME_REPLAY(ValorContactProtectReplay, 0, ValorContactProtectPolicy)

extern "C" __attribute__((used, noinline))
void ValorContactDropPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 player = frame->r[4];
    const u32 weapon = Field(frame->r[5] + 0x29c);
    frame->r[0] = weapon;
    frame->next = contactDropSite + 4;
    if (!ContactSlideActive(player) || (Field(weapon + 0xf0) & 0x800000u)) return;
    const u32 body = sheathing.actor.body;
    const float drop = Field<float>(body + 0x14) - Field<float>(body + 0x468);
    if (!(drop > 30.0f && drop <= contactDropLimit)) return;

    // The original contact action adds vertical drop motion and keeps its root track.
    Field<float>(weapon + 0x1c) = -12.0f;
    Field<float>(weapon + 0x2c) = -0.227272734f;
    Field<u8>(weapon + 0x6c0) = 1;
    frame->next = 0x00b0ab90;
}
FRAME_REPLAY(ValorContactDropReplay, 0, ValorContactDropPolicy)

extern "C" __attribute__((used, noinline))
void ValorSlideSoundPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 controller = frame->r[4];
    frame->next = frame->lr = slideSoundSite + 4;
    // The owner-kind byte also controls opcode 0x68. Only override the scheduler's clock choice.
    const auto player = Field(controller + 0x40);
    frame->r[0] = controller == player + 0xd90 && (ContactSlideActive(player) || ArtProtected(player))
        ? 1u : Native<0x0019ef88, u32>(frame->r[0]);
}
FRAME_REPLAY(ValorSlideSoundReplay, 0, ValorSlideSoundPolicy)

extern "C" __attribute__((naked, used))
void ValorMotionStartNative() {
    asm volatile("push {r4-r10, lr}\nldr pc, =0x00aee2bc\n");
}

extern "C" __attribute__((naked, used))
void ValorSheatheWalkNative() {
    asm volatile("vldr s0, [ip]\nvldr s1, [ip, #4]\nmov ip, #0x3f800000\nvmov s2, ip\n"
                 "push {r4-r10, lr}\nldr pc, =0x00aee2bc\n");
}

extern "C" __attribute__((used, noinline))
void ValorSheatheWalkPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorMotionStartNative);
    if (sheatheWalkMotion && frame->r[0] == sheatheWalkPlayer && frame->r[1] == 0 && frame->r[2] == 3) {
        frame->r[2] = sheatheWalkMotion->motion;
        frame->r[3] = 0x11; // Use the MHXX options that advance the root clock during the blend.
        frame->r[12] = u32(sheatheWalkMotion);
        frame->next = u32(&ValorSheatheWalkNative);
        return;
    }
    // W14 uses the ordinary blend clock for these four entries, including both launch starts.
    if (frame->r[1] || frame->r[3] != 0x11 || (frame->r[2] != 0x0589 && frame->r[2] != 0x05a1) ||
        !enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[0]);
    if (!actor.player) return;
    const u32 action = Field(actor.body + 0x370) & 0xffffff00u;
    if (frame->r[2] == 0x0589 ? action == 0x400 :
        action == 0x00190400 || action == 0x001a0400 || action == 0x00370400)
        frame->r[3] = 0;
}
FRAME_REPLAY(ValorSheatheWalkReplay, 0, ValorSheatheWalkPolicy)

struct StowedOpening {
    Actor actor;
    u32 action, epoch;
};
StowedOpening stowedOpening{};

void RememberStowedOpening(const SharedAdapter::ReplayFrame& frame) {
    if (frame.r[0] == stowedOpening.actor.player) stowedOpening = {};
    if (frame.r[1] != 4 || !enabled.load(std::memory_order_acquire)) return;
    const u32 action = frame.r[2];
    // Stowed aerial draw uses the common command resolver. Preserve the flag before CA7A40.
    const bool airDraw = action == 0x32 && frame.lr == nativeCommandReturn && frame.r[3] == 0x80;
    if (!airDraw && action != 0x1a && action != 0x18 && action != 0x16) return;
    const auto actor = Blade(frame.r[0]);
    if (actor.player && !Field<u8>(actor.body + drawnWeapon))
        stowedOpening = {actor, action, valorEpoch.load(std::memory_order_acquire)};
}

bool StowedAirMorph(const Actor& actor) {
    return stowedOpening.action == 0x32 && Same(stowedOpening.actor, actor) &&
        stowedOpening.epoch == valorEpoch.load(std::memory_order_acquire) &&
        (Field(actor.body + 0x370) & 0xffffff00u) == 0x00320400u;
}

u32 EquipmentMotion(const Actor& actor, u32 motion) {
    const u32 action = Field(actor.body + 0x370) >> 8;
    if ((action & 255) != 4) return motion;
    const u32 code = action >> 8;
    if (motion == 0x05a1 && code == 0x37) return 0x05e7;
    if (!Same(stowedOpening.actor, actor) || code != stowedOpening.action ||
        stowedOpening.epoch != valorEpoch.load(std::memory_order_acquire)) return motion;
    if (motion == 0x05a1 && code == 0x1a) return 0x05e7;
    if (motion == 0x0568 && code == 0x18) return 0x05e8;
    if (motion == 0x0597 && code == 0x16) return 0x05e9;
    return motion;
}

extern "C" __attribute__((used, noinline))
void ValorMountPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = mountSite + 4;
    frame->next = frame->r[1];
    const u32 motion = frame->r[7];
    if (frame->r[1] != 0x00b278ec || motion < 0x0500) return;
    if (motion == sawMotion) {
        if (!SawPlaying(frame->r[0])) return;
    } else if ((motion > 0x05a1 && motion != aerialMorphMotion) ||
               !enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(frame->r[0]);
    if (!actor.player || motion != Field<u16>(actor.player + 0x244)) return;
    const u32 part = frame->r[6];
    if (part != actor.body + swordModel + 0xe30 && part != actor.body + shieldModel + 0xe30) return;
    // Resolve only the model selector. Hit, GP, attack and effect masks stay owned by MH4G.
    const float now = Field<float>(actor.player + 0x28c);
    if (!(now >= 0)) return;
    // The drawn 05DA path already changes from split to joined at 4.
    // Only stowed 05EA keeps both parts on the back during [0,2).
    const u32 selector = motion == sawMotion ?
        (now < 16.f || now >= 232.f ? 1u : 5u) : motion == aerialMorphMotion ?
        (now < 2.0f && StowedAirMorph(actor) ? 2u : 0u) :
        ValorAttachment(EquipmentMotion(actor, motion), now);
    if (selector) {
        frame->r[0] = selector;
        frame->next = frame->lr;
    }
}
FRAME_REPLAY(ValorMountReplay, 0, ValorMountPolicy)

extern "C" __attribute__((naked, used))
void ValorSheathePartNative(u32, u32, u32) {
    asm volatile("push {r4-r7, lr}\nldr pc, =0x00345f5c\n");
}

extern "C" __attribute__((used, noinline))
void ValorSheathePartPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorSheathePartNative);
    const u32 kind = frame->r[2];
    if (kind != 0x14 && kind != 0x15) return;
    const bool full = enabled.load(std::memory_order_acquire);
    if (!full && !ArtProtected(frame->r[1]) && !SawPlaying(frame->r[1])) return;
    const auto actor = Blade(frame->r[1]);
    if (!actor.player) return;
    const u32 model = actor.body + (kind == 0x14 ? swordModel : shieldModel);
    const u32 part = frame->r[0];
    if (part != model + 0xe30 || Field(model) != weaponModelVtable) return;
    const u16 motion = Field<u16>(actor.player + 0x244);
    const u32 mode = kind - 0x14;
    const u32 action = Field(actor.body + 0x370) & 0xffffff00u;
    if (motion == sawMotion && action == 0x00060000 && SawPlaying(actor.player)) {
        // Only wg14_R_sa_00 has a slot at 151. The sword uses the default reset.
        const u32 bank = Field(part + 0x27c);
        if (!mode || !Heap(bank)) return;
        const u32 header = Native<0x00cbc69c, u32>(bank, 114u);
        if (!Heap(header) || Field(header + 4) != 5 || Field(header + 8) != 311) return;
        ValorSheathePartNative(part, actor.player, kind);
        const float clock = Field<float>(actor.player + 0x290);
        Native<0x00348c2c>(part, 114u, mode, clock < 310.f ? (clock > 0.f ? clock : 0.f) : 310.f);
        frame->next = frame->lr;
        return;
    }
    const bool art = motion >= 0x05b4 && motion <= 0x05b6 && action == 0x00060000 && ArtProtected(actor.player);
    if (!full && !art) return;
    if (art || (motion >= 0x0500 && motion < 0x05a4 &&
        (motion == 0x05a1 || valorEquipment[motion - 0x0500].clocks))) {
        const auto& selected = art ?
            (motion == 0x05b4 ? stowedNeutral : valorEquipment[Field<u8>(actor.weapon) ? 1 : 0x15]) :
            motion == 0x05a1 ? (EquipmentMotion(actor, motion) == 0x05e7 ? stowedAdvance : valorEquipment[0x15]) :
            valorEquipment[motion - 0x0500];
        u32 slot = mode ? selected.right : selected.left;
        if (!slot) return;
        if (motion == 0x0578 && mode) {
            const u16 variant = Field<u16>(part + 0x264);
            if (variant >= 64) return;
            if (Field<u8>(0x00dda225 + variant) == 1) slot = valorThrustAlternate;
        }
        const u32 bank = Field(part + 0x27c);
        if (!Heap(bank)) return;
        const u32 header = Native<0x00cbc69c, u32>(bank, slot);
        if (!Heap(header) || Field(header + 4) != (mode ? 5u : 3u) || Field(header + 8) != selected.clocks) return;
        // Let the equipment controller maintain its own bookkeeping, then sample the matched channels.
        ValorSheathePartNative(part, actor.player, kind);
        const float clock = art ? 0.0f : Field<float>(actor.player + 0x290);
        const float end = float(selected.clocks - 1);
        Native<0x00348c2c>(part, slot, mode, clock < end ? clock : end);
        frame->next = frame->lr;
        return;
    }
    const bool fold = motion == 0x05bf && action == 0x00280400 && SheatheHighOutputOpening(actor);
    const bool jump = motion == aerialMorphMotion && AerialSwordMorph(action);
    if (!fold && !jump && (!MatchesSheathe(actor) || motion != sheathing.motion)) return;
    const bool slide = !fold && !jump && sheathing.phase == SheathePhase::evade;
    u32 row, clocks;
    if (fold) {
        row = 59;
        clocks = 25;
    } else if (jump) {
        row = StowedAirMorph(actor) ? 112u : 61u;
        clocks = 13;
    } else if (slide) {
        row = 49u + 2u * sheathing.form;
        clocks = sheatheMotions[sheathing.form].slidePositions;
    } else if (motion == 0x05c2) {
        row = 53;
        clocks = 33;
    } else if (motion == 0x05c5 || motion == 0x05cb) {
        row = 55;
        clocks = 165;
    } else if (motion == axeSheatheCarry) {
        row = 57;
        clocks = 99;
    } else {
        return;
    }
    const u32 bank = Field(part + 0x27c);
    if (!Heap(bank)) return;
    const u32 header = Native<0x00cbc69c, u32>(bank, row + mode);
    const u32 channels = (mode ? 5u : 3u) + (!slide && !jump);
    if (!Heap(header) || Field(header + 4) != channels || Field(header + 8) != clocks) return;

    // Preserve the target equipment setup and evaluate the imported part at the body clock.
    ValorSheathePartNative(part, actor.player, kind);
    Native<0x00348c2c>(part, row + mode, mode, Field<float>(actor.player + 0x290));
    frame->next = frame->lr;
}

FRAME_REPLAY(ValorSheathePartReplay, 0, ValorSheathePartPolicy)
