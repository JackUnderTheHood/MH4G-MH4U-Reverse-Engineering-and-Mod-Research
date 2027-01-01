# How QoL changed across packs

A light on the sharpness gauge can mean **recovery is coming** in Modernized. In later Valor builds, the new sharpness takes effect before the ring appears. Check which pack you use before comparing results. Each keeps its own code and resources.

## Q12 and Q17 · When does sharpening take effect?

1. **Japanese QoL 1.1.13 (2026-12-11).** With roll cancellation on, `q12_whetstone.inc` can wait for the motion to finish before restoring sharpness. Q17 hides the original messages only when the replacement gauge is ready. The player accepted the animation and icon spacing in test.22. The release groups sprite changes together. Two builds matched. In offline tests, 1,412 gauge updates and 1,056 weapon-panel updates matched test.22.
2. **Modernized 1.2 sync test.1 (2026-12-13).** A brief light at the game's blade effect previews the recovery. The permanent color bands wait for the real change. The preview leaves HP, sharpness, item use, maximum and cancellation rules alone. The first ring uses alpha 85/255. When the game applies the recovery later, the ring stays off. Checks passed for the three linked versions and 12 layouts. Timing and frame rate still needed observation. Modernized 1.2.1 and 1.3 keep this behavior.
3. **Valor Q17 test.2 (2026-12-20).** The game restores sharpness at the end of the motion. The bands update first. The next active HUD pass starts the ring and blade flash together. The animation lasts 46 units. The player later reported a visible delay. In a test.3 recording, about 1.49 seconds passed between the game's blade request and the paired effect. Sharpness had already changed as the hunter returned to idle.
4. **Valor Recovery test.4.** On the final stroke, around motion unit 260, the game restores sharpness and uses the stone. The gauge then shows the restored bands. The blade effect starts the HUD ring around unit 274. Rolling before success cancels the attempt. Rolling afterward keeps the new value. Gunlance shell colors stay unchanged. Offline tests covered 18 main cases on each of 12 language layouts, plus stale data, pauses and interruptions. The timing still needs a visual check in the game.
5. **Recovery test.10-opt and RegionalFix test.2.** The Q15 optimization kept the test.4 sharpening rule. RegionalFix 1.2.6 test.2 also checked which values come from the hunter and which come from the HUD. Modernized 1.3 keeps its earlier timing.

Original project evidence includes `reports/q17_test22_sharpness_feedback.md`, `outputs/modernized_v12_q17_sync/sources.json`, `outputs/modernized_v12_q17_sync/validation.json`, `outputs/Valor_v1.0.0_Q17_bands_first_test.2/manifest.json`, `outputs/Valor_v1.0.0_Recovery_test.4/audit/recovery.patch`, and `outputs/Valor_v1.0.0_Recovery_test.10-opt/audit/verification.md` in the QoL workspace. The Modernized sync overlay touched `q12_whetstone.inc`, `q17_sharpness_feedback.inc` and `qol.cpp`. The original records contain the before and after hashes.

The [Q17 texture tool](../tools/q17_feedback_atlas.py) recreated the four animation frames from the private JPN 1.1.12 texture atlas and ten LYT files. The raw 1.1.13 atlas matched SHA-256 `3d0a3825ec11b45ae9863be15aab2d0ec86f983271bf1054cd43cd91c66d91f0`. This test covers one texture. Check the compiled code and the full archive separately.

## Q15 · Drinking while moving

- **Japanese QoL 1.1.9.** The player accepted the visible effect in test.30. The release uses the test.31 optimization. It pairs the 40-point recovery effect with `core_quest.arc` and the GP archive. We have no new frame-time or appearance measurement for that last change.
- **Modernized.** The code checks a single actor vtable. The regional menus and original healing effects belong to that build.
- **Valor first-sip test.1.** The code recognizes the game's constructor for all 14 sheathed weapon classes. It approximates an unavailable opening effect with a supported sprite. The game still identifies the item and controls healing, movement, rolls and terrain. The files passed offline checks, but the Japanese START menu expected the wrong archive signature.
- **Valor START test.3.** The previous two tests rejected their own Japanese resources and hid the Mod menu. Test.3 fixed the signatures without changing the 37 resource files. Offline checks covered both Japanese language choices, both load orders, both START contexts, wrong or missing archives and all ten Western layouts. The recording showed HP gains from Max Potion and First-aid Med+ and activity in the effect code. The user still saw no opening effect on the first sip. A full menu retest remained open.
- **Recovery test.4.** The team restored the game's colored effect alongside the new layers. It improved coverage in a projection test and allowed the opening effect even if the first sip filled the health bar. The earlier version had disabled the original effect after confirming only that the new effect could start. It still needed a check on screen.
- **Recovery test.10.** The opening plays once, a strip of white stars continues during recovery, the green HP display finishes locally and rolling clears the effect. The user confirmed continuous effects and moving item use with three weapons.
- **Recovery test.10-opt.** The optimized code spends less time looking up a clean preview and keeping hidden effects alive. In a Potion test starting at 149/150 HP, it released the effect 48 clock units earlier with the same healing and eligibility. This test ran offline. The 37 RomFS files match test.10.

