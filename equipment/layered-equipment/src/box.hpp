#define REGION_TITLE 0x00126300u
#include <stdint.h>
#include "menu.cpp"
#include "transmog_file.hpp"
namespace std { using ::uint8_t; using ::uint16_t; using ::uint32_t; }
namespace Typography {
#include "metrics.inc"
static float Size(const char16_t* text, float nominal, float width) {
    if (width <= 2.f || nominal <= 0.f) return nominal;
    unsigned longest = 0, line = 0;
    for (unsigned i = 0; i < 47 && text[i]; ++i) {
        if (text[i] == u'\n') line = 0;
        else line += Glyph(text[i]);
        if (line > longest) longest = line;
    }
    const float need = longest * nominal * 1.08f;
    return need <= (width-2.f)*14.f ? nominal : (width-2.f)*14.f/(longest*1.08f);
}
}
#include "start.inc"
namespace {
using Byte = uint8_t;
using Word = uint32_t;
using Msg = Western::Message;
using Western::WesternLanguage;
using Western::WesternMessage;
using Western::WesternFilter;
using Western::WesternDonor;
using Western::WesternRow;
using Western::WesternPiece;
struct Band { unsigned count; unsigned grades[4]; Msg labels[4]; };
constexpr unsigned nameCapacity = 48;
bool weaponPage = false;
#include "definitions.inc"
#include "common.inc"
constexpr unsigned short armorSexPairs[][2] = {{60,61},{62,63},{80,81},{82,83},{84,85},{86,87},{128,129},{130,131},{136,137},{138,139},{140,141},{142,143},{144,145},{146,147},{156,157},{158,159},{245,165},{246,166},{167,168},{169,170},{181,182},{183,184},{221,222},{223,224},{225,226},{227,228},{233,234},{235,236},{248,247},{250,249},{251,252},{253,254},{325,326},{327,328},{331,332},{333,334},{335,336},{337,338},{385,386},{387,388},{428,429},{430,431},{438,439},{440,441},{457,458},{459,460},{477,533},{478,534},{493,495},{494,496},{497,498},{499,500},{620,621},{622,623},{642,643},{644,645},{650,658},{651,659},{708,710},{709,711},{718,720},{719,721},{762,763},{764,765},{792,793},{794,795},{796,812},{797,813},{832,833},{834,835},{862,863},{864,865},{866,882},{867,883},{886,887},{888,889},{914,915},{916,917},{964,965},{966,967}};
using CTRPluginFramework::StartMenu::transmogEnabled;
static unsigned WeaponModel(unsigned kind, unsigned donor) {
    if (kind < 7 || kind > 20 || !donor || donor >= weaponCounts[kind-7]) return 0;
    const unsigned stride = kind == 11 || kind == 12 || kind == 16 ? 40 : 24;
    return *reinterpret_cast<const uint16_t*>(weaponTables[kind-7]+donor*stride);
}

#include "wardrobe.hpp"
#include "hunter_edit.hpp"

extern "C" void TransmogSlotPreview(unsigned, Byte*, Byte*);
#include "visual.inc"

extern "C" void TransmogLocalAvatar(Byte* avatar, Byte* snapshot, unsigned caller, Byte* card) {
    if (!Wardrobe::Enabled() || !avatar || !snapshot) return;
    auto* game = *reinterpret_cast<Byte**>(0xfb6b7cu);
    if (!game) return;
    // The local card scene builds a disposable copy
    // shared by the card pose and its equipment queues. Never edit the card.
    if (caller == 0x9fbd98 && snapshot == reinterpret_cast<Byte*>(0x109e970u)) {
        auto* character = *reinterpret_cast<Byte**>(characterOwner);
        const unsigned slot = game[0xa4];
        if (character && slot < Wardrobe::slots && At<Word>(character, 0x50) == slot &&
            card == character + 0x85a60 + 0x1200 * slot)
            TransmogSlotPreview(slot, character + 0x5c, snapshot);
        return;
    }
    if (caller == 0xb2a2b8 && snapshot == game + 0xa8) {
        Wardrobe::Restore(avatar);
    } else if (caller == 0x65e3e0 && game[0x2f] < 4 &&
               snapshot == reinterpret_cast<Byte*>(0x109d8c4u + 0xA6C + 0x190 * game[0x2f])) {
        Wardrobe::Restore(avatar);
    }
}

// The native equipment preset finishes copying the real slots before it
// queues avatar models. Rebind the six choices here, including empty slots.
extern "C" void TransmogPreset(Byte* character, Byte* block, Byte* avatar) {
    if (!Wardrobe::Enabled() || !character || !avatar ||
        character != *reinterpret_cast<Byte**>(characterOwner) || block != character + 0x5c)
        return;
    auto* game = *reinterpret_cast<Byte**>(0xfb6b7cu);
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
    if (caller != 0xb088cc && caller != 0xb0a970) return original;
    return PigmentDefinition<true>(record, original);
}

extern "C" const Byte* TransmogPigmentTable(const Byte* original, Byte* record, Word caller) {
    switch (caller) {
        case 0xb089d4: case 0xb0aa2c:
        case 0xb46054: case 0xb461f4: case 0xb46294:
            return PigmentDefinition<false>(record, original);
        default: return original;  // Includes both native dye writers.
    }
}

extern "C" unsigned TransmogPigmentSwatch(unsigned color, Byte* record, Word caller) {
    switch (caller) {
        case 0x22c33c: case 0xaa6050: case 0xaa6120: case 0xaa620c: break;
        default: return color;
    }
    // Custom and cycling modes retain the game's own color and mode.
    if (record[0x13] & 0xe0) return color;
    const auto* donor = PigmentDefinition<false>(record, nullptr);
    if (!donor) return color;
    const auto* rgb = reinterpret_cast<const Byte*>(0xf57750u + 3 * donor[0x13]);
    return ((rgb[0] >> 3) << 11) | ((rgb[1] >> 2) << 5) | (rgb[2] >> 3);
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
    return reinterpret_cast<Byte*>(0x108b9bcu);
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
    const Word offset = reinterpret_cast<Word>(record) - reinterpret_cast<Word>(character + 0x179a);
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
        if (cached.loaded && Wardrobe::SameHunter(cached.data, character + 0x5c))
            return cached.data.items[slot].donor && slot < Capacity(character) &&
                   Wardrobe::Lookup(cached, slot, record, character[0x74] & 1);
    }
    if (slot >= Capacity(character)) return false;
    if (auto* profile = Wardrobe::Current(character))
        return Wardrobe::Lookup(*profile, slot, record, character[0x74] & 1) != 0;
    const auto& binding = applied[Column(record[0])];
    if (!binding.donor || !binding.base.character ||
        record != binding.base.character + 0x179a + binding.base.slot * 28 ||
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
    const auto writer = binding.base.part == weaponPart ? 0x5a97f4u : 0x5a909cu;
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
    auto* ui = reinterpret_cast<Byte*>(0x1088694u);
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!DisplayEnabled() || !view || !character || !preset || !ui[0x458] ||
        view[2] >= 4 || view[3] >= 8 || view[4] >= 5 || At<Word>(view, 0x40) > 8) {
        setView = {};
        return;
    }
    auto* block = character + 0x5c;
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
    auto* clock = *reinterpret_cast<Byte**>(0x1057194u);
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
            reinterpret_cast<void (*)(IconRows*, Byte*)>(0xde3e80u)(&icons, first);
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
        const auto writer = row ? 0x5a909cu : 0x5a97f4u;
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
    auto* clock = *reinterpret_cast<Byte**>(0x1057194u);
    if (!clock) return;
    const float step = At<float>(clock, 0x5c);
    if (step > 0) displayTime += step;
    if (displayTime >= 240.0f) displayTime = 0;
}

