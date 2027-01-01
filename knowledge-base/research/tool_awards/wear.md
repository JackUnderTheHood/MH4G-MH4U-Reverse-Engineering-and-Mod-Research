# When does gathering cost a tool?

At JPN `0x00AF97EC`, QF452 sits on the conditional call from TLF005 to TLF002. Follow the [award route](award.md) first. A category check, a session veto, a valid use ID, a counter and several draws can each prevent a debit. An observed successful gather alone cannot identify the path.

| Work ID at `+0x586` | Counter offsets | Last protected count | Base divisor |
| --- | --- | --- | --- |
| 161 or 164 | `+0x5AC` or `+0x5AF` | 0 | 3 |
| 162 or 165 | `+0x5AD` or `+0x5B0` | 1 | 10 |
| 163 or 166 | `+0x5AE` or `+0x5B1` | 3 | 15 |

1. Increment the matching byte. Stop if it is still at or below the threshold. Otherwise hold the counter at threshold plus one. Starting at 255 wraps to zero in the tested code.
2. If key 231 is enabled, draw and test the low two bits for zero. If key 232 is enabled, test one low bit on a new draw. On each success set `divisor = 1 + (divisor >> 1)`. Both reductions can happen in order. Starting at 15 can give 8 then 5.
3. Draw again. TLF004 returns an unsigned quotient in R0 and remainder in R1. Only a zero remainder continues.
4. Keys 230, 229 and 10 can each veto removal. Each enabled key takes one new sample. A zero in the low two bits, one bit and two bits respectively stops the sequence. The last key uses a different predicate.
5. Request message 57 in category two, ask IVF014 to remove one and clear the counter. The counter can reset even if the pouch had no item to remove.

TLF003 calls ECF001 on halfword lane one. Zero starts as one. Each new halfword is `176 × previous mod 65363`. Use the same seed before comparing paths. Extra enabled checks can change every later sample. The divisors above are inputs to this sequence, not measured independent break rates.

With the first tool, no enabled options and seed one, the first draw is 176 and the row survives. Seed 15 gives 2640, an exact multiple of three. In the linked trial the last tool leaves the row **before** the controlled grant is called. Inspect the actual [pouch result](../inventory/bags.md) when testing a virtual grant. Check the pending and active states in QF083–QF085 before suppressing anything.
