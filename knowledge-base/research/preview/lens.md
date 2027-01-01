# Check the angle unit at the call boundary

The earlier [display study](../display/projection.md) identified four camera fields. Converting degrees to radians twice changes the lens dramatically. Read the active entry before supplying arguments.

| Camera field | Register at the builder | Meaning |
| --- | --- | --- |
| `+0x34` | S0 | Near distance |
| `+0x30` | S1 | Far distance |
| `+0x3C` | S2 | Vertical degrees converted to radians |
| `+0x38` | S3 | Aspect |

The small adapter starts at `J12-02756 + 0x38`. The allocation path at the beginning of that span is unrelated. The adapter loads fields and transfers directly to `J12-19966`. Calling the builder itself requires radians.

The vertical coefficient is the reciprocal tangent of half the vertical angle. The horizontal coefficient divides it by aspect. With near N and far F, the depth terms are `-F/(F-N)` and that value times N. The controls compare the direct builder with the adapter across 36 finite input combinations, including 5:3 and 4:3 aspects. A marked matrix template identifies untouched positions.

Use the [camera slot study](../projections/README.md) for eye selection and projection. A correct lens alone cannot establish UI scaling, clipping or a displayed world point.
