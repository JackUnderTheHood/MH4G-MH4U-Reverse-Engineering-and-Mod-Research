#pragma once

#include "gp_b_draw_packets.hpp"

namespace GpBNativeList {
using namespace GpBDrawPackets;
constexpr uint32_t BlockWords = 26;
constexpr uint32_t TerminalOffsets[] = {14, 24};
constexpr uint32_t FinalizerWords = 8;
constexpr uint32_t BaselineHeadroom = (ExtraWords + FinalizerWords) * sizeof(uint32_t);
constexpr uint32_t EmissionHeadroom = BaselineHeadroom + 2 * EmissionWords * sizeof(uint32_t);

struct Scope {
    uint32_t generation, owner, thread;
};

struct Claim {
    Scope scope;
    uint32_t address, role;
    uint32_t words[BlockWords];
};

inline bool SameScope(const Scope& a, const Scope& b) {
    return a.generation && a.owner && a.thread && a.generation == b.generation &&
           a.owner == b.owner && a.thread == b.thread;
}

inline bool Resolve(const uint32_t* list, uint32_t count, uint32_t address, const Scope& scope,
                    const Claim (&claims)[RoleCount], uint32_t claimCount, Target (&targets)[RoleCount]) {
    if (!list || !address || (address & 15) || (count & 1) || count < BlockWords ||
        count > (UINT32_MAX - address) / 4 || !claimCount || claimCount > RoleCount) return false;
    uint32_t roles = 0;
    for (uint32_t i = 0; i < claimCount; ++i) {
        const auto& claim = claims[i];
        if (!SameScope(scope, claim.scope) || claim.role >= RoleCount ||
            (roles & (1u << claim.role)) || claim.address < address ||
            ((claim.address - address) & 7)) return false;
        const uint32_t start = (claim.address - address) / 4;
        if (start > count - BlockWords ||
            memcmp(list + start, claim.words, sizeof(claim.words)) != 0) return false;
        uint32_t terminal = 0;
        for (const auto offset : TerminalOffsets) {
            if (!MatchesIndexedDraw(list + start + offset, claim.role)) continue;
            if (terminal) return false;
            terminal = start + offset;
        }
        if (!terminal) return false;
        const Target target{terminal, claim.role, {}, 0, 0};
        uint32_t slot = i;
        while (slot && targets[slot - 1].word > target.word) {
            targets[slot] = targets[slot - 1];
            --slot;
        }
        targets[slot] = target;
        roles |= 1u << claim.role;
    }
    for (uint32_t i = 1; i < claimCount; ++i) {
        if (targets[i].word - targets[i - 1].word < BlockWords) return false;
    }

    uint32_t state[StateCount] = {}, known[StateCount] = {};
    uint32_t next = 0, gsMode = UINT32_MAX, exclusive = UINT32_MAX;
    bool lastVsUploadSafe = false;
    bool restarted = false;
    for (uint32_t cursor = 0; cursor < count;) {
        const uint32_t header = list[cursor + 1];
        const uint32_t values = 1 + ((header >> 20) & 0xff);
        const uint32_t span = (values + 2) & ~1u;
        if ((header & 0x70000000) || span > count - cursor) return false;
        const uint32_t firstReg = header & 0xffff;
        const bool grouped = (header >> 31) != 0;
        const uint32_t lastReg = firstReg + (grouped ? values - 1 : 0);
        if ((firstReg <= 0x10 && lastReg >= 0x10) ||
            (firstReg <= 0x23d && lastReg >= 0x23c)) return false;
        if (next < claimCount && targets[next].word < cursor + span) {
            if (targets[next].word != cursor || header != 0x000F022F) return false;
            for (uint32_t field = 0; field < StateCount; ++field) {
                if (field < FieldCount && known[field] != UINT32_MAX) return false;
                if (field >= FieldCount && field <= TextureUnits) {
                    const uint32_t needed = field == Color ? 0xFFFFFFu : (field == VertexBools ? 0xFFFFu : 0xFFu);
                    if ((known[field] & needed) == needed &&
                        (field != VertexBools || lastVsUploadSafe || exclusive == 1 || gsMode == 2))
                        targets[next].knownExtra |= 1u << field;
                }
                targets[next].before[field] = state[field];
            }
            auto& target = targets[next++];
            if (!AdmitState(target)) return false;
            if (restarted && count - cursor >= 4 &&
                list[cursor + 2] == 1 && list[cursor + 3] == 0x00010245)
                target.emissionAlpha = EmissionAlpha(target, known);
        }
        if (next == claimCount) {
            cursor += span;
            continue;
        }
        const uint32_t byteMask = (header >> 16) & 15;
        static constexpr uint32_t WordMasks[] = {
            0x00000000u, 0x000000ffu, 0x0000ff00u, 0x0000ffffu,
            0x00ff0000u, 0x00ff00ffu, 0x00ffff00u, 0x00ffffffu,
            0xff000000u, 0xff0000ffu, 0xff00ff00u, 0xff00ffffu,
            0xffff0000u, 0xffff00ffu, 0xffffff00u, 0xffffffffu,
        };
        const uint32_t mask = WordMasks[byteMask];
        // Intermediate GS mode changes can invalidate VS bool restoration.
        const uint32_t firstValue = grouped || firstReg == 0x229 || firstReg == 0x253 ? 0 : values - 1;
        for (uint32_t j = firstValue; j < values; ++j) {
            const uint32_t reg = firstReg + (grouped ? j : 0);
            const uint32_t data = list[cursor + (j ? j + 1 : 0)];
            if (reg == 0x25F && (byteMask & 1)) restarted = (data & 1) != 0;
            if (reg == 0x22E || reg == 0x22F || reg == 0x25E) restarted = false;
            // A VS bool write can mirror into GS. Restore only if both writes have the same effect there.
            if (reg == 0x280) lastVsUploadSafe = false;
            if (reg == 0x2B0) lastVsUploadSafe = true;
            if ((reg == 0x229 || reg == 0x253) && (byteMask & 1)) {
                uint32_t& old = reg == 0x229 ? gsMode : exclusive;
                const uint32_t updated = data & (reg == 0x229 ? 3u : 1u);
                if (old != updated) lastVsUploadSafe = false;
                old = updated;
            }
            uint32_t field = StateCount;
            switch (reg) {
            case Registers[0]: field = 0; break;
            case Registers[1]: field = 1; break;
            case Registers[2]: field = 2; break;
            case Registers[3]: field = 3; break;
            case Registers[4]: field = 4; break;
            case Registers[5]: field = 5; break;
            case Registers[6]: field = 6; break;
            case Registers[7]: field = 7; break;
            case Registers[8]: field = 8; break;
            case Registers[9]: field = 9; break;
            case Registers[10]: field = 10; break;
            case Registers[11]: field = 11; break;
            case Registers[12]: field = 12; break;
            case Registers[13]: field = 13; break;
            case Registers[14]: field = 14; break;
            case Registers[15]: field = 15; break;
            case Registers[16]: field = 16; break;
            case Registers[17]: field = 17; break;
            }
            if (mask && field < StateCount) {
                state[field] = (state[field] & ~mask) | (data & mask);
                known[field] |= mask;
            }
        }
        cursor += span;
    }
    return next == claimCount;
}

// The caller still owns the arena and has yet to publish its next native job.
inline uint32_t ExpandPending(uint32_t* list, uint32_t count, uint32_t capacity,
                             uint32_t address, const Scope& scope, const Claim (&claims)[RoleCount],
                             uint32_t claimCount, uint32_t parentJump, uint32_t chainedLength, uint32_t jobFlags) {
    if (!claimCount || claimCount > RoleCount) return 0;
    uint32_t extraWords = claimCount * DrawWords;
    if (parentJump || chainedLength || (jobFlags & 4) || count > capacity ||
        extraWords + FinalizerWords > capacity - count ||
        capacity > (UINT32_MAX - address) / 4) return 0;
    if (reinterpret_cast<uintptr_t>(list) & 3) return 0;
    Target targets[RoleCount] = {};
    if (!Resolve(list, count, address, scope, claims, claimCount, targets)) return 0;

    uint32_t emissionWords = 0;
    for (uint32_t i = 0; i < claimCount; ++i) {
        if (targets[i].emissionAlpha) emissionWords += EmissionWords;
    }
    if (emissionWords <= capacity - count - extraWords - FinalizerWords) {
        extraWords += emissionWords;
    } else {
        for (auto& target : targets) target.emissionAlpha = 0;
    }

    uint32_t end = count, expansion = extraWords;
    for (uint32_t remaining = claimCount; remaining; --remaining) {
        const auto& target = targets[remaining - 1];
        uint32_t* terminal = list + target.word;
        const uint32_t value = terminal[0], header = terminal[1];
        memmove(terminal + 2 + expansion, terminal + 2,
                (end - target.word - 2) * sizeof(uint32_t));
        expansion -= DrawWords + (target.emissionAlpha ? EmissionWords : 0);
        WriteDraw(terminal + expansion, target, value, header, target.emissionAlpha);
        end = target.word;
    }
    return count + extraWords;
}
} // namespace GpBNativeList
