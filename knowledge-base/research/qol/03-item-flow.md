# Item combination, Wystones and moving items (Q10, Q11, Q15)

## Q10 combination probability

The original cheat's skill-query patch located the native family but changed a skill contribution. At JPN 0x0062B678 a selector-0xD4 query contributes +45 to a recipe rate. The preferred boundary was the actual effective-rate function at 0x0062B4E8, whose signed result is clamped to 0–100. It has a native transaction caller at 0x0062AF90 and a tail-call wrapper at 0x0062B3AC used by the UI route through 0x0057FBD0. The production implementation changes the two consumer results, preserving unrelated random rolls and eligibility. (QS029, QS030)

The real transaction starts at 0x0062AF3C. The two caller modes have return addresses 0x005D7648 and 0x005D7674. The native remainder at the outcome comparison 0x0062B05C is 0–99. At rate 100 every eligible native roll succeeds, and native debit, result selection, output quantity and result messages still execute. At 0x0062AFBC the original branch assigns 100 when the corresponding discovery bit is clear. The plugin checks alignment and allows 255 eight-byte positions from 0x00F0BEE2. The [native tables](../recipes/lookup.md) contain 168 rows. The [six linked checks](../recipes/rates.md) distinguish this wider guard from actual recipe membership. Its display callback at 0x0057FBD4 accepts source values up to 3 in r8. Its actual callback at 0x0062AF94 accepts the two verified mode/caller pairs from the saved stack at native SP+0x34. Each only changes an accepted rate of 100 or less. (QS029, QS030)

A cheat-off read-only JPN sample showed Hot Drink recipe 024 at 90% in the hunter room Item Box combination list. The native table at 0x00F0BE96 begins 95, 90, 75, 65, 55, 100, 85. Unique matching output-item data at 0x00F0BF72 supports the recipe/rate-index relationship. The sample never executed a combination and its stopped registers were debug stub context. Its dynamic recipe and mode mapping were unconfirmed. Later gameplay records confirmed menu paths, normal ingredient debits and the usual Pellet Lv3 output. The two archived native mode values should not be assigned arbitrary menu names from static code alone. (QS001, QS031)

## Q11 Wystone: Drive

For a missing or lingering icon, compare the [running slot count and child states](../weapon_hud/stones.md) with the [two HUD timers](../battle_hud/limits.md). The stored item duration and the time left on a panel highlight have separate consumers.

Start with the [shared level and two quest slots](../wystone_init/setup.md). Follow the [reset order](../wystone_init/reset.md), [status bit updates](../wystone_init/status.md) and [display fractions](../wystone_init/display.md). The [activation cue](../wystone_init/request.md) can fail its area or owner test independently of the effect. A [joined replay](../cue_events/dispatch.md) carries the pending row into the sound service.

Native activation and reuse cooldown are separate phases. The game calls activation at JPN 0x00B25850 and chooses the Drive slot according to the use ID. IDs 0x04D8 and 0x0718 select type 4. Type 5 has a separate use ID 0x06BD and separate behavior. The Q11 research matched native debug labels and two independent work arrays, with the work object loaded from player +0xA29C. (QS032, QS033)

| Field | Slot 0 | Slot 1 | Width |
| --- | --- | --- | --- |
| mAntiVirusType | +0x2C0 | +0x2C2 | u16 |
| mAntiVirusLevel | +0x2C4 | +0x2C6 | u16 |
| mAntiVirusTimer | +0x2C8 | +0x2CC | f32 |
| mAntiVirusCoolTimer | +0x2D0 | +0x2D4 | f32 |

Stock type-4 duration is 3,900 units and cooldown is 7,800. The finite mod duration is 18,000 units (300 seconds at 60 units per second). The original type-specific activation literal is used at 0x00B259A0 and the matching denominator for the HUD is returned at 0x00B2DD3C. Its HUD caller at return address 0x00B88E94 saves the player at original SP+0x8C. The mod records one extended work identity per slot and applies immediate reuse only on the corresponding natural expiry at 0x00B012A8. Turning the switch on before use is necessary for the extended session.

