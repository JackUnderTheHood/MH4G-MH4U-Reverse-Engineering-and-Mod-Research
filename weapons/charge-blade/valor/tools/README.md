# Local generation and offline tools

Each Valor build needs **nine private files**. Six are C++ headers and three are `.inc` files for red-shield commands. Choose one method.

- **You have a historical build folder.** Use `private_inputs.py` to extract all nine files.
- **You have the original data and research reports.** Recreate the files with the command and resource tools below.

Run PowerShell at the repository root with Python 3.11 or later, the standard library and assertions enabled. Set `$PrivateInputStore` to a private folder outside this repository. Set the other variables to the full paths described with each step. The tools read local files and leave the game installation alone.

The [input list](../../../../catalog/local-inputs.json) gives the expected sizes and SHA-256 hashes. In the output folder each file is named after its hash. You can reuse that folder across regions. The command and Art headers have separate Japanese and Western versions. Other files are shared.

## Recover all nine from an existing historical stage

Set `$LocalStageSource` to the **source** folder of a fully prepared regional build. Choose the folder that matches `--profile` and `--region`.

| Profile | Path inside the original Valor project |
| --- | --- |
| `meadow` | `work/Meadow128/work/pilot/<region>/stage/source` |
| `feedback7` | `work/Feedback127R10/work/pilot/<region>/stage/source` |

Replace `<region>` with `jpn`, `usa` or `eur`. The example uses Japanese Meadow.

```powershell
python -B weapons/charge-blade/valor/tools/private_inputs.py --profile meadow --region jpn --stage-source $LocalStageSource --out $PrivateInputStore
```

Repeat for each target. The tool extracts the three red-shield declarations from `valor_steps.inc` with their original line endings. It checks all nine files before writing any of them. It refuses to overwrite a conflicting file.

## Regenerate the exact release header set

### Command tables

Set `$LocalJpnUpdateCode` to the unmodified decompressed MH4G JPN 1.2 update image. Use this Japanese image for **all three** `command_builder.py` runs. The tool reads the native ED II tables, applies the test.98 direction fix and keeps the weak idle row restored in test.109.

For `$LocalActionMatrix`, use your copy of `reports/valor_test119_action_matrix.tsv` or an equivalent decoded MHXX Valor JSON file. Include all 747 rows, even the disabled ones. JSON needs `count` set to 116 and a `rows` array. Each row has `table`, `row`, `active`, `name`, `frames` in `[buffer, opening, closing]` order and `command` with eight integer halfwords.

For USA and EUR also set `$LocalBindings` to `work/Meadow128/work/bindings.json`. The compiler reads `addresses` and `displaced_words` under `regions.<region>`.

```powershell
python -B weapons/charge-blade/valor/tools/command_builder.py --rows $LocalActionMatrix --jpn-code $LocalJpnUpdateCode --region jpn --out $PrivateInputStore
python -B weapons/charge-blade/valor/tools/command_builder.py --rows $LocalActionMatrix --jpn-code $LocalJpnUpdateCode --region usa --bindings $LocalBindings --out $PrivateInputStore
```

Repeat the second command with `--region eur`. The generated step header is 84,539 bytes for JPN and 84,601 bytes for USA and EUR. The tool prints its SHA-256. Set `$LocalJpnStepHeader` to the file with that name in `$PrivateInputStore`.

**For `red_tables.py`, change both the code image and the step header when you change regions.** Check the [update hashes](../../../../catalog/targets.json) first.

```powershell
python -B weapons/charge-blade/valor/tools/red_tables.py --region jpn --code $LocalJpnUpdateCode --step-header $LocalJpnStepHeader --out $PrivateInputStore
```

`red_tables.py` reads the nine original ED II rows, switches only the high-output key to the chord, and inserts the three derived Valor B routes before the native rolls. The sword-side overlay preserves every row of the matching Valor directional tables except the rising slash slot, which receives the original regional native roundslash. Both western builds use checked W14 data relocation. The output hashes must match the inventory, including trailing line endings. Repeat with each region's own native image and step header. A profile switch or command overlay is never written to a live actor by these tools.

