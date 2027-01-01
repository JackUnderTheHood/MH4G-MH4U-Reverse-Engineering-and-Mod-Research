# Check the extra GP draws separately from the five layers

A treated row can have just its ordinary draw. Inspect the command stream at the indexed terminal and again after the restoration. The admission mask by itself does not count emission passes.

## Find a valid claim

`BScopeCurrent` accepts 420 of 1,176 option, action and window combinations in the [controlled replay](../../tools/ring_packets.py). Five of six identity changes stop this early test. The thread word is tested later in the full identity comparison. Do not use the early result as a replacement for that comparison.

A claim occupies 124 bytes. It binds the generation, owner and thread to a block address, a row and a 26-word snapshot. `Resolve` finds the terminal and reports an 88-byte result in stream order. The position is a word index relative to the list. Both tested terminal indices within the block, 14 and 24, work. The row count must match the [index count](anchoring.md). The tests change one bit in each claimed word, vary the identity and introduce a duplicate role. No rejected claim publishes the expanded list.

## Count base treatments and optional draws

The parser needs complete current values for registers `0x40`, `0x83`, `0xDA`, `0xF1`, `0xFC` and `0x101`. A partially enabled write can complete an earlier write. The independent decoder combines the enabled bytes in order. Ninety incomplete base cases fail. All 112 complementary pairs for the six registers and C5 succeed. Unit zero being known disabled permits stale sampler values in the paired controls (RF235). The prior sampler value returns after treatment.

The fixtures check RGB changes, the vertex input on rows zero and three, the six base changes, optional emission and the final effective state. Only recipient rows two and four qualify for a second draw here. They also need matching stage, blend, depth, draw and post-draw state. For an input alpha `a` the second draw preserves the C5 RGB bytes and uses `floor((a + 2) / 4)`.

| Input alpha | 0 | 1 | 2 | 64 | 135 | 255 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Optional alpha | skipped | skipped | 1 | 16 | 34 | 64 |

Seventeen controls disable both optional draws while leaving the basic change in place. An incomplete first C5 write or a missing transition for one row can remove just that row's extra. Check the [historical missing-state and age cases](../ring/integration.md) separately. They concern admission before a draw.

## Budget the remaining bytes

For `n` qualified base rows and `e` qualified extra draws the tested requirement for all of them is `max(512, 96*n + 64*e + 32)` bytes. The final 32 bytes belong to [the native closer](sealing.md). The code first requires the fixed minimum even for a single surviving row.

| Five rows pending | 512 bytes | 576 bytes | 640 bytes |
| --- | --- | --- | --- |
| Only one extra qualifies | Base | Base plus one | Base plus one |
| Two extras qualify | Base | Base | Base plus two |

Check both the remaining logical capacity and the accessible memory extent. For each profile, 31 nonempty masks, two terminal positions, two sampler states and seven capacities give 868 submissions. There are 744 admissions and 712 optional draws across those admissions. A separate test covers all 120 row orders and all 256 input alphas. These are CPU controls. The independent decoder covers the fixture's one-value packets and checks the state at each indexed draw. It is not a general graphics emulator.
