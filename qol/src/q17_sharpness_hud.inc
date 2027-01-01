#define Q17_WIDE_HUD
#include "replay_frame.hpp"

#include <atomic>
#include <cmath>

namespace SharpnessHud {
using namespace CTRPluginFramework;
using SharedAdapter::ReplayFrame;

namespace {
#include "q17_sharpness_nodes.inc"
#include "q17_opaque_spans.inc"

constexpr u32 hud = 0x010647a0;
constexpr u32 battleHud = 0x01062ed4;
constexpr unsigned bladeSlot = 4, glaiveSlot = 5, hornSlot = 12, chargeBladeSlot = 14, shellSlot = 18;
constexpr unsigned warningSlot = 16;
constexpr u32 overloadName = 0x6f8ebe27; // ui202_charge00
constexpr u32 shown = 0x80;
constexpr u32 stockNames[] = {0xc3bcb566, 0xb4bb85f0, 0x2db2d44a, 0xa40e7527};
constexpr u32 shieldNames[] = {0x35e6c12c, 0xfb65abc5};
// JPN v1.2 player constructors, indexed by equipment kind 7 through 20.
constexpr u32 meleeVtables[] = {
    0x00e4e7b8, 0x00e4e928, 0x00e4ea98, 0x00e4ec08, 0, 0, 0x00e4eee8,
    0x00e4f058, 0x00e4f1c8, 0, 0x00e4f4a8, 0x00e4f618, 0x00e4f788, 0x00e4f8f8,
};
std::atomic<bool> enabled{false};
Hook hook;

template<class T = u32> volatile T& Field(u32 address) {
    return *reinterpret_cast<volatile T*>(address);
}

template<u32 Address, class Result = void, class... Args> Result Native(Args... args) {
    return reinterpret_cast<Result(*)(Args...)>(Address)(args...);
}

bool Object(u32 address) {
    return !(address & 3) && address >= 0x08000000 && address < 0x0ffd0000;
}

u32 Group(unsigned slot) { return Field(hud + slot * 4); }

bool VisibleGroup(u32 layout) {
    return Object(layout) && (Field(layout + 0x44) & 0x400u);
}

struct Pane { u32 node, data; };

bool Current(Pane pane, u32 key) {
    return Object(pane.node) && Object(pane.data) && Field(pane.node) == key
        && Field<u8>(pane.node + 0x10) == 0 && Field(pane.node + 8) == pane.data;
}

Pane Lookup(u32 layout, u32 key) {
    struct Binding { u32 layout, node; } out{};
    const u32 name[] = {key, 0};
    Native<0x00ace98c>(&out, layout, name);
    if (out.layout != layout || !Object(out.node)) return {};
    const Pane pane{out.node, Field(out.node + 8)};
    return Current(pane, key) ? pane : Pane{};
}

bool Reserve(u32 layout, unsigned records) {
    if (!records) return true;
    const auto lists = Field(layout + 0x14);
    if (!Object(lists) || !Object(Field(lists))) return false;
    const auto pool = Field(lists), used = Field(pool + 0xc), cap = Field(pool + 8);
    if (used > cap || cap > 0x10000 || records > cap - used) return false;
    const auto items = Field(pool + 0x10);
    if (!Object(items)) return false;
    for (unsigned i = 0; i < records; ++i)
        if (!Object(Field(items + 4 * (used + i)))) return false;
    return true;
}

void Refresh(u32 layout, Pane pane) {
    const auto cache = Field(pane.node + 0xc);
    if (Object(cache) && Field(cache + 0xc) == pane.node) Field<u8>(cache + 0x12) = 3;
    else if (!cache && Reserve(layout, 1)) Native<0x00acfa2c>(layout, pane.node);
}

void Show(u32 layout, Pane pane, bool on) {
    auto& flags = Field(pane.data + 0x58);
    const auto value = on ? flags | shown : flags & ~shown;
    if (value == flags) return;
    flags = value;
    Refresh(layout, pane);
}

void Place(u32 layout, Pane pane, float left, float top, float width, float heightScale) {
    auto& x = Field<float>(pane.data + 0x10);
    auto& y = Field<float>(pane.data + 0x14);
    auto& span = Field<float>(pane.data + 0x20);
    auto& scale = Field<float>(pane.data + 0x28);
    auto& vertical = Field<float>(pane.data + 0x2c);
    auto& flags = Field(pane.data + 0x58);
    const auto value = width > 0 ? flags | shown : flags & ~shown;
    if (x == left && y == top && span == width && scale == 1.0f && vertical == heightScale && flags == value) return;
    x = left;
    y = top;
    span = width;
    scale = 1.0f;
    vertical = heightScale;
    flags = value;
    Refresh(layout, pane);
}

void Tint(u32 layout, Pane pane, u32 color) {
    bool changed = false;
    for (unsigned offset = 0x40; offset < 0x50; offset += 4) {
        auto& corner = Field(pane.data + offset);
        if (corner == color) continue;
        corner = color;
        changed = true;
    }
    if (changed) Refresh(layout, pane);
}

u32 Highlight(u32 color) {
    u32 bright = color & 0xff000000;
    for (unsigned shift = 0; shift < 24; shift += 8) {
        const u32 channel = ((color >> shift) & 0xff) * 9 / 8;
        bright |= (channel > 0xff ? 0xff : channel) << shift;
    }
    return bright;
}

struct Blade {
    u32 layout, root;
    Pane native[4], custom[12];
    bool hidden[4];
    bool displayed;
} blade{};

#ifndef Q17_WIDE_HUD
struct Shift { unsigned slot; u32 layout, root; Pane pane; u32 key; float before[2], after[2]; };
Shift shifts[3];
unsigned shiftCount = 0;
struct ShellShift { u32 layout, root; float before, after; } shellShift{};
#endif

bool SameLayout(u32 layout, u32 root, unsigned slot) {
    return Object(layout) && Object(root) && Group(slot) == layout && Field(layout + 8) == root;
}

#ifndef Q17_WIDE_HUD
bool SameShellLayout(u32 layout, u32 root) {
    return SameLayout(layout, root, shellSlot) && Field(layout) == 0xfbc91cf3 && Field(root) == 0x7a4d0a8b;
}

bool LayoutShifted() { return shiftCount || shellShift.layout; }

void RestoreOffsets() {
    if (shellShift.layout) {
        if (SameShellLayout(shellShift.layout, shellShift.root)) {
            auto& x = Field<float>(shellShift.layout + 0x28);
            if (x == shellShift.after) x = shellShift.before;
        }
        shellShift = {};
    }
    while (shiftCount) {
        const auto& shift = shifts[--shiftCount];
        if (SameLayout(shift.layout, shift.root, shift.slot) && Current(shift.pane, shift.key)) {
            bool changed = false;
            for (unsigned axis = 0; axis < 2; ++axis) {
                auto& position = Field<float>(shift.pane.data + 0x10 + 4 * axis);
                if (position == shift.after[axis] && position != shift.before[axis]) {
                    position = shift.before[axis];
                    changed = true;
                }
            }
            if (changed) Refresh(shift.layout, shift.pane);
        }
    }
}
#endif

void RestoreBlade() {
    if (!SameLayout(blade.layout, blade.root, bladeSlot)) {
        blade = {};
        return;
    }
    if (!blade.displayed) return;
    for (unsigned i = 0; i < 4; ++i)
        if (blade.hidden[i] && Current(blade.native[i], stockNames[i]))
            Show(blade.layout, blade.native[i], true);
}

void HideBlade() {
    if (!blade.displayed) return;
    if (SameLayout(blade.layout, blade.root, bladeSlot))
        for (unsigned i = 0; i < 12; ++i)
            if (Current(blade.custom[i], nodeNames[i])) Show(blade.layout, blade.custom[i], false);
    blade = {};
}

bool BindBlade(u32 layout) {
    const auto root = Field(layout + 8);
    const auto textures = Field(layout + 0x24);
    if (!Object(root) || Field(layout) != 0xbd56507d || Field(root) != stockNames[0]
        || !(Field(layout + 0x44) & 0xff) || !Object(textures) || !Field(textures)) return false;
    if (!SameLayout(blade.layout, blade.root, bladeSlot)) {
        Blade next{};
        next.layout = layout;
        next.root = root;
        for (unsigned i = 0; i < 4; ++i) next.native[i] = Lookup(layout, stockNames[i]);
        for (unsigned i = 0; i < 12; ++i) next.custom[i] = Lookup(layout, nodeNames[i]);
        blade = next;
    }
    unsigned missing = 0;
    for (unsigned i = 0; i < 4; ++i) {
        const auto pane = blade.native[i];
        if (!Current(pane, stockNames[i])) return false;
        missing += !Field(pane.node + 0xc);
    }
    for (unsigned i = 0; i < 12; ++i) {
        const auto pane = blade.custom[i];
        if (!Current(pane, nodeNames[i])) return false;
        missing += !Field(pane.node + 0xc);
    }
    return Reserve(layout, missing);
}

struct Rect { float left, top, right, bottom; };
struct Offset { float x, y; };

Rect Moved(Rect rect, Offset offset) {
    return {rect.left + offset.x, rect.top + offset.y, rect.right + offset.x, rect.bottom + offset.y};
}

float Min(float a, float b) { return a < b ? a : b; }
float Max(float a, float b) { return a > b ? a : b; }

constexpr u16 fullSpan[] = {0, 0, static_cast<u16>(spanUnits), static_cast<u16>(spanUnits)};

const u16* SpriteSpan(Pane pane) {
    const auto key = Field(pane.node);
    unsigned first = 0, last = sizeof(opaqueSpans) / sizeof(*opaqueSpans);
    while (first < last) {
        const unsigned mid = (first + last) / 2;
        const auto& hint = opaqueSpans[mid];
        if (hint.key < key) first = mid + 1;
        else if (hint.key > key) last = mid;
        else {
            // The GUI renderer assigns the high three bits to a draw list at runtime.
            constexpr u32 materialBits = 0x1fffffffu;
            if (hint.texture != Field(pane.data + 4)
                || ((hint.material ^ Field(pane.data)) & materialBits)) break;
            for (unsigned i = 0; i < 4; ++i)
                if (hint.uv[i] != Field(pane.data + 0x30 + i * 4)) return fullSpan;
            return hint.edges;
        }
    }
    return fullSpan;
}

Rect LocalRect(float w, float h, unsigned anchor, const u16* span) {
    const float left = -w * (anchor / 3) * 0.5f, top = -h * (anchor % 3) * 0.5f;
    return {left + w * span[0] / spanUnits, top + h * span[1] / spanUnits,
            left + w * span[2] / spanUnits, top + h * span[3] / spanUnits};
}

Rect Transform(Rect r, float x, float y, float sx, float sy, float rotation) {
    const float x0 = r.left * sx, x1 = r.right * sx, y0 = r.top * sy, y1 = r.bottom * sy;
    if (rotation != 0) {
        const float radius = std::sqrt(Max(x0 * x0, x1 * x1) + Max(y0 * y0, y1 * y1));
        return {x - radius, y - radius, x + radius, y + radius};
    }
    return {x + Min(x0, x1), y + Min(y0, y1), x + Max(x0, x1), y + Max(y0, y1)};
}

bool Bounds(u32 layout, Pane pane, Rect& rect, bool opaque = true, u32 hiddenHolder = 0) {
    const unsigned anchor = Field(pane.data + 0x58) & 0xf;
    if (anchor > 8) return false;
    // HUD positions increase leftward and upward, while sprite size grows rightward and down.
    rect = Transform(LocalRect(Field<float>(pane.data + 0x20), Field<float>(pane.data + 0x24),
                               anchor, opaque ? SpriteSpan(pane) : fullSpan),
                     -Field<float>(pane.data + 0x10), -Field<float>(pane.data + 0x14),
                     Field<float>(pane.data + 0x28), Field<float>(pane.data + 0x2c),
                     Field<float>(pane.data + 0x50)); // Rotation used by the native sprite draw packet.
    auto parent = Field(pane.node + 0x1c);
    for (unsigned depth = 0; parent && depth < 4; ++depth) {
        if (!Object(parent) || Field<u8>(parent + 0x10) != 1) return false;
        const auto transform = Field(parent + 8);
        if (!Object(transform) || (parent != hiddenHolder && !(Field(transform + 0x24) & 1))) return false;
        rect = Transform(rect, -Field<float>(transform), -Field<float>(transform + 4),
                         Field<float>(transform + 0x10), Field<float>(transform + 0x14),
                         Field<float>(transform + 0x1c));
        parent = Field(parent + 0x1c);
    }
    if (parent) return false;
    const float gx = Field<float>(layout + 0x28) + Field<float>(layout + 0x34);
    const float gy = Field<float>(layout + 0x2c) + Field<float>(layout + 0x38);
    rect = {rect.left - gx, rect.top - gy, rect.right - gx, rect.bottom - gy};
    return std::isfinite(rect.left) && std::isfinite(rect.right) &&
           std::isfinite(rect.top) && std::isfinite(rect.bottom) &&
           rect.right >= rect.left && rect.bottom >= rect.top;
}

__attribute__((always_inline)) inline bool Overlap(const Rect& a, const Rect& b) {
    return Max(a.left, b.left) < Min(a.right, b.right) && Max(a.top, b.top) < Min(a.bottom, b.bottom);
}

struct Size { float x, gripScale, rise; };

bool DrawsAfter(u32 layout, u32 bladeLayout) {
    // The native draw pass follows the layout list through +0x48.
    if (((Field(bladeLayout + 0x44) ^ Field(layout + 0x44)) & 0x3c000)
        || Field(bladeLayout + 0x30) != Field(layout + 0x30)) return false;
    auto later = Field(bladeLayout + 0x48);
    for (unsigned i = 0; i < 23 && Object(later) && later != layout; ++i) later = Field(later + 0x48);
    return later == layout;
}

struct ForegroundHornNotes {
    u32 layout, mask;
    bool playing;

