#pragma once

// Included beside the native character and catalog definitions in menu.cpp.
// All mutable state is owned by the game's UI / actor initialization path.
extern "C" int TransmogFile(unsigned, unsigned, void*, unsigned, bool);
namespace Wardrobe {
constexpr unsigned slots = 3;
constexpr unsigned maxItems = 1500;
constexpr Word signature = 0x3147544d;  // MTG1
constexpr Word format = 1;
struct Item {
    Byte original[28];
    std::uint16_t donor;
};
struct Bank {
    Word magic, version, slot, revision;
    Byte name[24];
    Word sex;
    Item items[maxItems];
    Word checksum;
};
static_assert(sizeof(Bank) == 45048, "SD appearance bank");
struct Profile {
    Bank data;
    unsigned newest;
    bool loaded;
    bool verified;
};
Profile profiles[slots]{};
Bank scratch{};
alignas(4) Byte fieldModels[5][28]{};

static inline __attribute__((always_inline)) bool Enabled() {
    return __atomic_load_n(&transmogEnabled, __ATOMIC_ACQUIRE);
}

bool Equal(const Byte* a, const Byte* b, unsigned size) {
    return __builtin_memcmp(a, b, size) == 0;
}

constexpr Word fnvPrime = 16777619u;
constexpr Word ZeroFactor(unsigned count) {
    return count ? fnvPrime * ZeroFactor(count - 1) : 1u;
}

Word Checksum(const Bank& data) {
    const auto* bytes = reinterpret_cast<const Byte*>(&data);
    Word hash = 2166136261u;
    // A zero byte in FNV-1a multiplies the running hash by the prime. Fold
    // sixteen such multiplications only after checking every bit of the block.
    constexpr unsigned span = sizeof(Bank) - sizeof(Word);
    constexpr unsigned block = 16;
    static_assert(span % block == 4 && alignof(Bank) >= 4, "Aligned bank checksum");
    for (unsigned i = 0; i < span % block; ++i) hash = (hash ^ bytes[i]) * fnvPrime;
    for (unsigned i = span % block; i < span; i += block) {
        Word bits = 0;
        #pragma GCC unroll 4
        for (unsigned j = 0; j < block; j += sizeof(Word)) {
            Word value;
            __builtin_memcpy(&value, __builtin_assume_aligned(bytes + i + j, 4), sizeof(value));
            bits |= value;
        }
        if (!bits) {
            hash *= ZeroFactor(block);
            continue;
        }
        #pragma GCC unroll 16
        for (unsigned j = 0; j < block; ++j) hash = (hash ^ bytes[i+j]) * fnvPrime;
    }
    return hash;
}

bool Valid(const Bank& data, unsigned slot) {
    return data.magic == signature && data.version == format && data.slot == slot &&
           data.revision && data.sex <= 1 && data.checksum == Checksum(data);
}

extern "C" bool TransmogEqualName(const Byte* saved, const Byte* current);
static inline __attribute__((always_inline)) bool SameHunter(const Bank& data, Byte* block) {
    // The save slot is checked by Get. Sex selects an appearance at read
    // time and may change independently of the name and box records.
    if (reinterpret_cast<Word>(block) & 3) return Equal(data.name, block, sizeof(data.name));
    static_assert(sizeof(data.name) == 24 && __builtin_offsetof(Bank, name) % 4 == 0,
                  "Six aligned name words");
    return TransmogEqualName(data.name, block);
}

static __attribute__((noinline)) Profile* Load(unsigned slot, Byte* block) {
    if (!At<std::uint16_t>(block, 0)) return nullptr;
    auto& p = profiles[slot];
    p.loaded = false;
    p.verified = false;
    {
        bool found = false, absent = true;
        for (unsigned i = 0; i < 2; ++i) {
            const int result = TransmogFile(slot, i, &scratch, sizeof(Bank), false);
            absent &= result == 0;
            if (result != 1 || !Valid(scratch, slot)) continue;
            // A lone valid bank may be recovery from an interrupted write.
            // Allow the next confirmation to replenish its alternate.
            if (found) p.verified = true;
            if (!found || static_cast<std::int32_t>(scratch.revision - p.data.revision) > 0) {
                p.data = scratch;
                p.newest = i;
                found = true;
            }
        }
        // Leave unknown or damaged files intact if neither copy is valid.
        if (!found && !absent) return nullptr;
        if (!found) {
            p.data = {};
            p.newest = 1;
        }
    }
    if (!p.data.magic || !SameHunter(p.data, block)) {
        p.verified = false;
        const auto revision = p.data.revision;
        p.data = {};
        p.data.magic = signature;
        p.data.version = format;
        p.data.slot = slot;
        p.data.revision = revision;
        p.data.sex = block[0x18] & 1;
        for (unsigned i = 0; i < sizeof(p.data.name); ++i) p.data.name[i] = block[i];
    }
    p.loaded = true;
    return &p;
}

static inline __attribute__((always_inline)) Profile* Get(unsigned slot, Byte* block) {
    if (slot >= slots || !block) return nullptr;
    auto& p = profiles[slot];
    // A title preview can select a different hunter in the same slot.
    // Load only publishes profiles with a nonempty name. Comparing all
    // 24 bytes also rejects an empty name without a second read on hits.
    if (__builtin_expect(p.loaded && SameHunter(p.data, block), true)) return &p;
    return Load(slot, block);
}

Profile* Current(Byte* character) {
    if (!character || character != *reinterpret_cast<Byte**>(characterOwner)) return nullptr;
    return Get(At<Word>(character, 0x50), character + 0x58);
}

bool Allowed(unsigned kind, unsigned donor, unsigned sex) {
    if (kind >= 1 && kind <= 5) return CanWear(Column(kind), donor, sex);
    return WeaponModel(kind, donor) != 0;
}

unsigned Counterpart(unsigned part, unsigned id, unsigned sex) {
    if (!id || part >= 5 || sex > 1) return 0;
    for (const auto& pair : armorSexPairs) {
        if (catalogEntries[pair[sex ^ 1]].ids[part] != id) continue;
        const auto target = catalogEntries[pair[sex]].ids[part];
        return CanWear(part, target, sex) ? target : 0;
    }
    return 0;
}

// The 30-byte bank stride and the native box guarantee halfword alignment
// only. Compare all 28 bytes without unaligned ARM word loads.
static __attribute__((noinline))
bool SameRecord(const Item& item, const Byte* record) {
    #pragma GCC unroll 14
    for (unsigned i = 0; i < sizeof(item.original); i += 2) {
        std::uint16_t a, b;
        __builtin_memcpy(&a, __builtin_assume_aligned(item.original + i, 2), 2);
        __builtin_memcpy(&b, __builtin_assume_aligned(record + i, 2), 2);
        if (a != b) return false;
    }
    return true;
}

static inline __attribute__((always_inline)) unsigned Half(const Byte* record, unsigned offset) {
    std::uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(record + offset, 2), 2);
    return value;
}

