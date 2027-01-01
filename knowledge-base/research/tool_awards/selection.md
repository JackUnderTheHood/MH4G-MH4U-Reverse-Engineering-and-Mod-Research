# Selected row, active item and HUD state

A useful negative control for Q12 is to put different IDs in two places. Put `0x0790` at body row 44 and `0x078F` at row 8. Set work `+0x584` to select one and work `+0x586` to the opposite item. The marker in J12-20185 follows the row. The [tool debit](wear.md) follows the use ID.

The initial values are described in [quest setup](../wystone_init/setup.md). A stock setup can select row 44 itself. An ID of `0x0790` here proves neither that the expansion owns a row nor that a particular item should display unlimited quantity. See QF468, QF469 and QF471 for the separate gates.

The HUD update takes the actor in R0 and two small state pointers in R1 and R2. It reads the selected ID at body `+0x236 + 4 × index`. Supply a valid index. Work `+0x588` controls the mode. The following byte carries a force bit.

| State | Inactive | Active |
| --- | --- | --- |
| First receiver, byte 0 | Store the new marker | Same |
| Byte 1 | Decrease toward zero | Increase by one below ten |
| Byte 2 | Reset to zero | Increment as a byte. Replace 90–99 or 190–255 with 40. Mask `0x20` at work `+0x589` then forces 100 |
| Byte 3 | On a change, use 16 for a new match and zero for a loss. A stable match rises toward 16 | A match moves one step toward three |
| Second receiver, byte 1 | Subtract 16 down to zero | Add ten up to 150 in the tested range |

A stable miss at byte 3 steps down if positive and caps the result at three in either mode. A change from a match to a miss while active uses this same decay. The second receiver is a separate input. A single four-byte description of both controls would lose that distinction.

The replay compares 4,800 updates per region, including the 8-bit wrap at 255, the low end of the second receiver and the boundary between a regular and a forced step. No screen output is assumed.
