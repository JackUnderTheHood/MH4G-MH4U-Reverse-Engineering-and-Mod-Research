# Valor development and release history

For the package to use today, see [Meadow 1.2.7](../../../../integrations/valor-flattened-terrain/README.md). Its map files are version 0.12.8. Feedback test.7 is a later test build.

This history separates three things. A **player report** describes what someone saw or heard. An **offline check** compares code, files or a replay. An **official release** is a package the maintainer selected for distribution. That choice alone tells us nothing about untested devices.

## Japanese prototype and player reports

| Date / stage | Change and evidence |
| --- | --- |
| 2026-11-27, prototype | The first ED II/III and step controllers used the MHXX Valor and Guild W14 command tables as a reference. An isolated ARM replay tested the code. JPN 1.2 prototypes used QoL 1.1.3 and V834-compatible resources. |
| Tests 1–3 | A after ED II still led to high output. Test.2 recorded `4:07` / `0586` while the code checked only `4:13`. Test.3 recognized all three ED II variants and A alone. The player reached ED III but saw missing limbs and weapon parts. |
| Tests 4–6 | Test.4 fixed the quaternion pointers for codecs 11 and 12. The player confirmed the hunter and axe looked right. Test.5 added four sound schedules, but the player could hear only the ordinary swing. Test.6 paired cue `0x47` with the particle at clocks 18 and 76. The player confirmed the charged sound. |
| Tests 7–9 | After the six step motions were added, the player could step in axe form but had trouble in sword form. The ring or sound was faint or missing. The fixes added sword attack cancels and step sounds. Test.9 reproduced the missed GP effects offline and sent step events to the shared effect code. |
| Tests 10–24 | Added Valor Sheathe, contact evasion, the gauge, blue shield and guard changes. Test.23 still used the native red shield for some high-output choices. ED III and axe-sheathe openings and Y cancel credit also needed later fixes. |
| Tests 25–78 | Player reports led to changes in HUD clarity, effects, movement, steering, shield appearance and sound. The player confirmed the body effect in test.59. Test.60 predicted how the model would bend. A screen check was still needed. |
| Test.79 | The move to QoL 1.1.8 isolated Q9 gathering checks. Replays covered 45 original-instruction mismatches, two refused Melynx hooks, retry and a shared-setter failure. The Valor and GP objects and both ARC files matched the previous build. |
| Tests 80–95 | Checked command timing, return from the air, terrain, guard inputs, collision and HUD behavior. Added the two Evasion Arts. Some special scenes still lacked a matching trigger. |
| Tests 96–108 | Integrated Modernized 1.3. Updated direction sampling, aerial draw, weak sword charge during buildup and blue shield appearance. Test.104 restored heavy recoil interruptions after the test.97 experiment. |
| Tests 109–113 | Added Hybrid, separate effect settings, Hunter Art controls and Ripper Shield III. Fixed the red HUD fringe, saw contact flash and wind direction for both Evasion Arts. The Turf builds have separate records. |
| Tests 114–119 | Reduced the cost of drawing effects. Test.117 compared Evasion, Evade Extender and Guard. Test.118 kept the wind attached to the moving shield. Test.119 added the SAED spin effect for empty, impact and elemental phials. The player chose Wind-A Spin as the official JPN stand-alone release. The Turf version uses the same resources and a different plugin. |

There are 119 numbered tests plus revisions, including a second report for test.84. For the original hashes and open issues, see `current_state.md`, `reports/valor_3gx_test*.json`, `reports/valor_test*_*.md`, `integration/INSTALL.md` and the package receipts in the original Valor project. This repository preserves [the prototype](../prototype/).

## R2 regional qualification

R1 was an offline build for MH4G JPN 1.2 and MH4U USA and EUR 1.1. A single 10 MiB plugin chose the regional code at startup. For each Western title, the port checked 173 code references, 109 data references, 18 different instruction encodings and 57 extra Valor sites. Five earlier function boundaries were identified from branches, relocation data or tables. The Western HUD and actor pointers were checked separately.

