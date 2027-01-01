// Measure after B6DF4C updates the party and the Frenzy gauge. The other branch
// joins here after hiding the native HUD. Q17 owns B6C658 in the sharpness project.
constexpr u32 valorHudSite = 0x00b6c820, valorHudWord = 0xe59f9094;
constexpr u32 valorRosterSite = 0x00acf4fc, valorRosterWord = 0xedcd0a05;
Hook valorHudHook, valorRosterHook;

constexpr u32 rosterKeys[] = {0x8ac1ccc4, 0xfdc6fc52, 0x64cfade8, 0x13c89d7e,
                              0x4639c2c3, 0x60497133, 0x174e41a5, 0x892ad406};
constexpr u32 partyBank = 0x01064eb8, fieldFrenzy = 0x01065038, frenzyKey = 0xee8ca3bf;
constexpr u32 screenMask = 0x3c000, groupVisible = 0x400;
constexpr u32 weaponBank = 0x010647a0;
constexpr float plateWidth = 90.0f, gaugeWidth = 62.0f;

struct RosterFit {
    float x, top, first, rest;
    bool draw, inspected, rowsChecked, rowsClear;
    float Down(unsigned i) const { return i % 4 == 0 ? first : rest; }
};

// Keep native coordinates intact. The renderer submits this origin again for
// cached packets, even when there has been no sprite update for many frames.
std::atomic<u32> valorRosterOwner{0}, rosterFirstBits{0}, rosterRestBits{0}, rosterScreen{0};

u32 RosterBits(float value) {
    u32 bits;
    __builtin_memcpy(&bits, &value, sizeof(bits));
    return bits;
}

extern "C" __attribute__((naked, used)) void ValorRosterOriginNative() {
    asm volatile("vstr s1, [sp, #20]\nldr pc, =0x00acf500\n");
}

extern "C" __attribute__((naked, used)) void ValorRosterOriginShifted() {
    // R0 is overwritten at ACF500. S1 and S2 stay native.
    asm volatile("vpush {d0}\nvmov s0, r0\nvsub.f32 s1, s1, s0\nvstr s1, [sp, #28]\nvpop {d0}\nldr pc, =0x00acf500\n");
}

extern "C" __attribute__((used, noinline))
void ValorRosterOriginPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = u32(&ValorRosterOriginNative);
    const u32 owner = valorRosterOwner.load(std::memory_order_acquire);
    const u32 group = frame->r[4];
    if (!owner || !Heap(group) || Field(group + 0x14) != owner ||
        (Field(group + 0x44) & screenMask) != rosterScreen.load(std::memory_order_relaxed)) return;
    const u32 key = Field(group);
    bool first = true;
    if (key == frenzyKey) {
        if (Field(fieldFrenzy) != group) return;
    } else {
        // Bits 23..25 distinguish all eight ui203 row keys in this layout.
        // The full key and the current bank pointer still decide ownership.
        static constexpr u8 rows[] = {5, 2, 7, 1, 4, 0, 6, 3};
        const unsigned i = rows[(key >> 23) & 7];
        if (key != rosterKeys[i] || Field(partyBank + 4*i) != group) return;
        first = (i & 3) == 0;
    }
    const auto bits = (first ? rosterFirstBits : rosterRestBits).load(std::memory_order_relaxed);
    if (bits) {
        frame->r[0] = bits;
        frame->next = u32(&ValorRosterOriginShifted);
    }
}
FRAME_REPLAY(ValorRosterOriginReplay, 0, ValorRosterOriginPolicy)

inline __attribute__((always_inline)) float HudX(u32 group) { return Field<float>(group + 0x28) + Field<float>(group + 0x34); }
inline __attribute__((always_inline)) float HudY(u32 group) { return Field<float>(group + 0x2c) + Field<float>(group + 0x38); }

inline __attribute__((always_inline)) bool SameHudGroup(u32 group, u32 key, u32 layout) {
    return Heap(group) && Field(group) == key && Field(group + 0x14) == layout + 0x104;
}
inline __attribute__((always_inline)) bool InHudLayer(u32 group, u32 screen) {
    return (Field(group + 0x44) & (groupVisible | screenMask)) == (groupVisible | screen);
}

struct HudBox { float left, top, right, bottom; };
bool Meets(const HudBox& a, const HudBox& b) {
    return a.left < b.right && a.right > b.left && a.bottom > b.top && a.top < b.bottom;
}

