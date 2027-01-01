#pragma once

// The title scene owns the native editor, model and message resources. An
// item-box request survives a return to title in this process only. Never
// write the save's "needs conversion" bit or its cached summary byte.
namespace HunterEdit {
constexpr unsigned saveSize = 0x15204;
constexpr unsigned selectedSlot = 0x931b8;
constexpr unsigned firstSummaryFlag = 0x931d0;
constexpr unsigned box = 0x173e;
constexpr unsigned firstIndex = 0x104;
constexpr unsigned nameSize = 24;
enum class Phase : Byte { Idle, Pending, Editing };
struct Request {
    Phase phase;
    Byte slot;
    Byte sex;
    Byte name[nameSize];
    Byte* holder;
    Byte* editor;
};
Request request{};

bool MatchesHunter(Byte* block, unsigned slot) {
    return block && slot < 3 && slot == request.slot && request.sex == block[0x18] &&
           Wardrobe::Equal(block, request.name, nameSize);
}

bool Pending(Byte* character) {
    return request.phase == Phase::Pending && character &&
           MatchesHunter(character + 0x58, At<Word>(character, 0x50));
}

Byte* Item(Byte* block, unsigned index) {
    return block + box + 28 * index;
}

// An equipped piece must still be wearable in the opposite sex. Keep
// unpaired pieces in storage, including their decorations, without selling.
enum class Status { Ready, Cancelled, Blocked, Invalid };

Status CheckEquipment(Byte* block) {
    const unsigned sex = block[0x18];
    if (sex > 1) return Status::Invalid;
    for (unsigned kind = 1; kind <= 5; ++kind) {
        const auto slot = At<std::uint16_t>(block, firstIndex + 2 * kind);
        if (slot == 0xffff) continue;
        if (slot >= Wardrobe::maxItems) return Status::Invalid;
        auto* original = Item(block, slot);
        auto* active = block + 0x40 + 28 * kind;
        if (!original[0] && !active[0]) continue;
        const unsigned part = Column(kind);
        const auto id = At<std::uint16_t>(original, 2);
        if (original[0] != kind || active[0] != kind || !id || id >= armorCounts[part] ||
            At<std::uint16_t>(active, 2) != id) return Status::Invalid;
        if (!CanWear(part, id, sex ^ 1) && !Wardrobe::Counterpart(part, id, sex ^ 1))
            return Status::Blocked;
    }
    return Status::Ready;
}

Status Toggle(Byte* character) {
    if (!character || request.phase == Phase::Editing) return Status::Invalid;
    if (Pending(character)) {
        request = {};
        return Status::Cancelled;
    }
    auto* block = character + 0x58;
    const auto slot = At<Word>(character, 0x50);
    if (slot >= 3 || !At<std::uint16_t>(block, 0) || block[0x18] > 1 ||
        (block[0xcaf3] & 0x80)) return Status::Invalid;
    const auto status = CheckEquipment(block);
    if (status != Status::Ready) return status;
    request = {};
    request.slot = slot;
    request.sex = block[0x18];
    for (unsigned i = 0; i < nameSize; ++i) request.name[i] = block[i];
    request.phase = Phase::Pending;
    return Status::Ready;
}

void OnTitle() {
    // Rebuilding the slot list after backing out ends a prior session.
    if (request.phase == Phase::Editing || !Wardrobe::Enabled()) request = {};
}

void Convert(Byte* record, unsigned sex) {
    const auto part = Column(record[0]);
    if (part >= 5) return;
    auto& id = At<std::uint16_t>(record, 2);
    if (!id || id >= armorCounts[part] || CanWear(part, id, sex)) return;
    if (auto other = Wardrobe::Counterpart(part, id, sex)) id = other;
}

void Project(Byte* block, Byte* params) {
    // Same hunter fields as the native stores at 0xB6279C..0xB62888.
    constexpr Byte fields[] = {0x34, 0x38, 0x37, 0x35, 0x36, 0x39, 0x3a};
    constexpr Byte colors[] = {0x48, 0x3c, 0x40, 0x44};
    for (unsigned i = 0; i < 7; ++i) block[0x18 + i] = params[fields[i]];
    for (unsigned i = 0; i < 4; ++i)
        for (unsigned j = 0; j < 3; ++j)
            block[0x1f + i * 3 + j] = params[colors[i] + j];
}

void UpdateCard(Byte* card, Byte* block) {
    // Keep the existing pose, counters, text and card-specific equipment.
    // The card's stored loadout can differ from today's equipped items.
    constexpr Byte fields[] = {0x18, 0x19, 0x1c, 0x1d, 0x1e, 0x1b, 0x1a};
    constexpr Byte colors[] = {0x25, 0x22, 0x1f, 0x28};
    for (unsigned i = 0; i < 7; ++i) card[0x132 + i] = block[fields[i]];
    for (unsigned i = 0; i < 4; ++i) {
        auto* rgb = block + colors[i];
        At<std::uint16_t>(card, 0x13c + 2 * i) =
            ((rgb[0] >> 3) << 11) | ((rgb[1] >> 2) << 5) | (rgb[2] >> 3);
    }
    if (block[0x18] != request.sex)
        for (unsigned i = 1; i <= 5; ++i) Convert(card + 0x30 + 28 * i, block[0x18]);
}
} // namespace HunterEdit

