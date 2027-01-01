#include <cstdint>

extern "C" bool transmogEnabled;

namespace {
using Byte = std::uint8_t;
using Word = std::uint32_t;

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

constexpr auto findText = 0x00aceb94u;
constexpr auto findSprite = 0x00ace98cu;
constexpr auto findTransform = 0x00ace944u;
constexpr auto writeText = 0x00acdd50u;
constexpr auto dirtyLayout = 0x00acfa2cu;
constexpr auto closeNativePage = 0x00a83238u;
constexpr auto openEquipmentPage = 0x00a08954u;
constexpr auto openAppearanceMenu = 0x00a2f8bcu;
constexpr auto pressed = 0x009959ecu;
// MH4G lobby action after sPad and sMhPad translation, not the raw HID bit.
constexpr Word clearAppearanceButton = 0x4000;
constexpr Word backButton = 0x20;
constexpr Word showMenuButton = 0x40;
constexpr auto directionInput = 0x0099ce78u;
constexpr auto boxCapacity = 0x00c03adcu;
constexpr auto characterOwner = 0x00fb02a8u;
constexpr auto layoutManager = 0x01037ea0u;
constexpr auto layoutGroupIndex = 0x00aed374u;
constexpr auto layoutGroupAt = 0x00aed6bcu;
constexpr auto setGroupVisible = 0x00ace240u;
constexpr auto rarityColor = 0x00bf40ccu;
constexpr auto paintEquipmentIcon = 0x00bf6c7cu;
constexpr auto toggleHunterView = 0x00a7c0e8u;
constexpr auto stockModel = 0x002ef458u;
constexpr auto queueAvatarPart = 0x00af3944u;
constexpr auto requestLobbyRefresh = 0x00a4eff4u;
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
constexpr auto queueAvatarWeapon = 0x00af3d38u;
bool weaponPage = false;
constexpr auto avatarParameters = 0xe30u;

struct AppearanceBinding {
    Byte* menu;
    Node label;
    Node weaponLabel;
    Node editLabel;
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
unsigned language = 0;  // Japanese or Chinese, from the current lobby's localized row.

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

struct CatalogEntry {
    std::uint16_t ids[5];
    Byte grade;
    Byte initial;
    const char16_t* family[2];
    const char16_t* names[2][5];
};
static_assert(sizeof(CatalogEntry) == 60, "Compact ARM armor row");

struct WeaponEntry {
    std::uint16_t id;
    Byte grade;
    Byte initial;
    const char16_t* names[2];
};
static_assert(sizeof(WeaponEntry) == 12, "Compact ARM weapon row");

struct WeaponKind {
    const char16_t* titles[2];
    unsigned count;
    const std::uint16_t* models;
    unsigned icon;
    // Ten ordinary bands and up to four occupied relic grades, plus the end.
    unsigned offsets[15];
    unsigned endBand;
    const char16_t* relicLabels[4][2];
};

#include "catalog_entries.inc"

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

const WeaponKind& CatalogWeapon() {
    return weaponKinds[catalog.bases[weaponPart].kind - 7];
}

// The box stores body, arms, waist, legs, head in type order. The grid
// starts with head. Never use the visual column as an avatar record index.
static inline __attribute__((always_inline)) unsigned Column(Byte type) {
    return type == 5 ? 0 : (type >= 1 && type <= 4 ? type : 5);
}

unsigned EquippedSlot(Byte* character, unsigned part) {
    if (part == weaponPart) return At<std::uint16_t>(character, 0x15c);
    return At<std::uint16_t>(character, 0x15e + 2 * (partTypes[part] - 1));
}

unsigned Capacity(Byte* character) {
    return reinterpret_cast<unsigned (*)(Byte*, Byte*)>(boxCapacity)(character, character + 0x58);
}

static inline __attribute__((always_inline))
Byte* CheckBase(const Base& base, bool requireEquipped, const unsigned* knownLimit) {
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!base.id || !character || base.character != character || base.part > weaponPart ||
        (requireEquipped && EquippedSlot(character, base.part) != base.slot) ||
        base.slot >= (knownLimit ? *knownLimit : Capacity(character))) return nullptr;
    auto* record = character + 0x1796 + base.slot * 28;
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

static unsigned WeaponModel(unsigned kind, unsigned donor) {
    if (kind < 7 || kind > 20) return 0;
    // Every generated table reserves entry zero for the native fallback.
    const auto& table = weaponKinds[kind - 7];
    return donor < table.count ? table.models[donor] : 0;
}

#include "wardrobe.hpp"
#include "hunter_edit.hpp"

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
    Word formatting[2 * nameCapacity]{};
    reinterpret_cast<void (*)(Byte*, Byte*, const char16_t*, Word, const Word*)>(writeText)(
        node.entry, node.group, text, count, formatting);
}

void SetText(Node node, const char16_t* text, unsigned limit = 19) {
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

void DrawText(Node node, const char16_t* value, unsigned limit = 19) {
    SetText(node, value, limit);
    SetTextVisible(node, true);
}

void DrawName(Node node, const char16_t* value, float width) {
    unsigned length = 0;
    while (length < nameCapacity && value[length]) ++length;
    auto* data = At<Byte*>(node.entry, 8);
    At<float>(data, 0x30) = width;
    At<float>(data, 8) = length * 10.0f <= width ? 10.0f : (width - 1.0f) / length;
    WriteText(node, value, length);
    SetTextVisible(node, true);
}

void AlignText(Node node, float x, float width) {
    auto* data = At<Byte*>(node.entry, 8);
    At<float>(data, 0x18) = x;
    At<float>(At<Byte*>(data, 0), 0) = x;
    At<float>(data, 0x30) = width;
    Refresh(node, At<Byte*>(node.entry, 0x14));
}

// Center the name and occupied icon columns as a unit. ui400's positive
// local X points left. Use absolute coordinates on every visit to avoid drift.
void CenterCatalog() {
    const float width = nameWidths[language][weaponPage];
    const float stride = 28.0f;
    const float iconSpan = 20.0f + (weaponPage ? 0.0f : 4.0f * stride);
    const float left = (width + 10.0f + iconSpan) * 0.5f;
    const float first = left - width - 20.0f;
    AlignText(catalog.family, left, width);
    for (auto name : catalog.names) AlignText(name, left, width);
    for (unsigned part = weaponPage ? 4 : 0; part < 5; ++part) {
        const float x = weaponPage ? first : first - stride * part;
        if (!weaponPage) {
            const bool wide = language == 1 && part == 1;
            AlignText(catalog.headers[part], x + (wide ? 9.0f : 4.5f), wide ? 19.0f : 11.0f);
        }
        for (unsigned row = 0; row < 6; ++row) {
            At<float>(At<Byte*>(catalog.cells[row][part].entry, 8), 0x10) = x;
            At<float>(At<Byte*>(catalog.icons[row][part].entry, 8), 0x10) = x;
        }
    }
}

void PlaceSprite(Node sprite, float x, float y) {
    auto* data = At<Byte*>(sprite.entry, 8);
    At<float>(data, 0x10) = x;
    At<float>(data, 0x14) = y;
    SetSpriteVisible(sprite, true);
}

void DrawGridRow(unsigned row, const CatalogEntry* entry, const unsigned* appliedIds, bool scrolling = false) {
    auto* manager = *reinterpret_cast<Byte**>(layoutManager);
    Word color = 0;
    bool haveColor = false;
    for (unsigned part = 0; part < 5; ++part) {
        const Node slot = catalog.cells[row][part], icon = catalog.icons[row][part];
        if (!scrolling) SetSpriteVisible(slot, entry != nullptr);
        const bool available = entry && entry->ids[part];
        auto* sprite = At<Byte*>(icon.entry, 8);
        // On a same-rarity row the column fixes the icon. Only a transition
        // to or from a missing piece can change the paint.
        if (!scrolling || available != bool(At<Word>(sprite, 0x58) & 0x80)) {
            SetSpriteVisible(icon, available);
            if (available) {
                if (!haveColor) {
                    reinterpret_cast<void (*)(Word*, Byte*, Word)>(rarityColor)(&color, manager, entry->grade);
                    haveColor = true;
                }
                reinterpret_cast<void (*)(Byte*, Byte*, Word, const Word*)>(paintEquipmentIcon)(
                    manager, sprite + 0x10, catalogIconIds[part], &color);
            }
        }
        if (available && entry->ids[part] == appliedIds[part]) {
            auto* cell = At<Byte*>(slot.entry, 8);
            PlaceSprite(catalog.equipped[part], At<float>(cell, 0x10), At<float>(cell, 0x14));
        }
    }
}

constexpr unsigned queryLimit = 14;
constexpr unsigned maxSearchRows = sizeof(catalogEntries) / sizeof(catalogEntries[0]);
static_assert(sizeof(armorInitials) / sizeof(armorInitials[0]) == maxSearchRows, "Armor search keys");
static_assert(sizeof(armorNameMasks) / sizeof(armorNameMasks[0]) == maxSearchRows, "Armor name masks");
static_assert(sizeof(weaponInitials) / sizeof(weaponInitials[0]) ==
              sizeof(weaponEntries) / sizeof(weaponEntries[0]), "Weapon search keys");

// Store positions within the sex-filtered armor order or the equipped
// weapon class. The original catalog and item buffers stay read-only.
struct CatalogSearch {
    Byte* game;
    Byte* keyboard;
    char16_t query[queryLimit + 1];
    char16_t heading[20];
    unsigned count;
    Stage savedStage;
    unsigned savedRank, savedBand, savedPart, savedFirst, savedIndex;
};
CatalogSearch search{};
std::uint16_t searchRows[maxSearchRows]{};

unsigned SourceIndex(unsigned index) {
    return search.count ? searchRows[index] : index;
}

unsigned VisibleEnd() {
    return search.count ? search.count : catalog.offsets[catalog.band + 1];
}

const CatalogEntry& ArmorAt(unsigned index) {
    return catalogEntries[armorOrders[catalog.sex][SourceIndex(index)]];
}

const WeaponEntry& WeaponAt(unsigned index) {
    return weaponEntries[SourceIndex(index)];
}

char16_t FoldKey(char16_t c) {
    if (c >= 0xff01 && c <= 0xff5e) c -= 0xfee0;
    if (c >= 'a' && c <= 'z') c -= 'a' - 'A';
    if (c >= 0x3041 && c <= 0x3096) c += 0x60;
    return c;
}

bool MatchName(const char16_t* value, const char16_t* key) {
    if (!value) return false;
    // Only hiragana can fold to a non-ASCII character other than itself.
    // Skip unrelated starts before walking the rest of the normalized key.
    const unsigned first = key[0];
    const unsigned alternate = first >= 0x30a1 && first <= 0x30f6 ? first - 0x60 : first;
    for (; *value; ++value) {
        if (first >= 0x80) {
            if (*value != first && *value != alternate) continue;
        } else {
            if (*value >= 0x80 && *value < 0xff01) continue;
            if (FoldKey(*value) != first) continue;
        }
        unsigned n = 1;
        while (key[n] && FoldKey(value[n]) == key[n]) ++n;
        if (!key[n]) return true;
    }
    return false;
}

bool MatchInitials(const char* value, const char16_t* key) {
    while (*key) {
        if (*value++ != *key++) return false;
    }
    return true;
}

// Resolve the table and ordering once per query. Weapon ranges are dense.
template<class Row, class Index>
static inline __attribute__((always_inline))
unsigned FilterInitials(const char16_t* key, unsigned start, unsigned end, const Row* entries,
                        const std::uint16_t* tails, Index source) {
    unsigned count = 0;
    for (unsigned i = start; i < end; ++i) {
        const auto row = source(i);
        if (entries[row].initial != key[0]) continue;
        if (!key[1] || MatchInitials(initialTails + tails[row], key + 1))
            searchRows[count++] = i;
    }
    return count;
}

bool MatchArmorName(unsigned row, const char16_t* key) {
    const auto& entry = catalogEntries[row];
    if (MatchName(entry.family[0], key)) return true;
    for (auto* name : entry.names[0])
        if (MatchName(name, key)) return true;
    return false;
}

void SelectResultBand() {
    const unsigned source = SourceIndex(catalog.index);
    const unsigned end = weaponPage ? CatalogWeapon().endBand : firstBand[relicTab + 1];
    unsigned band = 0;
    while (band + 1 < end && source >= catalog.offsets[band + 1]) ++band;
    catalog.band = band;
    catalog.rank = 0;
    while (catalog.rank < relicTab && band >= firstBand[catalog.rank + 1]) ++catalog.rank;
}

bool FilterCatalog(const char16_t* text) {
    char16_t key[queryLimit + 1]{};
    char16_t display[queryLimit + 1]{};
    unsigned length = 0;
    for (unsigned i = 0; i < queryLimit && text[i]; ++i) {
        const auto c = FoldKey(text[i]);
        if (c == ' ' || c == 0x3000) continue;
        if (c < 0x20 || (c >= 0xd800 && c <= 0xdfff)) return false;
        if (language == 1 && (c < 'A' || c > 'Z')) return false;
        // Keep the player's original Japanese spelling when reopening the editor.
        display[length] = language == 1 ? c : text[i];
        key[length++] = c;
    }
    if (!length) return false;
    const auto end = catalog.offsets[weaponPage ? CatalogWeapon().endBand : firstBand[relicTab + 1]];
    if (end - catalog.offsets[0] > maxSearchRows) return false;
    unsigned count = 0;
    const auto start = catalog.offsets[0];
    const auto* order = armorOrders[catalog.sex];
    if (language == 1) {
        count = weaponPage
            ? FilterInitials(key, start, end, weaponEntries, weaponInitials, [](unsigned i) { return i; })
            : FilterInitials(key, start, end, catalogEntries, armorInitials, [order](unsigned i) { return order[i]; });
    } else if (weaponPage) {
        for (unsigned i = start; i < end; ++i)
            if (MatchName(weaponEntries[i].names[0], key)) searchRows[count++] = i;
    } else {
        Word required = 0;
        for (unsigned i = 0; i < length; ++i) required |= 1u << (key[i] & 31);
        for (unsigned i = start; i < end; ++i) {
            const auto row = order[i];
            if ((armorNameMasks[row] & required) == required && MatchArmorName(row, key))
                searchRows[count++] = i;
        }
    }
    if (!count) return false;
    if (!search.count) {
        search.savedStage = catalog.stage;
        search.savedRank = catalog.rank;
        search.savedBand = catalog.band;
        search.savedPart = catalog.part;
        search.savedFirst = catalog.first;
        search.savedIndex = catalog.index;
    }
    unsigned n = 0;
    for (auto* p = searchTitle[language]; *p; ++p) search.heading[n++] = *p;
    search.heading[n++] = u' ';
    for (unsigned i = 0; i <= length; ++i) {
        search.query[i] = display[i];
        search.heading[n++] = display[i];
    }
    search.count = count;
    catalog.stage = Stage::Parts;
    catalog.first = catalog.index = 0;
    SelectResultBand();
    return true;
}

constexpr unsigned fullRedraw = ~0u;

void DrawWeaponRows(unsigned previousFirst) {
    const bool scrolling = previousFirst != fullRedraw;
    const auto& base = catalog.bases[weaponPart];
    const auto& kind = CatalogWeapon();
    const auto& binding = applied[weaponPart];
    const bool showBadge = binding.donor && Matches(binding, base, CurrentAvatar(base, ValidateBase(base)));
    const auto end = VisibleEnd();
    auto* manager = *reinterpret_cast<Byte**>(layoutManager);
    for (unsigned row = 0; row < 6; ++row) {
        const auto index = catalog.first + row;
        auto name = catalog.names[row];
        auto slot = catalog.cells[row][4], icon = catalog.icons[row][4];
        if (!scrolling) {
            SetSpriteVisible(slot, index < end);
            SetSpriteVisible(icon, index < end);
        }
        if (index >= end) {
            SetTextVisible(name, false);
            continue;
        }
        const auto& entry = WeaponAt(index);
        DrawName(name, entry.names[language], nameWidths[language][1]);
        auto* cell = At<Byte*>(slot.entry, 8);
        const float x = At<float>(cell, 0x10), y = At<float>(cell, 0x14);
        if (!scrolling || (search.count && WeaponAt(previousFirst + row).grade != entry.grade)) {
            Word color = 0;
            reinterpret_cast<void (*)(Word*, Byte*, Word)>(rarityColor)(&color, manager, entry.grade);
            reinterpret_cast<void (*)(Byte*, Byte*, Word, const Word*)>(paintEquipmentIcon)(
                manager, At<Byte*>(icon.entry, 8) + 0x10, kind.icon, &color);
        }
        if (showBadge && binding.donor == entry.id) PlaceSprite(catalog.equipped[4], x, y);
    }
}

void DrawSelection() {
    if (catalog.stage == Stage::Parts) {
        const auto column = weaponPage ? 4 : catalog.part;
        auto* cell = At<Byte*>(catalog.cells[catalog.index - catalog.first][column].entry, 8);
        const float x = At<float>(cell, 0x10), y = At<float>(cell, 0x14);
        PlaceSprite(catalog.cursor[0], x + 9.0f, y + 9.0f);
        PlaceSprite(catalog.cursor[1], x + 10.0f, y + 10.0f);
    } else {
        for (auto cursor : catalog.cursor) SetSpriteVisible(cursor, false);
    }
    const auto* detail = weaponPage ? WeaponAt(catalog.index).names[language]
                                    : ArmorAt(catalog.index).names[language][catalog.part];
    DrawName(catalog.status, detail ? detail : noPiece[language], 364.0f);
}

void DrawArmorRows(unsigned previousFirst) {
    unsigned appliedIds[5]{};
    Byte* owner = nullptr;
    unsigned capacity = 0;
    for (unsigned part = 0; part < 5; ++part) {
        const auto& base = catalog.bases[part];
        if (!applied[part].donor || !base.character) continue;
        if (owner != base.character) {
            if (base.character != *reinterpret_cast<Byte**>(characterOwner)) continue;
            owner = base.character;
            capacity = Capacity(owner);
        }
        if (Matches(applied[part], base, CurrentAvatar(base, CheckBase(base, true, &capacity))))
            appliedIds[part] = applied[part].donor;
    }
    const auto end = VisibleEnd();
    for (unsigned row = 0; row < 6; ++row) {
        const auto index = catalog.first + row;
        const auto* entry = index < end ? &ArmorAt(index) : nullptr;
        // A one-row scroll has six occupied rows on both sides. A search
        // can span rarities, so compare the old and new grade per screen row.
        const bool reuse = previousFirst != fullRedraw && entry &&
            (!search.count || ArmorAt(previousFirst + row).grade == entry->grade);
        DrawGridRow(row, entry, appliedIds, reuse);
        auto name = catalog.names[row];
        if (!entry) {
            SetTextVisible(name, false);
            continue;
        }
        DrawName(name, entry->family[language], nameWidths[language][0]);
    }
}

void DrawRows(unsigned previousFirst = fullRedraw) {
    for (auto badge : catalog.equipped) SetSpriteVisible(badge, false);
    if (weaponPage) DrawWeaponRows(previousFirst);
    else DrawArmorRows(previousFirst);
    DrawSelection();
}

void DrawGuides() {
    const bool grid = catalog.stage == Stage::Parts;
    DrawText(catalog.guide, grid ? (weaponPage ? guideWeapon[language] : guideBrowse[language]) :
             (catalog.stage == Stage::Rank ? guideRank[language] : guideBand[language]));
    DrawText(catalog.confirm, search.count ? guideResults[language] :
             (grid ? guidePreview[language] : guideBack[language]));
}

void DrawBand() {
    const char16_t* ranks[] = {gRank[language], u"上位", u"下位", relicRank[language]};
    const char16_t* active[] = {gRankActive[language], u"[上位]", u"[下位]", relicRankActive[language]};
    for (unsigned index = 0; index <= relicTab; ++index)
        DrawText(catalog.tabs[index], index == catalog.rank ? active[index] : ranks[index], 5);
    DrawText(catalog.rarity, weaponPage && catalog.rank == relicTab
        ? CatalogWeapon().relicLabels[catalog.band - firstBand[relicTab]][language]
        : rarityLabels[catalog.band][language]);
}

void DrawCatalog() {
    DrawBand();
    DrawGuides();
    if (weaponPage) {
        DrawText(catalog.family, CatalogWeapon().titles[language], 9);
        for (auto header : catalog.headers) SetTextVisible(header, false);
    } else {
        DrawText(catalog.family, familyLabel[language]);
        for (unsigned part = 0; part < 5; ++part) {
            if (part == 1) DrawText(catalog.headers[part], chestLabel[language]);
            else DrawText(catalog.headers[part], columns[language] + part, 1);
        }
    }
    DrawRows();
}

void SetCatalogTitle(const char16_t* text) {
    if (catalog.lastTitle == text) return;
    SetText(equipmentTitle, text);
    catalog.lastTitle = text;
}

const char16_t* CatalogHeading() {
    if (search.count) return search.heading;
    if (catalog.stage == Stage::Rank) return rankTitle[language];
    if (catalog.stage == Stage::Rarity) return bandTitle[language];
    return catalogTitle[language];
}

// Same asynchronous lifecycle as the native 14-character lobby editor at
// 0x9B7DF4. Never enter the keyboard from a plugin thread or pump it twice.
bool OwnsKeyboard() {
    return search.game && search.keyboard &&
           *reinterpret_cast<Byte**>(0x00f976b8) == search.game &&
           *reinterpret_cast<Byte**>(0x0102e8dc) == search.keyboard &&
           At<Byte*>(search.game, 0x2f18) == search.keyboard &&
           At<Byte*>(search.keyboard, 0x14) == search.game + 0x2f60;
}

void CloseSearchKeyboard() {
    if (OwnsKeyboard())
        reinterpret_cast<void (*)(Byte*)>(0x002ae694)(search.game);
    search.game = search.keyboard = nullptr;
}

bool OpenSearchKeyboard() {
    auto* game = *reinterpret_cast<Byte**>(0x00f976b8);
    auto* keyboard = *reinterpret_cast<Byte**>(0x0102e8dc);
    if (!game || !keyboard || At<Byte*>(game, 0x2f18) != keyboard ||
        game[0x2f1c] || At<Word>(keyboard, 0x520) != 4 ||
        !*reinterpret_cast<Byte**>(characterOwner)) return false;
    if (!reinterpret_cast<int (*)(Byte*, unsigned, unsigned, unsigned)>(0x002ae01c)(
            game, 1, queryLimit, 1)) return false;
    if (At<Byte*>(keyboard, 0x14) != game + 0x2f60) return false;
    search.game = game;
    search.keyboard = keyboard;
    if (!reinterpret_cast<int (*)(Byte*, unsigned, const char16_t*)>(0x002ae274)(
            game, 0, search.query)) {
        CloseSearchKeyboard();
        return false;
    }
    return true;
}

void PollSearchKeyboard() {
    if (!OwnsKeyboard()) {
        search.game = search.keyboard = nullptr;
        SetCatalogTitle(searchUnavailable[language]);
        return;
    }
    const int result = reinterpret_cast<int (*)(Byte*)>(0x002ae17c)(search.game);
    if (!result) return;
    char16_t text[queryLimit + 1]{};
    if (result == 1) {
        auto* output = reinterpret_cast<const char16_t* (*)(Byte*)>(0x002a8a68)(search.game);
        for (unsigned i = 0; i < queryLimit && output[i]; ++i) text[i] = output[i];
    }
    CloseSearchKeyboard();
    const bool empty = result == 1 && !FilterCatalog(text);
    catalog.lastTitle = nullptr;
    SetCatalogTitle(empty ? searchEmpty[language] : CatalogHeading());
    DrawCatalog();
}

void ExitSearch() {
    catalog.stage = search.savedStage;
    catalog.rank = search.savedRank;
    catalog.band = search.savedBand;
    catalog.part = search.savedPart;
    catalog.first = search.savedFirst;
    catalog.index = search.savedIndex;
    search = {};
    SetCatalogTitle(CatalogHeading());
    DrawCatalog();
}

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
    catalog.titleTransformX = At<float>(At<Byte*>(titleData, 0), 0);
    for (unsigned i = 0; i < 2; ++i)
        if (!sprite(catalog.cursor[i], catalogCursorKeys[i])) return false;

    auto bind = [&](Node& node, Word key) {
        node = Find(findText, group, key);
        return IsText(node);
    };
    if (!bind(catalog.rarity, catalogRarityKey) ||
        !bind(catalog.family, catalogFamilyKey) || !bind(catalog.confirm, catalogConfirmKey) ||
        !bind(catalog.guide, catalogGuideKeys[language]) || !bind(catalog.status, catalogStatusKey))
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
    SetCatalogTitle(rankTitle[language]);
    DrawCatalog();
    return true;
}

void CloseCatalog() {
    if (!catalog.active) return;
    CloseSearchKeyboard();
    search = {};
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
    for (unsigned row = 0; row < 6; ++row) DrawGridRow(row, nullptr, nullptr);
    for (unsigned i = 0; i < 100; ++i) {
        SetSpriteVisible({equipmentTitle.group, catalog.stockCells[i]}, catalog.stockCellVisible[i]);
    }
    for (unsigned i = 0; i < sizeof(stockGridKeys) / sizeof(Word); ++i) {
        if (auto* stock = catalog.stock[i]) SetGroupVisible(stock, catalog.stockVisible[i]);
    }
    SetText(equipmentTitle, weaponPage ? weaponTitle[language] : pageTitle[language]);
    catalog = {};
}

void UpdateCatalog(Byte* lobby) {
    const auto input = reinterpret_cast<bool (*)(Byte*, Word)>(pressed);
    HideGridGroups();
    if (search.game) {
        PollSearchKeyboard();
        return;
    }
    if (catalog.hunterView && (At<Word>(equipmentTitle.group, 0x44) & 0x400))
        SetGroupVisible(equipmentTitle.group, false);

    const auto stage = catalog.stage;
    const auto part = catalog.part;
    const auto& base = catalog.bases[part];
    const bool accept = input(lobby, 0x10);
    // The stock hunter view uses both B and START to restore its parent.
    // Our parent is the current catalog, which must also undo the trial.
    if (input(lobby, preview.donor ? backButton | showMenuButton : backButton)) {
        if (preview.donor) {
            SetHunterView(false);
            CancelPreview();
        } else if (search.count) {
            ExitSearch();
            return;
        } else if (catalog.stage == Stage::Rank) {
            CloseCatalog();
            return;
        } else {
            catalog.stage = catalog.stage == Stage::Parts ? Stage::Rarity : Stage::Rank;
        }
    } else if (preview.donor) {
        if (!accept) return;
        SetHunterView(false);
        auto* avatar = CurrentAvatar(base, ValidateBase(base));
        if (!Matches(preview, base, avatar)) {
            CancelPreview();
            DrawCatalog();
            SetCatalogTitle(CatalogHeading());
            DrawText(catalog.status, weaponPage ? needWeapon[language] : needEquipped[language]);
            return;
        }
        if (!Wardrobe::Commit(base, preview.donor)) {
            CancelPreview();
            DrawCatalog();
            SetCatalogTitle(saveFailed[language]);
            return;
        }
        applied[part] = preview;
        preview = {};
        SetCatalogTitle(appliedTitle[language]);
        DrawCatalog();
        return;
    } else if (!accept && input(lobby, 0x2000)) {  // Y in the native lobby action mask.
        SetCatalogTitle(OpenSearchKeyboard() ? searchTyping[language] : searchUnavailable[language]);
        return;
    } else if (catalog.stage != Stage::Parts) {
        if (accept) {
            catalog.stage = catalog.stage == Stage::Rank ? Stage::Rarity : Stage::Parts;
        } else {
            const auto direction = reinterpret_cast<Word (*)(Byte*)>(directionInput)(lobby) & 15;
            const bool left = direction == 4, right = direction == 8;
            if (left == right) return;
            if (catalog.stage == Stage::Rank) {
                if ((left && !catalog.rank) || (right && catalog.rank == relicTab)) return;
                catalog.rank = left ? catalog.rank - 1 : catalog.rank + 1;
                catalog.band = firstBand[catalog.rank];
            } else {
                const auto end = weaponPage && catalog.rank == relicTab
                    ? CatalogWeapon().endBand : firstBand[catalog.rank + 1];
                if ((left && catalog.band == firstBand[catalog.rank]) || (right && catalog.band + 1 == end)) return;
                catalog.band = left ? catalog.band - 1 : catalog.band + 1;
            }
            catalog.index = catalog.first = catalog.offsets[catalog.band];
        }
    } else if (accept || input(lobby, clearAppearanceButton)) {
        auto* record = ValidateBase(base);
        auto* avatar = CurrentAvatar(base, record);
        if (!avatar) {
            DrawText(catalog.status, weaponPage ? needWeapon[language] : needEquipped[language]);
            return;
        }
        if (!accept) {
            if (Matches(applied[part], base, avatar)) {
                if (!Wardrobe::Commit(base, 0)) {
                    SetCatalogTitle(saveFailed[language]);
                    return;
                }
                applied[part] = {};
                RefreshAvatar(avatar, record);
                SetCatalogTitle(clearedTitle[language]);
            }
            DrawCatalog();
            return;
        }
        const auto donor = weaponPage ? WeaponAt(catalog.index).id : ArmorAt(catalog.index).ids[part];
        if (!donor) {
            DrawText(catalog.status, noPiece[language]);
            return;
        }
        if (!weaponPage && !CanWear(part, donor, At<Byte*>(avatar, avatarParameters)[0x34] & 1)) {
            DrawText(catalog.status, incompatible[language]);
            return;
        }
        preview = {base, avatar, donor, At<Byte*>(avatar, avatarParameters)};
        RefreshAvatar(avatar, record);
        SetCatalogTitle(previewTitle[language]);
        SetHunterView(true);
        return;
    } else {
        const auto first = catalog.first;
        const auto direction = reinterpret_cast<Word (*)(Byte*)>(directionInput)(lobby) & 15;
        if (direction == 4 && !weaponPage && part > 0) --catalog.part;
        else if (direction == 8 && part < 4) ++catalog.part;
        else if (direction == 1 && catalog.index > (search.count ? 0u : catalog.offsets[catalog.band])) {
            if (--catalog.index < catalog.first) --catalog.first;
        } else if (direction == 2 && catalog.index + 1 < VisibleEnd()) {
            if (++catalog.index == catalog.first + 6) ++catalog.first;
        } else return;
        // Restore any transient apply/clear or failure title. Only a scroll
        // changes the six underlying rows during ordinary grid navigation.
        SetCatalogTitle(CatalogHeading());
        if (search.count && part == catalog.part) {
            const auto previous = catalog.band;
            SelectResultBand();
            if (catalog.band != previous) DrawBand();
        }
        if (first == catalog.first) DrawSelection();
        else DrawRows(first);
        return;
    }
    SetCatalogTitle(CatalogHeading());
    if (stage != catalog.stage) {
        // A/B between rank, rarity and parts preserves the current band.
        DrawGuides();
        DrawSelection();
    } else {
        DrawCatalog();
    }
}

void Open(Word address, Byte* lobby, Byte* menu) {
    reinterpret_cast<void (*)(Byte*, Byte*)>(address)(lobby, menu);
}
}

