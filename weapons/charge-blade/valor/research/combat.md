# How Valor moves work

For buttons and menu choices, see [the controls](../README.md). This page explains what the game checks before it accepts a move. Unless a section cites a player observation, the evidence comes from code, static analysis or offline tests that simulated parts of the game.

Examples use Meadow JPN. Check the [regional variants](../variants/) for USA and EUR. Times are **animation clock units**. A buffer lets the game remember an early press. An opening is the first time the move can start. A range such as `[0,20)` includes 0 and ends just before 20.

## Local owner and state

The [three-region motion tests](../../../../knowledge-base/research/motion/layers.md) correct the earlier cursor labels. Keep the read site for each individual move.

[valor_ed.cpp](../src/valor_ed.cpp) first checks that the hunter is the local player and has a Charge Blade. It checks the actor's address, vtable, weapon kind 14, form and current lifetime. If the player object changes, the old state must no longer control it. The game update handles combat. Atomic variables carry menu choices and the state shown on screen.

| Value | Where the code reads it |
| --- | --- |
| Local player | JPN `0x0106C3F4`, USA/EUR `0x0108BB8C` |
| Body and weapon | `player+0xE30` and `player+0xA29C`. Drawn sword is 1 and axe is 0. |
| Motion, updated cursor, pre-advance cursor after an ordinary tick | `player+0x244`, `player+0x28C`, `player+0x290` |
| Packed Action, resolved buttons | `body+0x370`, `body+0x454` |
| Active command table and cache | `weapon+0x100`, `weapon+0x10A` |
| Loaded phials and capacity | `weapon+0x514` and `weapon+0x515` |

### When does the style change?

| State | Entry and authority | Exit |
| --- | --- | --- |
| Native | Both style bits clear, or required style conditions absent. | Select a style. |
| Full Valor, accumulating | The living local hunter uses full Valor. Each update clears the native red charge and stops the game from adding it. | Charge reaches 1,000 points, or owner/style is lost. |
| Full Valor, active | Same actor and epoch, gauge latch and positive charge. | Charge decays to zero, actor/epoch changes or mode turns off. |
| Hybrid, uncharged | Hybrid selected, native shield tier/timer absent. Native routines own attacks and shield charge. | Native red shield valid. |
| Hybrid, charged | Native tiers 3 and 4 with positive timer and player HP. Additional routes and material cycle apply. | Native timer expires, death, owner change or mode turns off. |

### The gauge and shield color

[valor_state.inc](../src/valor_state.inc) caps the gauge at **1,000 points**. The game checks which local hit dealt positive damage and uses that hit's profile to award points. Unsupported shells and hits that deal no damage earn none. An ordinary attack and a Y cancel can have different values.

- While the gauge is blue, gains fall to 20% of the base amount, with a one-point minimum for a positive gain.
- Each accepted gain resets the decay timer. The timer counts down from 60 at 0.7 times the clock advance. When it expires the gauge loses 15 points.
- Activation and weapon cues have separate clocks of 60 and 120. Changing style or replacing the quest actor clears the relevant effects and HUD state. The independent Hunter Art meter survives a style change.

**Full Valor.** Blue uses the game's charged attack and high-output choices. `EffectiveShieldTier` returns 3 without setting the native red shield. Static comparisons and replays identified the 1.15 power multiplier. Ordinary guards and GPs have different strength checks.

**Hybrid.** The game still controls shield duration, attack power, move selection and recoil. The plugin reads the timer at `weapon+0x60` and tier at `body+0x36E`. Every 60 player clock units, the icon and shield model alternate between red and blue. Leaving Hybrid restores the usual warning for the final 30 seconds.

## Core action transitions

Each command has eleven 16-bit values. The first eight describe the action family, ID, variant, opcode, logical key, two parameters and a condition. The final three give the opening, closing and buffer times. A family of `0xff` ends the list. The [command builder](../tools/command_builder.py) checks the original data and timing as it converts the private rows.

When a move or style changes, `SwitchGroundCommands` checks all eleven values before carrying an input to the new table. The native cache holds 48 slots. If the row differs, the press is discarded. This keeps a buffered button from turning into a different move when the gauge runs out or a Hybrid step blocks a hit.

### ED II, ED III, high output and phial consumption

