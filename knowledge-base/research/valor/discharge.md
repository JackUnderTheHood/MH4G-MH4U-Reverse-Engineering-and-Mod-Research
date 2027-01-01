# Discharge, charged shield and hit records

## 1. Identifying the native branches

Early ED III development treated native ED II action `4:13` as the only entry. The test.2 action observation recorded variant `4:07` during the same `0586` swing and explained the failing A chain. Examination of the native JPN update at `0x00CAA490` identified `4:07`, `4:13` and `4:1D` as three variants. Test.3 accepted the appropriate A gesture for all three. This is an example of retaining the action's variant until its native handler and motion jointly establish its identity. (VS016, VS031)

MHXX tables 10 and 11 accept `10:85` from 116 to 140, with pre-input 96. Tables 107 and 108 accept the reverse `10:87` from 114 to 148, buffering from 94. The port enters private `05C0`, transfers to swing `05BE` from 16, and plays `05DF` from 148 when the swing finishes without a selected continuation. The reverse transition uses `05BD` then native `0586` from 12. There is a single debit at ED III entry if stock is positive. A separate captured-spend flag selects the charged table and supports the second burst once. This distinction persists when the last phial has been spent. (VS001, VS005, VS016)

At swing clock 35 the MHXX empty branch table 107 admits an automatic reaction for result codes 0, 1 and 5, but rejects result 2 and a missing hit. Its requested motion is `05DE`. Source loaded-entry table 108 rejects all five controls. Test.24 omitted this row from both private ED III variants; the empty branch was subsequently distinguished from the charged one using the entry spend. A later linked replay covered 120 discharge reaction cases. (VS005, VS009, VS018)

Two particular native ED II entry variants were also identified. After phial loading, `10:86` buffers at 46 and enters 56–72, with `0577(0)` then `0586(38)`. After ED III, `10:87` returns to the same swing from clock 12. The source registers the first hit at 48 and second at 80 in both routes. The prior target hit at 46 was corrected in test.89; the physical hit remains active 12 units on the first and 14 on the second in the source comparison. The correction was proved at one- and two-unit updates with empty, last-phial and loaded cases. (VS005, VS008)

## 2. Hit data and damage interpretation

MH4G JPN's W14 physical profile table at `0x0102ACE0` has 34 records of 40 bytes. Registration at `0x00B55DBC` resolves the selected profile. An interior publication instruction at `0x00B58E30` reads the halfword at profile `+4` and writes hit `+0x38`. W14's modifier callback at `0x00CA7DBC` applies the native shield contribution. The static comparison verified 5,341 indexed MH4G instructions across eight containing functions. The original MHXX W14 table has 80 records at 56-byte stride. In that game, `0x00323A00`, `0x0031A598` and `0x002FFE00` resolve the hit descriptors, and `0x0099C1B4` publishes the physical value at the corresponding hit offset. The inspected native functions matched 363 words from the full main listing. (VS003)

The project preserves native MH4G base values for shared attacks and uses source-derived ED III physical values for the private attack. Key reviewed profiles below illustrate the effect of that rule. Each value is a raw physical motion coefficient at publication. Final displayed damage depends on hit selection, sharpness, hitzones, quest values and other native processing.

| Attack | MHXX physical base | MH4G physical base | Actual project policy |
| --- | --- | --- | --- |
| Axe slam | 33 | 40 | 40 |
| ED I ordinary | 20 | 26 | 26 |
| ED I no-debit action | 18 | 20 | 20 |
| ED II two hits | 20, 45 | 18, 80 | 18, 80 |
| ED III two hits | 15, 70 | Private move | 15, 70 |
| AED loaded | 75 (70 in blue-specific source profile) | 90 | 90 |
| AED empty | 42 | 50 | 50 |
| SAED loaded | 25, 90 (25, 80 in blue-specific source profiles) | 25, 99 | 25, 99 |
| SAED empty | 20, 60 (20, 55 in blue-specific source profiles) | 20, 90 | 20, 90 |

The empty inventory is a state input. The no-debit ED I action is a distinct selector. Treating every depleted inventory as the latter would select the wrong physical row. ED II uses the first slot again for its second hit, so each registration must independently pass the weapon's physical modifier rule. The original profile audit retains unresolved MH4G shared-player profiles `01`, `02`, `04` (22, 19, 21 respectively); their code paths `0x00B25388`, `0x00B45634`, and `0x00B334F4`/`0x00B337BC` do not establish a Valor action match. (VS003)