R2 added a roundslash after a clean sideways Hybrid step. For each region, the compiled code ran 180 step cases, including 42 guard results. A separate replay compared 464 button sequences across four controller layouts.

The package kept 222 hooks per title and 37 RomFS resources across the three titles. The new comparison joined 22 earlier combat groups. At startup the plugin checks the 64-bit title ID, code size and 16 identifying words. It starts only the matching regional program. The three programs share an SDK, atlas and BSS area. The linker checks references between them. The original documents are `regional3gx/R2/DEVELOPMENT.md` and `regional3gx/R2/TESTS.md`.

### Which R2 release does a checksum identify?

The Dec 20 R2 reissue kept version 1.0.0 and Modernized v1.3. It changed the menu text to use the local game name. The archived release record lists these SHA-256 hashes.

| File | SHA-256 |
| --- | --- |
| R2 three-region ZIP after the menu update | `070af8812795315fd4580ec9a80b5408ae45bae51f77624bc744858f851beac8` |
| R2 3GX shared by all three titles | `ed1405e8bad365e7799b4e4ffd2415612c12faef327c29f578c3bb4945ea04cc` |
| Separate JPN Wind-A Spin ZIP | `7470bd92751b0349451369cd32fbd319ae35eda9a1f902932af473a6684a3c79` |

In the original project, `releases/current.json` selects Wind-A Spin. `releases/regional-current.json` selects the later **1.1.0** three-region ZIP and lists the reissued R2 ZIP as its predecessor. Some historical paths now require the original archive.

### R2 offline checks

The action list contains 747 command rows in 116 contexts. Of these contexts, 96 have rows and 90 have at least one enabled row. Several rows can lead to the same attack.

| Classification | Rows |
| --- | ---: |
| Direct action and native aliases | 563 |
| Custom action controller | 15 |
| Hunter Art | 50 |
| Native common status | 2 |
| Separate special action | 40 |
| Special object only, without matched 4G producer | 10 |
| Unselected alternate finisher/load | 17 / 7 |
| Disabled in source | 43 |
| Total | 747 |

Each title had 42,748 checks at command boundaries, 541,606 samples across the timing range, 20,736 comparisons timed from the end of a move, 108 directional AED cases, 432 ED loop cases and 486 Hunter Art cases. An early mismatch came from different remaining blend times in the test inputs. The comparison passed when those inputs matched. The runtime clock stayed unchanged.

The original R2 manual test card still lists separate in-game checks for each region. A later Meadow report cannot fill a gap in those earlier tests.

## Combined releases and Feedback

