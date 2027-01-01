# From a saved swatch to a material call

For kinds 1–5, `J12-04227` copies the word at `+0x04` as an unsigned halfword. It tests the halfword at `+0x12` in this order.

| First set mask | Result | Actor initialization on a present model |
| --- | --- | --- |
| `0x4000` | 1 | Expand the 5–6–5 swatch |
| `0x2000` | 2 | Same conversion |
| `0x8000` | 3 | Cycle through eight anchors |
| None | 0 | Look up the default pigment |

Other kinds clear the output and return zero. Preserve unrelated bits. AF018 describes the flag byte at `+0x13`. AF071 concerns weapon honing at the same storage location. These views are conditional on kind.

## Two paths that can disagree

`J12-19316` requires model state 1 or 2. It uses the body color at `+0x40` for an empty definition ID or a missing model for that sex. Otherwise it takes one of the four paths above. The high and low five-bit lanes use `(lane × 2106) >> 8`. The middle lane uses `(lane × 1040) >> 8`. The output bytes follow high, middle, low, then 255.

For mode 3, `J12-19298` reads the float phase at `+0x54`. With a nonnegative integer part `q`, take anchor `(q >> 4) & 7` and its successor modulo eight. For `t = q & 15` and channels `a` and `b` compute `floor(a × (16 − t) / 16) + floor(b × t / 16)`. Rounding the sum just once can differ by one. The tests sample the actual anchor colors privately and predict every intermediate value over two turns. They do not infer a clock rate.

The [slot setup](models.md) path treats every nonzero swatch mode as packed color on the tested present models. Mode 3 also follows that path there. Do not assume that two callers initialize the same swatch identically. Follow the later update separately.

`J12-19216` receives a model, a packed color pointer and a channel number. It forwards four floats to virtual slot `+0x20` for **each** matching material. Channel 3 is one use. The tests include duplicate hits, missing matches and other channels. This is the end of the measured color path.