### Hit profiles, saw, gauge, deformation and Art timing

Set each variable to the indicated private input. `resource_headers.py` reads the named ARC entries in memory and verifies the generated headers before saving them.

| Command | Inputs |
| --- | --- |
| `hit-saw` | `$LocalMHXXW14Arc` is the MHXX `player/quest/w14.arc`. Use the same JPN update code as above. |
| `gauge` | The same W14 archive, `$LocalMHXXCommonArc` (the MHXX `player/quest/com.arc`), the matching text and read-only data sections (`$LocalMHXXText` and `$LocalMHXXReadOnlyData`), and `$LocalMHXXW14CRO` (`roPlayerQuest14.cro`). |
| `sheathe` | `$LocalMotionSamplingReport` is `reports/valor_3gx_test95.json` or the `resource.test60_sheathe_shape_reference` object inside it. |
| `arts` | `$LocalPreArtsHeader` is `work/Vista127/work/pilot/<region>/stage/source/valor_art_data.hpp`. `$LocalArtTimingMap` is `work/ArtClock127/timing.json`. |

```powershell
python -B weapons/charge-blade/valor/tools/resource_headers.py --out $PrivateInputStore hit-saw --w14 $LocalMHXXW14Arc --jpn-code $LocalJpnUpdateCode
python -B weapons/charge-blade/valor/tools/resource_headers.py --out $PrivateInputStore gauge --w14 $LocalMHXXW14Arc --common $LocalMHXXCommonArc --xx-text $LocalMHXXText --xx-rodata $LocalMHXXReadOnlyData --xx-cro $LocalMHXXW14CRO
python -B weapons/charge-blade/valor/tools/resource_headers.py --out $PrivateInputStore sheathe --samples $LocalMotionSamplingReport
python -B weapons/charge-blade/valor/tools/resource_headers.py --out $PrivateInputStore arts --region jpn --base $LocalPreArtsHeader --timing $LocalArtTimingMap
```

- `hit-saw` builds two headers. It combines the ED III hit profile and two shape rows with native MH4G templates. For Ripper Shield it uses six PMA events, HDP 56 and HTS shape 10. The reaction flags and shape terminator stay intact.
- `gauge` uses the common and W14 FUP records, code constants and W14 HDP values. It includes the test.111 fix for alternate airborne hits.
- `sheathe` calculates three wrist movement directions using two chest-relative samples per strike. Repeating the underlying measurements requires the original motion and model data and the native replay setup.
- `arts` adds the later Charge Blade and other weapon timing windows to the earlier header. Repeat with `--region usa` and `--region eur` and the matching earlier header each time. The tool needs that intermediate file. It cannot recreate the earlier MHXX bindings or localized menus from the timing map alone.

### How many files should I expect?

We repeated both methods using the historical inputs. Two versions × three regions × nine files gave **54 uses of 11 different files**. The two output folders contained the same 11 hash-named files, byte for byte. One build needs only the nine files listed for that build. Other components have their own private inputs.

### Animation relocation

`motion_clips.py` preserves the original author's independent LMT clip relocation algorithm. Its input is two user-local v67 LMT payloads, and a caller-supplied source-slot to target-slot mapping. It copies reachable track data and rebases both track pointers and codec-specific basis pointers, plus event group pointers. It normalizes the output byte ranges back to original offsets and verifies that all non-table original target bytes remain intact. This is the historically important repair from test.4, isolated from later ARC import and render effects. Use it from a separate local script with explicit private input and external output paths.

`behavior.py` models the selected ED III state transitions, command buffer transfer, Hybrid confirmed guard rule, gauge decay, blue KO and Q18 admission. It is a synthetic semantic reference rather than a native instruction executor.

## Synthetic verification

Run from the repository root with no game files.

```powershell
python -B -X utf8 -m unittest discover -s tests -p "test_valor*.py" -v
```

The 16 tests cover timing, cancellation, phial use, guard behavior, buffered commands, the gauge, Q18, generated headers, archive bounds and animation pointers. They also check that extraction keeps CRLF line endings and refuses conflicting files. They cannot confirm gameplay, audio, rendering or hardware behavior.
