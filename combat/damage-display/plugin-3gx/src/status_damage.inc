// MH4G JPN v1.2. Damage Display observes poison and Blast separately from weapon contacts.
extern "C" {
alignas(4) uint32_t shared_poison_pending = 0;
}

namespace {
constexpr uint32_t PoisonSite = 0x0090a224;
constexpr uint32_t PoisonDeathSite = 0x0090a3b0;
constexpr uint32_t PoisonContinueSite = 0x0090a3c4;
constexpr uint32_t BlastSite = 0x00901180;
constexpr uint32_t PoisonCommit[] = {
    0xeb006bbf, 0xe59a0000, 0xe59011b4, 0xe3110001, 0x0a000005,
    0xe59003e8, 0xe3500000, 0xca000002, 0xe3a01001, 0xe1a00004, 0xebffe8c2,
};
constexpr uint32_t PoisonNormalMerge[] = {
    0xe3590000, 0x0a00003e, 0xe5942e28, 0xe2691000, 0xe1a06001, 0xe1a00004,
    0xe59223ec, 0xeb006bad, 0xe59a1000, 0xe5d101c0, 0xe3500018, 0x13500053,
    0x0a000022, 0xe350006e, 0x1350006f, 0x0a00001f, 0xea000034,
};
constexpr uint32_t PoisonDecision[] = {
    0xe5940e28, 0xe2800c7a, 0xe1d006be, 0xe3500000, 0x0a000016,
    0xe5940e28, 0xe59013e8, 0xe3510000, 0xca000012, 0xe5d0041a,
    0xe3500000, 0x1a00000c, 0xe1a00004, 0xeb00cea6, 0xe3500000,
    0xe320f000, 0x0a000007, 0xe59d0040, 0xe3500000, 0x0a000016,
    0xe5941e28, 0xe3a00026, 0xe2811b01, 0xe1c102b6, 0xea000483,
    0xe3a01001, 0xe1a00004, 0xebffe865, 0xe5941e28,
};
constexpr uint32_t PoisonDeathReason[] = {
    0xe5940e28, 0xe59f17bc, 0xe19110b0, 0xe3510000, 0x0a000005, 0xe5902420, 0xe3a01c02,
    0xe1d11002, 0x02801b01, 0x03a00011, 0x0affffe0, 0xe2801b01, 0xe3a00001, 0xeaffffdd,
};
constexpr uint32_t BlastCommit[] = {
    0xe1d060fc, 0xe2811b1e, 0xe2811fae, 0xe5d10000, 0xe0850080,
    0xe1d010b4, 0xe0811006, 0xe1c010b4,
};
Hook poisonHook, poisonDeathHook, poisonContinueHook, blastHook;
bool alternateBubbleSupported = false;

template <unsigned N>
bool StatusWords(uint32_t site, const uint32_t (&words)[N]) {
    for (unsigned i = 0; i < N; ++i)
        if (!NativeWord(site + 4 * i, words[i])) return false;
    return true;
}

uint32_t LargeMonsterState(uint32_t actor) {
    uint32_t state = 0, target = 0;
    uint8_t type = 0;
    if (!WordObject(actor, 0xe28) || !Process::Read8(actor + 0xc8a, type) || type != 2 ||
        !Process::Read32(actor + 0xc7c, target) || target != actor ||
        !Process::Read32(actor + 0xe28, state) || !WordObject(state, 0x7ab9)) return 0;
    return state;
}

bool ReadStatusVector(uint32_t address, float (&out)[3]) {
    if (!WordObject(address, 8)) return false;
    for (unsigned i = 0; i < 3; ++i) {
        uint32_t bits = 0;
        if (!Process::Read32(address + 4 * i, bits) || (bits & 0x7f800000u) == 0x7f800000u)
            return false;
        std::memcpy(out + i, &bits, sizeof(bits));
    }
    return true;
}

// rModel's 256-byte remap and the uModel matrix allocation header are installed together.
ImpactPoint ReadStatusAttachment(uint32_t actor, unsigned joint, const float (&offset)[3],
                                 bool allowModelRoot = false) {
    uint32_t vtable = 0, getter = 0, model = 0, bank = 0, map = 0, count = 0;
    uint8_t slot = 0xff;
    if (joint >= 256 || !Process::Read32(actor, vtable) || vtable < 0x00d40000 ||
        vtable > 0x00ebffac || !Process::Read32(vtable + 0x54, getter) || getter != 0x00ce51c4 ||
        !Process::Read32(actor + 0xf0, model) || !WordObject(model, 0x207) ||
        !Process::Read32(model + 0x68, count) || !count || count > 256 ||
        !Process::Read32(actor + 0x228, map) || map != model + 0x108 ||
        !Process::Read8(map + joint, slot)) return {};

    uint32_t matrix = actor + 0xb0;
    if (slot == 0xff) {
        // The visual getter's remap miss returns the root matrix. The sound path uses a different fallback.
        if (!allowModelRoot) return {};
    } else {
        uint32_t stride = 0, allocated = 0;
        if (slot >= count || !Process::Read32(actor + 0x224, bank) || bank < 8 ||
            !WordObject(bank, count * 0xa8) || !Process::Read32(bank - 8, stride) || stride != 0xa8 ||
            !Process::Read32(bank - 4, allocated) || allocated != count) return {};
        matrix = bank + slot * 0xa8 + 8;
    }

    float world[3]{};
    // This is the column layout consumed by the stock bound-effect transform.
    for (unsigned axis = 0; axis < 3; ++axis) {
        if (offset[axis] == 0.0f) continue;
        float column[3];
        if (!ReadStatusVector(matrix + 0x10 * axis, column)) return {};
        for (unsigned i = 0; i < 3; ++i) world[i] += column[i] * offset[axis];
    }
    float translation[3];
    if (!ReadStatusVector(matrix + 0x30, translation)) return {};
    for (unsigned i = 0; i < 3; ++i) world[i] += translation[i];
    uint32_t currentBank = 0, currentModel = 0, currentMap = 0, currentVtable = 0;
    uint8_t currentSlot = 0;
    if ((bank && (!Process::Read32(actor + 0x224, currentBank) || currentBank != bank)) ||
        !Process::Read32(actor + 0xf0, currentModel) || currentModel != model ||
        !Process::Read32(actor + 0x228, currentMap) || currentMap != map ||
        !Process::Read8(map + joint, currentSlot) || currentSlot != slot ||
        !Process::Read32(actor, currentVtable) || currentVtable != vtable ||
        !__builtin_isfinite(world[0]) || !__builtin_isfinite(world[1]) || !__builtin_isfinite(world[2])) return {};
    return {world[0], world[1], world[2], 1};
}

ImpactPoint ReadPoisonAttachment(uint32_t actor, uint32_t state) {
    uint8_t model = 0, motionSet = 0, motion = 0, version = 0;
    uint32_t mef = 0, magic = 0, map = 0, table = 0, rows = 0, entry = 0;
    uint16_t ids = 0, index = 0, request = 0, group = 0, variant = 0, joint = 0;
    constexpr uint32_t Bubble = 0x3ea;
    if (!Process::Read8(state + 0x1c0, model)) return {};
    if (model == 0x11 || model == 0x12) {
        if (!Process::Read8(state + 0x1ca, motionSet) || !Process::Read8(state + 0x1cb, motion)) return {};
        if (motionSet == 0xa && motion == 0x61) {
            if (!alternateBubbleSupported) return {};
            const float offset[3] = {0.0f, 245.0f, -63.0f};
            return ReadStatusAttachment(actor, 3, offset);
        }
    }
    if (!Process::Read32(actor + 0xc80, mef) || !WordObject(mef, 0x85) ||
        !Process::Read32(mef + 0x64, magic) || magic != 0x0046454d ||
        !Process::Read8(mef + 0x68, version) || version != 9 ||
        !Process::Read16(mef + 0x84, ids) || ids <= Bubble ||
        !Process::Read32(mef + 0x80, map) || !WordObject(map, 2 * Bubble + 1) ||
        !Process::Read16(map + 2 * Bubble, index) || index == 0xffff ||
        !Process::Read32(mef + 0x70, rows) || index >= rows ||
        !Process::Read32(mef + 0x7c, table) || !WordObject(table, 4 * index + 3) ||
        !Process::Read32(table + 4 * index, entry) || !WordObject(entry, 0x2b) ||
        !Process::Read16(entry + 0x0c, request) || request != Bubble ||
        !Process::Read16(entry + 0x0e, group) || group != 8 ||
        !Process::Read16(entry + 0x10, variant) || variant != 0 ||
        !Process::Read16(entry + 0x12, joint)) return {};

    float offset[3];
    return ReadStatusVector(entry + 0x20, offset) ? ReadStatusAttachment(actor, joint, offset) : ImpactPoint{};
}

ImpactPoint ReadBlastAttachment(uint32_t actor, uint32_t state, unsigned part, uint32_t amount) {
    // 90774C -> 671DFC selects the em data record. 91E314 then reads its effect row for the same part.
    uint8_t model = 0;
    uint16_t fixedDamage = 0;
    uint32_t root = 0, node = 0, emd = 0, tune = 0, params = 0, joint = 0;
    const unsigned row = 0x10 + 0x14 * part;
    if (!Process::Read8(state + 0x1c0, model) || model >= 0x80 ||
        !Process::Read32(0x00f1a230, root) || !WordObject(root, model * 4 + 3) ||
        !Process::Read32(root + model * 4, node) || !WordObject(node, 3) ||
        !Process::Read32(node, emd) || !WordObject(emd, 0xb7) ||
        !Process::Read32(emd + 0xb4, tune) || !WordObject(tune, 0x57) ||
        !Process::Read32(tune + 0x54, params) || !WordObject(params, row + 0x0f) ||
        !Process::Read16(params + 0x0c, fixedDamage) || fixedDamage != amount ||
        !Process::Read32(params + row, joint)) return {};

    float offset[3]{};
    if (joint == UINT32_MAX) joint = 0;
    else if (!ReadStatusVector(params + row + 4, offset)) return {};
    return ReadStatusAttachment(actor, joint, offset, true);
}

void QueueStatus(uint32_t generation, DamageStyle style, uint32_t amount, ImpactPoint point) {
    if (!point.valid) return;
    const CTRPluginFramework::Lock lock(pendingLock);
    if (captureGeneration.load(std::memory_order_relaxed) != generation) return;
    auto &source = style == DamageStyle::Poison ? captureCounts.status.poison : captureCounts.status.blast;
    ++captureCounts.eligible;
    ++source.eligible;
    if (pendingCount == PendingCapacity) {
        ++captureCounts.queueFull;
        return;
    }
    pending[(pendingHead + pendingCount) % PendingCapacity] = {
        amount | (UnknownHitzone << 15) | (uint32_t(style) << 23), 0, point,
    };
    ++pendingCount;
    ++captureCounts.queued;
    ++source.queued;
    if (pendingCount > captureCounts.peakDepth) captureCounts.peakDepth = pendingCount;
}

struct PoisonSnapshot {
    uint32_t generation, actor, state, hp, staged;
};
static_assert(sizeof(PoisonSnapshot) <= 24, "poison replay stack");

struct LethalPoison {
    uint32_t nativeStack;
    PoisonSnapshot tick;
};
LethalPoison lethalPoison[8]{};

// Called with pendingLock held. An OFF/ON cycle invalidates in-flight poison observations.
void ClearLethalPoison() {
    for (auto &receipt : lethalPoison) receipt = {};
    __atomic_store_n(&shared_poison_pending, 0, __ATOMIC_RELAXED);
}

void QueuePoison(const PoisonSnapshot &tick, uint32_t hp) {
    if (hp >= tick.hp || tick.hp - hp > tick.staged) return;
    QueueStatus(tick.generation, DamageStyle::Poison, tick.hp - hp,
                ReadPoisonAttachment(tick.actor, tick.state));
}
}

