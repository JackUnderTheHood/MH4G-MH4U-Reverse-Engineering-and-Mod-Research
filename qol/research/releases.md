# QoL versions and playtests

**The last stand-alone version recorded for all three regions is 1.1.8.** The Japanese series continued to 1.1.13. The USA and EUR versions gained later features through packs such as P7 and Modernized. There is no separate Western stand-alone 1.1.13 in these records.

These are mod versions. The game updates are still JPN 1.2 and USA/EUR 1.1. The [release list](release-ledger.json) records ZIP, ELF and 3GX checksums where the original project supplied them. Keep those files outside this source tree.

## Stand-alone versions

| Release | Regions | What changed | What was tested |
| --- | --- | --- | --- |
| 1.0.2 | JPN | Combined Q10, Q11 and GP in one plugin and fixed Life's selection rule. | Q10, Q11 and [Life](../../equipment/honing-life/research/validation.md) were tested in their own earlier builds. |
| 1.1.0–1.1.2 | JPN, then USA and EUR at 1.1.2 | Q12 restores full sharpness, gives unlimited whetstones in quests and lets you roll during sharpening. Tracking and Capture Guru share a switch. | The player confirmed all three whetstone features in JPN test.2. Other results depend on the regional test build. |
| 1.1.3 | All three | Fixed the timing of rewards and repeated gathering or carving while crouched. | In Azahar the player confirmed double speed, repeat on held A, notifications and pouch gains in all three games. |
| 1.1.7 | All three | Improved held A at the same spot, R+A and Melynx stash searches. | The player confirmed those actions in USA and EUR. JPN checks also covered the meteor chunk and stash reward. Everwood was checked offline. |
| 1.1.8 | All three | A failed Q9 gathering check at startup no longer blocks unrelated features. | JPN observations covered startup, mining on Dah'ren's back and a single-use Dalamadur pickup. The Western play reports were for 1.1.7. Startup and Everwood had offline tests in 1.1.8. |
| 1.1.9 | JPN | Q14 keeps advanced quests available. Q15 allows item use while moving. Q16 lets START skip the intro. | The player accepted Q14 and Q16 and approved the release after the Q15 test.30 effect changes and test.31 optimizations. The final look and frame time of test.31 still needed checking. |
| 1.1.10 | JPN | Q17 adds the Rise sharpness gauge. | Two archives use this version, including the later Rise Sharpness Gauge variant. Check the specific test record. |
| 1.1.11 | JPN | Q18 lets Down + X cancel SAED into AED in the supported moves regardless of Orientation. | The player confirmed four openings in test.1. The final label and test.3 code were checked offline. |
| 1.1.12 | JPN | Q19 makes small monsters retreat. | Player recordings cover test.9. The final Gargwa exception and release checks were offline. |
| 1.1.13 | JPN | Q17 adds sharpness loss and refill animations and leaves room for icons. | The player confirmed test.22 with Insect Glaive, Charge Blade, Switch Axe and Gunlance. The final change that groups drawing operations was checked offline. |

### Rebuild inputs for the historical JPN 1.1.13 release

We started with `work/q17_feedback_test22` from the QoL project. The source matched the list in `outputs/MH4G_QoL_v1.1.13_JPN_v1.2_sdmc_80e136f528a43b22/build.json` with two changes. The title in `MH4GMods.plgInfo` changed from `1.1.13-jpn-q17-test.22` to `1.1.13`, and the release used the optimized `modules/q17_sharpness_feedback.inc`.

The [build guide](../../docs/rebuilding.md) lists the clean Japanese update, CTRPF SDK, devkitARM runtime, ARM GNU C++11 compiler (ARMv6K, VFP, hard float) and 3GX packer. The original build script also checked the framework repair files, GP include and linked TLS helper redirect.

| Japanese 1.1.13 file | SHA-256 |
| --- | --- |
| First 3GX build | `80e136f528a43b22c8cf8dadeb19feea2c6b50c04a0a8e089712236e076c65d0` |
| ELF | `80b2926ce2fccd8eeade36b514f06750a51a173ff21e968e13cff2cc74005a42` |
| Packaged 3GX | `8ac3987318cfdc3872fb50267a1f7ebd8b123a187c16a3d3c26c5e14d5b82c89` |
| ZIP | `b19e744b8492829579e3ee24a9021af3c992bee850ec49f544338a49e24cb412` |

Building the plugin leaves the RomFS resources to a separate step. Use the matching V834 GP archive and localized `core_quest.arc`.

## Which changes reached the packs?

Modernized 1.0, 1.1 and 1.2 use newer QoL code than P7. Version 1.2 changed the sharpness feedback timing. Version 1.2.1 also changed the negative-affinity effect. The 1.3 repack used the verified ELF from 1.2.1 for each game and updated the plugin version to 1.3.0. Its final complete ZIP has SHA-256 `81e4f599e5e048e98e139af861f96c9b18e68382431fd6b7682d41028f51312a`. A New 3DS report on Modernized test.4 covered damage numbers. Other QoL options still need their own hardware tests.

Valor Recovery test.4, test.10-opt, test.12 Q20/Q21 and 1.2.6 MapFix/RegionalFix introduced later changes. See [what changed in play](../features/feedback.md) and [regional fixes](../features/regional-fixes.md). Q19 Feedback test.3 can be applied to copies of the Modernized or Meadow code. It is included in Feedback test.7. The original packs retain their earlier behavior.

Two builds can show the same version while containing different files. To identify the original QoL build, check `current_state.md` and `outputs/mh4gmods_v<version>_azahar/release_manifest.json` in that project. For Modernized, see the earlier `modernized/README.md`, `outputs/modernized_v1_2_1/manifest.json` and `outputs/modernized_v1_3/manifest.json`.
