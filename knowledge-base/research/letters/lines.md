# From text to a chain of leaves

J12-18905 takes a layout, text pointer and count in R0 through R2. A node supplies a leaf pointer at `+8` and a link at `+0x14`. Keep separate counts for inputs and occupied nodes. The layout stores its next node at `+0x4C`, last used node at `+0x50` and current line start at `+0x54`. Three plain nodes cap the ordinary three-character test even when five characters were requested. Reserve enough nodes for **all** selected copies before entering the producer.

## Follow one horizontal character

1. Resolve the slot at layout `+0x64` and the [font row](directories.md). Use the page directory only if the page number is below its count. Otherwise use the inline page at font `+0x7C`.
2. In the controlled A case the row advance is 7. Requested size 8 and reciprocal 1/16 yield 3.5. The pen begins at X 2. Tracking adds 1, so the new pen X is 6.5. With pivot 0.5 the original leaf begins at `−(2 + 0.5 × 3.5) = −3.75`. Neither the pen change nor the final leaf width is the atlas cell width.
3. The two page terms at `+0x1C` and `+0x20` add 2 to the base width. Adding twice the term at `+0x14` turns height 13 into 17. The resulting rectangle is 5.5 by 17. Independently, page `+0x0C` and `+0x10` scale the four atlas values to the UV window.
4. The leaf stores a text tag at `+4`, position at `+0x10`, dimensions at `+0x20`, window at `+0x30`, four colors at `+0x40` and control bits at `+0x58`. A later record producer receives the body beginning at leaf `+0x10`. Keep the two bases separate.

## Budget copies and breaks

The style pointer is at layout `+0x48`. J12-24289 receives that pointer plus eight. Count set bits 24 through 27 at the **outer** style's `+0x5C`. With all four set the producer uses five leaves. The four shifts, in order, use signs (+,+), (−,+), (+,−), (−,−) and one style color. The unshifted original comes last with two pairs of corner colors. J12-18956 copies a body while clearing its fourth word and preserving the destination's upper 24 control bits. J12-18969 copies a twelve-byte prefix. This explains why tags and order fields need independent checks.

Bit 29 is a wrap switch. With it set, equality at a line limit fits. For two A inputs the tests compare horizontal pen values 6.5 and 11, or vertical values 18 and 33. Lowering a boundary by 0.125 triggers the corresponding break. If the very first character exceeds the limit it can start a new line immediately. The three copy masks in these tests all give the same pen result.

J12-18906 records maximum travel, resets the active coordinate and advances to the next line or column. Direction three uses the vertical path. For horizontal lines J12-18898 subtracts the gap from each leaf X in mode one and half the gap in modes two and four. In the two-character fixture the gap is 242.5, computed as 256 minus the current pen X after subtracting one trailing tracking term. Modes zero and three keep X. A, LF, B and A, CR, LF, B lead to the same final pen in the test even though the longer sequence reserves one extra group of nodes. This differs from [measurement](spacing.md).

Read GUF050–GUF090 in the [register](findings.tsv) for field directions. These checks stop at CPU records. They do not establish clipping, stroke appearance or visible output.
