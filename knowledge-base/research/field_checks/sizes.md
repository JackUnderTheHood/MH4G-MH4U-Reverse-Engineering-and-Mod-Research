# How to read a byte count

The [width table](../../fields/widths.tsv) gives a measured span, an independent reference and the condition under which it applies. The [open sizes](../../fields/width-questions.tsv) list the known part and the next discriminating check. The field registry includes both kinds of note. Use the same owner, build and branch when applying these results.

## A single operation can hide a larger record

- The 46 player item IDs occupy every other halfword beginning at +0x236. Reading the final ID at +0x2EA reaches the end of a 182-byte span. The last quantity at +0x2EC brings the full 46-row extent to 184 bytes. WSF028 and QF157 answer different questions.
- The [touch header](touch.md) precedes the first coordinate by four bytes. The counter ordinal occupies a halfword even though only eight bits of its input are retained.
- In the ordinary LFD glyph record, the low 12 bits of the word at +8 give the cell width and the next 12 bits give height. The advance at +12 controls spacing. See GUF014–016 and HF161.
- The control at +0x6BA8 is a four-byte pending word with mask 0x40. The [getter and setter](../screens/settings.md) are independent internal entries. Do not attribute their behavior to all code in their surveyed intervals.

## Compare pointers, arrays and strides

The camera loop visits eight 424-byte slots. A subscene at +0x0C is a pointer. The six planes at +0x38 occupy 96 bytes, followed by the 64-byte view and projection. The Japanese plane writer saves the per-index base before adding the 24-byte slot prefix. Its addition of 80 therefore lands 56 bytes into the slot. The ordinary texture writer packs both dimensions at +0x54. It replaces bits 16 through 26 for width and bits 0 through 10 for height, preserving the others. The control at +0x58 varies with a different argument. A separate replay crosses three widths, three heights, three control values and two initial fills. It includes deliberately oversized dimensions to distinguish masking from a whole-halfword copy. A truncated result does not validate an oversized texture.

The [stage paths](../maps/placements.md) store individual four-byte handles with an ordinal stride of twelve. The separate SIS room table has four-byte pointer elements and an open total length. The [gathering list](gathering.md) has a known pool size as well as a known pointer size. The [equipment box](boxes.md) has a maximum capacity and a smaller active prefix in some states.

## Check before extending a claim

A type 22 carrier places a second contact record 152 bytes after the first. The generic constructor writes through byte +0x95. Equal starting offsets and that last observed byte do not establish the exact end of a type three record. Likewise eight contribution halfwords establish a 16-byte ledger at +0x4B4 without bounding the whole accumulator that starts four bytes earlier.

The reviewed ARM transport has `sizeof(SwkbdState) == 1024`, `offsetof(SwkbdState, text_length) == 0x148` and a two-byte member. Compile these assertions with the actual target headers before changing the input bridge. The separate game editor address remains a lifetime check.

Original field IDs stay searchable. WCF092–101 give the access checks. Records labeled MHXX remain comparison evidence for that title. The private inputs, SDK headers and raw observations stay outside this repository.
