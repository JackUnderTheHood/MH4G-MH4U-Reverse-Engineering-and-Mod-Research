#pragma once
#include "inventory.inc"

namespace Western {
// This is private work memory for one open menu. Rebuild the index on entry,
// a filter change, or a new query. Reading a row never scans the full table.
struct Browser {
    unsigned count, lang, kind;
    unsigned short order[sizeof(sets) / sizeof(*sets)];
};
static_assert(sizeof(Browser) < 2048);

static bool matchesSet(const Appearance& set, unsigned lang, Text query) {
    if (WesternMatches(set.label.text[lang], query)) return true;
    for (unsigned col = 0; col < 5; ++col)
        if (set.ids[col] && WesternMatches(pieceNames[col][set.ids[col]].text[lang], query))
            return true;
    return false;
}

// kind 0 browses armor. Kinds 7..20 must come from the equipped weapon.
extern "C" unsigned WesternFilter(Browser* grid, unsigned lang, unsigned kind, unsigned sex,
                                  unsigned rank, unsigned rarity, Text query) {
    if (!grid) return 0;
    grid->count = 0;
    const bool search = query && *query;
    if (!lang || lang > languages || sex > 1 || (!search && (rank > 3 || !rarity || rarity > 10)))
        return 0;
    grid->lang = lang - 1;
    grid->kind = kind;
    if (!kind) {
        unsigned index = 0;
        for (const auto& set : sets) {
            if ((set.sex & (1u << sex)) &&
                (search ? matchesSet(set, lang - 1, query) : set.rank == rank && set.rarity == rarity))
                grid->order[grid->count++] = index;
            ++index;
        }
    } else if (kind >= 7 && kind <= 20) {
        unsigned end = firstWeapon[kind - 6];
        for (unsigned i = firstWeapon[kind - 7]; i < end; ++i) {
            const auto& w = weapons[i];
            if (search ? WesternMatches(w.label.text[lang-1], query) : w.rank == rank && w.rarity == rarity)
                grid->order[grid->count++] = i;
        }
    }
    return grid->count;
}

extern "C" Text WesternRow(const Browser* grid, unsigned row) {
    if (!grid || row >= grid->count) return nullptr;
    unsigned index = grid->order[row];
    return grid->kind ? weapons[index].label.text[grid->lang] : sets[index].label.text[grid->lang];
}

extern "C" unsigned WesternDonor(const Browser* grid, unsigned row, unsigned column, unsigned baseKind) {
    constexpr unsigned armorKinds[] = {5, 1, 2, 3, 4};
    if (!grid || row >= grid->count) return 0;
    unsigned index = grid->order[row];
    if (grid->kind)
        return !column && baseKind == grid->kind ? weapons[index].id : 0;
    return column < 5 && armorKinds[column] == baseKind ? sets[index].ids[column] : 0;
}

extern "C" Text WesternPiece(const Browser* grid, unsigned row, unsigned column) {
    if (!grid || row >= grid->count || column >= 5) return nullptr;
    unsigned i = grid->order[row];
    if (grid->kind) return column ? nullptr : weapons[i].label.text[grid->lang];
    unsigned id = sets[i].ids[column];
    return id ? pieceNames[column][id].text[grid->lang] : nullptr;
}
}
