# From an MEF member to a live row

A motion effect file links a numeric request to an effect description. The suffix is `.mef`, the class is `rMhMotionEffect` and the ARC type is `0x148B6F89`. Use [the dispatch table](../../formats/dispatch.tsv) to locate the class in each executable. File offsets below start at the beginning of the decompressed member.

## Read the member

Require the four-byte MEF signature with its trailing zero and version byte 9 at offset 4. Read the little-endian row count at 8. The file length must be exactly 12 + 72 × count for these inputs. The first row starts at 12. A row index and an effect request ID are different numbers.

| Within a row | Read | Use |
| --- | --- | --- |
| +0x00 | Byte | Optional bit selector for the motion lane gate |
| +0x03 | Byte | Resource category on the row-driven path |
| +0x04 | Halfword | Request ID used in the reverse map |
| +0x06 and +0x08 | Two halfwords | Group and variant. The tested record-driven dispatch uses the low variant byte |
| +0x0A | Signed halfword | Joint key in the attachment path |
| +0x18 | Three binary32 floats | Local position. A world point requires a transform |

The strict reader rejects trailing data, repeated keys and keys outside the measured signed-compatible range. A separate native test supplies duplicate ID 1002. The third row replaces the first in the map, while both allocations survive until cleanup. Preserve that distinction when diagnosing edited files.

## Follow allocations

J12-23454 requests a 136-byte instance. J12-05461 loads the member. Each J12-05458 result has an 88-byte allocation, with the 72-byte row at +8 and an auxiliary pointer at +0x50. Keep the live header separate from the file header.

1. Read count and pointer capacity at +0x70 and +0x74. The measured capacity rounds up to a multiple of 16. Check the pointer array at +0x7C.
2. Read the reverse map pointer at +0x80 and halfword length at +0x84. The length is the highest key plus one. Even the empty control has one cell.
3. J12-05460 takes the instance and ID. Check the ID against the map length. Read the halfword. A missing entry holds 65535. A valid index must be below the row count. The result points to the row **object**. Add eight to read the file layout above.
4. J12-05463 releases the rows through J12-05459 and clears the table. Its direct call leaves the containing storage intact. The deleting wrapper J12-05462 releases that too.

## What was verified?

| Effective edition | MEF files | Rows | Map halfwords | Lookup calls |
| --- | ---: | ---: | ---: | ---: |
| JPN | 365 | 7,562 | 713,177 | 7,927 |
| USA | 405 | 8,090 | 732,321 | 8,495 |
| EUR | 405 | 8,090 | 732,321 | 8,495 |

Each has one empty file. The maximum count is 87 and the highest request ID is 9,033. The check compares every loaded row, every reverse map cell and the result for every key plus one miss per file. It also verifies one row destructor call per row. Repeated directory members count separately.

Use [mef_members.py](../../tools/mef_members.py), [the counts](../../formats/motion-effects.json), [synthetic tests](../../../tests/test_mef_members.py) and MXF001–019. For the actor-side mapping continue with [the two resource banks](binding.md).