extern "C" __attribute__((used)) void SharedPoisonBefore(const uint32_t *r, PoisonSnapshot *tick) {
    tick->generation = 0;
    const uint32_t generation = captureGeneration.load(std::memory_order_acquire);
    const uint32_t actor = r[0];
    if (!(generation & 1) || actor != r[4] || actor > UINT32_MAX - 0xe28 || r[10] != actor + 0xe28)
        return;
    const uint32_t state = LargeMonsterState(actor);
    uint32_t hp = 0;
    uint16_t staged = 0;
    if (state && Process::Read16(state + 0x7a6e, staged) && staged && staged <= 32767 &&
        r[1] == 0u - staged && Process::Read32(state + 0x3e8, hp) && hp && hp <= INT32_MAX)
        *tick = {generation, actor, state, hp, staged};
}

extern "C" __attribute__((used)) void SharedPoisonAfter(const PoisonSnapshot *tick) {
    if (!tick->generation || captureGeneration.load(std::memory_order_acquire) != tick->generation ||
        LargeMonsterState(tick->actor) != tick->state) return;
    uint32_t hp = 0;
    if (!Process::Read32(tick->state + 0x3e8, hp) || hp >= tick->hp || tick->hp - hp > tick->staged)
        return;
    if (hp) {
        QueuePoison(*tick, hp);
        return;
    }

    // A lethal poison merge can still be followed by the stock one-HP restore.
    const uint32_t nativeStack = reinterpret_cast<uint32_t>(tick) + 24;
    const CTRPluginFramework::Lock lock(pendingLock);
    if (captureGeneration.load(std::memory_order_relaxed) != tick->generation) return;
    LethalPoison *free = nullptr;
    for (auto &receipt : lethalPoison) {
        if (receipt.nativeStack == nativeStack) {
            receipt.tick = *tick;
            return;
        }
        if (!receipt.nativeStack && !free) free = &receipt;
    }
    if (free) {
        *free = {nativeStack, *tick};
        const auto count = __atomic_load_n(&shared_poison_pending, __ATOMIC_RELAXED);
        __atomic_store_n(&shared_poison_pending, count + 1, __ATOMIC_RELAXED);
    }
}

