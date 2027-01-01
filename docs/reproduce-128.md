# Reproducing Valor Charge Blade + Flattened Terrain v1.2.8

The current source profile is `r2v128`. A clean local build reproduced three regional pilots, four final plugins and seven ZIPs. The six separate platform kits contain 560 members. The Japanese dual-platform kit repeats 132 members. None of the original executable products went into the build.

**What you need depends on the task.** Read the source and use the research database without a game. For a matching compile, bring the three programs, toolchain and 22 private inputs. For ZIPs, add the 168 resource inputs. The longer procedure below can regenerate those stores from earlier material. A retail installation alone is insufficient.

## Quick checks

Use PowerShell at the repository root. Keep local configuration, SDK, extracted files, generated tables and all outputs outside this tree. Use a short writable work path on a data drive. Set `$Python312` to CPython 3.12 with classic zlib. Leave assertions enabled. Each output root must be new.

```powershell
& $Python312 -B tools/release128.py --plan
& $Python312 -B tools/stage.py --profile r2v128 --region jpn --map
& $Python312 -B tools/impact.py --hooks r2v128 --region usa
& $Python312 -B tools/kits.py --check
& $Python312 -B -m unittest discover -s tests -p test_release128.py
& $Python312 -B -m unittest discover -s tests -p test_resource_inputs.py
```

The plan lists the identities and sizes in the two input stores, the three generated source files and seven final lobby revisions. It contains no data to install. For the full toolchain, see [the environment record](development-environment.md).

## Short route with prepared stores

Make a private copy of [config.example.json](../config.example.json) and save its path as `$cfg`. Set `code.jpn`, `code.usa` and `code.eur` to the decompressed, unmodified update programs. Use absolute paths. Match each SHA-256 in [targets.json](../catalog/targets.json). JPN uses MH4G 1.2 with title suffix `0011D700`, USA uses MH4U 1.1 with `00126300` and EUR uses MH4U 1.1 with `00126100`.

