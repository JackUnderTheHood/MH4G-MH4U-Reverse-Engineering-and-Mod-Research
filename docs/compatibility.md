# Which mods can I use together?

**Choose one complete package for each game.** Combined includes Fast Morph. Life v6 includes both Guard Points. The 3GX packs already provide their own Guard Point and Life code. Remove older copies from the active mod folders before switching. See [how to back up and restore a setup](getting-started.md).

Match the [title ID and update](../catalog/targets.json) first. The [release list](../catalog/releases.json) gives the historical names. The [ZIP recipes](../catalog/kits.json) identify individual files inside the packages.

| Package | Platform and format | What we know |
| --- | --- | --- |
| `fast` | Azahar, one IPS per region | Fast Morph v4. Earlier gameplay tests and a successful rebuild. |
| `combined` | Azahar, one IPS per region | Combined v1 adds Charged Double Slash to Fast Morph. We rebuilt all three versions. |
| `life` | Azahar or Luma3DS, one corrected v6 IPS per region | Players reported success on hardware with the corrected version. JPN v6.1 remains experimental. |
| `qol` | Azahar, one 3GX per region | JPN 1.1.13 and USA/EUR 1.1.8 have [different options](../qol/research/releases.md). |
| `p7` | Azahar, one 3GX per region | Damage numbers with QoL 1.1.9. The user reported results for all three games. The R1 startup test was a separate experiment. |
| `modernized` | Azahar or Luma3DS, one 3GX per region | For each region, versions 1.2.1 and 1.3 load the same program. Packaging changed. Hardware and multiplayer results depend on the specific test. |
| `meadow` | Azahar uses one 3GX for all regions. Luma3DS uses one per region. | Version 1.2.7 uses terrain 0.12.8. The user confirmed the Meadow edits they saw. |
| `feedback7` | Same platform choices as Meadow | Separate 1.2.7 test.7 build with changes to appearances, damage, quests, controls and effects. The [equipment checks](../equipment/layered-equipment/research/source-history.md) cover all six builds offline. The player report does not identify a build. |
| `r2v128` | Universal Azahar or title-specific Luma3DS plugin | [1.2.8](reproduce-128.md) uses matching regional resources and additional character records. Seven exact offline ZIP comparisons. See the [known limitations](phase3-gaps.md) before drawing runtime conclusions. |

The [native CRO damage prototype](../combat/damage-display/native-cro/README.md) is paused JPN research. Keep it separate from the 3GX plugin. For the [Windows terrain editor](../terrain/editor/README.md), check the project format and the export recipe for your game.

## Why patches can conflict

A **hook** sends the game to mod code at a particular instruction. A **code cave** is the area where an IPS patch puts its new instructions. In each region, Fast uses two branches and a 264-byte cave. Combined uses three branches and a 792-byte cave. They [write to 272 of the same bytes](../weapons/charge-blade/shared/ips/references.json), including two four-byte branches. Life has its own combined patch. The separate JPN AED recovery experiment also uses the contact hook at `0x00B05538` and some of the same space.

Use one 3GX plugin from this collection per title. Each uses a particular [Shared Adapter](../shared/adapters/README.md). An old ExeFS override can change the instruction the plugin expects to find and cause it to skip a hook. The native and plugin damage displays also share a JPN damage callback. Only one implementation can take that callback. See [how regional hook lists differ](../shared/regions/README.md).

## Check a selection without running the game

From the repository root, check the EUR Meadow selection or list the JPN Feedback and version 1.2.8 hooks.

```sh
python -B tools/impact.py --region eur --select meadow
python -B tools/impact.py --hooks feedback7 --region jpn
python -B tools/impact.py --hooks r2v128 --region jpn
```

The `range_overlap_bytes` field always compares Fast with Combined. Seeing `272` for a single selection does not mean your selected package has a conflict.

To see an example of a conflict, run this command separately. It **should fail** with a message that Combined already includes Fast Morph.

```sh
python -B tools/impact.py --region eur --select fast combined
```

This tool checks the listed packages. It cannot check a third-party mod or inspect your installation.

## Keep settings and resources together

The [feature switches](../qol/settings/README.md) and [MTG1 appearance records](../equipment/layered-equipment/research/persistence.md) use different file formats. Check which build created them and which character slot you are using before moving them.

[Terrain files](../terrain/shared/README.md) go under `data/vt` or `loc/data/vt` according to the recipe. Map backgrounds go in language folders. A stand-alone quest archive cannot replace the converted quest table used by the plugin.