extern "C" __attribute__((used)) void SharedPoisonFinished(uint32_t actor, uint32_t nativeStack,
                                                          int32_t ordinaryDamage, uint32_t nativeReturn) {
    PoisonSnapshot tick{};
    {
        const CTRPluginFramework::Lock lock(pendingLock);
        for (auto &receipt : lethalPoison) {
            if (receipt.nativeStack != nativeStack) continue;
            tick = receipt.tick;
            receipt = {};
            const auto count = __atomic_load_n(&shared_poison_pending, __ATOMIC_RELAXED);
            __atomic_store_n(&shared_poison_pending, count - 1, __ATOMIC_RELAXED);
            break;
        }
    }
    if (!tick.generation || actor != tick.actor ||
        captureGeneration.load(std::memory_order_acquire) != tick.generation ||
        LargeMonsterState(actor) != tick.state) return;

    uint32_t hp = 0;
    if (!Process::Read32(tick.state + 0x3e8, hp) || hp > INT32_MAX) return;
    // 90455C is a leaf. A3C4 is its return address only when the final restore ran.
    if (nativeReturn == PoisonContinueSite || !hp) {
        QueuePoison(tick, hp);
    } else if (ordinaryDamage < 0) {
        // The separate signed ledger can heal after poison. Linked-HP models also copy an
        // external HP value in this corridor, so defer those ambiguous positive results.
        uint8_t model = 0;
        if (Process::Read8(tick.state + 0x1c0, model) &&
            model != 0x18 && model != 0x53 && model != 0x6e && model != 0x6f)
            QueuePoison(tick, 0);
    }
}

