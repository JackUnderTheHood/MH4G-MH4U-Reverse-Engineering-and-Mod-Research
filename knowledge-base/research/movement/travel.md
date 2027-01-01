# From a stick sample to a position update

## What short-ledge permission changes

Q15 owns a small command table. The linked helper installs it only when the actor's command pointer is empty and clears it only when it still owns that pointer. A foreign pointer remains intact. The generic native initializer J12-19880 receives a player, pointer and signed value. It has many callers and performs no equivalent ownership check itself.

| Work location | Effect |
| --- | --- |
| `+0x100` | Store the supplied table pointer |
| `+0x104` to `+0x109` | Clear three halfwords |
| `+0x10A` to `+0x139` | Clear 48 bytes through J12-00299 and the aligned fill path J12-04498 |
| `+0x13A` to `+0x13F` | Retain the six sentinel bytes in the test |
| `+0x140`, `+0x144`, `+0x148` | Convert the signed input to float, zero a float, then clear a byte |

The preserved bytes are unclassified. The caller supplies zero for the signed value here. Repeatedly assigning the same pointer would still reset state.

## Which way and how far?

J12-19706 normally returns zero below strength 50, one from 50 through 109 and three from 110. For kinds 4, 5, 6 or 15 it can return zero first when the body and work controls both equal one. The classification occurs inside a range also containing unrelated operations. The larger range retains its own evidence. For stick angles see [direction helpers](../controls/directions.md).

J12-10202 and J12-10203 interpolate cosine and sine using a 16-bit turn. J12-18619 rotates X and Z in place. J12-19520 starts along local X. J12-19522 uses a forward step, takes the low halfwords of three rotation words and adds the horizontal components after applying the actor step. Pure yaw can make these two paths look similar. The tests vary the other rotations too. Each path was checked at 384 combinations and preserved the finite Y coordinate. [Ground evaluation](floor.md) is a separate decision.

J12-19281 makes negative motion speed positive and sets flag two before a request. J12-19249 handles the primary channel and can request a secondary reset. The motion binder is a test boundary. See MVF003–017 and MVF030–048 in [the findings](findings.tsv).
