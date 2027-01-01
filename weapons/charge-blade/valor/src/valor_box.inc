// Bind only inside the paired, localized Item Box. Native category IDs
// remain 0..6, including the original Equipment Sets and Appearance.
namespace {
struct HunterArtBox {
    Byte* owner;
    Node label, original, back[2], border[3], stock[5], lines[8];
    float top, originalY, transformY;
    Byte previous, slot;
    bool hover, page, picker, blade;
};
HunterArtBox artBox{};
constexpr Word artQueue = 0x1d64;
constexpr Word artSubpage = 0x20;
constexpr Word artTopText = 0x10;

void MoveAppearanceText(const HunterArtBox& box, bool down) {
    auto* data = At<Byte*>(box.original.entry, 8);
    const float offset = down ? -18.f : 0.f;
    At<float>(data, 0x1c) = box.originalY + offset;
    At<float>(At<Byte*>(data, 0), 4) = box.transformY + offset;
    Refresh(box.original, At<Byte*>(box.original.entry, 0x14));
}

bool BoxHasChargeBlade() {
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!character) return false;
    const auto slot = EquippedSlot(character, weaponPart);
    if (slot >= 1500 || slot >= Capacity(character)) return false;
    const auto* weapon = character + 0x179a + slot * 28;
    // Item records use 20. The quest actor's weapon class is 14.
    if (weapon[0] != 20) return false;
    const unsigned id = weapon[2] | (Word(weapon[3]) << 8);
    return id && id < weaponCounts[20 - 7];
}

void ArtCursorOrigin() {
    auto* menu = artBox.owner;
    At<float>(menu + appearanceLayout, 0xec) = artBox.top -
        ((menu[6] == appearanceCategory && !artBox.hover) ? 18.f : 0.f);
}

void BindHunterArts(Byte* menu) {
    if (menu[0xa] != 7 || menu[6] > 6 || ValorED::ArtLayout() > 2) return;
    auto* layout = menu + appearanceLayout;
    auto* group = At<Byte*>(layout, artTopText);
    auto* back = At<Byte*>(layout, 8);
    auto* border = At<Byte*>(layout, 0);
    auto* sub = At<Byte*>(layout, artSubpage);
    if (!group || !back || !border || !sub || At<Word>(group,0)!=0xdf5f0ced ||
        At<Word>(back,0)!=0x22eb5ddf || At<Word>(border,0)!=0xd3721a87 ||
        At<Word>(sub,0)!=0x391cd681) return;
    HunterArtBox b{};
    b.owner = menu;
    b.previous = menu[6];
    b.top = At<float>(layout, 0xec);
    b.label = Find(findText, group, 0xec42ef94);
    b.original = Find(findText, group, 0xf269df20);
    if (!IsText(b.label) || !IsText(b.original)) return;
    auto* original = At<Byte*>(b.original.entry,8);
    b.originalY = At<float>(original,0x1c);
    b.transformY = At<float>(At<Byte*>(original,0),4);
    constexpr Word sides[] = {0x70e7a205,0x07e09293};
    constexpr Word edges[] = {0xf1fda0d0,0x86fa9046,0x004da160};
    constexpr Word stock[] = {0x9468ed42,0xe36fddd4,0x7a668c6e,0x0d61bcf8,0x9305295b};
    constexpr Word lines[] = {0x423123c0,0x35361356,0xac3f42ec,0xdb38727a,
                              0x455ce7d9,0x325bd74f,0xab5286f5,0xdc55b663};
    for (unsigned i=0; i<2; ++i) {
        b.back[i] = Find(findSprite, back, sides[i]);
        if (!b.back[i] || !At<Byte*>(b.back[i].entry,8)) return;
    }
    for (unsigned i=0; i<3; ++i) {
        b.border[i] = Find(findSprite, border, edges[i]);
        if (!b.border[i] || !At<Byte*>(b.border[i].entry,8) ||
            At<float>(At<Byte*>(b.border[i].entry,8),0x24)!=149.f) return;
    }
    for (unsigned i=0; i<5; ++i) {
        b.stock[i] = Find(findText, sub, stock[i]);
        if (!IsText(b.stock[i])) return;
    }
    for (unsigned i=0; i<8; ++i) {
        b.lines[i] = Find(findText, sub, lines[i]);
        if (!IsText(b.lines[i])) return;
    }
    // All resources resolved before the first change.
    artBox = b;
    ArtCursorOrigin();
    for (auto edge : b.border) {
        At<float>(At<Byte*>(edge.entry,8),0x24) = 167.f;
        Refresh(edge,edge.entry);
    }
    for (auto n : b.back) SetSpriteVisible(n,true);
    MoveAppearanceText(b,true);
    DrawText(b.label, ValorText::arts(language));
}

