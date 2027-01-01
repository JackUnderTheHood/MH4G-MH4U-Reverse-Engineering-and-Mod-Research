# Fast Morph GP v4

Use a fast sword-to-axe morph just before an attack hits. You can leave the stick centered or push it in a direction. During the Guard Point (GP), the shield can block the hit. A red shield can also trigger a phial burst. Without a red shield, you still get the block.

The move keeps its usual animation and follow-ups, including the axe slam and Amped Element Discharge (AED).

**Want to guard while charging too?** [Combined v1](../charged-double-slash-gp/README.md) already includes Fast Morph v4. Install one of the two patches.

## Releases and installation

The original Azahar ZIPs were released on August 16, 2026.

| Game | Title ID | Archive |
|---|---|---|
| MH4G JPN / tested localization v1.2 | `000400000011D700` | `MH4G_JPN_v1.2_CB_Fast_Morph_GP_v4_Azahar.zip` |
| MH4U USA v1.1 | `0004000000126300` | `MH4U_USA_v1.1_CB_Fast_Morph_GP_v4_Azahar.zip` |
| MH4U EUR v1.1 | `0004000000126100` | `MH4U_EUR_v1.1_CB_Fast_Morph_GP_v4_Azahar.zip` |

[Original v4.0.0 release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v4.0.0) · [Pinned release documentation and checksums](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/535b1746eabc5b95dbcb76490a8fb0268352c9b9)

1. Close Azahar and use the archive matching the game and installed update.
2. Back up existing overrides. Extract the `load` tree into the intended Azahar user directory, producing `load/mods/<Title ID>/exefs/code.ips`.
3. Cold-start the game from a normal save. To remove the mod, close Azahar and restore your previous override or remove this IPS.

Avoid other GP plugins, old cheat codes, debugger patches and save states from another setup. Some mods replace the same instructions or use the same free space. See [which mods work together](../../../docs/compatibility.md).

## What was tested?

- The [regional tests](../research/regional-releases.md) checked both morph inputs, blocking with and without a red shield, phial bursts, follow-up attacks, ordinary guarding and normal morphs. They also checked that the installed instructions could be read back and restored.
- The original tests used Azahar 2126.0, with CPU JIT enabled for the later runs. Dedicated multi-hit tests and checks on Old and New 3DS hardware with Luma3DS are still open.
- The [earlier v3.0.0 release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v3.0.0) used five hooks to change how the game identified the move. See the [v3 source](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/fcd3fec913516b0226f9b0bb966c78e909d6615a). Version 4 uses two hooks and follows the game's timing.
- [Shared 3GX builds](../shared/README.md) have their own settings and tests. Check the result for your exact build.

## Build and review

The migrated Python packager and original instruction source are in [src/ips](src/ips). The common encoder, port recipes and reference hashes are in [shared/ips](../shared/ips). No original game image is required to reproduce the IPS payload. To verify the displaced native instructions, supply your own matching update image through a private copy of [config.example.json](../../../config.example.json).

Run from the repository root with `$work` and `$cfg` from the [build guide](../../../docs/rebuilding.md). Only the last command needs your private update images.

```powershell
python -B tools/gp.py --region jpn --out "$work\fast-jpn"
python -B -m unittest discover -s tests -p "test_guard_research*.py"
python -B tools/gp.py --region all --config $cfg --exact-zip
```

The first command saves both JPN packages. For Fast Morph alone choose the file with `Fast_Morph_GP_v4` in its name. The last command checks all six archives in temporary storage. CPython 3.12 with classic zlib 1.3.2 reproduces the whole ZIP. If compression differs, omit `--exact-zip` to check the IPS and each file inside the ZIP.

The [native mechanism research](../research/native-mechanics.md) explains the mask timing, successful contact, recoil bonus and native burst pipeline, including the causal tests and controls. The [regional map](../research/regional-releases.md) gives hook sites and cave bounds. The [research history](../research/history-and-failures.md) records previous experiments and why they were superseded.

[Knowledge base](../../../knowledge-base/topics/charge-blade.md) · [Build and verification](../../../docs/rebuilding.md) · [Evidence status](../../../docs/migration-status.md)
