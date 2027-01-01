# Models, materials, shaders and effects

Numbers below are byte offsets in decimal unless prefixed by 0x. Use the [table of fields](../../formats/native.tsv) to find test names and object bases. The [dispatch table](../../formats/dispatch.tsv) supplies per-region loading and cleanup methods. A successful CPU check is not an image comparison.

## MOD and MRL

A model can be empty. Two MOD files per region have no parts and occupy 132 bytes. The synthetic empty model uses an allocator that returns null for zero-sized arrays. All other measured models have a part directory that fits before the vertex stream. For these E6 files the end of the index region is the word at 60 plus twice the word at 16 minus two. Check both the part's strip extent and its material selector. A stride or selector taken from another vertex format is unsafe. The [map studies](../maps/README.md) describe the particular position, normal, UV and bounding data edited there.

The version-32 MRL file has a 28-byte header, 76-byte texture entries and 60-byte material entries. The texture entries lead with either zero or 0x241F5DEB. Requiring the nonzero value alone passes only 589 of 11,919 Japanese files. Do not discard a zero entry and shift later indices. The word at material +52 is a four-byte aligned in-file offset following the fixed tables. The pair at +48 and +56 is either both zero or a bounded length and aligned start.

## Shader identity and texture layout

The value at MRL +16 agrees with the word at +8 in the regional MFX file, 0xCEC1AA61. The material reader also compares that value against a manager field at +0x202C. A one-bit mismatch fails in the replay. The manager value is supplied by the test. The shared number does not prove where the manager obtained it or that the renderer selected a given shader.

MFX is carried as `.lfx`. Its two halfwords at +4 and +6 are 52 and 100. Each regional file has 796 slots. The first is zero and the second begins just after the directory. For the synthetic file, transfers of 44, 20 and 448 bytes split at the tested section boundary. The reader kept the directory at the returned block plus 40. No shader binary or source is included.

For TEX, separate the low six bits of word 8 from two 13-bit dimensions. The high nibble at word 4 distinguishes the observed two-dimensional and cube cases. The mip directory starts at 16 in a single-face file. A six-face file has 108 additional bytes before a directory at 124 with six times as many offsets. Across 99 Japanese and 147 US and 147 European cube files, the distance between matching levels on adjacent faces is constant within a file. Preserve the additional bytes. They are not a mip directory. The [layout studies](../resources/layouts.md) cover a particular atlas and ETC1A4 transparency. Do not apply their codec to every texture.

The separate PTX class uses suffix `.ptex`. The [failed-allocation test](streams.md) demonstrates why its return alone cannot prove usable graphics state. Verify the installed pointer, upload, binding, draw order and final image independently.

## Animation and effect links

Each LMT v67 file has a u16 count at +6 and nullable u32 offsets at +8. The 67,240 populated slots across all three builds point to 16-byte aligned clips. After the 56-byte clip header, bound the 36-byte track table, variable key material and event root separately. Each event root has four 72-byte descriptors. The runs follow the four descriptors in order. The sum of the second words of the eight-byte runs in **each group** equals the clip position count. A position count alone supplies no frame rate.

A tiny motion probe uses four combinations of bits 24 and 25 at clip +48. Bit 24 skips conversion of track data and basis offsets. Bit 25 skips conversion of event child offsets. The clip directory, track base and event root still convert. Neither bit was set in the populated stock slots. This is a reader behavior test, not a stock variant count. See [animation editing](../resources/animation.md) for the previous normalized relocation checks.

EFL uses a 48-byte header and the tested payload byte count equals file size minus 48. Respect the 16-byte alignment and the count bound. The table count does not prove a model dependency can be opened. EAN has a separate 16-byte header. Its 32-byte rows lead to variable lists of 24-byte records. For [MEF and its reverse map](../effects/motion-rows.md), the observed extent is 12 plus 72 times the count. CCL uses 64-byte records after byte 16. CTC's two counts account for 72- and 96-byte rows after byte 60. These formats serve different roles even when an archive carries them together. Compare [the effect case history](../ring/README.md) before changing brightness, sorting or attachment.