void BoxArtLabels(bool arts) {
    // Keep all original glyph buffers, text lengths and labels intact.
    SetTextVisible(appearance.label,!arts);
    SetTextVisible(appearance.weaponLabel,!arts);
    SetTextVisible(appearance.editorLabel,!arts);
    for (auto n : artBox.stock) SetTextVisible(n,!arts);
    for (auto n : artBox.lines) SetTextVisible(n,arts);
    At<float>(artBox.owner + appearanceLayout,0xfc) = appearance.cursorOrigin + (arts ? 0.f : 54.f);
}

void ReleaseHunterArts(Byte* layout) {
    if (!artBox.owner || artBox.owner + appearanceLayout != layout) return;
    if (artBox.page) {
        artBox.owner[9] = 0;
        artBox.owner[7] = 0;
        artBox.owner[11] = 5;
        BoxArtLabels(false);
    }
    At<float>(layout,0xec) = artBox.top;
    MoveAppearanceText(artBox,false);
    SetTextVisible(artBox.label,false);
    for (auto n : artBox.back) SetSpriteVisible(n,false);
    for (auto edge : artBox.border) {
        At<float>(At<Byte*>(edge.entry,8),0x24) = 149.f;
        Refresh(edge,edge.entry);
    }
    artBox = {};
}

const char16_t* BoxArtName(unsigned type) {
    switch (type) {
        case 1: return ValorText::evade(language);
        case 2: return ValorText::ready(language);
        case 3: return ValorText::saw(language);
        default: return ValorText::remove(language);
    }
}
const char16_t* BoxKey(unsigned layout, unsigned i) {
    if (!layout) {
        switch (i) {
            case 0: return ValorText::up(language);
            case 1: return ValorText::right(language);
            case 2: return ValorText::down(language);
            default: return ValorText::left(language);
        }
    }
    static const char16_t* const keys[][4] = {
        {u"R+A+B",u"ZL",u"ZR",u""},{u"ZL+X",u"ZL+A",u"ZL+B",u""}
    };
    return keys[layout-1][i];
}
void BoxArtLine(unsigned index, const char16_t* text, const char16_t* value=u"", Word tint=0xffffffffu) {
    auto n = artBox.lines[index];
    auto* data = At<Byte*>(n.entry,8);
    char16_t out[33]{};
    unsigned length = 0;
    while (*text && length < 32) out[length++]=*text++;
    if (*value && length < 32) out[length++]=u' ';
    while (*value && length < 32) out[length++]=*value++;
    At<Word>(data,0x38)=tint;
    WriteText(n,out,length);
    SetTextVisible(n,length!=0);
}

void ArtHelpLine(Byte* menu,const char16_t* message) {
    if (!(menu[0x1d54]&0x10)) return;
    auto* help = reinterpret_cast<Byte*>(helpOwner);
    for (unsigned i=0; i<2; ++i) {
        auto* g = At<Byte*>(help,0x10+i*4);
        if (!g || !(At<Word>(g,0x44)&0x400)) continue;
        auto n = At<Node>(help,0x40+i*8);
        if (n.group==g && IsText(n) && At<Word>(n.entry,0)==(i?0x8034e5f4:0xf733d562))
            SetText(n,message,32);
        break;
    }
}

void PaintBoxArts() {
    const unsigned style = ValorED::ArtLayout();
    if (style > 2) return;
    auto* menu = artBox.owner;
    const unsigned slots = style ? 3 : 4;
    const unsigned selected = menu[7];
    constexpr Word amber = 0xff86dbffu, green = 0xffa5ed91u, gray = 0xff9c9996u;
    unsigned used = 0;
    for (unsigned i=0; i<slots; ++i) used += ValorED::ArtSlot(i)!=0;
    constexpr const char16_t* count[] = {u"0 / 3",u"1 / 3",u"2 / 3",u"3 / 3"};
    const bool enabled = ValorED::ArtsEnabled()==1;
    BoxArtLine(0,ValorText::arts(language),count[used<4?used:3],amber);
    if (artBox.picker) {
        const auto slot = artBox.slot;
        const unsigned now = ValorED::ArtSlot(slot);
        BoxArtLine(1,ValorText::input(language),BoxKey(style,slot));
        BoxArtLine(2,ValorText::pick(language),u"",amber);
        for (unsigned i=0; i<4; ++i) {
            const bool locked = i==3 && !artBox.blade;
            BoxArtLine(3+i,now==i?u"*":u"",BoxArtName(i),locked?gray:now==i?green:0xffffffffu);
        }
        const bool locked = selected==3 && !artBox.blade;
        bool move = false;
        for (unsigned i=0; i<slots; ++i)
            if (i!=slot && selected && ValorED::ArtSlot(i)==selected) move=true;
        const auto* hint = locked ? ValorText::locked(language) :
            move ? ValorText::move(language) : selected ? ValorText::apply(language) : ValorText::unset(language);
        BoxArtLine(7,hint,u"",locked ? gray : amber);
        ArtHelpLine(menu,hint);
    } else {
        BoxArtLine(1,style==0 ? ValorText::pad(language) : style==1 ? u"R+A+B / ZL / ZR" : u"ZL + X / A / B");
        BoxArtLine(2,enabled ? ValorText::apply(language) : ValorText::disabled(language),u"",enabled?green:amber);
        BoxArtLine(3,ValorText::style(language),style==0?u"1":style==1?u"2":u"3");
        for (unsigned i=0; i<4; ++i) {
            if (i>=slots) { BoxArtLine(4+i,u""); continue; }
            const auto type = ValorED::ArtSlot(i);
            const char16_t* value = !type ? u"-" : BoxArtName(type);
            BoxArtLine(4+i,BoxKey(style,i),value,type && (type!=3 || artBox.blade)?green:gray);
        }
        ArtHelpLine(menu,!selected ? ValorText::cycle(language) : ValorText::limit(language));
    }
}

