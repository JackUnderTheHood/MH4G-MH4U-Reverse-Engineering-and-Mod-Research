# Terrain Editor

Use **Terrain Editor 0.12.4** on 64-bit Windows to preview a map, edit the ground with brushes and save your work as a small project file. To play on the finished Meadow maps, see [Valor with Flattened Terrain](../../integrations/valor-flattened-terrain/README.md).

## Open your first map

1. Start `TerrainEditor.exe`. Choose **Sources…** and select your region and your original RomFS folder or unencrypted title root.
2. If the editor cannot locate the update, choose **Code…** and select the matching decompressed update image. USA and EUR can share identical map files, so the editor also checks the code.
3. Open a copy of a [saved plan](../flattened-terrain/plans/) in its workspace. Review the preview and keep the original plan for comparison. The [0.12.4 guide](docs/Guide.md) walks through the controls and the Steppe crossing.
4. Choose a region and a platform. Export to a new folder outside the game. Changing regions makes the editor recalculate the edits from that region's original archives.

The editor covers the Ford revision. For Pond, build the optional 0.12.5 compiler. Vista, Terrace and Meadow have [separate tools](../flattened-terrain/README.md).

## Build and asset-free tests

Open PowerShell at the repository root. The build uses the .NET Framework 4.x compiler and WPF assemblies that come with a compatible Windows x64 installation. You can build the editor without Python, the .NET SDK or a NuGet restore. Choose a short, fresh work path.

```powershell
$work = Join-Path $env:TEMP ("m4t-" + [guid]::NewGuid().ToString("N").Substring(0,8))
.\terrain\editor\build.ps1 -Distribution "$work\desktop" -Synthetic -CompileTests -AssetHosts -Pond
.\terrain\editor\package.ps1 -Distribution "$work\desktop" -Output "$work\TerrainEditor-0.12.4.zip"
```

The packaging script reopens the ZIP and checks `TerrainEditor.exe` and `Guide.md` against the build. If you only need the editor, keep `-Distribution` and omit the optional switches.

| Switch | What it builds or runs |
| --- | --- |
| `-Synthetic` | Runs 24 checks with sample archives, interpolation examples and saved plans. No game files are needed. |
| `-CompileTests` | Builds the regression program that needs private game files. |
| `-AssetHosts` | Builds `PlanExport` and the authoring tools for that editor revision. |
| `-Pond` | Builds `BuildPool.exe` with the 0.12.5 Pond changes. |

Only `-AssetHosts` is available for the earlier editor versions. To recreate the original Combined layouts, use 0.12.2.

```powershell
.\terrain\editor\build.ps1 -Revision 0.12.2 -Distribution "$work\desktop-0122" -AssetHosts
.\terrain\editor\build.ps1 -Revision 0.12.3 -Distribution "$work\desktop-0123" -AssetHosts
```

The 184 files in `src/` come from the original 446-file 0.12.4 snapshot. To build 0.12.2 or 0.12.3 the script substitutes files from `history/` and omits two later Ford classes. The new build can produce a different executable hash. If a test checks the exact original executable, supply your archived copy. Check any fresh build by comparing its exported files with the originals.

## Original game inputs

For interactive editing, use **Sources…** as described above. For repeated exports, set these variables in your local PowerShell session. [Source.cs](src/Source.cs) checks the complete update image against its expected hash.

| Variable | Value |
| --- | --- |
| `MH4T_JPN_SOURCE`, `MH4T_USA_SOURCE`, `MH4T_EUR_SOURCE` | Individual original region directories |
| `MH4T_JPN_CODE`, `MH4T_USA_CODE`, `MH4T_EUR_CODE` | Matching decompressed update images |
| `MH4T_TITLE_ROOT` | Optional common unencrypted Nintendo 3DS title directory |
| `MH4T_ROMFS_ROOT` | Optional extracted RomFS parent containing title ID directories |
| `MH4T_AZAHAR_MODS` | Optional overlay parent, for read-only conflict checks |
| `MH4T_TEST_OUTPUT` | Fresh private directory for asset-dependent test output |

## Authoring and export

These project files store your edits and settings. You still need the original game archives when you reopen a plan.

| Extension | Contents |
| --- | --- |
| `.terrain` | Sparse edited ground heights, protection masks and source identity |
| `.mhfield` | Multi-room Steppe layout, revision and optional lighting and placement settings |
| `.mhice` | Frozen Seaway grade, lighting and placement base |
| `.mhset` | Selected terrain rooms, per-room shape and light settings, and the companion placement base |

