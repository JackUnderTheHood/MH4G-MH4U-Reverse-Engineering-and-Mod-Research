# Match TEX level lengths to the native reader

The resource table identifies an `rTexture` method at slot `+0x2C`. In these builds its entry is `J12-20715+0x100`. The start of `J12-20715` asks a child to change memory placement. Check the exact method before tracing file reads.

Read the [header and offset directory](../file-types/graphics.md) first. The format byte at file offset `0x0D` is the sizing input. Compare it with the low byte of the constructed child at `+0x24`. The encoded word at `+0x60` has a different role.

1. Treat a one-face directory as starting at 16 and a six-face directory as starting at 124. The extra 108 bytes are read into the instance. Keep their detailed meaning open.
2. Count four bytes per face and level. The offset origin is the first byte **after** this directory. Append the payload length as the exclusive end of the last span.
3. For each face, start again at level zero. Compare every adjacent difference with [row bytes times rows](storage.md). Reject a zero length, bad shape, misplaced offset or surplus tail under this stock profile.
4. With no resolution selection active, the reader requests the full payload. For a 512 by 256 one-face code-12 synthetic input with five levels, selecting a reduction of two skips 163840 bytes and requests 10752 bytes. The original dimensions stay on the instance.

## Effective title results

| Region | Loose files | Archive members | Six faces | Level spans | Distinct headers |
| --- | ---: | ---: | ---: | ---: | ---: |
| JPN | 146 | 30232 | 99 | 105621 | 192 |
| USA | 150 | 38170 | 147 | 127438 | 197 |
| EUR | 150 | 38170 | 147 | 127438 | 197 |

All 360497 spans agree, including every final level. The [survey](../../tools/texture_spans.py) checks the level lengths of all files. For each distinct 16-byte header **within each region** it also runs one reader case with the corresponding metadata. Equal headers have equal directories and payload lengths in this set. The test intercepts the payload request without copying the image into the replay.

The [aggregate results](../../formats/texture-spans.json) preserve the code histogram. The synthetic controls include changed magic, a different version, allocation refusal and lower-resolution choices. These checks cover the measured files. Unknown variants, device decoding and rendered appearance remain outside the result.
