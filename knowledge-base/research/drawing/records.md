# Build and inspect one HUD record

Begin at J12-18953 after [the node walk](spans.md) selects a leaf. Use three bases.

* **Body** is the full leaf address plus 16. R0 points here.
* **Context** is R1. It can supply an origin adjustment.
* **Span** is R2. Follow its first pointer once to get the target descriptor.

Read `ordinal = body.word(0x48) >> 8`. Write at `target.pointer(0x18) + ordinal × target.word(0x30)`. The first value is the array address itself. Inserting a second dereference was an earlier source of error. Tests with 80, 96 and 128 byte strides keep the preceding and following bytes intact. These are **record** indices. A gap or copy can change the index without changing the input character.

## What the 80-byte writer can change

| Offset | Length | Check |
| --- | ---: | --- |
| `+0x00` | 16 | Three position floats and the scalar from body `+0x44` |
| `+0x10` | 16 | Corners relative to the selected anchor |
| `+0x20` | 16 | Four color words from body `+0x30` |
| `+0x30` | 24 | UV origin and two signed axes |
| `+0x48` | 8 | Two samples from a 4096-slot table |

Only high nibble one in the span word at `+0x0C` adds the three context values at `+0xE0` to position. With all 16 nibble values tested, a source (9, 7, 5) and origin (100, −10, 1) produced (109, −3, 6) only in that case. For the final pair, truncate body `+0x40` toward zero, negate, shift right four and keep twelve bits. Read the slot advanced by 1024 modulo 4096, then the original slot. The test supplies unique table tags to verify indices without importing the original table.

### Corners depend on two controls

When bit seven of body `+0x48` is set, multiply dimensions by the factors at full leaf `+0x28` and `+0x2C`. Divide the low nibble by three. The quotient is the X index and the remainder the Y index. J12-18955 subtracts half of each dimension times its index from both corresponding endpoints.

| Anchor | Size 16 by 30 gives these corners |
| ---: | --- |
| 0 | (0, 0) and (16, 30) |
| 4 | (−8, −15) and (8, 15) |
| 8 | (−16, −30) and (0, 0) |
| 9 through 15 | Destination preserved |

With bit seven clear two copies of the same fixed pair replace all four values. A nonzero sentinel (4, −1) distinguishes this from clearing the rectangle. This qualifies [the original finding](../renderer/glyph-shader.md) about the last two products.

### UV axes are independent

Take mode bits four through six. For origin (x,y) and window (w,h), J12-18954 writes the following pairs.

| Mode | Start | First axis | Second axis |
| ---: | --- | --- | --- |
| 0 | x, y | w, 0 | 0, h |
| 1 | x+w, y | −w, 0 | 0, h |
| 2 | x, y+h | w, 0 | 0, −h |
| 3 | x, y+h | 0, −h | w, 0 |
| 4 | x+w, y+h | −w, 0 | 0, −h |
| 5 | x+w, y | 0, h | −w, 0 |
| 6 or 7 | Preserved | Preserved | Preserved |

See DPF001–DPF019 and [letter_probes.py](../../tools/letter_probes.py). A CPU writer can leave selected bytes alone. Compare sentinel-filled output and the actual full leaf before treating a zero as a measured dimension.
