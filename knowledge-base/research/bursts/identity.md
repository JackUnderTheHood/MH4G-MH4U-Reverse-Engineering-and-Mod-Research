# Which object emits the delayed phials?

**Type `0x1C` owns the delayed update.** The object it asks for is type 3. An older identification placed the emitter on `0x1B`. The three selectors have separate constructors, request layouts and method tables.

| Selector | Allocation in bytes | Constructor | JPN table | What to follow |
| --- | ---: | --- | --- | --- |
| `0x1B` | 672 | `J12-22493` | `0x00E4D858` | A separate position pointer and a halfword |
| `0x1C` | 704 | `J12-22502` | `0x00E4D8C8` | Inline position and a target, or the two free subtypes |
| `3` | 696 | `J12-22296` | `0x00E4CDD8` | The requested child and its first contact setup |

Follow `BRF001` and `BRF005` into `PJF021`. In the short packet, the pointer at byte eight leads to a position. In the long packet the same offset can be a target. The rejection controls force a failed allocation on each selector and check for any object write. For the short object they also test a missing start input, a subtype above five, an invalid owner and an unhandled update state. In that last case the clock is cleared before a possible subtraction. The test with eight units left catches a simple countdown model.

The extended table provides a useful boundary check. Its start at byte `+0x58` is `0x00C60644` in JPN. Its update at `+0x5C` points to `J12-22497`. That update tail-branches to `J12-22496` for subtypes 4 and 5. Searching the method table for the branch destination misses the relationship. The start falls within the existing `J12-22496` interval, so the [emission study](emission.md) records a separate interior entry without adding another ID to the census.

The earlier [Life observations](../life/phials.md) still identify the measured contact families. `BRF011` changes the emitter label on `LF086` and `LF087`. `BRF007` also corrects the two-slot description. The replay uses 2,414 direct tests across 23 indexed entries per image, plus 36 interior start tests and 48 linked controls. Each region uses its own program. Actor services, inputs, allocations and presentation calls have controlled results.

Follow the [target](target.md), [child](children.md) or [sound and effect](cues.md) path for more detail.
