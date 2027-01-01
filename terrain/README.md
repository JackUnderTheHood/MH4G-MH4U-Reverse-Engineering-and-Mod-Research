# Terrain in MH4G and MH4U

**To play on the edited maps**, use the [Valor and Flattened Terrain pack](../integrations/valor-flattened-terrain/README.md). Turn terrain on or off in **START → Mod**. The change takes effect on your next fresh quest departure. The normal transitions between areas remain in place.

**To make your own edits**, open the [Windows Terrain Editor guide](editor/README.md). Start with a copy of a [saved plan](flattened-terrain/plans/) and your own unmodified game files. Export to a new folder outside the game.

## Which version do I need?

| Number | What it identifies |
| --- | --- |
| 0.12.4 | The desktop editor. Earlier 0.12.2 and 0.12.3 builds are available for reproducing saved plans. |
| 0.12.8 Meadow | The [edited map files](flattened-terrain/README.md). Later terrain changes use extra tools beyond the desktop editor. |
| 1.2.7 and 1.2.8 | Valor packs using Meadow. The [1.2.8 build report](../docs/reproduce-128.md) separates the map inputs from the plugin and language files. |

## Match the game

| Region | Game and update | Title ID |
| --- | --- | --- |
| JPN | MH4G 1.2 | `000400000011D700` |
| USA | MH4U 1.1 | `0004000000126300` |
| EUR | MH4U 1.1 | `0004000000126100` |

Use your original RomFS or a supported unencrypted title folder with the matching update. Keep exports, meshes, programs and game-derived files in private working folders. Leave the original game, saves, DLC, extdata and emulator profiles alone.

## Why a map can stay changed with the switch off

A stand-alone editor export replaces a file at the game's normal path. The Valor plugin loads edited files from separate paths so it can choose the originals when the option is off. If you also install the stand-alone export, the normal path already contains your changes. Back it up and remove it from the active overrides before checking the switch.

The [transfer tools](shared/README.md) check those paths, convert quest data to VFT1 and verify rollback. The [room preview tools](flattened-terrain/authoring/reports/room-geometry/lab/) read the models listed in `preview.txt` for one room at a time.
