// Offline MH4G W14 step controller for a step selected by the command layer.
// The caller owns action submission and calls cancel before replacing that action.
namespace {
using u32 = unsigned;
using u16 = unsigned short;
using u8 = unsigned char;

enum Event : u32 { begin = 1, advance, cancel };
constexpr u32 localPlayer = 0x0106c3f4;
constexpr u32 firstStep = 0x11b;
constexpr u32 guardFlag = 0x10;
constexpr float guardEnd = 20.0f;

struct Actor {
    u32 player, body, work;
};

struct State {
    Actor actor;
    u32 actionTag, motion;
    bool guardOwned;
};

struct MotionRow {
    u32 first, option0, start0, second, option1, start1, commands;
    u8 effectPhase, commandPhase;
    short effect;
};
static_assert(sizeof(MotionRow) == 32, "MH4G motion descriptor");

template<class T = u32>
volatile T& Field(u32 address) {
    return *reinterpret_cast<volatile T*>(address);
}

template<u32 Address, class Result = void, class... Args>
Result Native(Args... args) {
    return reinterpret_cast<Result(*)(Args...)>(Address)(args...);
}

bool Heap(u32 pointer) {
    return pointer >= 0x08000000 && pointer < 0x3fff0000 && !(pointer & 3);
}

Actor LocalBlade(u32 player) {
    if (!Heap(player) || player != Field(localPlayer) || Field(player) != 0x00e4f8f8) return {};
    const auto body = Field(player + 0xe30);
    const auto work = Field(player + 0xa29c);
    if (!Heap(body) || !Heap(work) || Field<u8>(body + 0x31) != 14) return {};
    return {player, body, work};
}

void CloseGuard(State& state) {
    if (state.guardOwned) Native<0x00b039b0>(state.actor.player, guardFlag);
    state.guardOwned = false;
}
}

// Returns one while the private motion is active. The prototype is driven by the
// offline native-motion and guard-admission replays.
extern "C" __attribute__((section(".text.startup")))
u32 valor_step(State* state, unsigned event, u32 player, u32 sourceAction) {
    if (event == begin) {
        const u32 variant = sourceAction - firstStep;
        if (state->actor.player || variant >= 3) return 0;
        const auto actor = LocalBlade(player);
        if (!actor.player || !Native<0x00b082c0, u32>(player, 150u)) return 0;
        const u32 form = Field<u8>(actor.work);
        if (form > 1) return 0;
        const bool sword = form == 1;
        const u32 motion = (sword ? 0x050eu : 0x055au) + variant;
        const u32 bank = Field(player + 0xc18);
        if (!Heap(bank)) return 0;
        const u32 header = Native<0x00cbc69c, u32>(bank, motion & 0xff);
        if (!Heap(header) || Field(header + 4) != 21 || Field(header + 8) != (sword ? 59u : 57u) ||
            Field(header + 0x30) != 0x00800000) return 0;

        const MotionRow row{motion, 0x80000000u | (sword ? 4u : 10u), 0, 0xffff, 0, 0, 0, 0xff, 0xff, 0};
        Native<0x00b0cfd0>(player, &row, 0u, 0u);
        if (Field<u16>(player + 0x244) != motion) return 0;
        const bool ownGuard = sword && !(Field(actor.work + 0xf0) & guardFlag);
        *state = {actor, Field(actor.body + 0x370), motion, ownGuard};
        if (ownGuard) Native<0x00b56160>(player, guardFlag);
        return 1;
    }

    if ((event != advance && event != cancel) || !state->actor.player || player != state->actor.player)
        return 0;
    const auto actor = LocalBlade(player);
    if (actor.body != state->actor.body || actor.work != state->actor.work ||
        Field(actor.body + 0x370) != state->actionTag) {
        state->actor.player = 0;
        return 0;
    }
    if (event == cancel || Field<u16>(player + 0x244) != state->motion ||
        Field<u8>(actor.work) != (state->motion < 0x055a ? 1u : 0u) ||
        Native<0x00af1d90, u32>(player)) {
        CloseGuard(*state);
        state->actor.player = 0;
        return 0;
    }
    if (Field<float>(player + 0x290) >= guardEnd) CloseGuard(*state);
    return 1;
}