extern "C" {
bool transmogEnabled = false;
}

#ifdef TRANSMOG_UNIFIED
static bool TransmogActive() {
    return __atomic_load_n(&transmogEnabled, __ATOMIC_ACQUIRE);
}

// The game carries the cursor and row count across a native Back transition.
static void RestoreRowCount(Byte* menu) {
    if (menu[6] == appearanceCategory && menu[9] == 1 && menu[0xb] == 8) {
        menu[0xb] = 5;
        menu[7] = menu[7] >= customRows ? menu[7] - customRows : 0;
    }
}
#endif

// Only touch the visual scratch record on the title and local guild-card paths.
// Saved hunter blocks, guild cards and the equipment box remain read-only.
extern "C" void TransmogSlotPreview(unsigned slot, Byte* block, Byte* mannequin) {
    HunterEdit::OnTitle();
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

extern "C" void TransmogLocalAvatar(Byte* avatar, Byte* snapshot, unsigned caller, Byte* card) {
    if (!Wardrobe::Enabled() || !avatar || !snapshot) return;
    auto* game = *reinterpret_cast<Byte**>(0x00f976b8u);
    if (!game) return;
    // 0xA2B3AC resolves the local card. 0x9A357C builds a disposable copy
    // shared by the card pose and its equipment queues. Never edit the card.
    if (caller == 0x009e50b8 && snapshot == reinterpret_cast<Byte*>(0x0107db60u)) {
        auto* character = *reinterpret_cast<Byte**>(characterOwner);
        const unsigned slot = game[0xa4];
        if (character && slot < Wardrobe::slots && At<Word>(character, 0x50) == slot &&
            card == character + 0x85a5c + 0x1200 * slot)
            TransmogSlotPreview(slot, character + 0x58, snapshot);
        return;
    }
    if (caller == 0x00b130a0 && snapshot == game + 0xa8) {
        Wardrobe::Restore(avatar);
    } else if (caller == 0x00647858 && game[0x2f] < 4 &&
               snapshot == reinterpret_cast<Byte*>(0x0107cab4u + 0xA6C + 0x190 * game[0x2f])) {
        Wardrobe::Restore(avatar);
    }
}

// The native equipment preset finishes copying the real slots before it
// queues avatar models. Rebind the six choices here, including empty slots.
extern "C" void TransmogPreset(Byte* character, Byte* block, Byte* avatar) {
    if (!Wardrobe::Enabled() || !character || !avatar ||
        character != *reinterpret_cast<Byte**>(characterOwner) || block != character + 0x58)
        return;
    auto* game = *reinterpret_cast<Byte**>(0x00f976b8u);
    if (!game || game[0xa4] >= Wardrobe::slots || game[0xa4] != At<Word>(character, 0x50)) return;
    Wardrobe::Restore(avatar);
}

// The native pigment UI and the material code read the active avatar copy,
// independently of the model queue. Keep the real item and its RGB565 intact.
// Only project definition reads for the exact local actor and current piece.
static bool ActivePigment(const Appearance& binding, unsigned sex) {
    return Wardrobe::CheckActive<true>(binding, nullptr, sex);
}

template<bool modelTest>
static inline __attribute__((always_inline))
const Byte* PigmentDefinition(Byte* record, const Byte* original) {
    if (!Wardrobe::Enabled() || !record) return original;
    const unsigned kind = record[0];
    if (kind < 1 || kind > 5) return original;
    const unsigned part = kind == 5 ? 0 : kind;
    const unsigned offset = 0x70 + 28 * (kind - 1);
    const auto& binding = preview.donor && preview.base.part == part &&
        preview.params && preview.params + offset == record ? preview : applied[part];
    const unsigned id = binding.donor;
    if (!id || id >= armorCounts[part]) return original;
    const auto* donor = reinterpret_cast<const Byte*>(armorTables[part] + 40 * id);
    // The model caller only tests for zero. If both models are present for
    // both sexes, no selection can change that answer, even during preview.
    if (modelTest && Wardrobe::Half(original, 0) && Wardrobe::Half(original, 2) &&
        Wardrobe::Half(donor, 0) && Wardrobe::Half(donor, 2)) return original;
    // The default-color callers consume only this palette index. The swatch
    // call has no original definition and must still resolve the real color.
    if (!modelTest && original && original[0x13] == donor[0x13]) return original;
    if (!binding.params || binding.params + offset != record ||
        binding.base.kind != kind || Wardrobe::Half(record, 2) != binding.base.id)
        return original;
    const unsigned sex = binding.params[0x34] & 1;
    if (!(donor[4] & (1u << sex))) return original;
    if (modelTest && !!Wardrobe::Half(original, 2 * sex) == !!Wardrobe::Half(donor, 2 * sex))
        return original;
    return ActivePigment(binding, sex) ? donor : original;
}

extern "C" const Byte* TransmogPigmentModel(const Byte* original, Byte* record, Word caller) {
    if (caller != 0x00af16d0 && caller != 0x00af3774) return original;
    return PigmentDefinition<true>(record, original);
}

extern "C" const Byte* TransmogPigmentTable(const Byte* original, Byte* record, Word caller) {
    switch (caller) {
        case 0x00af17d8: case 0x00af3830:
        case 0x00b2ed74: case 0x00b2ef14: case 0x00b2efb4:
            return PigmentDefinition<false>(record, original);
        default: return original;  // Includes both native dye writers.
    }
}

extern "C" unsigned TransmogPigmentSwatch(unsigned color, Byte* record, Word caller) {
    switch (caller) {
        case 0x0022b238: case 0x00a8ef4c: case 0x00a8f01c: case 0x00a8f108: break;
        default: return color;
    }
    // Custom and cycling modes retain the game's own color and mode.
    if (record[0x13] & 0xe0) return color;
    const auto* donor = PigmentDefinition<false>(record, nullptr);
    if (!donor) return color;
    const auto* rgb = reinterpret_cast<const Byte*>(0x00f38098u + 3 * donor[0x13]);
    return ((rgb[0] >> 3) << 11) | ((rgb[1] >> 2) << 5) | (rgb[2] >> 3);
}

// Bits 5..9 distinguish all eight native return addresses. Compare the full
// address as well so callers sharing a bucket cannot enter the selector.
static constexpr Word fieldArmorSites[32] = {
    0x00baac18, 0x00baa430, 0, 0, 0x00baac98, 0, 0, 0,
    0, 0, 0, 0, 0x00baa59c, 0, 0x00ae25d0, 0,
    0, 0, 0, 0, 0, 0, 0x00baaad4, 0x00ae26e4,
    0, 0, 0, 0, 0x00baab9c, 0, 0, 0,
};

// Only visual queries into the local field snapshot can receive a substitute.
// The original resolver runs normally on a separate record.
extern "C" Byte* TransmogFieldArmor(Byte* record, unsigned caller) {
    if (!record || !Wardrobe::Enabled()) return record;
    if (!caller || fieldArmorSites[(caller >> 5) & 31] != caller) return record;
    const unsigned kind = record[0];
    if (kind < 1 || kind > 5) return record;
    const unsigned part = kind == 5 ? 0 : kind;
    const auto donor = Wardrobe::FieldAppearance<false>(record, kind, part);
    if (!donor) return record;
    auto* visual = Wardrobe::fieldModels[part];
    Wardrobe::VisualRecord(visual, record, donor, true);
    return visual;
}

extern "C" Word TransmogAvatarModel(Byte* context, Byte* equipped, Word sex, Word defaults, Byte* avatar) {
    const auto getModel = reinterpret_cast<Word (*)(Byte*, Byte*, Word, Word)>(stockModel);
#ifdef TRANSMOG_UNIFIED
    if (!TransmogActive()) return getModel(context, equipped, sex, defaults);
#endif
    const unsigned part = Column(equipped[0]);
    if (part >= 5) return getModel(context, equipped, sex, defaults);
    const auto& binding = preview.donor && preview.avatar == avatar && preview.base.part == part
        ? preview : applied[part];
    if (binding.avatar != avatar || !CanWear(part, binding.donor, sex) ||
        At<std::uint16_t>(equipped, 2) != binding.base.id || !Wardrobe::Active(binding))
        return getModel(context, equipped, sex, defaults);

    alignas(4) Byte donor[28];
    Wardrobe::VisualRecord(donor, equipped, binding.donor, true);
    return getModel(context, donor, sex, defaults);
}

// Only the local avatar's pending and active model reads are redirected.
// The box, the two avatar records, and all inventory/stat lookups stay native.
extern "C" unsigned TransmogWeaponModel(Byte* record, unsigned caller) {
    if (!record || !Wardrobe::Enabled()) return 0;
    if (caller == 0x00ae2608 || caller == 0x00ae271c || caller == 0x00baa7f4 || caller == 0x00baa44c)
        return Wardrobe::FieldAppearance<true>(record, record[0], weaponPart);
    if (caller != 0x00648048 && caller != 0x006495b8 && caller != 0x00649660 && caller != 0x002d1fec)
        return 0;
    const auto& binding = preview.donor && preview.base.part == weaponPart ? preview : applied[weaponPart];
    const auto kind = binding.base.kind;
    if (!binding.donor || !binding.params || kind < 7 || kind > 20 ||
        record != binding.params + (caller == 0x002d1fec ? 0x1c0 : 0x1dc) ||
        record[0] != kind || At<std::uint16_t>(record, 2) != binding.base.id || !Wardrobe::Active(binding))
        return 0;
    return WeaponModel(kind, binding.donor);
}

// The first close resets both fields in TransmogClock. The hook can skip
// later closed dispatches while the page and its elapsed time are zero.
extern "C" {
unsigned TransmogDisplayPage = 0;
}
namespace {
constexpr Word baseColor = 0xff0032beu;
constexpr Word donorColor = 0xffff466eu;
constexpr unsigned statusPage = 9, detailsPage = 10;
float displayTime = 0;

bool DisplayEnabled() {
    return __atomic_load_n(&transmogEnabled, __ATOMIC_ACQUIRE);
}

Byte* MenuOwner() {
    return reinterpret_cast<Byte*>(0x0106c224u);
}

unsigned RowPart(unsigned row) {
    return row ? row - 1 : weaponPart;
}

unsigned ActiveOffset(unsigned part) {
    return part == weaponPart ? 0x1c0 : 0x70 + 28 * (partTypes[part] - 1);
}

// An active record belongs to one avatar. Never match a remote player, a saved
// set, or a preview by definition ID alone.
const Appearance* ActiveBinding(unsigned part, Byte* record, Wardrobe::DetailsPass* pass = nullptr) {
    const auto& binding = applied[part];
    if (!binding.donor || !binding.params || !binding.avatar ||
        record != binding.params + ActiveOffset(part) || record[0] != binding.base.kind ||
        At<std::uint16_t>(record, 2) != binding.base.id) return nullptr;
    const bool valid = pass ? Wardrobe::CheckActive(binding, pass) : Wardrobe::Active(binding);
    return valid ? &binding : nullptr;
}

bool BoxBinding(Byte* record) {
    if (!record || !DisplayEnabled()) return false;
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!character) return false;
    const Word offset = reinterpret_cast<Word>(record) - reinterpret_cast<Word>(character + 0x1796);
    // Exact on valid 28-byte starts. The round trip rejects every interior
    // or foreign address without a per-icon call to the ARM division helper.
    constexpr Word stride = sizeof(Wardrobe::Item::original);
    constexpr Word reciprocal = (65536u + stride - 1) / stride;
    static_assert((stride * reciprocal - 65536u) * Wardrobe::maxItems < 65536u,
                  "Exact slot at every valid equipment address");
    const Word slot = (offset * reciprocal) >> 16;
    if (slot >= Wardrobe::maxItems || slot * stride != offset) return false;
    const auto save = At<Word>(character, 0x50);
    if (save < Wardrobe::slots) {
        const auto& cached = Wardrobe::profiles[save];
        if (cached.loaded && Wardrobe::SameHunter(cached.data, character + 0x58))
            return cached.data.items[slot].donor && slot < Capacity(character) &&
                   Wardrobe::Lookup(cached, slot, record, character[0x70] & 1);
    }
    if (slot >= Capacity(character)) return false;
    if (auto* profile = Wardrobe::Current(character))
        return Wardrobe::Lookup(*profile, slot, record, character[0x70] & 1) != 0;
    const auto& binding = applied[Column(record[0])];
    if (!binding.donor || !binding.base.character ||
        record != binding.base.character + 0x1796 + binding.base.slot * 28 ||
        ValidateBase(binding.base, false) != record) return false;
    return true;
}

void Gradient(Byte* vertices, bool dim = false) {
    const Word first = dim ? 0xff660000u : 0xffff0000u;
    const Word last = dim ? 0xff006666u : 0xff00ffffu;
    At<Word>(vertices, 0) = At<Word>(vertices, 4) = first;
    At<Word>(vertices, 8) = At<Word>(vertices, 12) = last;
}

// The header and caption reuse one text widget. Restore the original color
// before the stock name writer consumes it for the next ordinary item.
struct SavedTint {
    Byte* data;
    Word original;
};
SavedTint headerTint{}, captionTint{};

void TintWidget(Node& name, SavedTint& saved, Word color) {
    if ((!color && !saved.data) || !IsText(name)) return;
    auto* data = At<Byte*>(name.entry, 8);
    Word& tint = At<Word>(data, 0x38);
    const bool owned = saved.data == data && (tint == baseColor || tint == donorColor);
    if (color) {
        if (!owned) saved = {data, tint};
        tint = color;
    } else {
        if (owned) tint = saved.original;
        saved = {};
    }
}

void PaintIcon(Node icon) {
    if (!icon) return;
    auto* sprite = At<Byte*>(icon.entry, 8);
    if (!sprite) return;
    Gradient(sprite + 0x40);
    Refresh(icon, icon.entry);
}

// Both list painters have already written the stock text and reset its color.
void PaintRow(Node& name, Node icon, const Appearance& binding) {
    if (!IsText(name)) return;
    PaintIcon(icon);
    const bool donor = displayTime >= 180.0f;
    At<Word>(At<Byte*>(name.entry, 8), 0x38) = donor ? donorColor : baseColor;
    const auto writer = binding.base.part == weaponPart ? 0x00595900u : 0x00595210u;
    reinterpret_cast<void (*)(Node*, Word, Word)>(writer)(
        &name, binding.base.kind, donor ? binding.donor : binding.base.id);
    Refresh(name, At<Byte*>(name.entry, 0x14));
}
}  // namespace

