# Choose the right mod for your game

## 1. Check your game and update

Find the title ID and update version in your game information. Two copies can show the same language but need different files. For example, an English European copy needs the EUR build even if the USA menu looks identical.

| Game | Title ID | Game update | Languages supported by the menu resources |
| --- | --- | --- | --- |
| MH4G Japan (JPN) | `000400000011D700` | 1.2 | Japanese or the supported Simplified Chinese translation, installed separately |
| MH4U North America (USA) | `0004000000126300` | 1.1 | English, French, German, Italian, Spanish |
| MH4U Europe (EUR) | `0004000000126100` | 1.1 | English, French, German, Italian, Spanish |

Menu languages vary by mod. See [layered equipment](../equipment/layered-equipment/README.md) and [QoL controls](../qol/settings/README.md). Developers can compare the game program with the [SHA-256 checksums](../catalog/targets.json).

## 2. Pick one package

**IPS** patches change the game program. A **3GX** plugin loads when the game starts. Some of these mods change the same instructions, so installing both can stop a feature from working.

| If you want… | Choose… |
| --- | --- |
| A Charge Blade Guard Point (GP) during Fast Morph Slash | Fast Morph v4. A GP lets the shield block a hit during part of a move. |
| Both Fast Morph and Charged Double Slash GPs | Combined v1. Look for `Double_Charge_Slash_GP_v1` in the ZIP name. You only need this one patch. |
| Healing plus both GPs | The corrected [Life v6](../equipment/honing-life/standalone/README.md) patch. Check the checksum because an earlier build could crash on a 3DS. |
| Switches for individual features | [Stand-alone QoL](../qol/README.md). Press **L + R + SELECT**. Options vary by region. |
| Damage numbers with QoL | [P7](../combat/damage-display/plugin-3gx/README.md) for Azahar. Press **L + R + SELECT** and choose **Damage Display**. |
| Layered armor and weapons, hunter editing and damage numbers | [Modernized](../integrations/modernized/README.md). Open **START → Mod** for settings and **Item Box → Change Appearance** for gear. |
| The features above plus Valor, Hybrid and edited maps | [Valor and Flattened Terrain](../integrations/valor-flattened-terrain/README.md). Use the matching maps and menus even when the Azahar plugin is the same for all three regions. |

For map editing, start with the [Windows editor](../terrain/editor/README.md). Work on a copy of the project and keep its original game files available.

## 3. Check the download

- [GitHub v4.0.0](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v4.0.0) has the six original Azahar GP packages. Choose one move or both, then the correct region. Each ZIP includes instructions and an IPS file. [Compare the checksums](../weapons/charge-blade/shared/ips/references.json).
- The Nexus Mods pages cover [Fast Morph](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/9), [Charged Double Slash](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/10), [Life](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/11), [QoL](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/16), [damage numbers and layered equipment](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/17) and [Valor and Flattened Terrain](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/19).
- A website version, a mod build and a game update can have different numbers. For example, the Meadow 1.2.7 pack uses terrain export 0.12.8. The Japanese game still needs update 1.2. The [release list](../catalog/releases.json) also includes builds kept for research. Some have no public download. Look up a package ID in the [ZIP list](../catalog/kits.json) to see the original file name and checksum.

## 4. Install or go back to an earlier version

1. Close the game and emulator. Back up your saves, mod settings, layered appearances, plugins and any game overrides. ExeFS holds program changes and RomFS holds replacement resources.
2. Check the [compatibility table](compatibility.md). Move old conflicting `code.ips` files and plugins into your backup before switching packages.
3. Follow the instructions in the ZIP for Azahar or Luma3DS. Their folder layouts differ. Install the plugin and its matching resources together.
4. To go back, save a separate copy of the new settings and appearances. Restore the previous plugin, resources and settings as one set.

This source tree includes no game files, translation pack, SDK or installer. To build from source, see [Rebuilding](rebuilding.md).
