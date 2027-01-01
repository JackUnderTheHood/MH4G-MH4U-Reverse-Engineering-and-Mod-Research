# Steps, guard reaction and Valor Sheathe

## 1. Step command and motion lifecycle

The original MHXX W14 Valor archive contains 128 step command rows in 44 tables. Neutral, left and right common actions use `1:11B/11C/11D`. Condition 124 requires active Valor and at least 150 native stamina units. The original common dispatcher `0x002E8C78` invokes W14 virtual offset `+0x7AC`, bound through the native import to CRO `+0x4358`. The sword predicate at virtual `+0x350` and follow-up selector at `+0x64C` participate in the step's setup. Sword uses motions `050E/050F/0510` with 59 source positions and blend 4. Axe uses `055A/055B/055C` with 57 positions and blend 10. Both forms start at zero. (VS001)

The source sword controller calls the helper at CRO `+0x6468`, sets its guard at clock 0, requests cue `0x0F` on the opening edge and clears the window when clock reaches 20. Axe has no corresponding GP. The source replay used runtime relocations, controlled actor and effect sinks, checked all six motions, and observed both opening and retirement. The target prototype used native guard flag `0x10`, directional admission at `0x00B54EE0`, and the three clips in both forms. Its frontal guard was accepted at 0 and 19.875 and rejected at 20, while the rear and axe controls were rejected throughout. (VS001)

The later integrated code retains a separate session for motion, direction, facing, form and confirmed block history. Source post-step tables allow a repeat at 40 with buffer beginning at 36. Sword X reaches rising slash, X+A reaches shield thrust, and axe X/A reach distinct no-debit or normal ED I entries. Source `05B3` was missing from the test.9 axe entries. Later adoption of `05B3(20) → 0588(40)` preserved the two blend alternatives and their phial policy. (VS002, VS005, VS018)

## 2. Re-evaluating the initial step skill model

The test.117 comparison discovered that early animation fixtures had omitted a native shared invulnerability service. Older linked steps started with timer zero even with Evasion +2, and Extender made no difference. A previous-clock read also left the sword GP open through 22 under two-clock advancement. The corrected source trace at `0x34440C` follows the virtual call at `0x3444B8` into `0x3244B0` with mode zero; the selected armor timer is stored by `0x324634` at MHXX player `+0x2790`. Target JPN native `0x00B20C10(player, 0)` initializes this once after motion admission. Current-clock GP retirement occurs at 20. (VS007)

| Equipment contribution | Timer | Remaining sword GP after timer |
| --- | ---: | --- |
| Evasion Down | 6 | [6,20) |
| Evasion none | 12 | [12,20) |
| Evasion +1 | 20 | No open interval |
| Evasion +2 | 24 | No open interval |
| Evasion +3 in MH4G | 36 | No open interval |

In the sampled native hit order, evasion rejects a normal packet first. It is therefore possible to display a sword guard opening while all ordinary packets in that window are avoided. The table assumes aligned clocks without another immunity, hitstop or special attack. The guard can participate when a packet reaches the downstream guard filter.

The Evade Extender source path at `0x344620` samples projected time through `0x262DBC`, `0xA5E4F4` and `0xA5F4AC`. Target gear lookup is `0x00B2CC44`; native movement helpers are `0x00B13750` and `0x00B13688`. Extra speed is zero up to clock 4, 6.6 forward or 6 lateral before 17, and 1 afterwards for the remainder of the step. Paired skill/no-skill runs kept form, heading and clock progression fixed. For two-clock updates, additional travel was 134.4 forward and 126 lateral for sword; 132.4 forward and 124 lateral for axe. Across 288 comparisons and 10,332 paired samples, maximum component difference was 0.0003052 local units. Obstacles and collision were controlled out. (VS007)

## 3. Guard and morph reaction

The target native guard pipeline includes directional admission `0x00B54EE0`, impact handling `0x00B2804C`, and grading `0x00B0E5B0`. The custom checks use `0x00CAC540` at the fast-morph decision, `0x00B280E0` for guard strength, and `0x00B01DA0` for sharpness debit. The guard-flag word is `weapon+0xF0`. Fast morph `0583` closes its eligible guard interval at 28. Ordinary sword-to-axe morph `0592` uses its existing native opening flag; the active route can transfer to the fast clip at 28. Full Valor blue supplies a ten-point GP guard reduction, and blue ordinary/GP guards retain sharpness. Hybrid keeps native shield-dependent strength and separate Fast GP setting. (VS006, VS007, VS016, VS032)

