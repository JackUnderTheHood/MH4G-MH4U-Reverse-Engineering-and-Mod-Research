constexpr u32 firstStepCommand = 0xb6;
constexpr u32 stepUpdateSite = 0x00afb584, stepUpdateWord = 0xe92d4030;
constexpr u32 stepAttackSite = 0x00cab43c, stepAttackWord = 0xe0817285;
constexpr u32 stepCarriers[] = {0x9e, 0xa0, 0x9f};
constexpr u32 stepGuard = 0x10;
constexpr u32 keepStepFacing = 0x10000;
constexpr u32 stepSoundConditionSite = 0x003c8fcc, stepSoundConditionWord = 0xeb1d90ac;

constexpr u32 airLaunchSite = 0x00b4e488, airLaunchWord = 0xe12fff32;

constexpr u32 impactAirSetupSite = 0x00b32454, impactAirUpdateSite = 0x00b32528;
constexpr u32 impactAirSetupWord = 0xebffc3d3, impactAirUpdateWord = 0xe12fff32;
Hook stepUpdateHook, stepAttackHook, stepSoundConditionHook, airLaunchHook, impactAirSetupHook, impactAirUpdateHook;

struct StepSession {
    Actor actor;
    u32 direction, facing;
    u8 form;
    u16 motion;
    bool guarding, blocked;
};
StepSession stepping{};

struct StepAttack {
    Actor actor;
    u32 action, direction;
};
StepAttack stepAttack{};

constexpr MotionRow StepAttackRow(u32 blend, u32 commands, s16 hit) {
    return {0x05b3, 0x80000000u | blend, 20, 0x0588, 0x80000006u, 40, commands, 1, 1, hit};
}
constexpr MotionRow stepAttackEmpty[] = {StepAttackRow(16, 0x0102c196, 0x0e), StepAttackRow(18, 0x0102c196, 0x0e)};
constexpr MotionRow stepAttackLoaded[] = {StepAttackRow(16, 0x0102c25c, 0x0e), StepAttackRow(18, 0x0102c25c, 0x0e)};
constexpr MotionRow stepAttackNoDebit[] = {StepAttackRow(16, 0x0102c322, 0x16), StepAttackRow(18, 0x0102c322, 0x16)};

u32 CommandTable(const Actor& actor) { return Field(actor.weapon + 0x100); }

void SwitchGroundCommands(const Actor& actor, u32 current, u32 next) {
    // The native evaluator indexes this 48-byte buffer by cancel-table row.
    using Row = u16[11];
    constexpr u32 slots = 0x30;
    const auto* oldRows = reinterpret_cast<const Row*>(current);
    const auto* newRows = reinterpret_cast<const Row*>(next);
    const u32 cache = actor.weapon + 0x10a;
    u8 retained[slots]{};
    for (u32 i = 0; i < slots && oldRows[i][0] != 0xff; ++i) {
        const u8 buffered = Field<u8>(cache + i);
        if (!buffered) continue;
        for (u32 j = 0; j < slots && newRows[j][0] != 0xff; ++j) {
            if (__builtin_memcmp(oldRows[i], newRows[j], sizeof(Row)) == 0) {
                retained[j] = buffered;
                break;
            }
        }
    }
    for (u32 i = 0; i < slots; ++i) Field<u8>(cache + i) = retained[i];
    Field(actor.weapon + 0x100) = next;
}

u32 ThirdSwingTable(bool withSteps) {
    if (session.chain.spent) return u32(withSteps ? edIIISteps : edIIIInactive);
    return u32(withSteps ? edIIIEmptySteps : edIIIEmptyInactive);
}

// Red ED II retains the JPN reaction, X, R and roll rows. Only the
// high-output gesture changes from A-or-chord to X+A. The three new
// B entries start at 120. There is no Valor sheathe or guard overlay.
#include "private_redLoadedII.inc"
#include "private_redEmptyII.inc"

// Only private pointers can need translation. All native JPN inputs are
// in the executable/data image below 01100000. The hint is just an index
// into immutable plugin data. Always compare the current pointer or key.
constexpr unsigned commandCount = sizeof(commandOverlays)/sizeof(commandOverlays[0]);
std::atomic<unsigned> previousOverlay{0};

bool IsPrivateOverlay(decltype(*commandOverlays) row, u32 table) {
    return table == u32(row.valor) || table == u32(row.inactive) ||
           (row.withoutSteps && table == u32(row.withoutSteps));
}

