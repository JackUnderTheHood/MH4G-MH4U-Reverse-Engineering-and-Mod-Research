# Two distinct fractions in a packed-color track

`J12-18822` receives an output word pointer, a header pointer, time and external weight. Count is the low byte, bit nine selects a single word per row, bits 27 through 29 select interpolation and bit 30 selects wrapping. A row still occupies twelve bytes on the single-word path. Read an unsigned time followed by two packed words.

1. `J12-18805` writes a fraction at `+0x10`. For an interior point it is `floor(256 * elapsed / interval)`. The separate word at `+0x14` stays untouched.
2. With bit nine clear, blend each pair of bytes using the external weight. `J12-18813` computes `a + (((b - a) * weight) >> 8)` with an arithmetic shift. A transition from 20 to 1 at weight 128 yields 10. `J12-18811` converts the resulting bytes to four singles. With bit nine set, `J12-18812` expands the first word alone.
3. Use the interval fraction between rows. An exact stop or mode three uses one row. For mode zero the dual path is `J12-18837` and the single path performs the byte arithmetic directly. Interpolation modes one and two follow the [vector formulas](vectors.md). Modes four through seven read a default word on an interior point.

| Input | Forward correction | Four through-points |
| --- | --- | --- |
| One word per row | `J12-18849` | `J12-18848` |
| Weighted pair per row | `J12-18839` | `J12-18838` |

`J12-19994` constructs coefficients for all four components. `J12-19992` evaluates them. `J12-18827` truncates and saturates finite values to bytes. A single-precision cubic can fall just below an integer. For the fixture with two constant endpoints at 118 after weighting, a middle segment can finish at 117. The test first checks the polynomial against the four original samples, then models each single-precision rounding and compares every packed byte exactly. The separate replacement controls keep the first words and change only second words and the external weight on the single path.

The [slot multiplier](../basis/color.md) can narrow an intermediate before its addition. Proving the conversion here cannot replace tracing that operation. Test the source, stored color, active slot and submitted state at their own boundaries. These results do not establish screen brightness.