| Route | Input/clock | Native or private motion sequence |
| --- | --- | --- |
| ED II → ED III | Press A alone. Buffer from 96, start at 116–140 inclusive. | Native II variants `4:07/13/1D`, swing `0586`. Private `05C0` from 0, then `05BE` from 16. |
| ED III → ED II | Press A alone. Buffer from 94, start at 114–148 inclusive during the ED III swing. | Return `05BD` from 0 then `0586` from 12 through native `4:13`. |
| ED III completion | Native motion-completion service. | Recovery `05DF` starts at 148, then release native state. |
| ED III hit emissions | Swing clock crossings at 18 and 76. | Two physical hit slots, corresponding blade cues when a phial was consumed. |
| ED II step / ED III step | II opens at 120. III buffers from 80 and opens at 100. III recovery opens immediately. | Native B evaluator, local axe step. |
| ED III X | Late axe attack or slam depending on the command. R morphs. | Slam uses `05BD`, ready `0590` at 8 and strike `0585` from 24. Morph uses `05BD` and `056B` from 26. |
| Standard high output | X+A, including native cancel opportunity. | Native ED II lead-in `058C`, high-output `0580`. |
| High output from ED III | X+A while the III swing owns its matching table. | `058B` lead-in with blend 10, then `0580`. |
| High output from held/startup Y in axe | X+A during permitted sheathe window. | `05BF`, `058C` from 48, then `0580`. |
| Phial load follow-up | R+A, then A. Red or blue must still be active when the game accepts A. | `4:13` with `0577` then `0586` from 38. Outside the active gate the native ED I path is available. |

[ED III](../src/ed_chain.inc) moves through `native → opening → swing → recovery → native`. A valid return during the swing hands ED II back to the game's action setter.

- If a phial is loaded at entry, ED III spends one and sets `spent`. The second charged burst can rearm once. An empty swing still attacks physically. The trails and explosions depend on the phial spent.
- Losing the actor or Action clears the state that this move owns. At the end of a high-output attack the game checks the current tier and available phials. Full Valor prevents R from charging the normal red shield.
- A directional X cancel can select ordinary AED during an eligible high-output phase. Of 108 regional replay cases per title, 60 kept the request and started at clock 12 of the final 14-unit phase.

**Stun in Meadow.** The optional JPN hook at `0xC60AB8` raises base KO from 30 to 40 for qualifying local blue Impact Phial explosions of type 1 or 3 with native tier zero. It skips red Hybrid, elemental phials, SAED, unrelated actors and other subtypes. If every eligible explosion connects, ED I, ED II, ED III and AED contribute 40, 80, 80 and 120 base stun respectively. The game still applies hitzones, quest multipliers and stun decay.

In test.2 a recording showed `4:07` when the code expected only `4:13`. That sent A to high output. Reviewing JPN `0xCAA490` identified all three ED II entries. The fix checks the game's resolved A input and keeps X+A for high output. The [432 R2 loop tests per title](history.md#r2-regional-qualification) cover both phial families, zero to five phials and the edges of the command windows.

### Step movement and directional input

Sword steps use `050E–0510` and axe steps `055A–055C`, one motion per direction. A step costs 150 internal stamina units. The game handles movement and invulnerability. A sword step opens a GP at clock 0 and closes it before 20. An axe step has no GP. A second B press buffers from 36 and can start the next step from 40. Outside that window, during Valor buildup or in uncharged Hybrid, the usual game rules apply. The code also falls back to those rules if the motion data is invalid.

**Why an attack can miss without a block.** The game checks evasion first. In this replay, the motion and evasion timers started together. With Evasion +1 or higher, invulnerability lasted for the entire sword GP. An attack avoided that way cannot also trigger a block.

| Evasion | Timer | Sword GP after evasion ends |
| --- | ---: | --- |
| Down | 6 | [6,20) |
| None | 12 | [12,20) |
| +1 | 20 | None in this fixture |
| +2 | 24 | None in this fixture |
| +3 (MH4G-specific) | 36 | None in this fixture |

Evade Extender contributes 0 speed before projected clock 4, 6.6 forward or 6 lateral until 17, then 1 through the remaining step updates. Both forms use native movement, so real terrain can differ from a flat fixture.

### Why X can change after a Hybrid sidestep

The Hybrid sword step reads the original roundslash from JPN `0x0102ABD4` or USA/EUR `0x0104A1AC`.

| What happened during a left or right step | What X does |
| --- | --- |
| No block | X buffers from 10 and can start a roundslash from 20 through 44. It uses `4:4C`, clip `056B` from 8, blend 10, profile 13 and no phial. The forward guard is open at `[40,84)`. X+A has priority for shield thrust from 24 with `0578`. |
| Small or medium block | The `blocked` flag cancels the pending roundslash. A fresh X can start rising slash `4:47` with motion `0567` from 26. |
| Heavy recoil | The step ends. |

