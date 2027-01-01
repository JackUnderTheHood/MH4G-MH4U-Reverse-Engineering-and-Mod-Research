#pragma once
#include <stdint.h>
#include "native123/impact_projection.hpp"

namespace SharedAdapter {
constexpr uint32_t UnknownHitzone = 255;
constexpr unsigned DamageSceneLimit = 6;
#ifdef NATIVE123_RETAINED_REUSE
constexpr unsigned DamageQueueCapacity = 128;
#endif
bool DamagePreimage();
bool AttachDamage();
void RollbackDamageInstall();
bool DamageCurrent();
void SetDamageCapture(bool enabled);
enum class DamageStyle : uint8_t { Hitzone, ShellOrPhial, Poison, Blast, FixedGold, ElementFire, ElementWater, ElementIce, ElementThunder, ElementDragon, PositiveCritical, NegativeCritical };
struct DamageEvent {
    uint32_t amount, hitzone;
    DamageStyle style;
    bool palico, palicoBomb, directHunter;
    uint32_t contact;
    DamageDisplay::ImpactPoint point;
};
static_assert(sizeof(DamageEvent) == 32, "damage event layout");
bool TakeDamage(DamageEvent &damage);
#ifdef NATIVE123_WIDE_FRAME
unsigned PendingDamageCount();
#endif
enum class DamageEntry : uint32_t {
    Eligible, NonPositive, AmountRange, VictimMissing, PartRange, LedgerMismatch,
    CallerMismatch, SourcePointer, SourceUnreadable, SourceClass, Count,
};
#ifdef NATIVE123_RETAINED_REUSE
struct StatusDamageCounts {
    struct Source { uint32_t eligible, queued; };
    Source poison, blast;
};
static_assert(sizeof(StatusDamageCounts) == 16, "status count layout");
struct DamageCaptureCounts {
    uint32_t queued, aedElement, aedImpact;
    uint32_t eligible, queueFull, depth, peakDepth;
    StatusDamageCounts status;
    StatusDamageCounts::Source palico;
};
constexpr unsigned RecentDamageContacts = 64;
enum class ContactObserver : uint32_t { Off, Ready, PreimageRejected, InstallFailed, Drift };
enum class ContactPhase : uint32_t { Latched, Filtered, QueueFull, Queued, Armed, CpuDrawn };
struct DamageContactTrace {
    uint32_t serial, sourceObject, victim, state, model, sourceSelector, sourceIdentity;
    ContactPhase phase;
    DamageEntry entry;
    int32_t resolverAmount, ledgerAmount;
    uint32_t ledgerSlot;
};
struct DamagePathTrace {
    ContactObserver observer;
    uint32_t contacts, linkedEntries, joinOverflow, unknownContact, captureChanged;
    uint32_t entry[static_cast<unsigned>(DamageEntry::Count)];
    DamageContactTrace recent[RecentDamageContacts];
};
static_assert(sizeof(DamageContactTrace) == 48 && sizeof(DamagePathTrace) == 3136, "damage trace layout");
DamageCaptureCounts DamageCaptureStats(DamagePathTrace &path);
uint32_t ArmSiegeTraceContact(uint32_t serial, bool &impactSaed);
void AdvanceDamageContact(uint32_t serial, ContactPhase phase);
#endif
}
