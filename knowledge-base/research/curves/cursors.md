# Choose the right motion cursor

Start with the [actor clock](../motion/layers.md). Within one transform track, the time stored beside the descriptor has a different meaning. It is the **start of the selected key interval**. A position request can advance several keys, walk backwards or reset to the first.

| Cursor offset | Transform | Scalar |
| --- | --- | --- |
| `+0x00` | Descriptor | Descriptor |
| `+0x04` | Cumulative interval time | Cumulative interval time |
| `+0x08` | Key from descriptor `+0x0C` | Key from descriptor `+0x10` |
| `+0x0C` | Copy of descriptor `+0x04` | Adjacent sentinel untouched by initialization |

The old description in `GF165` called the last transform word an end pointer. Changing the descriptor value to 0.25, 1 or 17.5 changes that word to the corresponding float bits. Seeking preserved the bits. Every effective LMT track in the three titles carries the bits for one here. There is no basis for dereferencing this word or assuming a particular blend role.

The first dispatch table has 16 rows of 12 bytes. Each row gives the key width, duration helper and evaluator. The next table serves scalar curves. Its pointer is 192 bytes later in all three stock images. Use the direct caller or the table index to distinguish an actual evaluator from the enclosing structural function.

For a test, choose positions on either side of a key, then revisit an earlier one. Verify both the value and the cursor after each request. Inline codes one and two can supply a constant without moving the key pointer. The separate scalar path uses code two for its embedded value. The [AED recovery study](../guard/aed-recovery.md) explains why the previously sampled layer position matters when comparing with an observed pose.
