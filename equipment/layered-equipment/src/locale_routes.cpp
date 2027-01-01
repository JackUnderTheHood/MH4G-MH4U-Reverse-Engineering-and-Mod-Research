#include "shared_adapter.hpp"

namespace CTRPluginFramework {
namespace {
using Word = uint32_t;
using Byte = unsigned char;

// Only the resource scheduler calls the file reader. The plugin menu thread
// installs the three selectors as one group and never opens a game file.
extern "C" void LocaleQuestPath();
extern "C" void LocaleLobbyPath();
extern "C" void LocaleLobbyReturnPath();
struct Route {
    Word site, instruction, next;
    void (*entry)();
};
constexpr Route routes[] = {
    {0x00ba9eb4, 0xe7912100, 0xe5950000, LocaleQuestPath},
    {0x00bad1a4, 0xe5912008, 0xe59f124c, LocaleLobbyPath},
    {0x00bada30, 0xe5912008, 0xe5901000, LocaleLobbyReturnPath},
};
constexpr Word factory = 0x00cdf3b4, openFile = 0x00635d34, fileSize = 0x00635eb0;
constexpr Word readFile = 0x00635d98, destroy = 0x00637c78;
constexpr Word stockQuest = 0x00e962cc, stockLobby = 0x00e96320;
constexpr Word guard[][2] = {
    {factory, 0xe92d4070}, {openFile, 0xe92d41f0}, {fileSize, 0xe5d01008},
    {readFile, 0xe92d4010}, {destroy, 0xe92d4010},
    {0x00f97dcc, 0x00e9622c}, {0x00f97dd0, stockQuest}, {0x00f97dd4, stockLobby},
    {0x00baa3ac, 0x00f97dcc}, {0x00bad3f8, 0x00f97dcc}, {0x00badac4, 0x00f97dcc},
};
Hook resourceHooks[sizeof(routes) / sizeof(routes[0])];
enum Locale : Word { Inactive, Pending, Checking, Stock, Japanese, Chinese };
Word selection = Inactive;

struct Resource {
    const char* path;
    const char* relativeFile;
    Word bytes;
    Word prefixHash;
};
struct Kit { Resource lobby, quest; };
constexpr Kit kits[] = {
    {{"data\\tm5_lob_ja", "data/tm5_lob_ja.arc", 3006370, 0xec77b218},
     {"data\\tm5_qst_ja", "data/tm5_qst_ja.arc", 769950, 0x69e492ed}},
    {{"data\\tm5_lob_zh", "data/tm5_lob_zh.arc", 2996713, 0xec77b218},
     {"data\\tm5_qst_zh", "data/tm5_qst_zh.arc", 768438, 0x69e492ed}},
};

// One ARC v19 header and the first seven directory entries. The known font
// has two Japanese or six Chinese sheets followed by the font descriptor.
struct Member {
    char name[64];
    Word type, packed, length, offset;
};
struct Prefix {
    Word magic;
    uint16_t version, count;
    Word reserved;
    Member members[7];
};
static_assert(sizeof(Prefix) == 572, "ARC directory prefix");

bool ReadPrefix(const char* path, Prefix& prefix, Word expectedBytes = 0) {
    auto* file = reinterpret_cast<void* (*)()>(factory)();
    if (!file) return false;
    bool ok = false;
    if (reinterpret_cast<int (*)(void*, const char*, Word)>(openFile)(file, path, 0x11) == 1) {
        const Word size = reinterpret_cast<Word (*)(void*)>(fileSize)(file);
        if (size >= sizeof(prefix) && (!expectedBytes || expectedBytes == size) &&
            reinterpret_cast<Word (*)(void*, void*, Word)>(readFile)(file, &prefix, sizeof(prefix)) == sizeof(prefix)) {
            ok = prefix.magic == 0x00435241 && prefix.version == 19 && prefix.count >= 7;
            Word end = 12u + 80u * prefix.count;
            for (const auto& entry : prefix.members) {
                if (entry.offset < end || entry.offset > size || !entry.packed || entry.packed > size - entry.offset)
                    ok = false;
                end = entry.offset + entry.packed;
            }
        }
    }
    reinterpret_cast<void (*)(void*)>(destroy)(file);
    return ok;
}

bool Matches(const Resource& resource, Prefix& prefix) {
    if (!ReadPrefix(resource.relativeFile, prefix, resource.bytes)) return false;
    Word hash = 2166136261u;
    const auto* bytes = reinterpret_cast<const Byte*>(&prefix);
    for (unsigned i = 0; i < sizeof(prefix); ++i)
        hash = (hash ^ bytes[i]) * 16777619u;
    return hash == resource.prefixHash;
}

Locale Detect() {
    Prefix prefix;
    if (!ReadPrefix("data/core_common.arc", prefix)) return Stock;
    char sheet[] = "lyt\\font\\font_jpn_00_AM_NOMIP";
    const char font[] = "lyt\\font\\font_jpn";
    for (unsigned i = 0; i < 7; ++i) {
        const auto& entry = prefix.members[i];
        if (entry.type == 0x3516c3d2 && !__builtin_memcmp(entry.name, font, sizeof(font))) {
            const auto raw = entry.length & 0xffffff;
            const Locale language = (i == 2 && raw == 149860) ? Japanese :
                                    (i == 6 && raw == 434572) ? Chinese : Stock;
            if (language == Stock) return Stock;
            const auto& kit = kits[language - Japanese];
            return Matches(kit.lobby, prefix) && Matches(kit.quest, prefix) ? language : Stock;
        }
        sheet[sizeof(font) + 1] = static_cast<char>('0' + i);
        if (entry.type != 0x241f5deb || (entry.length & 0xffffff) != 524308 ||
            __builtin_memcmp(entry.name, sheet, sizeof(sheet))) return Stock;
    }
    return Stock;
}
}  // namespace

extern "C" const char* SelectLocaleResource(const char* original) {
    const Word address = reinterpret_cast<Word>(original);
    if (address != stockQuest && address != stockLobby) return original;
    Word state = __atomic_load_n(&selection, __ATOMIC_ACQUIRE);
    if (state == Pending && __atomic_compare_exchange_n(&selection, &state, Checking, false,
                                                        __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
        state = Detect();
        Word checking = Checking;
        if (!__atomic_compare_exchange_n(&selection, &checking, state, false,
                                          __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) state = checking;
    }
    if (state == Checking) {
        // A nested request must never see half of a language pair.
        if (__atomic_compare_exchange_n(&selection, &state, Stock, false,
                                        __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return original;
    }
    if (state != Japanese && state != Chinese) return original;
    const auto& kit = kits[state - Japanese];
    return address == stockQuest ? kit.quest.path : kit.lobby.path;
}

extern "C" unsigned StartMenuLocale() {
    const Word state = __atomic_load_n(&selection, __ATOMIC_ACQUIRE);
    return state == Japanese ? 1 : state == Chinese ? 2 : 0;
}

extern "C" bool InstallLocaleRoutes() {
    if (Process::GetTitleID() != 0x000400000011D700ULL) return false;
    for (const auto& check : guard)
        if (!SharedAdapter::NativeWord(check[0], check[1])) return false;
    for (const auto& route : routes)
        if (!SharedAdapter::NativeWord(route.site, route.instruction) ||
            !SharedAdapter::NativeWord(route.site + 4, route.next)) return false;
    unsigned i = 0;
    for (const auto& route : routes)
        if (!SharedAdapter::AttachReplay(resourceHooks[i++], route.site, route.instruction,
                                          reinterpret_cast<Word>(route.entry))) return false;
    __atomic_store_n(&selection, Pending, __ATOMIC_RELEASE);
    return true;
}
}  // namespace CTRPluginFramework
