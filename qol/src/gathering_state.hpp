#pragma once
#include <stdint.h>

namespace GatheringQoL {

constexpr uint32_t NoFamily = ~0u;
constexpr uint32_t StashFamily = 9;
inline uint32_t GatheringFamily(uint32_t action) {
    switch (action) {
        case 0x004d0000: return 0;
        case 0x004e0001: return 1;
        case 0x00510000:
        case 0x00510001: return 2;
        case 0x00520000:
        case 0x00520001: return 3;
        case 0x00530000: return 4;
        case 0x00540001: return 5;
        case 0x00960000:
        case 0x00960001: return StashFamily;
        default: return NoFamily;
    }
}

constexpr bool IsCannonPickup(uint32_t action) {
    return action == 0x00940000 || action == 0x00950001;
}

bool AllowStashReward(uint32_t player);

struct Owner {
    uint32_t player, body, state;
    bool operator==(const Owner& other) const {
        return player == other.player && body == other.body && state == other.state;
    }
};

struct Target {
    uint32_t manager, node, payload;
    uint16_t serial;
    uint8_t region, type;
    bool operator==(const Target& other) const {
        return manager == other.manager && node == other.node && payload == other.payload
            && serial == other.serial && region == other.region && type == other.type;
    }
};

struct Session {
    enum Phase : uint32_t { Idle, Selected, Running, Complete };
    Owner owner{};
    Target target{};
    uint32_t epoch = 0, generation = 0, committed = 0, entrySp = 0, rejectedSp = 0;
    uint32_t family = NoFamily;
    Phase phase = Idle;
    uint16_t buttons = 0;
    bool sampleBlocked = false, fault = false;
    bool matchedAwardNode = false, awarded = false;
    // Tool permission belongs to an action, not to the player or backpack.
    struct ToolGrant {
        enum Status : uint32_t { Missing, Pending, Active, Retired };
        Status status = Missing;
        uint32_t generation = 0, family = 0, region = 0;

        void Retire() {
            if (status == Pending || status == Active)
                status = Retired;
        }
        bool Check(uint32_t currentFamily, uint32_t currentRegion, bool consume) {
            if (status != (consume ? Active : Pending))
                return false;
            if (!generation || family != currentFamily || region != currentRegion) {
                Retire();
                return false;
            }
            status = Active;
            return true;
        }
    } tool{};
    struct NativeScope {
        uint32_t entrySp = 0;
        Target selected{};
        uint32_t family = 0;
        uint32_t region = 0;
        bool receipt = false;
        uint32_t repeatRule = 0;
        uint32_t repeatIndex = 0;
        uint32_t repeatGeneration = 0;
        Target repeatTarget{};
        bool queryAccepted = false, repeatRetired = false;
        bool handoffPending = false;
    } scope{};
    uint32_t scopeSerial = 0;

    void CancelCycle() {
        target = {};
        family = NoFamily;
        phase = Idle;
        matchedAwardNode = false;
        awarded = false;
    }

    void ClearInput() {
        committed = 0;
        buttons = 0;
    }

    void Fail() {
        fault = true;
        tool.Retire();
        ClearInput();
        CancelCycle();
    }

    void Handoff(const Owner& next) {
        if (owner == next)
            return;
        const uint32_t newEpoch = epoch + 1;
        *this = Session{};
        epoch = newEpoch;
        owner = next;
        if (!epoch)
            Fail();
    }

    void Begin(const Owner& current, uint32_t sp) {
        Handoff(current);
        if (fault)
            return;
        if (entrySp) {
            if (!rejectedSp && sp < entrySp)
                rejectedSp = sp;
            else
                Fail();
            return;
        }
        if (!++generation) {
            Fail();
            return;
        }
        entrySp = sp;
        ClearInput();
        sampleBlocked = false;
    }

    void Finish(uint32_t player, uint32_t sp, bool current, uint16_t input) {
        if (fault || !entrySp || owner.player != player)
            return;
        if (rejectedSp) {
            if (sp == rejectedSp)
                rejectedSp = 0;
            else
                Fail();
            return;
        }
        if (entrySp != sp) {
            Fail();
            return;
        }
        entrySp = 0;
        const bool sampled = current && !sampleBlocked;
        committed = sampled ? generation : 0;
        buttons = sampled ? input : 0;
    }
};

}  // namespace GatheringQoL
