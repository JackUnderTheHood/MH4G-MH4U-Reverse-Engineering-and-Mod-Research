# Packed text indices and replacement versus append

The loaded bank has a pointer at `+0x64` to a directory. [Field records](findings.tsv) `LXF029` through `LXF036` describe these **in-memory** inputs. For comparison the verified Western [GMD reader](../file-types/text.md) has a separate contract. No conversion between the two layouts is assumed.

1. Check the unsigned index against the word at directory `+8`. The array at `+0x14` has an eight-byte stride.
2. Take the second word in the selected entry. The low 22 bits select a command. A separate count at directory `+0x0C` bounds that selection. A valid result points to the pool at `+0x18` plus sixteen times the command index.
3. The top ten bits supply an auxiliary value through a separate entry. With seven commands, a row selecting command seven is rejected even if it supplies a nonzero auxiliary value.
4. Measure [the selected stream](lines.md). Prepare child capacity using one plus the count of selected copies. The mask is in bits 24 through 27 of the style control.

`J12-18893` replaces the previous logical count and uses the first child. `J12-18896` adds the old count and walks past those old children. The test uses old counts 0, 1, 3 and 4 with four masks. A run of 12 units appended to 3 gives 15, and two extra copies give capacity 45. The starting cursor advances by 3. The fixture intercepts child allocation and final layout separately.
