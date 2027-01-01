constexpr u32 highOutputRowsSite = 0x00cac5b0, highOutputRowsWord = 0xe59f13b4;
constexpr u32 highOutputTierWord = 0xe1d006fe;
constexpr u32 highOutputTiers[] = {
    0x00cac628, 0x00cac6a8, 0x00cac708, 0x00cac840, 0x00cac8a8, 0x00cac9f4, 0x00cacac8,
};
constexpr u16 sheatheHighOutputClip = 0x05bf;
Hook highOutputRowsHook, highOutputTierHooks[7];

struct HighOutputRows {
    MotionRow loaded, unused[4], empty;
    constexpr HighOutputRows(u32 motion, u32 blend)
        : loaded{motion, blend, 0, 0x0580, 0, 0, 0, 1, 0, 0}, unused{}, empty(loaded) {}
};
static_assert(offsetof(HighOutputRows, empty) == 0xa0, "Native high-output descriptor stride");

constexpr HighOutputRows thirdHighOutput{0x058b, 10};
constexpr HighOutputRows sheatheHighOutput{sheatheHighOutputClip, 6};
constexpr MotionRow sheatheHighOutputReady{0x058c, 0, 48, 0xffff, 0, 0, 0, 0xff, 0xff, 0};

struct HighOutputSession {
    Actor actor;
    const HighOutputRows* opening;
    u32 variant;
};
HighOutputSession highOutput{};

bool SheatheHighOutputOpening(const Actor& actor) {
    return highOutput.opening == &sheatheHighOutput && SameTransition(highOutput.actor, actor);
}

void BindHighOutput(const Actor& actor, const SharedAdapter::ReplayFrame& frame, bool sheatheAttack) {
    if (frame.lr != nativeCommandReturn || frame.r[1] != 4 ||
        (!enabled.load(std::memory_order_acquire) &&
         !(RedModeOn() && frame.r[2] == 0x29))) return;
    if (frame.r[2] == 0x28 && sheatheAttack && HasSheatheMotion(actor, sheatheHighOutputClip, 25)) {
        highOutput = {actor, &sheatheHighOutput, 0};
    } else if (frame.r[2] == 0x29 && SameTransition(session.actor, actor) && session.chain.stage == swing &&
               Field<u16>(actor.player + 0x244) == swingIII) {
        highOutput = {actor, &thirdHighOutput, 1};
    }
}

bool ContinueSheatheHighOutput(const Actor& actor, const SharedAdapter::ReplayFrame& frame) {
    if (frame.r[1] != 4 || !enabled.load(std::memory_order_acquire) || !SameTransition(valorGauge.actor, actor))
        return false;
    const auto previous = Field(actor.body + 0x370) & 0xffffff00u;
    if ((previous != 0x00280400 && previous != 0x00460400) ||
        valorGauge.cancelAction != (previous >> 16) + 1) return false;
    const u32 move = frame.r[2];
    if (frame.lr == nativeCommandReturn) return move == 0x46;
    return frame.lr == nativeResultReturn && (move - 0x2d <= 1 || move - 0x3b <= 1);
}

extern "C" __attribute__((used, noinline))
void ValorHighOutputRowsPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[1] = Field(0x00cac96c);
    frame->next = highOutputRowsSite + 4;
    if (frame->r[4] != highOutput.actor.player ||
        (!enabled.load(std::memory_order_acquire) && !(RedModeOn() && highOutput.opening == &thirdHighOutput))) return;
    const auto actor = Blade(frame->r[4]);
    if (!SameTransition(highOutput.actor, actor) || frame->r[5] != highOutput.variant) return;

    // The controller adds its variant stride and, for empty phials, its second bank stride.
    frame->r[1] = u32(highOutput.opening) - highOutput.variant * sizeof(MotionRow);
    if (highOutput.opening == &sheatheHighOutput && Field<u8>(actor.body + 5) == 1 &&
        Field<u16>(actor.player + 0x244) == sheatheHighOutputClip) {
        if (!Native<0x00af1d90, u32>(actor.player) || Play(actor, sheatheHighOutputReady))
            frame->next = 0x00cac6d8;
    }
}

extern "C" __attribute__((used, noinline))
void ValorHighOutputTierPolicy(SharedAdapter::ReplayFrame* frame, unsigned route) {
    frame->r[0] = EffectiveShieldTier(frame->r[4], frame->r[0]);
    frame->next = highOutputTiers[route] + 4;
}

FRAME_REPLAY(ValorHighOutputRowsReplay, 0, ValorHighOutputRowsPolicy)
FRAME_REPLAY(ValorHighOutputTier0Replay, 0, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier1Replay, 1, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier2Replay, 2, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier3Replay, 3, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier4Replay, 4, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier5Replay, 5, ValorHighOutputTierPolicy)
FRAME_REPLAY(ValorHighOutputTier6Replay, 6, ValorHighOutputTierPolicy)

bool HighOutputSitesReady() {
    if (!SharedAdapter::NativeWord(highOutputRowsSite, highOutputRowsWord)) return false;
    for (const u32 address : highOutputTiers)
        if (!SharedAdapter::NativeWord(address, highOutputTierWord)) return false;
    return true;
}

bool AttachHighOutput() {
    const u32 replays[] = {
        u32(&ValorHighOutputTier0Replay), u32(&ValorHighOutputTier1Replay), u32(&ValorHighOutputTier2Replay),
        u32(&ValorHighOutputTier3Replay), u32(&ValorHighOutputTier4Replay), u32(&ValorHighOutputTier5Replay),
        u32(&ValorHighOutputTier6Replay),
    };
    for (u32 i = 0; i < sizeof(replays) / sizeof(replays[0]); ++i)
        if (!SharedAdapter::AttachReplay(highOutputTierHooks[i], highOutputTiers[i], highOutputTierWord, replays[i]))
            return false;
    return SharedAdapter::AttachReplay(highOutputRowsHook, highOutputRowsSite, highOutputRowsWord,
                                       u32(&ValorHighOutputRowsReplay));
}
