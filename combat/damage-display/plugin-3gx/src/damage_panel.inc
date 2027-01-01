// Added to the existing Options panel. Settings slot 21 stays read-only.
constexpr unsigned Damage = static_cast<unsigned>(Id::DamageDisplay);
constexpr unsigned FontSize = 40, FontWeight = 41;
static_assert(Damage == 22, "Keep the existing western and JPN switch IDs");
struct NumberText { const char16_t* title[3]; const char16_t* note[3]; };
static const NumberText& NumberStrings(unsigned lang) {
    static constexpr NumberText rows[] = {
#ifdef MODERN_JPN
        {{u"ダメージ表示", u"ダメージ文字サイズ", u"ダメージ文字の太さ"},
         {u"上画面にダメージを表示します。", u"左右で文字サイズを変更します。\n6-18", u"左右で文字の太さを変更します。\n1-5"}},
        {{u"伤害数字", u"伤害数字大小", u"伤害数字粗细"},
         {u"在上屏显示伤害数字。", u"左右调整数字大小。\n范围 6-18", u"左右调整数字粗细。\n范围 1-5"}},
#else
        {{u"Damage Numbers", u"Damage Number Font Size", u"Damage Number Font Weight"},
         {u"Show damage on\nthe top screen.", u"Left/right to set\nsize (6-18).", u"Left/right to set\nweight (1-5)."}},
        {{u"Affichage des dégâts", u"Taille des chiffres", u"Épaisseur des chiffres"},
         {u"Voir les dégâts\nen haut.", u"Gauche/droite :\ntaille (6-18).", u"Gauche/droite :\népaisseur (1-5)."}},
        {{u"Mostrar daño", u"Tamaño de cifras", u"Grosor de cifras"},
         {u"Muestra el daño\narriba.", u"Izq./der. para\ntamaño (6-18).", u"Izq./der. para\ngrosor (1-5)."}},
        {{u"Schaden anzeigen", u"Zifferngröße", u"Strichstärke"},
         {u"Schaden oben\nanzeigen.", u"Links/rechts für\nGröße (6-18).", u"Links/rechts für\nStärke (1-5)."}},
        {{u"Mostra danni", u"Dimensione cifre", u"Spessore cifre"},
         {u"Mostra i danni\nin alto.", u"Sinistra/destra:\ndimensione (6-18).", u"Sinistra/destra:\nspessore (1-5)."}},
#endif
    };
    return rows[lang && lang <= sizeof(rows)/sizeof(rows[0]) ? lang - 1 : 0];
}
static unsigned NumberIndex(unsigned key) { return key == Damage ? 0u : key == FontSize ? 1u : 2u; }
static bool Numeric(unsigned key) { return key == FontSize || key == FontWeight; }
static const char16_t* NumberValue(unsigned key) {
    static constexpr const char16_t* values[] = {
        u"0",u"1",u"2",u"3",u"4",u"5",u"6",u"7",u"8",u"9",
        u"10",u"11",u"12",u"13",u"14",u"15",u"16",u"17",u"18"
    };
    const unsigned index = Native123::FontValue(key == FontSize, 0);
    return index < 19 ? values[index] : u"-";
}