Set `arm_bin` to the compiler directory and `sdk` to the verified private SDK root. Set `inputs` to the [22-file store](../catalog/local-inputs.json). Each filename is the full SHA-256. Set `$KitInputs` to the equivalent resource store and `$Build` to a new folder. To obtain either store, use the next section or the [earlier material instructions](rebuilding.md#3-supply-private-inputs).

```powershell
& $Python312 -B tools/build_all.py --config $cfg --out $Build --profile r2v128 --jobs 2 --kit-inputs $KitInputs
& $Python312 -B tools/release128.py --built $Build --kits "$Build\kits"
```

Omit `--kit-inputs` and `--kits` to verify compiles and links alone. Adding `--kit-inputs` requests all seven exact ZIPs. The standalone verifier reads the actual products again, including each ZIP member and its relationship to the newly linked plugin. Run it even if an earlier build receipt is available. For other compiler profiles or historical ZIP writers, use [the complete build instructions](rebuilding.md).

## Generate the stores from earlier inputs

Start from the private configuration above. `inputs` may be empty for this step. Set `$Recipe` to a new JSON filename and `$Prepared` to a new output directory. Write the recipe template and fill in **absolute paths**. The [private source manifest](../integrations/valor-flattened-terrain/resources.json) lists the expected hashes.

```powershell
& $Python312 -B tools/prepare128.py --example | Set-Content -LiteralPath $Recipe -Encoding UTF8
```

| Recipe key | What to supply |
| --- | --- |
| `titles` | Unencrypted title root with `00040000` and `0004000e`. Use the three base titles and matching updates. The Japanese update used here includes the verified Chinese localization. The bounded reader checks program IDs and filesystem bounds. |
| `meadow` | Meadow 0.12.8 transfer root containing `Azahar/` and the three regional `Complete45` ZIPs. See [how to build it from Terrace](../terrain/flattened-terrain/README.md#rebuild-meadow-from-terrace). |
| `donors` | A JSON array of earlier private resource roots, individual files or ZIPs. Supply two distinct W14 archives and seven earlier quest archives. See the table below. |
| `seven_zip` or `dust` | Use one and leave the other empty. Set the former to the actual `7z` executable. The latter accepts an existing, checked 1,054-byte private compressed stream. |
| `compilation.atlas` | The 540,672-byte digit atlas from the P7 guest source. [The glyph tool](../combat/damage-display/plugin-3gx/tools/glyph_inputs.py) can read it from the P7 merge source ZIP and write a three-file hash store. Use the file matching the `atlas` digest. |
| `compilation.commands` | MHXX Valor Charge Blade style command ARC. The parser accepts one pinned 138-member resource and reads the 116 contexts directly. |
| `compilation.w14` and `compilation.common` | The original MHXX `player/quest/w14.arc` and `player/quest/com.arc` resources for the supported build. |
| `compilation.xx_text`, `xx_rodata` and `xx_cro` | Original MHXX text and read-only data segments and `roPlayerQuest14.cro`. These supply specific gauge parameters. |
| `compilation.samples` | The test.60 private sampling report. Only the three pairs of chest-local wrist positions in `test60_sheathe_shape_reference` are consumed. |
| `compilation.timing` | Earlier Hunter Art timing map used by the Meadow build. The existing extension reads the `tables` array. |
| `compilation.art_jpn` and `art_west` | The two 4,726-byte versions of `valor_art_data.hpp` before the Art timing extension. The western input is shared. |

### Which archives count as donors?

The [donor list](../integrations/valor-flattened-terrain/resources.json) uses paths below RomFS. For a directory or ZIP, supply a plain relative path, a region prefix such as `usa/`, or the matching `load/mods/<title>/romfs/` prefix. A directory can also hold SHA-named files. The loader checks only registered names and content hashes.

| Earlier material | Distinct donors | How it was used |
| --- | ---: | --- |
| Valor W14, Japanese and western | 2 | Retain the private Charge Blade archive for each family. Borrow only the three common Art slots, motion cues, sample groups and effect dependencies for the other weapon archives. |
| Japanese and translated `tm5_qst` and five localized `core_quest` archives | 7 | Use the earlier revision after the recovery effect was integrated and before the Art HUD moved out of the Charge Blade group. Neither the current release nor the later repaired quest archives match these input hashes. |

The checked local sources were the earlier Recovery test.12 generation tree and its pilot headers. The W14 donors also match the later unchanged Meadow resources. Western source weapons are identical across all 16 slots in these title revisions. An early Art builder interchanged the two western title labels. The present builder selects by the [verified title IDs](../catalog/targets.json), reads both titles and checks every resulting path independently.

### Run the full preparation

```powershell
& $Python312 -B tools/prepare128.py --config $cfg --recipe $Recipe --out $Prepared
& $Python312 -B tools/build_all.py --config "$Prepared\build.json" --out $Build --profile r2v128 --jobs 2 --kit-inputs "$Prepared\resources\kit-inputs"
& $Python312 -B tools/release128.py --built $Build --kits "$Build\kits"
```

The first command creates a new configuration. It never edits the supplied configuration. Its `verification.json` records the donor hashes and four groups of compilation inputs. See `resources/verification.json` for each region's asset path and generation method. These reports and the new configuration stay private.

For just the resource store, [resources128.py](../tools/resources128.py) also runs independently with `--config`, `--titles`, `--meadow`, one or more `--donors`, `--seven-zip` or `--dust`, and `--out`. It needs the three code images for the equipment catalogs. To repeat only the appearance step, run [reproduce.py](../equipment/layered-equipment/tools/reproduce.py) with `--config`, `--titles` and `--out`. The optional `--base-data` and `--translated-data` arguments still accept the two older Japanese trees together.

## What the generators do

The 22 compilation inputs are unique by content. Each individual build uses 15 for Japan or 17 for a western title.

* **Valor, 11.** The [command reader](../weapons/charge-blade/valor/tools/valor_contexts.py) recovered 747 ordered rows, including disabled entries. Every field agreed with the earlier private action ledger. A separate 88-byte window finds each of 44 table references per western image. One window starts at the table because earlier references change by region. The other 43 use context on both sides. All 88 results agree with the older binding record. These are data references. No function grade changes here. [The other generators](../weapons/charge-blade/valor/tools/README.md) rebuild hit, saw, gauge, sheathe and Art headers and three red-shield overlays.
* **Layered equipment, 4.** Japanese catalog and three western includes. The title reader and the earlier two-directory Japanese route produced the same data. The primary build generates both Japanese phonetic tables at the source insertion points. A pinned pair is accepted if system transliteration differs.
* **QoL, 4.** Seven rotation groups contain 84 advanced quests. Q17 uses the stock `ui202` sprite list and the modified sword cells from the two earlier Japanese quest donors. Both languages give the same table as the historical QoL archive. Using unmodified textures changes the sword bounds. The historical LF and CRLF forms of each table count separately.
* **Damage, 3.** The original digit raster stays private. From that single source, the [mesh and crop generator](../combat/damage-display/plugin-3gx/tools/glyph_inputs.py) reproduces both remaining files. In each of 50 outline tiles, full-size bounds include every nonzero A4 texel plus one pixel of padding. A compact sample is covered when the four source alpha nibbles sum to at least three. Neighboring thresholds of two and four missed three and one records respectively. This identifies a working rule for these images. The earlier rasterizer and its font preparation remain unavailable. The 6,464-byte mesh contains 100 outline and fill quads and one full-plane quad. Its digest and all 100 crop records match.

The 168 distinct pack inputs cover 65 Japanese and 106 paths per western region. These counts exclude the executable.

| Source or operation | Distinct inputs | Check |
| --- | ---: | --- |
| [Meadow transfer](../terrain/shared/transfer.py) | 85 | Preserved 42 map or room archives per regional family plus one shared enemy resource. Rebuilt Meadow itself from the prior Terrace masters. |
| Quest position edits | 4 | Derived the two VFT tables per family from the matching original and edited quests. |
| Title backgrounds | 30 | Verified six map archives in each of five languages for both western programs. |
| Equipment names | 5 | Rebuilt language-specific private name files. |
| [Hunter Arts lobby](../equipment/layered-equipment/tools/outfit_lobby.py) | 7 | Add the title, two background sprites and eight text lines to Modernized. During final packing add the appearance row and two more backgrounds. |
| [Common Arts](../weapons/charge-blade/valor/tools/common_arts.py) | 28 | All 15 non-W14 weapon routes per region. Within each regional family, slots 04 and 15 produce identical archives. Each output preserves unedited streams. |
| [HUD and Slide effect](../weapons/charge-blade/valor/tools/quest_arts.py) | 7 | Move 12 HUD children to the health group, rebase one root and three transform references and replace one compressed effect stream. |
| W14 donors | 2 | Passed through byte for byte. Their earlier authoring chain is a private prerequisite. |

The Slide fix is sensitive to compressed length. Plain zlib level 9 produces 1,062 bytes for the corrected payload. The original position has room for 1,054. The verified route uses 7-Zip Deflate level 9, 258 fast bytes and one pass. Rewrapping the raw stream and checking the decoded payload reproduces the original 1,054 bytes. The ZIP writer for the final kit uses classic zlib separately.

## Independent results

The initial check built the three pilots, linked the four programs and packaged the results in separate fresh directories. A second run used one command. The longer procedure then started from another reviewed candidate copy with no prefilled input-store path. It rebuilt the 190 input files, verified each against the earlier private collection and compiled with the newly prepared stores. The last comparison read the original packages separately.

| Link | 3GX bytes | Image through BSS | Rounded charge | Margin above the 1 MiB floor |
| --- | ---: | ---: | ---: | ---: |
| Universal Azahar | 3,322,968 | 3,974,000 | 3,977,216 | 3,710,976 |
| JPN Luma | 2,064,080 | 2,439,768 | 2,441,216 | 4,096 |
| USA Luma | 1,778,448 | 2,429,520 | 2,433,024 | 12,288 |
| EUR Luma | 1,778,704 | 2,429,776 | 2,433,024 | 12,288 |

The [verifier](../tools/release128.py) reads all four section sizes from the 3GX header. The image adds 256 bytes. The historical rule adds 4,096 and clears the low 12 bits, even on an exact page boundary. From the 5 MiB Luma or 10 MiB Azahar block, subtract that charge, `0xA9000`, 8,192 and 1 MiB. The remainder must still cover 1 MiB. The last column shows the amount above that floor under this formula. **This is a static build limit.** It cannot measure peak live heap or stack usage. Japan has only one page of margin.

The universal link overlays mutually exclusive regional BSS. It needs a 636,176-byte pool and saves 996,992 bytes compared with adding all three banks. The partial object of each region matches its single-region counterpart. Only the first bank retains two unprefixed SDK callbacks. This explains why the western renamed symbol maps differ when the same region links alone.

| Kit | Members | ZIP bytes | SHA-256 prefix |
| --- | ---: | ---: | --- |
| JPN Azahar | 66 | 68,836,530 | `aef5707caf76c61c` |
| JPN Luma | 66 | 68,232,439 | `93577b756778267c` |
| USA Azahar | 107 | 80,732,610 | `87f5c2615b8d1df8` |
| USA Luma | 107 | 80,007,408 | `d250b25522c47cc1` |
| EUR Azahar | 107 | 80,732,610 | `489e8c7c7b48483a` |
| EUR Luma | 107 | 80,007,434 | `eb7a426b010dd77c` |
| JPN both | 132 | 137,070,927 | `db0414ce15fd62b2` |

All 78 pinned pilot artifacts (28 + 25 + 25), four ELF and 3GX pairs, seven ZIP files and all 692 member reads matched exactly. Check the full digests in [stages.json](../catalog/stages.json), [releases.json](../integrations/valor-flattened-terrain/releases.json) and [kits.json](../catalog/kits.json). Temporary paths in diagnostic maps and compiler logs are outside those comparisons.

## Interpreting a match

A byte match preserves known behavior and defects. Review the [quest manager fields](../knowledge-base/research/quests/terrain-policy.md) and [damage ownership cases](../knowledge-base/research/projectiles/fallback.md) before reusing the terrain selector or the special fallback for siege damage. The build verifies neither gameplay nor visible output. It makes no changes to an installed application, a save or the published package.

If the command stops early, compare program digests first, then SDK paths, source resolution, table hashes and pilot objects. Compare the partial and renamed objects before investigating the dispatcher. If every member matches but a ZIP differs, check Python, compression library, member order and per-entry metadata. Keep failed receipts and rerun in a new directory.
