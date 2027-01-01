# How the six detection counters change

There are two different calculations. This one works on four hunter slots at state +0x330 and two secondary slots at +0x340. It feeds the [20000 threshold check](../selection/thresholds.md). The [other calculation](accumulation.md) updates 38 scores that a target search can compare. A single hit can affect both.

## From the actor to one change

Read S through actor +0xE28. J12-15859 compares S+0x198 with the hunter body's three floats at +0x10. J12-15858 compares it with secondary state +8. Both use the square root of the sum of three squared differences. The fixtures vary height as well as the other coordinates and include a 3, 4, 12 triangle. A valid distance of zero is different from an unavailable slot marked −1. The caches start at S+0x37C and +0x38C. The step is on the actor at +0x14.

J12-15810 reads the [tune root](tuning.md) at +0x20. Compare a nonnegative distance with four cutoffs in order, taking the **first upper bound that includes it**. A negative distance uses the unavailable branch. A rejected actor or mode predicate can also select that rate.

| Rate | Default for this calculation |
| --- | ---: |
| First band | 150 |
| Second | 7 |
| Third | 5 |
| Fourth | 2 |
| Beyond the last matching band | −1 |
| Unavailable | −2 |
| Eligible lane bonus on the mode-two branch | 50 |

Two stock parameter records provide replacements. Apply the selected integer before multiplying by the floating-point step. Convert toward zero, add to the current signed quantity and clamp to 0 through 20000. With a rate of 7 and step 0.5 the increment is 3. A rate of −1 with that step produces zero.

## Conditions that change the arithmetic

- On the ordinary branch the initial pass can clear a present hunter rejected by its availability or identity check. Program 3 skips the later accumulation. A missing roster entry has its own path.
- In an admitted lane, hunter body +0x370 equal to one halves a positive rate with integer division. The alternative bonus branch needs S+0x34C equal to two and the corresponding eligibility bit. A secondary candidate has a related byte at +0x7C8 behind its +0x3C78 pointer. A further secondary predicate can halve the positive result again.
- S+0x348 equal to one selects subtraction of 20000 from each ordinary lane, with bounds. The tests include a deliberately excessive 20005 to separate subtraction from an unconditional clear.
- Species byte 0x59 skips that reduction and skips nonpositive changes in J12-16059. Its timer behavior also differs. Keep the species code with a trace.

These are per-call rules. A duration in seconds needs the actual update schedule, pauses and step. The [outer sequence](descriptors.md) has gates.

## Two separate timer authors

The slot timers use the signed seed behind the EMD reference. Separately, J12-16130 takes a signed amount in R1 and an entry byte in R2, sets bit 1 of the halfword at S+0x3D8 and writes +0x3DC and +0x3E1. J12-16129 clears the bit and float and preserves the entry byte. J12-15950 tests whether any requested bit is set. These identify two writers that the original literal scan missed because the code first adjusts its base.

Use SCF001 through SCF023 with [the score probes](../../tools/scoring_probes.py). The tests do not identify the real-world stimulus behind every gate.
