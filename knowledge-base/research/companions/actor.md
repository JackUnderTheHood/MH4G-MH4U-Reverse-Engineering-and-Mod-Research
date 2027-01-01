# From the actor table to the event argument

`J12-17030` installs the Palico method table. It sets actor `+0x3C78` to the inline area at actor `+0x3C80`. The last reset word is work `+0xDFC`. Its end is the end of the allocation, as `0x3C80 + 0xDFC + 4 = 0x4A80`. Admission then stores its third argument there. The state pointer at actor `+0xE28` is separate.

| Region | Direct builder | Method at table byte `+0x84` |
| --- | --- | --- |
| JPN | `0x00967440` | `0x00AEDF70` |
| USA | `0x0097DD58` | `0x00B05154` |
| EUR | `0x0097DD90` | `0x00B051A4` |

The method returns the unsigned halfword at actor `+0x244`. The address lies inside the historical interval `J12-19199`. The block record identifies this specific virtual target. It does not classify the preceding code. Compare `MCF017` for the ID within a [motion layer](../motion/README.md).

For each of 40 combinations per image the probe builds a typed actor, varies the actor pointer, motion, comparison byte and serial, then executes the stock direct event path with a blank synthetic input. A different value at `+0x248` catches a neighboring read. The common initializer and serial update run as well. The word at event `+0x6C` follows the motion ID even when it is 65,535. The original actor, owner and comparison byte follow their own inputs.

Use this field to compare a direct companion's motion where this table was confirmed. Another class can implement a different method at this position. The test controls the base constructor and unrelated service implementations. It does not execute a quest.
