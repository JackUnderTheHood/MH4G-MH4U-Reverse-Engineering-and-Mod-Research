// MHXX W14 +2B14 repeats a material request after the +2F34:40 latch.
// MH4G keeps the override on each part. Reapply only after a native rebuild.
constexpr char blueMrl[] = "weapon\\common\\gaxe_sld_power_up_blue";

u32 BlueSurface(u32 model, bool readOnly = false) {
    if (Field(model) != weaponModelVtable || !Heap(Field(model + 0xf0))) return 0;
    const u32 entries = Field(model + 0xf4);
    if (!Heap(entries)) return 0;
    const auto count = Field(model + 0xf8);
    if (!count || count > 128) return 0;
    u32 surface = 0;
    for (u32 i = 0; i < count; ++i) {
        // JPN 1A3838 is only two loads and BX LR. Read the current table
        // once per part, never cache its pointers across model rebuilds.
        const auto item = Field(entries + 4*i);
        if (!Heap(item)) return 0;
        if (surface) continue; // Still validate every pointer before AF0174.
        const auto type = (Field(item + 0x18) >> 22) & 0xff;
        if (type == 0 || type == 3) {
            if (readOnly) return item;
            surface = item;
        }
    }
    return surface;
}

__attribute__((noinline)) void WriteBluePart(const Actor& actor, unsigned part, bool wanted,
                                            u32& applied, u32 restoreSlot) {
    const auto model = actor.body + (part ? shieldModel : swordModel);
    const auto surface = BlueSurface(model);
    if (!surface) {
        applied = 0;
        return;
    }
    const auto current = Field(surface + 0x6c);
    if (applied && applied != current) applied = 0;
    if (!wanted) {
        if (!applied) return;
        // Match CA7950 / CA9068 including the current equipment's honing material.
        applied = 0;
        // CA7950 picks MRL 1/2 for native tier 3/4. Red is a running
        // material, so return it to the same surfaces without resetting
        // the charge timer or replaying the shield activation sound.
        if (part && restoreSlot && Heap(Field(model + 0xd80 + 4 * restoreSlot))) {
            Native<0x00af0174>(model, restoreSlot, 9u);
            return;
        }
        Native<0x001a5418>(model);
        Native<0x002d1f28>(model, 0x1eu);
        const auto equipment = actor.body + 0x1c0;
        if (unsigned(Field<u8>(equipment)) - 7u < 14u && (Field<u16>(equipment + 0x12) >> 14))
            Native<0x00af0174>(model, 0u, 9u);
        if (!part) Native<0x00b3131c>(actor.player);
        return;
    }
    if (applied || Field(model + 0xd8c)) return;
    const auto manager = Field(0x01037c58);
    if (!Heap(manager)) return;
    const auto table = Field(manager);
    if (table < 0x00100000 || table > 0x010ffffc - 0x38 || Field(table + 0x38) != 0x00bfb74c) return;
    const auto asset = Native<0x00bfb74c, u32>(manager, 0x010c6540u, blueMrl, 1u);
    if (!Heap(asset)) return;
    if (Field(asset) == 0x00e4c3b4 && Heap(Field(asset + 0x64)) && Heap(Field(asset + 0x68)) &&
        Native<0x00bcd068, u32>(asset) == 1) {
        const auto material = Native<0x00bcd05c, u32>(asset, 0u);
        const auto ref = Heap(material) ? Field(material + 0x6c) : 0u;
        if (ref && !Field(model + 0xd8c)) {
            // Slot 3 is vacant on W14. AF0174 takes its own reference on matched surfaces.
            Field(model + 0xd8c) = asset;
            Native<0x00af0174>(model, 3u, 9u);
            Field(model + 0xd8c) = 0;
            if (Field(surface + 0x6c) == ref) applied = ref;
        }
    }
    Native<0x00bc8848>(asset);
}

inline __attribute__((always_inline)) void SyncBluePart(const Actor& actor, unsigned part, bool wanted, u32& applied, u32 restoreSlot = 0) {
    if (!wanted && !applied) return;
    const auto model = actor.body + (part ? shieldModel : swordModel);
    // A stable reference or a busy slot requires a read only. Before
    // calling a native material writer always revalidate the full table.
    if (wanted) {
        if (!applied && Field(model + 0xd8c)) return;
        if (applied) {
            const auto first = BlueSurface(model,true);
            if (first && Field(first + 0x6c) == applied) return;
        }
    }
    WriteBluePart(actor, part, wanted, applied, restoreSlot);
}

void SyncBlueShield(const Actor& actor, bool blue) {
    const auto form = Field<u8>(actor.weapon);
    SyncBluePart(actor, 0, blue && form == axeForm, valorGauge.blueParts[0]);
    SyncBluePart(actor, 1, blue && form <= 1, valorGauge.blueParts[1]);
}

void ResetBlueShield() {
    if (!valorGauge.blueParts[0] && !valorGauge.blueParts[1]) return;
    const auto actor = Blade(valorGauge.actor.player);
    if (Same(actor, valorGauge.actor)) SyncBlueShield(actor, false);
}