#define SAVE_STATUS_REGISTERS \
    "push {r0-r12, lr}\n" "mrs r0, cpsr\n" "vmrs r1, fpscr\n" \
    "push {r0, r1}\n" "vpush {d0-d15}\n"
#define RESTORE_STATUS_REGISTERS \
    "vpop {d0-d15}\n" "pop {r0, r1}\n" "vmsr fpscr, r1\n" \
    "msr cpsr_fs, r0\n" "pop {r0-r12, lr}\n"

extern "C" __attribute__((naked, used)) void SharedPoisonCommitReplay() {
    // The native 909930 frame is 8-byte aligned. Keep one snapshot per native invocation.
    asm volatile("sub sp, sp, #24\n"
                 SAVE_STATUS_REGISTERS
                 "add r0, sp, #136\n"
                 "add r1, sp, #192\n"
                 "bl SharedPoisonBefore\n"
                 RESTORE_STATUS_REGISTERS
                 "ldr lr, =0x00925128\n"
                 "blx lr\n"
                 "ldr lr, =0x0090a228\n"
                 // Replay the stock 1-HP allowance before sampling the poison-only merge.
                 "ldr r0, [r10]\n"
                 "ldr r1, [r0, #0x1b4]\n"
                 "tst r1, #1\n"
                 "beq 1f\n"
                 "ldr r0, [r0, #0x3e8]\n"
                 "cmp r0, #0\n"
                 "bgt 1f\n"
                 "mov r1, #1\n"
                 "mov r0, r4\n"
                 "ldr lr, =0x0090455c\n"
                 "blx lr\n"
                 "ldr lr, =0x0090a250\n"
                 "1:\n"
                 SAVE_STATUS_REGISTERS
                 "add r0, sp, #192\n"
                 "bl SharedPoisonAfter\n"
                 RESTORE_STATUS_REGISTERS
                 "add sp, sp, #24\n"
                 "ldr pc, =0x0090a250\n");
}

