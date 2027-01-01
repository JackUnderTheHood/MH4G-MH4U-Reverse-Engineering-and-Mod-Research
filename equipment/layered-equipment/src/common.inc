struct Node {
    Byte* group;
    Byte* entry;

    explicit operator bool() const {
        return group && entry;
    }
};

template<typename T>
T& At(Byte* base, unsigned offset) {
    return *reinterpret_cast<T*>(base + offset);
}


constexpr auto appearanceLayout = 0x15e4u;
constexpr auto equipmentLayout = 0x16ecu;
constexpr auto equipmentCursor = 0x1164u;
constexpr auto activePage = 0x41u;
constexpr auto appearanceState = 1u;
constexpr auto equipmentState = 9u;
constexpr auto equipmentPage = 0xcu;
constexpr auto appearanceCategory = 6u;
constexpr auto customRows = 3u;
constexpr auto weaponPart = 5u;

constexpr auto avatarParameters = 0xe30u;

struct AppearanceBinding {
    Byte* menu;
    Node label;
    Node weaponLabel;
    Node editorLabel;
    Node backgrounds[6];
    Node frame[3];
    float cursorOrigin;
};

AppearanceBinding appearance{};
Byte* equipmentOwner = nullptr;
Byte* equipmentLobby = nullptr;
Node equipmentTitle{};
Node nativeTitle{};
bool nativeTitleText = false;
bool nativeTitleSprite = false;
unsigned language = 0;

struct Base {
    Byte* character;
    unsigned slot;
    std::uint16_t id;
    std::uint16_t kind;
    unsigned part;
};

struct Appearance {
    Base base;
    Byte* avatar;
    std::uint16_t donor;
    Byte* params;
};

Appearance preview{};
Appearance applied[6]{};


enum class Stage { Rank, Rarity, Parts };

struct FrameSprite {
    Node node;
    float x;
    float width;
};

struct CatalogBinding {
    FrameSprite frame[sizeof(frameKeys) / sizeof(Word)];
    float titleX;
    float titleTransformX;
    float titleWidth;
    Node panel;
    Node family;
    Node confirm;
    Node rarity;
    Node tabs[4];
    Node headers[5];
    Node names[6];
    Node cells[6][5];
    Node icons[6][5];
    Node cursor[2];
    Node equipped[5];
    Node status;
    Node guide;
    Byte* stockCells[100];
    bool stockCellVisible[100];
    Byte* stock[sizeof(stockGridKeys) / sizeof(Word)];
    bool stockVisible[sizeof(stockGridKeys) / sizeof(Word)];
    bool hunterView;
    bool frameVisible;
    bool active;
    Stage stage;
    Base bases[6];
    unsigned sex;
    const unsigned* offsets;
    unsigned part;
    unsigned rank;
    unsigned band;
    unsigned index;
    unsigned first;
    const char16_t* lastTitle;
};

CatalogBinding catalog{};

constexpr unsigned relicTab = 3;


static inline __attribute__((always_inline)) unsigned Column(Byte type) {
    return type == 5 ? 0 : (type >= 1 && type <= 4 ? type : 5);
}

unsigned EquippedSlot(Byte* character, unsigned part) {
    if (part == weaponPart) return At<std::uint16_t>(character, 0x160);
    return At<std::uint16_t>(character, 0x162 + 2 * (partTypes[part] - 1));
}

unsigned Capacity(Byte* character) {
    return reinterpret_cast<unsigned (*)(Byte*, Byte*)>(boxCapacity)(character, character + 0x5c);
}

static inline __attribute__((always_inline))
Byte* CheckBase(const Base& base, bool requireEquipped, const unsigned* knownLimit) {
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!base.id || !character || base.character != character || base.part > weaponPart ||
        (requireEquipped && EquippedSlot(character, base.part) != base.slot) ||
        base.slot >= (knownLimit ? *knownLimit : Capacity(character))) return nullptr;
    auto* record = character + 0x179a + base.slot * 28;
    return record[0] == base.kind && At<std::uint16_t>(record, 2) == base.id ? record : nullptr;
}

Byte* ValidateBase(const Base& base, bool requireEquipped = true) {
    return CheckBase(base, requireEquipped, nullptr);
}

Byte* CurrentAvatar(const Base& base, Byte* record) {
    if (!record || !equipmentOwner) return nullptr;
    auto* avatar = At<Byte*>(equipmentOwner + equipmentCursor, 0x28);
    if (!avatar) return nullptr;
    auto* params = At<Byte*>(avatar, avatarParameters);
    const auto offset = base.part == weaponPart ? 0x1c0 : 0x118 + 28 * (base.kind - 1);
    if (!params || params[offset] != record[0] || At<std::uint16_t>(params, offset + 2) != base.id)
        return nullptr;
    return avatar;
}

