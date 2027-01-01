// Only the three W14 charge calls to shell 2D are conditional. Other shells keep their original dispatch.
constexpr u32 nativeChargeSites[] = {0x00caaaf8, 0x00caab7c, 0x00caaca4};
constexpr u32 nativeChargeWords[] = {0xebfd0bed, 0xebfd0bcc, 0xebfd0b82};
Hook nativeChargeHooks[3];
constexpr char chargeLoopEffect[] = "effect\\efl\\wp\\gaxe\\valor_charge_loop";
constexpr char chargePreEffect[] = "effect\\efl\\wp\\gaxe\\valor_charge_pre";

// Bit zero is the session switch. Changing it invalidates an in-flight stock
// owner without resetting the Valor gauge, GP state, bindings or saved bits.
std::atomic<u32> stockLightGeneration{1};
bool StockLightActive() {
    return installed.load(std::memory_order_acquire) &&
           !enabled.load(std::memory_order_acquire) &&
           (stockLightGeneration.load(std::memory_order_acquire) & 1u);
}

struct ChargeLight {
    Actor actor;
    SheatheCueOwner cue, confirm;
    u32 tag, epoch, stockGeneration;
    bool pre, sounding;
};
ChargeLight regularCharge{};

bool LightStillEnabled() {
    const auto stock = regularCharge.stockGeneration;
    const bool full = enabled.load(std::memory_order_acquire);
    // The generation is captured on entry. Compare the toggle and its
    // revision together so OFF -> ON cannot adopt the previous charge.
    if (!stock) return full;
    return !full && (stock & 1u) && installed.load(std::memory_order_acquire) &&
           stock == stockLightGeneration.load(std::memory_order_acquire);
}

void CloseChargeLight(bool weak = false) {
    const auto& charge = regularCharge;
    if (!charge.actor.player) return;
    const bool same = Same(charge.actor, Blade(charge.actor.player));
    if (charge.sounding && same) PlayValorEvent(charge.actor, chargeStopSound);
    // XX 5AFDF4 and 5AFE24. Slot 2 ends on either release. Only the weak
    // slash drops slot 1 through the generator stop and keeps its existing tail.
    StopSheatheCue(regularCharge.confirm);
    if (weak && same && LightStillEnabled() &&
        charge.epoch == valorEpoch.load(std::memory_order_acquire) && OwnsSheatheCue(charge.cue) &&
        Field(charge.cue.effect + 0x30) == charge.actor.player)
        Native<0x00ae8f30>(charge.cue.effect);
    else
        StopSheatheCue(regularCharge.cue);
    regularCharge = {};
}

bool ActiveChargeLight(u32 player) {
    if (!player || player != regularCharge.actor.player) return false;
    const auto& actor = regularCharge.actor;
    if (LightStillEnabled() && regularCharge.epoch == valorEpoch.load(std::memory_order_acquire) &&
        Same(actor, Blade(player)) && Field<u8>(actor.weapon) == 1 &&
        (Field(actor.body + 0x370) & 0xffffff00u) == regularCharge.tag && OwnsSheatheCue(regularCharge.cue))
        return true;
    CloseChargeLight();
    return false;
}

// W14 10:22 ends its entry at 015AD454 with common shell 6. The two
// forced releases have their own call at 015AF0AC and never start a
// regularCharge. Only the outgoing native charge can own this flash.
void FinishOrdinaryCharge(u32 player, u32 group, u32 move) {
    if (!player || player != regularCharge.actor.player) return;
    const bool strike = group == 4 && move == 0x22 && ActiveChargeLight(player) &&
        Field(regularCharge.cue.effect + 0x30) == player &&
        Field<u16>(player + 0x244) == 0x056a;
    CloseChargeLight(group == 4 && move == 0x33);
    if (strike) {
        // Reuse the finite red list alone. The body light, attack, voice
        // and native charge sound sequence are independent of this event.
        SubmitSheatheCue(player, valorSheatheChargeCue, 1, 0.0f, 0.8f);
    }
}

void BeginChargeLight(const Actor& actor) {
    const auto tag = Field(actor.body + 0x370) & 0xffffff00u;
    if (tag != 0x000a0400 && tag != 0x00340400 && tag != 0x00350400 && tag != 0x00380400) return;
    CloseChargeLight();
    const auto effect = SubmitSheatheCue(actor.player, chargeLoopEffect, 1, 0.0f, 0.7f);
    auto owner = TrackValorStateCue(effect, actor.player);
    if (!owner.effect) return;
    if (!OwnsSheatheCue(owner) || !(Field(effect + 0x118) & 0x01000000) || !Field(effect + 0x1f0)) {
        RetireSheatheCue(effect);
        return;
    }
    const u32 stock = enabled.load(std::memory_order_acquire) ? 0u : stockLightGeneration.load(std::memory_order_acquire);
    regularCharge = {actor, owner, {}, tag, valorEpoch.load(std::memory_order_acquire), stock, false,
                     !stock && PlayValorEvent(actor, chargeStartSound)};
}

extern "C" __attribute__((used, noinline))
void ValorChargeShellPolicy(SharedAdapter::ReplayFrame* frame, unsigned which) {
    frame->lr = nativeChargeSites[which] + 4;
    frame->next = 0x00bedab4;
    if (frame->r[1] == 0x2d && ActiveChargeLight(frame->r[3])) {
        frame->r[0] = 0;
        frame->next = frame->lr;
    }
}
FRAME_REPLAY(ValorChargeShell0Replay, 0, ValorChargeShellPolicy)
FRAME_REPLAY(ValorChargeShell1Replay, 1, ValorChargeShellPolicy)
FRAME_REPLAY(ValorChargeShell2Replay, 2, ValorChargeShellPolicy)

bool ChargeSitesReady() {
    for (unsigned i = 0; i < 3; ++i)
        if (!SharedAdapter::NativeWord(nativeChargeSites[i], nativeChargeWords[i])) return false;
    return true;
}
bool AttachChargeSites() {
    const u32 replay[] = {u32(&ValorChargeShell0Replay), u32(&ValorChargeShell1Replay), u32(&ValorChargeShell2Replay)};
    for (unsigned i = 0; i < 3; ++i)
        if (!SharedAdapter::AttachReplay(nativeChargeHooks[i], nativeChargeSites[i], nativeChargeWords[i], replay[i]))
            return false;
    return true;
}
