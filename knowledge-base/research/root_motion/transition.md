# What a motion request can change before it succeeds

The [primary wrapper](../movement/README.md) leads to `J12-19208`. The request begins at `0x00AEE2B8` in JPN, `0x00B0549C` in USA and `0x00B054EC` in EUR. R0 is the actor, R1 the layer, R2 the requested motion and R3 the options. Exercise the acceptance decision separately from clock advancement.

1. Read the prior motion through virtual offset `+0x84`. Add two to a positive first float. For the main layer store that value at `+0xD68`, then divide the call argument by the third float when the divisor is nonzero.
2. If the main layer is already pending, skip priming the displacement. Otherwise a missing motion source selects the common default. With a source, the request can take two [root samples](sample.md) one time unit apart. The resulting difference goes to `+0xD70` before acceptance.
3. Submit through virtual offset `+0x70`. In the tested range, zero delay passes a zero flag. The other sampled delays including −1 pass `0x10000`. Avoid extrapolating this to very small nonzero floats.
4. Rejection skips the following updates. It leaves earlier preparation writes intact. On success select the pair for layer `+0x6C`, giving mask eight priority over 16. Mask 32 replaces the mode word with `0x2084`.
5. A successful primary request sets both snapshots to the second float, clears the two advances, retains the endpoint at `+0xD5C` and writes the earlier virtual result to `+0xD48`. The supplied flags gain `0x8000` unless bit zero was already set.

The harness uses distinct synthetic pairs to identify which source wins. No default values for a running game are inferred from those sentinels. The virtual acceptance result is controlled. For the secondary request `J12-19251` obtains a rate then falls into `J12-19252`. Entering the second start directly preserves the caller's third float.

## Motion banks

`J12-16556` uses the bank index to replace a pointer at `+0xC04 + 4 × bank`. It releases a prior reference and retains a new one when present. Matching layers receive the pending value two. The comparison is `(motion ID >> 8) & 15`. A nonzero upper nibble does not change the comparison. No check here makes arbitrary bank indices safe.

`J12-19250` releases bank 15, sets `+0xD2C` and sets actor bit eleven. At [the next tick](tick.md) that byte can set or clear the bit again.