auto GroundOverlay(u32 stock) -> decltype(commandOverlays + 0) {
    const auto hint = previousOverlay.load(std::memory_order_relaxed);
    if (commandOverlays[hint].stock == stock) return commandOverlays + hint;
    for (unsigned i = 0; i < commandCount; ++i) {
        if (commandOverlays[i].stock != stock) continue;
        previousOverlay.store(i, std::memory_order_relaxed);
        return commandOverlays + i;
    }
    return nullptr;
}

u32 NativeTable(u32 table) {
    if (table < 0x01100000u) return table;
    const auto hint = previousOverlay.load(std::memory_order_relaxed);
    if (IsPrivateOverlay(commandOverlays[hint], table)) return commandOverlays[hint].stock;
    if (table == u32(redLoadedII)) return 0x01029cb4;
    if (table == u32(redEmptyII)) return 0x0102bf86;
    if (table == u32(sheatheContactRoll)) return 0;
    if (table == u32(edIIEmptySteps) || table == u32(edIIEmptySheathe) || table == u32(edIIEmptyInactive))
        return 0x0102bf86;
    if (table == u32(edIILoadedSteps) || table == u32(edIILoadedSheathe) || table == u32(edIILoadedInactive))
        return 0x01029cb4;
    for (unsigned i = 0; i < commandCount; ++i) {
        if (!IsPrivateOverlay(commandOverlays[i], table)) continue;
        previousOverlay.store(i, std::memory_order_relaxed);
        return commandOverlays[i].stock;
    }
    for (const auto& overlay : aerialMorphOverlays)
        if (table == u32(overlay.inactive)) return overlay.stock;
    for (const auto& overlay : shieldChargeOverlays)
        if (table == u32(overlay.valor) || (overlay.sheathe && table == u32(overlay.sheathe))) return overlay.stock;
    return table;
}

u32 StepTable(u8 form, u32 direction, bool withSteps = true) {
    if (form) return u32((withSteps ? swordStepTables : swordStepInactive)[direction]);
    return u32((withSteps ? axeStepTables : axeStepInactive)[direction]);
}

// Valor + 4G uses the stock lateral X action with the stock 10/20/44
// clocks. This table differs from the two Valor side tables in row 4 only.
#include "private_redSwordSide.inc"
static_assert(sizeof(redSwordSide) == sizeof(afterStep94) &&
              sizeof(redSwordSide) == sizeof(afterStep95), "Sword step table size");

bool ActiveStepTable(u32 table) {
    return table == StepTable(stepping.form, stepping.direction) ||
           (table == u32(redSwordSide) && stepping.form == 1 && stepping.direction);
}

bool IsCurrentStepTable(u32 table) {
    return ActiveStepTable(table) || StepTable(stepping.form, stepping.direction, false) == table;
}

// Resolve each current header from the same bank. 0x00cbc69c is a
// read-only table lookup. No header survives the command or action check.
bool StepHeaders(const Actor& actor, u8 form, u32 direction, u32 count) {
    const u32 bank = Field(actor.player + 0xc18);
    if (!Heap(bank) || form > 1) return false;
    const u32 first = (form ? 0x0e : 0x5a) + direction;
    const u32 positions = form ? 59 : 57;
    for (u32 i = 0; i < count; ++i) {
        const u32 h = Native<0x00cbc69c, u32>(bank, first + i);
        if (!Heap(h) || Field(h + 4) != 21 || Field(h + 8) != positions ||
            Field(h + 0x30) != 0x00800000) return false;
    }
    return true;
}

inline bool StepMotionAvailable(const Actor& actor, u8 form, u32 direction) {
    return StepHeaders(actor, form, direction, 1);
}

inline bool StepMotionsAvailable(const Actor& actor, u8 form) {
    return StepHeaders(actor, form, 0, 3);
}

bool MatchesStepAction(const Actor& actor) {
    return Same(stepping.actor, actor) &&
        (Field(actor.body + 0x370) & 0xffffff00u) == stepCarriers[stepping.direction] << 16;
}

bool SwordStepGuard(const Actor& actor) {
    return stepping.guarding && stepping.form == 1 && MatchesStepAction(actor) &&
        Field<u16>(actor.player + 0x244) == stepping.motion &&
        (Field(actor.weapon + 0xf0) & GpCircularEffectPolicy::WindowMask) == stepGuard;
}

