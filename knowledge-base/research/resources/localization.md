# Native messages, locale identity and catalog transport

## Language and native message descriptors

The maintained western reader uses game language order English, French, Spanish, German, Italian as IDs 1–5, and directory tags `eng`, `fre`, `spa`, `ger`, `ita`. The common message resource is selected within that locale's archive, and indices 43–56 in its qualified common string table provide the names of the fourteen weapon kinds. This is a useful cross-check against the native equipment kind order. File ordering alone does not identify the active language. (BS005, BS006)

The native LMD reader used for equipment and common messages accepts a 36-byte header and version `0x1010B`. The 32-bit entry count at file `+0x08` must equal the caller's expected definition or message count. The words at `+0x1C` and `+0x20` locate the start of the descriptor table and end of the text region. Descriptors occupy 12 bytes, each containing a file-relative text offset, UTF-16 length and capacity in code units. Text offsets must fall after the descriptor array, length cannot exceed capacity, and the exact `length * 2` read must end inside the text region. The helper uses strict UTF-16LE decoding of the declared length. It does not rely on a NUL scan or assume that every entry is nonempty. Its synthetics demonstrate an empty entry, two names, a pointer beyond the resource and a count mismatch. (BS007, BS002)

The two western builds are compared by matching the corresponding native definition blocks rather than translating the Japanese catalog's sorted labels into foreign IDs. Armor parts have 40-byte native records. For the western weapon definitions, pointer arrays at `0x00F588A0` (ranged kinds) and `0x00F58868` (other kinds) supply separate 40-byte and 24-byte records. The reader uses grade field +4 for ranged kinds and +19 for others, and checks all five languages agree on placeholder identity. Ranged kinds 11, 12 and 16 use the 40-byte path. Both titles are required to supply the model files for selected nonzero model IDs. These constraints come from the two western images and the [appearance catalog study](../appearance/equipment.md), which describes the independently checked game item records and JPN definition reader. (BS006, BS007)

## Western compact name storage is a mod format

The appearance module designed TM5N for its own localized name transport. It has a 16-byte header with a signature, format revision 1, language ID and entry count. The supported mature table contains 8,468 labels per language. A 32-bit offset array immediately follows the header, then a UTF-16LE pool. Each offset is measured in 16-bit code units from the pool start. Identical strings share a single offset. The pool encodes a terminator after each nonempty string and rounds the total file length to a multiple of four. (BS008)

The offline parser verifies language/count, alignment, optional word hash, terminal NUL, offsets to true string starts and strict UTF-16LE decoding. It rejects offsets pointing to empty entries, an interior code unit or outside the pool. The checksum starts at 2166136261 and folds each little-endian 32-bit word by XOR followed by multiplication by 16777619 modulo 2³². This is a word-based integrity convention authored for the mod. It does not imply that a native game message file has the same integrity word. The synthetic tests exercise deduplication, language mismatch, unaligned truncation, a false checksum, interior and out-of-pool offsets, embedded NUL and five-language export. (BS008, BS002)

The optional mod file is acquired by the game's native open/size/read/release API. The reader verifies region-specific function guards. It maintains one 32-byte-aligned static cache, revalidating its complete expected contents, and publishes the active language only after an exact read and the valid header, offsets, terminator and hash. It clears the previously active language before attempting a switch. Every obtained file object is released even when open, size or read checks fail. A failed language switch therefore invalidates old references. The API uses the qualified native resource open mode `0x11`.

| Verified native role | USA v1.1 | EUR v1.1 |
| --- | --- | --- |
| Resource constructor | `0x00CFCA8C` | `0x00CFCADC` |
| Open | `0x0064C6B0` | `0x0064C6D8` |
| Size | `0x0064C82C` | `0x0064C854` |
| Read | `0x0064C714` | `0x0064C73C` |
| Release | `0x0064E68C` | `0x0064E6B4` |

The in-game cache has a narrower structural check than the offline unpacker: given a pinned file, it verifies that offsets lie within the pool and refer to nonzero code units, and relies on the expected full word hash. The reader exposes a one-based 16-bit catalog ID and accepts it only for the active language slot. Old pointer values name storage reused on the next switch. Resource ownership and error-state publication are therefore important to any independent localized reader. (BS008, BS009)

Use the [standalone verifier](../../../equipment/layered-equipment/tools/romfs_names.py) with a user-supplied generated TM5N file, the matching `--language` and optional expected `--hash`. The verifier reports structure and integrity without reading a game. For the reproducible catalog build and the native font-fit checks, use the documented [appearance tools](../../../equipment/layered-equipment/tools/README.md). These are local data transformations. They do not validate rendering, current scene ownership or actual keyboard behavior.

## Wider file coverage

This helper was built for specific equipment and common messages. To parse other LMD files, use the text count at +0x10 independently of the key count at +0x08. See the [full population and callback controls](../file-types/text.md).
