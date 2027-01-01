# Directional cancel and small-monster departure (Q18, Q19)

## Q18 SAED to AED

The user's control requirement is Down + X during the normal Super Amped Element Discharge cancel window. Orientation options should not rotate the command relative to the displayed stick. The native command's X and timing conditions still apply. The candidate affects the local Charge Blade actor only, whose JPN vtable is 0x00E4F8F8. (QS001, QS045)

The Japanese hook is at 0x00B0DE40. This is a native call site after the original input branch checks X. The stock oriented stick-sector function is 0x00B13FB4. The mod delegates to 0x00B24124 for screen-aligned sector calculation under the exact known arguments r1=0, r2=0xA38E, r3=0xDC72 and a registered cancel row in r4. Six admissible row addresses in the JPN source are 0x0102A788, 0x0102A7CA, 0x0102A80C, 0x0102A84E, 0x0102A8BC and 0x0102A92A. The source validates their own halfword command tuple (indices 0/1/3/4 equal 4/0x46/0x25/0x1C). Disabled and other directional callers keep the stock function and continuation. (QS045)

JPN test.1 was player-confirmed for all four SAED opening routes exercised. Test.3 verified the final label, 768 directional cases, 618 timing controls and eight animation chains offline. This evidence supports the six registered native commands and their bounded cancel context. The separate AED steering research and timing outside the original window remain outside this feature. No live three-region or console control evidence is established. (QS001, QS003, QS045)

## Q19 native roster and retirement model

The original Japanese 1.1.12 policy starts small-monster retreat when a living large monster is in the hunter's area and engages a hunter. The game manager root is 0x00F12214. Members occupy 32 owner slots from manager +0x18 (four bytes per slot), and the monster state is at owner +0xE28. The native update verifies the slot index and other owner/state information. The hunter area comes from the current hunter's body +0x09. Monster state +0x14C is its area. (QS046, QS047)

| Relative to monster state | Width | Role |
| --- | --- | --- |
| +0x140 | u8 | Active-state guard |
| +0x143 | u8 | Lifecycle-stage guard |
| +0x14C | u8 | Current area |
| +0x1C0 | u8 | Species selector |
| +0x1C2 | u8 | Roster index |
| +0x1C4 | u16 | Spawn key |
| +0x1CA | u16 | Current group/action pair |
| +0x278 | u8 | Primary target type |
| +0x27E | u8 | Target index |
| +0x34C | u8 | Alert phase |
| +0x3E8 | s32 | HP |
| +0x7984 | u8 | Native retirement-completion flag |
| +0x798A | u8 | Native finalization mode |

The original pressure condition checks alert 1, targeting type 1 and hunter index below four with a positive-HP large monster. Warning phase 2 alone leaves the earlier gate closed. The pressure latch remains open while any living large monster occupies the room. A pack leader exemption is preserved when every living large monster is the matching leader; unrelated living large actors can remove that exemption. Great Jaggi 0x0F protects Jaggi/Jaggia 0x38/0x39, Velocidrome 0x10 protects Velociprey 0x3A, Gendrome 0x0D protects Genprey 0x3B, and Iodrome 0x0E protects Ioprey 0x3C. (QS046, QS047)

### Native movement, scripts and direct exit families

The JPN script metadata at 0x00FDF240 supplied command lengths to an offline scan of 1,406 command entries across the initial 30 selector inventory. Native area request opcode 0x03 is present only in some small-monster command groups. The common request helper at 0x0091F91C, action admission at 0x0093755C, script selection at 0x00926C7C and target selection at 0x009003F4 were traced to distinguish script re-selection, local retirement and true area movement.

The later release excludes Gargwa selector 0x32, leaving 29 managed selectors and 17 distinct native dispatchers, grouped below by their verified exit policy. These are route families from the maintained source and historical script analysis. Multiple selectors in the same row retain their individual identity checks. (QS046, QS047)

| Selector(s) | Script entrance | Terminal action |
| --- | --- | --- |
| 0x33 | Direct | 01:07 |
| 0x34–0x37 | 01:15 | 02:17 |
| 0x38 | 00:19 | 01:08 |
| 0x39 | 00:0F | 01:0B |
| 0x3A–0x3C | 00:12 | 02:17 |
| 0x3D | Direct | 03:1A |
| 0x3E | 00:06 | 06:0F local fallback |
| 0x3F | Direct | 01:07 |
| 0x40 | 01:09 | 02:10 |
| 0x41–0x42 | Direct | 01:0E |
| 0x43 | Direct | 01:0B |
| 0x44–0x47 | Direct | 03:0E |
| 0x48 | Direct | 01:0D |
| 0x49–0x4C | Direct | 06:06 |
| 0x6A | 00:10 | 01:17 |
| 0x6D | Direct | 07:07 → 07:11 |
| 0x76 | 01:09 | 02:0E |