// Same anchor and transform convention as Q17 Bounds. The relevant W14,
// ui203 and ui204 children each have at most one unrotated holder.
bool HudBounds(u32 group, u32 node, HudBox& box) {
    if (!Heap(node) || Field<u8>(node + 0x10)) return false;
    const auto s = Field(node + 8);
    if (!Heap(s) || Field<float>(s + 0x50) != 0) return false;
    const unsigned anchor = Field(s + 0x58) & 15;
    if (anchor > 8) return false;
    float x = -Field<float>(s + 0x10), y = -Field<float>(s + 0x14);
    float w = Field<float>(s + 0x20)*Field<float>(s + 0x28);
    float h = Field<float>(s + 0x24)*Field<float>(s + 0x2c);
    const u32 parent = Field(node + 0x1c);
    if (parent) {
        if (!Heap(parent) || Field<u8>(parent + 0x10) != 1 || Field(parent + 0x1c)) return false;
        const auto t = Field(parent + 8);
        if (!Heap(t) || Field<float>(t + 0x1c) != 0) return false;
        const float sx = Field<float>(t + 0x10), sy = Field<float>(t + 0x14);
        x = x*sx - Field<float>(t);
        y = y*sy - Field<float>(t + 4);
        w *= sx;
        h *= sy;
    }
    // The nine W14 anchors are a 3 x 3 grid. Avoid an out-of-line
    // integer divide on ARM11 for every child of each live holder.
    const unsigned column = unsigned(anchor >= 3) + unsigned(anchor >= 6);
    const unsigned row = anchor - 3*column;
    x += 200 - HudX(group) - w*column*0.5f;
    y += 120 - HudY(group) - h*row*0.5f;
    // Binary32 magnitudes are ordered as unsigned words. Both infinities
    // and every NaN lie above any finite limit, including with the sign set.
    const auto within = [](float value, float neg, float pos) __attribute__((always_inline)) {
        const auto bits = RosterBits(value);
        return (bits & 0x7fffffffu) <= (bits >> 31 ? RosterBits(neg) : RosterBits(pos));
    };
    if (!within(x,400.f,800.f) || !within(y,240.f,480.f) ||
        !within(w,400.f,400.f) || !within(h,240.f,240.f)) return false;
    box = {w < 0 ? x+w : x, h < 0 ? y+h : y, w < 0 ? x : x+w, h < 0 ? y : y+h};
    return true;
}

bool NameBox(unsigned i, u32 row, HudBox& box) {
    static constexpr u32 holders[] = {0xa0d5c894, 0xd7d2f802, 0x4edba9b8, 0x39dc992e};
    static constexpr u32 plates[] = {0x91ff0443, 0x29436326, 0x3bf6ccc8, 0x834aabad};
    const u32 holder = Field(row + 8);
    if (!Heap(holder) || Field(holder) != holders[i] || Field<u8>(holder + 0x10) != 1) return false;
    const u32 data = Field(holder + 8), pane = Field(holder + 0x20);
    if (!Heap(data) || !(Field(data + 0x24) & 1) || !Heap(pane) || Field(pane) != plates[i] ||
        Field(pane + 0x1c) != holder || !HudBounds(row, pane, box)) return false;
    // Tolerate subpixel rounding from a moving group, never a resized backing.
    const float w = box.right - box.left, h = box.bottom - box.top, expected = i ? 16 : 14;
    return w > plateWidth - .001f && w < plateWidth + .001f && h > expected - .001f && h < expected + .001f;
}

// The order comes from BF5DDC and is checked against every installed LYT.
// Long-lived overlays get the area back, including their separate text groups.
bool RosterPanelsClear(u32 layout, u32 rosterIndex, u32 screen, bool lastRow, bool& complete) {
    struct Panel { int delta; u32 key; };
    static constexpr Panel panels[] = {
        {-30, 0xcc5789f8}, {-29, 0xbb50b96e}, {-28, 0xdd372ba5}, {25, 0x107c81aa},
        {26, 0x0e36bd5e}, {27, 0x5fecac36}, {28, 0xc6e5fd8c}, {29, 0xb1e2cd1a},
        {30, 0x2f8658b9}, {37, 0xa4d1419a}, {38, 0x3ad85dab}, {41, 0x3f740df5},
        {42, 0xf6725d35}, {92, 0xf520b3cb}, {95, 0xdbb95cc2}, {96, 0xacbe6c54},
        {99, 0xaf7e073f}, {100, 0xd87937a9}, {103, 0x5c8b579d},
        // With a fourth name the row can reach the left target arrow.
        // Its call pulse can also reach the fifth item and point log.
        {36, 0x2d41a5bf}, {31, 0x5881682f}, {69, 0x4273292c},
    };
    const u32 table = Field(layout + 0x154), count = Field(layout + 0x160);
    constexpr unsigned entries = sizeof(panels)/sizeof(panels[0]);
    const unsigned limit = lastRow ? entries : entries - 3;
    complete = true;
    for (unsigned i = 0; i < limit; ++i) {
        const auto& panel = panels[i];
        const unsigned index = rosterIndex + panel.delta;
        if (index >= count) { complete = false; continue; }
        const u32 ptr = Field(table + 4*index);
        if (!ptr) { complete = false; continue; }
        if (!SameHudGroup(ptr, panel.key, layout) || InHudLayer(ptr, screen)) return false;
    }
    return true;
}