bool Matches(const Appearance& binding, const Base& base, Byte* avatar) {
    return avatar && binding.donor && binding.avatar == avatar && binding.base.character == base.character &&
           binding.base.slot == base.slot && binding.base.id == base.id && binding.base.kind == base.kind &&
           binding.params == At<Byte*>(avatar, avatarParameters) && binding.base.part == base.part;
}

// Callers have already established a nonzero donor and a valid sex bit.
static inline __attribute__((always_inline)) bool FitsArmor(unsigned part, unsigned donor, unsigned sex) {
    if (donor >= armorCounts[part]) return false;
    return *reinterpret_cast<const Byte*>(armorTables[part] + 40 * donor + 4) & (1u << sex);
}

bool CanWear(unsigned part, unsigned donor, unsigned sex) {
    return donor && sex <= 1 && FitsArmor(part, donor, sex);
}


void QueueAvatarPart(Byte* avatar, Byte* record) {
    if (record[0] >= 7 && record[0] <= 20)
        reinterpret_cast<void (*)(Byte*, Byte*, Word)>(queueAvatarWeapon)(avatar, record, 1);
    else
        reinterpret_cast<void (*)(Byte*, Byte*)>(queueAvatarPart)(avatar, record);
}

void RefreshAvatar(Byte* avatar, Byte* record) {
    QueueAvatarPart(avatar, record);
    reinterpret_cast<void (*)(Byte*)>(requestLobbyRefresh)(equipmentLobby);
}

void CancelPreview() {
    if (!preview.donor) return;
    auto* record = ValidateBase(preview.base);
    auto* avatar = CurrentAvatar(preview.base, record);
    auto* previousOwner = preview.avatar;
    preview = {};
    if (avatar && avatar == previousOwner) RefreshAvatar(avatar, record);
}

Node Find(Word address, Byte* group, Word key) {
    Node result{};
    const Word lookup[2] = {key, 0};
    reinterpret_cast<void (*)(Node*, Byte*, const Word*)>(address)(&result, group, lookup);
    return result;
}

bool IsText(Node node) {
    if (!node) return false;
    auto* text = At<Byte*>(node.entry, 8);
    return text && At<Byte*>(text, 0) && At<Byte*>(node.entry, 0x14);
}

void WriteText(Node node, const char16_t* text, unsigned count) {

    auto* owner = At<Byte*>(node.entry, 8);
    const float base = At<float>(owner, 0xc);
    At<float>(owner, 8) = Typography::Size(text, base, At<float>(owner, 0x30));
    Word formatting[2 * nameCapacity]{};
    reinterpret_cast<void (*)(Byte*, Byte*, const char16_t*, Word, const Word*)>(writeText)(
        node.entry, node.group, text, count, formatting);
}

void SetText(Node node, const char16_t* text, unsigned limit = 47) {
    unsigned count = 0;
    while (count < limit && text[count]) ++count;
    WriteText(node, text, count);
}

void Refresh(Node node, Byte* entry) {
    if (auto* update = At<Byte*>(entry, 0xc)) {
        At<Byte>(update, 0x12) = 3;
    } else {
        reinterpret_cast<void (*)(Byte*, Byte*)>(dirtyLayout)(node.group, entry);
    }
}

void SetTextFlags(Node node, bool showText, bool showSprite) {
    auto* text = At<Byte*>(node.entry, 8);
    auto* sprite = At<Byte*>(text, 0);
    auto& textFlags = At<Word>(text, 0x5c);
    auto& spriteFlags = At<Word>(sprite, 0x24);
    const auto nextText = showText ? textFlags | 0x10000000 : textFlags & ~0x10000000u;
    const auto nextSprite = showSprite ? spriteFlags | 1 : spriteFlags & ~1u;
    if (textFlags == nextText && spriteFlags == nextSprite) return;
    textFlags = nextText;
    spriteFlags = nextSprite;
    Refresh(node, At<Byte*>(node.entry, 0x14));
}

void SetTextVisible(Node node, bool visible) {
    SetTextFlags(node, visible, visible);
}

void SetSpriteVisible(Node node, bool visible) {
    auto& flags = At<Word>(At<Byte*>(node.entry, 8), 0x58);
    flags = visible ? flags | 0x80 : flags & ~0x80u;
    Refresh(node, node.entry);
}