// Equipment Sets uses a separate dispatch from START. Its native subcommands
// all publish the same seven-row view. An empty slot is owned by the game.
namespace {
struct PresetClock {
    Byte* owner;
    Byte* preset;
    unsigned mode;
    float ticks;
};
PresetClock setView{};
}

extern "C" void TransmogSetRows(Byte* view, Byte* preset) {
    auto* ui = reinterpret_cast<Byte*>(0x1068f1cu);
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!DisplayEnabled() || !view || !character || !preset || !ui[0x458] ||
        view[2] >= 4 || view[3] >= 8 || view[4] >= 5 || At<Word>(view, 0x40) > 8) {
        setView = {};
        return;
    }
    auto* block = character + 0x58;
    const unsigned index = view[3] + 8u * view[4];
    if (preset != block + 0x12602 + index * 0x56) {
        setView = {};
        return;
    }
    // Action 2 is the stock row draw. Respect the final show/hide in this
    // dispatch. Other actions update help, set names and page controls only.
    bool redraw = false;
    for (unsigned i = 0; i < At<Word>(view, 0x40); ++i) {
        const Byte op = view[0x18 + i];
        if (op == 1 || op == 2) {
            redraw = op == 2 && At<Word>(view, 0x20 + 4 * i) != 0;
            if (!redraw) setView = {};
        }
    }
    if (setView.owner != character || setView.preset != preset || setView.mode != view[2]) {
        setView = {};
        if (!redraw) return;
        setView = {character, preset, view[2], 0.0f};
    }
    const bool oldPhase = setView.ticks >= 180.0f;
    auto* clock = *reinterpret_cast<Byte**>(0x1037bbcu);
    if (clock) {
        const float step = At<float>(clock, 0x5c);
        if (step > 0) setView.ticks += step;
        if (setView.ticks >= 240.0f) setView.ticks = 0;
    }
    const bool donor = setView.ticks >= 180.0f;
    if (!redraw && donor == oldPhase) return;
    const auto* profile = Wardrobe::Current(character);
    if (!profile) return;
    const auto capacity = Capacity(character);
    // Use the same bounded, depth-first seven-cell collector as the native
    // status painter. Resolve live cells only for a redraw or a phase change.
    struct IconRows {
        Byte* entries[7];
        Word count;
    } icons{};
    static_assert(sizeof(IconRows) == 0x20, "Unexpected native icon row layout");
    const auto iconList = At<Node>(ui, 0x328);
    if (iconList) {
        auto* first = At<Byte*>(iconList.entry, 0x20);
        if (first)
            reinterpret_cast<void (*)(IconRows*, Byte*)>(0xdc5420u)(&icons, first);
    }
    // The game stores chest through legs before head. The visual order is
    // weapon, head, chest, arms, waist, legs. Keep the talisman untouched.
    for (unsigned row = 0; row < 6; ++row) {
        const unsigned part = RowPart(row);
        const unsigned field = row ? partTypes[part] : 0;
        const unsigned slot = At<std::uint16_t>(preset, 2 * field);
        if (slot >= capacity || slot >= Wardrobe::maxItems) continue;
        auto* original = block + 0x173e + slot * 28;
        const Byte kind = original[0];
        if (row ? kind != field : (kind < 7 || kind > 20)) continue;
        const auto id = At<std::uint16_t>(original, 2);
        if (!id) continue;
        const auto look = Wardrobe::Lookup(*profile, slot, original, block[0x18] & 1);
        if (!look) continue;
        if (icons.count == 7) PaintIcon({iconList.group, icons.entries[row]});
        auto& name = At<Node>(ui, 0x20 + 8 * (43 + row));
        if (!IsText(name)) continue;
        At<Word>(At<Byte*>(name.entry, 8), 0x38) = donor ? donorColor : baseColor;
        const auto writer = row ? 0x595210u : 0x595900u;
        reinterpret_cast<void (*)(Node*, Word, Word)>(writer)(&name, kind, donor ? look : id);
        Refresh(name, At<Byte*>(name.entry, 0x14));
    }
}

