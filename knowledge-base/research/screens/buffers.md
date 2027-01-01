# Read the upper and lower pointers that the CPU actually publishes

Each device bank contains three 52-byte descriptors. The first upper bank begins at +0x6C2C, the other upper bank at +0x6CC8 and the lower bank at +0x6D64. For a chosen slot read the pointer at +0x18, pixel stride input at +0x24 and format at +0x30 within that descriptor. Check the original [surface allocation evidence](../display/projection.md) before changing any dimensions.

## Predict the published pair

In J12-21258 the upper route uses distinct banks only if `(active & 0x07000040) == 0x01000040`. Otherwise both pointers come from the first upper descriptor. The selected lower route passes a null second pointer.

With a positive steady slider and an edit enabling ULCD, three successive queued presentations in the fixture give this sequence.

| Call | State used for submission | Upper pointers |
| ---: | --- | --- |
| 1 | Previous state, bit six off | Same |
| 2 | New state with bit 26 set | Same |
| 3 | New state with both change bits clear | Distinct |

This explains why a [second transfer](frames.md) or a positive property read can disagree with the submitted pair. The test initializes both upper banks to different addresses. In a live report, check both the selected banks and the actual addresses. Nothing in the comparison measures which pixels a user sees.

## Translate and commit

J12-25489 selects width 400 for modes 0x700 and 0x702 and 800 for 0x701. That width is independent of the 240-pixel stride input used in this test. J12-25496 maps the input format and uses J12-10271 to classify the first pointer against two memory ranges, each inclusive at the start and exclusive at the end.

| Input format | Bytes per pixel | Format code | Bytes at 240 pixels |
| --- | ---: | ---: | ---: |
| 0x8051 | 3 | 1 | 720 |
| 0x8056 | 2 | 4 | 480 |
| 0x8057 | 2 | 3 | 480 |
| 0x8058 | 4 | 0 | 960 |
| 0x8D62 | 2 | 2 | 480 |

The CPU format includes 0x100 for the in-range controls or 0x300 for the outside address. Upper modes contribute 0x40, 0 or 0x20 respectively in numeric order. The zero format control preserves the slot. Here 0x400 chooses the upper display and both 0x401 and 0x402 take the lower route.

J12-25502 reaches J12-10267 with a normalized screen number. The latter accepts zero or one. It writes the other 28-byte record at +4 or +32 and updates bytes zero and one of the control word together. With a direct screen number of two neither record changes. Observe this final CPU boundary separately from any panel update or GPU work.