// Most monster updates have no pending lethal tick. Keep their original instruction and flags
// and avoid the full register save and lock on that path.
#define POISON_FINISH_REPLAY(name, original, next, nativeReturn) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile("push {r0, r1}\n" "mrs r0, cpsr\n" \
                     "ldr r1, =shared_poison_pending\n" "ldr r1, [r1]\n" \
                     "cmp r1, #0\n" "bne 1f\n" \
                     "msr cpsr_fs, r0\n" "pop {r0, r1}\n" \
                     "2:\n" original "ldr pc, =" next "\n" \
                     "1:\n" "msr cpsr_fs, r0\n" "pop {r0, r1}\n" \
                     SAVE_STATUS_REGISTERS \
                     "mov r0, r4\n" "add r1, sp, #192\n" "mov r2, r9\n" nativeReturn \
                     "bl SharedPoisonFinished\n" RESTORE_STATUS_REGISTERS "b 2b\n"); \
    }

POISON_FINISH_REPLAY(SharedPoisonDeathReplay, "strh r0, [r1, #0x26]\n", "0x0090a3b4", "mov r3, #0\n")
POISON_FINISH_REPLAY(SharedPoisonContinueReplay, "ldr r1, [r4, #0xe28]\n", "0x0090a3c8", "mov r3, lr\n")
#undef POISON_FINISH_REPLAY
#undef RESTORE_STATUS_REGISTERS
#undef SAVE_STATUS_REGISTERS

extern "C" void SharedBlastCommitPolicy(SharedAdapter::ReplayFrame *frame, uint32_t) {
    const uint32_t ledger = frame->r[0];
    auto &slot = *reinterpret_cast<volatile uint16_t *>(ledger + 4);
    const uint16_t previous = slot;
    slot = static_cast<uint16_t>(frame->r[1]);
    frame->next = BlastSite + 4;

    const uint32_t generation = captureGeneration.load(std::memory_order_acquire);
    if (!(generation & 1)) return;
    const auto *saved = reinterpret_cast<const uint32_t *>(frame + 1);
    if (saved[7] != 0x00909b64) return;
    const uint32_t actor = frame->r[4], amount = frame->r[6];
    const uint32_t state = LargeMonsterState(actor);
    uint8_t part = 0, phase = 0;
    if (!state || !amount || amount > 32767 || frame->r[5] != state + 0x4b0 ||
        !Process::Read8(state + 0x7ab8, part) || part >= 8 || ledger != state + 0x4b0 + 2 * part ||
        !Process::Read8(state + 0x7ab9, phase) || phase != 3 ||
        uint32_t(previous) + amount != frame->r[1] || frame->r[1] > 32767) return;
    QueueStatus(generation, DamageStyle::Blast, amount, ReadBlastAttachment(actor, state, part, amount));
}

