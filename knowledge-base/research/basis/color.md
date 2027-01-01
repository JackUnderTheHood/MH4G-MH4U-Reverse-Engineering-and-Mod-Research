# Check the owner before changing a recovery color

The [moving item code](../../../qol/src/q15_moving_items.inc) uses slot two. `FollowRecoveryColor` checks the palette and ignores an unchanged value. It tests ownership before forwarding the new word to `J12-22238`. `SpawnSparks` follows the accepted layer path and preserves the selected green opening. The [earlier item study](../qol/03-item-flow.md) records the overall behavior.

The native setter itself takes an object, a pointer to the color word and a slot. For slot two it writes four bytes at `+0x26C`. It marks one byte at `+0x24F` and one at `+0x253`. `J12-22234` writes the same slot and only the first marker. The controls cover four slots. They do not demonstrate bounds checks, ownership, successful draw or an on-screen color.

## Follow the byte conversion separately

`J12-22235` multiplies the first three channels by the factor at `+0x23C`. Each result is narrowed to one byte before adding the corresponding byte at `+0x260`. That sum is saturated. For 225 times two, the narrowed value is 194. Adding 12 now gives 206. The high output byte comes from the original input. This example illustrates the arithmetic with separate buffers. It does not identify a particular shader.

The nearby reason predicate rejects a matching byte or a missing parent. State two with the additional parent flag checks another table. The quotient helper ignores a negative argument. In the replay, six divided by positive zero yields positive infinity. Treat these as separate entries until a caller establishes a connection.
