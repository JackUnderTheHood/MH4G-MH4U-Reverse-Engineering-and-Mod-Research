# The row count and the neighbor search can disagree

The body holds 46 rows of four bytes at `+0x236`. A row contains an unsigned ID and a signed quantity view. IBF007 takes actor, current index and direction. A nonzero direction moves back. It steps **before** checking the next row.

| Weapon type | Search range | Number of positions |
| --- | --- | --- |
| 4, 5, 6, 10, 15 | 0 through 45 | 46 |
| Other sampled types | 8 through 45 | 38 |

The mode-one predicate HSF006 includes type 10. For the shorter ring, moving backward from 8 tests 45 first. Moving forward from 45 tests 8 first. The search can return zero either on failure or for a valid first row. Keep the result and the quantity in context.

A positive count normally admits a candidate to the property test. The Wystone IDs `0x4D5` through `0x4D8`, `0x715` through `0x718` and `0x6BD` also get that test for zero and negative counts. Ordinary selection requires an ID, property `0x08` in byte two of the 20-byte item row and a category other than one. With key 264 or 271 enabled, IDs `0xBD` through `0xC3`, `0x313` through `0x315` and `0x36D` have another route. The final comparison uses the remainder after **two** subtractions. A single subtraction would give the wrong ID.

IBF008 always requires a positive count. Its strict option also rejects zero and `0x790` before property lookup. The bar uses the non-strict call. Do not reuse either predicate as a blanket item eligibility check.

## Reproducible order

Select row 12. Place IDs 8 through 15 in eight successive rows starting there, each with quantity two. At a nonzero phase the five requests are 0, 15, 9, 14 and 10, then the separately selected icon 8. The zero is the unused first cell in this example. With only IDs 8 and 9 the requests become 0, 9, 0, 0, 0 and finally 8. Phase zero skips the five requests but still selects 8. These are receiver calls in order. They do not establish left-to-right screen positions.