void CloseStepGuard(const Actor& actor) {
    if (!stepping.guarding) return;
    Native<0x00b039b0>(actor.player, stepGuard);
    stepping.guarding = false;
}

// Capture the incoming terrain state before the native launch controller writes 2 for every variant.
struct ImpactReentry {
    Actor actor;
    u32 action, epoch;
};
ImpactReentry impactReentry{};

void RememberImpact(const SharedAdapter::ReplayFrame& frame) {
    const u32 player = frame.r[0];
    if (impactReentry.actor.player == player) impactReentry = {};
    if (frame.lr != 0x00b0ca48 || frame.r[1] != 6 || frame.r[2] - 0x66 > 1 ||
        !enabled.load(std::memory_order_acquire)) return;
    const auto actor = Blade(player);
    if (actor.player && Field<u8>(actor.body + 0x370) == 2 &&
        Field<u8>(actor.weapon + 0x4bc + 0x34) == 1)
        impactReentry = {actor, frame.r[2], valorEpoch.load(std::memory_order_acquire)};
}

bool IsLongImpactFlight(const Actor& actor) {
    const u32 action = Field(actor.body + 0x370) & 0xffffff00u;
    return (action == 0x00660600u || action == 0x00670600u) &&
           Field<u8>(actor.body + 5) == 1;
}

bool IsImpactAirTable(u32 table) {
    return table == u32(impactAirAxe) || table == u32(impactAirAxeInactive) ||
           table == u32(impactAirSword) || table == u32(impactAirSwordInactive) ||
           table == u32(impactAirUndrawn);
}

u32 ImpactAirTable(const Actor& actor) {
    if (!Native<0x00af12ec, u32>(actor.player)) return u32(impactAirUndrawn);
    const bool active = ValorActive(actor);
    if (Field<u8>(actor.weapon) == axeForm) return u32(active ? impactAirAxe : impactAirAxeInactive);
    return u32(active ? impactAirSword : impactAirSwordInactive);
}

bool SheatheHighOutputOpening(const Actor& actor);

static constexpr unsigned short stowedLedge[2][5][11] = {
    {
    {0x84, 0x7, 0x0, 0x8016, 0x12, 0x0, 0x0, 0x0, 0xa, 0x0, 0x3e7},
    {0x84, 0x5, 0x0, 0x16, 0xa, 0x0, 0x0, 0x0, 0xa, 0x0, 0x3e7},
    {0x0, 0x26, 0xc, 0x8000, 0x0, 0x0, 0x0, 0x41, 0x0, 0x0, 0x0},
    {0x80, 0xf5, 0x0, 0x0, 0x5, 0x0, 0x0, 0x0, 0x32, 0x0, 0x0},
    {0xff, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0},
    },
    {
    {0x84, 0x7, 0x0, 0x8016, 0x12, 0x0, 0x0, 0x0, 0xa, 0x0, 0x3e7},
    {0x84, 0x5, 0x0, 0x16, 0xa, 0x0, 0x0, 0x0, 0xa, 0x0, 0x3e7},
    {0x0, 0x26, 0xc, 0x8000, 0x0, 0x0, 0x0, 0x41, 0x0, 0x0, 0x0},
    {0x80, 0xf5, 0x0, 0x0, 0x5, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0},
    {0xff, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0},
    }
};