// R7 is the title save holder. Keep genuine MH4 transfers on the original
// path, even when a request exists. Never put a fake flag in the holder.
extern "C" Word HunterEditSelect(Byte* holder, unsigned slot, Word nativeFlag) {
    using namespace HunterEdit;
    if (request.phase == Phase::Idle) return nativeFlag;
    if (request.phase == Phase::Editing || !Wardrobe::Enabled() || nativeFlag) {
        request = {};
        return nativeFlag;
    }
    if (!holder || slot >= 3 || slot != request.slot) return nativeFlag;
    auto* block = holder + 0x30 + slot * saveSize;
    if (At<Word>(holder, selectedSlot) != slot || !MatchesHunter(block, slot) ||
        (block[0xcaf3] & 0x80) || CheckEquipment(block) != Status::Ready) {
        request = {};
        return nativeFlag;
    }
    request.holder = holder;
    request.phase = Phase::Editing;
    return 1;
}

// The transfer editor tests a temporary copy for forced sales. A request
// uses neither sales nor inventory compaction. Suppress its sale warning.
extern "C" bool HunterEditPreview(Byte* editor, Word caller) {
    using namespace HunterEdit;
    if (request.phase != Phase::Editing || caller != 0x00b64f34 || !editor) return false;
    request.editor = editor;
    editor[0xae5] = 0;
    return true;
}

// Only the native confirmation path after 0x5C658C may commit. Once the
// redirect has run, a disabled switch or failed check must never fall through
// to the transfer finalizer (which can sell items and reset play time).
extern "C" bool HunterEditFinish(Byte* editor, Byte* holder, Word caller) {
    using namespace HunterEdit;
    if (request.phase != Phase::Editing || caller != 0x00b6093c) return false;
    request.phase = Phase::Idle;
    if (!Wardrobe::Enabled() || !holder || holder != request.holder ||
        !editor || editor != request.editor || editor[0x9b] != request.slot ||
        At<Word>(holder, selectedSlot) != request.slot ||
        holder[firstSummaryFlag + 24 * request.slot] != 0) return true;
    auto* character = *reinterpret_cast<Byte**>(characterOwner);
    auto* avatars = *reinterpret_cast<Byte**>(0x0107d51cu);
    auto* avatar = avatars ? At<Byte*>(avatars, 0xc) : nullptr;
    auto* params = avatar ? At<Byte*>(avatar, avatarParameters) : nullptr;
    if (!character || !params || params[0x34] > 1 ||
        At<Word>(character, 0x50) != request.slot) return true;
    auto* block = character + 0x58;
    if (!MatchesHunter(block, request.slot) || (block[0xcaf3] & 0x80) ||
        CheckEquipment(block) != Status::Ready) return true;
    const unsigned sex = params[0x34];
    Project(block, params);
    if (sex != request.sex) {
        for (unsigned i = 0; i < Wardrobe::maxItems; ++i) Convert(Item(block, i), sex);
        for (unsigned kind = 1; kind <= 5; ++kind) Convert(block + 0x40 + 28 * kind, sex);
    }
    UpdateCard(character + 0x85a5c + request.slot * 0x1200, block);
    return true;
}