// The native stats dispatch still receives the original record in R5.
extern "C" void TransmogDetails(Byte* owner, Byte* params) {
    if (!DisplayEnabled() || owner != MenuOwner() || !params || owner[0xa] != detailsPage) return;
    auto* avatar = At<Byte*>(owner, 0x1d0);
    auto* ui = reinterpret_cast<Byte*>(0x1088550u);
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
        ui != reinterpret_cast<Byte*>(0x1088694u) || !ui[0x458]) return;
    if (auto* binding = ActiveBinding(RowPart(row), record))
        PaintRow(At<Node>(ui, 0x20 + 8 * (43 + row)), *icon, *binding);
}

extern "C" Word TransmogHeader(unsigned panel, Byte* record, Node* name) {
    auto* ui = reinterpret_cast<Byte*>(0x1086138u);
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

extern "C" Byte* TransmogFieldArmor(Byte* record, Word caller) {
    if (!record || !Wardrobe::Enabled()) return record;
    for (auto lr : fieldArmorCalls) {
        if (caller != lr) continue;
        unsigned kind = record[0];
        if (kind < 1 || kind > 5) break;
        unsigned part = Column(kind);
        unsigned donor = Wardrobe::FieldAppearance<false>(record,kind,part);
        if (!donor) break;
        auto* visual = Wardrobe::fieldModels[part];
        Wardrobe::VisualRecord(visual,record,donor,true);
        return visual;
    }
    return record;
}


// The native screen uses positive local X to the left. Keep a ten-unit
// gap between the name box and the nearest icon in every language.
void CenterCatalog() {
    const float width = Typography::nameWidths[language-1][weaponPage];
    const float left = (width + 10.f + (weaponPage ? 20.f : 132.f)) * .5f;
    AlignText(catalog.family, left, width);
    for (auto node : catalog.names) AlignText(node, left, width);
    for (unsigned c = weaponPage ? 4 : 0; c < 5; ++c) {
        const float x = left - width - 20.f - (weaponPage ? 0.f : 28.f*c);
        if (!weaponPage) AlignText(catalog.headers[c], x+13.5f, 27.f);
        for (unsigned i = 0; i < 6; ++i) {
            At<float>(At<Byte*>(catalog.cells[i][c].entry, 8), 0x10) = x;
            At<float>(At<Byte*>(catalog.icons[i][c].entry, 8), 0x10) = x;
        }
    }
}

const char16_t* Message(Msg id) { return WesternMessage(language, unsigned(id)); }
const char16_t* PageTitle() { return Message(weaponPage ? Msg::weaponTitle : Msg::pageTitle); }
// The grid shares its heading with L, the page counter and R.
static const char16_t* GridWarning() {
    static constexpr const char16_t* prompt[][2] = {
        {u"Equipped armor only", u"Equipped weapon only"},
        {u"Armure port\u00e9e requise", u"Arme \u00e9quip\u00e9e requise"},
        {u"Solo armadura en uso", u"Solo arma en uso"},
        {u"Nur angelegte R\u00fcstung", u"Nur angelegte Waffe"},
        {u"Solo armatura in uso", u"Solo arma in uso"}
    };
    if (language < 1 || language > 5) return PageTitle();
    return prompt[language-1][weaponPage ? 1 : 0];
}


bool BoundMenu(Byte* menu) {
    return menu && menu == appearance.menu && menu[activePage] == appearanceState &&
           menu[0] == appearanceState && menu[6] == appearanceCategory;
}
extern "C" bool HasTransmogRow(Byte* menu) { return BoundMenu(menu); }
extern "C" bool ShiftAppearanceIndex(Byte* menu) {
    return BoundMenu(menu) && menu[9] == 1 && menu[0xb] == 5 + customRows;
}

extern "C" void StartHallHunterCamera(Byte* camera, Byte* local);

// The home initializer dereferences the ui445 groups and transforms immediately.
// Resolve its own tables before changing a compact box's lifetime or input mode.
// The home and title scenes own ui415. Use a separate group namespace in
// the lobby so unloading the house cannot invalidate a hall layout.
// Append only to a hall's scene list. The game releases this range before
// it loads house ui415. The shared lobby end and all house rows stay stock.
extern "C" unsigned RegisterHallPalette(Byte* mgr, unsigned first, unsigned row) {
    if (row != 0xfb8090u && row != 0xfb80e8u && row != 0xfb80f8u && row != 0xfb8100u) return first;
    if (!Wardrobe::Enabled() || !mgr ||
        mgr != *reinterpret_cast<Byte**>(0x1057534u)) return first;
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
    static constexpr const char* files[] = { "eng\\lyt\\lobby\\tm415", "fre\\lyt\\lobby\\tm415", "spa\\lyt\\lobby\\tm415", "ger\\lyt\\lobby\\tm415", "ita\\lyt\\lobby\\tm415" };
    unsigned locale = WesternLanguage(REGION_TITLE);
    if (!locale || locale > 5) return first;
    const char* path = files[locale-1];
    auto* owner = *reinterpret_cast<Byte**>(0x10572ecu);
    if (!owner || !At<Byte*>(owner,0)) return first;
    using Acquire = Byte* (*)(Byte*, Word, const char*, unsigned);
    auto acquire = At<Acquire>(At<Byte*>(owner,0),0x38);
    if (!acquire) return first;
    auto* resource = acquire(owner,0x10e9058u,path,1);
    if (!resource) return first;
    auto* layout = At<Byte*>(resource,0x64);
    if (layout && At<Word>(layout,8)==10 && At<Word>(layout,0x10)==181 &&
        At<Word>(layout,0x14)==431 && At<Word>(layout,0x1c)==57 && At<Word>(layout,0x20)==57) {
        using Register = unsigned (*)(Byte*, unsigned, unsigned, Byte*);
        // ui415 uses the bottom screen (1) in the original home list.
        first += reinterpret_cast<Register>(0xc0f424u)(mgr,1,first,resource);
    }
    reinterpret_cast<void (*)(Byte*)>(0xbe2718u)(resource);
    return first;
}

extern "C" const Word* HallPaletteGroups(Byte* panel) {
    const auto* stock = reinterpret_cast<const Word*>(0xdff050u);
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
    const auto* groups = reinterpret_cast<const Word*>(0xe00ad0u);
    const auto* controls = reinterpret_cast<const Word*>(0xe00b00u);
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
        auto node = Find(i < 5 ? findTransform : 0xae5dccu, panel[group], controls[i * 2]);
        if (!node || !At<Byte*>(node.entry, 8)) return false;
    }
    return true;
}

