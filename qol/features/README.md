# What the QoL options do

## Fixed rows added after Q22

[Q23, Q24 and Q25](../storage/README.md) expand the hunter item box, hunter equipment box and saved equipment sets in the v1.3.0 integration. Each box has 30 pages. There are 120 equipment sets and a separate collection of 40 layered outfits. Palico equipment keeps its original capacity. The three rows stay ON and use no new settings bits. The original stage list and the v1.2.8 menu below describe earlier builds.

Use the [menu guide](../settings/README.md) to find an option in your pack. The Q numbers below mark steps in development. Some changed a feature that already existed. Others changed how the game loads the mod. Modernized 1.3 has **15** QoL options. Valor Meadow and Feedback test.7 have **17**.

Developers can compare the [research stages](stages.json) with the [saved settings](../settings/switches.json). A bit number identifies where the game saves a switch.

## Map and weather

- **Always show map** (bit 5) displays the quest map even if you left the map item behind.
- **Autotracker + Capture Guru** (bit 6) shows where large monsters are and flashes the icon when the game considers a monster ready to capture. The map switch works independently. Older versions saved Psychic and Capture Guru separately in bits 6 and 7. Either old OFF choice keeps the combined switch off.
- **Cold protection** (bit 8) stops the extra loss of maximum stamina in cold areas.
- **Heat protection** (bit 9) stops the continuous HP loss caused by hot areas.

The climate switches leave ordinary stamina loss, other terrain hazards, status effects and drink timers alone. See [map_info.cpp](../src/map_info.cpp), [climate.cpp](../src/climate.cpp) and the [regional fixes](regional-fixes.md).

## Gathering, combining and sharpening

### Q9 · Hold A to gather without tools (bit 10)

Hold the 3DS **A** button to keep gathering, mining, catching bugs or carving at the same spot. The option also repeats searches at a Melynx stash that still contains items. Release A to stop.

- Standing and crouched gathering and carving run at twice the usual speed. Mining needs no pickaxe and catching bugs needs no net.
- The game still checks space in your pouch, skills, rewards and whether the spot has anything left. A scene change, interrupted action, invalid player or depleted spot stops the next attempt.
- Combat drops and cannonballs still require one pickup at a time. Cannonballs are quicker to pick up. Carrying items, fishing and siege equipment keep their usual controls.

The code separates [input](../src/gathering_input.cpp), [timing](../src/gathering_timing.cpp) and [repeat state](../src/gathering_state.hpp). It asks the game to repeat an eligible action. The game still awards the item.

**Test history.** Version 1.1.3 fixed the reward countdown and the crouched FE rule. In all three regions, the player confirmed double speed, repeated actions, pickup messages and items reaching the pouch. Version 1.1.7 added tests of held A, R+A and Melynx stashes.

Version 1.1.8 checks the gathering hooks separately at startup. Japanese tests covered this change, mining on Dah'ren's back and a single-use Dalamadur meteor. The USA and EUR startup and Everwood checks ran offline. In the 1.1.8 test, a conflict limited to Q9 left the other 12 switches available. A conflict in the shared action setter still blocks features that depend on it.

### Q10 · Combination success 100% (bit 11)

[Q10](../src/q10_combination_success.inc) changes the success rate on screen and in the actual attempt. You still need a valid recipe, the ingredients and enough space. The game consumes the usual materials and keeps the original output, quantity, multi-combine controls, sounds and messages. The switch gives you no extra materials, books or recipes. It leaves other random rolls alone.

The team checked all four menu paths, ingredient counts and the usual Pellet Lv3 output. The [first design](../research/q10-initial-contract.json) predates the [gameplay tests](../research/releases.md).

### Q11 · Wystone: Drive Duration 5 min (bit 12)

[Drive](../src/q11_wystone_drive.inc) lasts five minutes (18,000 game-time units) at Lv1 or Lv2 in either Wystone slot. The HUD shows the longer duration. When Drive expires naturally, you can use it again immediately. Turn the option on before your next use.

In the Japanese 0.2.0 test at normal speed, the player confirmed five minutes and immediate reuse. Element Lv2 kept its original cooldown. Earlier stand-alone Q11 tests started with the option off. Later packs enable new options by default.

### Q12 · Full sharpness + ∞ Whetstone (bit 4)

Finish sharpening to restore the weapon to its current maximum. During a quest, if you have no ordinary stones, the game offers an unlimited whetstone marked **∞**. If you carry ordinary stones, sharpening uses one as usual.

### Q12 · Roll to cancel sharpening (bit 14)

