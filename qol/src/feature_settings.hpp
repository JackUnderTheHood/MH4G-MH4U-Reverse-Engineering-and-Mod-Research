#pragma once

#include <CTRPluginFramework.hpp>

namespace FeatureSettings {

// The values are part of the SD card format. Append new IDs without renumbering.
enum class Id : u32 {
    FastMorph = 0, ChargedSlash = 1, CircularEffect = 2, LifeHoning = 3,
    Whetstone = 4, Map = 5, TrackingAndCapture = 6, LegacyCaptureGuru = 7,
    Cold = 8, Heat = 9, Gathering = 10, Combination = 11, Drive = 12,
    LegacySpareWhetstone = 13, SharpeningRoll = 14, AdvancedQuests = 15, QuestIntroSkip = 16, MovingItems = 17, SharpnessHud = 18, DirectionalControl = 19, SmallMonsterRetreat = 20, HeadTransmog = 21, DamageDisplay = 22, TargetCycle = 23, AllRewards = 24, FlattenedTerrain = 25, Count
};

void Track(Id id, CTRPluginFramework::MenuEntry* entry, bool available);
void Changed(CTRPluginFramework::MenuEntry* entry, bool enabled);
void Restore();

}