// One advance per menu dispatch, independent of the number of rows and of
// cursor movement. Use the same floating step as ui033 at 0x26C420.
extern "C" void TransmogClock(Byte* owner) {
    const unsigned page = DisplayEnabled() && owner == MenuOwner() && owner[0] == 1 ? owner[0xa] : 0;
    if (page != TransmogDisplayPage || (page != statusPage && page != detailsPage)) {
        TransmogDisplayPage = page;
        displayTime = 0;
        return;
    }
    auto* clock = *reinterpret_cast<Byte**>(0x01037bbcu);
    if (!clock) return;
    const float step = At<float>(clock, 0x5c);
    if (step > 0) displayTime += step;
    if (displayTime >= 240.0f) displayTime = 0;
}

// The native stats dispatch still receives the original record in R5.
extern "C" void TransmogDetails(Byte* owner, Byte* params) {
    if (!DisplayEnabled() || owner != MenuOwner() || !params || owner[0xa] != detailsPage) return;
    auto* avatar = At<Byte*>(owner, 0x1d0);
    auto* ui = reinterpret_cast<Byte*>(0x01068dd8u);
    if (!avatar || At<Byte*>(avatar, avatarParameters) != params || !ui[0x140]) return;
    auto iconList = At<Node>(ui, 0xd0);
    if (!iconList) return;
    auto* cell = At<Byte*>(iconList.entry, 0x20);
    Wardrobe::DetailsPass pass{};
    for (unsigned row = 0; row < 6 && cell; ++row, cell = At<Byte*>(cell, 0x14)) {
        const unsigned part = RowPart(row);
        auto* binding = ActiveBinding(part, params + ActiveOffset(part), &pass);
        if (binding && binding->avatar == avatar)
            PaintRow(At<Node>(ui, 0x30 + 8 * row), {iconList.group, cell}, *binding);
    }
}

