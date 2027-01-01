# Damage display

**To see damage numbers in the game, use the [3GX plugin](plugin-3gx/README.md) or a pack that includes it.** In the original P7 release, press **L + R + SELECT** and choose **Damage Display**. In [Modernized](../../integrations/modernized/README.md) and [Valor](../../integrations/valor-flattened-terrain/README.md), start with **START → Mod**.

The first project tried to draw numbers through the game's own HUD using a CRO module. That project is paused. The later 3GX plugin captures hits and draws numbers through CTRPluginFramework (CTRPF). Both projects are here so you can compare their approaches.

| Folder | What you can use it for | What was checked |
| --- | --- | --- |
| [shared](shared/README.md) | Understand which attack caused a change in HP, format numbers and check the source files | Examples with artificial inputs and offline tests |
| [native-cro](native-cro/README.md) | Study the original Japanese HUD experiments and the R3/Q9 adapter | MH4G JPN v1.2. R380 reached the Common entry point. Parts of the build process are missing. |
| [plugin-3gx](plugin-3gx/README.md) | Build P7 or trace the changes in later packs | P7 for MH4G JPN v1.2 and MH4U USA/EUR v1.1. Earlier players saw numbers in Azahar. See the plugin guide for the separate 3DS test. |

## Why the two implementations stay separate

Both intercept the Japanese damage path at `0x0090B7E4`. Installing both would give two handlers control of the same instruction. The R3 and 3GX adapters also store data differently. Share the research methods, then check the addresses, original instructions, memory use, resources and settings for each implementation and region.

## Check the source without a game

From the repository root, run the following commands with Python 3.12 and its standard library.

```sh
python -B combat/damage-display/shared/tools/verify_sources.py
python -B -m unittest discover -s tests -p 'test_damage_offline.py'
```

The first command compares 82 files with the [source manifest](native-cro/source-manifest.json). By default, every byte must match. If your checkout changed line endings, `--allow-line-endings` also checks the recorded hashes after converting line endings to LF.

The tests use artificial events and file copies. They do not run the game or install a plugin. Game programs, memory dumps, original resources and compiled packages stay outside this repository.

[Damage research](../../knowledge-base/topics/damage-resolution.md) · [Build instructions](../../docs/rebuilding.md) · [Results and limits](../../docs/migration-status.md)
