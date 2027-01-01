# Charged Double Slash GP (Combined v1)

**This Azahar patch already includes [Fast Morph GP v4](../fast-morph-gp/README.md).** The original ZIP calls it `Double_Charge_Slash_GP_v1`. Install only the combined patch to get both moves.

In sword mode, start charging from a **standstill**. Hold the input while the shield is in front of you. If it blocks an attack, small or medium recoil lets you keep charging and release normally. Large recoil interrupts the charge. A successful Guard Point (GP) with a red shield can trigger a phial burst.

The August 16, 2026 IPS only covers this standing charge. If you start charging immediately after a sword slash or roundslash, the game can choose a different action. The [later 3GX code](../shared/README.md) covers more of those entries.

## Releases and installation

| Game | Title ID | Archive |
|---|---|---|
| MH4G JPN / tested localization v1.2 | `000400000011D700` | `MH4G_JPN_v1.2_CB_Double_Charge_Slash_GP_v1_Azahar.zip` |
| MH4U USA v1.1 | `0004000000126300` | `MH4U_USA_v1.1_CB_Double_Charge_Slash_GP_v1_Azahar.zip` |
| MH4U EUR v1.1 | `0004000000126100` | `MH4U_EUR_v1.1_CB_Double_Charge_Slash_GP_v1_Azahar.zip` |

[Original v4.0.0 release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v4.0.0) · [Pinned source-release documentation](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/535b1746eabc5b95dbcb76490a8fb0268352c9b9)

1. Close Azahar. Choose the ZIP for your title ID and game update. Back up existing mods and your save.
2. Merge the extracted `load` folder into the active Azahar user folder. Check for `load/mods/<Title ID>/exefs/code.ips`.
3. Start the game normally and use an in-game save. An emulator save state can keep the old patch in memory.
4. To uninstall, close Azahar and remove this `code.ips`. Restore your previous copy if you had one.

Fast Morph, [Life](../../../equipment/honing-life/standalone/README.md), the AED recovery experiment and GP plugins can replace the same instructions or use the same free space. [Check for conflicts](../../../docs/compatibility.md) before switching.

## What was tested?

- [Azahar tests in all three regions](../research/regional-releases.md) covered both fast-morph inputs, normal and red shields, the three recoil sizes during a standing charge and the release.
- [Three JPN timing samples](../research/history-and-failures.md) showed why waiting for the release action (`00340400` is the hold, `00220400` is the release) was too late. Keeping the charge could leave the phial request pending. The final patch calls the game's burst routine directly with a red shield.
- The [3GX v0.0.13 recording](../research/charge-combos-and-presentation.md) caught a missed charge after a sword slash (`000A0400`). A later review found two more entries (`00350400` and `00380400`). The original IPS remains v1.
- Multi-hit attacks and real 3DS play still need separate checks. The later combo routes also lack a complete set of in-game tests.

## Build and review

Sources are in [src/ips](src/ips), including the JPN combined dispatcher and USA/EUR relocation builders. Shared packaging helpers and per-region hashes are in [shared/ips](../shared/ips). Run from the repository root. Set `$work` and `$cfg` as shown in the [build guide](../../../docs/rebuilding.md). Only the last command needs your private update images.

```powershell
python -B tools/gp.py --region jpn --out "$work\combined-jpn"
python -B -m unittest discover -s tests -p "test_guard_research*.py"
python -B tools/gp.py --region all --config $cfg --exact-zip
```

The first command saves both JPN ZIPs. Keep the one named `Double_Charge_Slash_GP_v1` for this feature. The last command checks both versions in all three regions in temporary storage. With [your configuration](../../../config.example.json), it also verifies the original instructions and the empty area used by the patch. Use CPython 3.12 with classic zlib 1.3.2 to match the original ZIP bytes.

Read the [native mechanism](../research/native-mechanics.md), [regional map](../research/regional-releases.md), and [shared source guide](../shared/README.md) before maintaining a new implementation.

[Knowledge base](../../../knowledge-base/topics/charge-blade.md) · [Build and verification](../../../docs/rebuilding.md) · [Evidence status](../../../docs/migration-status.md)