extern "C" void TransmogStatus(Byte* ui, unsigned row, Byte* record, Node* icon) {
    if (!DisplayEnabled() || TransmogDisplayPage != statusPage || row >= 6 ||
        ui != reinterpret_cast<Byte*>(0x01068f1cu) || !ui[0x458]) return;
    if (auto* binding = ActiveBinding(RowPart(row), record))
        PaintRow(At<Node>(ui, 0x20 + 8 * (43 + row)), *icon, *binding);
}

extern "C" Word TransmogHeader(unsigned panel, Byte* record, Node* name) {
    auto* ui = reinterpret_cast<Byte*>(0x01066a00u);
    if (panel || name != &At<Node>(ui, 0x78)) return 0;
    const Appearance* binding = nullptr;
    if (DisplayEnabled() && TransmogDisplayPage == detailsPage && record) {
        binding = ActiveBinding(Column(record[0]), record);
        if (binding && binding->avatar != At<Byte*>(MenuOwner(), 0x1d0)) binding = nullptr;
    }
    const bool donor = binding && displayTime >= 180.0f;
    TintWidget(*name, headerTint, binding ? (donor ? donorColor : baseColor) : 0);
    if (binding) PaintIcon(At<Node>(ui, 0xd70));
    return donor ? binding->donor : 0;
}

