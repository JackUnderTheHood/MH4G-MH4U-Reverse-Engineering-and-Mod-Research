# A movement tick before terrain contact

`J12-19247` is the target entry in the earlier [Hunter Arts trajectory comparison](../valor/arts.md). The same operation begins at `0x00AF03F8` in JPN, `0x00B075DC` in USA and `0x00B0762C` in EUR. Start with the actor in R0. Observe **which point in the tick** produced each value.

| When | Read or write | Why it matters |
| --- | --- | --- |
| First | Synchronize actor `+4` bit eleven from `+0xD2C` | `+0xD64` mask eight returns immediately after this change |
| Before dispatch | Narrow three direction words, assign actor position from root `+0xD00` | The separate offset is absent from this copy |
| Snapshot | Copy `+0x290` to `+0xD4C` and `+0x28C` to `+0xD50` | Previous comes first, current second |
| Timer checks | Examine `+0xD34`, main delay `+0x284` and `+0xD30` | The first timer can hold all layers. The last affects the first layer only |
| Dispatch | Run [the active motion layers](../motion/layers.md) | The main previous clock can change a second time |
| Root update | Save the advance and refresh `+0xD58` from step times main rate | A non-unit fraction and an optional [correction](sample.md) can change position |
| Last | Check [yaw](turns.md), add `+0xD10` and call virtual offsets `+0x4C` and `+0x50` | `+0xD64` mask two skips the sum and both callbacks |

## When the same clock changes twice

A positive hold timer at `+0xD34` requests mask `0x10` on each active layer during that tick, even when subtraction brings the timer to zero. Otherwise a positive delay with `+0xD60` mask `0x8000` can also hold the layers if it exceeds the step. Equal values release the hold without an extra increment.

For a delay strictly between zero and the step, the tick preloads both clock positions on every active layer with the first current clock plus **(step − delay) × first-layer rate**. It saves the adjustment at `+0xD54`. The normal dispatcher can then advance once more. In the isolated timer test a missing motion source stops the inner update. In the integrated control the source is present and the stock clock loop runs.

For example, set the first clock to 10, step to 1, rate to 2, delay to 0.25 and enable the tested delay branch with no hold. The preliminary pair becomes 11.5 and 11.5. The integrated previous clock finishes at 11.5 and current at 13.5. This example disables the separate rotated correction.

## Which position to compare

After dispatch the code applies `root + (actor position − root) × factor` when `+0xD38` differs from one. It then restores one. Factors −0.5 and 2 extrapolate in this control. A factor of one uses the direct copy. The last sum with the separate offset writes the actor position, leaving the accumulated root available for comparison.

The fixture captures the final two virtual calls. It never resolves terrain contact. Use identical tick sequences before comparing distances. The archived cross-game observations and this three-program replay are different evidence sets.