void PrepareStepCommands(const Actor& actor) {
    if (!actor.player) return;
    const u32 table = CommandTable(actor);
    const bool valorEnabled = enabled.load(std::memory_order_acquire);
    // Native/red mode needs no remap for an ordinary stock command table.
    // Let previous private sessions and their in-flight cleanup run normally.
    if (!valorEnabled && table < 0x01100000u && table != 0x01029cb4 && table != 0x0102bf86 &&
        !Same(stepping.actor, actor) && !Same(session.actor, actor)) return;
    const u32 original = NativeTable(table);
    const auto motion = Field<u16>(actor.player + 0x244);
    const bool mixed = !valorEnabled && RedModeOn();
    const bool allow = (valorEnabled || mixed) && InputAvailable();
    const bool enabledCommands = valorEnabled && allow;
    const bool canStep = allow && (mixed ? NativeRed(actor) : ValorActive(actor));
    if (table >= 0x01100000u && IsImpactAirTable(table)) {
        const bool inFlight = IsLongImpactFlight(actor) && Field<s16>(actor.body + 0x34c) > 0;
        if (valorEnabled && inFlight) {
            Field(actor.weapon + 0x100) = ImpactAirTable(actor);
        } else {
            if (!valorEnabled && inFlight && Field<float>(actor.player + 0x290) >= 40.0f)
                Native<0x00ca8d30>(actor.player, 0u);
            else
                Native<0x00b53cec>(actor.player, 0u, 0u);
        }
        return;
    }
    // Ordinary ledges keep their native delay and pending input state. MHXX
    // buffers the stowed draw until clock 10, including nonzero launch actions.
    if (table == 0x00f0fc02u || table == 0x00f0fc70u ||
        table == u32(stowedLedge[0]) || table == u32(stowedLedge[1])) {
        const bool second = table == 0x00f0fc70u || table == u32(stowedLedge[1]);
        const bool stowed = valorEnabled && Field<u8>(actor.weapon) == 1 &&
                            !Native<0x00af12ec, u32>(actor.player);
        Field(actor.weapon + 0x100) = stowed ? u32(stowedLedge[second]) :
                                      (second ? 0x00f0fc70u : 0x00f0fc02u);
        return;
    }
    if (table == u32(commonAirLaunch) || table == u32(commonAirLaunch + 1)) {
        // MHXX 2E2D58 rejects the draw chord with a drawn weapon. Leave X
        // and all subsequent rows in the same priority order.
        if (!valorEnabled) Native<0x00ca8d30>(actor.player, 10u);
        else Field(actor.weapon + 0x100) = Native<0x00af12ec, u32>(actor.player)
            ? u32(commonAirLaunch + 1) : u32(commonAirLaunch);
        return;
    }
    if (MatchesStepAction(actor) && stepping.motion == motion) {
        if (Field<float>(actor.player + 0x28c) >= 20.0f) CloseStepGuard(actor);
        if (table && !IsCurrentStepTable(table)) return;
        u32 next = allow ? StepTable(stepping.form, stepping.direction, canStep) : 0u;
        if (mixed && canStep && stepping.form == 1 && stepping.direction && !stepping.blocked &&
            Field<u8>(actor.weapon) == 1) {
            // An X+A chord sets both logical keys. Keep the existing shield
            // thrust table while the chord is decoded or row 3 is pending.
            // Otherwise the native clock-20 X would win before thrust at 24.
            constexpr u32 thrustKey = 1u << redSwordSide[3][4];
            const bool thrust = (Field(actor.body + 0x3e4) & thrustKey) ||
                                (table && Field<u8>(actor.weapon + 0x10a + 3));
            if (!thrust) next = u32(redSwordSide);
        }
        if (next == table) return;
        if (table && next) SwitchGroundCommands(actor, table, next);
        else Native<0x00b53cec>(actor.player, next, 0u);
        return;
    }
    if (session.chain.stage != native && Same(session.actor, actor) && InAxeII(actor)) {
        u32 next = 0;
        const bool inSwing = session.chain.stage == swing && motion == swingIII;
        const bool inRecovery = session.chain.stage == recovery && motion == recoveryIII;
        if (allow && (inSwing || inRecovery)) {
            const bool valorSteps = canStep && StepMotionsAvailable(actor, axeForm);
            next = inSwing ? ThirdSwingTable(valorSteps)
                           : u32(valorSteps ? edIIIRecoverySteps : edIIIRecoveryInactive);
        }
        if (table != next) {
            const bool sameSwing = inSwing && (table == ThirdSwingTable(true) || table == ThirdSwingTable(false));
            const bool sameRecovery = inRecovery &&
                (table == u32(edIIIRecoverySteps) || table == u32(edIIIRecoveryInactive));
            if (next && (sameSwing || sameRecovery)) SwitchGroundCommands(actor, table, next);
            else Native<0x00b53cec>(actor.player, next, 0u);
        }
        return;
    }
    u32 next = original;
    constexpr unsigned shieldRows = sizeof(shieldChargeOverlays)/sizeof(shieldChargeOverlays[0]);
    if (valorEnabled && original >= shieldChargeOverlays[0].stock &&
        original <= shieldChargeOverlays[shieldRows-1].stock) {
        for (const auto& overlay : shieldChargeOverlays) {
            if (original == overlay.stock) {
                next = u32(overlay.sheathe && SheatheHighOutputOpening(actor) ? overlay.sheathe : overlay.valor);
                break;
            }
        }
    }
    if ((original == 0x0102bf86 || original == 0x01029cb4) && InAxeII(actor) && InIISwing(actor) &&
        (enabledCommands || (mixed && canStep))) {
        const bool empty = original == 0x0102bf86;
        if (mixed) next = u32(empty ? redEmptyII : redLoadedII);
        else if (!canStep) next = u32(empty ? edIIEmptyInactive : edIILoadedInactive);
        else if (StepMotionsAvailable(actor, axeForm)) next = u32(empty ? edIIEmptySteps : edIILoadedSteps);
        else next = u32(empty ? edIIEmptySheathe : edIILoadedSheathe);
    }
    if (enabledCommands) {
        if (!canStep) {
            for (const auto& overlay : aerialMorphOverlays) {
                if (original == overlay.stock) {
                    next = u32(overlay.inactive);
                    break;
                }
            }
        }
        const auto form = Field<u8>(actor.weapon);
        const bool swordSpecial = form == 1 && original == swordIdleTable;
        const bool axeSpecial = form == axeForm && (original == axeIdleTable || original == axeSlashFollowupTable);
        if (swordSpecial || axeSpecial) {
            const u32 pressed = Field(actor.body + 0x3a4);
            auto& special = Field(actor.body + 0x3e8);
            special &= ~(1u << 3);
            if (pressed & 1u) {
                // The stock decoder also sets the morph keys for the dedicated attack event.
                auto& keys = Field(actor.body + 0x3e4);
                if (axeSpecial) {
                    if (!(pressed & 0x80u)) keys &= ~(1u << 5);
                } else {
                    const bool morph = (Field<u16>(actor.body + 0x454) & 0x40u) ||
                        ((Field(actor.body + 0x3a0) & 0x80u) && (pressed & 0x100u));
                    if (!morph) keys &= ~(1u << 4);
                }
                special |= 1u << 3;
            }
        }
        const auto* overlay = GroundOverlay(original);
        if (overlay && form == (overlay->axe ? axeForm : 1)) {
            if (!canStep) next = u32(overlay->inactive);
            else if (overlay->withoutSteps && !StepMotionsAvailable(actor, form))
                next = u32(overlay->withoutSteps);
            else next = u32(overlay->valor);
        }
    }
    if (table == next) return;
    if (original == 0x0102bf86 || original == 0x01029cb4 || original == axeIdleTable ||
        original == axeSlashFollowupTable || original == 0x0102bed6 || original == 0x0102c196 ||
        original == 0x0102c25c || original == 0x0102c322 || original == 0x01029ff8 ||
        original == swordMediumGuardTable) {
        SwitchGroundCommands(actor, table, next);
        return;
    }
    if (original == 0x0102c9c0 && (table == original || next == original)) {
        // The two roundslash continuations exchange native buffer slots.
        auto& first = Field<u8>(actor.weapon + 0x110);
        auto& second = Field<u8>(actor.weapon + 0x111);
        const u8 buffered = first;
        first = second;
        second = buffered;
    }
    Field(actor.weapon + 0x100) = next;
}

