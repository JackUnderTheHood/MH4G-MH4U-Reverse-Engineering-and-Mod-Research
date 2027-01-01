# Rebuild the mods and check the results

**Start with section 1.** It needs only Python and this repository. Section 2 also works without game data. For the latest combined build, follow [v1.2.8](reproduce-128.md). For all 3GX profiles, follow sections 3 and 4. See the [tested development environment](development-environment.md) for tool versions and optional inputs. Section 5 rebuilds the original ZIP files. For the Windows map editor, skip to section 6.

Run commands in PowerShell from the repository root. Leave Python assertions on. In the examples, `python` runs the interpreter you selected and `py -3.12` or `py -3.14` selects a specific Windows installation. If you lack the launcher, use `& $Python312` or `& $Python314` with the full path to the appropriate interpreter saved in that variable.

Keep private inputs, logs and outputs outside the repository. Use a short, writable path for compiler files. The examples share two variables. Set them once per session.

```powershell
$work = Join-Path $env:TEMP ("mh4-" + [guid]::NewGuid().ToString("N").Substring(0,8))
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$cfg = Join-Path $work 'local.json'
```

The examples use a temporary folder. Copy any results you want to keep to a private location. Most tools need a **new output folder** so they cannot mix old and new results. If a folder already exists, choose another name.

## 1. Public checks

Use CPython 3.12 and its standard library. These commands need no game files and never start the game.

```powershell
python -B tools/check.py
python -B -m unittest discover -s tests
python -B tools/gp.py
python -B tools/demo.py
python -B knowledge-base/query.py --check
python -B combat/damage-display/shared/tools/verify_sources.py
python -B tools/stage.py --profile feedback7 --region usa --map
python -B tools/trace.py qol/src/q20_q21.inc
```

The first command checks the file list and [SHA-256 hashes](../catalog/allowlist.json), source versions, ZIP recipes, dependencies, evidence and links. It also looks for private paths, credentials, unexpected file types and oversized files. The test suite skips [two optional tests](../qol/research/README.md) unless you provide their private inputs. The GP check compares every file in each ZIP. It also reports whether the entire ZIP matches.

To check a clean copy, export the reviewed files, then run the commands above from that copy. Return to the original repository before continuing.

```powershell
python -B tools/check.py --export "$work\clean"
```

### Research-only checks

The [research tools](../knowledge-base/tools/README.md) can rebuild the public SQLite index from text and check it without a game installation. The private comparison of all 26,246 Japanese entries needs the original database, historic inventory and listing. Neither comparison changes component source files.

## 2. Rebuild the original Guard Point patches

```powershell
py -3.12 -B tools/gp.py --exact-zip --out "$work\gp"
```

This produces Fast Morph and Combined for all three regions. Add `--region jpn`, `--region usa` or `--region eur` for one pair. The [builder](../weapons/charge-blade/shared/ips/worker.py) starts from source. It needs no existing IPS, ZIP or compiled patch code. The [verifier](../tools/gp.py) reads the result independently. It checks the patch contents, branch destinations, manifest, file list and checksums.

A ZIP can have identical contents but different compressed bytes. The original GP ZIPs matched with CPython 3.12.14 and classic zlib 1.3.2. Omit `--exact-zip` to allow a compression difference while still checking the contents. Once you have configured the game files in section 3, add `--config $cfg` to check the instructions the patch would replace.

## 3. Supply private inputs

Make a private copy of [config.example.json](../config.example.json) and edit that copy. Enter absolute paths as JSON strings. On Windows, use forward slashes or double each backslash. Keep the example in this repository blank.

```powershell
Copy-Item -LiteralPath .\config.example.json -Destination $cfg -ErrorAction Stop
```

For the verified Windows builds we used Arm GNU 15.3.1, the devkitARM r66-1 runtime with GCC 15.1.0 objects, libctru 2.5.0-2, CTRPluginFramework (CTRPF) 0.8.0 and 3gxtool 1.3-1. Check the [exact versions](../shared/build/dependencies.lock.json), [SDK headers](../shared/build/headers.json) and [notices](../THIRD_PARTY_NOTICES.md).

