// Compiled with shared_action_setter.cpp. These are the only native owners for
// the shared update clock and the guarded Valor effect path in the JPN merge.
extern "C" void Q15TickPlayer(u32 player);
extern "C" void ValorTickPlayer(u32 player);

namespace SharedAdapter {
namespace {
constexpr u32 playerClockSite = 0x00b01330, playerClockWord = 0xe594029c;
constexpr u32 fxLookupSite = 0x00bed3b8, fxLookupWord = 0xe7902101;

// The original game may be executing through our own branch by the time the
// other consumer is enabled from START. Match only this instance's readback.
struct OwnedReplay {
    CTRPluginFramework::Hook hook;
    u32 applied = 0;
    bool Accepts(u32 site, u32 word) {
        if (!hook.IsEnabled()) return NativeWord(site, word);
        return applied && NativeWord(site, applied);
    }
    bool Install(u32 site, u32 word, u32 callback) {
        if (hook.IsEnabled()) return Accepts(site, word);
        if (!AttachReplay(hook, site, word, callback)) return false;
        // The pinned CTRPF SDK emits an A32 B into one of 341 twelve-byte
        // wrappers. A success status alone cannot identify the displaced word.
        if (CTRPluginFramework::Process::Read32(site, applied) && (applied >> 24) == 0xea) {
            const u32 slot = site + 8 + 4 * (applied & 0xffffff) - 0x01e80000;
            if (slot < 341 * 12 && slot % 12 == 0) return true;
        }
        hook.Disable();
        applied = 0;
        return false;
    }
};
OwnedReplay clockOwner, fxOwner;
}

extern "C" __attribute__((used, noinline))
void SharedPlayerClockPolicy(ReplayFrame* frame, unsigned) {
    // The two original policies both displaced this same LDR. Its result must
    // be captured once, before either consumer can update local effect state.
    frame->r[0] = *reinterpret_cast<const volatile u32*>(frame->r[4] + 0x29c);
    frame->next = playerClockSite + 4;
    const u32 player = frame->r[6];
    Q15TickPlayer(player);
    ValorTickPlayer(player);
}
FRAME_REPLAY(SharedPlayerClockReplay, 0, SharedPlayerClockPolicy)

bool PlayerClockMatches() {
    return clockOwner.Accepts(playerClockSite, playerClockWord);
}

bool AttachPlayerClock() {
    return clockOwner.Install(playerClockSite, playerClockWord, u32(&SharedPlayerClockReplay));
}

bool EffectPathMatches() {
    return fxOwner.Accepts(fxLookupSite, fxLookupWord);
}

bool AttachEffectPath(u32 callback) {
    return fxOwner.Install(fxLookupSite, fxLookupWord, callback);
}
}
