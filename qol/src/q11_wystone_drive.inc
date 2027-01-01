namespace QoL {
using namespace CTRPluginFramework;
namespace {
constexpr u32 stockDuration = 0x4573c000;  // 3900 game units
constexpr u32 longDuration = 0x468ca000;   // 300 seconds at 60 game units/s
constexpr u32 localPlayerPointer = 0x01062ed4;
constexpr u32 playerWorkOffset = 0xa29c;
constexpr u32 activationSite = 0x00b259a0;
constexpr u32 hudSite = 0x00b2dd3c;
constexpr u32 expirySite = 0x00b012a8;

Hook driveActivationHook, driveHudHook, driveExpiryHook;
std::atomic<bool> driveEnabled{false};
std::atomic<u32> extendedWork[2]{};

u32 LocalPlayerWork(u32 player) {
    if (!player || player != *reinterpret_cast<volatile const u32*>(localPlayerPointer))
        return 0;
    return *reinterpret_cast<volatile const u32*>(player + playerWorkOffset);
}
}

extern "C" __attribute__((used, noinline))
u32 Q11DriveActivationPolicy(u32 player, u32 slot, u32 work) {
    if (slot > 1 || !work || work != LocalPlayerWork(player))
        return stockDuration;

    const u16 level = *reinterpret_cast<volatile const u16*>(work + 0x2c4 + slot * 2);
    const bool extend = (level == 1 || level == 2) && driveEnabled.load(std::memory_order_acquire);
    extendedWork[slot].store(extend ? work : 0, std::memory_order_release);
    return extend ? longDuration : stockDuration;
}

extern "C" __attribute__((used, noinline))
u32 Q11DriveHudPolicy(u32 player, u32 typeOffset) {
    if (typeOffset != 0x2c0 && typeOffset != 0x2c2)
        return stockDuration;
    const u32 work = LocalPlayerWork(player);
    const unsigned slot = (typeOffset - 0x2c0) / 2;
    return work && extendedWork[slot].load(std::memory_order_acquire) == work
        ? longDuration : stockDuration;
}

extern "C" __attribute__((used, noinline))
u32 Q11DriveExpiryPolicy(u32 player, u32 slot, u32 work, u32 stockCooldown) {
    if (slot > 1 || !work || work != LocalPlayerWork(player))
        return stockCooldown;
    return extendedWork[slot].compare_exchange_strong(work, 0, std::memory_order_acq_rel)
        ? 0 : stockCooldown;
}

// Each displaced instruction writes only s0. Replay it in the saved VFP frame.
#define Q11_REPLAY_TIMER(name, context, policy, continuation) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile("push {r0-r4, r12, lr}\n" \
                     "mrs r3, cpsr\n" \
                     "vmrs r12, fpscr\n" \
                     "push {r3, r12}\n" \
                     "vpush {d0-d7}\n" \
                     context \
                     "mov r4, sp\n" \
                     "bic sp, sp, #7\n" \
                     "bl " #policy "\n" \
                     "mov sp, r4\n" \
                     "str r0, [sp]\n" \
                     "vpop {d0-d7}\n" \
                     "pop {r3, r12}\n" \
                     "vmsr fpscr, r12\n" \
                     "msr cpsr_fs, r3\n" \
                     "pop {r0-r4, r12, lr}\n" \
                     "ldr pc, =" #continuation "\n"); \
    }

Q11_REPLAY_TIMER(Q11DriveActivation, "", Q11DriveActivationPolicy, 0x00b259a4)

// The leaf getter overwrote r0. Its HUD caller saved the player at original SP+0x8c.
Q11_REPLAY_TIMER(Q11DriveHud,
                 "ldr r3, =0x00b88e94\n"
                 "cmp lr, r3\n"
                 "ldreq r0, [sp, #240]\n"  // 100-byte replay frame plus 0x8c
                 "movne r0, #0\n",
                 Q11DriveHudPolicy, 0x00b2dd40)

Q11_REPLAY_TIMER(Q11DriveExpiry,
                 "mov r2, r1\n"
                 "mov r1, r5\n"
                 "mov r0, r6\n"
                 "vmov r3, s19\n",
                 Q11DriveExpiryPolicy, 0x00b012ac)

#undef Q11_REPLAY_TIMER

namespace {
bool AttachDriveHooks() {
    const u32 nativeWords[][2] = {
        {0x00b25850, 0xe59f1170}, {0x00b25858, 0xe7912000}, {0x00b25970, 0x379ff103},
        {0x00b25988, 0x00b259a0}, {0x00b259a4, 0xea000000}, {0x00b259ac, 0xe3a03fb2},
        {0x00b259b8, 0xed810a00}, {0x00b259c8, playerWorkOffset}, {0x00b259e4, stockDuration},
        {0x00b2dce4, 0xe2800a0a}, {0x00b2dcf0, 0xe0821081}, {0x00b2dd04, 0x379ff100},
        {0x00b2dd1c, 0x00b2dd3c}, {0x00b2dd40, 0xe12fff1e}, {0x00b2dd54, stockDuration},
        {0x00b88e8c, 0xe59d008c}, {0x00b88e90, 0xebfe9393}, {0x00b88e98, 0xee891a00},
        {0x00b796a0, localPlayerPointer}, {0x00b79394, 0xe596b000},
        {0x00b0121c, 0xeddf9a50}, {0x00b01254, 0xebffbb03}, {0x00b01260, 0x0a000016},
        {0x00b01270, 0xe19100b0}, {0x00b01278, 0x379ff100}, {0x00b01290, 0x00b012a8},
        {0x00b012ac, 0xea000000}, {0x00b012bc, 0xed800a00}, {0x00b01364, 0x45f3c000},
    };
    for (const auto& word : nativeWords)
        if (!SharedAdapter::NativeWord(word[0], word[1]))
            return false;

    return SharedAdapter::AttachReplay(driveHudHook, hudSite, 0xed9f0a04,
                                       reinterpret_cast<u32>(&Q11DriveHud))
        && SharedAdapter::AttachReplay(driveExpiryHook, expirySite, 0xeeb00a69,
                                       reinterpret_cast<u32>(&Q11DriveExpiry))
        && SharedAdapter::AttachReplay(driveActivationHook, activationSite, 0xed9f0a0f,
                                       reinterpret_cast<u32>(&Q11DriveActivation));
}

void ToggleDriveDuration(MenuEntry* entry) {
    const bool enable = !driveEnabled.load(std::memory_order_acquire);
    if (enable && !AttachDriveHooks()) {
        entry->Name() = "Wystone: Drive 5 min [refused]";
        return;
    }
    driveEnabled.store(enable, std::memory_order_release);
    entry->Name() = enable ? "Wystone: Drive 5 min [ON]" : "Wystone: Drive 5 min [OFF]";
    FeatureSettings::Changed(entry, enable);
}
}

void AppendDriveDuration(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry("Wystone: Drive 5 min [OFF]", nullptr, ToggleDriveDuration,
        "The next Wystone: Drive Lv1 or Lv2 use lasts 5 minutes and is ready again when it expires.");
    FeatureSettings::Track(FeatureSettings::Id::Drive, entry, nativePreimages);
    menu.Append(entry);
}
}