| Key | Supply |
| --- | --- |
| `code.jpn`, `code.usa`, `code.eur` | Individually verified decompressed update code files. [Target hashes](../catalog/targets.json) identify the exact inputs. For one regional build, fill in only that region under `code` and provide the other required settings. |
| `arm_bin` | Directory containing the Windows `arm-none-eabi-` compiler and binutils. |
| `sdk` | Reduced private SDK root containing `vendor/` and the validated header inventory produced by the SDK collector. |
| `inputs` | External content-addressed directory of generated local tables, glyph data and private geometry. Filenames are the SHA-256 keys in [the private-input manifest](../catalog/local-inputs.json). |
| `r3_reference` | Optional legacy comparison directory with its manifest. Leave empty for normal reproduction. |
| `pinyin` | Optional directory with the two pinned private [Mandarin tables](../equipment/layered-equipment/tools/README.md#full-pinyin-in-the-japanese-128-build). Omit this key to generate them with Windows ICU. |

### Check an existing local collection

Set `$SdkSource` to the directory that contains `vendor/`. Set `$ExistingStore` to a folder of files named by their SHA-256 checksums. The commands below check the files without copying them.

```powershell
python -B tools/inputs.py --sdk-from $SdkSource
python -B tools/inputs.py --from $ExistingStore
```

To prepare a smaller SDK, use the first example below. It creates the header list that `stage.py` expects. The second example collects just the inputs for the Japanese Modernized build. Set `$OriginalStage` to a build folder that contains `source/`. You can repeat `--from` with other build folders or checksum stores as needed.

```powershell
python -B tools/inputs.py --sdk-from $SdkSource --out "$work\sdk"
python -B tools/inputs.py --stage modernized-jpn --from $OriginalStage --out "$work\one-stage"
```

Set `sdk` and `inputs` in `$cfg` to the folders you will use. A full build needs all 22 inputs. A collection for a single stage may contain fewer.

### Recreate inputs from earlier material

The [single v1.2.8 preparation command](reproduce-128.md#generate-the-stores-from-earlier-inputs) can generate the entire 22-file compilation store and 168 package inputs from the specified earlier materials. You can skip this section if you already have the 22 verified inputs. The linked component guides list the private source files needed for each generator.

| Owner | Objects | Generation route and limits |
| --- | ---: | --- |
| [QoL](../qol/research/README.md) | 4 | The three matching code images, JPN update archives and earlier QoL HUD regenerate Q14 and Q17. LF and CRLF are separate historical identities. |
| [Appearance](../equipment/layered-equipment/tools/README.md) | 4 | Local Japanese, localized and western title data regenerate the catalogs and metrics. The verifier also checks linked menu and reader sources and 22 resource paths. |
| [Valor](../weapons/charge-blade/valor/tools/README.md) | 11 | The action ledger, regional bindings, native images, W14 sources, retained trajectory samples, pre-extension Art header and timing map feed the command and resource generators. |
| [Damage display](../combat/damage-display/plugin-3gx/README.md) | 3 | Supply the original atlas. Regenerate the mesh and glyph bounds from it or collect all three files from a matching stage. The original font-to-atlas step is unavailable. |

In the example below, `$JpnBaseData` and `$JpnUpdateData` are the Japanese base and localized update data folders. The update folder must contain the expected `quest01.arc` and `core_common.arc`. `$HistoricalHud` is `core_quest.arc` from JPN QoL 1.1.12 or 1.1.13 and `$Titles` holds the game title folders. `$ValorStore` contains the generated Valor inputs. `$P7Stage` is an original P7 build folder with the three digit resources. Use the local paths for your own copies.

```powershell
python -B qol/tools/private_tables.py --config $cfg --data $JpnUpdateData --hud $HistoricalHud --out "$work\qol-data"
py -3.12 -B equipment/layered-equipment/tools/reproduce.py --config $cfg --base-data $JpnBaseData --translated-data $JpnUpdateData --titles $Titles --out "$work\appearance"
python -B qol/tools/route_maps.py --titles $Titles --out "$work\maps"
python -B tools/inputs.py --from "$work\qol-data" --from "$work\appearance\local-inputs" --from $ValorStore --from $P7Stage --out "$work\local-inputs"
```

Keep the generated files private. The [appearance](../equipment/layered-equipment/tools/build_assets.py) and [terrain](../terrain/flattened-terrain/README.md) tools need additional game resources beyond the inputs for compilation.

## 4. Compile the plugins and Life patches

Save the paths in `$cfg` first. The full Windows build compiles six profiles for each of three regions. Each of the 18 intermediate builds is called a **pilot**. The script repackages QoL and Modernized, links four final plugins each for Meadow, Feedback test.7 and v1.2.8, then rebuilds four Life IPS files. The default run verifies the v1.2.8 links. Use section 5 for the complete ZIP set.

```powershell
python -B tools/build_all.py --config $cfg --out "$work\built" --jobs 3
```

For a smaller check, run just the line you need. The first builds a single pilot, the second checks Life and the third verifies the GP patches against your game programs.

```powershell
python -B tools/stage.py --profile meadow --region jpn --config $cfg --out "$work\single" --build
python -B tools/life.py --config $cfg --out "$work\only-life"
py -3.12 -B tools/gp.py --config $cfg --exact-zip
```

For `tools/stage.py`, choose `qol`, `p7`, `modernized`, `meadow`, `feedback7` or `r2v128` for `--profile`. The separate `tools/build_all.py` accepts `all` or `r2v128`. Use `--map` to see which files a build uses without a local configuration. If you specify `--config` and `--out` but omit `--build`, the tool checks your local setup and prepares the source without compiling it.

A compiled pilot gives you `outputs/preview/MH4GMods.3gx`, object files, an ELF, a log and `verification.json`. Compare each file with the recorded hash before using it in the next step. The [QoL packager](../qol/tools/promote.py) changes the version label in the plugin header. [Modernized](../integrations/modernized/README.md) also has a repackaging step. The [Valor linker](../integrations/valor-flattened-terrain/README.md) combines the regional code for the final plugins. The [native CRO prototype](../combat/damage-display/native-cro/README.md) still lacks parts of its build process.

## 5. Reassemble the historical ZIPs

The [37 ZIP recipes](../catalog/kits.json) use 27 distinct programs from section 4 and 260 local inputs such as maps, guides and notices. The seven new v1.2.8 kits reuse existing inputs. The packer builds seven distinct final lobby archives from earlier inputs, so there are 267 distinct non-program member digests. The six GP ZIPs in section 2 are separate. Together these routes cover 43 archives.

Run `python -B tools/kits.py --check` to check the recipes alone. To try a single package, set `$HistoricalKit` to your original archive or extracted folder. The example also uses the appearance output from section 3. Omit that second `--collect` if the archive supplies everything.

```powershell
python -B tools/kits.py --only modern13-usa-azahar --collect $HistoricalKit --collect "$work\appearance\kit-inputs" --out "$work\subset"
py -3.12 -B tools/kits.py --only modern13-usa-azahar --built "$work\built" --inputs "$work\subset" --out "$work\one-zip" --exact-zip
```

The collector copies only listed resources. During assembly, the tool reads the IPS and 3GX files from the new builds. You can repeat `--collect` with a file, an archive, a matching folder or a checksum store. If files are missing, pass the partial collection and the extra sources to a fresh run.

For all 37 ZIPs, set `$KitStore` to your complete collection of 260 resources. Choose the interpreter **and** the corresponding `--writer` group. The flag selects recipes. It does not change Python's compression library.

```powershell
py -3.12 -B tools/kits.py --writer zlib --built "$work\built" --inputs $KitStore --out "$work\classic" --exact-zip
py -3.14 -B tools/kits.py --writer zlib-ng --built "$work\built" --inputs $KitStore --out "$work\ng" --exact-zip
```

Classic zlib 1.3.2 handles 36 of the 37 recipes. Only the stand-alone JPN QoL ZIP used CPython 3.14.7 with zlib-ng 2.2.4. On that installation, `ZLIB_RUNTIME_VERSION` reports the compatibility string `1.3.1.zlib-ng`. Use `ZLIBNG_VERSION` for the library version.

```powershell
py -3.14 -B -c "import zlib; print(zlib.ZLIB_RUNTIME_VERSION, getattr(zlib, 'ZLIBNG_VERSION', 'classic zlib'))"
```

The tool reopens each archive, checks the order and metadata, then compares individual files and the complete ZIP. See [what those matches prove](verification.md).

## 6. Desktop and terrain

Use Windows PowerShell, .NET Framework 4.x and the WPF assemblies. The [desktop build](../terrain/editor/README.md) documents all three historical revisions and packaging. The [export chain](../terrain/flattened-terrain/README.md) gives exact dependency versions and the private replay order.

```powershell
.\terrain\editor\build.ps1 -Distribution "$work\desktop" -Synthetic -CompileTests -AssetHosts -Pond
.\terrain\editor\package.ps1 -Distribution "$work\desktop" -Output "$work\desktop.zip"
python -B terrain/flattened-terrain/author.py stage --work "$work\author"
python -B terrain/flattened-terrain/author.py synthetic --work "$work\author"
```

For a new Terrace or Meadow export, use [`seal --readme`](../terrain/flattened-terrain/README.md#historical-package-templates) with that release's original notes. The tool compares the exact file with the original inventory.

The synthetic author check needs the [terrain dependencies](../terrain/flattened-terrain/README.md). If they are installed outside the active Python environment, add `--dependency-path $Packages` for each directory that contains them. The regular Python tests use small examples to check archive formats, paths and rollback without these optional packages.
