// Offline core for one local MH4G Charge Blade. Inputs use the two logical
// command bits verified in MHXX. The caller supplies this actor's animation clock.
namespace {
enum Stage : unsigned { native, opening, swing, recovery };
enum Event : unsigned { enterFromII = 1, motionEnd, secondBurstWindow, returnToII, cancel, commandSample };
enum Result : unsigned { none, startIII, startSwing, startRecovery, rearmBurst, requestII, release };
struct State {
    Stage stage;
    bool spent;
    bool passedSecondWindow;
    bool buffered;
};
struct InputSample {
    unsigned logicalPress;
    float motionFrame;
    unsigned nativeIISwing;
};
}

// The caller owns the state for this actor and supplies its weapon's loaded-phial byte.
// eligible represents the local axe, active Valor and enabled module together.
extern "C" unsigned valor_ed_step(State* state, unsigned event, unsigned eligible, volatile unsigned char* phials,
                                  const InputSample* input) {
    if (!eligible || event == cancel) {
        const bool owned = state->stage != native;
        *state = {};
        return owned ? release : none;
    }
    if (event == commandSample) {
        const bool fromII = state->stage == native && input->nativeIISwing;
        const float start = fromII ? 116.0f : 114.0f;
        const float end = fromII ? 140.0f : 148.0f;
        if ((!fromII && state->stage != swing) ||
            !(input->motionFrame >= start - 20.0f && input->motionFrame <= end)) {
            state->buffered = false;
            return none;
        }
        if (input->logicalPress & (fromII ? (1u << 31) : (1u << 6))) state->buffered = true;
        if (!state->buffered || input->motionFrame < start) return none;
        state->buffered = false;
        event = fromII ? enterFromII : returnToII;
    }
    switch (state->stage) {
        case native:
            if (event != enterFromII) return none;
            state->stage = opening;
            state->spent = *phials > 0;
            state->passedSecondWindow = 0;
            state->buffered = false;
            if (state->spent) --*phials;
            return startIII;
        case opening:
            if (event != motionEnd) return none;
            state->stage = swing;
            return startSwing;
        case swing:
            if (event == returnToII) {
                *state = {};
                return requestII;
            }
            if (event == motionEnd) {
                state->stage = recovery;
                state->buffered = false;
                return startRecovery;
            }
            if (event == secondBurstWindow && state->spent && !state->passedSecondWindow) {
                state->passedSecondWindow = 1;
                return rearmBurst;
            }
            return none;
        case recovery:
            if (event != motionEnd) return none;
            *state = {};
            return release;
    }
    return none;
}