Press **B** and move the Circle Pad in the direction you want to roll. You still need enough stamina and the game must allow a roll. You can switch rolling and full sharpening on or off separately.

In 1.1.0 test.2, the player confirmed full recovery, the unlimited stone, rolling and the two adjacent menu entries. Later versions changed when the sharpness returns and when the flash appears. See [the timing by version](feedback.md), [qol.cpp](../src/qol.cpp), [whetstone.hpp](../src/whetstone.hpp) and [the roll code](../src/q12_whetstone.inc).

### Why the list skips Q13

Bit 13 once stored `LegacySpareWhetstone`. It still mirrors bit 4. Turning the combined option on or off writes both bits. During an upgrade, either older OFF choice keeps the combined option off. The source and menu records show no separate maintained Q13 feature.

## Quests, items and combat

### Q14 · Advanced quests always listed (bit 15)

Reopen the Gathering Hall or Elder Hall quest board to see the Advanced quests you have already unlocked. The [rotation change](../src/q14_advanced_quests.inc) removes the wait for a quest to rotate back in. It leaves rank and progress requirements in place.

The Japanese table contains 84 entries. The numbers below answer different questions. The replay checked a saved set of progress conditions and blocked eleven G3 entries before the rotation check.

| Count | Low Rank | High Rank | G Rank |
| --- | ---: | ---: | ---: |
| Entries in the rotation table | 8 | 36 | 40 |
| Quests the player saw | 8 | 19 | 29 |
| Quests allowed in the offline replay | 8 | 36 | 29 |

### Q15 · Use items while moving (bit 17)

Sheathe your weapon to walk while using eligible drinks, food and powders. You can roll to interrupt the action. The game still handles collisions, speed skills, consumption and short drops where supported. Potions and Mega Potions restore HP in stages.

[The item code](../src/q15_moving_items.inc) leaves unrecognized items and unsupported characters to the game. Modernized checks one known actor type. Later Valor builds cover all 14 sheathed weapon classes. See [which build changed the first sip and particles](feedback.md).

### Q16 · START skips quest intro video (bit 16)

Press **START** during a skippable quest introduction while there is still time to skip. [Q16](../src/q16_quest_intro_skip.inc) calls the game's touchscreen SKIP function. Unskippable videos, other movies, normal START menus and touch controls keep their usual behavior.

The player confirmed two skips in the Japanese Azahar 1.1.9 Q15 test.1 build. The later recording also showed the game's skip request and end state.

### Q17 · Rise sharpness gauge (bit 18)

The [gauge](../src/q17_sharpness_hud.inc) shows remaining melee sharpness in colored bands. When the gauge is available, animations replace three sharpness messages. With the option off or the HUD unavailable, the game uses its original display and notices.

The Japanese test.22 player checked the 84×16 sword frame, the flash when a tier drops, the white refill, double pulse and rotating glint. The gauge left room for existing icons on Insect Glaive with all three extracts, Charge Blade, Switch Axe and Gunlance. The release groups sprite updates for efficiency. That final change passed offline checks. Later packs also changed [the timing of the blade flash](feedback.md).

### Q18 · SAED to AED (Down + X) (bit 19)

During the normal cancel window for a Super Amped Element Discharge (SAED), pull the Circle Pad **down** and press **X** to use an Amped Element Discharge (AED). This works independently of your Orientation setting. The required timing and stick movement still apply.

[Q18](../src/q18_directional_control.inc) handles six local cancel registrations. With the option off, or for other directional moves, the game uses its normal controls. The player confirmed four ways to start an SAED in Japanese test.1. Test.3 checked the final label, 768 directions, 618 timing cases and eight animation chains offline. Extra AED steering remains a separate [Charge Blade](../../weapons/charge-blade/README.md) research topic.

### Q19 · Small monsters retreat (bit 20)

The [original 1.1.12 rule](../src/q19_small_monster_retreat.inc) requires a large monster to target the hunter. The code handles 29 cases, keeps exceptions for leaders and packs, leaves Gargwa alone and lets scripted departures run. Once no living large monster remains, the game can restore the usual spawns.

The test.9 recording shows an Apceros recovering after terrain interrupted its departure. It also shows removal and respawning. The final Gargwa exception passed offline checks. Hardware behavior was still open.

**Meadow keeps the earlier rule.** Feedback test.1 starts the retreat when a living large monster shares the hunter's area. Feedback test.3 retains that rule and first tries normal departure actions, including recovery after a hit or terrain interruption. It removes a living monster directly only after two failed attempts to start the exit action in separate eligible windows. See [the changes and tests](feedback.md).