Byte* LayoutGroup(Word key) {
    auto* manager = *reinterpret_cast<Byte**>(layoutManager);
    auto* unit = manager ? At<Byte*>(manager, 0x100) : nullptr;
    if (!unit) return nullptr;
    const Word lookup[2] = {key, 0};
    const auto index = reinterpret_cast<Word (*)(Byte*, const Word*)>(layoutGroupIndex)(unit, lookup);
    return reinterpret_cast<Byte* (*)(Byte*, Word)>(layoutGroupAt)(unit, index);
}

Byte* FindStockGroup(Word key) {
    auto* group = LayoutGroup(key);
    return group && At<Byte*>(group, 0x14) == At<Byte*>(equipmentTitle.group, 0x14) ? group : nullptr;
}

void SetGroupVisible(Byte* group, bool visible) {
    reinterpret_cast<void (*)(Byte*, bool)>(setGroupVisible)(group, visible);
}

// Stock pointers are bound once per catalog visit. Only their visibility
// changes during a trial. A partial layout keeps the original null checks.
bool previewGroupsComplete = false;

template<bool enteringPreview = false>
void HideGridGroups() {
    bool complete = true;
    for (auto* group : catalog.stock) {
        if (!group) complete = false;
        else if (At<Word>(group, 0x44) & 0x400) SetGroupVisible(group, false);
    }
    if (enteringPreview) previewGroupsComplete = complete;
}

__attribute__((optimize("O2"))) void HidePreviewGroups() {
    if (!previewGroupsComplete) {
        HideGridGroups();
        return;
    }
#pragma GCC unroll 7
    for (auto* group : catalog.stock)
        if (At<Word>(group, 0x44) & 0x400) SetGroupVisible(group, false);
}

// The private title and stock border belong to the same ui400 group as the
// list. Move its left side, keeping the right border and the sprite UVs fixed.
void SetWideFrame(bool wide) {
    const float delta = wide ? frameExtension : 0.0f;
    for (unsigned i = 0; i < sizeof(frameKeys) / sizeof(Word); ++i) {
        const auto& saved = catalog.frame[i];
        auto* data = At<Byte*>(saved.node.entry, 8);
        At<float>(data, 0x10) = saved.x + delta;
        if (i >= firstFill) At<float>(data, 0x20) = saved.width + delta;
        Refresh(saved.node, saved.node.entry);
    }
    auto* text = At<Byte*>(equipmentTitle.entry, 8);
    // Width affects the center anchor even when the text fits.
    At<float>(text, 0x30) = wide ? 176.f : catalog.titleWidth;
    At<float>(text, 0x18) = catalog.titleX + delta;
    At<float>(At<Byte*>(text, 0), 0) = catalog.titleTransformX + delta;
    Refresh(equipmentTitle, At<Byte*>(equipmentTitle.entry, 0x14));
}

// Pair the same view transition used by the equipment box with a scoped
// hide of our own frame. The native rotation update precedes the catalog hook.
void SetHunterView(bool show) {
    if (show == catalog.hunterView) return;
    if (show) catalog.frameVisible = (At<Word>(equipmentTitle.group, 0x44) & 0x400) != 0;
    if (equipmentOwner[3] == (show ? 0 : 1))
        reinterpret_cast<void (*)(Byte*, Byte*, Word)>(toggleHunterView)(equipmentLobby, equipmentOwner, 1);
    catalog.hunterView = show;
    SetGroupVisible(equipmentTitle.group, !show && catalog.frameVisible);
    if (show) HideGridGroups<true>();
    else HideGridGroups();
}

void DrawText(Node node, const char16_t* value, unsigned limit = 47) {
    SetText(node, value, limit);
    SetTextVisible(node, true);
}



void AlignText(Node node, float x, float width) {
    auto* data = At<Byte*>(node.entry, 8);
    At<float>(data, 0x18) = x;
    At<float>(At<Byte*>(data, 0), 0) = x;
    At<float>(data, 0x30) = width;
    Refresh(node, At<Byte*>(node.entry, 0x14));
}


void PlaceSprite(Node sprite, float x, float y) {
    auto* data = At<Byte*>(sprite.entry, 8);
    At<float>(data, 0x10) = x;
    At<float>(data, 0x14) = y;
    SetSpriteVisible(sprite, true);
}


void SetCatalogTitle(const char16_t* text) {
    if (catalog.lastTitle == text) return;
    SetText(equipmentTitle, text);
    catalog.lastTitle = text;
}


void Open(Word address, Byte* lobby, Byte* menu) {
    reinterpret_cast<void (*)(Byte*, Byte*)>(address)(lobby, menu);
}