A new step clears the flag. A guard window or ring alone cannot set it. Forward steps, axe steps, full Valor and uncharged play keep their usual moves.

### Valor Sheathe and contact recovery

[valor_sheathe.inc](../src/valor_sheathe.inc) tracks `start`, `ready`, `hold`, `evade`, `landing`, `release`, `spent`, `settle`, `pant`, `rest` and `rise`. Standing or moving, press Y to start the same controller. It keeps the current weapon form. A tap can still catch a hit during the allowed release window. Holding drains stamina at a base rate of −3 per clock. Exhaustion leads to pant and rest.

The code checks direction, flags, hit type, weapon form and phase before normal guard and recoil handling. A qualifying contact starts the axe slide `0560` or sword slide `055F` with a four-clock blend. Chip damage is 30% rounded down, capped to leave at least one HP. The red-health value stays at or above the remaining HP. A type 2 contact gives **60 base Valor points** (12 while already blue, before the cap) and 10 Art points. Unsupported contacts follow the normal game rules.

| Local phase | Axe (form 0) | Sword (form 1) |
| --- | --- | --- |
| Ready | `05C3`, transition 40, tap release 52 | `05C5`, transition/tap release 62 |
| Hold | `05C4`, loop start 20 | `05C6`, loop start 38 |
| Slide | `0560`, 121 sampled positions | `055F`, 119 sampled positions |
| Tap/held exit | `05C2` and carry `05D8`. Contact closes at 28 on supported release. | `05CB`. Contact remains through inclusive clock 74 on ready/release. |

Steering during the slide and stopping with the stick centered use different motions. Late movement turns into ordinary walking. Protection against repeated hits lasts only for the specified interval. The controller temporarily changes a movement mask and resets the local drop velocity. It keeps normal separation between monsters and the hunter. Tests of slopes, drops and rare scenes remain limited.

| After Y | Sword | Axe |
| --- | --- | --- |
| X | `05CC` from 10 | `0585` from 10 |
| A | Charge from 40, then `05CD`. Strike samples at 17 and 37. | `05BC` before ED II |
| R | `0592` then `0583` at 28 | Separate morph route |

The attack direction comes from wrist motion relative to the chest. [Local tools](../tools/README.md) prepare the direction vectors. The original tests 60–100 recorded clip lengths, track pointers, attachments and cleanup for the ribbon and fading effects.

## Guard and presentation

The [shared action setter](../../../../shared/adapters/src/shared_action_setter.cpp) calls the gathering and item observers first. Valor can replace an eligible move. Remaining calls reach [Charge Blade GP](../../shared/README.md) before the game continues. The player clock and effect code each run through a single shared handler.

When a Valor sword step or Ripper Shield opens a GP, it reports the window once for that player. The V834 replay reached the sound request `0x101` and both expected draw requests. Check visible output and sound timing separately.

### What changes a guard?

- **Full Valor, blue.** Ordinary guards and GPs cost no sharpness. A qualifying GP gets a 10-point guard bonus. The game still calculates ordinary guard reductions. The extra bonus ends when the gauge runs out.
- **Recoil.** On a confirmed small or medium block, the sword step and eligible Valor morphs continue. The game charges stamina once and adds 4 sword charge points while `ExtraRoutes` is true, otherwise 3, subject to the usual adjustments and cap. Heavy recoil follows the original transition.
- **Morph timing.** The fast morph GP (`0583`) closes at 28. The ordinary morph (`0592`) checks its actual guard flags. While the gauge is filling, the added fast route stays off unless the independent GP option or an existing guard window permits it.
- **Hybrid.** Both morphs keep the game's recoil rules. Continuing a sword step after a block requires a red shield. The fast morph also checks the shared Fast GP switch. Ripper Shield checks its own window.

The code checks the guard return, group 5, substate 3 or 4 and the result byte. Without a successful guard flag the game continues normally.

| Guard armor | Blue medium from | Blue heavy from | Hybrid red medium from | Hybrid red heavy from |
| --- | ---: | ---: | ---: | ---: |
| None | 25 | 50 | 50 | 60 |
| +1 | 35 | 60 | 60 | 70 |
| +2 | 45 | 70 | 70 | 80 |

The table gives incoming guard power at which each recoil size begins. The tests used sufficient stamina, both red tiers and both phial families. The numbers do not measure HP loss. Evasion can prevent a hit from reaching the shield. Stamina exhaustion and live monster contacts need separate tests.

### Q18 directional SAED cancel compatibility

