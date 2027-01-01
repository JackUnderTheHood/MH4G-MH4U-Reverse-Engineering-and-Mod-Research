// Keep menu IDs separate from the 23 legacy settings.
constexpr unsigned ValorChoice = 42, StockLightChoice = 48;
constexpr unsigned PhialChoice = 49, RedChoice = 50, ArtEnableChoice = 52;
constexpr unsigned SpinChoice = 55;
constexpr unsigned NoChoice = ~0u;
static bool SessionChoice(unsigned id) {
    return id == ValorChoice || (id >= StockLightChoice && id <= RedChoice) || id == ArtEnableChoice || id == SpinChoice;
}
static unsigned SessionValue(unsigned id) {
    if (id == SpinChoice) return ValorED::SpinLight();
    if (id == PhialChoice) return ValorED::PhialLight();
    if (id == RedChoice) return ValorED::RedMode();
    if (id == ArtEnableChoice) return ValorED::ArtsEnabled();
    if (id == StockLightChoice) return ValorED::StockLight();
    return id == ValorChoice ? ValorED::Choice(false) : NoChoice;
}
// Only the two mutually exclusive styles survive a restart.
// Keep the low 23 legacy IDs, original record size, checksum and slot rotation.
// Both extension bits must be known. Unknown, partial or conflicting values
// fall back to stock. Loading a style never commits a preference.
static_assert(FeatureSettings::count <= 30, "Review reserved style bits");
constexpr u32 styleValor = 1u << 30, styleHybrid = 1u << 31;
constexpr u32 styleMask = styleValor | styleHybrid;
static u32 styleSaveError;

static void RestoreBladeStyle() {
    const auto& p = FeatureSettings::preference;
    if ((p.knownBits & styleMask) != styleMask) return;
    const u32 style = p.enabledBits & styleMask;
    if (style == styleValor) ValorED::ChangeChoice(ValorChoice);
    if (style == styleHybrid) ValorED::ChangeChoice(RedChoice);
}

static void StoreBladeStyle(unsigned ticket) {
    if (ticket != ValorChoice + 1 && ticket != RedChoice + 1) return;
    const u32 full = SessionValue(ValorChoice), mixed = SessionValue(RedChoice);
    if (full > 1 || mixed > 1 || (full && mixed)) return;
    auto& p = FeatureSettings::preference;
    const auto previous = p;
    p.knownBits |= styleMask;
    p.enabledBits = (p.enabledBits & ~styleMask) | (full ? styleValor : mixed ? styleHybrid : 0u);
    const bool ok = FeatureSettings::Save();
    if (!ok) p = previous;
    __atomic_store_n(&styleSaveError, !ok, __ATOMIC_RELEASE);
}

static const char16_t* SessionTitle(unsigned id, unsigned lang) {
    if (id == ValorChoice) return lang == 2 ? u"勇气盾斧" : u"ブレイヴ盾斧";
    if (id == StockLightChoice) return lang == 2 ? u"MHXX蓄力斩特效" : u"MHXX溜め斬りの光";
    if (id == ArtEnableChoice) return lang == 2 ? u"狩猎技能" : u"狩技";
    if (id == SpinChoice) return lang == 2 ? u"旋转特效" : u"盾の回転エフェクト";
    if (id == PhialChoice) return lang == 2 ? u"MHXX带瓶挥斧特效" : u"MHXX解放斬りの光跡";
    if (id == RedChoice) return lang == 2 ? u"勇气+4G混合模式" : u"ブレイヴ+4G混合モード";
    return u"";
}
static const char16_t* SessionHint(unsigned id, unsigned lang) {
    if (id == ValorChoice)
        return lang == 2 ? u"开启时关闭勇气+4G混合模式。\n首次默认关闭，切换后自动保存。"
                         : u"オンにすると混合モードを解除。\n初期設定はオフ。変更を保存します。";
    if (id == StockLightChoice)
        return lang == 2 ? u"关闭勇气盾斧时，\n蓄力斩显示红光。"
                         : u"ブレイヴ盾斧がオフの時に\n溜めの赤い光を表示します。";
    if (id == SpinChoice)
        return lang == 2 ? u"盾锯和超解的盾牌旋转特效"
                         : u"チェインソーサーと超高出力の\n盾の回転エフェクト。";
    if (id == PhialChoice)
        return lang == 2 ? u"有瓶解放时显示挥斧光效。\n原版与勇气模式均有效。"
                         : u"ビン消費時に斧が光跡を描きます。\n通常の盾斧でも有効です。";
    if (id == RedChoice)
        return lang == 2 ? u"开启时关闭勇气盾斧。\n红蓝交替时可滑步、二三解循环。"
                         : u"赤盾でステップと解放斬りⅢを追加。\nブレイヴ盾斧とは併用できません。";
    return lang == 2 ? u"在道具箱安装狩技和设置按键。\n关闭后保留配置，清空狩技槽。"
                     : u"アイテムボックスで狩技を設定。\nオフでゲージを消去。設定は保持。";
}
static const char16_t* SessionLabel(unsigned id, unsigned value, unsigned lang) {
    if (value == NoChoice) return u"-";
    (void)id;
    if (!value) return lang == 2 ? u"关" : u"OFF";
    return lang == 2 ? u"开" : u"ON";
}
