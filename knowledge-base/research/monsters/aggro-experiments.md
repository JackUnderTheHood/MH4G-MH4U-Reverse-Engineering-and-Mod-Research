# Large-monster interaction experiments and independent Duel policies

## Establishing a usable target intervention

The August 2026 research began with two active large monsters. Substitution of an apparent target pointer at O+0x1B60 was reversible and retained a peer object, but gameplay continuation stopped in a synchronization wrapper. A fresh no-write control produced an adjacent synchronization stop, removing the stop as persuasive evidence that the target substitution caused a crash. The original field never became a proven persistent hostility pointer. The later corrected O+0x1AC8 probe established ordered outgoing collision-participant identity through a controlled HP reduction, supplying a possible peer-hit trigger. (IS018, IS019)

The first important positive behavioral sample used a persistent Type3 substitution at the normalizer's writeback site 0x00908F30 in a Gravios pair. Black Gravios visibly charged White Gravios, which lost 14 HP; Black also lost 24 while the other actor was attacking nearby. The hunter made no attacks. This established scoped behavioral feasibility for persistent intervention. It did not provide exact per-action attribution for both losses. (IS020)

The next samples showed that target fields and visible actions need separate validation. In the fixed Rathalos/Rathian reverse-direction test, Rathalos's selector0 resolved Rathian, the cached peer geometry exactly matched her position, and several eligible writebacks retained that state. The operator saw roughly three newly started Rathalos attacks aimed at the hunter. This rejects a universal attack-target policy based solely on normalized selector0 Type3, even within the shared 0x00E45620 table family.

For Najarala, a diagnostic at 0x0074E2AC copied counterpart geometry into both selected vectors. A first compiled build was rejected by the paused instruction audit before gameplay due to incorrect immediate encoding. The corrected build reached all 64 eligible decisions, but the operator saw a hunter-directed attack and the cached vectors returned to the hunter. The same attack struck Rathian as collateral for 38 HP. This proves a native contact can hurt another monster without peer-directed attack selection. (IS024, IS026)

An early central-author substitution at 0x00938DC4 through 0x009003F4 later produced one Najarala Type3/index1 target and a visually observed turn toward Rathian. After three accepts, Rathian had Type3/index0 and Najarala had returned to Type1. The vectors matched the corresponding current actor. This moves the problem from capability to persistence and competing authors in that pair. The historical 0x00935540 Type3 native-author entry was not called in the specific sampled alert/attack/departure window. (IS028)

## Retaliation prototypes and policy corrections

The initial mod rules attempted to use a real peer hit to arm the victim and intervene at the descriptor writeback. The historical test used the bounded callback site 0x009364D8 and target writeback 0x00908F30 for this policy.

| Prototype | Evidence and result |
| --- | --- |
| RTR1 | Fixed Gravios pair passed both directions, overlapping retaliation and independent expiry. At zero budget a direction became transparent and native Type1 restored hunter behavior. |
| RTR3 | Active reciprocal hits continually refreshed both budgets to eight in the arena. A disengagement window could not reliably finish while the pair remained together. Its production refresh policy was rejected despite a working core mechanism. |
| RTR4C | Pair-wide ownership prevented active refresh and reverse-arm. Eight eligible writebacks exhausted the budget and began cooldown atomically. Real peer hits were ignored during cooldown, hunter behavior recovered, and a later hit rearmed after expiry. Two cycles passed for the tested pair. |
| RTR4E | Added ecological partner exclusion. Standard Seltas and Seltas Queen produced bilateral HP loss and outgoing references but no retaliation state. Related raw family combinations were exercised in an offline helper. |

RTR4C measured around 59 callbacks per second per slot. A 7,200-combined-callback cooldown was approximately 60.1–60.8 seconds in that experiment. Manual timing and fixed-pair cadence bound the finding. Callback counts do not establish a general native clock. The fixed tests do not admit every species, multi-area transitions, quest restart, capture, continuous replacement or physical hardware. Each installed experiment had retained guarded restoration evidence in the stated scenario. (IS021–IS025)

## Warning, roar and short acquisition

A clean native Najarala progression was sampled from blue idle through alert and visible roar completion. S+0x330 grew from zero to near 0x4E20 around roar start and remained high after the roar. The byte/word views at +0x34C and other state fields changed around the visual transition. Near-threshold values after the transition alone were insufficient to prove the exact crossing instant.

