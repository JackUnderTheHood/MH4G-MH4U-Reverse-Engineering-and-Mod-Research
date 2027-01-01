# How Life works and what changed

Start with [which version to use](../README.md) for the gameplay rules. These notes distinguish the original game, the corrected v6 patch, the Japanese v6.1 experiment and the integrated plugins.

## What the original game does

The original Life project used otherwise-identical weapon records for four honing states. The three observed mirrors at player offsets `+0x1008`, `+0x7B14` and `+0x8C0C` encode the honing choice in bits 31–30. Selector 0 is no honing, 1 is Attack, 2 is Defense and 3 is Life. The remaining low bits are not part of the selector. The native recovery route is also observed to extract these two high bits.

The original game gives eligible hits a 30% chance to trigger Life after the cooldown. The code advances the random seed, takes the result modulo 100 and compares it with 30. In a controlled test, 60 of 200 eligible attempts triggered Life.

The cooldown field holds 1,080 units of game time. At the estimated rate of 60 units per second, that works out to 18 seconds. We confirmed the number of units. The clock rate is a strong inference. An earlier search for the constant `30.0` did not locate a Life cooldown.

Two controlled Charge Blade samples followed `trunc(resolved_damage * 0.25 + 20)`. Under the tested conditions, phial damage from a Guard Point alone and ordinary Gunlance shells never reached the random check.

Historical evidence in the original `mh4g-life-honing` project includes `reports/mh4g_v12_life_honing_four_state_runtime_mapping.md`, `reports/mh4g_v12_life_honing_event_timeline_analysis.md` and `current_state.md`. It intentionally contains earlier exploratory leads that were later rejected. Use the later four-state, timer and probability tests to interpret those earlier notes.

### Earlier Japanese cooldown experiment

An early JPN v1.2 Gateshark test changed the instruction at `0x00BD1C28` from `0xED800A8A` to `0xE320F000`. This stopped the game from writing the 1,080-unit cooldown. The game still checked the honing choice, the hit and the random roll. The amount healed and the effect stayed the same.

The original project keeps the test and its restore code in `cheats/mh4g_jpn_v12_life_no_cooldown_gateshark.txt`. See `reports/mh4g_v12_life_honing_cooldown_suppress_runtime_validation.md` for the readback. The current IPS builder targets v6 and the v6.1 experiment, which use a different healing rule.

## Standalone v6 release

Once the shared cooldown ends, each eligible hit with positive damage heals `max(1, trunc(final_positive_damage * 0.075))`. This drops the fraction and heals at least 1 HP. A heal restarts the 12-unit cooldown (about 0.2 seconds) and the 120-unit green glow (about two seconds). The glow adds no recovery sound and can be hard to see through a scope.

| Attack | What the tests showed |
| --- | --- |
| Ordinary physical damage | Eligible |
| Active Charge Blade phials | Eligible for Impact and Element. Recorded types were 3 with subtypes ED/EE and 1C with subtypes 00–03. |
| GP counter-bursts | Excluded Impact DE, Element E0 and the zero-damage DF stage. |
| Gunlance | Eligible for Normal, Wide and Long shells, moving and charged shells, Full Burst and Wyvern's Fire. |
| Light Bowgun | Eligible for the tested rapid-fire Pierce Lv2 and Freeze shots. |

The v6 IPS identifies Gunlance shells by the final source vtable and checks for positive damage. The 3GX version also checks the owner, source type and subtype.

In the original tests, a 15-damage Normal shell healed 1 HP, a 33-damage Wide shell healed 2 HP and a 23-damage Long shell healed 1 HP. One Full Burst did 115 damage in total and healed 7 HP. Four Wyvern's Fire pulses did 152 damage in total and healed 8 HP. For attacks with several hits, apply the cooldown and rounding to each hit separately. Multiplying the total damage by 7.5% can give a different answer.

The patch also includes Fast Morph GP v4 and Charged Double Slash GP (called Double Charge Slash GP in the original archive). It leaves the game's final damage accumulator unchanged. See [Charge Blade GPs](../../../weapons/charge-blade/README.md).

## Hardware correction

**Use the corrected v6 files below.** In the early Japanese build, the first eligible hit tried to write a timer to a page reserved for executable code. Azahar allowed the write. A 3DS running Luma reported an ARM11 `Permission - Page` data abort. The failing instruction was `STR R2,[R0]` at `0x00DCDF94` with `R0=0x00DCDFC8`. The earlier custom-green packages for all three regions used this unsafe approach.