bool UpperClearance(u32 layout, u32 group, u32 screen, const HudBox& plate, float& line) {
    // The clock's last opaque row ends at 42. Its padded quad ends at 45.
    // Reserve a complete charge flash even on frames where its alpha is zero.
    line = 0;
    if (plate.left < 47) {
        const auto clock = Field(weaponBank);
        if (clock && !SameHudGroup(clock, 0x2e7fa61d, layout)) return false;
        if (clock && InHudLayer(clock, screen)) line = 45.0f - HudY(clock);
    }
    u32 node = Field(group + 8);
    for (unsigned i = 0; i < 6; ++i) {
        if (!Heap(node) || Field<u8>(node + 0x10) != 1) return false;
        const auto pane = Field(node + 0x20);
        HudBox b;
        if (!Heap(pane) || Field(pane + 0x1c) != node || !HudBounds(group, pane, b)) return false;
        if (plate.left < b.right && plate.right > b.left && b.bottom + 1 > line) line = b.bottom + 1;
        node = Field(node + 0x14);
    }
    const auto warnings = Field(weaponBank + 16*4);
    if (warnings && !SameHudGroup(warnings, 0x506257b6, layout)) return false;
    if (warnings && InHudLayer(warnings, screen)) {
        u32 pane = Field(warnings + 8);
        for (unsigned i = 0; pane; pane = Field(pane + 0x14), ++i) {
            if (i == 5 || !Heap(pane) || !Heap(Field(pane + 8))) return false;
            if (!(Field(Field(pane + 8) + 0x58) & 0x80)) continue;
            HudBox b;
            if (!HudBounds(warnings, pane, b)) return false;
            if (plate.left < b.right && plate.right > b.left && b.bottom + 1 > line) line = b.bottom + 1;
        }
    }
    // Wystones sit beside sharpness. Leave the whole nominal band free even
    // when the game is between two colour, Wystone or sharpness updates.
    struct Band { unsigned slot; u32 key; float bottom; };
    static constexpr Band bands[] = {{4, 0xbd56507d, 33}, {22, 0x8d5c9685, 33}};
    for (const auto& band : bands) {
        const auto g = Field(weaponBank + band.slot*4);
        if (g && !SameHudGroup(g, band.key, layout)) return false;
        if (!g || !InHudLayer(g, screen)) continue;
        const float edge = band.bottom + 1 - HudY(g);
        if (!(edge >= -240 && edge <= 240)) return false;
        if (edge > line) line = edge;
    }
    return line >= -240 && line <= 240;
}

// The flashing signal has moving, scaled children. Give the pulse priority
// without making the names jump on and off their shifted baseline.
bool PulseCovers(u32 group, float down, const HudBox& track) {
    u32 node = Field(group + 8);
    for (unsigned i = 0; node; node = Field(node + 0x14), ++i) {
        if (i == 2 || !Heap(node) || Field<u8>(node + 0x10) != 1 || !Heap(Field(node + 8))) return true;
        const u32 transform = Field(node + 8);
        if (!(Field(transform + 0x24) & 1) || !(Field(transform + 0x18) & 0xff000000)) continue;
        u32 pane = Field(node + 0x20);
        for (unsigned j = 0; pane; pane = Field(pane + 0x14), ++j) {
            if (j == 4 || !Heap(pane) || !Heap(Field(pane + 8))) return true;
            const auto s = Field(pane + 8);
            if (!(Field(s + 0x58) & 0x80) || !(Field(s + 0x40) & 0xff000000)) continue;
            HudBox b;
            if (!HudBounds(group, pane, b)) return true;
            b.top += down;
            b.bottom += down;
            if (b.left < b.right && b.top < b.bottom && Meets(track, b)) return true;
        }
    }
    return false;
}

inline __attribute__((always_inline)) bool ArtRowClear(unsigned i, u32 row, const RosterFit& fit) {
    static constexpr u8 bottom[] = {59, 76, 92, 108, 89, 105, 121, 137};
    if (!(Field(row + 0x44) & groupVisible)) return true;
    return float(bottom[i]) + fit.Down(i) - HudY(row) <= 163.0f;
}