The adapter writes the replacement value into the saved s0 slot with integer and VFP status preservation. It accepts only the local player/work, slot 0 or 1, and levels 1 or 2. The separate type-5 branch and other Wystones remain native. The old cheat periodically refreshed the timer and also wrote 128 to a neighboring field, whose exact semantic purpose remained unqualified. Neither behavior forms part of Q11. (QS032, QS033)

The native duration research replayed 36 activation/HUD/cooldown cases, 20 wrong-type cases, 48 active-slot getter cases and four decrement/expiry cases. The linked combat gate involved work +0x1F8 and a type-specific active-slot query. Weapon-specific physical hit behavior was outside that experiment. The JPN 0.2.0 normal-speed Azahar test confirmed a five-minute Drive and immediate reuse, with Element Lv2 retaining its normal cooldown. The later regional checks are offline. (QS001, QS032)

## Q15 item classification and native settlement

The moving-item project began by tracing native actions, item identities, use settlement and body movement. The source's JPN item selector has native entry at 0x00B11084 and checks item usability through 0x00B262E0. Eligible drinks, small foods and tested powders can reach group-0 action 0x55 and clip 0x0206. Meat uses action 0x56 and native clip family 0x0210. Other paths such as deodorant, Flash Bomb, alternate 0x6D and the Energy Drink escape from drowsiness retain stock behavior. Q15 uses both item identity and the admitted action. (QS003, QS039)

The active hunter root is 0x0106C3F4 in JPN, with body and work pointers at +0xE30 and +0xA29C. The later Valor implementation recognizes all equipment categories 7–20 using the actor vtable and body +0x1C0. Earlier Modernized source used one known actor class. The maintainer distinguishes actual weapon categories from unrecognized actors, armed states and nonlocal actors. The selected item ID is work +0x586, index +0x584, and inventory rows begin at body +0x236 with a four-byte item/count layout. The normal pouch index is 8–39. Body +0x372 holds the action; the movement rate is +0x39C. A local actor check covers player, body and work before each use. (QS039, QS040, QS082)

The action update callback at 0x00B4084C keeps the stock item admission. Commit calls the native settlement at 0x00B21364 once. Speed Eating +2 and Gourmand had a native 1.7× rate in the measured prototype, while Speed Eating +1 and Slow Eating left the tested drinks at 1.0×. Slow Eating's special meat behavior remains stock. Consumption, Free Meal and HP formula revisions pass through their native routes. Collision, ground checks and turning use native routines. The rolling path tests the native B logical command, input permission and stamina admission, turns by the native heading helper at 0x00B25EAC and enters action 6 via the shared setter 0x00B05488.

The later Valor source uses 60 Hz game clocks and these mod-owned timing policies for eligible use families. An earlier prototype had a different provisional timing and first-sip dose. (QS003, QS039)

| Use family | Motion | Commit | Recovery endpoint | End |
| --- | --- | ---: | ---: | ---: |
| Potion and First-aid Med | 0x0206 | 50 | 202 | 210 |
| Mega Potion and First-aid Med+ | 0x0206 | 60 | 242 | 252 |
| Other eligible drinks | 0x0206 | 52 | 52 | 84 |
| Quick food | 0x0206 | 60 | 60 | 96 |
| Meat | 0x0210 | 110 | 110 | 150 |
| Powder | 0x0211 | 64 | 64 | 98 |

For progressive items the stock HP amount is split at the native call from the accepted settlement path into a first portion and a pending remainder. Ordinary and supply Potion use 3/5 in the current source. Mega Potion and First-aid Med+ use 3/10. The rest is delivered through the native heal helper at 0x00B5418C, using a time fraction and already-delivered count. The original nominal totals were 30 and 50 HP. Native skill scaling and maximum HP cap determine the actual effective gain. HP reads use signed halfwords at body +0x34C and +0x34E. Before commit an interruption cancels consumption and recovery. Later interruption preserves the applied HP and discards the pending amount.