bool StepFromTable(const Actor& actor) {
    const u32 table = CommandTable(actor);
    if (MatchesStepAction(actor) && stepping.motion == Field<u16>(actor.player + 0x244))
        return ActiveStepTable(table);
    const auto form = Field<u8>(actor.weapon);
    for (const auto& overlay : commandOverlays)
        if (overlay.withoutSteps && table == u32(overlay.valor) && form == (overlay.axe ? axeForm : 1))
            return true;
    if (!InAxeII(actor)) return false;
    if (table == u32(edIIEmptySteps) || table == u32(edIILoadedSteps) ||
        table == u32(redEmptyII) || table == u32(redLoadedII)) return InIISwing(actor);
    if (!Same(session.actor, actor)) return false;
    const auto motion = Field<u16>(actor.player + 0x244);
    return (table == ThirdSwingTable(true) && session.chain.stage == swing && motion == swingIII) ||
        (table == u32(edIIIRecoverySteps) && session.chain.stage == recovery && motion == recoveryIII);
}

u32 StockStepDirection(const Actor& actor, u8 form, u32 action) {
    const auto table = NativeTable(CommandTable(actor));
    if (form == 1 && Field<u16>(actor.player + 0x244) == sawMotion &&
        (Field(actor.body + 0x370) & 0xffffff00u) == 0x00060000u &&
        (action == 6 || action - 13 < 2)) return action == 6 ? 0u : action == 14 ? 1u : 2u;
    // Stock drawn axe idle and movement share the same B row.
    if (form == axeForm && action == 6 && table == axeIdleTable && Field<u8>(actor.body + drawnWeapon) == 1)
        return 0;
    // Use the original command clocks and cache for stock follow-ups.
    if (action - 0x9e < 3) {
        if (form == axeForm && MixedRed(actor))
            for (const auto& overlay : commandOverlays)
                if (overlay.axe && overlay.stock == table && table != axeIdleTable)
                    return action == 0x9e ? 0u : action == 0xa0 ? 1u : 2u;
        return 3;
    }
    if (form == 1) {
        if (table == swordMediumGuardTable && MixedRed(actor))
            return action == 6 ? 0u : action == 0x0e ? 1u : 2u;
        if (table == swordIdleTable && action == 6) return 0;
        for (const auto candidate : swordEvadeTables) {
            if (table == candidate) return action == 6 ? 0u : action == 0x0e ? 1u : 2u;
        }
    }
    return 3;
}

