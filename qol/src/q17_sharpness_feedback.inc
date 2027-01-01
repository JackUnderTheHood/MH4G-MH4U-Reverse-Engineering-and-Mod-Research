// Included inside SharpnessHud after the original layout and clearance helpers.
#include "q17_feedback_keys.inc"

namespace Feedback {
constexpr u32 notice = 0x00af439c;
constexpr u32 sites[] = {0x00b5410c, 0x00b54148, 0x00b54170};
constexpr u32 words[] = {0xebfe80a2, 0xebfe8093, 0xeafe8089};
Hook noticeHooks[3];
std::atomic<u32> readyState{0}, readyLayout{0}, pending{0};

enum Event : unsigned { Idle, Down, Up, Full };
enum Layer : unsigned { Outline, Refill, Circle, Star, Layers };
// Only the game-thread action and HUD callbacks touch this session. The
// toggle publishes availability through enabled and readyState as before.
bool cueAvailable = false;
struct SharpenCue {
    u32 body, item;
    int before;
    bool painted, writing, committed;
};
struct BladeFlash { u32 body, manager, offset[3]; };
enum Phase : unsigned { NoPair, PaintBands, PairReady };
struct Session {
    SharpenCue cue;
    BladeFlash weapon;
    Phase stage;
    int polishTarget;
    u32 layout, root, player, state, row;
    Pane layer[Layers];
    int amount, cap, prior;
    unsigned tier, lost;
    float time;
    Event event;
} fx{};

void Reset() {
    if (!fx.layout) return;
    readyState.store(0, std::memory_order_release);
    pending.store(0, std::memory_order_release);
    if (SameLayout(fx.layout, fx.root, bladeSlot)) {
        for (unsigned i = 0; i < Layers; ++i)
            if (Current(fx.layer[i], feedbackKeys[i])) Show(fx.layout, fx.layer[i], false);
    }
    fx = {};
}

// Restrict the replacement to the three callers inside the sharpness updater.
// Two are BL instructions. The maximum notice is a tail B with the caller's LR.
extern "C" __attribute__((used, noinline))
void Q17NoticePolicy(ReplayFrame* frame, unsigned index) {
    if (index < 2) frame->lr = sites[index] + 4;
    frame->next = notice;
    if (!enabled.load(std::memory_order_acquire) || frame->r[1] != 1 ||
        frame->r[2] != 0x27 + index || frame->r[3] != 0) return;
    const u32 player = frame->r[0], state = readyState.load(std::memory_order_acquire);
    if (!state || !Object(player) || player != Field(battleHud) || player != Field(0x0106c3f4) ||
        Field(player + 0xa29c) != state) return;
    const auto layout = Group(bladeSlot);
    if (layout != readyLayout.load(std::memory_order_acquire) || !VisibleGroup(layout)) return;
    // A single recovery can report both a tier gain and the cap before the next HUD tick.
    pending.store(index + 1, std::memory_order_release);
    frame->next = frame->lr;
}

FRAME_REPLAY(Q17DownReplay, 0, Q17NoticePolicy)
FRAME_REPLAY(Q17UpReplay, 1, Q17NoticePolicy)
FRAME_REPLAY(Q17FullReplay, 2, Q17NoticePolicy)

bool Attach() {
    const u32 replay[] = {reinterpret_cast<u32>(&Q17DownReplay), reinterpret_cast<u32>(&Q17UpReplay),
                          reinterpret_cast<u32>(&Q17FullReplay)};
    if (!SharedAdapter::NativeWord(notice, 0xe92d41f0)) return false;
    for (unsigned i = 0; i < 3; ++i)
        if (!noticeHooks[i].IsEnabled() && !SharedAdapter::NativeWord(sites[i], words[i])) return false;
    for (unsigned i = 0; i < 3; ++i)
        if (!noticeHooks[i].IsEnabled() &&
            !SharedAdapter::AttachReplay(noticeHooks[i], sites[i], words[i], replay[i])) return false;
    // Optional. A foreign sharpening patch leaves the regular Q17 events intact.
    cueAvailable = QoL::Q12::AttachSharpenCue();
    return true;
}

// Everything here runs on the existing action / HUD game thread. A blade
// packet is scoped to one local attempt. Never retain the native stack.
constexpr u32 packetCtor = 0x00bf2ed4, submitPacket = 0x00bee820;
constexpr u32 locations = 0x010992d8, managerSlot = 0x01037c24;

void CancelCue() {
    if (fx.stage != NoPair) {
        fx.stage = NoPair;
        fx.time = 46.0f;
    }
    fx.cue = {};
    fx.weapon = {};
}

void ArmCue(u32 player, u32 body, u32 state, u32 item) {
    if (!cueAvailable || !enabled.load(std::memory_order_acquire) ||
        !state || readyState.load(std::memory_order_acquire) != state ||
        fx.player != player || fx.state != state || fx.cue.body || fx.stage != NoPair ||
        Field<s16>(state + 0x296) != fx.cap || Field(player + 0x11a8) != 0x005a0000) return;
    const int before = Field<s16>(state + 0x294);
    if (before < 0 || before > fx.cap || before != fx.amount || Field<u8>(state + 0x293) != fx.tier ||
        pending.load(std::memory_order_acquire)) return;
    fx.cue = {body, item, before, false, true, false};
    fx.weapon = {};
    if (fx.event != Idle) fx.time = 46.0f;
}

// The native 0x33 block uses three position words indexed by body+0x31.
// Save only these values and identity keys. A second crossing is idempotent.
bool HoldBlade() {
    const auto body = fx.cue.body;
    if (!body) return false;
    if (fx.weapon.body) return true;
    const auto manager = Field(managerSlot);
    if (!Object(manager)) { CancelCue(); return false; }
    const auto offset = locations + 16u * Field<u8>(body + 0x31);
    fx.weapon = {body, manager, {Field(offset), Field(offset + 4), Field(offset + 8)}};
    return true;
}

// Keep the native packet constructor, local attachment, position, group and
// effect ID. The return value is unused at the original BL. Consume once.
void SendBlade() {
    if (!fx.weapon.body) return;
    const BladeFlash saved = fx.weapon;
    fx.weapon = {};
    if (Field(managerSlot) != saved.manager || Field(fx.player + 0xe30) != saved.body ||
        Field(fx.player + 0xa29c) != fx.state) return;
    alignas(8) u8 buffer[0x68]{};
    const u32 request = reinterpret_cast<u32>(buffer);
    Native<packetCtor>(request);
    Field<u16>(request + 6) = 1;
    Field<u16>(request + 8) = 0x33;
    Field(request + 0x60) = 8;
    Field(request + 0x5c) = fx.player;
    Field<u8>(request + 0x58) = 0;
    for (unsigned i = 0; i < 3; ++i) Field(request + 0x28 + 4*i) = saved.offset[i];
    Field(request + 0x34) = 0;
    Native<submitPacket, u32>(saved.manager, request);
}

// Both conditions are required, even with rolling disabled. A missing
// native crossing permits normal gauge feedback but cannot invent blade FX.
void FinishCue() {
    const auto cue = fx.cue;
    if (!cue.body || !cue.committed || !enabled.load(std::memory_order_acquire) ||
        readyState.load(std::memory_order_acquire) != fx.state ||
        Field<s16>(fx.state + 0x294) != fx.amount || Field<s16>(fx.state + 0x296) != fx.cap ||
        Field<u8>(fx.state + 0x293) != fx.tier) { CancelCue(); return; }
    fx.prior = cue.before;
    fx.polishTarget = fx.amount;
    fx.time = 0;
    fx.event = Up;
    fx.stage = cue.painted ? NoPair : PaintBands;
    fx.cue = {};
}

void CommitCue() {
    auto& cue = fx.cue;
    const int current = Field<s16>(fx.state + 0x294);
    const auto tier = Field<u8>(fx.state + 0x293);
    const auto message = pending.load(std::memory_order_acquire);
    if (!cue.writing || tier > 6 || current < cue.before || current > fx.cap ||
        (current == cue.before && message != Full) || message == Down ||
        Field<s16>(fx.state + 0x296) != fx.cap) { CancelCue(); return; }
    if (message == Up || message == Full) pending.store(0, std::memory_order_release);
    cue.writing = false;
    cue.committed = true;
    fx.amount = current;
    fx.tier = tier;
}

// Always present the actual post-stroke amount, even during the recovery pose.
void BandSample(u32 player, u32 body, u32 state, u32 row, int cap, int amount, unsigned tier) {
    if (!fx.cue.body && fx.stage == NoPair) return;
    if (fx.player != player || fx.state != state || fx.row != row || fx.cap != cap ||
        fx.amount != amount || fx.tier != tier || fx.layout != blade.layout || fx.root != blade.root ||
        readyState.load(std::memory_order_acquire) != state || pending.load(std::memory_order_acquire) ||
        (fx.weapon.body && (body != fx.weapon.body || Field(managerSlot) != fx.weapon.manager ||
         Field(player + 0x11a8) != 0x005a0000 || Field<u8>(body + 0x371) != 0 ||
         Field<u16>(body + 0x372) != 0x5a))) {
        CancelCue();
        return;
    }
    const auto& cue = fx.cue;
    if (!cue.body) return;
    if (body != cue.body || Field(player + 0x11a8) != 0x005a0000 ||
        Field<u8>(body + 0x371) != 0 || Field<u16>(body + 0x372) != 0x5a ||
        Field<u16>(state + 0x586) != cue.item) { CancelCue(); return; }

}


struct Key { float frame, value; };
template<unsigned N> float Sample(const Key (&track)[N]) {
    for (unsigned i = 1; i < N; ++i) {
        if (fx.time > track[i].frame) continue;
        const auto a = track[i - 1], b = track[i];
        if (a.value == b.value) return a.value;
        return a.value + (b.value - a.value) * ((fx.time - a.frame) / (b.frame - a.frame));
    }
    return track[N - 1].value;
}

u32 Blend(u32 a, u32 b, unsigned amount) {
    if (!amount) return a;
    if (amount == 255) return b;
    u32 value = 0;
    for (unsigned shift = 0; shift < 24; shift += 8)
        value |= ((((a >> shift) & 255) * (255 - amount) + ((b >> shift) & 255) * amount) / 255) << shift;
    return value;
}

template<class T> inline void SetField(u32 address, T value, bool& changed) {
    auto& dst = Field<T>(address);
    if (dst == value) return;
    dst = value;
    changed = true;
}

void Draw(unsigned i, float x, float y, float w, float h, u32 color, float alpha, float angle = 0) {
    const auto pane = fx.layer[i];
    if (alpha < 1 || w <= 0 || h <= 0) { Show(fx.layout, pane, false); return; }
    // Publish one complete sprite, even when position, tint and turn all change.
    // Feedback cells have authored height one. Leave unrelated flag bits intact.
    const u32 data = pane.data;
    bool changed = false;
    SetField(data + 0x10, x, changed);
    SetField(data + 0x14, y, changed);
    SetField(data + 0x20, w, changed);
    SetField(data + 0x28, 1.0f, changed);
    SetField(data + 0x2c, h, changed);
    const u32 tint = (color & 0xffffff) | (static_cast<u32>(Min(alpha, 255.0f)) << 24);
    for (unsigned offset = 0x40; offset < 0x50; offset += 4)
        SetField(data + offset, tint, changed);
    SetField(data + 0x50, angle, changed);
    auto& flags = Field(data + 0x58);
    if (!(flags & shown)) { flags = flags | shown; changed = true; }
    if (changed) Refresh(fx.layout, pane);
}

void Render(float x, float y, float start, float edge, float center, float scale) {
    // Keys measured in the local Rise GUI at 60 Hz. Keep all light inside
    // the existing sword instead of enlarging the weapon's collision box.
    static constexpr Key loss[] = {{0,0},{3,0},{5,255},{15,255},{16,70},{17,190},{18,60},{19,180},{38,20},{46,0}};
    static constexpr Key flash[] = {{0,0},{1,0},{2,255},{7,255},{12,0}};
    // The glow track at 6/9/11/16 never exceeds the restore envelope.
    static constexpr Key restore[] = {{0,0},{3,0},{7,255},{12,255},{19,0}};
    static constexpr Key fill[] = {{0,0},{3,255},{11,255},{23,0}};
    static constexpr Key pulse[] = {{0,0},{1,0},{8,255},{15,0},{21,0},{24,255},{46,0}};
    static constexpr Key diameter[] = {{0,100},{1,100},{8,30},{15,10},{21,50},{24,70},{46,90}};
    static constexpr Key cross[] = {{0,0},{11,0},{20,255},{41,0}};
    static constexpr Key span[] = {{0,48},{11,20},{20,48},{41,76}};
    static constexpr Key rotation[] = {{0,0},{11,-90},{20,0},{41,90}};
    constexpr u32 white = 0xffffff;
    static constexpr u32 colors[] = {0x0013e4,0x147dff,0x00d7e6,0x64be1e,0xff8719,0xffffff,0xc900e4};
    if (fx.event == Down) {
        static constexpr Key tint[] = {{0,0},{5,0},{8,255}};
        static constexpr Key dark[] = {{0,0},{3,0},{5,255}};
        const auto outline = fx.time >= 8 ? colors[fx.lost] :
            Blend(white, colors[fx.lost], static_cast<unsigned>(Sample(tint)));
        Draw(Outline, x, y, frameWidth, bladeHeight, outline, Sample(loss));
        if (fx.time < 12)
            Draw(Refill, x - fillInset, center, fillWidth, fillHeight,
                 Blend(0, white, static_cast<unsigned>(Sample(dark))), Sample(flash) * 0.52f);
        else Show(fx.layout, fx.layer[Refill], false);
        Show(fx.layout, fx.layer[Circle], false);
        Show(fx.layout, fx.layer[Star], false);
        return;
    }
    if (fx.time < 19) Draw(Outline, x, y, frameWidth, bladeHeight, white, Sample(restore));
    else Show(fx.layout, fx.layer[Outline], false);
    if (fx.time < 23) {
        const float from = Min(start, Max(edge + 1.5f, start - fx.prior * scale));
        Draw(Refill, from, center, Max(0.0f, from - edge), fillHeight, white, Sample(fill) * 0.80f);
    } else Show(fx.layout, fx.layer[Refill], false);
    const float tip = Max(start - fillWidth + 2.0f, Min(start - 6.0f, edge));
    if (fx.time < 15 || fx.time > 21) {
        const float ring = Sample(diameter) * 0.16f;
        // Give the existing ring a visible leading edge, even for a one-unit
        // refill or an already full blade. Keep the peak at 8 and end at 46.
        const float alpha = fx.polishTarget && fx.time < 8
            ? 85.0f + 170.0f * (fx.time / 8.0f) : Sample(pulse);
        Draw(Circle, tip, y, ring, ring, white, alpha);
    } else Show(fx.layout, fx.layer[Circle], false);
    if (fx.time > 11 && fx.time < 41) {
        const float star = Sample(span) * 0.16f;
        // The sprite writer uses 65536 units per turn.
        Draw(Star, tip, y, star, star, white, Sample(cross), Sample(rotation) * (65536.0f / 360.0f));
    } else Show(fx.layout, fx.layer[Star], false);
}

void UpdateFeedback(u32 player, u32 state, u32 row, int current, int cap, unsigned tier,
                    float x, float y, float start, float edge, float center, float scale) {
    const auto layout = blade.layout;
    const bool bind = fx.state != state || fx.player != player || fx.row != row || fx.cap != cap ||
        fx.layout != layout || fx.root != blade.root || !readyState.load(std::memory_order_acquire);
    if (bind) {
        Reset();
        // Older quest archives have only the 12 original Q17 sprites.
        if (!Field(blade.custom[11].node + 0x14)) return;
        fx.layout = layout; fx.root = blade.root; fx.player = player; fx.state = state; fx.row = row;
        fx.cap = cap; fx.amount = current; fx.tier = tier;
        for (unsigned i = 0; i < Layers; ++i) fx.layer[i] = Lookup(layout, feedbackKeys[i]);
    }
    unsigned missing = 0;
    for (unsigned i = 0; i < Layers; ++i) {
        const Pane pane = fx.layer[i];
        if (!Current(pane, feedbackKeys[i]) || Field<float>(pane.data + 0x24) != 1.0f ||
            (Field(pane.data + 0x58) & 15) != (i < Circle ? 1u : 4u)) { Reset(); return; }
        missing += !Field(pane.node + 0xc);
    }
    if (!Reserve(layout, missing)) { Reset(); return; }
    if (bind) {
        readyLayout.store(layout, std::memory_order_release);
        readyState.store(state, std::memory_order_release);
    }
    // A notice arriving after an empty read stays queued for the next HUD update.
    const unsigned message = pending.load(std::memory_order_relaxed)
        ? pending.exchange(0, std::memory_order_acq_rel) : 0;
    // Mark only a validated, advancing HUD pass after the real write.
    if (fx.cue.committed && !message) {
        const float dt = Field<float>(player + 0x14);
        if (dt > 0 && dt <= 8) fx.cue.painted = true;
    }
    if (!message && fx.event == Idle && current == fx.amount && tier == fx.tier) return;
    Event event = Idle;
    if (tier < fx.tier || message == Down) event = Down;
    else if ((current == cap && fx.amount < cap) || message == Full) event = Full;
    else if (tier > fx.tier || message == Up) event = Up;
    if (event != Idle) {
        CancelCue();
        fx.polishTarget = 0;
        fx.event = event;
        fx.lost = fx.tier;
        fx.prior = fx.amount;
        fx.time = 0;
    }
    fx.amount = current; fx.tier = tier;
    if (fx.event == Idle) return;
    if (fx.time >= 46.0f) {
        for (auto pane : fx.layer) Show(layout, pane, false);
        fx.polishTarget = 0;
        fx.event = Idle;
        return;
    }
    const float dt = Field<float>(player + 0x14);
    if (fx.stage != NoPair) {
        // The previous valid HUD pass must have published the recovered
        // bands without any white overlay. Pause never consumes either edge.
        if (fx.stage == PaintBands || !(dt > 0 && dt <= 8)) {
            for (auto pane : fx.layer) Show(layout, pane, false);
            if (dt > 0 && dt <= 8) fx.stage = PairReady;
            return;
        }
        fx.stage = NoPair;
        SendBlade();
    }
    Render(x, y, start, edge, center, scale);
    if (dt > 0 && dt <= 8) fx.time += dt;
}
} // namespace Feedback
