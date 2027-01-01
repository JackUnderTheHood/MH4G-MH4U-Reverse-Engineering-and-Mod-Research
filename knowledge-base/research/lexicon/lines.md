# Measuring a message before reserving children

`J12-18911` walks sixteen-byte commands. The count drives capacity planning. It does not account for pixel widths. See [the font study](../letters/lines.md) before estimating final positions.

| Low tag in decimal | Measured behavior |
| ---: | --- |
| 1 | Resolve the descriptor indexed at command +4. The segment bank has a twelve-byte stride. Add the length at descriptor +8. |
| 2 | Add the next length from request `+0x4C`. |
| 11 | Keep the greater line total and start a fresh line. |
| 20, 21 | Consult request `+0x24` or `+0x28`. Choose the descriptor at one or three commands after the control. Advance past the four-command group. |
| 22 | Stop and include the final line in the maximum. |

A negative control word can request an optional callback. The test uses a return of 24 and records the resulting count. Unknown control combinations remain open.

`J12-11181` forwards one replacement to `J12-18895`. The writer accepts slots zero through seven. The two parallel word arrays begin at `+0x2C` and `+0x4C`. With replacement lengths five and eight on separate lines the maximum is eight. Consecutive replacements on the same line give thirteen. There is no verified counter-side check for a ninth replacement. Use a well-formed command stream.
