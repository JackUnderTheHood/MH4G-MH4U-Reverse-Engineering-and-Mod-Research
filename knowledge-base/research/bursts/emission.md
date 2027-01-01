# One update can issue one delayed child

The free path takes its initial count from a cached byte. During construction, the action test checks class four and codes `0x3B` or `0x45` before copying context byte six. The constructor has a second group of action checks for the delay profile. The two groups have different outputs.

| Profile | Subtype 4 | Subtype 5 |
| --- | ---: | ---: |
| 0 | 40 | 40 |
| 1 | 2 | 2 |
| 2 | 46 | 0 |

The start copies the cached count at `+0x295` to `+0x26E` and saves the initial height. It immediately enters the table update. The first call can spend a delay and advance the clock using the same step. For a delay of two and a step of two the first active comparison sees two. A threshold of one or two accepts, three waits.

1. At state zero, spend the delay. At state one, continue directly. Other tested states return.
2. A signed remaining count below one sets status two. Otherwise advance the clock and choose a 20-byte schedule row using the low byte of initial minus remaining.
3. Compare time before searching. Rotate the two planar offsets and use the saved height. A successful projection can replace the height. A fallback search can make several service calls.
4. Send type 3 with subtype `EE` for 4 or `ED` for 5. Prepare an effect, optionally ask for an owner cue, choose a sound and decrement once.

The test with more remaining than initial uses an artificial row at index 255. It checks the unsigned subtraction only. It cannot establish that such a row is present or valid in the game. The [initialized stock rows](../discharge/sequence.md) now provide independent offsets for the six normal indices. The row fields describe **time, X, Z, cue and scale**. They do not provide a motion value.

In the linked controls the projection service can replace a height of three with 91. The native route continues through `J12-12946`, `J12-12880`, `J12-12873` and `J12-22296`. A separate test returns zero from the first request. The count still drops. Check [what the child received](children.md) before interpreting a later event.
