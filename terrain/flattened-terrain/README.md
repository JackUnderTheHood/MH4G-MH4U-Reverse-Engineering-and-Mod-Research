# Flattened Terrain

**Meadow 0.12.8** changes the appearance of Ancestral Steppe Area 08. It keeps the collision, monster positions and normal transitions between areas from Terrace 0.12.7.

To play, use [Valor Charge Blade + Flattened Terrain v1.2.7](../../integrations/valor-flattened-terrain/README.md) for MH4G 1.2 (JPN) or MH4U 1.1 (USA or EUR). To edit a map, start with the [desktop editor](../editor/README.md). The rest of this page explains what the pack contains and how to reproduce it.

## Scope

The pack covers **35 rooms on six maps**. Dunes has a separate file set for day and night, so the table has seven rows.

| Map | Routed rooms in 0.12.8 |
| --- | --- |
| Ancestral Steppe `m01` | 04, 06, 07, 08, 09 |
| Sunken Hollow `m02` | 01, 03, 04, 06, 07, 08, 09 |
| Frozen Seaway `m04` | 03, 09 |
| Heaven's Mount `m05` | 03, 05 |
| Volcanic Hollow `m15` | 01–04, 06–09 |
| Dunes day `m17` | 02, 03, 04, 05, 10 |
| Dunes night `m18` | 02, 03, 04, 05, 07, 10 |

Each region uses **45 files**. The complete editor export and the version that the plugin can switch on and off store quests differently.

| Files | Complete export | With the Valor switch |
| --- | --- | --- |
| 7 | One stage archive for each row above | The same seven archives |
| 35 | One archive for each listed room | The same 35 archives |
| 1 | Enemy positions in `em_data.arc` | The same archive |
| 2 | `quest00.arc` and `quest01.arc` | Two reversible VFT1 tables. `quest00.vft` holds 126 records and `quest01.vft` holds 179. |

The plugin can apply or undo all **305 quest records**. It loads the other files from separate paths. The original Area 05 in both Hollow maps and daytime Dunes Area 07 keep using the game's own files.

Stage, room and quest paths start with `data/` in JPN and `loc/data/` in USA and EUR. Enemy positions use `data/` in every region. The [transfer tool](../shared/README.md) adds `vt/` under those folders for the plugin. The Azahar and Luma3DS builds have plugin memory budgets of 10 MiB and 5 MiB respectively. The available play reports do not establish performance on a real 3DS.

## Authored revisions

The [release list](recipes/release-chain.json) records the mapping and inventory hashes for each version. In each recipe, `regional-hashes.json` gives the expected file hashes by region. The scripts and [saved plans](plans/) contain the values needed for the edits. Supply the original game files separately.

| Version | What changed |
| --- | --- |
| [0.12.2 initial](recipes/0.12.2-initial/) | The Combined 32-room layout and Steppe 0.8.2 five-room plan merge to a 47-path master. Combined owns all three actor archives. Heaven's Mount 03 updates continuous vines and both wall contact tables. |
| [0.12.2 web restoration](recipes/0.12.2-web-restoration/) | Removes private routing for Sunken and Volcanic Hollow 05, restores native web surfaces and adjusts related geometry, normals and placements. Eight routed files change. |
| [0.12.3 Dunes](recipes/0.12.3-dunes/) | Retires only two type 253 crest strips in each `m17a02d-a-w00` and `m18a02d-a-w00`, preserving both floors and all retained wall records. |
| [0.12.4 Ford](recipes/0.12.4-ford/) | Steppe 04 field revision 0.8.3 replaces the raised crossing with a bed at Y −200, keeps the channel and both banks, retires old controller-associated collision outside the playable space and preserves approach supports. The routed merge changes the two map archives and both quest sources. |
| [0.12.5 Pond](recipes/0.12.5-pond/) | Sunken 09 joins the lower floor and pond at Y 52.90819. Updates both collision floors and walls, three local models, gathering support and 52 placement Y values. Keeps the upper tiers, original water footprint and original route. |
| [0.12.6 Vista](recipes/0.12.6-vista/) | Steppe 08 raises the court to Y 1280 and preserves the rear route, 100-unit jump, higher shelf, old Area 07 and original four approaches. Rebuilds five collision layers, the model, gathering and positions independently per title. |
| [0.12.7 Terrace](recipes/0.12.7-terrace/) | Lowers the intervening shelf from Y 1740 to 1280, retaining the far climb and the central jump. Updates five source files, including placement data. Restores the original paint on the object near the waterfall. |
| [0.12.8 Meadow](recipes/0.12.8-meadow/) | Moves the stone strips into an existing grass draw call and adjusts UVs, normals and vertex lighting. Keeps all 10,590 oriented triangles, 58 draw calls and corner alpha values. Only `m01a08.arc` changes. Both quest tables are among the 44 unchanged files. |

