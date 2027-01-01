# Which time reaches a transform

Start at the [transform member](../basis/groups.md). Load its owner at `+0x100` and its descriptor at `+0x104`. A member with animated options can enter `J12-02992` even when some channels are stored directly. The three gates below read the word at member `+0x10C`.

| Mask | Offset from descriptor | Seed vector | Stored fallback |
| --- | --- | --- | --- |
| `0x10` | unsigned halfword `+0x68` | member `+0xF0` | the same three member values |
| `0x20` | unsigned halfword `+0x6A` | start of the block pointed to at member `+0x128` | member `+0x80` |
| `0x40` | unsigned halfword `+0x6C` | that block plus 16 | quaternion at member `+0x90` on the ordinary path |

Add each selected distance to the start of the descriptor. Provide a populated track for each enabled branch. A null block pointer prevents the position and rotation requests in the controlled case. A zero track distance is unsafe to force. Extra rotation histories have their own path.

## Clock arithmetic

`J12-02991` takes the output, member, track and seed vector in R0 through R3. In the track header the selection occupies bits 24 through 26.

| Selection | Input | Adjustment |
| --- | --- | --- |
| 0, 5, 6, 7 | Member `+0x118` | Subtract one if positive |
| 1 | Member `+0x118` | None |
| 2 | Owner `+0x10C` | Subtract one if positive |
| 3 | Related owner at owner `+0x1D0`, then `+0x10C`. Fall back to this owner | Subtract one if positive |
| 4 | Manager `+0x64` | Subtract one if positive |

For selection two with bit `0x40` in owner `+0xF0`, sample once at that result. Otherwise add the low half of owner `+0x110` and sample again one step later. Mix these two outputs using the single at owner `+0x104`. Reusing this time calculation for a [particle](../coordinates/polynomial.md) can select the wrong clock or subtract a step twice.

## What to compare

The [CPU fixtures](../../tools/keyframes_probes.py) distinguish all eight choices, owner time zero and six, a missing related owner, a high byte in the bias, the direct flag and three fractions. The separate composition run crosses eight combinations of the gates with two pointer states, two mirror states and five times. It checks the combined scale, maximum, translation and full matrix. For the tested axis order the applied mirror changes the signs of the second and third sampled angles. Keep that step separate from the later attachment and camera adjustments.

See [the measured file population](files.md) before applying the synthetic combinations to an asset.
