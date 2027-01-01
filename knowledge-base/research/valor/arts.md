# Hunter Arts: command paths, rewards and hit ownership

## Original dispatch and separate gauge

MHXX common equipped-Art command rows use `8010:F1`. The five examined early W14 contexts (tables 7 and 43–46) opened at 32, 36, 34, 20 and 20. Native resolver `0x0032113C` reads the configured Art slot and action descriptor; the bounded source replay exercised all three slots and empty selection. Test.93 implemented a single independent non-SP gauge for Absolute Evasion and Readiness. Later versions offered three independently assigned slots and a third Charge Blade Art, with controls and meter state separate from native shield and custom Valor. The sustained-saw Art is scoped to an eligible Charge Blade. (VS008, VS009, VS010, VS014)

In the later layout choices, the default uses directional inputs Up, Right and Down for the three slots; alternatives use R+A+B/ZL/ZR and ZL+X/ZL+A/ZL+B. Assignment of a selected Art elsewhere moves it. Actions keep their admission windows, and an empty slot or unavailable Art is rejected without an extra activation. (VS014, VS015)

## Absolute Evasion and Absolute Readiness

| Native source property | Absolute Evasion | Absolute Readiness |
| --- | --- | --- |
| Main handler | `0x344E90` | `0x3450DC` |
| Gauge cost | 250 | 420 |
| Target motion route | `05B4` | `05B5 → 05B6` |
| Source clip lengths | 79 | 43 and 37 |
| Exit weapon state | Sheathed | Retained sword or axe |
| Reward | Existing evasion exit | Restore ten sharpness, capped to equipment maximum |

Source heading comes from the camera and input angle minus a quarter turn once stick magnitude reaches the configured threshold (50 in the source fixture). The tests in test.93 exercised four magnitudes, two angles and six headings for each Art. Target completion uses native stowed/drawn movement or idle after the appropriate reward. Both Arts can be activated independently of blue gauge. (VS009, VS020)

When motion speed appeared different, test.113 replayed source dispatch `0x2F8300`, the two native controllers, pre-collision root update `0x25BA88` and target `0x00AF03F8`. At clock step 2 Absolute Evasion exited in 41 updates and travelled 850.5052 units before collision. Readiness likewise took 41 updates and travelled 827.6989. Both games agreed. At step 1 they took 83 updates but the respective distances were 847.4230 and 836.6343. Across 288 paths and 14,496 samples, blend, clip clock and pre-collision trajectory matched. The variation with step size establishes why comparing elapsed screen time between unlike update sequences can mislead. (VS010)

### Readiness follow-up timing correction

The ArtClock experiment checked a late X press before completion. An earlier version had added a dedicated queue based on the native ten-clock blend. The blend reflects animation transition, and source input decoding uses different units. The corrected native fixture executes `0x25C008`, whose two-unit countdown at `0x25C0F8` advances once per input update, with normal decoder `0x31A148` and evaluator `0x2EE078`. Art entry uses command context 9999 via `0x350C5C`; completion restores weapon command context 2000 for sword or 2001 for axe after that update's evaluation. (VS013)

Define update 0 as applying the sharpness reward and restoring the drawn command table. In the source and port trials, tapping X only at −1 and releasing at 0 lost the request. Tapping at 0 and releasing at +1 admitted X at +1. Holding from −1 through 0 also admitted at +1. Holding 0 through +1 admitted at +2. The Art-specific dedicated buffer is zero. The ordinary decoder still allows a chord-resolution update across completion. The correction removes synthesized X edges. The 192 trials combined sword/axe, steering, update steps, hold lengths and offsets. (VS013)

### Attack-to-Art windows

Later native input validation scanned active Art rows throughout 381 source tables in 14 archives, with 2,942 cases. For Charge Blade, 34 static target contexts plus dynamic ED III, sheathe, step and saw entries have separately established admission. Context swaps, boundary sampling and repeated clocks were included in six linked builds. Source command rows with no established corresponding target remain closed. The harness tests common Art command logic and 22 linked Charge Blade chains into playback, with synthetic clock advancement. (VS013)

## Ripper Shield III

Ripper Shield III has its own saw contact controller and distinct visual effects. The native MHXX update at `0x015AFBC8` uses clip 7151 and calls `0x00260ABC` for the two saw shell selectors. Six strike windows begin at 94, 104, 114, 124, 134, 144. The target clip is `05B7`. The MHXX source contact profile HDP index 56 carries flag `0x10000` at offset `+0x0C`. In test.113 the path from `0x0099C1E4` through `0x00A09E30` reaches `0x00A0A55C`, which incorporates the high bit into two masks. Clearing the flag in the same record removed a separate flash request. (VS010, VS011, VS016)

The source effect request selects category 2 with one of IDs 1, 5 or 3, all resolving the same contact effect descriptor in the examined archive. Target MH4G `0x00BED46C` substitutes a surface mask into the second selection field. Transplanting both source flag values rejected admission on every terrain test, and retaining the first while allowing target surface selection fixed the six controlled surfaces. The native emitter requested one birth and retired at update 8. (VS010)

For the linked positive local contact, `0x00BD1ADC` tests action, hitshape, motion, owner and strike serial. World coordinates come from collision record `+0x20` through `+0x28`, copied inside `0x00BCFD74`–`0x00BCFD94`. Native `0x00555364` converts orientation for a world-anchored flash at scale 0.8. Duplicate suppression tracks the first eight distinct targets per strike and resets when the next hitbox is emitted. Twelve synthetic routes exercised both drawn forms and stowed entry in four modes, six strikes per target, an additional target, stale records and duplicates. The fixture does not demonstrate actual number of monster contacts or displayed flashes. (VS010)

The saw's two wind meshes operate at specific action-clock intervals. Its model transforms and generator cutoff are discussed in [presentation](presentation.md). They should be measured separately from SAED spin and the stock target effect paths.
