constexpr unsigned fieldArmorCalls[] = {0xaf97b4,0xaf98c8,0xbc1ee4,0xbc2050,0xbc2800,0xbc28b4,0xbc2980,0xbc29fc};
constexpr unsigned fieldWeaponCalls[] = {0xaf97ec,0xaf9900,0xbc1f00,0xbc2368,0xbc2388,0xbc2470};
constexpr unsigned localCalls[] = {0xb2a2b8,0x65e3e0};
extern "C" void TransmogSlotPreview(unsigned slot, Byte* block, Byte* mannequin) {

    if (!Wardrobe::Enabled() || !mannequin) return;
    auto* profile = Wardrobe::Get(slot, block);
    if (!profile || (block[0x18] & 1) != (mannequin[0] & 1)) return;
    for (unsigned i = 0; i < 6; ++i) {
        const auto index = At<std::uint16_t>(block, 0x104 + i * 2);
        if (index >= Wardrobe::maxItems) continue;
        auto* original = block + 0x173e + 28 * index;
        auto* copy = mannequin + 0x32 + 28 * i;
        if (i ? copy[0] != i : copy[0] < 7 || copy[0] > 20) continue;
        if (copy[0] != original[0] || At<std::uint16_t>(copy, 2) != At<std::uint16_t>(original, 2)) continue;
        const auto donor = Wardrobe::Lookup(*profile, index, original, block[0x18] & 1);
        if (donor) Wardrobe::VisualRecord(copy, original, donor, i != 0);
    }
}