// The native preset writer copies three socket words at +6. Accept only
// ordinary removable jewel IDs (0x2EC0BC), never a change to a locked slot.
static inline __attribute__((always_inline))
bool SameSocketsOrRemovable(const Byte* a, const Byte* b) {
    #pragma GCC unroll 3
    for (unsigned i = 6; i < 12; i += 2) {
        const unsigned x = Half(a, i);
        const unsigned y = Half(b, i);
        if (x != y && (x >= 0x122 || y >= 0x122)) return false;
    }
    return true;
}

// Callers supply a bound item and the checked kind. Match the fixed fields
// once, even when native pigment or decoration words have changed.
// Confirmation still requires exact 28-byte equality.
static inline __attribute__((always_inline))
bool MatchesItem(const Item& item, Byte* record, unsigned sex, unsigned kind) {
    const auto* saved = item.original;
    if (Half(saved, 0) != Half(record, 0)) return false;
    const unsigned id = Half(record, 2), previous = Half(saved, 2);
    if (kind >= 1 && kind <= 5) {
        if (!id) return SameRecord(item, record);
        if (id != previous && Counterpart(Column(kind), previous, sex) != id) return false;
        // Native armor dye writes +4/+5 and changes only the high byte at +0x13.
        const unsigned mode = record[19];
        if (mode != saved[19] && mode && mode != 0x20 && mode != 0x40 && mode != 0x80)
            return false;
    } else {
        if (kind < 7 || kind > 20) return SameRecord(item, record);
        if (id != previous || Half(saved, 4) != Half(record, 4) || saved[19] != record[19]) return false;
    }
    if (saved[18] != record[18] || !SameSocketsOrRemovable(saved, record)) return false;
    #pragma GCC unroll 8
    for (unsigned i = 12; i < 28; i += 2) {
        if (i != 18 && Half(saved, i) != Half(record, i)) return false;
    }
    return true;
}

