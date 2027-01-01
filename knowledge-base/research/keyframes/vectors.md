# Intervals and three-axis samples

For `J12-18830` use R0 for the output vector, R1 for the key count, R2 for the first row and R3 for wrap. The extra words are mode, time, factor pointer and optional status pointer. A row holds a four-byte time then three pairs of single-precision values. `J12-18820` returns each base plus its slope times the corresponding factor. The fourth output word is zero.

## Separate time from value

The [scalar interval search](../coordinates/polynomial.md) also handles 28-byte rows. Its result holds count, index, wrap and status in the first four words, then the float fraction at `+0x14`. Status zero means an interior point. One selects an exact internal key, two selects the first and three selects the last. With one row the first path wins.

On an open track clamp outside times. On a loop the first and last times themselves select the first key. In the last interval the next value comes from key zero. A terminal row can therefore supply the duration without supplying the last value. The arithmetic tests cover short finite intervals and known row counts. Reject non-increasing times before following a loop.

## Compute one lane

Let `u` be elapsed time divided by the current interval length, and `a` and `b` its endpoint values. After selecting the interval, the curve uses values at unit spacing. The sample clock can have varying gaps.

| Mode | Entry | Value inside the interval |
| --- | --- | --- |
| 0 | `J12-18842` | `a + (b - a) * u` |
| 1 | `J12-18846` | Add `(a + c - 2*b) * u*u * (u - 1)` using the next value `c` if available |
| 2 | `J12-18843` | Interpolate through four adjacent values |
| 3 | `J12-18820` | Hold `a` |
| 4 through 7 | default | Read three words from a shared vector. These words are zero in the test context |

For mode one fall back to the line at the open end. For mode two use the preceding, current, next and following value. At an open edge shift the window to the first or last complete group and adjust the local coordinate. At a looping edge wrap around the nonterminal values. The direct tests use five keys.

`J12-19993` builds a four-row coefficient array starting at `+8` with a stride of 16. The first word is a tag and the second stays untouched. `J12-19991` multiplies S0 by three and evaluates the cubics. The fourth lane is zero. Compare independent interpolation through the original samples at positions zero through three. The [color variant](colors.md) preserves all four lanes. Neither the tag nor a four-word output establishes the number of meaningful channels.

A useful counterexample is the first component of the fixture with seed one half. The five evaluated values are 3, 6, 8, 5 and 15. At time 14 the three-value result is 10 for an open track and 3.375 for a loop. The time stamps and row values have not changed.