Fast-alert TFA1 combined reciprocal native-author substitutions with a one-shot seed to 0x4D00 for each selected +0x330 accumulator. Native acquisition, threshold and roar scheduling then progressed. The operator saw an independent turn toward the counterpart, matching peer geometry, both native roars and subsequent reciprocal attacks in the fixed Najarala/Rathian test. Start-of-bout policies based on roar completion needed distinct per-owner latches. A single post-roar value could occur for other reasons and neither first alert nor one accepted author event established both participants had completed their roars. (IS031, IS032)

The August fixed-pair auto-departure candidate combined reciprocal selection, 7,168 qualified callbacks and peer-attributed HP scoring with request holds. It gained a final decision latch so a loser request could be issued after restoring the observer rather than racing a manual pause. Offline builder and audit passed; no installation or runtime acceptance accompanied this candidate. (IS033)

## Independent Modernized Duel T1

December's T1 private JPN test derivative built the policy inside an existing 3GX Shared Adapter and kept its previous native entry dependencies intact. Six new sites were qualified in the historical offline build, increasing the inherited inventory by six. The historical mod was OFF by default, guard-checked every attachment and used a fixed Najarala/Rathian scenario with dynamic roster validation.

It used early and auto author call sites 0x00938DC4 and 0x009168B0, native update 0x009364D8, raw HP store 0x00925148 and two species-specific calls to the residence helper. The clock began after both acquisition latches, counted 7,168 combined updates and deferred only the bounded positive-parameter residence predicate. Its loser rule used decreasing raw HP associated with the counterpart's outgoing reference, preventing additional writes to NPC HP. Area 5 admitted one predefined legal request per loser and ties released without a request.

The source documents repeatable build, shared module ownership, linked ARM replays with synthetic actors and four archived zone-state blocks, plus startup/refusal/menu cases. These are offline T1 evidence. Original actor movement, real score attribution and actual installed plugin gameplay remained manual checks. (IS034)

## Independent Duel T2

T2 replaced the fixed-pair selection with all 32 native slots, requiring exactly two supported active large actors in one stable room. Identity includes allocation, owner, state, slot, key and species. A third arrival does not become an arbitrary second opponent, and replacement invalidates the preceding encounter. The T2 native atlas identified 84 large IDs across 37 families and 32 distinct departure-decision targets; the complete underlying class census has 33 decision entries.

This build uses four module-owned sites, growing the inherited 165 to 169 owners. Its target wrapper at 0x009003FC preserves the existing entry guard and reads the selector from the original stack. It handles ordinary primary targeting. The clock site 0x00900728 observes owner +0x14 prior to native delta consumption at 0x0090075C. The lower-slot actor supplies one update source in the offline model, using 60 units per second. Acquisition is bounded to 600 units and reciprocal descriptors start a 2,400-unit bout, about 40 modeled seconds. T2 does not require a roar-latch gate.

The T2 score receives opposing-actor P7 contributions from the existing contribution owner at 0x0090B7E4, even when the HUD is disabled. It filters unassociated sources and special values, including qualified carrier ownership. This is upstream contribution accounting; final HP mutation remains independent. Greater received score chooses the defeated actor. Equal scores, including zero, choose the higher slot for separation without classifying it as defeat.

Native departure handling at 0x0091FB10 uses the legal route graph before transition publication. The destination choice prefers the previous room when legal, otherwise a legal free room. The policy publishes destination components +0x201/+0x202 and the transition flag, preserving adjacent state. It releases on an invalid or interrupted route, no exit, or separation timeout. After distinct stable rooms it protects the identity pair for 28,800 modeled units and defers or redirects conflicting ordinary requests. Up to 16 pair records exist locally in this private test. New allocation and identity invalidate older state; timers are not saved in game data.

Offline ARM verification included 1,792 loser-direction sweeps from 896 unique ordered species/map/room cases spanning 50 IDs. Separate twins cover 1,375 room entries for 69 IDs, modeled replacements number 105, and ecological exclusions number 27. These results establish bounded policy and native selector execution in a linked fixture, not visible combat, movement completion, actual unpaused time or real attachment admissibility. No emulator acceptance was recorded for either independent December build. (IS035)