Delex 0x3E and Cephalos 0x6A have validated concrete-area routing branches in the stock script audit. A resolver sets destination fields at state +0x201 and +0x202; native publisher 0x00902258 copies a resolved destination into +0x14C when appropriate. State +0x1F1..+0x1F4 retain the request/transition/parameters. FE denotes off-map, FF unresolved. A valid crossing should continue in the engine's native routine.

The direct/local retreat path instead reaches retirement writer 0x008FE924, which sets state +0x7984 to 2. With finalization mode zero, native dispatcher 0x008FC234 reaches the reason-1 path of 0x0091EA24. The existing spawn record can then enter state 4, receive its native wait, and lose its active roster entry through 0x0067AA18. A native scripted departure and actual retirement are distinct endpoints. The original actor's HP and area can remain intact through retirement. (QS047)

### Spawn lifetime and failure corrections

The JPN spawn-record table starts at 0x0108F6E0 with 128 records of stride 0x80. The owner update hook, periodic spawn tick, scene-entry hook, publish hook, retirement record hook and roster reset connect the native actor/record lifecycle. The mod keeps an attempt keyed by owner, state, species, area and spawn key. Marked positive-HP retirements use a matching unpublished state-4 record so its wait can be released at the next eligible spawn call when the last large actor leaves or dies. Killed actors retain their original wait behavior. (QS046, QS047)

Early JPN test.1 had a re-use fault: Rhenoplos retired/returned with the same owner, state and spawn key. In renewed combat the old NativeExit attempt remained, and the second retreat was declined, even though its spawn record had republished. A targeted linked replay replicated the stale attempt. Test.2 moved cleanup to the native publication site 0x00679AB0 before the roster store and added retirement tracking at 0x0091EC48. Fresh publication clears the old attempt irrespective of the allocation address. Final reason-1/positive-HP matching distinguishes mod-owned retirement from native kills.

Linked Konchu have a distinct native sequence 06:06 → 06:07 → 0B:26 that can publish death mode 3. The mod preserves linked/attached exclusions. Ordinary Hermitaur may proceed 07:07 → 07:11; test.4 repeatedly restarted 07:07 because the continuation was not recognized. Test.5 accepted the continuation and used the existing buried retirement boundary at 0x008E8310 only for a matching living attempt. (QS047)

A later field test showed an Apceros retained a transition flag and FE destination after a hard hit, while ordinary actions resumed. The preceding policy considered the flag alone to mean an active departure and kept the attempt pending. Test.6/7 introduced recovery when the hard reaction has ended, the native route was interrupted and the original request is still owned. Tests preserve real continuing Type 8 movement or a true inter-area crossing. Test.8/9 extended local terrain interruption recovery and native terminal fallback. The final test.9 sample showed both Apceros starting at HP 224 and retiring at positive HP 155 and 131 after multiple interruptions. Their waits stayed at 4,800 until Tigrex reached zero HP. The next host sample, 20 ms later, had both waits released; that is host sampling evidence rather than a measured game-clock latency. (QS047)

The Q19 1.1.12 release changed the Gargwa exception from the earlier 30-selector candidate. Gargwa keeps stock actions, admission and wait. The final offline audit exercised 348 prior-progress/switch cases, 870 predecessor/new-selector combinations, 140 mixed terrain/hit cases, 528 terrain pairs and 2,340 scripted runs. The scripted patterns reached script reselection or a positive-HP retirement endpoint. The audit did not measure time to reach a real exit. The player had already experienced representative behavior across the 17 dispatcher groups in the prior tests. Unsampled concrete Delex branches, some local Cephalos variants, rare empty-route-mask Apceros contexts and device behavior remain unresolved. (QS003, QS047)

## Later Feedback rule and repair

The earlier Meadow 1.2.7 integration retains the hunter-target gate. Feedback test.1 broadened the trigger to any living large monster sharing the local hunter's area. It permitted living direct retirement. Feedback test.3 retained this broader trigger and restored priority to native scripts for the 13 scripted selectors and native actions for the 16 direct selectors. It checks the hunter area again before route start. A hard reaction waits until native recovery. Terrain interruptions retain their own counter and repair path, including the earlier local-action fallback after a second interruption. Only two rejected attempts to admit the terminal native action in independent eligible windows allow the direct live retirement fallback. An interruption does not increment this terminal rejection count.

The patch accepted pinned earlier Modernized/Meadow sources and the previous Feedback sources, with the current Japanese bytes matching the later integrated JPN source. JPN Azahar and Luma build ARM fixtures reran the earlier QoL regression with modified same-area and alert expectations. Six linked regional images separately covered all 29 selectors, two hits, stale target recovery, terrain, valid crossing, room cleanup and deliberate repeated rejection. No new live test accompanied this revision. Exact path timing, quest credit and repopulation in actual gameplay remain checks for the new policy. (QS040, QS048, QS049)