extern "C" void TransmogBoxIcon(Byte* record, Byte* icon, Word original) {
    if (!icon || !BoxBinding(record)) return;
    const Word current = At<Word>(icon, 0x30);
    if (current == original) {
        Gradient(icon + 0x30);
        return;
    }
    // MH4G dims each channel by 100/256. Recognize that exact output and
    // preserve unrelated effects. The native E layer has a different sprite.
    const Word dim = (original & 0xff000000u) |
        (((original & 255) * 100) >> 8) |
        ((((original >> 8) & 255) * 100) & 0xff00u) |
        ((((original >> 16) & 255) * 100) & 0xff00u) << 8;
    if (current == dim) Gradient(icon + 0x30, true);
}

extern "C" void TransmogBoxName(Byte* record, Byte* ui) {
    if (At<std::uint16_t>(ui, 0xb4) & 6)
        TintWidget(At<Node>(ui, 0x2c), captionTint, BoxBinding(record) ? baseColor : 0);
}

extern "C" void StartHallHunterCamera(Byte* camera, Byte* local);

// The home initializer dereferences the ui445 groups and transforms immediately.
// Resolve its own tables before changing a compact box's lifetime or input mode.
// The home and title scenes own ui415. Use a separate group namespace in
// the lobby so unloading the house cannot invalidate a hall layout.
// Append only to a hall's scene list. The game releases this range before
// it loads house ui415. The shared lobby end and all house rows stay stock.
extern "C" unsigned RegisterHallPalette(Byte* mgr, unsigned first, unsigned row) {
    if (row != 0xf98bb4u && row != 0xf98c0cu && row != 0xf98c1cu && row != 0xf98c24u) return first;
    if (!Wardrobe::Enabled() || !mgr ||
        mgr != *reinterpret_cast<Byte**>(0x1037ea0u)) return first;
    auto* unit = At<Byte*>(mgr,0x100);
    if (!unit || LayoutGroup(0xc7e9b03fu)) return first;
    auto fits = [unit](unsigned field, unsigned count) {
        unsigned limit = At<Word>(unit,field), used = At<Word>(unit,field+4);
        return used <= limit && limit-used >= count;
    };
    if (!fits(0x6c,10) || !fits(0x80,726) || !fits(0x94,431) || !fits(0xbc,181) ||
        !fits(0xd0,57) || !fits(0xe4,57) || first > 0xfff5u ||
        first+10 > At<Word>(unit,0x160)) return first;
    auto** table = At<Byte**>(unit,0x154);
    if (!table) return first;
    for (unsigned i=0; i<10; ++i) if (table[first+i]) return first;
    const char* path = "lyt\\lobby\\tm415";
    auto* owner = *reinterpret_cast<Byte**>(0x1037c58u);
    if (!owner || !At<Byte*>(owner,0)) return first;
    using Acquire = Byte* (*)(Byte*, Word, const char*, unsigned);
    auto acquire = At<Acquire>(At<Byte*>(owner,0),0x38);
    if (!acquire) return first;
    auto* resource = acquire(owner,0x10c7fe8u,path,1);
    if (!resource) return first;
    auto* layout = At<Byte*>(resource,0x64);
    if (layout && At<Word>(layout,8)==10 && At<Word>(layout,0x10)==181 &&
        At<Word>(layout,0x14)==431 && At<Word>(layout,0x1c)==57 && At<Word>(layout,0x20)==57) {
        using Register = unsigned (*)(Byte*, unsigned, unsigned, Byte*);
        // ui415 uses the bottom screen (1) in the original home list.
        first += reinterpret_cast<Register>(0xbf52d8u)(mgr,1,first,resource);
    }
    reinterpret_cast<void (*)(Byte*)>(0xbc8848u)(resource);
    return first;
}

