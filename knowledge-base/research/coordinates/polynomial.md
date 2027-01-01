# Keys, samples and closing intervals

Each scalar timeline has a control word followed by 12-byte rows. A row contains an unsigned time, a base float and a float scale for a shared input sample. For the measured model axes every scale is zero. Nonzero synthetic scales verify the arithmetic separately.

The generic interval search accepts a stride. It reports the index, position class and fractional progress. Compare a time exactly on a key with times on either side. A single point uses its own value. At a loop boundary the closing time can select the first point.

| Interior mode | Tested computation |
| --- | --- |
| 0 | Linear with a possible wrap to the first value |
| 1 | Start with the line from A to B. Add `(C - 2B + A) t² (t - 1)` using the following value C where present |
| 2 | Combine four neighboring values and evaluate the polynomial at the shifted fraction |
| 3 | Hold the earlier key |

For mode two the fixture invokes a native constant initializer reached inside a longer structural span. It checks the four coefficients independently and compares the output against a Lagrange polynomial. The test does not assign the containing entry a new name or change its regional grade.

## Counterexample for a looping linear track

At times 0, 8, 12 and 16 use values 1, 5, 8 and 9. At time 13 the ordinary line gives 8.25. The loop uses the first value as its closing target and gives 6.25. A held key gives 8. The [regression test](../../../tests/test_effect_coordinates.py) checks all three, the closing time and a subsequent cycle.
