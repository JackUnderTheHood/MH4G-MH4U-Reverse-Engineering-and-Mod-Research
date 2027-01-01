// Caller holds ownerBusy and has validated the current player, state and body.
void RestoreGreenSlots() {
    for (unsigned i = 0; i < slotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(glow.boundSlots & bit))
            continue;
        const u32 address = glow.player + offsets[i];
        u32 current = 0;
        if (!Process::Read32(address, current))
            continue;
        if (current == glow.handle) {
            if (current != glow.previous[i] && !Process::Write32(address, glow.previous[i]))
                continue;
            glow.needsRebuild = glow.shown;
        }
        // A native replacement owns its slot. Leave that value in place.
        glow.boundSlots &= ~bit;
    }
    if (glow.boundSlots)
        return;
    const u32 player = glow.player;
    const bool rebuild = glow.needsRebuild;
    glow = {};
    if (rebuild)
        Appearance(player, 1);
}

bool BindGreenSlots(u32 player, u32 state, u32 body, u32 handle) {
    glow = {};
    glow.player = player;
    glow.state = state;
    glow.body = body;
    glow.handle = handle;
    for (unsigned i = 0; i < slotCount; ++i) {
        const u32 address = player + offsets[i];
        if (!Process::Read32(address, glow.previous[i]) ||
            (glow.previous[i] != handle && !Process::Write32(address, handle))) {
            RestoreGreenSlots();
            return false;
        }
        glow.boundSlots |= 1u << i;
    }
    glow.durationBits = 0x42f00000;
    glow.shown = true;
    Appearance(player, 0);
    return true;
}