bool HandleStepReplacement(SharedAdapter::ReplayFrame& frame, const Actor& actor, bool stepCommand) {
    if (!actor.player) return false;
    const u32 variant = frame.r[2] - firstStepCommand;
    const bool privateCommand = stepCommand && variant < 3;
    const auto form = Field<u8>(actor.weapon);
    const u32 direction = privateCommand ? variant : stepCommand ? StockStepDirection(actor, form, frame.r[2]) : 3;
    const bool begin = direction < 3 && (!privateCommand || StepFromTable(actor)) &&
        ExtraRoutes(actor) && InputAvailable() &&
        StepMotionAvailable(actor, form, direction) && Native<0x00b082c0, u32>(actor.player, 150u);
    if (privateCommand && !begin) {
        frame.next = frame.lr;
        return true;
    }
    if (Same(stepping.actor, actor)) {
        if (MatchesStepAction(actor)) {
            const u32 action = frame.r[2];
            if (frame.lr == nativeCommandReturn && frame.r[1] == 4 &&
                (action == 0x14 || action == 0x26) && stepping.form == axeForm && stepping.motion &&
                Field<u16>(actor.player + 0x244) == stepping.motion &&
                IsCurrentStepTable(CommandTable(actor)))
                stepAttack = {actor, action, stepping.direction};
            CloseStepGuard(actor);
        }
        if (IsCurrentStepTable(CommandTable(actor)))
            Native<0x00b53cec>(actor.player, 0u, 0u);
        stepping = {};
    }
    const u32 table = CommandTable(actor);
    const u32 native = NativeTable(table);
    if (table != native) Field(actor.weapon + 0x100) = native;
    if (begin) {
        if (InAxeII(actor)) ClearSwing(actor);
        u32 facing = keepStepFacing;
        if (form == 1 && Native<0x00af3870, u32>(actor.player, 0u)) {
            // The three source root tracks travel along local +Z, +X and -X.
            constexpr u32 rootOffsets[] = {0, 0x4000, 0xc000};
            const u32 camera = Native<0x00af9a70, u32>(actor.player);
            const auto padAngle = Field<u16>(actor.body + 0x3c0);
            facing = u16(camera + padAngle - 0x4000u - rootOffsets[direction]);
        }
        stepping = {actor, direction, facing, form, 0, false, false};
        frame.r[2] = stepCarriers[direction];
    }
    return false;
}

extern "C" __attribute__((used, noinline))
void ValorStepAttackPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[7] = frame->r[1] + (frame->r[5] << 5);
    frame->next = stepAttackSite + 4;
    const u32 player = frame->r[4];
    if (player != stepAttack.actor.player || !player) return;
    const auto actor = Blade(player);
    if (!Same(stepAttack.actor, actor) || Field<u8>(actor.weapon) != axeForm ||
        (Field(actor.body + 0x370) & 0xffffff00u) != ((stepAttack.action << 16) | 0x400u)) {
        stepAttack = {};
        return;
    }
    const u32 bank = Field(player + 0xc18);
    if (!Heap(bank) || !Heap(Native<0x00cbc69c, u32>(bank, 0xb3u))) {
        stepAttack = {};
        return;
    }
    const auto side = stepAttack.direction == 2;
    frame->r[7] = u32(stepAttack.action == 0x26 ? &stepAttackNoDebit[side] : &stepAttackEmpty[side]);
    frame->r[8] = u32(&stepAttackLoaded[side]);
}
FRAME_REPLAY(ValorStepAttackReplay, 0, ValorStepAttackPolicy)