unsigned Lookup(const Profile& p, unsigned slot, Byte* record, unsigned sex) {
    if (slot >= maxItems || sex > 1) return 0;
    const auto& item = p.data.items[slot];
    if (!item.donor || !MatchesItem(item, record, sex, record[0])) return 0;
    const unsigned part = Column(record[0]);
    if (part == weaponPart) return WeaponModel(record[0], item.donor) ? item.donor : 0;
    return CanWear(part, item.donor, sex) ? item.donor : Counterpart(part, item.donor, sex);
}

// Shared only by the six rows of one synchronous details draw. Neither a
// pointer nor a positive answer survives the draw or replaces a slot check.
struct DetailsPass {
    Byte* character;
    const Profile* profile;
    unsigned limit;
    bool sameHunter;
};

// A live preview is intentionally different from the saved choice. Confirmed
// bindings must still describe the same box record after a sort or upgrade.
template<bool knownArmor = false>
static inline __attribute__((always_inline))
bool CheckActive(const Appearance& binding, DetailsPass* pass, unsigned checkedSex = 0) {
    auto* character = binding.base.character;
    if (pass && character && pass->character != character) {
        if (character != *reinterpret_cast<Byte**>(characterOwner)) return false;
        *pass = {character, nullptr, Capacity(character), false};
    }
    auto* original = pass ? CheckBase(binding.base, true, &pass->limit) : ValidateBase(binding.base);
    if (!original) return false;
    if (&binding == &preview) return true;
    const unsigned slot = At<Word>(character, 0x50);
    if (slot >= slots || binding.base.slot >= maxItems) return false;
    const auto& p = profiles[slot];
    if (!p.loaded) return true;
    if (pass) {
        if (pass->profile != &p) {
            pass->profile = &p;
            pass->sameHunter = SameHunter(p.data, character + 0x58);
        }
        if (!pass->sameHunter) return false;
    } else if (!SameHunter(p.data, character + 0x58)) return false;
    const unsigned sex = character[0x70] & 1;
    if (knownArmor && sex == checkedSex) {
        // The pigment path already validated this definition for this sex.
        // Keep the complete item check. A different stored ID may be the
        // opposite-sex equivalent, which still needs normal resolution.
        const auto& item = p.data.items[binding.base.slot];
        if (item.donor == binding.donor)
            return MatchesItem(item, original, sex, original[0]);
    }
    return Lookup(p, binding.base.slot, original, sex) == binding.donor;
}

bool Active(const Appearance& binding) {
    return CheckActive(binding, nullptr);
}

// Commit the alternate bank on confirmation or clear, then read it back.
// A failed transfer leaves the previous confirmed appearance in memory.
bool PublishBank(Profile* p) {
    p->verified = false;
    if (++scratch.revision == 0) ++scratch.revision;
    scratch.checksum = Checksum(scratch);
    const auto checksum = scratch.checksum;
    const unsigned target = p->newest ^ 1;
    const auto slot = p->data.slot;
    if (TransmogFile(slot, target, &scratch, sizeof(Bank), true) != 1) return false;
    scratch.checksum = 0;
    if (TransmogFile(slot, target, &scratch, sizeof(Bank), false) != 1 ||
        scratch.checksum != checksum || !Valid(scratch, slot)) return false;
    p->data = scratch;
    p->newest = target;
    p->verified = true;
    return true;
}

