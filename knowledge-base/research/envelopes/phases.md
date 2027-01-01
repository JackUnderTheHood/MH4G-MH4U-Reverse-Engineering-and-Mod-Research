# From three durations to a particle gain

Read the first [auxiliary pointer](../mounts/storage.md) at generator `+0x34`. For the ordinary three ranges, each word holds a low base and a high inclusive extra. Advance the integer counter at `+0x44` before each lookup. Even an extra of zero spends the draw. A nonzero hold-track offset in the next word selects a keyed alternative.

The owner controls how to shorten the chosen lengths. Extract bits 16 through 19 at owner `+0x118`. Mode two preserves the lengths, zero divides by four and modes one and three divide by two in the controls. Truncate and keep a minimum of one for nonzero inputs. The [clock rate](../cadence/clock.md) is a different input.

## Follow one particle

`J12-05536` starts a 16-byte record with a single gain, three halfword durations, a cursor, an extra allowance and two final bytes. The phase and sustain bits occupy those last two bytes. `J12-05537` returns whether the particle survives.

| Phase | Ordinary behavior | Boundary |
| --- | --- | --- |
| 1 | Start at `1 / (rise + 1)` and advance the numerator each update. | Reach one and choose the next phase. |
| 2 | Hold the gain at one. | Enter a fade or the end state. A transition to the end can still survive this call. |
| 3 | Decrement the cursor. Divide the positive remainder by the fade length. | At zero, store zero and fail immediately. |
| 4 | No further advance. | The next ordinary call returns false. |

A zero rise selects the hold or fade directly. Three zero durations start in phase three with one remaining unit. Sustain needs both generator bit 28 and the copied side flag. Particle bit one cancels the side flag. A positive allowance can expire, zero can hold, and a forced exit can move directly into the fade.

`J12-05888` computes the side address as particle storage plus the offset at generator `+0xBC` plus the low half of `+0xD0` times the particle index. A failed advance releases the node. For a survivor, bit 30 at generator `+0x3C` requests a square. The first fade update of a ten-unit row therefore uses 0.9 and then about 0.81. The [color endpoint](release.md) consumes that changed value.

The [regional controls](../../tools/envelopes_probes.py) compare 96 duration choices, 96 complete ordinary paths, 16 sustained alternatives and 80 list paths per image. Check both a nonzero index and a held terminal phase when testing a new reader.
