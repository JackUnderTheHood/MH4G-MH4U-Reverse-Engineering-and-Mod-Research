# Measure the text the caller actually passes

Start with the current font slot. J12-19045 reads the pointer at manager `+0xDC + 4 × index`. J12-19046 leaves an equal pointer alone. For a changed pointer it requests release of the old nonzero object, replaces the slot and requests a retain for the new nonzero object. The fixture checks order and arguments with reference operations intercepted. It cannot establish that a texture remains resident after a change.

## A miss has an address

Font `+0x64` points to a loaded header. J12-23228 returns the [chosen row](directories.md) or the **address** of font `+0x68`. That location contains a 20-byte fallback row. Initialization in the loader sets page 255 and seeds an advance from the low twelve bits of the nominal size. A later J12-02481 call can copy a selected row over it. The historical U+FF1F setup is one such choice. A missing key can copy the same inline row back to itself. The credits directories lack U+FF1F. Do not assume they receive the main font's fallback.

## Width and pen movement answer different questions

J12-24103 receives the measurement object in R0 and a terminated text pointer in R1. The object holds a font at `+0x0C`, a size at `+0x18` and a spacing term at `+0x24`. For each ordinary iteration it accumulates a single-precision value.

`advance × (requested size × header reciprocal) + spacing`

The reciprocal is at header `+0x18`. The advance comes from row `+0x0C`. Using the texture width at `+0x08` instead can change the result. Inspect s0 on return. This routine accumulates a run. Use the [layout path](lines.md) to check breaks, alignment, copies and the final bounding box.

J12-02097 counts 16-bit units to zero. J12-21076 advances over one unit or treats any first unit in the surrogate range as the start of two. In that case it uses the low ten bits of each unit and adds 65536 to the combined value. Validate Unicode yourself before producing text. The game reader accepted combinations a strict decoder would reject.

The measurement loop takes the low 16 bits of the initial **unit count** as its iteration budget. A line feed contributes nothing. A carriage return consumes another key within the same iteration. Some iterations can then reach a padded zero and charge the fallback. Test this only in deliberately padded buffers.

| Controlled run | Result | Reason |
| --- | ---: | --- |
| A, LF, B | 23 | A adds 8 and B adds 15 |
| A, CR, LF, B | 28 | One extra fallback adds 5 |
| A, CR, B | 13 | B is consumed with CR, then a fallback adds 5 |
| One missing surrogate pair | 10 | Two iterations each add 5 |

These are synthetic metrics with size 16, nominal size 16, spacing one and advances 7, 14 and 4. They demonstrate a difference between counting and decoding. They do not predict a particular localized label. See GUF025–GUF040 and [glyph_probes.py](../../tools/glyph_probes.py).
