# Grid handles, coordinates and icon colors

The dirty refresh clears its pending byte and assembles up to 40 handles. The list collector follows each first child at `+0x20` before the next sibling at `+0x14`. The work list has 40 pointer slots and a count at `+0xA0`. The test covers 39, 40, 41 and 42 siblings and a child before its parent's next sibling. The full update receives a complete list or a missing root. Avoid supplying a partial set to the full pass.

The position control receives `(−23 − 22 × column, 72 − 22 × row)`. Every allowed position is checked. The icon bank uses ten columns. Divide the descriptor tile by ten for the icon row and retain the remainder for its column.

| Icon | U | V | Tint |
| --- | --- | --- | --- |
| In the grid | `16 × column / 256` | `16 × row / 512` | Supplied by the caller |
| Selected item | `24 × column / 256` | `(208 + 24 × row) / 512` | Descriptor byte 5 selects a palette word |

Both controls write four equal color words. The tile byte is at item descriptor `+4`. A different helper takes three bytes from a ten-choice table and adds an opaque fourth byte. Out-of-range controls use entry zero.

The [text path](quantity.md) also uses a descriptor with two counts. IGF013 stores converted values at the start, UTF-16 units at `+4` and the text at `+8`. A supplementary character takes two units but one value. The item and count tests use interception at the message and text service boundaries. Atlas placement, displayed brightness and screen composition remain outside the replay.
