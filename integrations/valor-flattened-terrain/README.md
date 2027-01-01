# Valor Charge Blade and Flattened Terrain

See [the later storage components](../../qol/storage/README.md) and [appearance integration](../../equipment/layered-equipment/linked-sets/README.md) for the v1.3.0 source changes. Historical package recipes and their verification records still refer to their original versions.

**Version 1.2.8** is the latest combined reference in this tree. Start with the [reproduction report](../../docs/reproduce-128.md) and the [startup checks](../../knowledge-base/research/launch/admission.md). Its additions include [expanded Guild Quests](../../knowledge-base/research/extensions/guild-editor.md), [40 outfit slots](../../knowledge-base/research/extensions/appearance-banks.md) and [full Pinyin for the Japanese build](../../equipment/layered-equipment/tools/README.md#full-pinyin-in-the-japanese-128-build). The six regional and platform combinations use four different plugins. The extra Japanese dual-platform ZIP contains the same two Japanese sets.

**Meadow 1.2.7** uses terrain export **0.12.8**. **1.2.7 Feedback test.7** is a later test build. The [smithy review](../../equipment/layered-equipment/research/source-history.md) covers all six Feedback packages offline. A general report that earlier fixes worked did not identify the build, platform or equipment. The Meadow report covers only the areas the player saw.

All three packs include [Valor and Hybrid modes](../../weapons/charge-blade/valor/README.md), Guard Points and effects, [Life](../../equipment/honing-life/README.md), [17 QoL options](../../qol/settings/README.md), [layered equipment](../../equipment/layered-equipment/README.md), [damage numbers](../../combat/damage-display/README.md) and [edited maps](../../terrain/flattened-terrain/README.md).

## Choose the files

| Platform | Plugin | Resources |
| --- | --- | --- |
| Azahar | One universal 3GX for the three regions, with a 10 MiB memory budget | Use your own region's files even when the plugin is identical. |
| Luma3DS | One 3GX per title, each with a 5 MiB memory budget | Match the title ID, game update and region. Check the actual hardware result separately. |

Open **START → Mod** for weapon style, terrain and other options. For reward transfer and targeting, see [QoL controls](../../qol/features/README.md). Keep the plugin, weapon, map, HUD, language, name and quest files from the same revision.

The [ZIP recipes](../../catalog/kits.json) list seven Meadow packages, six Feedback packages and seven v1.2.8 packages. Both numbered releases have an additional Japanese dual-platform option. Each layout uses [45 terrain files](../../terrain/shared/README.md). Western map backgrounds and other menu and weapon resources are additional files. If you see markers on a blank map, check the [language files](../../qol/features/regional-fixes.md).

## Rebuild the four plugins for one version

The [full build](../../docs/rebuilding.md) already links all three versions. For a separate check, use `$work` and `$cfg` from that guide. The stages folder must contain all three verified regional builds for the profile you select. Choose the matching command below.

```powershell
$Stages = Join-Path $work 'built\stages'
python -B tools/impact.py --hooks meadow --region usa
python -B integrations/valor-flattened-terrain/link.py --profile meadow --config $cfg --stages $Stages --out "$work\meadow-check"
python -B integrations/valor-flattened-terrain/link.py --profile feedback7 --config $cfg --stages $Stages --out "$work\feedback7-check"
python -B integrations/valor-flattened-terrain/link.py --profile r2v128 --config $cfg --stages $Stages --out "$work\128-check"
```

The [linker](link.py) checks the compiled objects, original instructions and version hashes. It builds the [dispatcher](dispatcher.cpp), which chooses the right regional code at startup. The Japanese build defines the external symbols. The linker checks the [universal plugin and all three regional ones](releases.json).

Meadow checks 235 hook sites per title. Feedback test.7 adds two hunter name hooks for JPN, bringing it to 237. USA and EUR stay at 235. Version 1.2.8 has 276, 273 and 273 sites respectively. See [failure handling by site](../../knowledge-base/research/launch/isolation.md). The 16 additional instruction checks per region identify the game version. Count them separately from the [hooks](../../catalog/hooks.json).

For version-specific changes, see [Valor history](../../weapons/charge-blade/valor/research/history.md), [matching appearances after upgrades](../../equipment/layered-equipment/research/persistence.md) and [Q19 monster departures](../../qol/features/feedback.md). The later changes need their own in-game tests.