    bool Contains(u32 key, float y) const {
        if (!(y > 85 || (playing && y == 85))) return false;
        // ui202_onpu00 through ui202_onpu03 are the four match-mask lanes.
        constexpr u32 names[] = {0x5c22409b, 0x2b25700d, 0xb22c21b7, 0xc52b1121};
        for (unsigned i = 0; i < 4; ++i)
            if (key == names[i]) return (mask & (1u << i)) != 0;
        return false;
    }
};

ForegroundHornNotes ReadForegroundHornNotes(u32 bladeLayout) {
    const auto notes = Group(hornSlot);
    if (!VisibleGroup(notes) || Field(notes) != 0x363b1363 || !DrawsAfter(notes, bladeLayout)) return {};
    const auto recital = Field<u8>(battleHud + 0x2a2);
    if (!recital && Field<u8>(battleHud + 0x2a1)) return {notes, 1u << 3, false};
    const auto matches = Field(battleHud + 0x290);
    if (!matches || matches > 0xf || recital > 4) return {};
    u32 occupied = 0;
    for (unsigned i = 0; i < 4; ++i)
        if (Field<u8>(battleHud + 0x2a3 + i)) occupied |= 1u << i;
    if (recital) return {notes, matches & occupied, true};
    // The native clear zeroes the note slots before the visible holders are hidden.
    if (!occupied) return {notes, matches, false};
    return {};
}

#ifdef Q17_WIDE_HUD
#include "q17_wide_layout.inc"
#else
struct Obstacle { Rect bounds; u32 node; };
struct Occupancy {
    Obstacle boxes[192];
    unsigned count = 0, visits = 0;
    ForegroundHornNotes foregroundHorn{};
    u32 foregroundExtracts = 0;

