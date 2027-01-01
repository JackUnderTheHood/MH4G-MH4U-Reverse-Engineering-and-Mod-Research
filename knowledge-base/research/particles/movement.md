# Scalar failure and vector updates

The same destination and source bits serve several banks. A destination index selects a four-byte entry for the scalar or the [packed color](colors.md). An angle, a direction or a vector uses a 16-byte entry. Keep the two selectors independent even if normal updates alternate them.

| Particle offset | Inputs to check | Controlled result |
| --- | --- | --- |
| `+0x40` | Scalar source, step and lower bound | The additive route clamps a low result but returns failure. Equality succeeds. A live key clamps and succeeds. |
| `+0x60` | Three angles and the mirror | A keyed mirror negates the second and third angles. An ordinary step can include a sign draw and an extra factor. |
| `+0x80` | Side direction and copy controls | A side vector of (−3, 0, 4) becomes (−0.6, 0, 0.8). A copy option updates the source too. |
| `+0xD0` | Prior vector or key factors | Ordinary updates add the increment. A keyed path keeps three factors in the increment storage. |

Start with a scalar of one, a bound of zero and increments of −2, −0.25 and 0.25. Only the first case fails. In all three cases the new color precedes that decision. The direction write follows only the surviving cases. This gives a useful distinction between a stopped calculation and an untouched slot.

The descriptor sign bit at `+0x10C` sets particle `+0x10 & 0x8000`. The ordinary vector updater can then scale the **next** increment per axis after the destination write. On the continuing track, the [vector interpolator](../keyframes/vectors.md) uses the three stored factors. The initializer stores these in reverse draw order. The key and the plain increment are two meanings of the same storage.
