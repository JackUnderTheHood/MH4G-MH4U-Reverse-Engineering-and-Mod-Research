extern "C" bool ValorBlueShieldRequested();
// JPN v1.2 assigns ui203 and ui204 in the same quest HUD initializer as ui202.
constexpr u32 partyHud = 0x01064eb8;
constexpr u32 fieldHud = 0x0106502c;
constexpr u32 questKeys[] = {
    0x2e7fa61d, 0x8293d551, 0xd07f4aa2, 0x7d586a04, 0xbd56507d, 0x836f2760, 0xff5a1702, 0x33733fb2,
    0x7f2f0061, 0xb2da1296, 0xed4909b6, 0x9a4e3920, 0x363b1363, 0x60e2cd34, 0xaf07386b, 0x74edbe16,
    0x506257b6, 0x4c5c38e3, 0xfbc91cf3, 0x138be89e, 0x81f165c8, 0xffc7e011, 0x8d5c9685,
};
constexpr u32 partyKeys[] = {
    0x8ac1ccc4, 0xfdc6fc52, 0x64cfade8, 0x13c89d7e, 0x4639c2c3, 0x60497133, 0x174e41a5, 0x892ad406,
};
constexpr u32 fieldKeys[] = {0x8878d042, 0xa8c69976, 0x07e3ccfc, 0xee8ca3bf};
constexpr u32 shieldHolderKey = 0xec494b0b; // ui202_shield
constexpr u32 shellMeterHolderKey = 0xbb489602; // ui202_b_null02
constexpr float swordX = 155, swordY = 99;

struct LayoutBinding {
    u32 slot, layout, root, key;
    Pane pane;
    u32 paneKey;
    u8 kind;

    bool Current() const {
        return Field(slot) == layout && Object(layout) && Object(root)
            && Field(layout) == key && Field(layout + 8) == root
            && (!pane.node || (Object(pane.node) && Object(pane.data)
                && Field(pane.node) == paneKey && Field(pane.node + 8) == pane.data
                && Field<u8>(pane.node + 0x10) == kind && !Field(pane.node + 0x1c)));
    }

    u32 Position() const {
        if (!pane.node) return layout + 0x28;
        return pane.data + (kind == 0 ? 0x10 : 0);
    }
};

struct LayoutMove { LayoutBinding binding; Offset before, after; };
LayoutMove layoutMoves[24];
unsigned layoutMoveCount = 0;

bool LayoutShifted() { return layoutMoveCount != 0; }

void RestoreOffsets() {
    while (layoutMoveCount) {
        const auto& move = layoutMoves[--layoutMoveCount];
        if (!move.binding.Current()) continue;
        const auto position = move.binding.Position();
        auto& x = Field<float>(position);
        auto& y = Field<float>(position + 4);
        bool changed = false;
        if (x == move.after.x && x != move.before.x) {
            x = move.before.x;
            changed = true;
        }
        if (y == move.after.y && y != move.before.y) {
            y = move.before.y;
            changed = true;
        }
        if (changed && move.binding.pane.node) Refresh(move.binding.layout, move.binding.pane);
    }
}

bool IncreasesOverlap(Rect original, Rect otherOriginal, Rect moved, Rect otherMoved) {
    const float width = Min(moved.right, otherMoved.right) - Max(moved.left, otherMoved.left);
    const float height = Min(moved.bottom, otherMoved.bottom) - Max(moved.top, otherMoved.top);
    if (width <= 0 || height <= 0) return false;
    const float originalWidth = Min(original.right, otherOriginal.right) - Max(original.left, otherOriginal.left);
    const float originalHeight = Min(original.bottom, otherOriginal.bottom) - Max(original.top, otherOriginal.top);
    return width > originalWidth || height > originalHeight;
}

struct HudPlacement {
    Rect sword[3], extension[2];
    ForegroundHornNotes horn;
    u32 foregroundExtracts;
    struct Item { Rect box; u8 owner; } items[256];
    struct Target {
        LayoutBinding binding;
        Offset offset;
        bool side, hit;
    } targets[24];
    unsigned count = 0, visits = 0, targetCount = 0;
    u8 overloadNotice = 0;

    bool Keep(Rect rect, u8 owner = 0) {
        if (count == sizeof(items) / sizeof(*items)) return false;
        items[count++] = {rect, owner};
        return true;
    }

    u8 Own(LayoutBinding binding, bool side) {
        if (targetCount == sizeof(targets) / sizeof(*targets)) return 0;
        targets[targetCount++] = {binding, {}, side, false};
        return targetCount; // Zero denotes a fixed pane.
    }