## Extra options in Valor

### Q20 · R3 Target Cycle (bit 23)

In Azahar, bind the controller button you want to use for **R3** to **Debug**. Tap it to change the target without opening the lower-screen target panel. The code checks up to two large monsters. With only one eligible target, another press can clear the selection. **L** still aims the camera and the C-stick keeps its normal axes.

The option starts on after the [paired settings update](../settings/README.md). Later OFF choices persist in the file format. In JPN test.2, the recording showed the Debug input (`0x1000`), the target request and the camera target for one monster. It did not cover two live targets, a restart, other regions or the visible camera movement.

### Q21 · Send All to Item Box (bit 24)

On a basic or additional reward page, choose **Send All to Item Box**. The game moves as much as it can from **this page**. It respects item counts and stack limits. Anything that does not fit stays on the page. Appraisal and other reward screens keep their normal controls.

While rewards remain, the menu offers the bulk action, Take Items, Send to Box and Sell and Finish. **Finish** stays dimmed until the page is empty. Then only Finish is available. You can still use **B** and the individual actions as usual.

The early test.3 menu called the first row **Send All to Box**. The timer, its background and its digits moved down 36 layout units. The next normal menu build restores their positions. The [seven language labels](../settings/labels.json) record the longer wording used in 1.2.7. Both Q20 and Q21 live in [q20_q21.inc](../src/q20_q21.inc).

In Japanese test.2, the transfers matched 39 items in 11 first-page cells and one additional shell. The European test matched nine item totals across 1,400 slots, including new stacks of 99 and 1. No other quantities changed. A player confirmed the five rows and separate timer in the Chinese test.3 screenshot. The region was unspecified.

Offline tests covered 12 language layouts, partial and empty pages, appraisal, selection and rejected hooks. A real full box, loading a save again and tests on every region and hardware still need separate checks.

### Q22 · Expanded Guild Quests (fixed status in 1.2.8)

The original character holds 50 temporary and 10 registered quests. [Q22](../src/q22/) expands the lists to 100 and 30. Each character uses a separate file. The counter can show ten entries at a time. The screen can show a different part of the list from the first ten registered records.

The QoL row reports the feature's status. It has no on/off bit. The historical [Q1–Q21 timeline](stages.json) ends with the reward action. The [complete stage index](../../knowledge-base/research/qol/stages.tsv) adds Q22.

For editor work use the [journal format, migration and recovery instructions](../../knowledge-base/research/extensions/guild-editor.md). Follow the [native counter and list routines](../../knowledge-base/research/native/guild-lists.md) before editing an index. The [release study](../../knowledge-base/research/qol/07-guild-quests.md) distinguishes earlier play reports from full-capacity tests on synthetic data.

## How the early CRO experiments led to these features

| Stage | What changed and what the team saw |
| --- | --- |
| Q1 | The team traced map, climate, gathering and sharpening. The native call at `0x00B4109C` led to `0x00B53F7C`. An ordinary whetstone raised sharpness from 91 to 241 with a maximum of 300. |
| Q2 | Full sharpening in an independent CRO module raised 66 to 450 with an ordinary stone and 230 to 450 with a supply stone in JPN Azahar. Animation, consumption and exit worked normally. |
| Q3 | The player saw the map without an item, large-monster locations, area tracking and a flashing capture icon. Tracking and capture were separate switches then. |
| Q4 | The team traced cold-related maximum stamina loss separately from the Hot Drink countdown and the visible effect. |
| Q5 | The player reported that heat no longer caused panting, continuous HP loss or flashing HP. Changing areas and sharpening still worked. |
| Q6 | The team reduced duplicate checks in the adapter while keeping the CROs, CRS and hooks. Offline comparisons passed. The player confirmed map, climate, sharpening and normal exit. |
| Q7 | The team shared more entry code and combined climate checks. The player reported matching instruction checks and normal sharpening, map, tracking, capture, climate, GP, Life and exit. No switch was added. |
| Q8 | The team reduced the space used by Life. The player reported healing from ordinary hits, AED, SAED and shells, no healing from GP phials, and a normal exit. [Life](../../equipment/honing-life/README.md) now owns this code. |

These early results belong to the CRO framework. For details, the original QoL project keeps `reports/q1_whetstone_recovery_path.md`, `reports/q2_whetstone_v1_runtime.md`, `reports/q3_map_runtime.md`, `reports/q5_heat_runtime_closure.md` and `reports/q6_runtime_closure.md` through `reports/q8_runtime_closure.md`.
