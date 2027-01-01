# Which tint reaches a model

The composite owner exposes a callback at table offset `+0x8C`. The model reads its selector from generator `+0x3C` bits 24 to 27. At creation it can tint a temporary color and copy that into both slots. During a [later visit](update.md) it can change just the chosen output. In these tests neither call writes back to particle `+0x104`.

| Mode | First operation | Alpha |
| --- | --- | --- |
| 0 | The model wrapper skips this call | No callback effect |
| 1 | Select a palette entry via `+0x23A`. Multiply each RGB byte by the matching palette byte and the reciprocal of 255. | Multiply only with `+0x251` equal to one |
| 2 | Interpolate three values from `+0x258` at time `+0x230` and replace RGB across the span | Preserve each original alpha |
| 3 | A nonzero byte at `+0x24E` allows RGB from `+0x268` | Multiply only with `+0x252` equal to one |
| 4 | A nonzero byte at `+0x24F` allows RGB from `+0x26C` | Multiply only with `+0x253` equal to one |

For enabled alpha, convert both inputs to singles, multiply each by the single-precision reciprocal of 255, multiply the results, scale by 255 and truncate. The RGB replacement gate accepts 255 while the alpha gate requires **exactly one**. The [recovery setter](../basis/color.md) marks slot two. For a type-five consumer check mode four before connecting that write to a changed color. Other effect types require their own check.

The timed override uses 16-byte rows with a single time and three values. A negative-time row terminates the search and supplies a fallback for a time outside the intervals. Use strictly increasing finite times and a positive number of colors. The caller supplies one on the model route.

After that selection, owner `+0x228 & 8` or a positive session check can skip the final pass. Otherwise it multiplies the three RGB bytes by `+0x23C`, truncates and takes the low byte, then adds the three contributions at `+0x260` with saturation. It retains the alpha already present. A large product can wrap **before** the addition. Direct controls include a multiplier of 1.5, a nonzero contribution, several gate combinations and an untouched color just outside the span. A direct call with selector zero also reaches this last test. The model wrapper does not make such a call for zero.