An experiment in test.97 allowed fast morphs to survive every reaction. Test.104 overturned this approach by comparing equal incoming power and final reaction in both games. A historical live record supplied power 41 for an ordinary morph which continued with stamina cost 200, and a standing guard with cost 360. That observation motivated a controlled reaction fixture rather than classifying by raw power alone. The fixture modeled frontal type 2, damage 20 and active Valor at clock 26, and used the native source paths `0x00A6B718`/`0x0031D9A8` and target paths `0x00B2804C`/`0x00B0E5B0`/`0x00B013B0`. (VS006)

| Incoming power, no extra Guard | Effective score after blue GP | Reaction and stamina |
| --- | ---: | --- |
| 15 or 24 | 5 or 14 | Small, 150 |
| 25, 40, 41, 49 | 15, 30, 31, 39 | Medium, 200 |
| 50 or 71 | 40 or 61 | Heavy, 360 |

The 108 matched rows tested native fast and ordinary variant pairs (`0B/1C`, `06/1B`), both Y-to-morph routes (`71/76`), two phial types and added armor. Small and medium native result 3 or 4 preserves the morph and receives the modeled sword charge through the normal debit helper. Result 5 returns to native recoil (`0x50500`, `05D4`) and performs no early custom credit. Compared with the old test.103 parent, eight rows changed. In a heavy result stamina moved from 750 to 390 after native entry. The hit record was injected at the guard boundary, so neither animation appearance nor completed collision was measured. (VS006)

Test.117 also compared step recoil thresholds. The native red Hybrid threshold is intentionally stronger: without Guard, medium starts at power 50 and heavy 60. For full blue and MHXX, thresholds are 25 and 50. Guard +1 raises both thresholds by ten; Guard +2 by twenty. Recoil checks covered 441 scenarios, 630 modeled contacts and 189 two-contact sequences. The source retained 45 steps and sent 18 to heavy recoil; later target validation tracked 270 X continuations and 108 heavy interruptions across its expanded styles and phial controls. (VS007)

## 4. Hybrid lateral follow-up correction

R2 adds the ordinary MH4G sidestep roundslash specifically after a clean sideways sword step during native red shield. The original eleven-halfword row came from JPN `0x0102ABD4`, USA and EUR `0x0104A1AC`, fourth row of each independently checked table. A generated variant changes the ordinary X row in two matching side tables. Source MHXX side tables 94/95 retain the rising slash and shield thrust. Full Valor and a forward step still use their corresponding prior branches. (VS014)

For the clean Hybrid side step, X buffers from 10 and commits 20–44 inclusive, selecting native `4:4C`, motion `056B` from 8, blend 10, profile 13 and no debit. Its late forward GP is [40,84). X+A has priority and opens at 24. If a completed small/medium guard occurs during the step, the pending finisher row is invalidated; fresh X may enter normal rising slash `4:47` from 26. Heavy recoil ends the step. Merely opening the GP cannot set the blocked state, and repeating a step resets it. The per-region replay ran 180 cases including 42 guard results, plus 464 controller sequences in four layouts. The manual R2 card has pending columns for all three titles. (VS014, VS015)

## 5. Valor Sheathe and contact evasion

Original sheathe common `1:114/121` reaches W14 virtual `+0x7A0`, bound at CRO `+0x3E64`. It chooses an axe or sword preparation motion and the matching hold, exit, contact or attack table. During test.9, held Y reached stationary native `0503` because those controller motions were missing. The target eventually added `05C3` (axe) and `05C5` (sword) preparation, `05C4/05C6` hold and `0560/055F` contact slide. Their hold transitions use clocks 40 and 62 respectively. Axe hold loops from 20; sword from 38. The captured test.24 exit discrepancy was that positive-stamina release skipped the source axe `05C2` and sword-specific exit, going directly to `0503`. A later dedicated release controller uses compatible target motions. (VS002, VS005, VS019)

The sheathe contact path applies direction, flags, hit kind and controller phase before processing the normal guard. A qualifying contact retains weapon form and slides using the relevant authored motion. Modeled damage is 30 percent, truncate, leave at least one HP, and preserve the recoverable health endpoint. Type-2 contact earns 60 base Valor points (12 while already active) and 10 Art points. Held stance consumes 3 stamina units per clock before native skill adjustment; zero stamina admits a pant/rest/rise path. (VS005, VS019, VS032)

Repeated contacts, early neutral release, forward/rear rejection, low HP, owner loss and stop-current-motion were supplied as synthetic controls. Source slide peaks occur at 70 and 79; the old target motion replay sampled all 119 sword and 121 axe positions with maximum local discrepancies 1.087 and 1.022. The historical early directional exit used `0003` rather than source `00AA`. Source-only motion flags 3 and 13, three exhaustion sound positions and precise native input lock remained open in test.24. Later steering and effect ownership work reduced specific discrepancies, with collision-dependent world travel still outside isolated replay. (VS005, VS019, VS032)
