# Shared Charge Blade GP sources

For a single Azahar patch, choose [Fast Morph v4](../fast-morph-gp/README.md) or [Combined v1](../charged-double-slash-gp/README.md). You can rebuild both from [the original IPS tools](ips/) with [gp.py](../../../tools/gp.py).

If you use a 3GX pack, it already contains its own Guard Point (GP) code. Close the game and back up existing mods before changing packs. Keep the matching `pl_w14.arc` weapon effects file with the plugin. A second GP plugin, an IPS patch or an older copy of that archive can interfere. See [compatibility](../../../docs/compatibility.md).

## Where are the switches?

| Package | Gameplay switches | Ring and sound |
| --- | --- | --- |
| Stand-alone QoL and P7 | Hold **L + R**, press **SELECT** and open **Charge Blade GP**. Choose **Fast morph slash GP** or **Charged slash GP**. | **GP Circular Effect** in the same folder |
| Modernized | **START → Mod → Charge Blade GP**. Choose **Fast morph slash GP** or **Charged double slash GP**. | **GP circular effect** in the same folder |
| Valor Meadow and Feedback test.7 | **START → Mod → Charge Blade GP** also contains the style choices. | **START → Mod → Charge Blade Effects** |

You can enable both gameplay options at once. The ring and sound mark the start of a guard window. They can also play during a normal morph or roundslash with both added GP moves turned off. If a switch will not work, check the [Shared Adapter](../../../shared/adapters/README.md) and look for an old ExeFS patch.

## Component layout

| Source | Purpose |
|---|---|
| [ips](ips) | Original release encoder/decoder, regional relocation and packaging sources, six-archive reference digests, isolated source worker |
| [src/charge_blade_gp.cpp](src/charge_blade_gp.cpp) | Fast, charge and native GP window handling, red-shield phial routing and charge-result policy in the plugin |
| [src/gp_circular_policy.hpp](src/gp_circular_policy.hpp) | Fast/charge/native families and the base presentation classification |
| [src/gp_trigger_v829.hpp](src/gp_trigger_v829.hpp) | Opening admission, identity tracking and one pending effect event |
| [src/gp_circular_effect.cpp](src/gp_circular_effect.cpp) and [src/gp_b_render.inc](src/gp_b_render.inc) | Native effect resources, rendering, audio and effect lifetime |
| [include](include) | Reusable rendering, ABI, matrix and lifetime policy headers |
| [variants](variants) | Exact regional and profile deltas for the plugin source |
| [shared adapters](../../../shared/adapters/src) | Single ownership of common native GP mask and action-setter entry points, replay and dispatch |

See the [research guide](../research/README.md) for the design history and studies, including the separate effect rendering and native contact paths.

## Which charges can block?

The later plugin checks four ways to enter a held charge. The Action values are `00340400` for a standing charge and `000A0400`, `00350400` and `00380400` for charges after other moves. For chained moves, the plugin also checks that the guard window is still active before changing the recoil result. Releasing the charge does not open the window. Both the fast and charged moves have their own red-shield burst checks.

## Build the exact profile

A profile selects the code for one package. Valid names are `qol`, `p7`, `modernized`, `meadow` and `feedback7`. Choose `jpn`, `usa` or `eur` for the region.

Run from the repository root. The first two commands check the public source files and show which files make up the Japanese Modernized build. For the third command, prepare `$cfg` and `$work` using the [build guide](../../../docs/rebuilding.md). You need the matching update image, private resources, SDK and compiler.

```powershell
python -B tools/stage.py --check
python -B tools/stage.py --profile modernized --region jpn --map
python -B tools/stage.py --profile modernized --region jpn --config $cfg --out "$work\gp-modernized" --build
```

The last command rebuilds the selected source tree, checks the original instructions and compares the compiled files with their reference hashes.

Check the map before reusing an address. For example, the USA and EUR GP code uses the player-root slot `0108260C` in QoL, P7 and Modernized, and `0108BB8C` in Meadow and Feedback. The original IPS patches have their own [address table](../research/regional-releases.md). Only the Valor profiles include the extra checks for Valor effects.

## Evidence and outstanding coverage

- The [original IPS tests](../research/regional-releases.md) covered gameplay and restoration in all three regions on Azahar.
- A JPN recording and an analysis of the action table revealed missing combo routes. Offline ARM tests covered all four entries in the updated code. The [two later entries](../research/charge-combos-and-presentation.md) still need more in-game contact tests.
- The December 2026 rebuild reproduced the 3GX outputs for five profiles in three regions. Matching files cannot tell us what a player saw or heard.
- The separate GP Circular Effect project designated v0.0.45 as its official release. Version 0.0.46 was a performance test. Frame pacing, audio levels, repeated contacts and Luma3DS hardware still need separate checks.

When editing a profile, check the original instructions and which module owns each hook. Verify the action filters, effect resources and how long events and buffers stay valid. Rebuild with the same profile and region.
