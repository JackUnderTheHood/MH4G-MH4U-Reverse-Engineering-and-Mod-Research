# Find the row the game will use

Use [the directory totals](../../formats/font-coverage.tsv) before changing a font. A directory is one LFD member in a specific layer, use and language. The main Japanese **base** member is a comparison. The other 33 rows use the effective title view, where an updated archive takes precedence. This distinction matters for the [earlier display work](../display/type.md).

| Layer and role | Directories | Rows per directory | Distinct keys each | Pages each | Contains U+FF1F |
| --- | ---: | ---: | ---: | ---: | --- |
| JPN base main | 1 | 7,484 | 7,484 | 2 | Yes |
| JPN effective main | 1 | 21,706 | 21,706 | 6 | Yes |
| JPN effective credits | 2 | 66 | 66 | 1 | No |
| USA and EUR main | 10 | 392 | 390 | 1 | Yes |
| USA and EUR credits | 20 | 71 | 71 | 1 | No |

Each Western title has English, French, German, Italian and Spanish sets. The corresponding USA and EUR members matched by digest in the reviewed inputs. Do not extrapolate that result to other resources or locales.

## Walk a version 3 directory

Use little-endian values. Read the [file survey](../file-types/text.md) for the archive context. The measured prefix is 40 bytes. The count at `+0x08` selects **20-byte** rows beginning at the file offset in `+0x1C`. The page directory at `+0x20` immediately follows them. Its count is at `+0x0C`. Each page occupies 36 bytes. Resolve the name at page `+4` from the start of the file. Require a terminator between the end of the directory and the offset at `+0x24`. From there the remaining size is four times the value at `+0x10`. Keep the remaining words unless you can establish their role. The loader converts offsets to addresses and fills live page fields. A loaded page is unsuitable for writing back verbatim.

| Row offset | Decode this part | Consumer |
| --- | --- | --- |
| `+0x00` | Unsigned character key | Binary search |
| `+0x04` | Page in bits 0–7, X in 8–19, Y in 20–31 | Texture and UV origin |
| `+0x08` | Width in bits 0–11, height in 12–23 | UV span |
| `+0x0C` | Advance in bits 0–11 | [Spacing](spacing.md) |
| `+0x10` | Preserved | Meaning left open here |

Keep the full nondecreasing list. Start with inclusive indices zero and count minus one. Compare against the row at the **lower** midpoint. On equality, return immediately. Otherwise exclude that row and search the selected half. On a miss use the font's inline default. In a Western main directory U+002A selects index 11 over 10, reducing the unscaled advance from eight to seven. U+007E selects 95 over 96. Both advances there are eight, though the rows differ. Neither a universal first-wins nor last-wins policy reproduces these two results.

## Check the page separately

Across these 34 directories the 40 page references resolve to matching names inside their archives. This counts references. The measured pages have a single 1024 by 1024 A4 surface. Check **both** coordinates and the end of the cell. At U+73E3 in the base Japanese main font the lookup succeeds, yet both coordinates are 4095 on page one. No such escape occurred in the effective set. A sample outside a rectangle does not establish which pixels appear.

Run `python -B knowledge-base/tools/font_members.py --titles <title-root> --config <local-config>` with the [local inputs](../../../docs/rebuilding.md). It decodes the directories, traverses the search tree separately and calls the native lookup for every 16-bit key. Of 2,228,224 calls, 34,642 returned table rows and 2,193,582 returned the inline address. It also feeds all successful keys to the [leaf producer](lines.md) in 571 batches with controlled page reciprocals. It checks page and source rectangle. No atlas is exported.

Evidence includes GUF001–GUF016, FTF527, FTF757–FTF761 and HF160–HF168. The [register](findings.tsv) links each claim to its scope and inputs.
