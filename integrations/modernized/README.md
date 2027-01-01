# Modernized Pack

Modernized 1.3 combines damage numbers, layered armor and weapons, hunter editing, 15 QoL options, Life, both Charge Blade Guard Points and their visual effects. The pack already contains these mods. [Check for conflicting files](../../docs/compatibility.md) before installing it.

## Where to find each feature

- **START → Mod** opens [settings](../../qol/settings/README.md). Choose Damage Numbers and press **A** to toggle it. Use left and right on the font rows to change size or weight.
- **Item Box → Change Appearance** opens [Layered Armor and Layered Weapon](../../equipment/layered-equipment/README.md). Read [how appearances are saved](../../equipment/layered-equipment/research/persistence.md) before changing profiles.
- **R3 Target Cycle** and **Send All to Item Box** arrived later in the [Valor pack](../valor-flattened-terrain/README.md).

Use the files for your title ID. Within one region, Azahar and Luma3DS use the same 1.3 plugin but different folder layouts. Keep the matching resources. For results on a particular device, see [the tests by version](../../equipment/layered-equipment/research/source-history.md).

## What changed in 1.3?

The packager changed the version label and packaging. The code loaded by the game stayed the same as 1.2.1 for each region. The [sharpening preview](../../qol/features/feedback.md) and [violet negative-affinity effect](../../combat/damage-display/plugin-3gx/README.md) have separate test records.

| Version | How we checked it |
| --- | --- |
| 1.2.1 | Compiled the [three regional builds](../../catalog/stages.json) and checked the ELF, 3GX, object files and hook list. |
| 1.3 | [Repacked](promote.py) each verified 1.2.1 ELF twice. Compared the [old and new plugin checksums](promotion.json) and verified that the loaded program stayed identical. |
| ZIPs | Reassembled [eight archives](../../catalog/kits.json). These cover the complete 1.2.1 pack, the complete 1.3 pack and six individual 1.3 region and platform combinations. |

The complete 1.2.1 ZIP included 30 copies of library notices and licenses across six installations. The historical 1.3 ZIP left them out. A new release should restore the [applicable notices](../../THIRD_PARTY_NOTICES.md) and have its own checksum.

## Rebuild the plugin

The [full build](../../docs/rebuilding.md) already creates `modern13`. To run only the repackaging step, set `$cfg` and `$work` as described there. Set `$Stages` to the parent folder containing the verified `modernized-jpn`, `modernized-usa` and `modernized-eur` builds. For example, after the full build, use the commands below to create a separate copy.

```powershell
$Stages = Join-Path $work 'built\stages'
python -B integrations/modernized/promote.py --config $cfg --stages $Stages --out "$work\modern13-check"
```

For ZIP assembly, use the full build's `modern13` folder and the matching resources. The [appearance tools](../../equipment/layered-equipment/tools/README.md) can recreate the lobby and name files from private game data.