bool Commit(const Base& base, unsigned donor) {
    auto* record = ValidateBase(base);
    if (!record || base.slot >= maxItems) return false;
    auto* p = Current(base.character);
    const unsigned sex = base.character[0x70] & 1;
    if (!p || (donor && !Allowed(base.kind, donor, sex))) return false;
    const auto& saved = p->data.items[base.slot];
    if (donor && p->verified && p->data.sex == sex && saved.donor == donor &&
        SameRecord(saved, record)) return true;
    scratch = p->data;
    scratch.sex = sex;
    auto& item = scratch.items[base.slot];
    for (unsigned i = 0; i < 28; ++i) item.original[i] = donor ? record[i] : 0;
    item.donor = donor;
    return PublishBank(p);
}

void Restore(Byte* avatar) {
    if (!avatar || !Enabled()) return;
    auto* params = At<Byte*>(avatar, avatarParameters);
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!params || !character) return;
    auto* profile = Current(character);
    const unsigned limit = profile ? Capacity(character) : 0;
    for (unsigned part = 0; part <= weaponPart; ++part) {
        applied[part] = {};
        const auto slot = EquippedSlot(character, part);
        if (slot >= limit || slot >= maxItems) continue;
        auto* record = character + 0x1796 + slot * 28;
        const unsigned kind = record[0];
        if (part == weaponPart ? kind < 7 || kind > 20 : kind != partTypes[part]) continue;
        const auto donor = Lookup(*profile, slot, record, character[0x70] & 1);
        if (!donor) continue;
        const Base base{character, slot, At<std::uint16_t>(record, 2), record[0], part};
        applied[part] = {base, avatar, static_cast<std::uint16_t>(donor), params};
    }
}

Byte* LocalSnapshot() {
    auto* game = *reinterpret_cast<Byte**>(0x00f976b8u);
    return game ? game + 0xa8 : nullptr;
}

// The arena scratch record and remote roster are deliberately excluded.
// The native snapshot and equipped-slot array both use kind order with
// the weapon at index zero. Return the value required by the caller.
template<bool weapon>
static inline __attribute__((always_inline))
unsigned FieldAppearance(Byte* record, unsigned kind, unsigned part) {
    auto* local = LocalSnapshot();
    const unsigned index = weapon ? 0 : kind;
    if (!local || record != local + 0x32 + 28 * index) return 0;
    if (weapon && (kind < 7 || kind > 20)) return 0;
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    if (!character || (character[0x70] & 1) != (local[0] & 1)) return 0;
    const auto slot = At<std::uint16_t>(character, 0x15c + 2 * index);
    if (slot >= maxItems) return 0;
    auto* profile = Get(At<Word>(character, 0x50), character + 0x58);
    if (!profile) return 0;
    const auto& item = profile->data.items[slot];
    const unsigned donor = item.donor;
    if (!donor || slot >= Capacity(character)) return 0;
    auto* original = character + 0x1796 + slot * 28;
    if (kind != record[0] || kind != original[0] || Half(record, 2) != Half(original, 2))
        return 0;
    const unsigned sex = local[0] & 1;
    if (!MatchesItem(item, original, sex, kind)) return 0;
    if (weapon) return WeaponModel(kind, donor);
    if (FitsArmor(part, donor, sex)) return donor;
    return Counterpart(part, donor, sex);
}

static inline __attribute__((always_inline))
void VisualRecord(Byte* dst, const Byte* base, unsigned donor, bool armor) {
    // The title copy is halfword-aligned. The local and field scratch records
    // are word-aligned. Keep the record completely initialized in both cases.
    At<std::uint16_t>(dst, 0) = base[0];
    At<std::uint16_t>(dst, 2) = donor;
    At<std::uint16_t>(dst, 4) = armor ? Half(base, 4) : 0;
    #pragma GCC unroll 11
    for (unsigned i = 6; i < 28; i += 2)
        At<std::uint16_t>(dst, i) = i == 18 && armor ? base[19] << 8 : 0;
}
}  // namespace Wardrobe
