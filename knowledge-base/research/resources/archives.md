# ARC containers and localized resource selection

## Version contracts are reader-specific

The examined ARC dialects share a 12-byte header and directory entries of 80 bytes. The header contains a four-byte signature, 16-bit revision and count, and a 32-bit reserved field. An entry contains a 64-byte name field, type key (`+0x40`), compressed length (`+0x44`), an expanded-length-and-flags word (`+0x48`) and stored offset (`+0x4C`). Offsets are file-relative. The ordinary resource identity is the pair of name and type key. A reader selecting by name alone requires evidence that its exact requested names are unique. (BS001, BS011, BS020)

The format assumptions differ across maintained code and older qualification utilities.

| Reader | Qualified input | Size and compression policy |
| --- | --- | --- |
| [Appearance archive reader](../../../equipment/layered-equipment/tools/layout.py) | MH4G/MH4U v19 | Low 24 bits are expanded length. Preserves upper byte; tolerates trailing alignment bytes inside the packed extent when the zlib stream itself is complete. |
| [Valor resource selection](../../../weapons/charge-blade/valor/tools/resource_headers.py) | MHXX v17 | Low 28 bits are expanded length, upper nibble must be 4. Selected names must be unique. Rejects every byte after the zlib end inside the packed extent. |
| Archived W14 structural reader | Selected MHXX v17 and MH4G v19 bank | Low 28 bits are expanded length, upper nibble is 4 or 2 respectively. A 32 MiB guard limits expansion. Requires exact single-stream consumption. |

The broader v19 lobby inputs include both `0x20` and `0xA0` upper-byte flags. The W14 reader's accepted flags and trailing-byte rules therefore describe its specific input bank. The 24-bit and 28-bit masks agree when the additional size bits are zero; they must be chosen from the actual admitted dialect. The v19 appearance reader requires each member to begin at or after the previous packed member's end. The older W14 reader checks the index boundary and each individual extent, so an independent interval-overlap check is appropriate if using that reader outside its pinned banks. (BS001, BS003, BS011, BS020)

Bounded inflation requests at most the declared size plus one byte, verifies the length and completed stream, and rejects unconsumed compressed input. The strict variant additionally rejects unused bytes after the stream. The difference matters for legitimately padded v19 resources. Both directory extent checks and decompression checks are needed. Names carried by the archive are resource keys. The old structural scanner used numeric output filenames, and the maintained W14 reader does no filesystem extraction at all.

## Preserve compressed identity separately from decoded identity

The lobby replacement writer copies the original header and directory, then every gap and trailer in the old physical stream order. It recompresses only designated typed members, writes their new packed/expanded lengths, preserves upper flag bytes and adjusts later offsets. A complete reparse checks identical typed directory order, the same intervening gap contents, the original unmodified compressed streams and the new decoded payloads. The synthetic archive test resizes one resource, verifies an unrelated compressed stream and rejects a short directory, an overlapping offset and a false declaration of expanded length. (BS001, BS002)

An older W14 writer has an extra alignment contract. Its replacements preserve the following stream's modulo-16 position by filling the difference between old and new compressed lengths. Removing a selected stream retains its original length modulo 16 as padding. New entries are aligned to 16 and appended after existing payloads. This is specific to that writer's admitted bank. It reconstructs the directory and reparses typed members so that the expected decoded data and every untouched compressed stream agree. The historical motion insertion experiment also compared the accepted parent archive and all 190 other members. (BS016, BS025)

The appearance palette builder is a different append-only case. It extends the directory for three additional members and aligns the retained payload region to 32. All stock streams receive a common offset displacement and retain their existing lengths, flags and compressed contents. New aliases are verified with the layout reader and their independent payloads. A synthetic fixture exercises the old content and new layout after reparse. (BS003, BS002)

For a reproducible replacement, record the input archive hash, qualified revision, exact ordered typed keys, each affected member's decoded identity, each unaffected compressed identity, offset/alignment constraints and a read-back of the new archive. A compressor version change can preserve the expanded data while changing compressed streams. The repository's [appearance build guide](../../../equipment/layered-equipment/tools/README.md) records the supported Python and zlib version for its pinned reproduction. Whole-archive identity is a separate check from file validity.

## Loader order is part of the resource dependency graph

Historical Valor test.38 contained two serialized effect resources in the quest bank, while their newly referenced models were in the later weapon bank. The cached resource identities existed together after load, but the consumer's affected model pointers were null. JPN archive walker `0x00BA5C74` visits entries through `0x00BA5F14` in table order. EFL importer `0x0023A85C` resolves row dependencies while admitting each entry. Model resolver `0x00239F64` sets status bit `0x10` when the requested dependency is unavailable. A native owner initialization rejected the affected active row and emptied its generators. A previous fixture supplied models prematurely and thus passed despite the real dependency failure. (BS024)

Test.39 moved both intact EFL payloads after their dependencies in the W14 bank. The ordered offline replay again failed the earlier arrangement with the observed missing-row statuses, then admitted six and nine generators respectively in the corrected arrangement. Existing 197 weapon and 293 quest compressed streams were preserved. This demonstrates that eventual cache membership cannot certify admission at an earlier boundary. The separate [GP ring resource study](../ring/resources.md) records a related typed EAN dependency-order failure.

## Regional localized filesystem reader

The maintained [RomFS reader](../../../equipment/layered-equipment/tools/romfs.py) handles the inspected unencrypted western base and update content. It checks the NCCH signature, unencrypted-format bit and expected program identity. The two RomFS extent values use 512-byte units; the supported IVFC layout places level 3 after the first 4 KiB block. Its 40-byte metadata header establishes directory and file-table offsets, sizes and the data origin. File records have a 32-byte fixed prefix followed by UTF-16LE name bytes rounded to four-byte alignment. Relative data offsets and lengths are 64-bit. Directory name records use a 24-byte fixed prefix. (BS004)

Every read has an exact length. The parser refuses out-of-range paths, odd byte counts for UTF-16, excessive parent traversal, duplicate full paths and path components that would create traversal or separator ambiguity. It stores only bounded extents. Resource lookup prefers the update member if that exact path exists, falling back to the base otherwise. The model inventory spans both directories and normalizes the qualified localized prefix. Separate locale folders allow language-specific shared and lobby resources to be selected without mixing titles. (BS004, BS005)

The synthetic filesystem fixture exercises one readable four-byte resource and a rejected oversized file name. It establishes the selected metadata reader's bounds and lookup behavior. It does not verify every IVFC layout, cryptographic integrity tree, native loader permission or encrypted content format. The native game continues to own actual resource acquisition.