The [Q18 option](../../../../qol/src/q18_directional_control.inc) lets **Down + X** cancel SAED into AED on six recognized command rows. It changes how the game reads the stick direction. The usual timing and stick distance still apply.

At JPN `0xB0DE40`, Q18 checks the player, arguments `0xA38E/0xDC72`, the row address and shape (`4:46`, opcode `0x25`, key `0x1C`). A copied Valor table has a different address, so the game's Orientation setting still applies there. The high-output phase can also use an original table that passes the check. When comparing a failed input, record the style and which table the game used.

### Effects, sound and animation

Each step has its own sound schedule. The six schedules share W14 sound resources with the swing and phial effects. R2 accepted row and map-entry count pairs of 73/299, 76/302 and 78/304. The GP cue and shield spin have separate switches.

- **Missing limbs or axe.** The imported ED III motion still pointed to the old MHXX quaternion bases for codecs 11 and 12. Test.4 adjusted those pointers within the clip. The player confirmed the hunter and axe looked right.
- **Missing charged sound.** In test.6, native W14 cue `0x47` accompanied the particle request at clocks 18 and 76. The player confirmed the sound.

### Ripper Shield III

[UpdateSaw](../src/valor_shield_saw.inc) handles the guard, attacks and reload independently of the **Shield Spin Effect** switch. That switch changes the visible arcs. It also controls spin effects on SAED.

| Clock | What the code does |
| --- | --- |
| `[90,160)` | Opens the guard at 90 and closes it at 160. |
| 94, 104, 114, 124, 134, 144 | Issues up to six hitboxes. Skipped updates do not stack expired hits. No new hitbox is issued from 154 onward. |
| 180 | Reads the current sword energy and chooses the reload amount. |
| 216 | Uses the eligible energy and adds phials up to capacity. Yellow requests 3 or 5 with the capacity skill. Red requests 5 or 10. |
| 228–236 | Opens follow-ups for X, X+A, A or R according to the row. The matching rows have 40 units of input buffer. |

The contact check uses the local player, hit serial, shape and monster damage. The contact effect stays at the impact point and filters duplicates for up to eight targets per stroke. Heavy recoil or a change of player or action clears the effects, guard and commands that belong to the move.

In test.118 the wind followed the moving shield after emission ended. Test.119 added separate SAED effects for empty, impact and element phials. Offline tests compared timing and requests. Final brightness and on-screen appearance still need a display check.

### Absolute Evasion and Absolute Readiness

Meadow uses Arts test.2, which removed the extra ten-clock X buffer from test.1. The game decodes the input. At completion update 0 it evaluates commands before it applies the reward and restores the regular command table.

| X input around the end of Readiness | Recorded result |
| --- | --- |
| Press for one sample at 0 | Attack can start at +1 |
| Press at −1 and release by 0 | No attack |
| Hold from −1 through 0 | Attack can start at +1 |
| Start holding at 0 | Attack resolves at +2 |

The reward and redraw steps do not generate a new button press. Other weapons use the matched MHXX Guild Art windows. Unknown attack states stay unavailable. Ripper Shield remains exclusive to Charge Blade.

### Charge sound in Feedback

The player reported extra swings while holding A in ordinary and Hybrid play. Feedback test.1 removed two shared motion events. Test.4 temporarily linked sound to the glow switch. Test.5 restored the regional hold behavior and the game's own charge cue with the glow both on and off. Test.7 keeps that fix.

A JPN recording placed native cue 72 near clock 14 of the intro, correcting the earlier estimate of 28. The separate GP cue uses request 257 (`0x101`) once per recognized opening. Replays checked the requests. Sound balance and performance on hardware still need testing.

## Source evidence references

These paths identify the source owner's records relative to the historical Valor project, in addition to the repository sources linked above. Game data, recordings and private output files are locally supplied inputs.

- `reports/valor_action_audit.md`, `reports/valor_step_reference.md`, `reports/valor_test23_offline_review.md`, `reports/valor_test24_full_port_audit.md`
- `reports/valor_test60_sheathe_deformation.md`, `reports/valor_test79_qol118_merge.md`, `reports/valor_test98_parity.md`, `reports/valor_test104_guard.md`
- `reports/valor_test113_review.md`, `reports/valor_test117_review.md`, `reports/valor_test119_review.md`, `reports/valor_test119_saed.md`
- `regional3gx/R2/DEVELOPMENT.md`, `regional3gx/R2/TESTS.md`, `releases/Regional-R2-Modernized-v1.3/README.md`
- `work/ArtClock127/notes.md`, `reports/feedback127-test5/README.md`, `reports/feedback127-test7/README.md`, `current_state.md`
