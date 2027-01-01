# What the two Wystone slots actually change

The [battle frame](../battle_hud/frame.md) calls WSF001 before HP and party rows. Its first loop updates two stone slots. Follow the type halfwords at PlayerWork `+0x2C0` and `+0x2C2`, the active timers at `+0x2C8` and `+0x2CC`, the cooldowns at `+0x2D0` and `+0x2D4` and the separate HUD highlights. QF121 through QF128 identify the Wystone inputs for [Q11](../qol/03-item-flow.md).

The count starts at zero. Each nonzero **low byte** increments it. A slot enables its parent only if the running count exceeds the zero-based slot number. In a deliberately sparse pair (0, 1), neither parent qualifies, yet the final count is one. This control tests an assumption about packed inventory. It does not establish that the game can create the sparse pair.

| First applicable condition on a qualifying slot | Child bits in order | Other writes |
| --- | --- | --- |
| Positive active timer | 1, 0, 0 | Update tile coordinates on the first and third nodes |
| Positive cooldown | 1, 1, 0 | Retain prior coordinates |
| Positive HUD highlight | 1, 0, 1 | Write four identical pulse colors on the last node |
| None | 0, 0, 0 | Leave the parent admitted |

For the active tile, take 66 plus the signed low byte minus one, subtracting one more for type 5. Divide by nine with truncation toward zero. U uses the remainder times 14 divided by 128. V uses the quotient times 18 divided by 256. For type 2 the stored pair is (0.4375, 0.4921875).

For a positive highlight `t`, truncate `(25 − t) × 20` toward zero to get `a`. At or above 12.5 the alpha byte is the low byte of `a`. Below the split it is the low byte of `max(480 − a, 0)`. Test 12.25, 12.5, 25 and 26 to distinguish the two branches and the byte conversion. Each touched node marks an existing update or asks for a new one.

The next branch combines four vetoes and two required bytes on the camera manager. Rejection hides up to five windows, clears a parent flag and resets the HUD float at `+0x284`. On acceptance, a separate control lookup can end the route at zero or 255. See [weapon rows](rows.md) for the initial positions that depend on the final count.
