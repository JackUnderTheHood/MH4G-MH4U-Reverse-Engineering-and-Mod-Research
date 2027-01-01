# From local points to a cached shape

The preparation pass builds a bank that the later [pair test](geometry.md) can read. Keep the source definition, temporary output, cached row and reported contact point in separate buffers.

| View | First point | Second point | Radius |
| --- | --- | --- | --- |
| Tag one output | +0 | unused | +0x0C |
| Tag two or three output | +0 | +0x10 | +0x20 |
| Cache | +8 | +0x14 for tags two and three | +4 |

J12-21196 and J12-21197 send tag one to the R2 destination, tag two to R3 and tag three to the pointer in the first stack slot. Only the selected fields change. An absent required pointer, tag zero or tag four returns zero in the controls.

## Account for unused slots

When the event list is missing, J12-19939 leaves the previous base in place and returns zero. With an immediate terminator it sets the base to the current cursor and returns zero. With one excluded source row it consumes a blank position. J12-21198 returns the prior index and increments even at 64 and 65. The bank remains unchanged in those last two cases. Check both bounds and the current tag before dereferencing. The body setup skips zero results in the single-row fixture.

## Rotate only the intended coordinates

For the no-joint selector 255 the controls at J12-21211 and J12-21212 show tags 1, 2, 2, 0, 3 and 0 for shape selectors zero to five. For the first three selectors, vary scale, yaw and the six order settings while both other angles are zero. The monster origin at +0x198 is added after the local operation. For the supplied factor of two the total multiplier is twice the [product of the two actor scales](../exits/retirement.md). It affects the radius as well as the offsets.

J12-18622 converts **unsigned words** to single-precision radians. Round the word to a float, multiply by the single-precision full turn, round and divide by 65536. J12-24703 and J12-24695 consume rounded angles. Keep this order when validating a port.

| Second word | Center for local (0,1,1), scale 1.25, origin (8,16,24) |
| --- | --- |
| 49152 | about (6.75, 17.25, 24.00) |
| −16384 stored as a full word | about (6.75024, 17.25, 24.02469) |

The discrepancy already exists before the pair test. Do not treat the second representation as an exact replacement. These 324 tests do not distinguish the six orders for combined rotations. The fixtures also test the three-word converter separately and initialize the native scalar tables before the shape calls.

## Keep the hunter attachment separate

For J12-21218, put joints 16 and 19 at (−1,0,0) and (1,0,0). Set the other endpoint to (0,4,0) and the radius to one through the two virtual services. The resulting endpoints are (0,1,0) and (0,3,0). Remove either joint and the output sentinel stays intact. This is a controlled geometry example. It cannot tell which pose or action a live hunter used.

See CTF027–042 and [the replay inputs](../../tools/roster_probes.py).
