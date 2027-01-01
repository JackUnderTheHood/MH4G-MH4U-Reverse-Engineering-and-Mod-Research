# The position read now and the one used next

Follow the [selected program](../panels/time.md) before stepping. A program can outlast a track or contain no track. A retained list alone does not enable a tick.

1. Read the pending position at `+0x24`. With the whole-position bit at `+0x2E`, round it down. Store the value in `+0x20`.
2. Visit the active links with that position. A forward-completed link can leave the active list for the parked list. The reverse branch has a separate state test.
3. Unless held, compute the next pending position from the **sampled** value plus rate times the caller delta. A rate of one and a delta of one half can revisit a whole position repeatedly under flooring.
4. On crossing the selected boundary, clamp or adjust by the length of the interval. Test both ends. Equality alone need not trigger a wrap.

The direct grid tests both directions, hold, flooring and a wrap on a positive interval. A resetting call with a negative position sets both positions to zero. Do not assume that resetting also clips to the upper endpoint. Do not infer frame rate, real time or safe handling of degenerate repeating intervals from this grid.