static void EnableHallPreview(Byte* menu, Byte* game) {
    if (!game || game[0x2f] >= 4 || menu[3]) return;
    auto* local = reinterpret_cast<Byte**>(0x109eb00u)[game[0x2f]];
    if (!local || local != At<Byte*>(menu, 0x10)) return;
    auto* params = At<Byte*>(local, avatarParameters);
    if (!params || params[0x33] != game[0x2f]) return;
    auto* camera = *reinterpret_cast<Byte**>(0x105729cu);
    auto* panel = menu + 0x1c30;
    if (!camera || !At<Byte*>(camera, 0xe0c) || camera[0x141a] || panel[0x50] ||
        !HallControlsReady()) return;

    // Finish the two operations the compact box skipped.
    reinterpret_cast<void (*)(Byte*)>(0x59e5a8u)(panel);
    StartHallHunterCamera(camera, local);
    menu[0x1d54 + 6] = 0;
    // Keep full mode across subpage releases. Both stock box exit paths
    // use this byte to unwind the camera and ui445. The next box resets it.
    menu[2] = 0;
}

extern "C" Word HallBoxLayout(Byte* layout, Word mode) {
    auto* menu = appearance.menu;
    return mode == 2 && menu && menu[2] == 1 && menu[0xa] == 7 &&
           layout == menu + appearanceLayout && Wardrobe::Enabled() ? 1 : mode;
}

