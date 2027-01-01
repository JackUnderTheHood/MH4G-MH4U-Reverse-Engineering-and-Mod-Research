#pragma once
extern "C" const char16_t* ModernDamageBootText();
extern "C" const char16_t* ModernDamageRoute();
extern "C" unsigned ModernDigitsProgress();

// Included immediately after feature_settings.inc in the combined plugin.
// The menu thread owns entries, hook activation and switch settings.
// Equipment transmog has a status row only. Its old bit is reserved.
namespace CTRPluginFramework {
namespace StartMenu {
using Byte = unsigned char;
using Id = FeatureSettings::Id;
extern "C" unsigned StartMenuLocale();
extern "C" bool transmogEnabled;
extern "C" void StartModInputHook(), StartModCountHook(), StartModOpenHook(), StartModReleaseHook();
extern "C" bool RejectOverlay() { return false; }
constexpr unsigned count = static_cast<unsigned>(Id::Count);
static_assert(count == 23, "Review the native menu when adding a setting");
enum Text : unsigned {
    GpFolder = count, QolFolder, Mod, Guide, Pages, Unavailable, SaveError, Refused, On, Off
};
struct Label { const char16_t* ja; const char16_t* zh; };
constexpr Label labels[] = {
    {u"高速変形斬りGP", u"快速变形斩GP"},
    {u"溜め二連斬りGP", u"蓄力二连斩GP"},
    {u"GP光輪効果", u"GP光圈特效"},
    {u"極限強化・生命", u"极限强化生命"},
    {u"斬れ味全回復と∞砥石", u"磨刀满锋利度和∞磨刀石"},
    {u"地図常時表示", u"常驻地图"},
    {u"千里眼と観察眼", u"千里眼加观察眼"},
    {},
    {u"寒さ無効", u"耐寒"},
    {u"暑さ無効", u"耐暑"},
    {u"連続採取", u"连续采集"},
    {u"調合成功率100%", u"调合成功率100%"},
    {u"抗竜石・心撃5分", u"抗龙石心击5分钟"},
    {},
    {u"回避で研ぎを中断", u"翻滚取消磨刀"},
    {u"高難度クエスト常時表示", u"常驻高难度任务"},
    {u"開始演出スキップ", u"跳过任务开场"},
    {u"移動中のアイテム使用", u"移动使用道具"},
    {u"ライズ風斬れ味ゲージ", u"崛起斩味条"},
    {u"超出力→高出力", u"超解取消成大解"},
    {u"小型モンスターの退避", u"小型怪物撤离"},
    {u"装備の外見変更", u"装备幻化"},
    {u"チャージアックスGP", u"盾斧GP"},
    {u"QoL", u"QoL"},
    {u"Mod", u"Mod"},
    {u"A 決定  B 戻る", u"A 确定  B 返回"},
    {u"左右でページ切替", u"左右翻页"},
    {u"使用不可", u"不可用"},
    {u"保存失敗", u"保存失败"},
    {u"切替失敗", u"切换失败"},
    {u"ON", u"开"}, {u"OFF", u"关"},
};
static_assert(sizeof(labels) / sizeof(Label) == Off, "Menu translation table");
constexpr Label detail[] = {
    {u"高速変形斬りにガード判定を追加。\nタイミングが合うと攻撃を防ぎます。", u"快速变形斩过程中增加防御判定。\n时机合适时能挡住攻击。"},
    {u"チャージアックスの溜め中に\nガード判定が加わり、攻撃を防げます。", u"盾斧蓄力时增加防御判定。\n蓄力期间可以挡住攻击。"},
    {u"チャージアックスのGP成功時に\n光輪を表示し、効果音を鳴らします。", u"成功触发盾斧GP时，\n显示光圈并播放提示音。"},
    {u"極限強化【生命】の発動時、与えた\nダメージの7.5%を回復（最低1）。", u"极限强化生命触发时，\n回复伤害量的7.5%，最少1点。"},
    {u"一度研ぐと斬れ味が全回復。クエスト中\n通常の砥石がない時は無限砥石を支給。", u"一次磨刀恢复全部锋利度。\n任务中无普通磨刀石时提供无限磨刀石。"},
    {u"地図を持っていなくても\nクエスト中に地図を表示します。", u"即使背包里没有地图，\n任务中也能查看地图。"},
    {u"地図に大型モンスターの位置を表示し、\n捕獲できる時期を知らせます。", u"在地图上标记大型怪物的位置，\n并提示何时可以捕获。"},
    {},
    {u"寒さでスタミナ上限が通常より早く\n低下するのを防ぎます。", u"防止寒冷环境加速降低耐力上限。"},
    {u"暑さで体力が徐々に減るのを防ぎます。", u"防止炎热环境持续扣减体力。"},
    {u"A長押しで採取・剥ぎ取り・採掘・\n虫捕りを継続。採掘と虫捕りは道具不要", u"长按A连续采集、挖矿、捕虫或剥取。\n挖矿和捕虫无需工具。"},
    {u"調合の成功率が100%になります。\n必要な素材と完成数は変わりません。", u"调合成功率提高至100%。\n所需素材和产出数量保持原样。"},
    {u"抗竜石・心撃の効果時間を\n5分に延長します。", u"将抗龙石・心击的持续时间\n延长到5分钟。"},
    {},
    {u"研ぎ中に方向を選びBで回避して中断。\n研ぎ終えると斬れ味が回復します。", u"磨刀时按B翻滚取消，可指定方向。\n完成磨刀才会恢复锋利度。"},
    {u"集会所・大老殿の解放済み高難度を\n常時表示。受注一覧を開き直すと反映。", u"集会所和大老殿常驻已解锁的\n高难度任务。重新打开任务列表生效。"},
    {u"クエスト開始時の省略可能な演出を\nSTARTでスキップできます。", u"任务开场出现可跳过的演出时，\n按START即可跳过。"},
    {u"移動中に飲食・粉塵を使用。回避で中断\nできます。回復薬は徐々に効きます。", u"喝药、进食和用粉尘时可以移动。\n翻滚可中断，回复药逐渐生效。"},
    {u"斬れ味を段階ごとに色分けします。\n低下や回復時に剣の枠が点滅します。", u"分段显示各档斩味。\n降档或恢复时，剑框会闪烁提示。"},
    {u"方向指定タイプに関係なく、超高出力の\n構え中にパッド下＋Xで高出力へ。", u"无视方向指定类型。盾斧超解准备时，\n摇杆向下并按X，即可改为大解。"},
    {u"大型に狙われると小型が退避します。\n同種のボスがいると一部は残ります。", u"大型怪物锁定猎人后，小型怪物撤离。\n同族首领在场时，部分小怪会留下。"},
    {u"装備の重ね着は常に有効です。\nアイテムボックスで設定・解除。", u"装备幻化始终开启。\n可在道具箱中设置或清除外观。"},
    {u"変形斬りと溜め斬りのガード判定、\nGP成功時の光輪を個別に設定します。", u"分别设置变形斩、蓄力斩的防御判定\n以及GP成功时的光圈特效。"},
    {u"研ぎ・採取・調合などを設定します。\n十字ボタンの左右でページ切替。", u"设置磨刀、采集、调合等便利功能。\n按左右方向键切换页面。"},
    {u"AでMod設定を開きます。\n切り替えるたびに自動で保存します。", u"按A进入Mod设置。\n每次切换后自动保存。"}
};
static_assert(sizeof(detail) / sizeof(Label) == Mod, "One help entry per choice");
constexpr unsigned fixedId = unsigned(Id::HeadTransmog);
constexpr u32 fixedBit = 1u << fixedId;

#define MODERN_JPN
#include "damage_panel.inc"
constexpr unsigned root[] = {GpFolder, unsigned(Id::LifeHoning), QolFolder, unsigned(Id::HeadTransmog), Damage, FontSize, FontWeight};
constexpr Id gp[] = {Id::FastMorph, Id::ChargedSlash, Id::CircularEffect};
constexpr Id qol[] = {
    Id::Whetstone, Id::SharpeningRoll, Id::Map, Id::TrackingAndCapture, Id::Cold,
    Id::Heat, Id::Gathering, Id::Combination, Id::Drive, Id::AdvancedQuests,
    Id::QuestIntroSkip, Id::MovingItems, Id::SharpnessHud, Id::DirectionalControl, Id::SmallMonsterRetreat
};
constexpr unsigned perPage = 8, qolCount = sizeof(qol) / sizeof(Id);
constexpr unsigned qolPages = (qolCount + perPage - 1) / perPage;
static_assert(qolPages == 2, "Update the Options page counter");

static u32 ready, request, refresh, available, enabled, refused, unsaved;
static u32 Read(const u32& value) { return __atomic_load_n(&value, __ATOMIC_ACQUIRE); }
static void Publish(u32& dest, u32 value) { __atomic_store_n(&dest, value, __ATOMIC_RELEASE); }

static void Snapshot() {
    u32 present = 0, active = 0, failed = 0, dirty = 0;
    for (unsigned i = 0; i < count; ++i) {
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
    if (ticket && ticket <= count && ticket != fixedId + 1) {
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

struct Route { u32 site, word, next; void (*handler)(); };
static constexpr Route routes[] = {
    {0x005d0adc, 0xe92d41f0, 0xe1a04000, StartModOpenHook},
    {0x0057a7dc, 0xe92d41f0, 0xe1a06000, StartModReleaseHook},
    {0x005f1010, 0xe1d021d0, 0xe3a080f0, StartModCountHook},
    {0x005dfda4, 0xe3150020, 0x0a000036, StartModInputHook}
};
static Hook hooks[sizeof(routes) / sizeof(Route)];
static void Install(PluginMenu& menu) {
    // Normalize the former OFF bit in memory. Do not write settings on load.
    FeatureSettings::preference.enabledBits |= fixedBit;
    for (const auto& path : routes)
        if (!SharedAdapter::NativeWord(path.site, path.word) ||
            !SharedAdapter::NativeWord(path.site + 4, path.next)) return;
    unsigned i = 0;
    for (const auto& path : routes)
        if (!SharedAdapter::AttachReplay(hooks[i++], path.site, path.word,
                                        reinterpret_cast<u32>(path.handler))) return;
    menu.Callback(StartModPump);
    Publish(ready, 1);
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
    if (!ui[0x176] || !group || !At<Byte*>(ui, 0x14)) return false;
    const auto current = At<Node>(ui, 0xb0);
    if (!Bound(current) || At<u32>(current.entry, 0) != 0xcb37923a) return false;
    constexpr u32 keys[] = {0xafee1617, 0xd8e92681, 0x41e0773b, 0x36e747ad,
                            0xa883d20e, 0xdf84e298, 0x468db322, 0x318a83b4};
    reinterpret_cast<void (*)(Node*, Byte*)>(0xacecc8)(rows, group);
    for (unsigned i = 0; i < 8; ++i) {
        if (i) reinterpret_cast<void (*)(Node*, Node*)>(0xce60f4)(rows + i, rows + i - 1);
        if (rows[i].group != group || !Bound(rows[i]) || At<u32>(rows[i].entry, 0) != keys[i])
            return false;
    }
    return true;
}

constexpr u32 white = 0xfff0f0f0, yellow = 0xff53daff, green = 0xff8deb98, grey = 0xffbdbdbd;
static void Write(Node node, const char16_t* first, const char16_t* second = u"", u32 color = white) {
    char16_t line[48]{};
    u32 format[96]{};
    unsigned n = 0;
    while (*first && n < 47) line[n++] = *first++;
    while (*second && n < 47) line[n++] = *second++;
    At<u32>(At<Byte*>(node.entry, 8), 0x38) = color;
    reinterpret_cast<void (*)(Byte*, Byte*, const char16_t*, u32, const u32*)>(0xacdd50)(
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
static const char16_t* TextOf(unsigned key, unsigned lang) {
    if (key == Damage || Numeric(key)) return NumberStrings(lang).title[NumberIndex(key)];
    if (key >= GpFolder) --key;
    return lang == 2 ? labels[key].zh : labels[key].ja;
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
    auto* help = reinterpret_cast<Byte*>(0x0107bfb8u);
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
    return lang == 2 ? detail[id].zh : detail[id].ja;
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

static Byte* Group(u32 key) {
    auto* manager = *reinterpret_cast<Byte**>(0x01037ea0);
    if (!manager || !At<Byte*>(manager, 0x100)) return nullptr;
    const u32 lookup[] = {key, 0};
    return reinterpret_cast<Byte* (*)(Byte*, const u32*)>(0xbf544c)(manager, lookup);
}

static Node Find(Byte* group, u32 key) {
    Node node{};
    const u32 lookup[] = {key, 0};
    reinterpret_cast<void (*)(Node*, Byte*, const u32*)>(0xaceb94)(&node, group, lookup);
    return node;
}

static bool Visible(Byte* group) {
    return group && (At<u32>(group, 0x44) & 0x400);
}
static void Show(Byte* group, bool visible) {
    if (group && Visible(group) != visible)
        reinterpret_cast<void (*)(Byte*, unsigned)>(0xace240)(group, visible);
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
    auto* owner = reinterpret_cast<Byte*>(0x0106c224);
    for (unsigned i = 0; i < 16; ++i)
        if (At<u32>(owner, 0x4e4 + 4 * i)) return false;
    for (unsigned i = 0; i < 4; ++i) {
        auto* group = Group(keys[i]);
        if (!group || !At<Byte*>(group, 0x14)) return false;
        panel.groups[i] = group;
    }
    panel.title = Find(panel.groups[0], 0xe7105b47);
    if (!Bound(panel.title) || !Bound(At<Node>(ui, 0xa8))) return false;
    for (unsigned i = 0; i < 8; ++i) {
        panel.names[i] = Find(panel.groups[2], names[i]);
        panel.values[i] = Find(panel.groups[3], values[i]);
        if (!Bound(panel.names[i]) || !Bound(panel.values[i])) return false;
        panel.nameColors[i] = Tint(panel.names[i]);
        panel.valueColors[i] = Tint(panel.values[i]);
    }
    panel.titleColor = Tint(panel.title);
    panel.mask = At<u32>(ui, 0x54);
    panel.visible = 0;
    for (unsigned i = 0; i < 21; ++i)
        if (Visible(At<Byte*>(ui, 4 * i))) panel.visible |= 1u << i;
    panel.active = true;
    return true;
}

static void ClosePanel() {
    if (!panel.active) return;
    auto* ui = reinterpret_cast<Byte*>(0x0106e7c4u);
    if (ui[0x176]) {
        for (auto* group : panel.groups) Show(group, false);
        Tint(panel.title) = panel.titleColor;
        for (unsigned i = 0; i < 8; ++i) {
            Tint(panel.names[i]) = panel.nameColors[i];
            Tint(panel.values[i]) = panel.valueColors[i];
        }
        At<u32>(ui, 0x54) = panel.mask;
        for (unsigned i = 0; i < 21; ++i)
            Show(At<Byte*>(ui, 4 * i), (panel.visible >> i) & 1);
    }
    panel.active = false;
}

static void OptionText(LastText& last, Node node, const char16_t* text, u32 color) {
    WriteChanged(last, node, text, color);
    reinterpret_cast<void (*)(Byte*, unsigned)>(0xad0478)(At<Byte*>(node.entry, 8), *text != 0);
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
        Write(At<Node>(ui, 0xa8), u"3");
        Write(At<Node>(ui, 0xb0), u"3");
        auto* cursor = At<Byte*>(ui, 0x14);
        At<float>(cursor, 0x28) = At<float>(cursor, 0x2c) = 0;
        Help(Description(Mod, lang));
        return;
    }

    // Keep the stock page arrows and number group only when paging through QoL.
    const bool paging = page.level == Quality;
    At<u32>(ui, 0x54) = paging ? 1u << 19 : 0;
    for (unsigned i = 0; i < 21; ++i)
        Show(At<Byte*>(ui, i * 4), paging && i == 19);
    if (paging) {
        Write(At<Node>(ui, 0xa8), u"2");
        Write(At<Node>(ui, 0xb0), page.page ? u"2" : u"1");
    }
    for (auto* group : panel.groups) {
        if (!Visible(group)) painted = {};
        reinterpret_cast<void (*)(Byte*, unsigned, unsigned)>(0xacf228)(group, 1, 0x22);
        Show(group, true);
    }
    auto* cursor = panel.groups[1];
    At<float>(cursor, 0x28) = 0.f;
    At<float>(cursor, 0x2c) = -18.f * page.row;
    At<float>(cursor, 0x30) = 22.f;
    cursor[0x42] = 3;
    const auto heading = paging ? u"QoL" : page.level == ChargeBlade ? u"盾斧GP" : u"Mod";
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
        
        while (n < 37 && hint[n]) { extra[n] = hint[n]; ++n; }
        const char16_t* code = ModernDamageRoute();
        extra[n++] = progress ? u'\n' : u' ';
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
    return Read(ready) && owner == reinterpret_cast<Byte*>(0x0106c224) &&
           !owner[0] && (owner[5] == 1 || owner[5] == 2) && owner[0x10] == 2 &&
           owner[0x11] < 2 && At<u32>(owner, 0x1d0);
}
extern "C" void StartModReset() {
    if (page.level != Stock || panel.active) painted = {};
    ClosePanel();
    page = {};
}
extern "C" void StartModRelease(Byte* ui) {
    if (ui == reinterpret_cast<Byte*>(0x0106e7c4u)) StartModReset();
}
extern "C" int StartModCount(Byte* owner) {
    Node rows[8]{};
    if (Context(owner) && StartMenuLocale() &&
        Resolve(reinterpret_cast<Byte*>(0x0106e7c4u), rows)) return 3;
    return At<signed char>(owner, 0x10);
}
static void Leave(Byte* owner, unsigned dest) {
    StartModReset();
    owner[0x11] = dest;
    // This routine updates the page flags and falls through to the native
    // rebuild, including the six/seven/eight-row clamp and text table.
    reinterpret_cast<void (*)(Byte*, unsigned)>(0x5d10c4)(owner, dest);
    reinterpret_cast<void (*)(Byte*, unsigned)>(0x5ddb14)(owner, At<unsigned short>(owner, 0x14));
    const auto item = reinterpret_cast<unsigned (*)(Byte*)>(0x5e9638)(owner);
    reinterpret_cast<void (*)(unsigned)>(0x5f8da8)(item);
    owner[0x45c] = owner[0x45d] = 1;
}

static void Sound(unsigned effect) {
    if (auto* audio = *reinterpret_cast<Byte**>(0x00fad88c))
        reinterpret_cast<void (*)(Byte*, unsigned)>(0x30d544)(audio, effect);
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

    auto* ui = reinterpret_cast<Byte*>(0x0106e7c4u);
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
