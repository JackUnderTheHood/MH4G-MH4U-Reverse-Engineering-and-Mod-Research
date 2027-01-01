# Motion key widths, duration and value

Treat motion codes as entries in the transform table. The same number in the [scalar table](cursors.md) can denote a different payload.

| Transform code | Bytes | Duration | Value |
| --- | ---: | --- | --- |
| 1, 2 | 0 | Constant | Four inline descriptor words |
| 3 | 16 | Last word | Three floats |
| 4 | 8 | Final halfword | Three unsigned halfwords with a range block |
| 5 | 4 | Final byte | Three unsigned bytes with a range block |
| 6 | 8 | Top byte | Four signed 14-bit lanes |
| 7 | 4 | Top nibble | Four seven-bit lanes with a range block |
| 11, 12, 13 | 4 | Top nibble | One selected axis and the fourth component |

Code six places the first returned lane at bit 42, followed by bits 28, 14 and zero. Sign-extend each 14-bit field and divide by 8,192. Code seven starts at bit 21 and descends in seven-bit steps. Codes 11 through 13 store the selected axis in the low 14 bits and the fourth component in the next 14. Other axes retain the offsets from the range block.

For quantized inputs, subtract eight, multiply by the native single-precision reciprocal, then by the component span and add the offset. The denominators are 65,520, 240, 112 and 16,368 for codes 4, 5, 7 and the single-axis family. Preserve operation order. Subtracting a large offset after a large product makes small rounding errors visible. For code seven a value below eight would feed an unsigned conversion after subtraction. Reject it in this decoder.

At an interior rotation position, choose the sign of the second key using the dot product, take a linear combination, then normalize. Normalize after the mix. Direct controls for the five-byte code 15 and six-byte code 14 also passed. Their nine-bit and eleven-bit fields cross byte or halfword boundaries in a different order. No effective stock descriptor needed either. The [independent unpacker and tests](../../tools/curves_probes.py) show the exact lanes.