void QueueArtCursor(Byte* menu) {
    auto* queue=menu+artQueue;
    queue[0]=3;
    At<Word>(queue,8)=2;
    At<Word>(queue,0x28)=1;
}

void SetArtPage(Byte* menu, bool picker, unsigned row) {
    menu[9]=1;
    menu[11]=(picker || ValorED::ArtLayout()) ? 4 : 5;
    menu[7]=row<menu[11] ? row : 0;
    artBox.picker=picker;
}

bool InHunterArts(Byte* menu) {
    return menu && artBox.owner==menu && artBox.page && artBox.hover &&
           menu[6]==appearanceCategory && menu[9]==1 && menu[activePage]==appearanceState;
}
} // namespace

// Keep the native seven-category command table.
extern "C" bool HunterArtInput(Byte* menu, unsigned result) {
    if (!menu || artBox.owner!=menu || appearance.menu!=menu || menu[activePage]!=appearanceState ||
        menu[0]!=appearanceState || menu[10]!=7 || menu[6]>6 || menu[9]>1) return false;
    if (!__atomic_load_n(&transmogEnabled,__ATOMIC_ACQUIRE) || ValorED::ArtLayout()>2) {
        const bool consume = artBox.hover || artBox.page;
        ReleaseHunterArts(menu+appearanceLayout);
        return consume;
    }
    auto* queue=menu+artQueue;
    if (artBox.page) {
        if (!menu[9]) {
            if (artBox.picker) {
                SetArtPage(menu,false,artBox.slot+1);
                QueueArtCursor(menu);
                return true;
            }
            artBox.page=false;
            BoxArtLabels(false);
            menu[11]=8;
            menu[7]=0;
        } else if (result==1) {
            const auto row=menu[7];
            if (artBox.picker) {
                artBox.blade=BoxHasChargeBlade();
                if (row<4 && (row!=3 || artBox.blade)) {
                    ValorED::ChangeChoice((43u+artBox.slot) | ((row+1u)<<8));
                    SetArtPage(menu,false,artBox.slot+1);
                }
            } else if (!row) {
                ValorED::ChangeChoice(51);
                SetArtPage(menu,false,0);
            } else if (row<menu[11]) {
                artBox.slot=row-1;
                artBox.blade=BoxHasChargeBlade();
                SetArtPage(menu,true,ValorED::ArtSlot(artBox.slot));
            }
            QueueArtCursor(menu);
            return true;
        } else return true;
    }
    if (menu[9]) {
        if (!artBox.hover || menu[6]!=6) return false;
        // Preserve the native 1,2,3 open sequence and its sound.
        artBox.page=true;
        artBox.blade=BoxHasChargeBlade();
        BoxArtLabels(true);
        SetArtPage(menu,false,0);
        return true;
    }
    if (result==2) return false;
    const unsigned before=artBox.previous;
    if (menu[6]!=before) {
        if (before==6 && ((menu[6]==0 && artBox.hover) || (menu[6]==5 && !artBox.hover))) {
            artBox.hover=!artBox.hover;
            menu[6]=6;
        } else artBox.hover=menu[6]==6 && before==5;
        artBox.previous=menu[6];
        ArtCursorOrigin();
    }
    if (!artBox.hover) return false;
    const Word count=At<Word>(queue,0x28);
    if (count && count<=8 && queue[count-1]==3 && At<Word>(queue,8+4*(count-1))==1) {
        // Keep the native open or close animation and replace only help.
        At<Word>(queue,0x28)=count-1;
        reinterpret_cast<void(*)(Byte*,Word,Word)>(0x00587e94u)(menu+appearanceLayout,1,6);
        ArtHelpLine(menu,ValorText::setup(language));
    }
    return true;
}
