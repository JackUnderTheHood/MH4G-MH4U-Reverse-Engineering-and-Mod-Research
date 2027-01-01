# What we recovered for all ten components

The tables below preserve the source recovery baseline from **December 25, 2026**. The [December 28 research migration](research-migration.md) extends component 10 across all ten components. The [third phase](phase3-migration.md) adds the current v1.2.8 reproduction, regional comparison, development cases and links to all ten components. See [unfinished work](phase3-gaps.md) for remaining test and source gaps. To pick a mod, use the [player guide](getting-started.md). To repeat a file check, see [how to build](rebuilding.md) and [the results](verification.md).

The three [game versions](../catalog/targets.json) are MH4G 1.2 for Japan (JPN) and MH4U 1.1 for North America (USA) and Europe (EUR). **Matched** means we compared files offline. **Reported** means a player described what happened in an earlier test. We did not start the emulator or repeat hardware or multiplayer tests during this review.

## Charge Blade

| Component | What we recovered and checked | What still needs attention |
| --- | --- | --- |
| 01 [Fast Morph](../weapons/charge-blade/fast-morph-gp/README.md) · [builder](../weapons/charge-blade/fast-morph-gp/src/ips/) | Kept the v3 experiment and rebuilt v4. All three IPS files and Azahar ZIPs matched. Players tested the original releases. | After a change, check ordinary guarding, recoil and red-shield bursts again. |
| 02 [Charged Double Slash](../weapons/charge-blade/charged-double-slash-gp/README.md) · [builder](../weapons/charge-blade/charged-double-slash-gp/src/ips/) | Combined v1 includes Fast Morph v4. All three IPS files and ZIPs matched. The original patch covers a charge from rest. | Install only one of these patches. The later 3GX v0.0.45 includes more combo routes. Check the hold, release and block separately. Version 0.0.46 is a performance trial. |
| 03 [Valor](../weapons/charge-blade/valor/README.md) · [source](../weapons/charge-blade/valor/src/) | Traced the prototype, test.119 and regional R2 releases through 1.1.0. Recreated 11 distinct private inputs. Verified four final plugins each for Meadow 1.2.7 and Feedback test.7. | The six Feedback builds passed offline checks. No playtest identifies the exact build. Earlier stand-alone ZIPs were identified by hash. We did not recompile them. Keep the original motion samples and earlier Art headers for future builds. |

## Healing, QoL and appearance

| Component | What we recovered and checked | What still needs attention |
| --- | --- | --- |
| 04 [Weapon Honing • Life](../equipment/honing-life/README.md) · [source](../equipment/honing-life/src/) | Rebuilt the three corrected v6 IPS files and ZIPs and the JPN v6.1 test patch. Players reported hardware success with corrected v6. | Avoid the earlier build that stored a timer in executable memory. The v6.1 selection rule and integrated fixes need separate tests. |
| 05 [QoL](../qol/README.md) · [source](../qol/src/) | Traced Q1–Q21. Rebuilt JPN 1.1.13 and USA/EUR 1.1.8. All three ZIPs, four private build inputs and 60 Western map paths matched. [Ownership](../qol/ownership.md) explains fixes first made in other packs. | Earlier reports cover JPN Q17 test.22 and USA/EUR 1.1.7. Recheck quest departure, rewards, startup and Feedback Q19 recovery timing in the relevant build. |
| 06 [Layered equipment](../equipment/layered-equipment/README.md) · [source](../equipment/layered-equipment/src/) | Checked catalogs, menus, readers, 12 lobby archives and ten name tables. Eight Modernized packages matched across 1.2.1 and 1.3. | [Offline smithy checks](../equipment/layered-equipment/research/source-history.md) covered all six Feedback builds. Check item identity and previews in play. Visibility to other players, hardware behavior and permission to share derived files remain separate questions. |

## Terrain

| Component | What we recovered and checked | What still needs attention |
| --- | --- | --- |
| 07 [Terrain Editor](../terrain/editor/README.md) · [Windows source](../terrain/editor/src/) | Built 0.12.2, 0.12.3 and 0.12.4 on Windows x64, along with the export tools and optional Pond compiler. The current desktop version passed 24 checks without game files and 132,555 checks with private inputs. | We compared exports from copies of saved plans. The rebuilt executable may differ from the original. Interactive editing needs a separate check. |
| 08 [Flattened Terrain](../terrain/flattened-terrain/README.md) · [plans](../terrain/flattened-terrain/plans/) | Replayed eight stages from the first 0.12.2 export through Meadow 0.12.8. All 270 Meadow copies matched the release files. Only `m01a08.arc` changed from Terrace. | Some supporting files from the first transfer are missing. Check lighting, traversal, collision and the camera in play. |

## Damage numbers and research

| Component | What we recovered and checked | What still needs attention |
| --- | --- | --- |
| 09 [Damage display](../combat/damage-display/README.md) · [shared](../combat/damage-display/shared/) · [native CRO](../combat/damage-display/native-cro/) · [3GX](../combat/damage-display/plugin-3gx/) | Verified 82 source files from the paused JPN CRO work. Rebuilt P7 and its three regional ZIPs. Players previously reported results in Azahar. | CRO R380 reached the start of `Common`. A complete build and visible animation remain unconfirmed. P7 needs three archived inputs. The R1 and HUD64 experiments have separate results. |
| 10 [Knowledge base](../knowledge-base/README.md) · [tables](../knowledge-base/indexes/) | Indexed eight topics and linked them to the other nine components. The 311 evidence records include two October 24 reviews. The other tables cover 159 functions, 25 objects, 159 fields, 14 moves, 9 events and 13 regional mappings. | Keep the evidence grades and the records of disproved ideas. Verify that a finding applies to another region before reusing it. Raw data and databases stay private. |

## Research added on December 28

All [ten original components](../README.md) still use their own sources and build instructions. The [additional studies](../knowledge-base/research/README.md) link their evidence without changing the game or plugin implementations. For the two damage-display routes, use the [shared record definitions](../combat/damage-display/shared/README.md) before comparing a [native CRO result](../knowledge-base/research/damage/native-cro.md) to a [3GX result](../knowledge-base/research/damage/plugin-rendering.md). The [research coverage table](research-migration.md) lists 17 contributing project roots and the limits on each.

## Where to check the originals

The original projects remain the reference for earlier releases until the maintainer moves development here. The two local paths found for Charge Blade led to the same directory and files. The [public import list](../catalog/imports.json) records original hashes. A separate private list records the hashes of the copies here and which files were left out.

Use the [module list](../catalog/modules.json) to see which packs use a component. The [release list](../catalog/releases.json) records earlier names, selected versions and test builds. Unless there is a public download link, the release information comes from local records. See [what can be shared](clearance.md) before distributing a build.