The fix moved the timer to writable data. In JPN, the pointer at `0x00DCDFD8` now targets `0x0106CFFC`. The address was zero at the end of a data page, with no static reference found in the index. In USA and EUR, the pointer at `0x00DECFD8` targets `0x00EC1FFC`. We checked this address separately for each region. It also held zero. No IPS record writes to the new timer location. The old cell in the code cave stays unused.

After a cold start on a 3DS, the author reported normal healing, a green effect and healing from active AED phials in all three regions. The page error did not return. On the first eligible hit, the effect looked different before settling into the expected green. Resource warm-up is one possible explanation. It remains unconfirmed.

| Game | Corrected code.ips SHA-256 | Corrected historical ZIP SHA-256 |
| --- | --- | --- |
| JPN 1.2 | `e5adf08280daa93e34b66efa203991dc914bcd8778d79f8b25dc6d754e553794` | `b935f887a85770619da97b9c8c40d0ff15fc93eb109dff6f3e4529f9ae9791a3` |
| USA 1.1 | `24b30b1104d07f4d556c77d0933b717ccc990a1c277dd35735a46fef682fef0f` | `cf48fb02e7427614eed31f88ba52fbb5a9b19bdda26265a31d3dadc94a3074ac` |
| EUR 1.1 | `f7bf616a28200edb860a710f83692a13b76d08ea9bc40d87bd252cffe8bec1dc` | `a5bc4fce3935746ae33f058bf2067d00773862a4218098c2412122e316d2379f` |

The historical packages were named `<game>_<region>_v<version>_Weapon_Honing_Life_v6_Merged_GP_Azahar_Luma.zip`. A native-presentation-only JPN alternative used the same recovery rules with the original game-controlled effect and sound, and no custom private timer. That separately packaged alternative has offline and prior native-path evidence, without controlled full-package hardware qualification.

The hardware correction record is `reports/mh4g_v12_life_v6_luma_permission_page_crash_and_hw_rc.md` in the original Life project. Regional release summaries are `reports/mh4g_v12_life_v6_final_hw_compatible_release_validation.txt`, `reports/mh4u_usa_v11_life_v6_final_hw_compatible_release_validation.txt` and `reports/mh4u_eur_v11_life_v6_final_hw_compatible_release_validation.txt`.

## Why there is a Japanese v6.1 experiment

The stand-alone **Life v6.1** experiment came from the QoL project. A 3GX diagnostic captured `0xC002090E`. The top two bits mean Life (selector 3), but the other bits are nonzero. When setting up the green effect for the first time, the old check compared the entire word and would reject that example.

The v6.1 IPS changes the comparison at `0x00DCDF40` and its value at `0x00DCDFD0`. It accepts every selector-3 pattern regardless of the remaining bits. The IPS SHA-256 is `b16a8cbe67090dc046f83a1f08f0a5fc1551df7727fc007e169f31b6e446208d`. Only those two words changed and 15 ARM test cases passed.

No one observed that particular failure in stand-alone v6 during play. The v6.1 package still needs tests in Azahar and on a 3DS.

## Changes in the integrated 3GX version

The integrated plugin adopted the high-bit check in 1.0.1. The player later accepted the 1.0.2 behavior with Dual Blades and Impact AED. The [Life code](../src/life_honing.cpp) and [glow slots](../src/life_green_slots.inc) store a `Glow` structure in plugin memory. They lock the owner, check the resource identity and track five appearance slots.

The plugin restores a value only if it still owns that slot. If restoration fails it retries, and it can fall back to the original appearance code. The old IPS used a fixed data address and cleared values unconditionally. Setting bit 3 controls Life. Turning the feature off restores the game's normal behavior.

Modernized v1.2.1 and its v1.3 packaging share identical Life implementation objects. The JPN actor-root check is `0x0106C3F4`. The corresponding Western Modernized source reads `0x0108260C`, the battle HUD owner. A later independent QoL Valor RegionalFix test.2 identified the Western actor root `0x0108BB8C` and corrected gameplay ownership, including Life, while preserving HUD ownership for drawing. This was tested with same, empty, stale, absent and replaced owner fixtures. These offline tests cannot tell us how often the problem occurs or how it affects gameplay. See [QoL RegionalFix](../../../qol/features/regional-fixes.md).

The original QoL project used `scripts/build_life_v6_selector_fix.py`. The Modernized source came from `outputs/modernized_v1_2_1/<region>/stage/source`. The [stand-alone builder](../standalone/README.md) now rebuilds all four IPS files. Each output was 959 bytes and matched its original SHA-256. This check ran offline.
