# Starting gauge and optional parameter rows

`J12-15926` initializes the gauge ceiling and starting amount to 1000. It can replace the amount with a weighted value before later [gauge updates](../routing/gauges.md).

1. Resolve the current parameter block using `J12-16221`. Follow `+0x30`, then the pointer at `+4`. The selector at state `+0x417` addresses eight-byte records. The first pointer leads to a list of signed halfword pairs.
2. End the list at weight minus one. Sum the weights, narrowing the running total to a signed halfword. A missing block, immediate end or nonpositive total retains the default.
3. Take the remainder of the supplied draw by the positive total. Subtract each weight until the narrowed remainder goes negative. Store the paired level.

For (1, 123), (2, 321), a remainder of zero chooses 123. One or two choose 321. A second set of controls removes the table, supplies an immediate end, gives both weights zero or overflows the signed sum with 32767 and 1. All four keep 1000. This is an initial level. The [action weight calculation](../routing/weights.md) has different inputs. No frequency in live hunts follows from these synthetic weights.

## Two independent vector sources

| Parameter | Input | State destination |
| --- | --- | --- |
| `+0x68` | Index times 36. Byte zero, word four, triples at 8 and 20 | `+0x78BE`, `+0x78C0`, `+0x78C8` and `+0x78D8` |
| `+0x74` | Low halves of words at 0 and 16, triples at 4 and 20, final scalar at 32 | `+0x7EBC`, `+0x7ED0`, `+0x7EC0`, `+0x7ED8` and `+0x7EE8` |

The indexed reader pads the first vector only. A null table clears the selected values. The second reader pads both vectors. With a zero default vector it produces selectors 0 and 255, middle coordinates -50 and 170, and scalar 1000.

## Blast initialization

`J12-15994` starts at the ordinary definition. Follow `+0xB4` and read `+0x54` on that block. A null final pointer gives the halfword `0xFFFF`. A valid pointer supplies the low halfword. Count, buildup and transient marker are reset. Compare the [later threshold checks](../ailments/thresholds.md) before treating the stored bits as a positive requirement.
