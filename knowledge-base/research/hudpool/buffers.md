# Three paired streams

`J12-18853` takes three slot counts. For ordinary count A, extended count B and group count C, *each* lane reserves these sizes.

| Handle offsets in stream state | Bytes | Slot |
| --- | ---: | --- |
| 0 and 4 | `80 * (A + B)` | Ordinary position or A plus extended position |
| 8 and 12 | `64 * C` | Group position |
| 16 and 20 | `132 * B` | Extended position |

A zero length leaves that pair empty. The test checks 27 combinations and distinct handles with separate data at handle `+0x10`. Both template lanes initially receive prototype three. An extended tag loads a selector from its packed prefix. During bank construction both lanes receive the selected template at the same extended position. [Stock playback](stock.md) uses different synthetic bytes per prototype to check both destinations.

The builder gives ordinary leaves a combined index in bits 8–31 of `+0x58`. Extended leaves have this index and a second index above bit seven of `+0x78`. A group uses its word at `+0x24` shifted right once, preserving bit zero. The three positions address the [80-byte output](../drawing/README.md), [64-byte transform](../typeset/drawing.md) and template respectively.

A newly zeroed leaf array skips the index setup. In that case a walk can count two leaves while both write destination zero. Run [the full creation sequence](expansion.md) before diagnosing a lost glyph. The CPU record, render command and visible mark need separate evidence.
