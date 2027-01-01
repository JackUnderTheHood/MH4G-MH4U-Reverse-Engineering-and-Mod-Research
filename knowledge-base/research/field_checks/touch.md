# Follow the sample pointer and the counter decision

## Touch history

HF035 uses the header as its origin. A different address holds sample zero. At JPN 0x0067E774 the [pad path](../display/native.md) adds 0xBC to the pad, then calls J12-23983. With that pointer H and a lookback d, read the word at H +0xC4. Subtract d. If the result is negative, add 32 once. The return is H +4 plus six times the resulting index.

| Pad offset | Meaning | Bytes |
| --- | --- | ---: |
| +0xBC | Prefix before sample zero. Contents unresolved | 4 |
| +0xC0 | 32 touch samples at stride six | 192 |
| +0x180 | Current index | 4 |

The pad reads the first two halfwords of the selected sample. Leave the final two bytes uninterpreted. All 1024 legal index and lookback pairs returned the expected row in each program. Index zero and lookback 33 returned H minus two. The test compared the address without reading from it. Check both inputs before computing a sample in another tool.

## Arena setup

J12-17087 clears exactly 0x1960 bytes at town +0x10660. A tag of 100 selects desk kind six. Controls at 0, 99, 101 and 255 select five. Both routes select family two and write 13 to the byte at town +0x9788. The first of two display requests carries a one and the other carries a zero. The test checks the destination, guard words, service arguments and transfer. No UI was opened.

The transfer at entry +0x144 ends this path. A later prologue past the literal pool lies inside the same surveyed interval. Keep its behavior separate.

## Rank selection

J12-17281 uses town in R0 and a destination desk in R1. The live cursor comes from the town desk. The calculation uses column +0x14 and row +0x15. The seven tested widths, indexed by kind, are 4, 4, 3, 4, 3, 5 and 3. Compute `column + row × width` and retain the low byte. The write at JPN 0x009C45A8 stores a halfword at destination +0x1A. The [earlier check](../display/menus.md) stopped at the next instruction to read the result.

For kinds 2, 3 and 4, active ordinals 3, 4 and 3 have a special confirmation route. A failed admission returns 3. A success sets +0x1C0. The next ordinal can select +0x1C1 instead. Ordinary accepted selections can return one without either latch. Controls include a previous 0xFFFF halfword, overflow input, a blocked permission bit and a modeled rejection. These distinguish output width, ordinal and destination from what ultimately appears on a display.

See WCF011–013, WCF055–062 and the [bounded probes](../../tools/field_checks_probes.py).
