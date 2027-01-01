# Check the two copies made during program refresh

The earlier [binding study](../renderer/producer-consumer.md) showed that an optional path could replace one pointer. J12-11670 exercises two separate copies. Start at J12-11713 on a [fresh program record](../drawing/bindings.md), historically called Q. If the low half at descriptor `+0x14` is nonzero the helper receives the context, Q and descriptor in R0 through R2.

| Descriptor flag | Pointer in Q | Bytes copied | Bytes reserved |
| --- | --- | ---: | ---: |
| `0x02` | `+0x10` | 132 | 144 |
| `0x04` | `+0x14` | 20 | 32 |

Both flags can be set. The second copy follows the first. In the zero-command controls each flag redirects only its respective pointer. The two original arrays remain unchanged. These checks assume valid sources, suitable flags for the operations and enough command space. The original observation TF068 still describes the path with no optional override.

## Locate the operations

All offsets here are relative to the program descriptor. Read a word-array address at `+0x1C`. Skip a number of **words** equal to the sum of these four values.

* Low 24 bits at `+0x20`
* Low 24 bits at `+0x28`
* High eight bits at `+0x30`
* Low five bits at `+0x34`

The next nine bits of `+0x34` count the floating-point operations. Bits 14 through 22 count the [selector operations](selectors.md). Process them in that order. A command is one word. Bits 0 through 4 select a pointer in Q's dependency vector beginning at `+0x1C`. Bits 5 through 13 give a further **word** offset from that pointer. Bits 14 through 20 select the operation for the current pass. The same operation value in another pass can have a different effect. Confirm the selector, dependency count and available data before reading.

## Float pass

For stages `j` from zero to five, a group in the long copy begins at `12 + 20 × j`. Add ten times `j` to the base operations 7, 8 and 9.

| Base operation | Destination within group | Measured action |
| ---: | --- | --- |
| 7 | `+16` bits 0–1 | Set the first scale |
| 8 | `+16` bits 16–17 | Set the second scale |
| 9 | `+12` | Write four bytes from four components |

J12-12371 returns one for 2.0, two for 4.0 and zero for the remaining controls. A value just above two also produces zero. Color bytes use truncation after multiplying by 255. Operation 10, outside the repeating triplet, updates four bytes at long copy `+8`.

The short copy contains five packed triples. Keep the high two bits in each word. The three inputs go to ten-bit fields in descending order at shifts 20, 10 and zero. Operation 62 updates byte offset four with a factor of 255. Operations 63, 64, 65 and 66 use offsets zero, eight, twelve and sixteen with a factor of **256**. For (0.25, 0.5, 1) these store (63, 127, 255) versus (64, 128, 256). Treat this as a difference in CPU packing. A blending or brightness conclusion would also need a matched draw and output sample.

COF001–COF022 and COF029 link to [the native controls](../../tools/combiner_probes.py). The tests use synthetic values and controlled pointers throughout.
