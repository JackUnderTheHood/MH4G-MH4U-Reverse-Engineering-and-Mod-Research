namespace QoL {
namespace Q12 {
namespace Gauge = SharpnessHud::Feedback;
using namespace CTRPluginFramework;

namespace {
constexpr u32 localPlayer = 0x01062ed4;
constexpr u32 bodyOffset = 0xe30, workOffset = 0xa29c;
constexpr u32 itemBar = 0x236, selectedSlot = 0x584, usedItem = 0x586;
constexpr u16 stone = 0x00a8, portable = 0x0305;
constexpr unsigned pouchStart = 8, pouchEnd = 40, emptyHand = 44;

constexpr u32 questInit = 0x00ae2788, questReset = 0x00b529d0;
constexpr u32 updateSelection = 0x00ae2068, hudQuantity = 0x00b73bf8, barQuantity = 0x00b788c0;
constexpr u32 sharpenBegin = 0x00b40e08, sharpenUpdate = 0x00b40dec;
constexpr u32 stockCommit = 0x00b41060, consumeItem = 0x00b41074;
constexpr u32 afterCommit = 0x00b410b0, motionEnd = 0x00b41140;
constexpr u32 visualEffects = 0x00b410ac, exitAction = 0x00b40ed4;
constexpr u32 endAction = 0x00b41144;
constexpr u32 nativeConsume = 0x00b561a4, nativeInfiniteItem = 0x005cebb0;
constexpr u32 nativeStickHeading = 0x00b25eac, nativeStickHeadingWord = 0xe92d4010;

std::atomic<bool> rollEnabled{false};
std::atomic<u32> displayedSpare{0};

// The quest init, actor reset, item selection and action handlers own these on the game thread.
struct Actor {
    u32 player, body, work;
};
struct Quest {
    u32 player, body;
    unsigned slot;
};
Quest quest{};

struct Sharpening {
    Actor actor;
    u16 item;
    bool spare;
    bool canRoll, settled, flashed;
};
Sharpening sharpening{};

template <typename T>
volatile T& Field(u32 address) { return *reinterpret_cast<volatile T*>(address); }

bool IsActorAddress(u32 address) {
    return !(address & 3) && address >= 0x08000000 && address < 0x3fff0000;
}

bool IsLocal(u32 player) {
    return IsActorAddress(player) && Field<u32>(localPlayer) == player;
}

Actor CurrentActor(u32 player) {
    if (!IsLocal(player)) return {};
    const u32 body = Field<u32>(player + bodyOffset);
    const u32 work = Field<u32>(player + workOffset);
    if (!IsActorAddress(body) || !IsActorAddress(work)) return {};
    return {player, body, work};
}

u32 Slot(u32 body, unsigned index) { return body + itemBar + 4 * index; }

bool Holds(u32 row, u16 item, s16 quantity) {
    return Field<u16>(row) == item && Field<s16>(row + 2) == quantity;
}

bool IsDisplayedSpare(u32 row, u32 item) {
    return item == stone && displayedSpare.load(std::memory_order_acquire) == row;
}

void ForgetQuest() {
    quest = {};
    displayedSpare.store(0, std::memory_order_release);
}

bool IsQuestBar(u32 body) { return Holds(Slot(body, emptyHand), 0x0790, 1); }

void RememberQuest(u32 player) {
    if (!IsActorAddress(player) || !reinterpret_cast<u32(*)(u32)>(0x00ce7890)(player))
        return;
    const u32 body = Field<u32>(player + bodyOffset);
    ForgetQuest();
    Gauge::CancelCue();
    sharpening = {};
    if (IsActorAddress(body) && IsQuestBar(body)) quest = {player, body, 0};
}

void RefreshSpare(u32 player) {
    if (!quest.player || quest.player != player) return;
    const auto actor = CurrentActor(player);
    if (actor.body != quest.body || !IsQuestBar(actor.body)) {
        ForgetQuest();
        return;
    }
    if (quest.slot && !Holds(Slot(actor.body, quest.slot), stone, 1)) {
        quest.slot = 0;
        displayedSpare.store(0, std::memory_order_release);
    }
    const u32 world = Field<u32>(0x00f976b8);
    const bool offer = whetstoneEnabled.load(std::memory_order_acquire) && world &&
                       Field<u8>(world + 0x2f0d) && Field<u8>(actor.body);
    if (!offer && !quest.slot) return;

    unsigned real = emptyHand;
    for (unsigned i = pouchStart; i < pouchEnd; ++i) {
        const u32 row = Slot(actor.body, i);
        if (Field<u16>(row) == stone && Field<s16>(row + 2) > 0) {
            real = i;
            break;
        }
    }
    if (!offer || real != emptyHand) {
        if (quest.slot) {
            const u32 row = Slot(actor.body, quest.slot);
            displayedSpare.store(0, std::memory_order_release);
            Field<s16>(row + 2) = 0;
            Field<u16>(row) = 0;
            if (Field<u16>(actor.work + selectedSlot) == quest.slot)
                Field<u16>(actor.work + selectedSlot) = real;
            quest.slot = 0;
        }
        return;
    }
    if (quest.slot) return;

    for (unsigned i = emptyHand; i > pouchEnd;) {
        const u32 row = Slot(actor.body, --i);
        if (!Holds(row, 0, 0)) continue;
        Field<u16>(row) = stone;
        Field<s16>(row + 2) = 1;
        quest.slot = i;
        displayedSpare.store(row, std::memory_order_release);
        break;
    }
}

bool OwnsSharpening(u32 player) {
    const auto& actor = sharpening.actor;
    return actor.player == player && IsLocal(player) &&
           Field<u32>(player + bodyOffset) == actor.body &&
           Field<u32>(player + workOffset) == actor.work &&
           Field<u8>(actor.body + 0x371) == 0 && Field<u16>(actor.body + 0x372) == 0x5a &&
           Field<u16>(actor.work + usedItem) == sharpening.item;
}

void BeginSharpening(u32 player) {
    const auto actor = CurrentActor(player);
    if (!actor.player) return;
    Gauge::CancelCue();
    sharpening = {};
    const u16 item = Field<u16>(actor.work + usedItem);
    if (item != stone && item != portable) return;
    const bool spare = item == stone && quest.player == player && quest.body == actor.body &&
                       quest.slot && Field<u16>(actor.work + selectedSlot) == quest.slot &&
                       Holds(Slot(actor.body, quest.slot), stone, 1);
    sharpening = {actor, item, spare, rollEnabled.load(std::memory_order_acquire), false, false};
}

bool RequestRoll(u32 player) {
    if (!sharpening.canRoll || !OwnsSharpening(player)) return false;
    const auto& actor = sharpening.actor;
    // Native AFF754/B20844 produces command 4 from the B press. Use the
    // local actor's effective input and the stock group-0 roll stamina gate.
    if (!(Field<u32>(actor.body + 0x3a4) & 0x40) || !(Field<u32>(actor.body + 0x3d4) & 0x10))
        return false;
    const u32 inputState = Field<u32>(0x00f9fb1c);
    if (!inputState || reinterpret_cast<u32(*)(u32, u32)>(0x0069d624)(inputState, 5) ||
        reinterpret_cast<u32(*)(u32)>(0x0069d2c8)(inputState) ||
        !reinterpret_cast<u32(*)(u32, u32)>(0x00b082c0)(player, 150))
        return false;
    // B13FB4 supplies the Circle Pad threshold. The stock heading helper uses
    // the current camera and stick angle. Turn before entering the forward roll.
    if (Field<u16>(actor.body + 0x3c4) >= 0x32) {
        reinterpret_cast<void(*)(u32)>(nativeStickHeading)(player);
        Field<u32>(actor.body + 0x24) = Field<u32>(actor.work + 0xb0);
    }
    Gauge::CancelCue();
    sharpening = {};
    reinterpret_cast<void(*)(u32, u32, u32, u32)>(0x00b05488)(player, 0, 6, 0);
    return true;
}

// Observe the same pure crossing test used by the next native BL. With a
// null output pointer the helper does not modify any motion or effect state.
// Read the game's own VLDR literal. Do not hardcode a cursor or a wait count.
constexpr u32 flashCrossing = 0x00af31fc;
void ObserveFlash(u32 player, SharedAdapter::ReplayFrame* f) {
    auto& cue = Gauge::fx.cue;
    // The flash crossing can be replayed by a paused or stepped clock.
    if (sharpening.flashed && OwnsSharpening(player)) {
        f->next = afterCommit + 0x80;
        return;
    }
    if (!cue.body || Gauge::fx.player != player) return;
    if (!OwnsSharpening(player) || !SharpnessHud::enabled.load(std::memory_order_acquire) ||
        Gauge::readyState.load(std::memory_order_acquire) != sharpening.actor.work) {
        Gauge::CancelCue();
        return;
    }
    if (cue.writing) Gauge::CommitCue();
    if (!cue.body || !cue.committed ||
        !reinterpret_cast<u32(*)(u32, u32, u32, float, float)>(flashCrossing)(
            player, 0, 0, Field<float>(afterCommit + 0xe8), 0.0f)) return;

    // Normally the HUD has shown the new value before this boundary.
    // Let the original call create its own live weapon attachment.
    if (!cue.painted) {
        // A large motion step can cross both boundaries together.
        // Only this case waits for the first valid band pass.
        if (!Gauge::HoldBlade()) return;
        f->next = afterCommit + 0x80;
    }
    sharpening.flashed = true;
    Gauge::FinishCue();
}

enum Edge { Init, Reset, Selection, HudQuantity, Begin, Update, Stock, Consume, After, End,
            BarQuantity, EdgeCount };
Hook hooks[EdgeCount];
}

extern "C" __attribute__((used, noinline))
void Q12WhetstonePolicy(SharedAdapter::ReplayFrame* f, unsigned edge) {
    const u32 player = f->r[4];
    switch (edge) {
        case Init:
            f->r[0] = f->r[7];
            f->next = questInit + 4;
            RememberQuest(f->r[7]);
            break;
        case Reset:
            f->r[2] = 23;
            f->next = questReset + 4;
            if (quest.player == f->r[6]) ForgetQuest();
            if (Gauge::fx.player == f->r[6]) Gauge::CancelCue();
            if (sharpening.actor.player == f->r[6]) {
                Gauge::CancelCue();
                sharpening = {};
            }
            break;
        case Selection:
            f->r[0] = f->r[5];
            f->next = updateSelection + 4;
            RefreshSpare(f->r[5]);
            break;
        case HudQuantity:
            f->r[0] = Field<u16>(f->r[5]);
            f->next = IsDisplayedSpare(f->r[5], f->r[0]) ? 0x00b73c80 : hudQuantity + 4;
            break;
        case BarQuantity: {
            f->lr = barQuantity + 4;
            f->next = nativeInfiniteItem;
            if (f->r[1] != stone) break;
            const auto actor = CurrentActor(f->r[7]);
            if (!actor.player) break;
            // The expanded bar renderer saves its selected slot at native SP+0x24.
            const u32 slot = Field<u32>(reinterpret_cast<u32>(f + 1) + 0x24);
            if (slot >= pouchEnd && slot < emptyHand && IsDisplayedSpare(Slot(actor.body, slot), stone)) {
                f->r[0] = 1;
                f->next = barQuantity + 4;
            }
            break;
        }
        case Begin:
            Field<u8>(f->r[1] + 5) = f->r[7];
            f->next = sharpenBegin + 4;
            BeginSharpening(player);
            break;
        case Update:
            f->r[1] = 0x66;
            f->next = RequestRoll(player) ? exitAction : sharpenUpdate + 4;
            break;
        case Stock:
            f->r[0] = Field<u32>(f->r[5] + 0x29c);
            f->next = stockCommit + 4;
            if (OwnsSharpening(player)) {
                // The accepted final stroke already passed the native veto.
                // Keep the original debit, amount and tier writes exactly once.
                if (sharpening.settled) {
                    f->next = visualEffects;
                } else {
                    sharpening.settled = true;
                    Gauge::ArmCue(player, sharpening.actor.body, sharpening.actor.work, sharpening.item);
                }
            }
            break;
        case Consume:
            f->lr = consumeItem + 4;
            f->next = nativeConsume;
            if (f->r[1] == stone && sharpening.spare && OwnsSharpening(f->r[0])) {
                f->r[0] = 0;
                f->next = consumeItem + 4;
            }
            break;
        case After:
            f->r[2] = 0;
            f->next = afterCommit + 4;
            ObserveFlash(player, f);
            break;
        case End:
            f->next = (f->cpsr & 0x40000000) ? exitAction : endAction;
            if (f->next == endAction && OwnsSharpening(player)) {
                // Never issue a saved blade request from a sheathed pose.
                if (Gauge::fx.weapon.body) Gauge::CancelCue();
                if (Gauge::fx.cue.body) Gauge::FinishCue();
                sharpening = {};
            }
            break;
    }
}

FRAME_REPLAY(Q12QuestInit, 0, Q12WhetstonePolicy)
FRAME_REPLAY(Q12QuestReset, 1, Q12WhetstonePolicy)
FRAME_REPLAY(Q12BarUpdate, 2, Q12WhetstonePolicy)
FRAME_REPLAY(Q12HudInfinity, 3, Q12WhetstonePolicy)
FRAME_REPLAY(Q12SharpenBegin, 4, Q12WhetstonePolicy)
FRAME_REPLAY(Q12RollInput, 5, Q12WhetstonePolicy)
FRAME_REPLAY(Q12StockCommit, 6, Q12WhetstonePolicy)
FRAME_REPLAY(Q12Consume, 7, Q12WhetstonePolicy)
FRAME_REPLAY(Q12AfterCommit, 8, Q12WhetstonePolicy)
FRAME_REPLAY(Q12MotionEnd, 9, Q12WhetstonePolicy)
FRAME_REPLAY(Q12BarInfinity, 10, Q12WhetstonePolicy)

namespace {
const struct HookSite { u32 site, word; void (*callback)(); } sites[] = {
    {questInit, 0xe1a00007, Q12QuestInit}, {questReset, 0xe3a02017, Q12QuestReset},
    {updateSelection, 0xe1a00005, Q12BarUpdate}, {hudQuantity, 0xe1d500b0, Q12HudInfinity},
    {sharpenBegin, 0xe5c17005, Q12SharpenBegin}, {sharpenUpdate, 0xe3a01066, Q12RollInput},
    {stockCommit, 0xe595029c, Q12StockCommit}, {consumeItem, 0xeb00544a, Q12Consume},
    {afterCommit, 0xe3a02000, Q12AfterCommit}, {motionEnd, 0x0affff63, Q12MotionEnd},
    {barQuantity, 0xebe958ba, Q12BarInfinity},
};
static_assert(sizeof(sites) / sizeof(sites[0]) == EdgeCount, "Replay coverage");

bool Attach(Edge edge) {
    const auto& site = sites[edge];
    return SharedAdapter::AttachReplay(hooks[edge], site.site, site.word,
                                       reinterpret_cast<u32>(site.callback));
}

bool AttachSpare() {
    return Attach(Init) && Attach(Reset) && Attach(Selection) && Attach(HudQuantity) && Attach(BarQuantity) &&
           Attach(Begin) && Attach(Consume);
}

bool AttachRoll() {
    return SharedAdapter::NativeWord(nativeStickHeading, nativeStickHeadingWord) &&
           Attach(Begin) && Attach(Reset) && Attach(Stock) && Attach(After) && Attach(End) && Attach(Update);
}

void ToggleWhetstone(MenuEntry* entry) {
    const bool enabled = !whetstoneEnabled.load(std::memory_order_acquire);
    if (enabled && !(AttachFullSharpness() && AttachSpare())) {
        entry->Name() = "Full sharpness + quest whetstone [refused]";
        return;
    }
    whetstoneEnabled.store(enabled, std::memory_order_release);
    entry->Name() = enabled ? "Full sharpness + quest whetstone [ON]" : "Full sharpness + quest whetstone [OFF]";
    FeatureSettings::Changed(entry, enabled);
}

void ToggleRoll(MenuEntry* entry) {
    const bool enabled = !rollEnabled.load(std::memory_order_acquire);
    if (enabled && !AttachRoll()) {
        entry->Name() = "Roll to cancel sharpening [refused]";
        return;
    }
    rollEnabled.store(enabled, std::memory_order_release);
    entry->Name() = enabled ? "Roll to cancel sharpening [ON]" : "Roll to cancel sharpening [OFF]";
    FeatureSettings::Changed(entry, enabled);
}
}

// Reuse the Q12 dispatchers, including when both Q12 options started off.
// Check the native predicate, literal load, branch and effect submission
// before requesting any optional observer. Never gate other menu entries.
bool AttachSharpenCue() {
    return SharedAdapter::NativeWord(visualEffects, 0xeef00a48) &&
           SharedAdapter::NativeWord(afterCommit + 4, 0xed9f0a37) &&
           SharedAdapter::NativeWord(afterCommit + 0x10, 0xebfec84d) &&
           SharedAdapter::NativeWord(flashCrossing, 0xe1a03002) &&
           SharedAdapter::NativeWord(afterCommit + 0x1c, 0x0a000017) &&
           SharedAdapter::NativeWord(afterCommit + 0x8, 0xe1a01002) &&
           SharedAdapter::NativeWord(afterCommit + 0xc, 0xe1a00004) &&
           SharedAdapter::NativeWord(afterCommit + 0x14, 0xe3500000) &&
           SharedAdapter::NativeWord(afterCommit + 0x18, 0xe320f000) &&
           SharedAdapter::NativeWord(afterCommit + 0x20, 0xe1a0000d) &&
           SharedAdapter::NativeWord(afterCommit + 0x24, 0xeb02c77e) &&
           SharedAdapter::NativeWord(afterCommit + 0x28, 0xe3a01033) &&
           SharedAdapter::NativeWord(afterCommit + 0x2c, 0xe3a00008) &&
           SharedAdapter::NativeWord(afterCommit + 0x30, 0xe1cd10b8) &&
           SharedAdapter::NativeWord(afterCommit + 0x34, 0xe1cd70b6) &&
           SharedAdapter::NativeWord(afterCommit + 0x38, 0xe58d0060) &&
           SharedAdapter::NativeWord(afterCommit + 0x3c, 0xe58d405c) &&
           SharedAdapter::NativeWord(afterCommit + 0x40, 0xe5cd6058) &&
           SharedAdapter::NativeWord(afterCommit + 0x44, 0xe5940e30) &&
           SharedAdapter::NativeWord(afterCommit + 0x48, 0xe59f109c) &&
           SharedAdapter::NativeWord(afterCommit + 0x4c, 0xe5d00031) &&
           SharedAdapter::NativeWord(afterCommit + 0x50, 0xe0810200) &&
           SharedAdapter::NativeWord(afterCommit + 0x54, 0xe5901000) &&
           SharedAdapter::NativeWord(afterCommit + 0x58, 0xe58d1028) &&
           SharedAdapter::NativeWord(afterCommit + 0x5c, 0xe5901004) &&
           SharedAdapter::NativeWord(afterCommit + 0x60, 0xe58d102c) &&
           SharedAdapter::NativeWord(afterCommit + 0x64, 0xe5900008) &&
           SharedAdapter::NativeWord(afterCommit + 0x68, 0xe1a0100d) &&
           SharedAdapter::NativeWord(afterCommit + 0x6c, 0xe58d0030) &&
           SharedAdapter::NativeWord(afterCommit + 0x70, 0xe59f0078) &&
           SharedAdapter::NativeWord(afterCommit + 0x74, 0xed8d8a0d) &&
           SharedAdapter::NativeWord(afterCommit + 0x78, 0xe5900000) &&
           SharedAdapter::NativeWord(afterCommit + 0x7c, 0xeb02b5bb) &&
           SharedAdapter::NativeWord(afterCommit + 0x80, 0xe1a00004) &&
           SharedAdapter::NativeWord(afterCommit + 0xc0, 0x00000000) &&
           SharedAdapter::NativeWord(afterCommit + 0xec, 0x010992d8) &&
           SharedAdapter::NativeWord(afterCommit + 0xf0, 0x01037c24) &&
           SharedAdapter::NativeWord(Gauge::packetCtor, 0xed9f0a2c) &&
           SharedAdapter::NativeWord(Gauge::submitPacket, 0xe92d41f0) &&
           Attach(Begin) && Attach(Reset) && Attach(Stock) && Attach(After) && Attach(End);
}

void Append(MenuFolder& menu, bool native) {
    auto* whetstone = new MenuEntry("Full sharpness + quest whetstone [OFF]", nullptr, ToggleWhetstone,
        "One use restores full sharpness. Adds an unlimited quest whetstone when the pouch has no normal whetstones.");
    auto* roll = new MenuEntry("Roll to cancel sharpening [OFF]", nullptr, ToggleRoll,
        "Press B to roll in the Circle Pad direction during sharpening. Finish sharpening to recover sharpness.");
    // Capture the native quest-bar epoch even when the player starts with the switch off.
    if (native) Attach(Init);
    FeatureSettings::Track(FeatureSettings::Id::Whetstone, whetstone, native);
    FeatureSettings::Track(FeatureSettings::Id::SharpeningRoll, roll, native);
    menu.Append(whetstone);
    menu.Append(roll);
}

}  // namespace Q12
}  // namespace QoL