To export a saved plan from PowerShell, set the source variables and use the program in the **PlanExport** folder. The four arguments are the plan, a new output directory, the region (`JPN`, `USA`, `EUR` or `all`) and the platform (`Azahar`, `Luma3DS` or `both`).

```powershell
& "$work\desktop\PlanExport\TerrainEditor.Tests.exe" `
  .\terrain\flattened-terrain\plans\steppe-0.8.3-lit04.mhfield `
  "$work\steppe-ford" all both
```

If Windows reports that a path is too long, try a shorter output parent. As an alternative, the wrapper below assigns that parent a temporary drive letter and removes the alias when it finishes or fails. Use `T` only if the letter is free. The parent folder must already exist.

```powershell
.\terrain\editor\export-plan.ps1 -ExportHost "$work\desktop\PlanExport\TerrainEditor.Tests.exe" `
  -Plan .\terrain\flattened-terrain\plans\steppe-0.8.3-lit04.mhfield `
  -Output "$work\steppe-short" -Region all -Platform both -ShortDrive T
```

### Repeat the desktop regression

Several executables share the name `TerrainEditor.Tests.exe`. The one at the build root runs sample checks. The one under `PlanExport/` exports maps. Use `asset-tests/` for the full regression.

Build with `-CompileTests` and set four private paths before running the example.

| Variable | What to provide |
| --- | --- |
| `$OriginalExports` | Folder containing [54 earlier exports](tests/exports.json) for M1, Steppe, Seaway, Combined and Mount. The list gives their names and hashes. |
| `$PrivateConfig` | A [local configuration](../../config.example.json) with three absolute update code paths. |
| `$Titles` | The original unencrypted title tree. |
| `$ExtractedRomFS` | The extracted RomFS root. |

Keep `$work` short and outside all input folders. Allow enough space for copies of the fixtures and new exports.

```powershell
python -B terrain/editor/tools/regression.py --desktop "$work\desktop" `
  --exports $OriginalExports --config $PrivateConfig --title-root $Titles `
  --romfs-root $ExtractedRomFS --work "$work\trial"
```

The [runner](tools/regression.py) verifies and copies the fixtures, then starts the program under `asset-tests/`. Read `trial/output/result.txt` for the results. Keep the fixture copies, generated archives and screenshots private.

The test program also accepts `--areas-only`, `--seaway-only`, `--lighting-only`, `--terraces-only` and `--levels-only`. These options go to the executable itself. With no arguments it runs the full suite.

## Evidence

The migration rebuilt all three editor versions, the optional Pond compiler and the authoring and test programs. Version 0.12.4 passed the 24 checks that need no game files.

With private inputs the full 0.12.4 suite repeated **132,555 assertions**. A separate `--terraces-only` run repeated 50,791 of those checks. Do not add the two counts. The first lighting export failed with a long path. On the test machine a 42-character work path succeeded. The offscreen WPF tests covered selected controls, picking, undo and preview rendering. Interactive use still needs a separate check.

Each regional scan found 139 areas with collision and 134 static models. The same 36 models in each region emitted triangle-strip count warnings. The original indices were preserved. Two areas (`m06a00` and `m14a00`) have empty or unsupported MOD streams. Three (`m12a00`, `m16a00` and `m21a00`) have no dedicated visual member. A readable collision mesh does not establish visual editing support.

The rebuilt `PlanExport` program opened copies of these plans and read the original game files for each region.

| Saved design and desktop source | Verified real export result |
| --- | --- |
| M1 0.4.1 `.terrain`, 0.12.4 editor | All 12 archive payloads across three regions and both platforms match the historical exports. Schema, sparse edits, masks and geometry/edit checksums match. |
| Steppe 0.8.2 Lit04 `.mhfield`, 0.12.2 editor | All 54 payloads across the six regional/platform exports match. The saved plan checksum remains `bb5dff3e0778f63a1270488af449e8140d702f629c060fa409584d9a04634a4e`. |
| Steppe 0.8.3 Lit04 `.mhfield`, 0.12.4 editor | All 54 payloads across the six outputs match. The saved plan checksum remains `571af68312864a0c2811aef1d53056a9e06051d864fb4474e0203bd94628e310`. |
| Combined 0.12.2 `.mhset`, 0.12.2 editor | All 123 archive payloads across the three Azahar outputs match. Combined owns the three actor files used by the initial Flattened Terrain merge. |

Two ZIP files can have different hashes even when every file inside matches. The [transfer checker](../shared/README.md) reports both results. The short drive alias was tested and removed. All checks ran offline, without installing a mod or starting the game.

[Knowledge base](../../knowledge-base/topics/component-bridges.md) · [Build and verification](../../docs/rebuilding.md) · [Evidence status](../../docs/migration-status.md)