extern "C" const Word* HallPaletteGroups(Byte* panel) {
    const auto* stock = reinterpret_cast<const Word*>(0xde0818u);
    static constexpr Word linked[] = {
        0xc7e9b03fu, 0x10001u, 0x41b00000u,
        0xb38ebd8eu, 0xa010001u, 0x41b00000u,
        0xc4898d18u, 0xa010001u, 0x41b00000u,
        0x2dea282du, 0xa010001u, 0x41b00000u,
        0xcf929b68u, 0xa010001u, 0x41b00000u,
        0xb5727913u, 0xa010001u, 0x41b00000u,
        0x427b2944u, 0xa010001u, 0x41b00000u,
        0x83a532e6u, 0xa010001u, 0x41b00000u,
        0x91a53d36u, 0xa010001u, 0x41b00000u,
        0x237e79d1u, 0xa010001u, 0x41b00000u
    };
    // The lobby appearance controller supplies mode 1 at panel - 0x64.
    // Creation modes 0/2 must never borrow the lobby's color controls.
    if (!Wardrobe::Enabled() || !panel || panel[-0x64] != 1 || LayoutGroup(stock[0])) return stock;
    for (unsigned i = 0; i < 10; ++i) {
        auto* group = LayoutGroup(linked[3*i]);
        if (!group || At<Word>(group, 0) != linked[3*i]) return stock;
    }
    return linked;
}

static bool HallControlsReady() {
    const auto* groups = reinterpret_cast<const Word*>(0x00de2298u);
    const auto* controls = reinterpret_cast<const Word*>(0x00de22c8u);
    auto* manager = *reinterpret_cast<Byte**>(layoutManager);
    auto* unit = manager ? At<Byte*>(manager, 0x100) : nullptr;
    if (!unit) return false;
    // ui445 registers its groups together. Verify each key before accepting
    // the adjacent slot, and keep the normal lookup for reordered layouts.
    const Word lookup[2] = {groups[0], 0};
    const auto first = reinterpret_cast<Word (*)(Byte*, const Word*)>(layoutGroupIndex)(unit, lookup);
    if (first == 0xffffffffu) return false;
    Byte* panel[4];
    for (unsigned i = 0; i < 4; ++i) {
        const Word key = groups[i * 3];
        auto* nearby = reinterpret_cast<Byte* (*)(Byte*, Word)>(layoutGroupAt)(unit, first + i);
        panel[i] = nearby && At<Word>(nearby, 0) == key ? nearby : LayoutGroup(key);
        if (!panel[i]) return false;
    }
    for (unsigned i = 0; i < 8; ++i) {
        const auto group = controls[i * 2 + 1] & 0xffffu;
        if (group >= 4) return false;
        auto node = Find(i < 5 ? findTransform : 0x00acec80u, panel[group], controls[i * 2]);
        if (!node || !At<Byte*>(node.entry, 8)) return false;
    }
    return true;
}

static void EnableHallPreview(Byte* menu, Byte* game) {
    if (!game || game[0x2f] >= 4 || menu[3]) return;
    auto* local = reinterpret_cast<Byte**>(0x0107dcf0u)[game[0x2f]];
    if (!local || local != At<Byte*>(menu, 0x10)) return;
    auto* params = At<Byte*>(local, avatarParameters);
    if (!params || params[0x33] != game[0x2f]) return;
    auto* camera = *reinterpret_cast<Byte**>(0x01037c1cu);
    auto* panel = menu + 0x1c30;
    if (!camera || !At<Byte*>(camera, 0xe0c) || camera[0x141a] || panel[0x50] ||
        !HallControlsReady()) return;

    // Complete the two operations skipped by 0x9D5C60 for a compact box.
    // The next native branch at 0xA2F934 sets up the appearance panel.
    reinterpret_cast<void (*)(Byte*)>(0x0058a820u)(panel);
    StartHallHunterCamera(camera, local);
    menu[0x1d54 + 6] = 0;  // Same help context as 0x575DC0(mode 0).
    // Keep full mode across subpage releases. Both stock box exit paths
    // use this byte to unwind the camera and ui445. The next box resets it.
    menu[2] = 0;
}

extern "C" void BindAppearance(Byte* menu) {
    if (appearance.menu == menu && menu && appearance.label.group == At<Byte*>(menu + appearanceLayout, 0x20)
        && menu[activePage] == appearanceState && menu[appearanceLayout + 0x104] == 1
        && At<float>(menu + appearanceLayout, 0xfc) == appearance.cursorOrigin + 54.0f) return;
    appearance = {};
#ifdef TRANSMOG_UNIFIED
    if (!TransmogActive()) {
        RestoreRowCount(menu);
        return;
    }
#else
    if (!transmogEnabled) return;
#endif
    auto* layout = menu + appearanceLayout;
    if (menu[activePage] != appearanceState || layout[0x104] != 1) return;
    auto* group = At<Byte*>(layout, 0x20);
    if (!group) return;

    auto label = Find(findText, group, rowLabelKeys[1]);
    const unsigned locale = IsText(label) ? 1 : 0;
    if (!locale) label = Find(findText, group, rowLabelKeys[0]);
    auto weaponLabel = Find(findText, group, weaponLabelKeys[locale]);
    auto editLabel = Find(findText, group, editLabelKeys[locale]);
    if (!IsText(label) || !IsText(weaponLabel) || !IsText(editLabel)) return;

    // Keep the stock labels fixed. Extend the frame and cursor range upward.
    const Word keys[] = {0xc62350e2u, 0xb1246074u, 0x702755efu};
    AppearanceBinding binding{menu, label, weaponLabel, editLabel, {}, {}, At<float>(layout, 0xfc)};
    for (unsigned i = 0; i < 6; ++i) {
        auto& background = binding.backgrounds[i];
        background = Find(findSprite, group, rowBackgroundKeys[i]);
        if (!background || !At<Byte*>(background.entry, 8)) return;
    }
    for (unsigned i = 0; i < 3; ++i) {
        auto& edge = binding.frame[i];
        edge = Find(findSprite, group, keys[i]);
        if (!edge || !At<Byte*>(edge.entry, 8) ||
            At<float>(At<Byte*>(edge.entry, 8), 0x24) != 96.0f) return;
    }
    language = locale;
    // Returning from a stock action restores its logical index. The item
    // box route already carries the eight-row physical index and needs no shift.
    if (menu[6] == appearanceCategory && menu[9] == 1 && menu[0xb] == 5 && menu[7] < 5) {
        menu[7] += customRows;
        menu[0xb] = 8;
    }
    At<float>(layout, 0xfc) = binding.cursorOrigin + 54.0f;
    for (auto edge : binding.frame) {
        At<float>(At<Byte*>(edge.entry, 8), 0x14) += 54.0f;
        At<float>(At<Byte*>(edge.entry, 8), 0x24) = 150.0f;
        Refresh(edge, edge.entry);
    }
    SetText(label, pageTitle[language]);
    SetTextVisible(label, true);
    SetText(weaponLabel, weaponTitle[language]);
    SetTextVisible(weaponLabel, true);
    const bool pending = HunterEdit::Pending(*reinterpret_cast<Byte**>(characterOwner));
    SetText(editLabel, pending ? editReady[language] : editTitle[language]);
    SetTextVisible(editLabel, true);
    for (auto background : binding.backgrounds) SetSpriteVisible(background, true);
    appearance = binding;
    // The compact lobby box has the same layout and dispatch with a four-row cap.
    if (menu[2] == 1 && menu[0xa] == 4) {
        auto* game = *reinterpret_cast<Byte**>(0x00f976b8u);
        if (game && game[0x2f]) {
            const unsigned player = game[0x2f];
            if (player >= 4) return;
            auto* local = reinterpret_cast<Byte**>(0x0107dcf0u)[player];
            if (!local) return;
            At<Byte*>(menu, 0x10) = local;
        }
        menu[0xa] = 7;
        EnableHallPreview(menu, game);
    }
    Wardrobe::Restore(At<Byte*>(menu, 0x10));
}

