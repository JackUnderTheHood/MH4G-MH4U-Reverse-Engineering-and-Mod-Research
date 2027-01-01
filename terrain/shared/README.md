# Regional transfer and rollback tools

Use [transfer.py](transfer.py) to check an export and prepare the files that the Valor terrain switch loads. It needs only the Python standard library. It leaves the game and plugin untouched.

## What goes into a pack?

A complete transfer has **45 files per region**. There are 7 stage archives, 35 room archives, 1 enemy placement archive (`em_data.arc`) and 2 quest archives. With the terrain switch, the two quest archives become reversible VFT1 tables. The game still loads the original Area 05 in both Hollow maps and Area 07 in daytime Dunes.

Choose the correct region even when two files have the same contents. The European (`EUR`) and North American (`USA`) editions of MH4U have different title IDs.

| Command | What it checks or creates |
| --- | --- |
| `compare-exports` | Compares the files inside two ZIPs and reports each ZIP's hash. |
| `verify` | Checks that the delta changes the earlier export into the new one and that rollback restores the earlier files. |
| `route` | Writes a new ZIP with the paths and quest tables the switch uses. It can also write a file report. |
| `verify-routed` | Recreates the switched files and compares them with a preserved release. By default it checks both platforms. |

## Check and prepare Meadow

Run PowerShell at the repository root. Create a fresh private `$work` folder as shown in the [build guide](../../docs/rebuilding.md). The example uses JPN. For USA or EUR, change `--region` and use that region's files throughout.

1. Set `$TerraceZip` to the previous 0.12.7 Complete ZIP. Set `$CompleteZip`, `$DeltaZip` and `$RollbackZip` to the corresponding 0.12.8 Meadow ZIPs.
2. Set `$TitleRoot` to the original unencrypted title tree. The tool reads the two regional quest archives with the matching update applied. If you already have the effective original RomFS, substitute `--stock-romfs $RomFS` for `--title-root $TitleRoot`.
3. Run `verify` first. If it passes, use `route` for `Azahar` or `Luma3DS`. Use a new output filename for each run.

```powershell
$MapHashes = (Resolve-Path .\terrain\flattened-terrain\recipes\0.12.8-meadow\regional-hashes.json).Path
python -B terrain/shared/transfer.py verify --region JPN --metadata $MapHashes `
  --parent $TerraceZip --complete $CompleteZip --delta $DeltaZip --rollback $RollbackZip
python -B terrain/shared/transfer.py route --region JPN --platform Azahar --metadata $MapHashes `
  --complete $CompleteZip --title-root $TitleRoot `
  --output "$work\routed.zip" --report "$work\descriptors.json"
```

The prefix is `load/mods/<title ID>/romfs/` for Azahar or `luma/titles/<title ID>/romfs/` for Luma3DS. Inside it, the plugin reads `data/vt/` or `loc/data/vt/`. The report lists each file's SHA-256, size, map, room and FNV-1a check. Supply the ZIP and report to the matching plugin build. This ZIP alone cannot switch maps.

### Compare with an earlier release

For an independent check, set `$OfficialDir` to the preserved regional folder containing `data/` and, where applicable, `loc/`. Set `$OfficialManifest` to its original file report. Keep these separate from the new outputs. To compare two complete desktop exports directly, set `$GeneratedZip` and `$HistoricalZip` to those two files.

```powershell
python -B terrain/shared/transfer.py verify-routed --region JPN --metadata $MapHashes `
  --parent $TerraceZip --complete $CompleteZip --delta $DeltaZip --rollback $RollbackZip `
  --title-root $TitleRoot --official-dir $OfficialDir --official-manifest $OfficialManifest
python -B terrain/shared/transfer.py compare-exports --generated $GeneratedZip --expected $HistoricalZip
```

If verification fails, check the region, update and recipe first. The converter rejects unexpected archive contents, unsupported quest layouts, partial rollbacks and mismatched source hashes.

## Why early versions have 47 files

The first 0.12.2 export combined 41 files from Combined with 9 from Steppe. Three actor archives occur in both. `assemble-initial` keeps the Combined copies and adds the six Steppe stage and room archives, for 47 files. The web restoration returned both Hollow Area 05 rooms to the game and changed eight other files. `verify-web-restoration` checks the move from 47 files to 45. See the [terrain history](../flattened-terrain/README.md).

## Checks without game files

```powershell
python -B -m unittest discover -s tests -p test_terrain_transfer.py -v
```

The seven tests use small sample archives and v005 quests. They cover the eight revisions, overlapping files, restored rooms, three regions, both platform layouts, VFT1 edits and reversals, repeated operations, file comparisons, wrong inputs and rollback.

## Checks with original files

All three initial 0.12.2 ZIPs matched their historical hashes. The changes and rollback for 0.12.3 Dunes and 0.12.4 Ford passed in every region.

For Meadow, all 270 copies across six region and platform combinations matched the preserved bytes, sizes, SHA-256 and FNV-1a checks. Each region had **126 records in `quest00.vft` and 179 in `quest01.vft`**. Both tables matched Terrace and reversed exactly. The only change was `m01a08.arc`.