Test.89 isolated an SAED reach difference in the first physical hit. Source loaded and empty variants choose HTS group 11, with the terminal axe-axis endpoint 320 local units. Native MH4G first-hit group 1 uses 270. At `0x00B58A60` the game consumes the hit's shape pointer. The project assigns the already converted group 11 only for that first hit. The fixture verified the registered pointer and kept the original target first-hit window (40–48), values and phial family. It cannot demonstrate the reach of the animated model in a collision with a live monster. (VS008)

## 3. High output and shield state

Test.23 exposed a wrong policy at three high-output exits. Source MHXX controller CRO `+0x6EA4` interprets blue tier 3 at terminal selection. Loaded/empty ordinary and ED III routes choose source `10:3B/3C`; sheathe chooses `10:83/82`. The target reached native AED `4:2E/2D` in all twelve modeled blue cases because the interior selector at `0x00CAC594` still read native shield tier zero. Red control cases selected SAED. The repair uses current effective blue at the selection boundary. A blue state that changes during the lead-in affects the terminal result. (VS004, VS005)

Motion evidence from the same tests separated the ordinary ED II lead-in `058C(0) → 0580(0)`, ED III lead-in `058B(0)` with blend 10, and sheathe lead-in `05BF(0) → 058C(48) → 0580(0)`. Test.24 still had a zero root curve in `05BF`; the original endpoint included local X −18.938 and Z 103.438. A previous mistaken source-token conversion was corrected by the audit: decimal 5138 resolves ordinary AED to `058A`, with a hit beginning at 60 for 12 clocks. Both tested games use `057D` for SAED. (VS004, VS005)

In actual Valor buildup and active blue the custom state suppresses native red. The native body tier is held at zero and the timer cleared. The plugin supplies effective tier 3 when required by a supported charged route. The Hybrid mode instead reads positive native shield timer at `weapon+0x60` and signed tier at `body+0x36E` (tiers 3 and 4); the damage and recoil rules remain under the native shield state. Current port sources maintain separate owner/epoch and gauge state. (VS016, VS017, VS032)

An early test selected the MH4G red physical multiplier of 1.20 for blue, and the early numerical example therefore gave ED II 21 + 96 and ED III 18 + 84. The later checkout rule documents 1.15 in the Meadow implementation. These values belong to different build stages; the early 1.20 must not be treated as an observation of the later branch. Guard purpose and hit strength have separate rules. (VS003, VS005, VS032)

## 4. Hit-origin accounting and gauge lifecycle

Positive local, qualified hits advance gauge through the native damage event callback site `0x00BD1ADC`, with action/power processing at `0x00B55E08`, `0x00CA7E54` and `0x00CA7F0C` in reviewed JPN code. Scope is the local operator's feature. The gauge saturates at 1,000; active gains scale to 20 percent with minimum one for a positive result. Accepted gain arms 60 units of decay time, advanced at the 0.7 rate, with 15 points deducted on expiry. Actor, mode and epoch bind this private state. A confirmed HP loss and native hit identity are distinguished from audiovisual events. (VS017, VS032)

Test.23's held-Y AED control illustrates lost origin. It entered the lead-in with cancel action `0x29`, but native terminal action replacement cleared this token before the modeled positive hit. The target awarded ordinary AED 45 points, where source sheathe-specific empty and loaded HDP rows yielded 200 and 280. Carrying the original route into the terminal selection resolves this bookkeeping. The source sheathe SAED credit similarly differs between its two loaded or empty hits. A zero-damage event was rejected. (VS004, VS005)

The test.24 source gauge also has a specific decay freeze when `player+0x2188` bit `0x20000` is set. With charge 500, counter 1 and a two-unit update, the set-bit control remained at 500 while the cleared control and target became 485. No target gameplay condition was established. The pause rule remains unresolved in this historical comparison. (VS005)

A later optional impact-specific correction applies base stun 40 when the active blue local hunter submits qualifying Impact Phial hit types 1 or 3 with native tier zero and raw base 30. The corrected storage is a byte at hit `+0x272`. It retains other bytes and skips elemental, SAED, Hybrid and unmatched actors. The computed attack totals are 40, 80, 80 and 120 for ED I, II, III and ordinary AED if all eligible explosions land. The pre-hit replay supports the base contribution, with live buildup still dependent on native monster factors. (VS013, VS032)