    bool Read(u32 layout, u32 node, u32 parent, unsigned depth) {
        if (depth > 4) return false;
        for (; node; node = Field(node + 0x14)) {
            if (++visits > 288 || !Object(node) || Field(node + 0x1c) != parent) return false;
            const auto data = Field(node + 8);
            if (!Object(data)) return false;
            const auto kind = Field<u8>(node + 0x10);
            if (kind == 1) {
                if (!(Field(data + 0x24) & 1)) continue;
                if (layout == foregroundHorn.layout && !parent
                    && foregroundHorn.Contains(Field(node), Field<float>(data + 4))) continue;
                if (!Read(layout, Field(node + 0x20), node, depth + 1)) return false;
            } else if (kind == 0) {
                if (!(Field(data + 0x58) & shown)) continue;
                if (layout == foregroundExtracts) {
                    const auto key = Field(node);
                    // The three ui202_m_kouka glows can pulse over the blade in the native draw order.
                    if (key == 0x48cf33d2 || key == 0x3fc80344 || key == 0xa6c152fe) continue;
                }
                Rect rect{};
                if (!Bounds(layout, {node, data}, rect)) return false;
                if (rect.right == rect.left || rect.bottom == rect.top) continue;
                if (count == sizeof(boxes) / sizeof(*boxes)) return false;
                boxes[count++] = {rect, node};
            } else return false;
        }
        return true;
    }
};

struct Shield {
    Pane layers[2];
    u32 layout, root;
    Offset parentScale;
    Rect bounds;
    bool movable;
};

Shield ReadShield() {
    const auto layout = Group(chargeBladeSlot);
    if (!VisibleGroup(layout) || Field(layout) != 0xaf07386b) return {};
    Shield shield{};
    shield.layout = layout;
    shield.root = Field(layout + 8);
    shield.layers[0] = Lookup(layout, shieldNames[0]);
    shield.layers[1] = Lookup(layout, shieldNames[1]);
    if (!shield.layers[0].node || !shield.layers[1].node) return {};
    const auto parent = Field(shield.layers[1].node + 0x1c);
    if (!Object(parent) || Field(parent) != 0xec494b0b || Field(parent + 0x1c)
        || Field(shield.layers[0].node + 0x1c) != parent) return {};
    const auto transform = Field(parent + 8);
    if (!Object(transform) || Field<float>(transform + 0xc) != 0) return {};
    shield.parentScale = {Field<float>(transform + 0x10), Field<float>(transform + 0x14)};
    shield.movable = shield.parentScale.x > 0 && shield.parentScale.y > 0
        && Bounds(layout, shield.layers[1], shield.bounds, false)
        && Reserve(layout, !Field(shield.layers[0].node + 0xc) + !Field(shield.layers[1].node + 0xc));
    return shield;
}

bool IsShield(const Shield& shield, u32 node) {
    return node == shield.layers[0].node || node == shield.layers[1].node;
}

bool Fits(const Occupancy& hudLayout, const Rect* pieces, const Shield& shield, Offset offset) {
    Rect shifted[2]{};
    unsigned shiftedCount = 0;
    if (offset.x || offset.y) {
        for (unsigned i = 0; i < hudLayout.count; ++i) {
            const auto& obstacle = hudLayout.boxes[i];
            if (!IsShield(shield, obstacle.node)) continue;
            const auto moved = Moved(obstacle.bounds, offset);
            if (moved.right > 200 || moved.bottom > 120 || shiftedCount == 2) return false;
            shifted[shiftedCount++] = moved;
        }
    }
    for (unsigned i = 0; i < hudLayout.count; ++i) {
        const auto& obstacle = hudLayout.boxes[i];
        auto projected = obstacle.bounds;
        if (IsShield(shield, obstacle.node)) {
            projected = Moved(projected, offset);
        } else {
            for (unsigned j = 0; j < shiftedCount; ++j)
                if (Overlap(shifted[j], projected)) return false;
        }
        for (unsigned piece = 0; piece < 3; ++piece)
            if (Overlap(pieces[piece], projected)) return false;
    }
    return true;
}

void ShiftPane(unsigned slot, u32 layout, u32 root, Pane pane, u32 key, Offset offset) {
    auto& x = Field<float>(pane.data + 0x10);
    auto& y = Field<float>(pane.data + 0x14);
    const float nextX = x - offset.x, nextY = y - offset.y;
    shifts[shiftCount++] = {slot, layout, root, pane, key, {x, y}, {nextX, nextY}};
    x = nextX;
    y = nextY;
    Refresh(layout, pane);
}

bool PlaceShield(const Shield& shield, Offset offset) {
    const float localX = offset.x / shield.parentScale.x;
    const float localY = offset.y / shield.parentScale.y;
    if (!std::isfinite(localX) || !std::isfinite(localY)) return false;
    for (unsigned i = 0; i < 2; ++i) {
        const auto pane = shield.layers[i];
        if (!Current(pane, shieldNames[i])) return false;
    }
    for (unsigned i = 0; i < 2; ++i)
        ShiftPane(chargeBladeSlot, shield.layout, shield.root, shield.layers[i], shieldNames[i], {localX, localY});
    return true;
}

bool ShiftShieldPastOverload(Occupancy& occupancy, const Rect* pieces, const Shield& shield, Offset offset) {
    if (!((Field(shield.layers[0].data + 0x58) | Field(shield.layers[1].data + 0x58)) & shown)) return false;
    const auto layout = Group(warningSlot);
    if (!VisibleGroup(layout) || Field(layout) != 0x506257b6) return false;
    const auto root = Field(layout + 8);
    if (!Object(root) || Field(root) != 0x9522c897) return false;
    const auto pane = Lookup(layout, overloadName);
    if (!pane.node || Field(pane.node + 0x1c) || !(Field(pane.data + 0x58) & shown)) return false;

    const auto movedShield = Moved(shield.bounds, offset);
    for (unsigned i = 0; i < occupancy.count; ++i) {
        auto& notice = occupancy.boxes[i];
        if (notice.node != pane.node) continue;
        const auto original = notice.bounds;
        if (!Overlap(original, movedShield)) return false;
        // Keep the label beside the phials and just below the repositioned shield.
        const float drop = movedShield.bottom + 1 - original.top;
        const auto lowered = Moved(original, {0, drop});
        if (lowered.bottom > 120) return false;
        for (unsigned j = 0; j < occupancy.count; ++j) {
            const auto& other = occupancy.boxes[j];
            if (j != i && !IsShield(shield, other.node) && Overlap(lowered, other.bounds)) return false;
        }
        notice.bounds = lowered;
        const bool fits = Fits(occupancy, pieces, shield, offset);
        notice.bounds = original;
        if (!fits) return false;
        if (!Field(pane.node + 0xc)) {
            const auto lists = Field(layout + 0x14), shieldLists = Field(shield.layout + 0x14);
            if (!Object(lists) || !Object(shieldLists)) return false;
            unsigned records = 1;
            if (Field(lists) == Field(shieldLists))
                records += !Field(shield.layers[0].node + 0xc) + !Field(shield.layers[1].node + 0xc);
            if (!Reserve(layout, records)) return false;
        }
        if (!PlaceShield(shield, offset)) return false;
        ShiftPane(warningSlot, layout, root, pane, overloadName, {0, drop});
        return true;
    }
    return false;
}

bool MoveShellRow(const Occupancy& occupancy, unsigned first, unsigned end, const Rect* pieces, float right) {
    if (first == end || right <= 0) return false;
    const auto layout = Group(shellSlot);
    if (!VisibleGroup(layout)) return false;
    const auto root = Field(layout + 8);
    if (!SameShellLayout(layout, root)) return false;

    auto row = occupancy.boxes[first].bounds;
    for (unsigned i = first + 1; i < end; ++i) {
        const auto& shell = occupancy.boxes[i].bounds;
        row = {Min(row.left, shell.left), Min(row.top, shell.top),
               Max(row.right, shell.right), Max(row.bottom, shell.bottom)};
    }
    row = Moved(row, {right, 0});
    if (row.right > 200) return false;
    for (unsigned piece = 0; piece < 3; ++piece)
        if (Overlap(pieces[piece], row)) return false;
    for (unsigned i = 0; i < occupancy.count; ++i) {
        if (i >= first && i < end) continue;
        const auto& other = occupancy.boxes[i].bounds;
        if (Overlap(row, other)) return false;
        for (unsigned piece = 0; piece < 3; ++piece)
            if (Overlap(pieces[piece], other)) return false;
    }

    // Native draw packets combine this group position with its animation offset.
    auto& x = Field<float>(layout + 0x28);
    const float next = x - right;
    shellShift = {layout, root, x, next};
    x = next;
    return true;
}

bool FitSword(u32 bladeLayout, const Rect& stock, unsigned kind, bool tripleExtracts, Size& size) {
    Occupancy occupancy{};
    if (kind == 18) occupancy.foregroundHorn = ReadForegroundHornNotes(bladeLayout);
    if (tripleExtracts) {
        const auto extracts = Group(glaiveSlot);
        if (VisibleGroup(extracts) && Field(extracts) == 0x836f2760 && DrawsAfter(extracts, bladeLayout))
            occupancy.foregroundExtracts = extracts;
    }
    unsigned shellsFirst = 0, shellsEnd = 0;
    for (unsigned slot = 0; slot < 23; ++slot) {
        if (slot == bladeSlot) continue;
        const auto layout = Group(slot);
        if (layout && !Object(layout)) return false;
        const unsigned first = occupancy.count;
        if (VisibleGroup(layout) && !occupancy.Read(layout, Field(layout + 8), 0, 0)) return false;
        if (kind == 15 && slot == shellSlot) {
            shellsFirst = first;
            shellsEnd = occupancy.count;
        }
    }
    const auto shield = kind == 20 ? ReadShield() : Shield{};
    const float compactWidth = 48.0f / frameWidth;
    constexpr Size lifted{1, 0.7f, 1.25f};
    const struct { Size size; bool allowed; } sizes[] = {
        {lifted, occupancy.foregroundExtracts != 0},
        {{1, 1, 0}, true}, {{1, 13.0f / bladeHeight, 0}, true}, {{1, 0.7f, 0.625f}, true},
        {lifted, kind == 18 || (kind == 19 && !occupancy.foregroundExtracts)},
        {{compactWidth, 1, 0}, true}, {{compactWidth, 13.0f / bladeHeight, 0}, true},
        {{compactWidth, 0.7f, 0.625f}, true},
    };
    constexpr float shieldDrops[] = {0, 1, 2.5f};
    const float widths[] = {handleWidth, frameWidth - handleWidth - pointWidth, pointWidth};
    const float centerY = (stock.top + stock.bottom) * 0.5f;
    for (const auto& choice : sizes) {
        if (!choice.allowed) continue;
        const auto& candidate = choice.size;
        Rect pieces[3];
        float x = stock.left;
        for (unsigned i = 0; i < 3; ++i) {
            const float scaleY = i == 0 ? candidate.gripScale : 1.0f;
            pieces[i] = Transform(LocalRect(widths[i], bladeHeight, 1, swordOpaqueSpans[i]),
                                  x, centerY - candidate.rise, candidate.x, scaleY, 0);
            x += widths[i] * candidate.x;
        }
        if (Fits(occupancy, pieces, shield, {})) {
            size = candidate;
            return true;
        }
        if (shellsFirst != shellsEnd && candidate.x == 1
            && MoveShellRow(occupancy, shellsFirst, shellsEnd, pieces, x - stock.right + 3)) {
            size = candidate;
            return true;
        }
        const float right = x + 3 - shield.bounds.left;
        if (!shield.movable || right <= 0 || shield.bounds.left < stock.right - 2) continue;
        for (float down : shieldDrops) {
            const Offset offset{right, down};
            if ((Fits(occupancy, pieces, shield, offset) && PlaceShield(shield, offset))
                || (candidate.x == 1 && ShiftShieldPastOverload(occupancy, pieces, shield, offset))) {
                size = candidate;
                return true;
            }
        }
    }
    return false;
}
#endif

#include "q17_sharpness_feedback.inc"

bool Update() {
    const auto layout = Group(bladeSlot);
    const auto player = Field(battleHud);
    if (!VisibleGroup(layout) || !Object(player) || player != Field(0x0106c3f4)) return false;
    const auto body = Field(player + 0xe30), state = Field(player + 0xa29c), items = Field(0x00f1ef2c);
    if (!Object(body) || !Object(state) || !items) return false;
    const unsigned kind = Field<u8>(body + 0x1c0);
    const unsigned weapon = kind - 7u;
    if (weapon >= sizeof(meleeVtables) / sizeof(*meleeVtables) || !meleeVtables[weapon]
        || Field(player) != meleeVtables[weapon] || !Field(0x00f391a4 + 4 * weapon)
        || !BindBlade(layout)) return false;
    if (!(Field(blade.native[0].data + 0x58) & shown) && !(Field(blade.native[1].data + 0x58) & shown)
        && !(Field(blade.native[2].data + 0x58) & shown)) return false;
#ifdef Q17_WIDE_HUD
    if (Field<float>(blade.custom[1].data + 0x20) != frameWidth - handleWidth - pointWidth) return false;
    for (unsigned i = 0; i < 12; ++i)
        if (Field<float>(blade.custom[i].data + 0x24) != (i < 3 ? bladeHeight : fillHeight)) return false;
#endif
    const auto tier = Field<u8>(state + 0x293);
    const int current = Field<s16>(state + 0x294), cap = Field<s16>(state + 0x296);
    if (tier >= sizeof(tierColors) / sizeof(*tierColors) || cap <= 0 || cap > 450
        || current < 0 || current > cap) return false;
    const auto row = Native<0x002ec134, u32>(items, body + 0x1c0);
    constexpr u32 table = 0x00f38b22;
    if (row < table || row >= table + 14u * 119 || (row - table) % 14) return false;
    int ends[7];
    int previous = 0;
    for (unsigned i = 0; i < 7; ++i) {
        ends[i] = Field<s16>(row + 2 * i);
        if (ends[i] < previous || ends[i] > 450) return false;
        previous = ends[i];
    }
    if (cap > previous) return false;

    const auto base = blade.native[0].data;
    Rect stock{};
    Size size{};
    constexpr u32 extractMask = 0x01c00000; // The native three-extract predicate at 0x00b2a52c.
    const bool tripleExtracts = kind == 19 && (Field(state + 0x1f4) & extractMask) == extractMask;
    if (!Bounds(layout, blade.native[0], stock, false) || !FitSword(layout, stock, kind, tripleExtracts, size))
        return false;
#ifdef Q17_WIDE_HUD
    const float x = swordX - Field<float>(layout + 0x34);
#else
    const float x = Field<float>(base + 0x10);
#endif
    const float y = Field<float>(base + 0x14) + size.rise;
    for (unsigned i = 0; i < 4; ++i) {
        blade.hidden[i] = (Field(blade.native[i].data + 0x58) & shown) != 0;
        Show(layout, blade.native[i], false);
    }
    Place(layout, blade.custom[0], x, y, handleWidth * size.x, size.gripScale);
    Place(layout, blade.custom[1], x - handleWidth * size.x, y,
          (frameWidth - handleWidth - pointWidth) * size.x, 1.0f);
    Place(layout, blade.custom[2], x - (frameWidth - pointWidth) * size.x, y, pointWidth * size.x, 1.0f);
    int painted = current;
    unsigned paintTier = tier;
    Feedback::BandSample(player, body, state, row, cap, painted, paintTier);
    const auto color = tierColors[paintTier];
    for (unsigned i = 0; i < 3; ++i) Tint(layout, blade.custom[i], color);
    const float start = x - fillInset * size.x;
    const float center = y + fillCenterOffset;
    const float scale = fillWidth * size.x / cap;
    int lower = 0;
    for (unsigned i = 0; i < 7; ++i) {
        const int high = ends[i] < cap ? ends[i] : cap;
        const int filled = painted < high ? painted : high;
        Place(layout, blade.custom[3 + i], start - lower * scale, center,
              Max(0.0f, (filled - lower) * scale), 1.0f);
        lower = high;
    }
    const float edge = start - painted * scale;
    Place(layout, blade.custom[10], edge, center, (cap - painted) * scale, 1.0f);
    const float sheen = Min(1.5f * size.x, painted * scale);
    Place(layout, blade.custom[11], edge + sheen, center, sheen, 1.0f);
    Tint(layout, blade.custom[11], Highlight(color));
    blade.displayed = true;
    Feedback::UpdateFeedback(player, state, row, current, cap, tier, x, y, start, edge, center, scale);
    return true;
}
}

extern "C" __attribute__((used, noinline))
void Q17HudPolicy(ReplayFrame* frame, unsigned) {
    frame->lr = 0x00b6c65c;
    frame->next = 0x00b6df4c;
    const bool on = enabled.load(std::memory_order_acquire);
    if (!on && !blade.displayed && !LayoutShifted()) return;
    RestoreOffsets();
    RestoreBlade();
    frame->r[0] = Native<0x00b6df4c, u32>();
    frame->next = frame->lr;
    if (!on || !Update()) { Feedback::Reset(); HideBlade(); }
}

FRAME_REPLAY(Q17HudReplay, 0, Q17HudPolicy)

namespace {
void Toggle(MenuEntry* entry) {
    const bool on = !enabled.load(std::memory_order_acquire);
    if (on && !hook.IsEnabled()) {
        constexpr struct { u32 address, word; } guards[] = {
            {0x00b6c658, 0xeb00063b}, {0x00b6df4c, 0xe92d4ff0},
            {0x00b6e11c, 0xeb002c91},
            {0x002ec134, 0xe92d4030}, {0x00ace98c, 0xe92d4070}, {0x00acfa2c, 0xe52d4004},
        };
        for (const auto& guard : guards) {
            if (!SharedAdapter::NativeWord(guard.address, guard.word)) {
                entry->Name() = "Rise Sharpness Gauge [OFF] (hook refused)";
                return;
            }
        }
        if (!Feedback::Attach() || !SharedAdapter::AttachReplay(hook, guards[0].address, guards[0].word,
                                         reinterpret_cast<u32>(&Q17HudReplay))) {
            entry->Name() = "Rise Sharpness Gauge [OFF] (hook refused)";
            return;
        }
    }
    Feedback::readyState.store(0, std::memory_order_release);
    enabled.store(on, std::memory_order_release);
    entry->Name() = on ? "Rise Sharpness Gauge [ON]" : "Rise Sharpness Gauge [OFF]";
    FeatureSettings::Changed(entry, on);
}
}

void Append(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("Rise Sharpness Gauge [OFF]", nullptr, Toggle,
                                "Show sharpness bands and animate tier drops and recovery in place of sharpness messages.");
    FeatureSettings::Track(FeatureSettings::Id::SharpnessHud, entry, nativePreimages);
    menu.Append(entry);
}
}