The original QoL project contains `scripts/modernized_q17_sync.py`, `scripts/valor_q15`, `scripts/valor_q17`, `scripts/valor_fx4` and `scripts/valor_fx10/README.md`. Use the [version table](../ownership.md) to select the changes and resources for your pack. Copying the entire Valor tree into Modernized would also change unrelated features.

## Q19 · When do small monsters leave?

| Revision | What starts a retreat | What was checked |
| --- | --- | --- |
| 1.1.12 and test.9 | A large monster targets the hunter. Keep the game's departures, leader and pack exceptions, normal Gargwa behavior and respawns after the last large monster leaves or dies. | The player observed an Apceros in test.9. Offline tests covered the final Gargwa rule and 2,340 scripted runs. |
| Feedback test.1 | A living large monster shares the hunter's area. Eligible small monsters can leave while still alive. | ARM tests covered shared areas, linked or excluded monsters and removal with HP remaining. Quest credit and respawn timing need further tests. |
| Feedback test.3 | The same area rule applies. The code tries native routes first for 13 scripted species and 16 direct actions. It lets monsters recover from hits and terrain and use supported exits. Direct removal needs two rejected exit actions in separate eligible windows. A terrain interruption alone does not count. | Offline checks covered the earlier Japanese two-platform tests, six linked regional images, 29 selectors, hits, terrain, rejected actions and crossings. |

Feedback test.3 accepts the original Modernized v1.2.1/v1.3 and Valor Meadow Q19 parent bytes, or the previous Feedback sources. The exact authored line-hunk table is [q19-feedback-test3-changes.json](../research/q19-feedback-test3-changes.json). Its source SHA256 is `57c04ef53849e01c09d17317070dad4ffe2943aeb266b3d18a3521349e6adf9d`. The [replay summary](../research/q19-feedback-test3-evidence.json) lists the inputs, outputs, linked files and test counts. The [offline verifier](../tools/q19_feedback.py) checks the input hash before applying the change in memory. It leaves the file intact.

Give the checker a copy of the Q19 source or a file from the matching regional build. It replaces the old `modules/feedback127-test3/apply.py` for this check. The earlier `modules/feedback127` source and its outputs remain historical references.

## Q20 and Q21 · Targets and quest rewards

Recovery test.12 Q20/Q21 test.2 used two target hooks and five reward hooks. It supplied the Japanese single-target observation and the Japanese and European inventory counts in the [feature guide](README.md).

Test.3 added a sixth reward hook. It combined existing layouts into five rows, adjusted cursor movement and changed when Finish becomes available. The three copies of the plugin matched. A Chinese screenshot confirmed the rows and the new timer position. The transfer counts came from test.2.

The first reviewed five-row design comes from `outputs/Valor_v1.0.0_Q20_Q21_test.3/audit/<region>/source`. That trial's JPN source has SHA-256 `71dd7101c067c972d9b86ee95542302e917e837ccd34efb35ebe08695c711d55`. All three test.3 plugin slots have SHA-256 `8b3000a7898996ed3d59e12d2955ee06a3a5e9a4285c30b103152da2e416f3dc`.

The [Meadow source](../src/q20_q21.inc) has the later v1.2.7 captions. Its JPN SHA-256 is `f3b5031e1bc5742f864ce8ad373d17a6f9eb77a5e4e1eb2385d88141ed14930d`. For the [regional comparison](../research/owner-checks.json), we normalized line endings and ignored text inside string literals. The remaining code matched. Q20 and Q21 belong to QoL and first ship in the Valor integrations. Modernized v1.3 predates both controls.