extern "C" __attribute__((used, noinline))
void ValorStepSoundConditionPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = stepSoundConditionSite + 4;
    frame->next = 0x00b2d284;
    if (frame->r[1] != 0x33) return;
    const auto actor = Blade(frame->r[0]);
    if (!actor.player) return;
    const u32 motion = Field<u16>(actor.player + 0x244);
    if (motion - 0x050e > 2 && motion - 0x055a > 2 && motion - 0x05b4 > 2) return;
    // The MHXX MSS condition selects the stock 8-bit equipment bank.
    frame->r[0] = Native<0x002f4ecc, u32>(0u, actor.player) == 1;
    frame->next = frame->lr;
}
FRAME_REPLAY(ValorStepSoundConditionReplay, 0, ValorStepSoundConditionPolicy)

// MHXX W14 reaches the shared step at 0034440C in either form.
// The six non-looping clips all use option 0x11. The skill tests use
// the upcoming clock (00262DBC, 00A5F4AC), not the GP or root cursor.
inline void StepDistance(u32 player, u32 direction) {
    if (!Native<0x00b2cc44, u32>(player)) return;
    const float elapsed = Field<float>(player + 0x14);
    const float now = Field<float>(player + 0x28c);
    const float rate = Field<float>(player + 0x29c);
    if (!(elapsed > 0.0f) || !(rate > 0.0f)) return;
    const float next = now + (rate * elapsed + 0.0001f);
    // Only comparisons with integer 4 and 17 survive the original
    // snap-to-integer rule. Once 17 is reached the tail lasts to exit.
    if (!(next + 0.0005f >= 4.0f)) return;
    const bool tail = next + 0.0005f >= 17.0f;
    if (direction == 0) {
        Native<0x00b13750>(player, tail ? 1.0f : 6.6f);
    } else {
        const float speed = tail ? 1.0f : 6.0f;
        Native<0x00b13688>(player, direction == 1 ? speed : -speed);
    }
}

bool UpdateStep(u32 player) {
    if (stepping.actor.player != player || !player) return false;
    const auto actor = Blade(player);
    if (!MatchesStepAction(actor)) {
        stepping = {};
        return false;
    }
    const auto form = stepping.form;
    if ((enabled.load(std::memory_order_acquire) || RedModeOn()) && Field<u8>(actor.weapon) == form) {
        if (!stepping.motion && StepMotionAvailable(actor, form, stepping.direction)) {
            const u32 motion = (form ? 0x050e : 0x055a) + stepping.direction;
            const u32 commands = form == 1 && stepping.direction && !enabled.load(std::memory_order_acquire) &&
                MixedRed(actor) ? u32(redSwordSide) : StepTable(form, stepping.direction);
            const MotionRow row{motion, 0x80000000u | (form ? 4u : 10u), 0, 0xffff, 0, 0,
                                commands, 0xff, 0, 0};
            if (Play(actor, row)) {
                stepping.motion = motion;
                // Install one native evade timer after successful motion admission.
                // The JPN scale matches MHXX mode 0, plus MH4G's own Evasion +3.
                Native<0x00b20c10>(player, 0u);
                // The shared native evade setup applies the 150 stamina debit and movement flags.
                Native<0x00b0b4cc>(player, 0u, 0u, 0u);
                Native<0x00b20a8c>(player, form ? 3u : 0u, 1u);
                Field<u8>(actor.body + 5) = 1;
                if (form) {
                    if (stepping.facing != keepStepFacing) {
                        Field(actor.body + 0x24) = stepping.facing;
                        Field(actor.weapon + 0xb0) = stepping.facing;
                    }
                    Native<0x00b56160>(player, stepGuard);
                    stepping.guarding = true;
                    ChargeBladeGp::ObserveSharedWindow({player, actor.weapon, Field(actor.body + 0x370)});
                }
                return true;
            }
        } else if (stepping.motion == Field<u16>(player + 0x244) && stepping.motion &&
                   !Native<0x00af1d90, u32>(player)) {
            StepDistance(player, stepping.direction);
            if (Field<float>(player + 0x28c) >= 20.0f) CloseStepGuard(actor);
            return true;
        }
    }
    CloseStepGuard(actor);
    Native<0x00b53cec>(player, 0u, 0u);
    stepping = {};
    Native<0x00aff5a4>(player);
    return true;
}