extern "C" void BindAppearance(Byte* menu) {
    if (!__atomic_load_n(&CTRPluginFramework::StartMenu::transmogEnabled, __ATOMIC_ACQUIRE) ||
        !menu || menu[activePage] != appearanceState || appearance.menu) return;
    auto* layout = menu + appearanceLayout;
    auto* group = At<Byte*>(layout, 0x20);
    const auto locale = WesternLanguage(REGION_TITLE);
    if (!group || !locale || layout[0x104] != 1) return;
    AppearanceBinding next{};
    next.menu = menu;
    next.label = Find(findText, group, captionKeys[0]);
    next.weaponLabel = Find(findText, group, captionKeys[1]);
    next.editorLabel = Find(findText, group, captionKeys[2]);
    if (!IsText(next.editorLabel) || !IsText(next.label) || !IsText(next.weaponLabel)) return;
    constexpr Word edges[] = {0xc62350e2u, 0xb1246074u, 0x702755efu};
    for (unsigned i = 0; i < 6; ++i) {
        Node node = Find(findSprite, group, rowBackgroundKeys[i]);
        if (!node || !At<Byte*>(node.entry, 8)) return;
        next.backgrounds[i] = node;
    }
    for (unsigned i = 0; i < 3; ++i) {
        Node node = Find(findSprite, group, edges[i]);
        if (!node || !At<Byte*>(node.entry, 8) || At<float>(At<Byte*>(node.entry, 8), 0x24) != 96.f) return;
        next.frame[i] = node;
    }
    language = locale;
    next.cursorOrigin = At<float>(layout, 0xfc);
    if (menu[6] == appearanceCategory && menu[9] == 1 && menu[0xb] == 5 && menu[7] < 5) {
        menu[7] += customRows;
        menu[0xb] += customRows;
    }
    At<float>(layout, 0xfc) += 54.f;
    for (auto n : next.frame) {
        auto* sprite = At<Byte*>(n.entry, 8);
        At<float>(sprite, 0x14) += 54.f;
        At<float>(sprite, 0x24) = 150.f;
        Refresh(n, n.entry);
    }
    DrawText(next.label, Message(Msg::pageTitle));
    DrawText(next.weaponLabel, Message(Msg::weaponTitle));
    DrawText(next.editorLabel, Message(HunterEdit::Pending(*reinterpret_cast<Byte**>(characterOwner))
                                        ? Msg::editReady : Msg::editTitle));
    for (auto n : next.backgrounds) SetSpriteVisible(n, true);
    appearance = next;
    if (menu[2] == 1 && menu[0xa] == 4) {
        auto* game = *reinterpret_cast<Byte**>(0xfb6b7cu);
        if (!game || game[0x2f] >= 4) return;
        auto* local = reinterpret_cast<Byte**>(0x109eb00u)[game[0x2f]];
        auto* params = local ? At<Byte*>(local, avatarParameters) : nullptr;
        if (!params || params[0x33] != game[0x2f]) return;
        At<Byte*>(menu, 0x10) = local;
        menu[0xa] = 7;
        EnableHallPreview(menu, game);
    }
    Wardrobe::Restore(At<Byte*>(menu,0x10));
}

extern "C" void ReleaseAppearance(Byte* layout) {
    if (!appearance.menu || appearance.menu + appearanceLayout != layout) return;
    if (appearance.menu[2] == 1 && appearance.menu[0xa] == 7) appearance.menu[0xa] = 4;
    At<float>(layout, 0xfc) = appearance.cursorOrigin;
    for (auto n : appearance.frame) {
        auto* sprite = At<Byte*>(n.entry, 8);
        At<float>(sprite, 0x14) -= 54.f;
        At<float>(sprite, 0x24) = 96.f;
        Refresh(n, n.entry);
    }
    SetTextVisible(appearance.label, false);
    SetTextVisible(appearance.weaponLabel, false);
    SetTextVisible(appearance.editorLabel, false);
    for (auto n : appearance.backgrounds) SetSpriteVisible(n, false);
    appearance = {};
}

