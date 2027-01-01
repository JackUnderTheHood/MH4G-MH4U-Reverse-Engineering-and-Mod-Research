# Regional IPS releases and reproducible validation

The August 2026 release has **six Azahar ZIPs**. Each of the three regions has one Fast Morph v4 patch and one Combined v1 patch. The [original checksum list](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/ARTIFACTS.md) identifies the final releases. Our [reference file](../shared/ips/references.json) also gives each ZIP member, hook and code cave.

## Regional map

The following addresses refer to the original IPS implementations at the image base `0x00100000` and the exact named updates.

| Item | MH4G JPN/localized v1.2 | MH4U USA v1.1 | MH4U EUR v1.1 |
|---|---|---|---|
| Title ID | `000400000011D700` | `0004000000126300` | `0004000000126100` |
| Recorded player-root slot | `0106C3F4` | `081C7CD0` | `081C8140` |
| GP-mask helper hook | `00B56160` | `00B6D440` | `00B6D490` |
| Fast-contact hook | `00B05538` | `00B1C750` | `00B1C7A0` |
| Charge-result entry | `00B05488` | `00B1C6A0` | `00B1C6F0` |
| Native phial submitter | `00CA92A8` | `00CC4350` | `00CC43A0` |
| Fast cave, start inclusive | `00DCDEF8` | `00DECEF8` | `00DECEF8` |
| Combined cave, start inclusive | `00DCDCE8` | `00DECCE8` | `00DECCE8` |
| Cave end, exclusive | `00DCE000` | `00DED000` | `00DED000` |

The GP-mask, fast-contact and charge-result hooks replace `E2800A0A`, `E5C09371` and `E92D5FF0` respectively. Check that the entire code cave is zero before applying a patch. To get an IPS offset, subtract `0x00100000` from the runtime address. See the [expected update hashes](../../../catalog/targets.json).

One fixed offset cannot convert every JPN address to USA. The mask helper moves by `+0x172E0`, the contact and charge-result hooks by `+0x17218` each, and the phial routine by `+0x1B0A8`. Match the surrounding instructions for each function. USA and EUR also use different player-root slots here. For a 3GX plugin use its [own build profile](../shared/README.md).

## Release identity and ownership

| Region | Fast v4 IPS SHA-256 | Combined v1 IPS SHA-256 |
|---|---|---|
| JPN | `e5d501c0df01e84637b2f3eaa8885f20d02ff7ce28d553bef2b19b18a4e01bbb` | `14304976231981954d45eaabbb87210226981c1c9bdd8fbf7af27497d3bc25dd` |
| USA | `8fe5d86027b253d0a22d2caf64bfa1c5d4ad516278058875765b1d3e007d0d53` | `6be2096f62b39c301948a531fc6f2ffcd0aa1f9017d7a58f018a7504c437b691` |
| EUR | `9ee2ea36755f2de9da8cd3e9a7ddb1252ae77692e5b6917093407efb6e94ebb8` | `5228fdd244c98f398d3a2f4f2749127bf7901e29fd61eafa2eb4e4dccd4e508f` |

| Patch | Hooks | Code cave | IPS records | IPS size |
| --- | ---: | ---: | ---: | ---: |
| Fast v4 | 2 | 264 bytes | 3 | 295 bytes |
| Combined v1 | 3 | 792 bytes | 4 | 832 bytes |

**Choose one.** The two variants write to 272 of the same bytes in each region. That includes all 264 bytes of the smaller code cave plus two four-byte instructions. Other mods may also need those instructions or that space.
The JPN combined archive's final ZIP SHA-256 is `6b7f39fe35c17d81e806819f0037d3af8c7b29dd8eb90f25640a03587e70693e`. An earlier runtime-pending archive `739cab1d…` and an interim formal metadata build `a13a7cac…` appeared during development. The final IPS was retained across metadata updates. The reference file is the authoritative six-archive check for this migration.

The source unified framework catalog later imported the JPN combined artifact as `verified_source_release_import_not_framework_migrated`, preserving its three exclusive hook sites and the 792-byte executable claim. Framework-managed adapter hooks require their own ownership and lifecycle. That import alone did not turn the historical static IPS into a loadable framework module.

## Original gameplay acceptance

Both patches passed the original Azahar checks in all three regions. Most research used Azahar 2126.0. Each region had its own startup, memory checks and restoration tests using a fresh ExeFS/JIT session.

| Check area | Fast-only v4 | Combined v1 |
|---|---|---|
| No contact | Neutral/directional animations and normal exit | Same, plus held charging and release |
| Fast contacts | Both inputs, non-red with no burst, red with burst | Same |
| Fast follow-ups | AED and axe slam | Both features retained |
| Charge contact | Outside feature scope | Both shield states. Small and medium recoil keep the charge. Large recoil interrupts it. |
| Ordinary guard/morph | Release research included held-R and regular morph controls | The code checks the Action. The JPN Combined report did not repeat the earlier ordinary-guard result. |
| Lifecycle | Hook readback and restore | Readback and restore for the merged dispatcher |

The release report describes single bursts on the tested red-shield contacts. The JPN charged RC6 log gives specific counts for medium and large recoil. It leaves the small-recoil count open. Dedicated multi-hit trials and physical 3DS checks are still missing.

The [missing combo routes](charge-combos-and-presentation.md) came to light in November. The original Combined patch still guards only when charging from a standstill.
**Source records**

Original GP project `reports/fast_morph_gp_burst_layeredfs_v4_validation.txt`, `reports/build_mh4g_v4_double_charge_slash_gp_v1/validation.txt`, `reports/build_mh4u_usa_v11_native_gp_releases/validation.txt`, `reports/build_mh4u_eur_v11_native_gp_releases/validation.txt`, both MH4U native GP port-mapping reports and the 2026-08-16 public documentation. The framework import record is `modules/double_charge_slash_gp_v1_source.json`.

## Repeatable offline checks

Set `$work` and `$cfg` as shown in the [build guide](../../../docs/rebuilding.md). Run from the repository root. Only the final command needs game images.

```powershell
python -B tools/gp.py --region all --out "$work\gp-releases"
python -B -m unittest discover -s tests -p "test_guard_research*.py"
python -B tools/gp.py --region all --config $cfg --exact-zip
```

1. The builder starts a separate Python process for each region because the EUR builder changes some settings used by the USA one. The verifier reads each generated IPS, checks its records, branches and cave, then checks the six files inside each ZIP and the manifest.
2. The [GP research tests](../../../tests/test_guard_research.py) run the opening checks from the generated IPS bytes in a small interpreter. They compare player identity, mask, flags, both fast inputs, held charges and excluded releases with the staged 3GX code.
3. The last command checks the original instructions, the entire empty code cave and any unintended writes against each private update image. Use CPython 3.12 with classic zlib 1.3.2 to reproduce the original ZIP bytes. Compression does not change the IPS or the hashes of individual files.

During migration all six IPS files and ZIPs matched their original hashes. The update images passed the checks above. These results cover the files and their targets. They add no new gameplay or hardware observations.

## Before porting to another update

1. Confirm the region, update and image hash.
2. Match each instruction sequence, the nearby branches and the Action it handles. Check the full cave for other uses.
3. Recalculate ARM branches, calls and absolute addresses. Check saved registers, flags and any instructions the hook replaces.
4. Inspect the generated IPS, the untouched ranges and the release metadata.
5. For a separately authorized in-game test, start from a normal save and verify the original and patched instructions. Try the move without contact, then with successful and failed blocks and follow-ups. Check the final state and restore the original setup. Keep hardware results separate.
