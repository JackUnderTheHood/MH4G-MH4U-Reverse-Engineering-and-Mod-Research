extern "C" const char16_t* ModernDamageBootText();
extern "C" const char16_t* ModernDamageRoute();
extern "C" unsigned ModernDigitsProgress();
namespace CTRPluginFramework {
namespace StartMenu {
using Byte = unsigned char;
using Id = FeatureSettings::Id;
extern "C" unsigned StartMenuLocale() { return Western::WesternLanguage(0x126300); }
extern "C" bool transmogEnabled;
extern "C" void StartModInputHook(), StartModCountHook(), StartModOpenHook(), StartModReleaseHook();
extern "C" bool RejectOverlay() { return false; }
static_assert(unsigned(Id::Count) == 23, "Check the western settings schema");
constexpr unsigned count = 23;
static_assert(count == 23, "Review the native menu when adding a setting");
enum Text : unsigned {
    GpFolder = count, QolFolder, Mod, Guide, Pages, Unavailable, SaveError, Refused, On, Off
};
constexpr unsigned fixedId = 21u;
constexpr u32 fixedBit = 1u << fixedId;

#include "damage_panel.inc"
constexpr unsigned root[] = {GpFolder, unsigned(Id::LifeHoning), QolFolder, 21u, Damage, FontSize, FontWeight};
constexpr Id gp[] = {Id::FastMorph, Id::ChargedSlash, Id::CircularEffect};
constexpr Id qol[] = {
    Id::Whetstone, Id::SharpeningRoll, Id::Map, Id::TrackingAndCapture, Id::Cold,
    Id::Heat, Id::Gathering, Id::Combination, Id::Drive,
    Id::AdvancedQuests, Id::QuestIntroSkip, Id::MovingItems, Id::SharpnessHud,
    Id::DirectionalControl, Id::SmallMonsterRetreat
};
constexpr unsigned perPage = 8, qolCount = sizeof(qol) / sizeof(Id);
constexpr unsigned qolPages = (qolCount + perPage - 1) / perPage;
static_assert(qolPages == 2, "Update the Options page counter");

static u32 ready, request, refresh, available, enabled, refused, unsaved;
static u32 Read(const u32& value) { return __atomic_load_n(&value, __ATOMIC_ACQUIRE); }
static void Publish(u32& dest, u32 value) { __atomic_store_n(&dest, value, __ATOMIC_RELEASE); }

static void Snapshot() {
    u32 present = 0, active = 0, failed = 0, dirty = 0;
    for (unsigned i = 0; i < unsigned(Id::Count); ++i) {
        auto* entry = FeatureSettings::entries[i];
        if (!entry) continue;
        const auto& name = entry->Name();
        const u32 bit = 1u << i;
        present |= bit;
        if (name.find("[ON]") != std::string::npos) active |= bit;
        if (name.find("refused") != std::string::npos ||
            !(active & bit || name.find("[OFF]") != std::string::npos)) failed |= bit;
        if (name.find("save failed") != std::string::npos) dirty |= bit;
    }
    present |= fixedBit;
    if (__atomic_load_n(&transmogEnabled, __ATOMIC_ACQUIRE)) active |= fixedBit;
    else failed |= fixedBit;
    Publish(enabled, active);
    Publish(refused, failed);
    Publish(unsaved, dirty);
    Publish(available, present);
}

extern "C" void StartModPump() {
    const u32 ticket = Read(request);
    if (!ticket && !__atomic_exchange_n(&refresh, 0u, __ATOMIC_ACQ_REL)) return;
    if (ticket && ticket <= unsigned(Id::Count)) {
        auto* entry = FeatureSettings::entries[ticket - 1];
        if (entry && entry->GetMenuFunc()) {
            const bool pause = !Process::IsPaused();
            if (pause) Process::Pause();
            entry->GetMenuFunc()(entry);
            if (pause) Process::Play();
        }
    }
    Snapshot();
    if (ticket) Publish(request, 0);
}

template<class T> static T& At(Byte* p, unsigned offset) {
    return *reinterpret_cast<T*>(p + offset);
}
struct Node { Byte* group; Byte* entry; };
static bool Bound(Node node) {
    return node.group && node.entry && At<Byte*>(node.entry, 8) &&
           At<Byte*>(At<Byte*>(node.entry, 8), 0) && At<Byte*>(node.entry, 0x14);
}

// ui020 has eight siblings. The visible stock count depends on mode and page.
static bool Resolve(Byte* ui, Node* rows) {
    auto* group = At<Byte*>(ui, 0x18);
    if (!ui[0x155] || !group || !At<Byte*>(ui, 0x14)) return false;
    const auto current = At<Node>(ui, 0xac);
    if (!Bound(current) || At<u32>(current.entry, 0) != 0xcb37923a) return false;
    constexpr u32 keys[] = {0xafee1617, 0xd8e92681, 0x41e0773b, 0x36e747ad,
                            0xa883d20e, 0xdf84e298, 0x468db322, 0x318a83b4};
    reinterpret_cast<void (*)(Node*, Byte*)>(0xae5e14)(rows, group);
    for (unsigned i = 0; i < 8; ++i) {
        if (i) reinterpret_cast<void (*)(Node*, Node*)>(0xd037d0)(rows + i, rows + i - 1);
        if (rows[i].group != group || !Bound(rows[i]) || At<u32>(rows[i].entry, 0) != keys[i])
            return false;
    }
    return true;
}

constexpr u32 white = 0xfff0f0f0, yellow = 0xff53daff, green = 0xff8deb98, grey = 0xffbdbdbd;

static bool widened;
struct OriginalText {
    Byte* entry;
    Byte* data;
    float width, scale;
};
static OriginalText adjusted[28]{};
static void Fit(Node node, const char16_t* value, bool paging) {
    auto* data = At<Byte*>(node.entry, 8);
    if (!data || !*value) return;
    const auto key = At<u32>(node.entry, 0);
    const bool title = key == 0xe7105b47;
    const bool help = key == 0xf733d562 || key == 0x8034e5f4;
    const float nominal = At<float>(data, 0x0c);
    if (!(nominal >= 7.f && nominal <= 14.f)) return;
    for (auto& entry : adjusted) {
        if (entry.entry && entry.entry != node.entry) continue;
        if (entry.data != data) entry = {node.entry, data, At<float>(data, 0x30), At<float>(data, 8)};
        // Preserve the stock number group on QoL pages. The other titles
        // may use the free header strip to the right of the title ornament.
        float width = title && !paging ? 136.f : entry.width;
        if (!title && !help && width == 150.f) width = widened ? 192.f : 128.f;
        At<float>(data, 0x30) = width;
        At<float>(data, 8) = Typography::Size(value, nominal, width);
        break;
    }
}
static void RestoreText() {
    for (auto& entry : adjusted) {
        if (entry.entry && reinterpret_cast<Byte*>(0x108f608u)[0x155] &&
            At<Byte*>(entry.entry, 8) == entry.data) {
            At<float>(entry.data, 0x30) = entry.width;
            At<float>(entry.data, 8) = entry.scale;
        }
        entry = {};
    }
}
static void Write(Node node, const char16_t* first, const char16_t* second = u"", u32 color = white) {
    const bool paging = first == Western::WesternLabel(StartMenuLocale(), QolFolder - 1);
    char16_t line[48]{};
    u32 format[96]{};
    unsigned n = 0;
    while (*first && n < 47) line[n++] = *first++;
    while (*second && n < 47) line[n++] = *second++;
    Fit(node, line, paging);
    At<u32>(At<Byte*>(node.entry, 8), 0x38) = color;
    reinterpret_cast<void (*)(Byte*, Byte*, const char16_t*, u32, const u32*)>(0xae4e9c)(
        node.entry, node.group, line, n, format);
}

// Labels come from immutable bilingual tables. Native nodes can be rebound
// or cleared independently, including the two lower-screen help variants.
struct LastText {
    Byte* entry;
    Byte* data;
    Byte* layout;
    Byte* glyph;
    const char16_t* label;
    u32 width;
};
static struct {
    LastText title, names[8], values[8], help;
} painted;

static void WriteChanged(LastText& last, Node node, const char16_t* label, u32 color) {
    auto* data = At<Byte*>(node.entry, 8);
    auto* layout = At<Byte*>(node.entry, 0x14);
    if (last.entry == node.entry && last.data == data && last.layout == layout &&
        last.label == label && At<u32>(data, 0x38) == color &&
        last.width == At<u32>(data, 0x74) && last.glyph == At<Byte*>(layout, 0x20)) return;
    Write(node, label, u"", color);
    last = {node.entry, data, layout, At<Byte*>(layout, 0x20), label, At<u32>(data, 0x74)};
}

enum Level { Stock, Entry, Categories, ChargeBlade, Quality };
struct Page { Level level; unsigned row, page, ticks; };
static Page page;
static Western::HelpCursor helpCursor;
static const char16_t* TextOf(unsigned key, unsigned lang) {
    if (key == Damage || Numeric(key)) return NumberStrings(lang).title[NumberIndex(key)];
    if (key >= GpFolder) --key;
    return Western::WesternLabel(lang, key);
}
static unsigned Item(unsigned row) {
    switch (page.level) {
        case Categories: return root[row];
        case ChargeBlade: return unsigned(gp[row]);
        case Quality: return unsigned(qol[page.page * perPage + row]);
        default: return Mod;
    }
}
static unsigned Length() {
    if (page.level == Quality) {
        const unsigned remaining = qolCount - page.page * perPage;
        return remaining < perPage ? remaining : perPage;
    }
    return page.level == ChargeBlade ? 3 :
           page.level == Categories ? sizeof(root)/sizeof(root[0]) : 1;
}
static void Help(const char16_t* message) {
    // Both native bottom-screen help variants fit two 18-character lines.
    auto* help = reinterpret_cast<Byte*>(0x109cdc8u);
    for (unsigned i = 0; i < 2; ++i) {
        auto* group = At<Byte*>(help, 0x10 + 4 * i);
        if (!group || !(At<u32>(group, 0x44) & 0x400)) continue;
        const Node text = At<Node>(help, 0x40 + 8 * i);
        const u32 key = i ? 0x8034e5f4 : 0xf733d562;
        if (Bound(text) && text.group == group && At<u32>(text.entry, 0) == key)
            WriteChanged(painted.help, text, message, At<u32>(At<Byte*>(text.entry, 8), 0x38));
        break;
    }
}

static const char16_t* Description(unsigned id, unsigned lang) {
    if (id == Damage || Numeric(id)) return NumberStrings(lang).note[NumberIndex(id)];
    if (id >= GpFolder) --id;
    return Western::WesternHelpAt(&helpCursor, lang, id, page.ticks / 30);
}

// Borrow only the four presentation groups of the native Options layout.
// The game retains ownership of the option values, menus and layout pool.
struct Panel {
    Byte* groups[4];
    Node title, names[8], values[8];
    u32 mask, visible, titleColor, nameColors[8], valueColors[8];
    bool active;
};
static Panel panel;

// Anchor values and the native page numbers at their original screen positions.
// The panel's local X axis points left. Leave the corner ornaments unscaled.
struct Segment { unsigned group, key, offset; float initial; };
static constexpr Segment segments[] = {
    {0,0xd968e263u,16,-193.f},
    {0,0xf6443458u,32,202.f},
    {0,0x9c59b077u,32,116.f},
    {0,0xd03f486du,32,16.f},
    {0,0x1f841f9eu,16,-103.f},
    {0,0x68832f08u,32,16.f},
    {0,0x557b455au,16,-103.f},
    {0,0x5f5ddf3au,32,16.f},
    {0,0xbc18e06fu,16,-103.f},
    {0,0xf55417b1u,32,16.f},
    {0,0x52168143u,16,-103.f},
    {0,0x158b6082u,32,16.f},
    {0,0xb5aeac44u,16,-103.f},
    {0,0xed5f61ddu,32,16.f},
    {0,0xa26e1537u,16,-103.f},
    {0,0x4756a956u,32,16.f},
    {0,0x4c60741bu,16,-103.f},
    {0,0x623df68au,32,16.f},
    {0,0xa503d12eu,16,-103.f},
    {1,0x1c05c3e3u,16,-103.f},
    {1,0x850c9259u,32,16.f},
    {1,0x51ef2a2u,16,-177.f},
    {1,0x9c17a318u,32,170.f}
};
struct SavedSegment { Byte* entry; Byte* data; };
static SavedSegment saved[sizeof(segments) / sizeof(*segments)];
static float originX[3], cursorY, cursorZ;

static void ShiftGroups(float offset) {
    for (unsigned i = 0; i < 3; ++i) {
        auto* group = panel.groups[i];
        float& x = At<float>(group, 0x28);
        if (x != originX[i] + offset) {
            x = originX[i] + offset;
            group[0x42] = 3;
        }
    }
}
static void ResizeSegments(float amount) {
    unsigned i = 0;
    for (const auto& part : segments) {
        auto& node = saved[i++];
        if (At<Byte*>(node.entry, 8) != node.data || At<u32>(node.entry, 0) != part.key) continue;
        At<float>(node.data, part.offset) = part.initial + (part.offset == 16 ? -amount : amount);
        if (auto* update = At<Byte*>(node.entry, 0xc)) update[0x12] = 3;
        else reinterpret_cast<void (*)(Byte*, Byte*)>(0xae6b78)(panel.groups[part.group],node.entry);
    }
}
static bool Widen() {
    unsigned i = 0;
    for (const auto& part : segments) {
        Node node{};
        const u32 lookup[] = {part.key, 0};
        auto* group = panel.groups[part.group];
        reinterpret_cast<void (*)(Node*, Byte*, const u32*)>(0xae5ad8)(&node,group,lookup);
        if (!node.entry || node.group != group || At<u32>(node.entry, 0) != part.key) return false;
        auto* data = At<Byte*>(node.entry, 8);
        if (!data || At<float>(data, part.offset) != part.initial) return false;
        saved[i++] = {node.entry, data};
    }
    for (unsigned j = 0; j < 3; ++j) originX[j] = At<float>(panel.groups[j],0x28);
    cursorY = At<float>(panel.groups[1],0x2c);
    cursorZ = At<float>(panel.groups[1],0x30);
    ResizeSegments(64.f);
    return true;
}
static void RestoreWidth() {
    ResizeSegments(0.f);
    ShiftGroups(0.f);
    At<float>(panel.groups[1],0x2c) = cursorY;
    At<float>(panel.groups[1],0x30) = cursorZ;
    panel.groups[1][0x42] = 3;
}


static Byte* Group(u32 key) {
    auto* manager = *reinterpret_cast<Byte**>(0x1057534);
    if (!manager || !At<Byte*>(manager, 0x100)) return nullptr;
    const u32 lookup[] = {key, 0};
    return reinterpret_cast<Byte* (*)(Byte*, const u32*)>(0xc0f598)(manager, lookup);
}

static Node Find(Byte* group, u32 key) {
    Node node{};
    const u32 lookup[] = {key, 0};
    reinterpret_cast<void (*)(Node*, Byte*, const u32*)>(0xae5ce0)(&node, group, lookup);
    return node;
}

static bool Visible(Byte* group) {
    return group && (At<u32>(group, 0x44) & 0x400);
}
static void Show(Byte* group, bool visible) {
    if (group && Visible(group) != visible)
        reinterpret_cast<void (*)(Byte*, unsigned)>(0xae538c)(group, visible);
}

static u32& Tint(Node text) { return At<u32>(At<Byte*>(text.entry, 8), 0x38); }

static bool OpenPanel(Byte* ui) {
    constexpr u32 keys[] = {0x98295cb2, 0x7c54af15, 0x295699d5, 0x5e51a943};
    constexpr u32 names[] = {0x09991da3, 0x7e9e2d35, 0xe7977c8f, 0x90904c19,
                             0x0ef4d9ba, 0x79f3e92c, 0xe0fab896, 0x97fd8800};
    constexpr u32 values[] = {0x10822ce2, 0x67851c74, 0xfe8c4dce, 0x898b7d58,
                              0x17efe8fb, 0x60e8d86d, 0xf9e189d7, 0x8ee6b941};
    // The Options owner holds these text handles only while editing game settings.
    // A newly allocated group can already carry the visible bit.
    auto* owner = reinterpret_cast<Byte*>(0x108b9bc);
    for (unsigned i = 0; i < 16; ++i)
        if (At<u32>(owner, 0x4e4 + 4 * i)) return false;
    for (unsigned i = 0; i < 4; ++i) {
        auto* group = Group(keys[i]);
        if (!group || !At<Byte*>(group, 0x14)) return false;
        panel.groups[i] = group;
    }
    panel.title = Find(panel.groups[0], 0xe7105b47);
    if (!Bound(panel.title) || !Bound(At<Node>(ui, 0xa4))) return false;
    for (unsigned i = 0; i < 8; ++i) {
        panel.names[i] = Find(panel.groups[2], names[i]);
        panel.values[i] = Find(panel.groups[3], values[i]);
        if (!Bound(panel.names[i]) || !Bound(panel.values[i])) return false;
        panel.nameColors[i] = Tint(panel.names[i]);
        panel.valueColors[i] = Tint(panel.values[i]);
    }
    panel.titleColor = Tint(panel.title);
    panel.mask = At<u32>(ui, 0x50);
    panel.visible = 0;
    for (unsigned i = 0; i < 20; ++i)
        if (Visible(At<Byte*>(ui, 4 * i))) panel.visible |= 1u << i;
    widened = Widen();
    panel.active = true;
    return true;
}

static void ClosePanel() {
    if (!panel.active) return;
    auto* ui = reinterpret_cast<Byte*>(0x108f608u);
    if (ui[0x155]) {
        if (widened) RestoreWidth();
        for (auto* group : panel.groups) Show(group, false);
        Tint(panel.title) = panel.titleColor;
        for (unsigned i = 0; i < 8; ++i) {
            Tint(panel.names[i]) = panel.nameColors[i];
            Tint(panel.values[i]) = panel.valueColors[i];
        }
        At<u32>(ui, 0x50) = panel.mask;
        for (unsigned i = 0; i < 20; ++i)
            Show(At<Byte*>(ui, 4 * i), (panel.visible >> i) & 1);
    }
    RestoreText();
    widened = false;
    panel.active = false;
}

static void OptionText(LastText& last, Node node, const char16_t* text, u32 color) {
    WriteChanged(last, node, text, color);
    reinterpret_cast<void (*)(Byte*, unsigned)>(0xae75c4)(At<Byte*>(node.entry, 8), *text != 0);
}

static void Paint(Byte* owner, Byte* ui, Node* rows, unsigned lang) {
    owner[0x45c] = owner[0x45d] = 0;
    if (page.level == Entry) {
        ClosePanel();
        // Native cursor refresh can restore Item Pouch in the same text buffer.
        // Only the first entry needs a fresh caption on each dispatch.
        painted.names[0] = {};
        for (unsigned i = 0; i < 8; ++i)
            WriteChanged(painted.names[i], rows[i], i == 0 ? u"Mod" : i == 2 ? TextOf(Guide, lang) :
                         i == 3 ? TextOf(Pages, lang) : u"", i ? grey : white);
        // The stock dispatch overwrites both number nodes before this hook.
        Write(At<Node>(ui, 0xa4), u"3");
        Write(At<Node>(ui, 0xac), u"3");
        auto* cursor = At<Byte*>(ui, 0x14);
        At<float>(cursor, 0x28) = At<float>(cursor, 0x2c) = 0;
        Help(Description(Mod, lang));
        return;
    }

    // Keep the stock page arrows and number group only when paging through QoL.
    const bool paging = page.level == Quality;
    At<u32>(ui, 0x50) = paging ? 1u << 19 : 0;
    for (unsigned i = 0; i < 20; ++i)
        Show(At<Byte*>(ui, i * 4), paging && i == 19);
    if (paging) {
        Write(At<Node>(ui, 0xa4), u"2");
        Write(At<Node>(ui, 0xac), page.page ? u"2" : u"1");
    }
    for (auto* group : panel.groups) {
        if (!Visible(group)) painted = {};
        reinterpret_cast<void (*)(Byte*, unsigned, unsigned)>(0xae6374)(group, 1, 0x22);
        Show(group, true);
    }
    auto* cursor = panel.groups[1];
    if (widened) ShiftGroups(64.f);
    else At<float>(cursor, 0x28) = 0.f;
    At<float>(cursor, 0x2c) = -18.f * page.row;
    At<float>(cursor, 0x30) = 22.f;
    cursor[0x42] = 3;
    const auto heading = TextOf(paging ? QolFolder : page.level == ChargeBlade ? GpFolder : Mod, lang);
    OptionText(painted.title, panel.title, heading, yellow);
    const u32 pending = Read(request), on = Read(enabled), present = Read(available);
    const u32 denied = Read(refused), dirty = Read(unsaved);
    const auto selected = Item(page.row);
    const auto* hint = Description(selected, lang);
    for (unsigned i = 0; i < 8; ++i) {
        if (i >= Length()) {
            OptionText(painted.names[i], panel.names[i], u"", white);
            OptionText(painted.values[i], panel.values[i], u"", white);
            continue;
        }
        const unsigned id = Item(i);
        if (Numeric(id)) {
            OptionText(painted.names[i], panel.names[i], TextOf(id, lang), white);
            OptionText(painted.values[i], panel.values[i], NumberValue(id), green);
            continue;
        }
        if (id >= count) {
            OptionText(painted.names[i], panel.names[i], TextOf(id, lang), white);
            OptionText(painted.values[i], panel.values[i], u">", green);
            continue;
        }
        const u32 bit = 1u << id;
        const bool missing = !(present & bit);
        if (i == page.row && pending != id + 1) {
            if (missing) hint = TextOf(Unavailable, lang);
            else if (denied & bit) hint = TextOf(Refused, lang);
            else if (dirty & bit) hint = TextOf(SaveError, lang);
        }
        const auto* value = pending == id + 1 ? u"..." : missing ? (id == Damage ? ModernDamageBootText() : u"-") :
                            (denied & bit) ? u"!" : TextOf(on & bit ? On : Off, lang);
        OptionText(painted.names[i], panel.names[i], TextOf(id, lang), missing ? grey : white);
        OptionText(painted.values[i], panel.values[i], value, ((denied | dirty) & bit) ? yellow :
                   missing ? grey : on & bit ? green : 0xffb6a993);
    }
    if (selected == Damage && hint == Description(Damage, lang) &&
        lang <= 5 && ModernDamageRoute()) {
        static char16_t routeHints[6][44];
        static unsigned previous[6];
        auto* extra = routeHints[lang];
        const unsigned progress = ModernDigitsProgress();
        if (previous[lang] != progress) {
            painted.help = {};
            previous[lang] = progress;
        }
        unsigned n = 0;
        if (progress && lang == 1) hint = u"Show damage on the\ntop screen.";
        while (n < 37 && hint[n]) { extra[n] = hint[n]; ++n; }
        const char16_t* code = ModernDamageRoute();
        extra[n++] = u' ';
        extra[n++] = code[0];
        extra[n++] = code[1];
        if (progress) {
            extra[n++] = u'-';
            extra[n++] = char16_t(u'0' + progress / 10);
            extra[n++] = char16_t(u'0' + progress % 10);
        }
        extra[n] = 0;
        hint = extra;
    }
    Help(hint);
}

static bool Context(Byte* owner) {
    return Read(ready) && owner == reinterpret_cast<Byte*>(0x108b9bc) &&
           !owner[0] && (owner[5] == 1 || owner[5] == 2) && owner[0x10] == 2 &&
           owner[0x11] < 2 && At<u32>(owner, 0x1d0);
}
extern "C" void StartModReset() {
    if (page.level != Stock || panel.active) painted = {};
    ClosePanel();
    RestoreText();
    page = {};
    helpCursor = {};
}
extern "C" void StartModRelease(Byte* ui) {
    if (ui == reinterpret_cast<Byte*>(0x108f608u)) StartModReset();
}
extern "C" int StartModCount(Byte* owner) {
    Node rows[8]{};
    if (Context(owner) && StartMenuLocale() &&
        Resolve(reinterpret_cast<Byte*>(0x108f608u), rows)) return 3;
    return At<signed char>(owner, 0x10);
}
static void Leave(Byte* owner, unsigned dest) {
    StartModReset();
    owner[0x11] = dest;
    // This routine updates the page flags and falls through to the native
    // rebuild, including the six/seven/eight-row clamp and text table.
    reinterpret_cast<void (*)(Byte*, unsigned)>(0x5e7fe4)(owner, dest);
    reinterpret_cast<void (*)(Byte*, unsigned)>(0x5f49e8)(owner, At<unsigned short>(owner, 0x14));
    const auto item = reinterpret_cast<unsigned (*)(Byte*)>(0x600630)(owner);
    reinterpret_cast<void (*)(unsigned)>(0x60fc04)(item);
    owner[0x45c] = owner[0x45d] = 1;
}

static void Sound(unsigned effect) {
    if (auto* audio = *reinterpret_cast<Byte**>(0xfccd6c))
        reinterpret_cast<void (*)(Byte*, unsigned)>(0x312928)(audio, effect);
}

extern "C" bool StartModInput(Byte* owner, unsigned keys) {
    const unsigned lang = StartMenuLocale();
    if (!Context(owner) || !lang || !owner[7] || !At<u32>(owner, 0x440)) {
        const bool owned = page.level != Stock;
        StartModReset();
        return owned;
    }
    const unsigned original = owner[0x11];
    const unsigned horizontal = keys & 12;
    const bool entering = page.level == Stock;
    if (entering && ((keys & 0x30) || horizontal != (original ? 8u : 4u))) return false;

    auto* ui = reinterpret_cast<Byte*>(0x108f608u);
    Node rows[8]{};
    if (!Resolve(ui, rows)) {
        if (!entering) Leave(owner, original);
        return !entering;
    }
    if (entering) {
        Sound(7);
        page = {Entry, 0, 0, 0};
    } else if (keys & 0x20) {
        Sound(2);
        if (page.level == Entry) {
            Leave(owner, original);
            return true;
        }
        const Level back = page.level == Categories ? Entry : Categories;
        page = {back, page.level == Quality ? 2u : 0u, 0, 0};
    } else if (page.level == Categories && Numeric(Item(page.row)) &&
               ((keys & 0x10) || horizontal == 4 || horizontal == 8)) {
        Native123::FontValue(Item(page.row) == FontSize, horizontal == 4 ? -1 : 1);
        Sound(4);
    } else if (keys & 0x10) {
        const unsigned item = Item(page.row);
        if (item == fixedId) return true;  // Read-only, even on activation failure.
        const bool allowed = item == Mod ? OpenPanel(ui) :
                             item >= count || (!Read(request) && (Read(available) & (1u << item)));
        Sound(allowed ? 1 : 3);
        if (item == Mod) {
            if (allowed) page = {Categories, 0, 0, 0};
            else { Paint(owner, ui, rows, lang); Help(TextOf(Unavailable, lang)); return true; }
        }
        else if (item == GpFolder) page = {ChargeBlade, 0, 0, 0};
        else if (item == QolFolder) page = {Quality, 0, 0, 0};
        else if (allowed)
            Publish(request, item + 1);
    } else if (horizontal == 4 || horizontal == 8) {
        if (page.level == Entry || page.level == Quality) Sound(7);
        if (page.level == Entry) {
            Leave(owner, horizontal == 4 ? 1 : 0);
            return true;
        }
        if (page.level == Quality) {
            page.page = (page.page + (horizontal == 4 ? qolPages - 1 : 1)) % qolPages;
            if (page.row >= Length()) page.row = Length() - 1;
        }
    } else if (keys & 3) {
        const unsigned n = Length();
        if (n > 1) Sound(4);
        page.row = (page.row + (keys & 1 ? n - 1 : 1)) % n;
    }
    if (!page.ticks) painted = {};
    if (!(page.ticks++ % 12)) Publish(refresh, 1);
    Paint(owner, ui, rows, lang);
    return true;
}
} // namespace StartMenu
} // namespace CTRPluginFramework
