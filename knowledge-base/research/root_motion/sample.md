# From layer samples to moving the root

`J12-16554` can return a triple with a zero fourth lane, a quaternion, or both. Its clock input is in S0. The test supplies separate fallback values at the two global inputs. With two active layers, the second can become the first valid one if the main motion is absent.

| Test | Result for the sampled layers |
| --- | --- |
| Motion ID `0xFFFF` or pending mask two | Skip this layer |
| Time outside zero through layer `+0x54` | Limit it on that layer |
| Mode `0x800` | Round the limited time down before both cursor reads |
| Mode `0x100` | Invert translation X and quaternion Y and Z |
| First usable layer | Take its sampled pair directly |
| Later layer, ordinary mode | Interpolate translation and normalize a sign-adjusted quaternion blend |
| Later layer, `0x40000` | Add weighted translation and compose the rotation with a weighted delta |

The translation and rotation [cursors](../curves/cursors.md) begin at layer `+0xD8` and `+0xE8`. Each later weight is layer gain `+0x48` times the corresponding scalar at `+0xE4` or `+0xF4`. In the tests a quaternion with a negative dot product changes sign before weighting. A null output does not prevent calculation of the other output.

## Displacement correction

The tick can call `J12-19242` on an active delayed transition. Mask two in actor `+0xD60` suppresses it. With positive step and positive span, the ratio in the tested inputs is the smaller of one and `delay / min(step, span)`. The span is at main layer `+0x40`. Multiply the cached share at layer `+0x60` and its complement by that ratio before calling the correction.

The correction uses the earlier playback position and `step × rate`. With positive input it samples from the greater of zero and the earlier position minus this increment, up to the greater of the increment and the earlier position. Each sample is subject to its layer limit. It combines the sampled difference and the cached displacement times the increment, using their respective weights. Then it applies the three actor scale values, rotates the result and adds it to `+0xD00`.

The independent calculation uses linear input lanes, four cardinal turns on each axis, several step sizes and a clock past the endpoint. The real sampler and trigonometric lookup run. An isolated test feeds constant transforms through the stock descriptor readers. These controls establish CPU movement before any terrain response.