## Local reproduction

**If you have the complete 0.12.7 Terrace transfer folder**, do step 1 and go directly to [the Meadow commands](#rebuild-meadow-from-terrace). To reproduce the earlier maps from saved plans, follow steps 2 and 3. A transfer folder contains the export ZIPs and the files needed to check them.

### 1. Prepare source and original inputs

The tested setup used CPython 3.12.14 with NumPy 2.3.5, SciPy 1.16.3, Shapely 2.1.2, Pillow 13.0.0, Capstone 5.0.7 and Unicorn 2.1.4. The software camera tools also use Windows .NET Framework, WPF and the Windows fonts.

Run these commands in PowerShell from the repository root. If Python cannot find an installed dependency, add `--dependency-path $Packages` to `synthetic` or `run`, using the folder that contains the packages. Repeat the option for each folder.

```powershell
$author = (Resolve-Path .\terrain\flattened-terrain\author.py).Path
$work = Join-Path $env:TEMP ("m4a-" + [guid]::NewGuid().ToString("N").Substring(0,8))
python -B $author stage --work $work
python -B $author synthetic --work $work
```

`stage` prepares a private copy of the tools and plans. `synthetic` uses invented coordinates to test triangle support, collision grids, triangle orientation, slopes, grass UVs and lighting. These checks run without game files.

### 2. Produce initial desktop plans and merge

Build the historical 0.12.2 editor and 0.12.3 editor with `-AssetHosts` as described in the [editor instructions](../editor/README.md). Register all original inputs through the listed `MH4T_*` environment variables. A rebuilt executable is a fresh binary identity. The original 0.12.2 binary has SHA-256 `311528b0221c386f9b1f38a55fed71b7ac6c7794c3cc3c4e106e032db36fa58d`.

- The 0.12.2 `BuildAreas` authoring host with output directory `exports/Areas-v0.12.2` and mode `all` rebuilds Combined and the Dunes predecessor inputs. The saved `combined-0.12.2-steppe081.mhset` identifies the intended 32-room design and actor base. A selected `PlanExport` invocation also accepts the exact plan.
- Use the 0.12.2 `PlanExport` host with `plans/steppe-0.8.2-lit04.mhfield`, a new output directory `exports/Steppe-Fields-v0.8.2`, `all` and `both`. This regenerates the independent Steppe support and raised bridge companion for both platforms. The native actor ownership rules for the combined master prevent this Steppe export from replacing the combined placements.
- Run the [initial assembler](../shared/README.md) for each region against the produced Combined 41 and Steppe nine-path public ZIPs. It selects the six Steppe map files while preserving the three actor archives from Combined, validates all 47 resulting digests and tests the canonical historical ZIP identity.
- The private web-restoration hosts have source under `authoring/web-restoration`. The `build.ps1` and `repair.ps1` in the staged workspace take `-Editor` and an expected assembly hash. For a fresh source build at version 0.12.2, use its recorded SHA-256 and qualify the generated resources against the preserved handoff hashes. The `Rebuild` host omits the two Hollow 05 rooms from the approved plan. The `inputs.py`, `Restore` host and `stage.py` reproduce the native web surface/normal corrections, retaining unrelated edited placements. Their historical audit exercises both original and changed source records.

After one new `Rebuild` and `Restore` pass has produced `local/stock-webs-122/run1` and `local/stock-webs-122/repair1`, run the staged `web-restoration/verify_one.py --reference PRIVATE_HISTORICAL_WEB_HANDOFF`. It compares the actual newly rebuilt resources and both original fallback rooms with the preserved complete and delta archives. It recomputes the canonical ZIP digests in memory, so it does not need another copy of the full 45-resource package. The earlier two-build determinism and wider CPU reader audit are separate historical checks.

The original initial transfer inventory also contains a private premerge bundle and ancillary research evidence. An initial 47-file master can be rebuilt and checked without the premerge, but a completely sealed historical transfer may require the archived owner-provided private assets and evidence. For this reason, `attach` accepts a hash-matched predecessor directly. It checks and copies its original mapping and the three regional complete masters into the private workspace. `--full` additionally checks and copies every file listed by that inventory.

### 3. Replay the ordinary area revisions

For Dunes, the two regional desktop exports must be present under `exports/Areas-v0.12.2/Dunes` and `exports/Areas-v0.12.3/Dunes` in the private workspace. Generate the later one with the 0.12.3 editor's `BuildAreas` host in `dunes` mode. For Ford, the two regional field exports must be under `exports/Steppe-Fields-v0.8.2` and `exports/Steppe-Fields-v0.8.3`. The latter is generated with the 0.12.4 `BuildFord` host in `release` mode, using the previous 0.8.2 field plan. Alternatively, generate the authored 0.8.3 Lit04 plan with `PlanExport` in both platforms. The two handoff scripts independently compare the relevant stage archives, room exports and the global placement data instead of replacing a whole unrelated quest archive.

For Pond, use the optional `BuildPool.exe` built with the 0.12.4 editor's `-Pond` option. It compiles the `0.12.5-pond` code, which replaces only the required three existing helper files and adds the local pond geometry pass and entry point. The handoff program takes the host executable and the pinned Ford complete master and generates both quest-source corrections.

For each revision, first produce and `seal` the required earlier exports or use `attach` to copy them from a verified private transfer folder. The names in the first column are the exact values for `run --revision`.

| Revision | Required earlier versions | Extra input |
| --- | --- | --- |
| `0.12.3-dunes` | 0.12.2 web restoration | Both Dunes desktop exports |
| `0.12.4-ford` | Dunes | Both Steppe field exports |
| `0.12.5-pond` | Ford | `--host` pointing to `BuildPool.exe` |
| `0.12.6-vista` | Pond | No extra desktop export |
| `0.12.7-terrace` | **Both Pond and Vista** | No extra desktop export |
| `0.12.8-meadow` | Terrace | No title tree or code images required |

For Dunes through Terrace, supply `--title-root` with the original unencrypted title tree and `--jpn-code`, `--usa-code` and `--eur-code` with all three matching decompressed update images. The desktop editor can also open extracted RomFS folders.

#### Rebuild Meadow from Terrace

Set `$TerraceFolder` to the folder containing `SHA256SUMS.txt`, `mapping.json` and the `Azahar/` directory with all three regional Complete ZIPs. A single ZIP is insufficient. Use the `$work` folder prepared in step 1. Skip `attach` if you already built and sealed Terrace there. Set `$MeadowReadme` to the original `README.md` from the Meadow handoff. The final command needs that file to match the historical release exactly.

```powershell
python -B $author attach --work $work --revision 0.12.7-terrace --input $TerraceFolder
python -B $author run --work $work --revision 0.12.8-meadow
python -B $author seal --work $work --revision 0.12.8-meadow --readme $MeadowReadme
```

Vista's author source `issue_v.py` rebuilds the terrain and placements from Pond. Terrace's `issue_t.py` compares both Pond and Vista, then generates the new terrace geometry, collision and supported positions. Meadow's `issue_m.py` applies the selected `weave_m.py` lighting and material projection to the Terrace master and checks oriented faces and all preserved records. The [software preview](authoring/reports/room-geometry/lab/look_d.py) compiles the two room viewers directly from C# source. The Vista camera tool lists the room model and sky in `preview.txt`. It does not reproduce the game's weather, motion, shader exposure or GPU pipeline.

`seal` checks every file on the original list. It copies the verified notes, verifier and checksum list where needed. See [which notes to supply](#historical-package-templates). A different compression stream can change a ZIP hash even if its contents match. Keep that result separate for comparison. To check an existing output, use `run --check` with the same revision and inputs.

### 4. Integrate and validate

Use the [regional transfer tools](../shared/README.md) to compare the complete export, the changes and the rollback for each region. Create the plugin files for the matching platform. Supply the resulting ZIP and file report to the matching plugin and package build.

Leave the original game paths intact so the switch can load the original maps. A change takes effect on the next fresh quest departure. Keep game archives, extracted assets, code images, compiled programs and generated packages outside the repository. The recipe inventories list hashes and filenames so you can check private copies.

## What the checks cover

### Earlier checks and play reports

The 0.12.4 desktop suite recorded 132,555 assertions. A separate run covered 50,791 of those checks for portable terraces.

The Pond check reopened nine ZIPs and 135 regional routes, with 15 replacements and 120 equal predecessor files. Vista and Terrace checked the five collision layers, native query pairs, regional placement/support and every staged regional archive. Meadow compared 10,590 directed triangles and 66 paired software camera views. The linked Meadow integration also recorded 305 quest reversals, 355 failure/repeat cases and 53 Area 08 quest controls. The player reported that the Area 08 lighting and earlier features worked in the Meadow release. An earlier JPN report confirmed climbing at one spot in Heaven's Mount 03 after the 0.12.2 wall fix. These reports cover only the areas, actions and setups tested.

### Offline checks during migration

For the migration, the three desktop source revisions, historical author hosts and Pond compiler were rebuilt locally. The 0.12.4 editor passed 24 synthetic and saved-plan checks. Actual author geometry and shade helpers passed an asset-free synthetic check. Seven standard-library tests passed, including independent regional identity-chain and resource scope checks. Missing predecessors were refused with no output.

The rebuilt 0.12.2 editor opened copies of the Combined and Steppe plans and produced the same files as the historical exports. All three initial 47-file ZIPs also matched the recorded SHA-256 hashes.

For each region, the web restoration tools rebuilt the edited rooms and restored the two original rooms. `verify_one.py` compared every file with the preserved copies. All nine ZIP hashes matched. The migration ran this process once per region. It did not repeat the earlier second build or the full CPU reader audit.

All six versions from Dunes through Meadow were rebuilt for all three regions. Dunes and Ford used verified desktop exports. The Steppe plans used by Ford were also rebuilt separately. Each complete file list matched its historical SHA-256.

| Replayed transfer | Verified inventory SHA-256 |
| --- | --- |
| 0.12.3 Dunes | `0593539529009109a8d6d811525845e66bc3f4d8d6cb982df36140c677aadcd9` |
| 0.12.4 Ford | `6754cd4125465f77011630698f40c512ae583721a159a3c0ad1a2b19bc2fcc01` |
| 0.12.5 Pond | `532723d1a2dfd4de4179a2cb859eed6110c282d650e50c184a52e81655e1de33` |
| 0.12.6 Vista | `20f979ee9c3ce1467533f7512888495de00078926a565a27d466b4772692df19` |
| 0.12.7 Terrace | `0979086958ecb49a879901fea7fcbddc53344e4e215a260d61d62c4cad8cd175` |
| 0.12.8 Meadow | `a1ce5fa410ea99d92c10d0ab6169c08d11f2c8ebc040a7dc824c0c0f9c1d90fe` |

The SHA-256 of Meadow's rebuilt `mapping.json` is `a3bd15d5bd96d41b073ed7fdca14320f020fd22fef7659bb75f2f6c0e003aa8c`. Each region's main visual MOD is 462,622 bytes with 744 remapped faces.

All **270 file copies** matched the preserved release data byte for byte (45 files × 3 regions × 2 platforms). The checks also reversed the quest edits in each layout. Only `m01a08.arc` differs from Terrace. Independent checks of the complete file lists and rollback passed for Dunes and Ford too.

These results cover the files that the tools produced. They cannot tell us how a new plugin will run or how lighting will look in the game. The checks used copies of the tools and kept the original projects unchanged.

[Knowledge base](../../knowledge-base/topics/component-bridges.md) · [Build and verification](../../docs/rebuilding.md) · [Evidence status](../../docs/migration-status.md)

## Historical package templates

For the first six recipes, through Vista, `seal` can fill in a missing `README.md` from the matching `README.historical.md.in`. For [Terrace](recipes/0.12.7-terrace/README.md) and [Meadow](recipes/0.12.8-meadow/README.md), the pages here are for readers. Use the original notes for the specific revision when sealing a new export.

```powershell
python -B $author seal --work $work --revision 0.12.7-terrace --readme "$TerraceFolder/README.md"
```

You can omit `--readme` if the original `README.md` is already in the output folder. The tool checks the SHA-256 recorded for that filename in `inventory.sha256`. It stops if any file differs, even if the only difference is a line ending. Keep an unmatched export for comparison. To use an existing predecessor, `attach` still accepts its verified mapping and the three regional Complete ZIPs.

See [the release chain](recipes/release-chain.json) and [the route verifier](../shared/README.md). References in historical templates point to files inside each release archive.
