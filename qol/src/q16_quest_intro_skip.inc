#include "replay_frame.hpp"

namespace QoL {
using namespace CTRPluginFramework;
namespace {
constexpr u32 skipRequestRead = 0x0019e024;
constexpr u32 demoSingleton = 0x00f96a18;
constexpr u32 padSingleton = 0x01037c4c;
constexpr u32 requestDemoSkip = 0x001a1d70;
constexpr u32 startButton = 1u << 3;

Hook questIntroSkipHook;
std::atomic<bool> questIntroSkipEnabled{false};
}

extern "C" __attribute__((used, noinline))
void Q16QuestIntroSkipPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    const u32 demo = frame->r[5];
    const u32 gameControl = frame->r[1];
    const auto* pendingSkip = reinterpret_cast<volatile const u8*>(demo + 0x18);

    // The native update reaches this load after checking playback and skip eligibility.
    // Match the gameplay mode used by the touch SKIP panel.
    if (!*pendingSkip && questIntroSkipEnabled.load(std::memory_order_acquire)
        && demo == *reinterpret_cast<volatile const u32*>(demoSingleton)
        && *reinterpret_cast<volatile const u8*>(gameControl + 0x2b) == 1) {
        const u32 pad = *reinterpret_cast<volatile const u32*>(padSingleton);
        // sPad's press edge is computed before sMhPad remaps logical controls.
        if (pad && (*reinterpret_cast<volatile const u32*>(pad + 0x94) & startButton))
            reinterpret_cast<void (*)(u32)>(requestDemoSkip)(demo);
    }

    frame->r[0] = *pendingSkip;
    frame->next = skipRequestRead + 4;
}

FRAME_REPLAY(Q16QuestIntroSkipCheck, 0, Q16QuestIntroSkipPolicy)

namespace {
bool AttachQuestIntroSkip() {
    constexpr struct {
        u32 address;
        u32 word;
    } preimages[] = {
        {0x0019e020, 0x1a000051}, // Native eligibility branch.
        {0x0019e028, 0xe3500000}, // Consume the original request byte.
        {0x001a1d70, 0xe5d01011}, {0x001a1d74, 0xe3510005},
        {0x001a1d78, 0x1a000005}, {0x001a1d7c, 0xe590109c},
        {0x001a1d80, 0xe5902098}, {0x001a1d84, 0xe0411002},
        {0x001a1d88, 0xe3510046}, {0x001a1d8c, 0xa3a01001},
        {0x001a1d90, 0xa5c01018}, {0x001a1d94, 0xe12fff1e},
        {0x0059e814, 0xe3100008}, {0x0059e818, 0x13844008},
        {0x0059ea3c, 0xe1c42009}, {0x0059ea48, 0xe5872068},
    };
    for (const auto& preimage : preimages) {
        if (!SharedAdapter::NativeWord(preimage.address, preimage.word))
            return false;
    }
    return SharedAdapter::AttachReplay(questIntroSkipHook, skipRequestRead, 0xe5d50018,
                                       reinterpret_cast<u32>(&Q16QuestIntroSkipCheck));
}

void ToggleQuestIntroSkip(MenuEntry* entry) {
    const bool enable = !questIntroSkipEnabled.load(std::memory_order_acquire);
    if (enable && !AttachQuestIntroSkip()) {
        entry->Name() = "START skips quest intros [OFF] (hook refused)";
        return;
    }
    questIntroSkipEnabled.store(enable, std::memory_order_release);
    entry->Name() = enable ? "START skips quest intros [ON]" : "START skips quest intros [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}

void AppendQuestIntroSkip(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("START skips quest intros [OFF]", nullptr, ToggleQuestIntroSkip,
        "Press 3DS START during a skippable quest intro. The touch SKIP panel also works.");
    FeatureSettings::Track(FeatureSettings::Id::QuestIntroSkip, entry, nativePreimages);
    menu.Append(entry);
}
}