extern "C" unsigned ShowTransmogHelp(Byte* menu) {
    if (!ShiftAppearanceIndex(menu)) return 0;
    if (menu[7] >= customRows) return 2;
    auto* help = reinterpret_cast<Byte*>(helpOwner);
    for (unsigned i = 0; i < 2; ++i) {
        auto* group = At<Byte*>(help, 0x10 + 4*i);
        if (!group || !(At<Word>(group, 0x44) & 0x400)) continue;
        auto node = At<Node>(help, 0x40 + 8*i);
        if (node.group == group && IsText(node) && At<Word>(node.entry, 0) == (i ? 0x8034e5f4 : 0xf733d562))
            SetText(node, Message(menu[7] == 2
                ? (HunterEdit::Pending(*reinterpret_cast<Byte**>(characterOwner)) ? Msg::editNext : Msg::editHelp)
                : menu[7] ? Msg::weaponTitle : Msg::pageTitle));
        break;
    }
    return 1;
}

extern "C" bool OpenTransmogPage(Byte* lobby, Byte* menu) {
    if (!ShiftAppearanceIndex(menu)) return false;
    if (menu[7] >= customRows) {
        menu[7] -= customRows;
        menu[0xb] = 5;
        return false;
    }
    if (WesternLanguage(REGION_TITLE) != language || equipmentOwner) return true;
    if (menu[7] == 2) {
        using Status = HunterEdit::Status;
        auto state = HunterEdit::Toggle(*reinterpret_cast<Byte**>(characterOwner));
        DrawText(appearance.editorLabel, Message(state == Status::Ready ? Msg::editReady :
                 state == Status::Cancelled ? Msg::editTitle : state == Status::Blocked ? Msg::editBlocked : Msg::editWait));
        ShowTransmogHelp(menu);
        return true;
    }
    // Keep the native appearance menu intact when the optional files are missing.
    if (!Western::LoadEquipmentNames(language)) {
        DrawText(menu[7] ? appearance.weaponLabel : appearance.label, Western::CatalogError(language));
        return true;
    }
    DrawText(appearance.label, Message(Msg::pageTitle));
    DrawText(appearance.weaponLabel, Message(Msg::weaponTitle));
    const unsigned row = menu[7];
    Open(closeNativePage, lobby, menu);
    if (menu[activePage]) return true;
    Open(openEquipmentPage, lobby, menu);
    menu[1] = 0;
    if (menu[activePage] == equipmentPage) {
        menu[0] = equipmentState;
        auto* group = At<Byte*>(menu + equipmentLayout, 0);
        Node label = group ? Find(findText, group, 0xb461d7d9u) : Node{};
        Node stock = group ? Find(findText, group, 0x5037e321u) : Node{};
        if (IsText(label) && IsText(stock)) {
            nativeTitle = stock;
            auto* data = At<Byte*>(stock.entry, 8);
            nativeTitleText = At<Word>(data, 0x5c) & 0x10000000;
            nativeTitleSprite = At<Word>(At<Byte*>(data, 0), 0x24) & 1;
            SetTextVisible(stock, false);
            weaponPage = row == 1;
            // Inherit the stock title geometry until the page controls are hidden.
            DrawText(label, PageTitle());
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

Western::Browser browser{};
// Keep the canonical names intact for filtering and details.
extern "C" const char16_t* WesternDisplayRow(const Western::Browser* grid, unsigned row, char16_t* buffer) {
    auto name = WesternRow(grid, row);
    if (!name || grid->kind) return name;
    if (grid->lang == 0) {
        const auto style = Typography::englishStyle[grid->order[row]];
        if (!style) return name;
        const auto* suffix = Typography::englishSuffix[style >> 7];
        unsigned n = 0;
        for (; n < (style & 0x7fu); ++n) buffer[n] = name[n];
        while (*suffix && n < nameCapacity-1) buffer[n++] = *suffix++;
        buffer[n] = 0;
        return buffer;
    }
    switch (grid->order[row]*5u + grid->lang) {
#include "short_forms.inc"
    default: return name;
    }
}
unsigned Kind() { return weaponPage ? catalog.bases[weaponPart].kind : 0; }
const Band& CurrentBand() { return bands[4*(weaponPage ? Kind()-6 : 0) + catalog.rank]; }
unsigned Grade() { return CurrentBand().grades[catalog.band]; }
unsigned Donor(unsigned row, unsigned col) {
    return WesternDonor(&browser, row, weaponPage ? 0 : col, weaponPage ? Kind() : partTypes[col]);
}

void ClearRow(unsigned row) {
    for (unsigned j = 0; j < 5; ++j) {
        SetSpriteVisible(catalog.cells[row][j], false);
        SetSpriteVisible(catalog.icons[row][j], false);
    }
}

constexpr unsigned queryLimit = 14;
struct {
    Byte* game;
    Byte* keyboard;
    char16_t query[queryLimit+1];
    Stage stage;
    unsigned first, index, part;
} search{};
bool OwnsKeyboard() {
    return search.game && search.keyboard &&
           *reinterpret_cast<Byte**>(0xfb6b7c) == search.game &&
           *reinterpret_cast<Byte**>(0x104deb4) == search.keyboard &&
           At<Byte*>(search.game, 0x2fbc) == search.keyboard &&
           At<Byte*>(search.keyboard, 0x14) == search.game + 0x3004;
}

void CloseSearchKeyboard() {
    if (OwnsKeyboard())
        reinterpret_cast<void (*)(Byte*)>(0x2b5dd8)(search.game);
    search.game = search.keyboard = nullptr;
}

bool OpenSearchKeyboard() {
    auto* game = *reinterpret_cast<Byte**>(0xfb6b7c);
    auto* keyboard = *reinterpret_cast<Byte**>(0x104deb4);
    if (!game || !keyboard || At<Byte*>(game, 0x2fbc) != keyboard ||
        game[0x2fc0] || At<Word>(keyboard, 0x520) != 4 ||
        !*reinterpret_cast<Byte**>(characterOwner)) return false;
    if (!reinterpret_cast<int (*)(Byte*, unsigned, unsigned, unsigned)>(0x2b5768)(
            game, 1, queryLimit, 1)) return false;
    if (At<Byte*>(keyboard, 0x14) != game + 0x3004) return false;
    search.game = game;
    search.keyboard = keyboard;
    if (!reinterpret_cast<int (*)(Byte*, unsigned, const char16_t*)>(0x2b59bc)(
            game, 0, search.query)) {
        CloseSearchKeyboard();
        return false;
    }
    return true;
}


void Selection() {
    if (!browser.count) {
        for (auto n : catalog.cursor) SetSpriteVisible(n,false);
        DrawText(catalog.status,Message(Msg::searchEmpty));
        return;
    }
    if (catalog.stage == Stage::Parts && catalog.index < browser.count) {
        auto col = weaponPage ? 4u : catalog.part;
        auto* cell = At<Byte*>(catalog.cells[catalog.index-catalog.first][col].entry, 8);
        float x = At<float>(cell, 0x10), y = At<float>(cell, 0x14);
        PlaceSprite(catalog.cursor[0], x+9.f, y+9.f);
        PlaceSprite(catalog.cursor[1], x+10.f, y+10.f);
    } else {
        for (auto n : catalog.cursor) SetSpriteVisible(n, false);
    }
    auto name = WesternPiece(&browser, catalog.index, weaponPage ? 0 : catalog.part);
    DrawText(catalog.status, name ? name : Message(Msg::noPiece));
}

void Rows() {
    for (auto n : catalog.equipped) SetSpriteVisible(n, false);
    auto* manager = *reinterpret_cast<Byte**>(layoutManager);
    Word color = 0;
    if (manager) reinterpret_cast<void (*)(Word*, Byte*, Word)>(rarityColor)(&color, manager, Grade()-1);
    for (unsigned i = 0; i < 6; ++i) {
        unsigned pos = catalog.first + i;
        char16_t buffer[nameCapacity];
        const auto name = WesternDisplayRow(&browser, pos, buffer);
        if (!name) {
            SetTextVisible(catalog.names[i], false);
            ClearRow(i);
            continue;
        }
        if (search.query[0] && manager) {
            auto row = browser.order[pos];
            auto grade = weaponPage ? Western::weapons[row].rarity : Western::sets[row].rarity;
            reinterpret_cast<void (*)(Word*, Byte*, Word)>(rarityColor)(&color,manager,grade-1);
        }
        DrawText(catalog.names[i], name);
        for (unsigned col = 0; col < 5; ++col) {
            auto cell = catalog.cells[i][col], icon = catalog.icons[i][col];
            bool visible = !weaponPage || col == 4;
            unsigned donor = visible ? Donor(pos, col) : 0;
            SetSpriteVisible(cell, visible);
            SetSpriteVisible(icon, donor && manager);
            if (!donor) continue;
            unsigned type = weaponPage ? Kind() : partTypes[col];
            if (manager) reinterpret_cast<void (*)(Byte*, Byte*, Word, const Word*)>(paintEquipmentIcon)(
                manager, At<Byte*>(icon.entry, 8)+0x10, iconIDs[type], &color);
            const unsigned part = weaponPage ? weaponPart : col;
            const auto& base = catalog.bases[part];
            if (applied[part].donor == donor && Matches(applied[part], base, CurrentAvatar(base, ValidateBase(base)))) {
                auto* data = At<Byte*>(cell.entry, 8);
                PlaceSprite(catalog.equipped[col], At<float>(data, 0x10), At<float>(data, 0x14));
            }
        }
    }
    Selection();
}

void DrawCatalog() {
    constexpr Msg normal[] = {Msg::gRank, Msg::highRank, Msg::lowRank, Msg::relicRank};
    constexpr Msg selected[] = {Msg::gRankActive, Msg::highRankActive, Msg::lowRankActive, Msg::relicRankActive};
    constexpr Msg heads[] = {Msg::headLabel, Msg::chestLabel, Msg::armsLabel, Msg::waistLabel, Msg::legsLabel};
    WesternFilter(&browser, language, Kind(), catalog.sex, catalog.rank, Grade(), search.query);
    for (unsigned i = 0; i < 4; ++i)
        DrawText(catalog.tabs[i], Message(catalog.rank == i ? selected[i] : normal[i]));
    DrawText(catalog.rarity, Message(CurrentBand().labels[catalog.band]));
    for (unsigned i = 0; i < 5; ++i) {
        if (!weaponPage) DrawText(catalog.headers[i], Message(heads[i]));
        else SetTextVisible(catalog.headers[i], false);
    }
    DrawText(catalog.family, Message(weaponPage ? weaponTitles[Kind()-7] : Msg::familyLabel));
    if (search.query[0]) {
        for (auto tab : catalog.tabs) SetTextVisible(tab,false);
        DrawText(catalog.rarity,search.query);
    }
    Rows();
}

void StageText();
#include "grid_layout.inc"
void StageText() {
    bool rank = catalog.stage == Stage::Rank, parts = catalog.stage == Stage::Parts;
    SetCatalogTitle(Message(rank ? Msg::rankTitle : parts ? Msg::catalogTitle : Msg::bandTitle));
    DrawText(catalog.guide, Message(rank ? Msg::guideRank : !parts ? Msg::guideBand :
                                   weaponPage ? Msg::guideWeapon : Msg::guideBrowse));
    if (search.query[0]) SetCatalogTitle(Message(browser.count ? Msg::searchTitle : Msg::searchEmpty));
    DrawText(catalog.confirm, Message(search.query[0] ? Msg::guideResults : parts ? Msg::guidePreview : Msg::guideBack));
}

void PollSearchKeyboard() {
    if (!OwnsKeyboard()) {
        search.game = search.keyboard = nullptr;
        SetCatalogTitle(Message(Msg::searchUnavailable));
        return;
    }
    const int result = reinterpret_cast<int (*)(Byte*)>(0x2b58c8)(search.game);
    if (!result) return;
    if (result == 1) {
        auto* text = reinterpret_cast<const char16_t* (*)(Byte*)>(0x2afc2c)(search.game);
        if (text && *text) {
            if (!search.query[0]) {
                search.stage = catalog.stage;
                search.first = catalog.first;
                search.index = catalog.index;
                search.part = catalog.part;
            }
            unsigned n = 0;
            while (n < queryLimit && text[n]) { search.query[n] = text[n]; ++n; }
            search.query[n] = 0;
            catalog.stage = Stage::Parts;
            catalog.index = catalog.first = 0;
        }
    }
    CloseSearchKeyboard();
    DrawCatalog();
    StageText();
}

void Update(Byte* lobby) {
    if (search.game) { PollSearchKeyboard(); return; }
    if (catalog.hunterView && (At<Word>(equipmentTitle.group, 0x44) & 0x400))
        SetGroupVisible(equipmentTitle.group, false);
    auto input = reinterpret_cast<bool (*)(Byte*, Word)>(pressed);
    HideGridGroups();
    const auto part = catalog.part;
    const auto& base = catalog.bases[part];
    const bool accept = input(lobby, 0x10);
    if (preview.donor) {
        const bool cancel = input(lobby, 0x20 | 0x40);
        if (!cancel && !accept) return;
        SetHunterView(false);
        if (cancel || !Matches(preview, base, CurrentAvatar(base, ValidateBase(base)))) {
            CancelPreview();
            StageText();
        } else {
            if (!Wardrobe::Commit(base,preview.donor)) {
                CancelPreview();
                Rows();
                SetCatalogTitle(Message(Msg::saveFailed));
                return;
            }
            applied[part] = preview;
            preview = {};
            SetCatalogTitle(Message(Msg::appliedTitle));
        }
        Rows();
        return;
    }
    if (input(lobby, 0x20)) {
        if (search.query[0]) {
            catalog.stage = search.stage;
            catalog.first = search.first;
            catalog.index = search.index;
            catalog.part = search.part;
            search = {};
            DrawCatalog();
            StageText();
            return;
        }
        if (catalog.stage == Stage::Rank) { CloseCatalog(); return; }
        catalog.stage = catalog.stage == Stage::Parts ? Stage::Rarity : Stage::Rank;
    } else if (!accept && input(lobby,0x2000)) {
        SetCatalogTitle(Message(OpenSearchKeyboard() ? Msg::searchTyping : Msg::searchUnavailable));
        return;
    } else if (search.query[0] && !browser.count) {
        return;
    } else if (catalog.stage != Stage::Parts) {
        if (accept) catalog.stage = catalog.stage == Stage::Rank ? Stage::Rarity : Stage::Parts;
        else {
            auto dir = reinterpret_cast<Word (*)(Byte*)>(directionInput)(lobby) & 15;
            auto& slot = catalog.stage == Stage::Rank ? catalog.rank : catalog.band;
            unsigned n = catalog.stage == Stage::Rank ? 4 : CurrentBand().count;
            if (dir == 4 && slot) --slot;
            else if (dir == 8 && slot+1 < n) ++slot;
            else return;
            if (catalog.stage == Stage::Rank) catalog.band = 0;
            catalog.index = catalog.first = 0;
            DrawCatalog();
        }
    } else if (accept || input(lobby, 0x4000)) {
        auto* record = ValidateBase(base);
        auto* avatar = CurrentAvatar(base, record);
        if (!avatar) {
            DrawText(catalog.status, Message(weaponPage ? Msg::needWeapon : Msg::needEquipped));
            return;
        }
        if (!accept) {
            if (Matches(applied[part], base, avatar)) {
                if (!Wardrobe::Commit(base,0)) {
                    SetCatalogTitle(Message(Msg::saveFailed));
                    return;
                }
                applied[part] = {};
                RefreshAvatar(avatar, record);
                SetCatalogTitle(Message(Msg::clearedTitle));
                Rows();
            }
            return;
        }
        auto donor = Donor(catalog.index, part);
        if (!donor) { DrawText(catalog.status, Message(Msg::noPiece)); return; }
        auto* params = At<Byte*>(avatar, avatarParameters);
        if (!weaponPage && !CanWear(part, donor, params[0x34] & 1)) {
            DrawText(catalog.status, Message(Msg::incompatible)); return;
        }
        preview = {base, avatar, uint16_t(donor), params};
        RefreshAvatar(avatar, record);
        SetCatalogTitle(Message(Msg::previewTitle));
        SetHunterView(true);
        return;
    } else {
        auto dir = reinterpret_cast<Word (*)(Byte*)>(directionInput)(lobby) & 15;
        auto first = catalog.first;
        if (dir == 4 && !weaponPage && part) --catalog.part;
        else if (dir == 8 && part < 4) ++catalog.part;
        else if (dir == 1 && catalog.index) {
            if (--catalog.index < first) --catalog.first;
        } else if (dir == 2 && catalog.index+1 < browser.count) {
            if (++catalog.index == first+6) ++catalog.first;
        } else return;
        if (first != catalog.first) Rows();
    }
    StageText();
    Selection();
}

extern "C" unsigned HandleCatalogInput(Byte* lobby, Byte* menu) {
    if (!catalog.active || !menu || menu != equipmentOwner || lobby != equipmentLobby ||
        menu[activePage] != equipmentPage || menu[0] != equipmentState) return 0;
    if (catalog.hunterView && preview.donor && menu[3] == 1 && !search.game &&
        !reinterpret_cast<bool (*)(Byte*, Word)>(pressed)(lobby, 0x10 | 0x20 | 0x40)) {
        HidePreviewGroups();
        if (At<Word>(equipmentTitle.group, 0x44) & 0x400)
            SetGroupVisible(equipmentTitle.group, false);
        return 0;
    }
    Update(lobby);
    return 2;
}

extern "C" unsigned HandleTransmogEquipment(Byte* lobby, Byte* menu) {
    if (!menu || menu != equipmentOwner || equipmentLobby != lobby ||
        menu[activePage] != equipmentPage || menu[0] != equipmentState) return 0;
    if (catalog.active) return HandleCatalogInput(lobby, menu);
    if (nativeTitle) SetTextVisible(nativeTitle, false);
#include "equipment.inc"

const Appearance* Binding(unsigned part) {
    if (part > weaponPart) return nullptr;
    const auto& b = preview.donor && preview.base.part == part ? preview : applied[part];
    if (!b.donor || !b.avatar || !b.params || b.base.part != part ||
        !Wardrobe::Active(b)) return nullptr;
    if (equipmentOwner && CurrentAvatar(b.base,ValidateBase(b.base)) != b.avatar) return nullptr;
    return &b;
}

extern "C" Word TransmogAvatarModel(Byte* context, Byte* equipped, Word sex, Word defaults, Byte* avatar) {
    const auto original = reinterpret_cast<Word (*)(Byte*, Byte*, Word, Word)>(stockModel);
    auto part = Column(equipped[0]);
    auto* b = part < 5 ? Binding(part) : nullptr;
    if (!b || avatar != b->avatar || At<Byte*>(avatar,avatarParameters) != b->params || b->base.id != At<uint16_t>(equipped,2) ||
        sex > 1 || !CanWear(part, b->donor, sex)) return original(context, equipped, sex, defaults);
    alignas(4) Byte visual[28]{};
    visual[0] = equipped[0];
    At<uint16_t>(visual, 2) = b->donor;
    At<uint16_t>(visual, 4) = At<uint16_t>(equipped, 4);
    visual[19] = equipped[19];
    return original(context, visual, sex, defaults);
}

extern "C" unsigned TransmogWeaponModel(Byte* record, Word caller) {
    if (!record || !Wardrobe::Enabled()) return 0;
    for (auto lr : fieldWeaponCalls)
        if (caller == lr) return Wardrobe::FieldAppearance<true>(record, record[0], weaponPart);
    if (caller != weaponCallers[0] && caller != weaponCallers[1] &&
        caller != weaponCallers[2] && caller != weaponCallers[3]) return 0;
    auto* b = Binding(weaponPart);
    if (!b || record != b->params + (caller == weaponCallers[3] ? 0x1c0 : 0x1dc) ||
        record[0] != b->base.kind || At<uint16_t>(record, 2) != b->base.id) return 0;
    return WeaponModel(record[0], b->donor);
}
}
