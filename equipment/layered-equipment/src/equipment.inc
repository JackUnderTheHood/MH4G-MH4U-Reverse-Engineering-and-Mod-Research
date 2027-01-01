    const auto input = reinterpret_cast<bool (*)(Byte*, Word)>(pressed);
    if (input(lobby, 0x20) || !input(lobby, 0x10)) return true;

    auto* cursor = menu + equipmentCursor;
    const auto column = At<std::uint16_t>(cursor, 0x10);
    const auto row = At<std::uint16_t>(cursor, 0x12);
    if (column >= 10 || row >= 10 || cursor[2] >= 15) return true;

    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!character) return true;
    const auto slot = cursor[2] * 100u + row * 10u + column;
    const unsigned capacity = Capacity(character);
    if (slot >= capacity) return true;
    if (weaponPage) {
        auto* record = character + 0x179a + slot * 28;
        const Byte kind = record[0];
        const auto id = At<std::uint16_t>(record, 2);
        if (slot != EquippedSlot(character, weaponPart) || kind < 7 || kind > 20 ||
            !id || id >= weaponCounts[kind - 7]) {
            SetText(equipmentTitle, GridWarning());
            return true;
        }
        Base base{character, slot, id, kind, weaponPart};
        if (!CurrentAvatar(base, record)) {
            SetText(equipmentTitle, GridWarning());
            return true;
        }
        catalog.bases[weaponPart] = base;
        catalog.part = weaponPart;
        catalog.sex = 0;
        if (OpenCatalog()) return 2;
        catalog = {};
        SetText(equipmentTitle, Message(Msg::failedTitle));
        return true;
    }
    const auto part = Column(character[0x179a + slot * 28]);
    if (part >= 5) return true;
    if (EquippedSlot(character, part) != slot) {
        SetText(equipmentTitle, GridWarning());
        return true;
    }

    // Snapshot all five equipped records so horizontal selection can change
    // the target without ever borrowing the source part's slot or definition.
    for (unsigned col = 0; col < 5; ++col) {
        const unsigned equipped = EquippedSlot(character, col);
        if (equipped >= capacity) continue;
        auto* record = character + 0x179a + equipped * 28;
        const auto id = At<std::uint16_t>(record, 2);
        if (record[0] == partTypes[col] && id && id < armorCounts[col])
            catalog.bases[col] = {character, equipped, id, record[0], col};
    }
    if (!catalog.bases[part].id) {
        catalog = {};
        return true;
    }
    catalog.part = part;
    auto* avatar = At<Byte*>(cursor, 0x28);
    auto* params = avatar ? At<Byte*>(avatar, avatarParameters) : nullptr;
    if (!params) {
        catalog = {};
        SetText(equipmentTitle, Message(Msg::failedTitle));
        return true;
    }
    catalog.sex = params[0x34] & 1;

    if (OpenCatalog()) return 2;
    // No visibility state has changed until all required nodes are bound.
    catalog = {};
    SetText(equipmentTitle, Message(Msg::failedTitle));
    return true;
}

extern "C" void ReleaseTransmogPage(Byte* layout) {
    if (!equipmentOwner || equipmentOwner + equipmentLayout != layout) return;
    CloseCatalog();
    SetTextVisible(equipmentTitle, false);
    if (nativeTitle) SetTextFlags(nativeTitle, nativeTitleText, nativeTitleSprite);
    nativeTitle = {};
    equipmentOwner = nullptr;
    weaponPage = false;
    equipmentLobby = nullptr;
    equipmentTitle = {};
}
