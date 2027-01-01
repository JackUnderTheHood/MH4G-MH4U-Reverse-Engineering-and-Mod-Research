# Decode a camera update past the initial matrix

J12-11672 receives the context, view, projection and rectangle through R0 to R3, with a scalar in s0. This builds on the earlier DF252 comparison of a matrix prefix. The test enters the function directly and runs through the single-view marker. Resolve the descriptor directory through context `+8`.

| Directory offset | Saved pointer in context | Test size in words | Measured contents |
| --- | --- | ---: | --- |
| `+0x200` | `+0x410` | 16 | View times projection |
| `+0x210` | `+0x420` | 80 | View, inverse view, projection, inverse projection, inverse product |
| `+0x218` | `+0x428` | 24 | Six plane equations |
| `+0x20C` | `+0x41C` | 8 | Eye at the start, input scalar at byte 28 |

The row order follows allocation. Count words using the low halfword at descriptor `+0x14`. Multiply by four and round each allocation to a multiple of 16 bytes. The template pointer is at descriptor `+0x20`. With one additional word requested per descriptor the first two blocks retain the added sentinel beyond the matrices. Size must come from the selected descriptor.

## Check the convention before comparing floats

The comparison uses row vectors. Let M be V × P. Verify both V × inverse(V) and inverse(V) × V against identity. Repeat for P and M. The first three values of the inverse view's translation row match context `+0x1A8` and the eye block. These checks cover translation and rotation together. A transposed matrix can appear plausible on an identity input.

For the six planes, read the columns of M as x, y, z and w. Use w−x, w+x, w−y, w+y, w−z and z in that order. Divide **all four** terms of each plane by the length of its first three. This recovers all 24 floats in each of the 72 direct runs. The final plane uses z alone. These are CPU constants. Frustum rejection and final hardware clipping remain separate questions.

The tested marker has type eleven, subtype five and the first constant pointer. J12-11698 clears the low four bits when reading the combined matrix address. All sixteen tags resolved to the same aligned pointer. Preserve the original word separately because the individual tag meanings have not been established.

See LVF013–LVF024, [the marker study](../filters/commands.md) and [the coordinate check](coordinates.md).
