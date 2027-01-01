# From impact to a guard reaction

Keep the impact score, the selected reaction and an actual change of HP separate. The [guard study](../guard/guard-contact.md) and [Valor defense study](../valor/defense.md) describe admission and the mod decisions. These tests isolate two native consumers after the actor exists. For the separate stamina charge selected from the same impact score, follow [J12-19624](../movement/stamina.md).

## Score first

J12-19673 takes the actor in R0 and returns a score in R0. Start with an unsigned byte at work +0x4BF. The first matching key wins even if the keys occur in a different order in the [body list](body-and-skills.md).

| Priority | Adjustment |
| --- | --- |
| 0x62 | Subtract 20 with floor 1 |
| 0x63 | Subtract 10 with floor 1 |
| 0x64 | Add 10 with ceiling 255 |
| No match | Keep the byte, including zero |

Apply work +0xF0 mask 0x2000 **after** this step. It subtracts another 10 with floor 1. A score of zero with only this flag consequently returns one. The starting byte is unchanged. The replay uses 252 combinations per build, including 0x1000 as a control. The Valor hook inside this path can supply a flag under its own policy. These stock results do not imply that policy ran.

## Then choose a grade

J12-19490 calls the score function and selects thresholds by body byte +0x31. Return grade 0 below the first threshold, grade 1 from the first up to the second and grade 2 at or above the second. Values at the boundaries are included.

| Kind | Condition on signed body +0x36E | First | Second |
| --- | --- | ---: | ---: |
| 0 or 14 | Positive | 40 | 50 |
| 0 or 14 | Zero or negative | 15 | 40 |
| 1, 4, 5, 6 or 15 | No test | 15 | 21 |
| 3 or 9 | No test | 40 | 50 |

Other tested kinds through 16 return zero. The 210 controls per region cover zero, the two sides of each breakpoint and 255. A different selector, J12-24314, tests weapon groups by R1 mode. It reads the same kind byte. Its result is a Boolean, so a positive return must not be read as a medium guard reaction.

## Rate and movement checks

J12-19651 reads the item code in work +0x586. At 0x6C0 the routine preserves the old float at body +0x39C. Otherwise, with R1 zero, either 0xD1 or 0x10F writes 1.7. A nonzero R1 writes 1.8 for the same two keys or 0xD2. A sentinel of 1.25 distinguishes no write from an assumed reset to one. The 60 combinations per program cover both neighbors of the excluded code.

J12-19736 answers whether 0x72 or 0x0D occurs in the list. Replaying the predicate cannot measure actual travel. Check the consumer before changing step distance. See [HSF017–020](findings.tsv), the [item action timeline](../qol/03-item-flow.md) and [typed measurements](../../fields/hunter-values.tsv).
