# EFL directory and live dependency rows

Use the [bounded parser](../../tools/effect_lists.py) for the surveyed ordinary form. It expects the EFL signature followed by a zero byte, version 0x30111104 and a 48-byte little-endian header. The [typed reader](../file-types/streams.md) works on a resource of 152 bytes in these builds.

## Keep four bases separate

| Base | Offset | Meaning |
| --- | --- | --- |
| File | +8 | Payload length, exactly the remaining bytes in the surveyed form |
| File | +0xC | Copied header word |
| File | +0x10, +0x12 | Two unsigned halfwords for source rows and transforms |
| File | +0x14 | The reader copies the low three nibbles |
| File | +0x20 to +0x2C | Four optional offsets |
| Payload | +0 | One 16-byte directory row per source |
| Payload | 16 times the row count | Table of four-byte payload-relative transform offsets |
| Resource | +0x68 and +0x6C | Owned payload and its length |
| Resource | +0x70 | First live dependency row. The preceding eight bytes hold stride and runtime count |
| Resource | +0x74 through +0x7A | Halfwords for source count, transform count, runtime count and transform directory offset |
| Resource | +0x7C, +0x80 | Options and the optional tail list handle |
| Resource | +0x84 through +0x90 | Four copied file offsets |
| Live row | +0 and +4 | Dependency status and separate selection flags |

The first directory word pairs a low-byte transform ID with an offset in its upper 24 bits. Shift right by eight before adding the payload base. The next three words have the same offset convention. Their low bytes select the kind, auxiliary options and secondary form. See EDF020 through EDF023 and [generator setup](../generators/selection.md).

## Verify the offsets before running a reader

Require room for all directory rows and transform pointers. Validate the original transform ID, each descriptor that will be read and each bounded name. The independent parser accepts only the measured branches. A synthetic extra-row case is deliberately outside this subset. Its low option nibble is nonzero. It adds a live row without adding a source row. The source count, live count and number of instantiated generators can all differ.

The older range J12-02473 starts at the dependency resolver. Its internal entry at +0x22C is the separate stream reader FTF524. The stream reaches the resolver after filling the object. A successful read can still leave missing dependency bits.

On release J12-02464 traverses the runtime count, frees the array from eight bytes before the exposed pointer, discards the payload and releases the tail. The original count halfwords can survive. Never walk the old count without checking the owning pointer. The [synthetic replay](../../tools/dependency_probes.py) binds, rebinds and clears both rows, then repeats the release.