| Stage | Boundary and result |
| --- | --- |
| Valor v1.1.0 | Standalone, Recovery test.12 and QoL Q20/Q21 test.3, 230 hooks per title. Styles default off and their valid saved choices persist. The zip was `130ec954f291ef60874223f7a34f63206592ff475ebc3b0300e7fd47bbdef719`. |
| 1.2.0 | Valor + Flattened Terrain combines the 1.1.0 parent and terrain 0.12.2. Three new sites for stages, rooms and enemies bring the total to 233 per title. Terrain setting 25 starts on and takes effect at the next departure. |
| 1.2.1 | Candidate combined web/net contact policy. Added 18 net and two reset sites per title. |
| 1.2.2 | Removed the v1.2.1 filter and restored native web contacts, corrected terrain resources, and set MHXX extra charge light to start on each session. Restored 233 sites. |
| 1.2.3 | Hybrid post-load A → ED II at native red charge commitment. 89 linked load/follow-up cases per region. The game checks the shield when it accepts the input. A move already accepted continues if the charge expires. |
| 1.2.4 | Shared per-weapon Absolute Arts and bank, ranged reload/coating and green recovery presentation correction. User specifically confirmed Japanese test.3 and asked for promotion. Both western profiles had offline checks. The promoted ZIP was identical to test.3 (`891c501a3dd5ecdc1e201e028836ddf13fd404cf3a484f56967ad0242c36c0fd`). |
| 1.2.6 RegionalFix test.3 | Retired installer, with historical evidence retained. |
| 1.2.7 initial | Shared Azahar 10 MiB plugin and three region-specific Luma 5 MiB images. A New 3DS crash report pointed to the dust resource at the start of the Valor Y slide. YFix test.1 replaced that resource. The console code stayed the same. The fix still needed hardware testing. |
| 1.2.7 Vista / Arts test.1 | Terrain Area 08 and YFix integration. New blue Impact KO and common Art timing. Arts test.1 experimented with an additional Readiness X buffer. |
| Arts test.2 | Removed that buffer using the native decoder and 192 Readiness X sequences per target. 2,470 timing/transition checks per target, inclusive of separate Charge Blade chains and native/linked controls. |
| Terrace / Meadow test.1 | Terrain data correction including the Area 08 foreground lighting. The combat code remained byte-identical to Arts test.2. User confirmed Area 08 lighting and prior features. Official Meadow named distribution preserves the accepted six installers and a seventh dual-platform Japanese bundle. |
| Feedback test.1 | Offline changes to appearances, when sound plays, display color and same-area retreat. This version experimented with editing charge sound in the local weapon motion file. |
| Feedback test.2–3 | Offline checks covered appearance upgrades, duplicates, shot display, rendering and how small monsters choose an action before leaving. A player reported that the Chinese Mod page returned. The build and cause are unknown. |
| Feedback test.4 | Charge glow and sound setting temporarily linked, native hold program restored, original GP independent. Offline. |
| Feedback test.5 | Native charge audio retained in both glow states, with regional input program and GP isolation. Offline. |
| Feedback test.6–7 | Appearance icon/preview, prefilled name editor and native Kinsect growth/honing/ownership corrections, retaining combat and charge policy. Candidate remains offline. |

### Meadow and Feedback today

The player accepted the Meadow test content. The six regional and platform ZIPs were promoted unchanged. The release also includes one dual-platform JPN bundle. No repeat playtest accompanied the promotion. Feedback test.7 has six candidate ZIPs. A player reported that earlier equipment fixes worked, without naming the build, region or platform. The [smithy checks](../../../../equipment/layered-equipment/research/source-history.md) cover the six ZIPs offline. That leaves gameplay on each exact build unconfirmed.

The [release manifest](../../../../integrations/valor-flattened-terrain/releases.json) identifies the programs. The [hook list](../../../../catalog/hooks.json) gives 235 hooks in each Meadow regional build. Feedback adds two appearance hooks in JPN, bringing it to 237. USA and EUR stay at 235. The Valor code keeps the same hook responsibilities.

The original records are `work/MeadowRegionNames/final-review.json`, `reports/feedback127-test7/README.md` and `releases/Valor Charge Blade + Flattened Terrain/README.md`.

## What still needs a playtest?

Use the [installation guide](../../../../docs/getting-started.md) to match MH4G JPN 1.2 (`000400000011D700`), MH4U USA 1.1 (`0004000000126300`) or MH4U EUR 1.1 (`0004000000126100`). Keep the matching language, weapon, quest and lobby files together. Use one plugin per title. The Azahar plugin supports all three regions. Luma3DS needs a separate build per region. Back up your settings and supply any translation separately.

For a new playtest, record the build, region and platform first. Start a fresh quest and compare each change with the matching earlier version.

- Try ED II → III → II with empty and loaded phials. Check Valor Sheathe, contacts and gauge expiry.
- Try sword and axe steps. Compare X after a clean Hybrid sidestep with X after a block. Test X+A separately.
- Check Q18 Down + X during an ordinary high-output cancel. Try both Evasion Arts and the Ripper Shield reload with different energy levels.
- Toggle the effects. Record the sound, animation, contact and damage separately.

The Meadow report leaves real 3DS compatibility open. Loading time from SD, frame times, HOME and sleep, multiplayer, sound balance and the final appearance of effects need their own observations.