FRAME_REPLAY(SharedBlastCommitReplay, 0, SharedBlastCommitPolicy)

namespace {
void AttachStatusDamage() {
    bool poisonOwned = false, blastOwned = false;
    for (const auto &hook : inventory) {
        poisonOwned |= hook.site >= PoisonSite && hook.site <= PoisonContinueSite;
        blastOwned |= hook.site >= 0x00901164 && hook.site <= BlastSite;
    }
    constexpr uint32_t JointGetter[] = {
        0xe3510000, 0xba00000b, 0xe5902228, 0xe6e21071, 0xe5d11000, 0xe35100ff,
        0x0a000006, 0xe0612181, 0xe5900224, 0xe0822082, 0xe3a01008, 0xe0811182, 0xe0800001,
        0xe12fff1e, 0xe28000b0, 0xe12fff1e,
    };
    if (!StatusWords(0x00ce51c4, JointGetter) || !NativeWord(0x0094aa6c, 0xe5842228) ||
        !NativeWord(0x0094aabc, 0xe8820022)) return;
    constexpr uint32_t BubbleBranch[] = {
        0xe5d011c0, 0xe3510011, 0x13510012, 0x1a000004, 0xe5d011ca,
        0xe351000a, 0x05d001cb, 0x03500061, 0x0a000006,
    };
    alternateBubbleSupported = StatusWords(0x00925f04, BubbleBranch) &&
        NativeWord(0x00925f44, 0xed9f0a3f) && NativeWord(0x00925f88, 0xeddf0a32) &&
        NativeWord(0x00925f94, 0xed9f1a30) && NativeWord(0x00925fd8, 0xe3a0105e) &&
        NativeWord(0x00925fec, 0xe3a02003) && NativeWord(0x0092600c, 0xec800a03) &&
        NativeWord(0x00926030, 0xeb0b21fa) && NativeWord(0x00926048, 0) &&
        NativeWord(0x00926058, 0x43750000) && NativeWord(0x0092605c, 0xc27c0000);
    if (!poisonOwned && StatusWords(PoisonSite, PoisonCommit) &&
        StatusWords(0x0090a250, PoisonNormalMerge) && StatusWords(0x0090a354, PoisonDecision) &&
        StatusWords(0x0090a400, PoisonDeathReason) && NativeWord(0x0090a350, 0xea000004) &&
        NativeWord(0x00909930, 0xe92d4ff0) && NativeWord(0x00909944, 0xed2d8b06) &&
        NativeWord(0x00909948, 0xe24dd05c) && NativeWord(0x00925128, 0xe52d4004) &&
        NativeWord(0x0090455c, 0xe5900e28) && NativeWord(0x009045a4, 0xe12fff1e) &&
        NativeWord(0x00386478, 0x12905008)) {
        // Install both settlement observers before admitting the producer.
        if (!(AttachReplay(poisonDeathHook, PoisonDeathSite, 0xe1c102b6,
                           reinterpret_cast<uint32_t>(SharedPoisonDeathReplay)) &&
              AttachReplay(poisonContinueHook, PoisonContinueSite, 0xe5941e28,
                           reinterpret_cast<uint32_t>(SharedPoisonContinueReplay)) &&
              AttachReplay(poisonHook, PoisonSite, PoisonCommit[0],
                           reinterpret_cast<uint32_t>(SharedPoisonCommitReplay)))) {
            if (poisonContinueHook.IsEnabled()) poisonContinueHook.Disable();
            if (poisonDeathHook.IsEnabled()) poisonDeathHook.Disable();
        }
    }
    if (!blastOwned && StatusWords(0x00901164, BlastCommit) && NativeWord(0x00909b60, 0xebffdd6a) &&
        NativeWord(0x00bd2600, 0xe3100802) && NativeWord(0x00919de4, 0xe1c011be) &&
        NativeWord(0x009011c0, 0xeb007453) && NativeWord(0x0091e364, 0xe5b04010))
        AttachReplay(blastHook, BlastSite, BlastCommit[7], reinterpret_cast<uint32_t>(SharedBlastCommitReplay));
}
}
