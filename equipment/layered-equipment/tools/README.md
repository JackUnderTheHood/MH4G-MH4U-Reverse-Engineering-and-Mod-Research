# Local appearance data tools

These tools generate the equipment catalog, names and menus. They can also inspect a saved appearance file. To try them **without game files**, start with [the small example and tests](#synthetic-example-and-boundary-tests).

## Requirements

Use Python 3.10 or later with assertions enabled. For exact archive checks, use CPython 3.12 with classic zlib 1.3.2. The generators need [matching game programs](../research/native-interfaces.md) and unencrypted resources from your copy. They never connect to an emulator or edit a save.

Run the commands in PowerShell from the repository root. Set `$work` and `$cfg` as in the [build guide](../../../docs/rebuilding.md), then load the paths to your three game programs.

```powershell
$GameCode = (Get-Content -LiteralPath $cfg -Raw | ConvertFrom-Json).code
```

Set `$JpnBaseData`, `$JpnUpdateData` and `$Titles` to your local folders as described below. Use a new or empty directory outside the repository for each output. Keep the entire output private.

### Japanese catalog and Auto layout

Provide the stock Japanese base `data` directory, including `core_common.arc`, `core_lobby.arc` and model archives, and the supported translated/update `data` directory with its own Common/Lobby archives and remaining model archives. The original generator recognizes their message/font hashes before resolving equipment definitions and model compatibility.

```powershell
python -B equipment/layered-equipment/tools/build_assets.py jpn --code $GameCode.jpn --base-data $JpnBaseData --translated-data $JpnUpdateData --out "$work\appearance-jpn"
```

The output includes `catalog_entries.inc`, `head_catalog.json`, `generation.json`, and `data/tm5_lob_ja.arc` and `data/tm5_lob_zh.arc`. These contain game-derived names, equipment data and layouts. Treat the entire generated directory as private.

### Full Pinyin in the Japanese 1.2.8 build

The [stage tool](../../../tools/stage.py) generates two private tables from the Japanese base catalog. One indexes equipment names. The other groups candidate characters by syllable. The [rules](pinyin-rules.json) pin the catalog, manual corrections and both final digests. The older initials table alone cannot reproduce the full input method.

To verify the tables before compiling, set `$Catalog` to the catalog file with the exact SHA-256 listed in the rules. Use the [tested Windows ICU setup](../../../docs/development-environment.md).

```powershell
python -B equipment/layered-equipment/tools/full_pinyin.py --catalog $Catalog --out "$work\phonetic"
```

If system transliteration differs, supply the matching `pinyin-search.inc` and `pinyin-compose.inc` in one private directory and set `pinyin` in the local build configuration to that directory. The stage checks both and verifies the completed catalog, menu and appearance sources after insertion. Leave the key empty for normal generation. See [the input method studies](../../../knowledge-base/research/keyboard/) for the search and composition checks.

### Western catalog and localized layout

Set `$Titles` to the folder containing both the base and update title directories. The RomFS reader expects native base and update title structures under the supplied root, such as `00040000/00126300/content/00000000.app` and `0004000e/00126300/content/00000002.app` for USA. The EUR base and update use the corresponding `00126100` tree, with the supported update content `00000000.app`. Only the selected region is opened.

```powershell
python -B equipment/layered-equipment/tools/build_assets.py western --region usa --code $GameCode.usa --titles $Titles --out "$work\appearance-usa"
python -B equipment/layered-equipment/tools/build_assets.py western --region eur --code $GameCode.eur --titles $Titles --out "$work\appearance-eur"
```

The generated directory includes `inventory.inc`, `western.inc`, `metrics.inc`, `short_forms.inc`, `catalog_reader.inc`, five regional `core_lobby.arc` files and five `data/tm5_names.dat` files. It also contains private catalog and layout diagnostic output. The inventory uses integer name references and loads the actual locale from the matching RomFS table at runtime. The name tables are validated by readback and contain deduplicated UTF-16 strings.

[messages.tsv](messages.tsv) contains appearance labels in the five Western languages. [start-baseline.tsv](start-baseline.tsv) contains the earlier START labels and help text used to check how words fit. By default the tool applies the [later appearance labels](menu-revisions.json) and [regional START changes](../../../qol/settings/western-revisions.json), then checks labels at 192 units wide.

Use `--early-menu` for the earlier 128-unit check. To check another reviewed set of 32 labels, set `$StartLabels` to its TSV path and add `--start-labels $StartLabels`. The generation report records which revision the tool used. The [profile list](../../../catalog/stages.json) selects the revision that goes into each plugin.

Each of the ten Western font tables has 392 rows but only 390 distinct characters. The asterisk and tilde each appear twice. The first check rejected all ten tables because it assumed every character was unique. Using the last recorded width for each repeated character reproduced the original measurements, compact names and inventory. The tests reject other duplicate patterns.

### Hall pigment extension

The supplemental hall pigment archive is constructed by cloning the native home `ui415` group and its two color textures into the generated lobby archive, with new `tm415` group names. Supply the matching locale's home-map archive and the same regional code. The generator checks the ten native palette group entries and preserves existing compressed streams.

Set `$LobbyArc` to the generated lobby archive and `$HomeMap` to the home map archive for the same language. This example uses the Japanese game.

```powershell
python -B equipment/layered-equipment/tools/build_assets.py palette --region jpn --code $GameCode.jpn --lobby $LobbyArc --home-map $HomeMap --out "$work\hall-jpn"
```

This produces `core_lobby.arc` and `palette.json`. Use the matching region, language and hall hooks. The [Modernized build](../../../integrations/modernized/README.md) also needs the Shared Adapter, QoL, Life, GP, damage display, START menu, hooks, libraries and quest resources. Generating an appearance catalog alone does not build a ZIP.

## Inspect local generated files

The native western `TM5N` name table is identified by the magic `TM5N`, version 1, active language ID and count 8,468. Each 32-bit offset selects a nonempty NUL-terminated UTF-16 string in the pool. The pool is aligned to four bytes. The runtime guards the file and verifies the word-wise FNV hash against the generated reader's specification. Inspect a private name file and optionally supply that expected hash.

Set `$NameFile` to an English `tm5_names.dat`. For another locale, replace `eng` with its language code. The optional `--hash` accepts a decimal or hexadecimal value.

```powershell
python -B equipment/layered-equipment/tools/romfs_names.py $NameFile --language eng
```

Set `$AppearanceCopy` to a backup of an [MTG1 appearance file](../research/persistence.md). Use `--slot 1`, `--slot 2` or `--slot 3` to match the character you selected in the game. The tool handles the conversion to the zero-based internal slot. Its JSON reports which bank is valid and how many looks are stored. It omits character names and equipment details. It leaves the file untouched.

```powershell
python -B equipment/layered-equipment/tools/mtg1.py $AppearanceCopy --slot 1
```

## Synthetic example and boundary tests

The following example generates a small name table in memory, checks deduplication, reads it back and prints the independently invented data. Its count is intentionally different from the game's pinned count. No game file, font or saved character is used.

```text
python -B equipment/layered-equipment/tools/synthetic_demo.py
python -B -m unittest discover -s tests -p "test_layered*.py" -v
```

The tests use a sample NCCH RomFS tree. They check ARC archives and unchanged compressed data, LYT row copies and bad pointers, the hall palette, message layouts, labels in five languages and catalog groups. They also cover text width, damaged TM5N data, MTG1 revision wrap, recovery from the second bank, unknown formats and file boundaries.

The tests check how the tools read and write data. Hooks, screen layout, hardware and gameplay need their own checks.

## Verify all three modern regional sets

Run with CPython 3.12 and classic zlib 1.3.2 from the root. The Japanese translated input is the matching localized update. The western title root contains both titles and their updates. All outputs are private.

```powershell
py -3.12 -B equipment/layered-equipment/tools/reproduce.py --config $cfg --base-data $JpnBaseData --translated-data $JpnUpdateData --titles $Titles --out "$work\appearance-all"
```

The command checks the three update images and recreates four private build inputs. It compares two menu and reader pairs after normalizing line endings. It also adds the home palette to each lobby, then compares 12 lobby archives and ten name files with Modernized 1.3.

The output includes `source/` for intermediate work, `local-inputs/`, `kit-inputs/` and `verification.json`. Give the two input folders to the corresponding collectors in the [build guide](../../../docs/rebuilding.md). Changing the compressor can change the hash of a ZIP even if the files inside match. To recreate the earlier menu separately, use `build_assets.py western --early-menu`.
