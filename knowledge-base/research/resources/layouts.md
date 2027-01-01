# LYT record layout and shared atlas authoring

Both the appearance and QoL projects use an original layout-record walker with the six record sizes below. The appearance variant requires layout revision `0x70C`; its file header is at least `0x30` bytes. At `+0x28` is the file-relative start of an ordered record stream. Each record begins with a 32-bit kind, and `0xFF` ends the walk. The same six sizes were independently used by the quest atlas collision check. (BS001, BS021)

| Kind | Size | Qualified authoring role |
| ---: | ---: | --- |
| 0 | `0x6C` | Sprite |
| 1 | `0x38` | Transform |
| 2 | `0x28` | Group |
| 3 | `0x7C` | Text |
| 4 | `0x30` | Sized native record, semantics not expanded here |
| 5 | `0x88` | Sized native record, semantics not expanded here |

Named records have a 32-bit key at `+0x08` and a file-relative name offset at `+0x0C`; a zero pointer permits unnamed children. The authoring key is the standard CRC32 result over the ASCII name, complemented to 32 bits. A nonempty name must pass this key check. The native group registration tables use the same keys. For two equipment comparison panels, the appearance code compared the 30 groups in each layout against 12-byte registration records in JPN at `0x00DDCDB0` and `0x00DDD974`. This tests layout order against the executable's binding table. (BS001, BS007)

## Text records have structural dependencies

A cloned text record receives an appended, two-byte-aligned UTF-16LE string and terminator. Fields `+0x14`, `+0x18`, `+0x1C` hold its file-relative string pointer, length and capacity. The author's qualified inputs use lengths representable by their BMP characters. The native position, size and box fields are separate: the writer changes glyph size at `+0x20/+0x24`, anchor position at `+0x30/+0x34`, box size at `+0x3C/+0x40` and text color at `+0x4C`. Sprite records have position at `+0x14/+0x18`, dimension at `+0x20/+0x24`, four normalized UV values at `+0x30`, RGBA corner words at `+0x40..+0x4C`, material marker at `+0x5C` and texture slot at `+0x60`. The last marker fields are also checked by the quest layout tools. (BS001, BS022, BS023)

The row writer clones a record from a verified group with an explicit sibling anchor. A text row also consumes one implicit transform. For this reason it increments both text pool count at header `+0x1C` and transform count at `+0x10` for each new text record. Each new sprite increments header `+0x14`. Some grid objects have unnamed sprite children under a named transform; the writer uses the correct child and inherited color when adding a sibling. Copying a deep child next to a text record could expose it to native glyph cleanup. The writer uses anchor depth for those cloned sprites.

To relocate without shifting legacy string offsets, the tool appends new names and text, appends a new record table at four-byte alignment, includes the sentinel and a new group-offset table, and patches header `+0x28/+0x2C`. The reparse verifies the sequence of all previous records including unnamed descendants and compares the complete original record bytes. This preserves the existing data and the new record ownership structure. Native relocation and group setup in the Item Box establish the runtime consumers separately. See [appearance menu ownership](../appearance/menus.md). (BS001)

The synthetic layout case clones a text row, verifies its pointer, string and displaced Y coordinate, and rejects an invalid name pointer or truncated layout. (BS002)

## Alias registration for supplemental layouts

The supplemental hall palette writer verifies each group against a 12-byte native setup row consisting of a hash, flags and size. It derives a distinct name and corresponding key, retaining the two latter words. The ten groups are sourced from layout order. Two texture aliases and one layout alias make the added group set independent of another resource consumer; the writer confirms all other record names, kinds and offsets are unchanged, and the layout length stays equal. Registration table starts are `0x00DE0818` in JPN and `0x00DFF050` in the checked western path. The fixture verifies an appended layout and preserved original resource. Actual scene-lifetime ownership is addressed in the [appearance menus](../appearance/menus.md) and [archive study](archives.md). (BS003, BS002)

## Quest sprite atlas bounds

The quest feedback writer determines where texture space is unused by following the LYT's texture directory at header `+0x24`, with count at `+0x0C`. Directory entries are eight bytes, with a name offset in the second word. A known atlas must occur exactly once in each of ten layout files. Each sprite whose texture slot matches that binding contributes its UV rectangle. The tool rejects nonfinite UVs, negative rectangle dimensions, any overlap of these sprite bounds with a proposed cell or one-pixel gutter, and any proposed new key already present in a layout. A resource census and a texel alpha test are separate prerequisites.

The inspected atlas is 512 × 512 ETC1A4, format byte `0x0C` at `+0x0D`, with 20-byte header. The dimension field at `+0x08` uses width bits 6–18 and height from bit 19. Its 8 × 8 tiles contain four 4 × 4 blocks; a block has eight bytes of alpha, followed by eight bytes of color. The local alpha nibble index is `4 * (x mod 4) + (y mod 4)`, with decoded alpha expanded by 17. The generator verifies all proposed cells and their gutters are empty before writing, then reads back exact alpha levels at every edited coordinate. Original and new node keys are distinct. A second invocation on its already occupied output is refused. The fixture includes native-looking UV overlap and short layout-list failures. (BS021, BS022)

The [Q17 atlas tool](../../../qol/tools/q17_feedback_atlas.py) emits the raw member only. It refuses an output path that overwrites a supplied input, requires ten distinct input layout paths and supports a verify-only run. The corresponding [private table extractor](../../../qol/tools/private_tables.py) uses texture/material markers and opaque-span boxes to identify a specific native sprite. It includes neighboring texels for linear filtering and treats horizontally repeated frame sprites separately. Its conservative fallback uses the full rectangle when the source format or rectangle cannot be established. These bounds are CPU-derived hints, not a measurement of final pixels. The broader [QoL sharpness study](../qol/04-sharpness.md) discusses presentation and player observations.
