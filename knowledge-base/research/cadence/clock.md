# From a resource rate to a whole effect step

The [owner replacement test](../owners/construction.md) showed a four-byte transfer into `+0xF8`. Its original label in `ORF062` called that value a key. The new consumer check supersedes that interpretation. Treat the value as a **single-precision resource rate** on this path. A copy as a word preserves the floating-point bits.

## Trace the input

1. `J12-02667` copies the word from the retained resource at `+0x64`. A null resource instead takes the common service value at `+0x2C`. The [test](../../tools/cadence_probes.py) varies both sources and then runs the receiving arithmetic on the same object.
2. `J12-19041` selects a denominator. With a nonzero manager byte at `+0x2C` use the local single at `+0x28`. Otherwise use the common service. These are **different objects**. Supply a finite, positive denominator.
3. `J12-02674` stores the resource rate divided by that denominator, multiplied by the product of the two owner scales at `+0x14` and `+0x100`. The result is at `+0xFC`.

With a resource rate of 30, selected denominator of 60 and scales of one and one half, the step is 0.25. This is a dimensionless update increment. It does not identify wall time or a display rate.

## Trace the accumulator

On the ordinary path add the step to the fraction at `+0x104`. Extract the whole count and retain the fraction. On the initial path, bit zero of `+0xF0` clears and the owner instead uses the whole part already present plus the upper half of `+0x110` minus one. The controls use positive biases of one, two and four.

Store the new fraction and the truncated product of that fraction and 256 at `+0x108`. The low half at `+0x110` receives the whole count. The update loop reads this half and advances its cursor. The owner time at `+0x10C` normally gains the count. Bit six of `+0xF0` can hold that time while steps still occur. The [transform sampler](../keyframes/clocks.md) has its own use for the low half.

The 288 direct comparisons per image include both first-step settings, six step sizes, four starting fractions, three biases and both time-hold settings. The empty-chain end service is substituted. For a useful zero-step control see [transform refresh](motion.md).
