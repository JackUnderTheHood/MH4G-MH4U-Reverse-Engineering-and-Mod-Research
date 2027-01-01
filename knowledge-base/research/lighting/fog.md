# How distance changes two owner color inputs

Start at `J12-22232`. A missing [ColorFog entry](lookup.md) or the bypass at owner `+0x228 & 8` resets the RGB multiplier to one and clears the addition. Otherwise obtain the effect point and camera reference, then compute their Euclidean distance. The unattached case reads owner `+0x40`. A bound parent can redirect the calculation to an attachment or to the translation of its matrix.

## Calculate the two terms

For the ordinary control, the response is zero through the start distance and one from the end onward. It rises linearly between them. Use increasing bounds. For mode two the positive-scale examples agree to within one millionth with `1 − exp(−distance / scale⁴)`. Inputs of one, two and four distinguish this exponent from a reciprocal linear falloff.

Multiply the response by half the strength at `+0x50`. Call that amount `t`. Evaluate the following operations in single precision before the integer conversions.

| Owner field | Controlled calculation |
| --- | --- |
| `+0x23C` | `1 − t` |
| `+0x260` low three bytes | For each channel use `(int(255 × channel) × int(256 × t)) >> 8` |
| `+0x263` | Zero |

For a default color, multiply each original byte by the first term, truncate and keep its low byte. Then add the corresponding second term with saturation. The high byte survives this operation. A [separate product](defaults.md) can already have changed it.

The two stages quantize at different times. Replacing the whole calculation with a single rounded interpolation changes the result. For a direct counterexample see [two shared outputs](ambiguity.md). The camera and color controls are test values. They do not identify a particular map's settings.