RosterFit FitRoster(u32 layout, u32 group, u32 screen) {
    const u32 table = Field(layout + 0x154), count = Field(layout + 0x160);
    static u32 index = 0xffffffff;
    const auto first = Field(partyBank);
    if (!SameHudGroup(first, rosterKeys[0], layout) || !InHudLayer(first, screen)) return {};
    if (index >= count || Field(table + 4*index) != first)
        index = Native<0x00aed374, u32>(layout, &rosterKeys[0]);
    if (index >= count || index + 8 > count) return {};

    const u32 frenzy = Field(fieldFrenzy);
    if (frenzy && !SameHudGroup(frenzy, frenzyKey, layout)) return {};
    const bool infected = frenzy && InHudLayer(frenzy, screen);
    HudBox plate;
    if (!NameBox(0, first, plate) || plate.left < 0 || plate.right > 400 || plate.top < 33 ||
        plate.bottom > 240) return {};
    float line;
    if (!UpperClearance(layout, group, screen, plate, line)) return {};
    // Align to the plate seam. The weapon icon ends at x=17 and starts one row higher.
    const float top = plate.top - 5.0f;
    const float down = line > top ? line - top : 0.0f;
    if (!(down >= 0 && down <= 14 && plate.bottom + down <= 240)) return {};
    const HudBox track{plate.left+18, top+down, plate.right-2, top+down+5};
    float next = plate.bottom + down;
    if (infected) {
        // Both origins are written by B8105C with selector 3. Refuse a mixed frame.
        if (HudX(frenzy) != HudX(first) || HudY(frenzy) != HudY(first)) return {};
        const auto boss = Field(frenzy + 8);
        HudBox icon;
        if (!HudBounds(frenzy, boss, icon) || Field(boss) != 0x0d8ba02e) return {};
        // ui204_gauge briefly enlarges the crest to 130%. The stock 14 x 16
        // cell has ink only in rows [4,12). Keep one texel for filtering.
        const u32 s = Field(boss + 8);
        if (Field<float>(s + 0x30) == 336/512.f && Field<float>(s + 0x34) == 180/512.f &&
            Field<float>(s + 0x38) == 56/512.f && Field<float>(s + 0x3c) == 32/512.f) {
            const float pad = (icon.bottom - icon.top) * (3/16.f);
            icon.top += pad;
            icon.bottom -= pad;
        }
        if (icon.top + down < track.bottom) return {};
        if (icon.bottom + down > next) next = icon.bottom + down;
        const auto holder = Field(boss + 0x14);
        if (!Heap(holder) || Field(holder) != 0x4643435f) return {};
        // ui204_v_waku00..02 have coverage only in source rows [11,15).
        // Measure the holder too. The native bar meets the bottom of the
        // name and must stay clear of the text and the next icon.
        static constexpr u32 frameKeys[] = {0x9f307aef, 0xe8374a79, 0x713e1bc3};
        u32 pane = Field(holder + 0x20);
        for (const auto key : frameKeys) {
            HudBox b;
            if (!HudBounds(frenzy, pane, b) || Field(pane) != key || Field(pane + 0x1c) != holder ||
                b.bottom - b.top != 16 || b.top + 11 < plate.top + 12) return {};
            const float edge = b.top + 15 + down;
            if (edge > 240) return {};
            if (next < edge) next = edge;
            pane = Field(pane + 0x14);
        }
    }
    RosterFit fit{plate.left, track.top, down, down, true, false, true, true};
    bool last = false;
    for (unsigned i = 0; i < 8; ++i) {
        const auto row = Field(partyBank + 4*i);
        if (!SameHudGroup(row, rosterKeys[i], layout) || Field(table + 4*(index+i)) != row) return {};
        if (!ArtRowClear(i, row, fit)) fit.rowsClear = false;
        if (!InHudLayer(row, screen)) continue;
        if (i >= 4) {
            if (PulseCovers(row, fit.Down(i), track)) fit.draw = false;
        } else if (i) {
            HudBox box;
            if (!NameBox(i, row, box)) return {};
            const float icon = box.top-1;
            if (icon+fit.rest < next+1) fit.rest = next+1-icon;
            if (fit.rest > 16 || box.bottom+fit.rest > 240) return {};
            last |= (i == 3);
        }
    }
    // A later Frenzy correction can move an earlier name. In that case
    // inspect all eight entries again at their final origins.
    fit.rowsChecked = fit.rest == down;
    if (!RosterPanelsClear(layout, index, screen, last, fit.inspected)) return {};
    return fit;
}
