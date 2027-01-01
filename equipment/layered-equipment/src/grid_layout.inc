bool OpenCatalog() {
    const auto group = equipmentTitle.group;
    auto sprite = [&](Node& node, Word key) {
        node = Find(findSprite, group, key);
        return node && At<Byte*>(node.entry, 8);
    };
    if (!sprite(catalog.panel, catalogPanelKey))
        return false;
    for (unsigned i = 0; i < sizeof(frameKeys) / sizeof(Word); ++i) {
        auto& saved = catalog.frame[i];
        if (!sprite(saved.node, frameKeys[i])) return false;
        auto* data = At<Byte*>(saved.node.entry, 8);
        saved.x = At<float>(data, 0x10);
        saved.width = At<float>(data, 0x20);
    }
    auto* titleData = At<Byte*>(equipmentTitle.entry, 8);
    catalog.titleX = At<float>(titleData, 0x18);
    catalog.titleWidth = At<float>(titleData, 0x30);
    catalog.titleTransformX = At<float>(At<Byte*>(titleData, 0), 0);
    for (unsigned i = 0; i < 2; ++i)
        if (!sprite(catalog.cursor[i], catalogCursorKeys[i])) return false;

    auto bind = [&](Node& node, Word key) {
        node = Find(findText, group, key);
        return IsText(node);
    };
    if (!bind(catalog.rarity, catalogRarityKey) ||
        !bind(catalog.family, catalogFamilyKey) || !bind(catalog.confirm, catalogConfirmKey) ||
        !bind(catalog.guide, catalogGuideKey) || !bind(catalog.status, catalogStatusKey))
        return false;
    for (unsigned i = 0; i <= relicTab; ++i)
        if (!bind(catalog.tabs[i], catalogTabKeys[i])) return false;
    for (unsigned i = 0; i < 5; ++i)
        if (!bind(catalog.headers[i], catalogHeaderKeys[i]) ||
            !sprite(catalog.equipped[i], catalogEquippedKeys[i])) return false;
    for (unsigned row = 0; row < 6; ++row) {
        if (!bind(catalog.names[row], catalogNameKeys[row]))
            return false;
        for (unsigned part = 0; part < 5; ++part)
            if (!sprite(catalog.cells[row][part], catalogCellKeys[row][part]) ||
                !sprite(catalog.icons[row][part], catalogIconKeys[row][part])) return false;
    }

    const auto oldGrid = Find(findTransform, group, 0x34da5cc6u);  // ui400_list00
    if (!oldGrid) return false;
    auto* cell = At<Byte*>(oldGrid.entry, 0x20);
    for (auto& target : catalog.stockCells) {
        if (!cell || At<Byte>(cell, 0x10) != 0 || !At<Byte*>(cell, 8)) return false;
        target = cell;
        cell = At<Byte*>(cell, 0x14);
    }
    if (cell) return false;
    for (unsigned i = 0; i < 100; ++i) {
        const Node node{group, catalog.stockCells[i]};
        catalog.stockCellVisible[i] = At<Word>(At<Byte*>(node.entry, 8), 0x58) & 0x80;
        SetSpriteVisible(node, false);
    }

    for (unsigned i = 0; i < sizeof(stockGridKeys) / sizeof(Word); ++i) {
        catalog.stock[i] = FindStockGroup(stockGridKeys[i]);
        if (auto* stock = catalog.stock[i]) {
            catalog.stockVisible[i] = At<Word>(stock, 0x44) & 0x400;
            SetGroupVisible(stock, false);
        }
    }
    catalog.active = true;
    SetWideFrame(true);
    CenterCatalog();
    SetSpriteVisible(catalog.panel, true);
    
    DrawCatalog();
    StageText();
    return true;
}

void CloseCatalog() {
    CloseSearchKeyboard();
    search = {};
    if (!catalog.active) return;
    
    
    SetHunterView(false);
    CancelPreview();
    SetWideFrame(false);
    SetSpriteVisible(catalog.panel, false);
    SetTextVisible(catalog.family, false);
    SetTextVisible(catalog.rarity, false);
    SetTextVisible(catalog.confirm, false);
    SetTextVisible(catalog.status, false);
    SetTextVisible(catalog.guide, false);
    for (auto name : catalog.names) SetTextVisible(name, false);
    for (auto tab : catalog.tabs) SetTextVisible(tab, false);
    for (auto header : catalog.headers) SetTextVisible(header, false);
    for (auto cursor : catalog.cursor) SetSpriteVisible(cursor, false);
    for (auto badge : catalog.equipped) SetSpriteVisible(badge, false);
    for (unsigned row = 0; row < 6; ++row) ClearRow(row);
    for (unsigned i = 0; i < 100; ++i) {
        SetSpriteVisible({equipmentTitle.group, catalog.stockCells[i]}, catalog.stockCellVisible[i]);
    }
    for (unsigned i = 0; i < sizeof(stockGridKeys) / sizeof(Word); ++i) {
        if (auto* stock = catalog.stock[i]) SetGroupVisible(stock, catalog.stockVisible[i]);
    }
    SetText(equipmentTitle, PageTitle());
    catalog = {};
}