    bool Read(LayoutBinding binding, u32 node, u32 parent, unsigned depth, u8 owner, bool layered) {
        if (depth > 4) return false;
        for (; node; node = Field(node + 0x14)) {
            if (++visits > 448 || !Object(node) || Field(node + 0x1c) != parent) return false;
            const auto data = Field(node + 8);
            if (!Object(data)) return false;
            const auto kind = Field<u8>(node + 0x10);
            const auto key = Field(node);
            const bool chargeBlade = binding.key == questKeys[chargeBladeSlot];
            const bool gunlance = binding.key == questKeys[13];
            if (kind == 1) {
                // The native red holder is hidden during Valor. Keep its transform
                // for the separate blue sprite, without showing red descendants.
                const bool holderVisible = (Field(data + 0x24) & 1) != 0;
                if (!holderVisible && (parent || !chargeBlade || key != shieldHolderKey)) continue;
                auto childOwner = owner;
                if (!parent && (chargeBlade || (gunlance && key == shellMeterHolderKey))) {
                    childOwner = Own({binding.slot, binding.layout, binding.root, binding.key, {node, data}, key, kind},
                                     key == shieldHolderKey);
                    if (!childOwner) return false;
                }
                if (!holderVisible) continue;
                const bool note = !parent && binding.layout == horn.layout
                    && horn.Contains(key, Field<float>(data + 4));
                if (!Read(binding, Field(node + 0x20), node, depth + 1, childOwner, layered || note))
                    return false;
                continue;
            }
            if (kind == 2 && binding.slot >= partyHud && binding.slot < partyHud + 32) continue;
            if (kind != 0) return false;
            // The blue icon is a root sprite. Reserve its actual footprint under
            // the native holder, which the later Valor draw follows after Commit.
            // Reconstruct its centre each pass, never from last frame's shifted X.
            const bool blue = chargeBlade && !parent && key == 0xffed0e5d;
            if (!(Field(data + 0x58) & shown) && !(blue && ValorBlueShieldRequested())) continue;
            Rect rect{};
            if (!Bounds(binding.layout, {node, data}, rect)) return false;
            auto paneOwner = owner;
            if (blue) {
                for (unsigned i = 0; i < targetCount; ++i) {
                    const auto& holder = targets[i].binding;
                    if (holder.layout != binding.layout || holder.paneKey != shieldHolderKey) continue;
                    const auto flash = Field(holder.pane.node + 0x20);
                    const auto icon = Object(flash) ? Field(flash + 0x14) : 0u;
                    const Pane native{icon, Object(icon) ? Field(icon + 8) : 0u};
                    Rect box{};
                    if (!Current(native, shieldNames[1]) || Field(icon + 0x1c) != holder.pane.node ||
                        !Bounds(binding.layout, native, box, false, holder.pane.node)) return false;
                    rect = Moved(rect, {(box.left + box.right - rect.left - rect.right) * 0.5f,
                                        (box.top + box.bottom - rect.top - rect.bottom) * 0.5f});
                    paneOwner = static_cast<u8>(i + 1);
                    break;
                }
                if (!paneOwner) return false;
            }
            if (rect.right == rect.left || rect.bottom == rect.top) continue;
            const bool extractGlow = binding.layout == foregroundExtracts
                && (key == 0x48cf33d2 || key == 0x3fc80344 || key == 0xa6c152fe);
            const bool hit = !layered && !extractGlow
                && (Overlap(rect, extension[0]) || Overlap(rect, extension[1]));
            const bool overload = binding.key == questKeys[warningSlot] && key == overloadName;
            if ((hit || overload) && !paneOwner && !parent) {
                switch (binding.key) {
                    case questKeys[7]: case questKeys[8]: case questKeys[9]: case questKeys[13]:
                    case questKeys[15]: case questKeys[16]:
                        paneOwner = Own({binding.slot, binding.layout, binding.root, binding.key, {node, data}, key, kind},
                                        binding.key == questKeys[16]);
                        break;
                }
            }
            if (overload) overloadNotice = paneOwner;
            if (hit) {
                if (!paneOwner) return false;
                targets[paneOwner - 1].hit = true;
            }
            if (!Keep(rect, paneOwner)) return false;
        }
        return true;
    }

    bool Collect(u32 slot, u32 key) {
        const auto layout = Field(slot);
        if (layout && !Object(layout)) return false;
        if (!VisibleGroup(layout)) return true;
        const auto root = Field(layout + 8);
        if (Field(layout) != key || !Object(root)) return false;
        const LayoutBinding binding{slot, layout, root, key, {}, 0, 0};
        const auto owner = key == questKeys[shellSlot] ? Own(binding, true) : 0;
        if (key == questKeys[shellSlot] && !owner) return false;
        return Read(binding, root, 0, 0, owner, false);
    }

    bool FindPosition(u8 owner, Offset direction, Offset& offset, u8 ignored = 0,
                      float gap = 0.5f) const {
        float distance = 0;
        for (unsigned attempt = 0; attempt <= count + 3; ++attempt) {
            offset = {distance * direction.x, distance * direction.y};
            float next = distance;
            for (unsigned i = 0; i < count; ++i) {
                const auto& item = items[i];
                if (item.owner != owner) continue;
                const auto rect = item.box;
                const auto moved = Moved(rect, offset);
                if (moved.left < Min(-200, rect.left) || moved.right > Max(200, rect.right)
                    || moved.bottom > Max(120, rect.bottom)) return false;
                const auto clear = [&](Rect obstacle) {
                    const float edge = direction.x > 0 ? obstacle.right - rect.left
                        : direction.x < 0 ? rect.right - obstacle.left : obstacle.bottom - rect.top;
                    next = Max(next, edge + gap);
                };
                for (auto piece : sword)
                    if (Overlap(moved, piece)) clear(piece);
                for (unsigned j = 0; j < count; ++j) {
                    const auto& other = items[j];
                    if (other.owner == owner || (ignored && other.owner == ignored)) continue;
                    const auto obstacle = other.owner ? Moved(other.box, targets[other.owner - 1].offset) : other.box;
                    if (IncreasesOverlap(rect, other.box, moved, obstacle)) clear(obstacle);
                }
            }
            if (next == distance) return true;
            distance = next;
        }
        return false;
    }

