#include "feature_settings.hpp"
#include "map_info.hpp"
#include "shared_adapter.hpp"
#include <atomic>

namespace QoL {
using namespace CTRPluginFramework;

namespace {
constexpr unsigned selectors[] = {0xd9, 0xbd, 0xbf};
constexpr u32 playerRoot = 0x0106c3f4;
static std::atomic<unsigned> enabled{0};
static Hook hooks[5];

constexpr u32 Override(u32 native, u32 selector, unsigned family, unsigned mask,
                       bool currentPlayer) {
    return native == 0 && family < 3 && selector == selectors[family]
        && (mask & (1u << family)) && currentPlayer ? 1u : native;
}
static_assert(Override(0, 0xd9, 0, 1, true) == 1, "map");
static_assert(Override(0, 0xbd, 1, 2, true) == 1, "tracking");
static_assert(Override(0, 0xbf, 2, 4, true) == 1, "capture");
static_assert(Override(0, 0xbf, 2, 2, true) == 0, "independent toggles");
static_assert(Override(0, 0xbf, 0, 1, true) == 0, "selector mismatch");
static_assert(Override(0, 0xbf, 2, 4, false) == 0, "local player only");
static_assert(Override(4, 0xbd, 1, 2, true) == 4, "native non-boolean unchanged");
}

extern "C" __attribute__((used, noinline))
u32 MapPolicy(u32 native, u32 player, u32 selector, unsigned family) {
    const unsigned mask = enabled.load(std::memory_order_acquire);
    if (native != 0 || family >= 3 || !(mask & (1u << family)))
        return native;
    // Both map calls get their actor from the first word of this HUD.
    // Do not consult the gameplay mirror or the CTRPF range cache during load.
    if (family == 0)
        return Override(native, selector, family, mask,
                        player && *reinterpret_cast<volatile const u32*>(0x01062ed4u) == player);
    u32 root = 0;
    return Override(native, selector, family, mask,
                    player != 0 && Process::Read32(playerRoot, root) && root == player);
}

// Replay the original BL, then change only r0 before the exact continuation.
#define MAP_REPLAY(name, family, continuation)                              \
    extern "C" __attribute__((naked, used)) void name() {                     \
        asm volatile(                                                       \
            "push {r0, r1}\n"                                               \
            "ldr ip, =0x00ce782c\n"                                         \
            "blx ip\n"                                                      \
            "push {r1-r4, ip, lr}\n"                                        \
            "mrs r4, cpsr\n"                                                \
            "ldr r1, [sp, #24]\n"                                           \
            "ldr r2, [sp, #28]\n"                                           \
            "mov r3, #" #family "\n"                                       \
            "vpush {d0-d7}\n"                                               \
            "bl MapPolicy\n"                                                \
            "vpop {d0-d7}\n"                                                \
            "msr cpsr_f, r4\n"                                              \
            "pop {r1-r4, ip, lr}\n"                                         \
            "add sp, sp, #8\n"                                              \
            "ldr lr, =" #continuation "\n"                                  \
            "bx lr\n");                                                     \
    }
MAP_REPLAY(MapDrawReplay, 0, 0x00b70778)
MAP_REPLAY(MapUvReplay, 0, 0x00b8d370)
MAP_REPLAY(MapTrackingReplay, 1, 0x00b802c0)
MAP_REPLAY(MapCaptureReplay, 2, 0x00b851a4)
#undef MAP_REPLAY

extern "C" __attribute__((used, noinline))
u32 MapBoundKey(u32 cache, u32 table) {
    const auto* slots = reinterpret_cast<volatile const u32*>(cache);
    const u32 key = slots[0x1a0 / 4];
    if (cache != 0x10655ccu || key != table || !(enabled.load(std::memory_order_acquire) & 1u))
        return key;
    const u32 layout = slots[0];
    if (!layout) return key;  // The game retries its layout lookup before this test.
    // Native tables pair the partial and full background before the actor icons.
    // Missing pairs and pairs retained from a replaced layout need a native retry.
    if (slots[0x60 / 4] != layout || !slots[0x64 / 4] ||
        slots[0x68 / 4] != layout || !slots[0x6c / 4])
        return 0;
    return key;
}

// Replay CMP r6,#0 and the conditional key load. Leave CMPNE, BEQ, lookups,
// stores, draw order and all rendering in the original resolver.
extern "C" __attribute__((naked, used)) void MapCacheReplay() {
    asm volatile(
        "cmp r6, #0\n"
        "beq 1f\n"
        "push {r1-r4, ip, lr}\n"
        "vpush {d0-d7}\n"
        "mov r0, r5\n"
        "mov r1, r6\n"
        "bl MapBoundKey\n"
        "vpop {d0-d7}\n"
        "pop {r1-r4, ip, lr}\n"
        "cmp r6, #0\n"
        "1: ldr pc, =0x58f6e4\n");
}



namespace {
struct Site {
    u32 address, native;
    void (*callback)();
};
const Site sites[] = {
    {0x00b70774, 0xeb05dc2c, MapDrawReplay},
    {0x00b8d36c, 0xeb05692e, MapUvReplay},
    {0x00b802bc, 0xeb059d5a, MapTrackingReplay},
    {0x00b851a0, 0xeb0589a1, MapCaptureReplay},
};
struct Feature {
    const char *name;
    FeatureSettings::Id id;
    unsigned bits, first, count;
};
const Feature features[] = {
    {"Map without the map item", FeatureSettings::Id::Map, 1u, 0, 2},
    {"Psychic + Capture Guru", FeatureSettings::Id::TrackingAndCapture, (1u << 1) | (1u << 2), 2, 2},
};

void Toggle(MenuEntry* entry) {
    const auto& feature = *static_cast<const Feature*>(entry->GetArg());
    const unsigned bits = feature.bits;
    const unsigned previous = enabled.load(std::memory_order_relaxed);
    const bool turnOn = !(previous & bits);
    if (turnOn) {
        bool ready = SharedAdapter::NativeWord(0x00ce782c, 0xe1a00000);
        for (unsigned i = feature.first; ready && i < feature.first + feature.count; ++i) {
            const auto& site = sites[i];
            ready = SharedAdapter::AttachReplay(hooks[i], site.address, site.native,
                                                reinterpret_cast<u32>(site.callback));
        }
        if (!ready) {
            entry->Name() = std::string(feature.name) + ": hook refused";
            return;
        }
    }
    // Keep the existing map, tracking and other features independent of a
    // preimage refusal at the optional cache repair site.
    if (turnOn && bits == 1u && !hooks[4].IsEnabled() &&
        SharedAdapter::NativeWord(0x58f6e0, 0x159501a0) &&
        SharedAdapter::NativeWord(0x58f6e4, 0x11500006) &&
        SharedAdapter::NativeWord(0x58f6e8, 0x0a00002a))
        SharedAdapter::AttachReplay(hooks[4], 0x58f6dc, 0xe3560000,
                                    reinterpret_cast<u32>(&MapCacheReplay));
    enabled.store(previous ^ bits, std::memory_order_release);
    entry->Name() = std::string(feature.name) + (turnOn ? " [ON]" : " [OFF]");
    FeatureSettings::Changed(entry, turnOn);
}
}

void AppendMapEntries(MenuFolder& menu, bool nativePreimages) {
    for (const auto& feature : features) {
        if (nativePreimages) {
            auto* entry = new MenuEntry(std::string(feature.name) + " [OFF]", nullptr, Toggle);
            entry->SetArg(const_cast<Feature*>(&feature));
            FeatureSettings::Track(feature.id, entry, true);
            menu.Append(entry);
        } else {
            auto* entry = new MenuEntry(feature.name, "Unsupported base code.");
            entry->CanBeSelected(false);
            menu.Append(entry);
        }
    }
}
}  // namespace QoL