The initial motion work tested normal, moving and accelerated cases offline. Prototype replays crossed 23 item-route controls, 12 liquid settlements, 108 timed cases, 24 interruptions, 24 Free Meal rolls, 60 admission guards and two drowsy Energy Drink cases. The moving pose evolved from an awkward native animation overlay to a bounded gait mask. Walking uses the native step at 0x00B13750 with movement and terrain checks at 0x00B273CC, stick query at 0x00B2ABC8 and short-ledge permission. Test.9/10 distinguished short descent, gait restart and landing. Actual collision and terrain behavior depend on the game scene.

## Recovery preview and particle ownership

The native HP HUD update at 0x00B6944C is the reference for displayed current and recoverable HP. Q15 adds a display-owned projected span. The pending dose is published separately from the real HP. Source code binds the green current-HP node at HUD root 0x010647A0 +0x290 and its layout at +0x28C; it verifies the expected layout, node, player and current width before acknowledging completion. The native red natural-regeneration endpoint was identified separately. (QS003, QS039, QS082)

The effect route evolved through repeated live reports and offline tests. Individual early experiments adjusted opening rings, ribbons, star placement, alpha, camera-facing geometry and material layers. Native resource admission alone did not prove any layer was visible. Candidate test.30's 40 recovery particle design was accepted on screen in JPN; 1.1.9 used an additional test.31 optimization with no new frame-time or final appearance measurement. (QS040)

Later integrated Q15 first-sip test.1 expanded supported actor classes and introduced a new opening layer. The stale Japanese archive signature hid the Mod menu in the first tests; START test.3 repaired it offline. A read-only Japanese integrated test.3 sample showed Max Potion HP 64→150 and First-aid Med+ 112→127→150. The user saw continuing green points but no first-sip opening. CPU-side generators had children with advancing mesh indices. That observation did not establish final draw submission or appearance. The previous revision's decision to mute the stock colored recovery owner merely because a custom generator initialized was premature. (QS003, QS040)

Recovery test.4 restored the stock owner alongside the custom layers and allowed openings on first-sip top-offs. Projection and indexed CPU-side packet results improved. The visible opening remained unresolved at that specific revision. The later test.10 integrated a one-shot opening with sustained surrounding white stars and a HUD-completion-driven stop. The player confirmed continuous effects and moving item use with three weapons. These are user observations of test.10. (QS040, QS082)

The maintained test.10-opt evidence retains that behavior. A progressive first use selects variant 0x120, a resumed white strip uses 0x20, and instant items use the earlier 0xC0/0x40 selections. The native effect owner is guarded by manager/object identity, serial and scheduler membership. Row 13 is the sustained strip, rows 16–21 are one-time opening layers. The green pane can lag the actual final heal, so a final HP write arms an acknowledgement from the local native HUD. Once that pane catches up, the subsequent player update closes the sustained field while independent opening layers finish naturally. At full health from the start, the field remains through stow; an absent valid HUD also falls back to action end. Rolls retire the owned effect immediately.

Test.10-opt reduces repeated clean-preview lookups and retires already hidden fields at a safe lifetime boundary. In the offline ordinary Potion 149/150 scenario, HP capped at clock 50, the modeled green pane caught up at 52, the white-star gate closed at 53, and ownership retired at 110 rather than the 158-clock earlier policy. The opening rows had completed by clock 50 with a ten-clock margin. All 37 resource members matched test.10. Replays checked 56 weapon states, 177 item uses and 222 hook lifecycles per region along with 12 localized layouts. This documents CPU-side replay, not a new screen or physical-hardware measurement. (QS082)

## Three-region follow-up

QF146 describes the permission used here. The native initializer also resets the command state on each call. See [the movement study](../movement/travel.md) for MVF003, [the floor controls](../movement/floor.md) for the short-drop comparison and [the linked tests](../movement/settlement.md) for dose and effect ownership.
