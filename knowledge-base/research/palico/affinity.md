# Affinity comes from four codes and two option bits

`J12-16779` requests service ten with three halfwords from the actor state. Its arguments follow the order `+0x2DF4`, `+0x2DF0` and `+0x2DEC` after the service selector. The answer enters signed byte arithmetic.

| Condition | Change |
| --- | ---: |
| Code 47 in work `+0x2F5` through `+0x2F8` | +10 |
| Code 75 in the same four bytes | +10 |
| Code 81 in the same four bytes | −10 |
| Mask `0x00100000` without `0x04000000` at work `+0x368` | +15 |
| Both masks | +20 |
| Only `0x04000000` | 0 |

Add the changes with byte wrap and sign extension. A base of 126 plus ten becomes −120. Finally states 97, 98 and 99 force the answer to 100. Tests cover the two neighbors as well. A code in the first three or last four positions of the eleven-byte list cannot satisfy the narrower query.

`J12-19941` computes the result and obtains the seed from work `+0x4F8`. Its last instructions lead straight into `J12-19942` with a different register contract. The direct event path can also invoke this second entry after computing both inputs itself. The writer sets flag `0x20000` and stores the low halves at `+0x88` and `+0x8A`. Follow `IMF080` and `IMF089` for the later signed comparison. This step has no HP write.