extern "C" Word HallBoxLayout(Byte* layout, Word mode) {
    auto* menu = appearance.menu;
    return mode == 2 && menu && menu[2] == 1 && menu[0xa] == 7 &&
           layout == menu + appearanceLayout && Wardrobe::Enabled() ? 1 : mode;
}

extern "C" void ReleaseAppearance(Byte* layout) {
    if (!appearance.menu || appearance.menu + appearanceLayout != layout) return;
    if (appearance.menu[2] == 1 && appearance.menu[0xa] == 7) {
        appearance.menu[0xa] = 4;
        if (appearance.menu[6] > 3 && !Wardrobe::Enabled()) {
            appearance.menu[6] = 0;
            appearance.menu[9] = 0;
        }
    }
    At<float>(layout, 0xfc) = appearance.cursorOrigin;
    for (auto edge : appearance.frame) {
        At<float>(At<Byte*>(edge.entry, 8), 0x14) -= 54.0f;
        At<float>(At<Byte*>(edge.entry, 8), 0x24) = 96.0f;
        Refresh(edge, edge.entry);
    }
    SetTextVisible(appearance.label, false);
    SetTextVisible(appearance.weaponLabel, false);
    SetTextVisible(appearance.editLabel, false);
    for (auto background : appearance.backgrounds) SetSpriteVisible(background, false);
    appearance = {};
}

extern "C" bool HasTransmogRow(Byte* menu) {
#ifdef TRANSMOG_UNIFIED
    if (menu && menu == appearance.menu && !TransmogActive()) {
        RestoreRowCount(menu);
        ReleaseAppearance(menu + appearanceLayout);
        return false;
    }
#endif
    return menu && menu == appearance.menu && menu[0] == appearanceState &&
           menu[6] == appearanceCategory && menu[activePage] == appearanceState;
}

// The native dye availability guard and help table both use zero-based
// stock indices. Translate only the owned eight-row menu, after cursor placement.
extern "C" bool ShiftAppearanceIndex(Byte* menu) {
    return menu && menu == appearance.menu && menu[6] == appearanceCategory && menu[9] == 1 &&
           menu[0xb] == 8 && menu[activePage] == appearanceState;
}

extern "C" unsigned ShowTransmogHelp(Byte* menu) {
    if (!ShiftAppearanceIndex(menu)) return 0;
    if (menu[7] >= customRows) return 2;

    // Mirror the game's choice of the active help box in 0x002916E8.
    if (menu[0x1d54] & 0x10) {
        auto* help = reinterpret_cast<Byte*>(0x0107bfb8u);
        for (unsigned slot = 0; slot < 2; ++slot) {
            auto* group = At<Byte*>(help, 0x10 + slot * 4);
            if (group && (At<Word>(group, 0x44) & 0x400)) {
                auto label = At<Node>(help, 0x40 + slot * 8);
                if (IsText(label)) {
                    const bool pending = HunterEdit::Pending(*reinterpret_cast<Byte**>(characterOwner));
                    SetText(label, menu[7] == 2 ? (pending ? editNext[language] : editHelp[language])
                                               : (menu[7] ? weaponTitle[language] : pageTitle[language]));
                }
                break;
            }
        }
    }
    return true;
}

extern "C" bool OpenTransmogPage(Byte* lobby, Byte* menu) {
#ifdef TRANSMOG_UNIFIED
    if (menu && menu == appearance.menu && menu[9] == 1 && menu[7] < customRows &&
        menu[6] == appearanceCategory && !TransmogActive()) {
        RestoreRowCount(menu);
        ReleaseAppearance(menu + appearanceLayout);
        return true;  // Consume this A rather than activating the first stock option.
    }
#endif
    if (!HasTransmogRow(menu) || !ShiftAppearanceIndex(menu)) return false;
    if (menu[7] >= customRows) {
        menu[0xb] = 5;
        menu[7] -= customRows;
        return false;
    }

    if (menu[7] == 2) {
        const auto status = HunterEdit::Toggle(*reinterpret_cast<Byte**>(characterOwner));
        using Status = HunterEdit::Status;
        SetText(appearance.editLabel, status == Status::Ready ? editReady[language] :
            status == Status::Blocked ? editBlocked[language] :
            status == Status::Invalid ? editWait[language] : editTitle[language]);
        ShowTransmogHelp(menu);
        return true;
    }
    const bool weapon = menu[7] == 1;
    Open(closeNativePage, lobby, menu);
    if (menu[activePage]) return true;
    Open(openEquipmentPage, lobby, menu);
    menu[1] = 0;
    if (menu[activePage] == equipmentPage) {
        menu[0] = equipmentState;
        auto* group = At<Byte*>(menu + equipmentLayout, 0);
        auto label = group ? Find(findText, group, 0xb461d7d9u) : Node{};
        if (IsText(label)) {
            auto original = Find(findText, group, 0x5037e321u);  // ui400_m_title00
            if (IsText(original)) {
                nativeTitle = original;
                auto* text = At<Byte*>(original.entry, 8);
                nativeTitleText = (At<Word>(text, 0x5c) & 0x10000000) != 0;
                nativeTitleSprite = (At<Word>(At<Byte*>(text, 0), 0x24) & 1) != 0;
                SetTextVisible(nativeTitle, false);
            }
            weaponPage = weapon;
            SetText(label, weaponPage ? weaponTitle[language] : pageTitle[language]);
            SetTextVisible(label, true);
            equipmentTitle = label;
            equipmentOwner = menu;
            equipmentLobby = lobby;
            return true;
        }
        Open(closeNativePage, lobby, menu);
    }
    menu[0] = appearanceState;
    Open(openAppearanceMenu, lobby, menu);
    return true;
}

extern "C" unsigned HandleTransmogEquipment(Byte* lobby, Byte* menu) {
    if (!menu || menu != equipmentOwner || lobby != equipmentLobby ||
        menu[0] != equipmentState || menu[activePage] != equipmentPage)
        return 0;

    if (nativeTitle) SetTextVisible(nativeTitle, false);
#ifdef TRANSMOG_UNIFIED
    if (!TransmogActive()) {
        const unsigned cancelled = preview.donor ? preview.base.part : 6;
        CloseCatalog();
        for (auto& binding : applied) {
            if (!binding.donor || binding.base.part == cancelled) continue;
            auto* record = ValidateBase(binding.base);
            auto* avatar = CurrentAvatar(binding.base, record);
            if (avatar && avatar == binding.avatar) RefreshAvatar(avatar, record);
        }
        RestoreRowCount(menu);
        return 3;
    }
#endif
    if (catalog.active) {
        // A, B and START are the only catalog actions in a trial. Keep the
        // native edge gate and forward all other frames to 0xA08A30 once.
        if (catalog.hunterView && preview.donor && menu[3] == 1 && !search.game &&
            !reinterpret_cast<bool (*)(Byte*, Word)>(pressed)(lobby, 0x10 | backButton | showMenuButton)) {
            HidePreviewGroups();
            if (At<Word>(equipmentTitle.group, 0x44) & 0x400)
                SetGroupVisible(equipmentTitle.group, false);
            return 0;
        }
        UpdateCatalog(lobby);
        return 2;
    }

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
        auto* record = character + 0x1796 + slot * 28;
        const Byte kind = record[0];
        const auto id = At<std::uint16_t>(record, 2);
        if (slot != EquippedSlot(character, weaponPart) || kind < 7 || kind > 20 ||
            !id || id >= weaponKinds[kind - 7].count) {
            SetText(equipmentTitle, needWeapon[language]);
            return true;
        }
        Base base{character, slot, id, kind, weaponPart};
        if (!CurrentAvatar(base, record)) {
            SetText(equipmentTitle, needWeapon[language]);
            return true;
        }
        catalog.bases[weaponPart] = base;
        catalog.part = weaponPart;
        catalog.offsets = weaponKinds[kind - 7].offsets;
        catalog.first = catalog.index = catalog.offsets[0];
        if (OpenCatalog()) return 2;
        catalog = {};
        SetText(equipmentTitle, failedTitle[language]);
        return true;
    }
    const auto part = Column(character[0x1796 + slot * 28]);
    if (part >= 5) return true;
    if (EquippedSlot(character, part) != slot) {
        SetText(equipmentTitle, needEquipped[language]);
        return true;
    }

    // Snapshot all five equipped records so horizontal selection can change
    // the target without ever borrowing the source part's slot or definition.
    for (unsigned col = 0; col < 5; ++col) {
        const unsigned equipped = EquippedSlot(character, col);
        if (equipped >= capacity) continue;
        auto* record = character + 0x1796 + equipped * 28;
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
        SetText(equipmentTitle, failedTitle[language]);
        return true;
    }
    catalog.sex = params[0x34] & 1;
    catalog.offsets = armorOffsets[catalog.sex];
    if (OpenCatalog()) return 2;
    // No visibility state has changed until all required nodes are bound.
    catalog = {};
    SetText(equipmentTitle, failedTitle[language]);
    return true;
}

extern "C" unsigned HandleCatalogInput(Byte* lobby, Byte* menu) {
    return catalog.active ? HandleTransmogEquipment(lobby, menu) : 0;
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