    bool Place() {
        for (unsigned i = 0; i < targetCount; ++i) {
            auto& target = targets[i];
            if (!target.hit || target.offset.x || target.offset.y) continue;
            if (target.binding.paneKey == shieldHolderKey && overloadNotice) {
                Offset near{}, far{};
                const bool nearby = FindPosition(i + 1, {1, 0}, near, overloadNotice);
                const bool clear = FindPosition(i + 1, {1, 0}, far);
                // The notice can fit edge to edge between the moved shield and the roster.
                if (nearby && (!clear || near.x < far.x)) {
                    target.offset = near;
                    Offset drop{};
                    if (FindPosition(overloadNotice, {0, 1}, drop, 0, 0) && (!clear || near.x + drop.y < far.x)) {
                        targets[overloadNotice - 1].offset = drop;
                        continue;
                    }
                    target.offset = {};
                }
                if (!clear) return false;
                target.offset = far;
                continue;
            }
            float distance = 401;
            const Offset directions[] = {{1, 0}, {0, 1}, {-1, 0}};
            for (auto direction : directions) {
                if (target.side && direction.x != 1) break;
                Offset offset;
                if (!FindPosition(i + 1, direction, offset)) continue;
                const float length = std::fabs(offset.x) + offset.y;
                if (length >= distance) continue;
                distance = length;
                target.offset = offset;
            }
            if (distance == 401) return false;
        }
        return true;
    }

    bool Commit() const {
        unsigned moves = 0;
        for (unsigned i = 0; i < targetCount; ++i) {
            const auto& target = targets[i];
            const auto& binding = target.binding;
            const auto offset = target.offset;
            if (!offset.x && !offset.y) continue;
            if (!binding.Current()) return false;
            if (binding.pane.node && !Field(binding.pane.node + 0xc)) {
                Refresh(binding.layout, binding.pane);
                if (!Field(binding.pane.node + 0xc) || !BindBlade(blade.layout)) return false;
            }
            const auto position = binding.Position();
            const Offset before{Field<float>(position), Field<float>(position + 4)};
            layoutMoves[moves++] = {binding, before, {before.x - offset.x, before.y - offset.y}};
        }
        for (unsigned i = 0; i < moves; ++i) {
            const auto& move = layoutMoves[i];
            const auto position = move.binding.Position();
            if (move.before.x != move.after.x) Field<float>(position) = move.after.x;
            if (move.before.y != move.after.y) Field<float>(position + 4) = move.after.y;
            if (move.binding.pane.node) Refresh(move.binding.layout, move.binding.pane);
        }
        layoutMoveCount = moves;
        return true;
    }
};

bool FitSword(u32 layout, const Rect& stock, unsigned kind, bool, Size& size) {
    const float anchor = Field<float>(layout + 0x28);
    if (anchor != 0 && anchor != -20 && anchor != -34) return false;
    HudPlacement placement{};
    constexpr float center = -swordY;
    constexpr float widths[] = {handleWidth, frameWidth - handleWidth - pointWidth, pointWidth};
    float x = -swordX - anchor;
    // The stock 48-unit sword uses the same alpha outline and Y anchor.
    const float stockTip = x + 32 + 16 * swordOpaqueSpans[2][2] / spanUnits;
    for (unsigned i = 0; i < 3; ++i) {
        auto piece = Moved(LocalRect(widths[i], bladeHeight, 1, swordOpaqueSpans[i]), {x, center});
        placement.sword[i] = piece;
        if (i) {
            piece.left = Max(piece.left, stockTip);
            placement.extension[i - 1] = piece;
        }
        x += widths[i];
    }

    if (kind == 18) placement.horn = ReadForegroundHornNotes(layout);
    if (kind == 19) {
        const auto extracts = Group(glaiveSlot);
        if (VisibleGroup(extracts) && Field(extracts) == questKeys[glaiveSlot] && DrawsAfter(extracts, layout))
            placement.foregroundExtracts = extracts;
    }
    for (unsigned i = 0; i < 23; ++i)
        if (i != bladeSlot && !placement.Collect(hud + 4 * i, questKeys[i])) return false;
    for (unsigned i = 0; i < 8; ++i)
        if (!placement.Collect(partyHud + 4 * i, partyKeys[i])) return false;
    for (unsigned i = 0; i < 4; ++i)
        if (!placement.Collect(fieldHud + 4 * i, fieldKeys[i])) return false;
    if (!placement.Place() || !placement.Commit()) return false;
    size = {1, 1, (stock.top + stock.bottom) * 0.5f - center};
    return true;
}
