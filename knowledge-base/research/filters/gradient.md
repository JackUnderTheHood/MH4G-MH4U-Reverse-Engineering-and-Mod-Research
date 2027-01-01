# Measure the scene filter before adjusting ring brightness

First identify the method. J12-22254 [registers properties](../screens/registration.md). The independently referenced method 0x5F0 bytes later draws the quad. Its table pointer sits 32 bytes after the registration pointer in each program. The original Japanese draw observation is RF203.

## Separate direction from rounding

J12-22253 selects a view, compares horizontal directions and calls J12-22255 four times. The filter's +0x5C region holds two groups of four endpoint colors. The tested circular order in each group is 0, 2, 1, 3, 0. The two sides use opposite angular differences. No selected observer leaves the old four colors untouched.

The [CPU controls](../../tools/filter_probes.py) compare eight camera headings with eight reference headings at four view indices. The ideal octant model matches 232 of 256 cases exactly. In the other 24 at least one channel differs by one level. Take the actual single-precision weight at each interpolation call and recompute a channel from endpoints `p` and `q`.

~~~text
delta = float32((q - p) * weight)
channel = truncate(float32(p + delta))
~~~

All 256 cases then match. The independent 225 direct channel tests use weights in eighths. The measured-weight comparison validates the final arithmetic. It does not establish an exact general formula for the preceding angle calculation.

## Inspect the vertex bytes

The draw writes four 12-byte vertices. Each contains two floats and a packed color. For tested edges 0 and 240 or 24 and 200, the first coordinate is `1 - edge / 120`. The other alternates between 1 and −1.56.

With each of the 32 initialized presets and both edge pairs, stages zero and twelve halve all four color channels with downward rounding. Stages thirteen and fifteen preserve them. For example, alpha 135 becomes 67 at stage twelve and stays 135 at thirteen. In [the GP-specific second draw](../optics/treatment.md) the same numeric input becomes 34 under a separate rule. Treat these as separate experiments, with no assumed straight multiplication of the two results.

The earlier [presentation study](../ring/presentation.md) compares particular frames and later scene contributions. This CPU comparison identifies one way to change the filter's input to blending. It does not measure final GP intensity or establish why a specific screen looked dim.
