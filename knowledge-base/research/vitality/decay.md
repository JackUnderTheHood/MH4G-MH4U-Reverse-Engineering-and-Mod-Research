# Status amounts and decay clocks

J12-16177 dispatches five reductions in a fixed order. Each slot uses a separate pointer from the current tuning root. The default file offsets below are for a decompressed ETD member. S is the current actor state.

| Slot | ETD reference | Tune root | Signed amount in S | Float clock in S | Present files per version |
| --- | --- | --- | --- | --- | ---: |
| 0 | +0x44 | +0x34 | +0x795C | +0x796C | 102 |
| 1 | +0x48 | +0x38 | +0x7960 | +0x7964 | 103 |
| 2 | +0x4C | +0x3C | +0x7976 | +0x7978 | 101 |
| 3 | +0x50 | +0x40 | +0x7A7E | +0x7A84 | 98 |
| 4 | +0x54 | +0x44 | +0x7A8A | +0x7A90 | 68 |

Do not identify a status just from the number 600 or a nearby offset. To assign a gameplay name, trace the producer of an increment, the action gate and the consumer of the resulting state on the same actor.

## Generic reduction

J12-16212 takes the actor, an optional parameter block, an amount pointer and a clock pointer in R0 through R3. A missing block or nonpositive amount skips the operation. Otherwise J12-19237 advances the countdown with actor +0x14. At expiry the routine subtracts the halfword at parameter +4, clamps a negative result to zero and reloads the clock from the signed halfword at +2.

The [stock survey](../../tools/enemy_health.py) tests all 472 populated positions per title. It checks the native reader's relocation of 660 cells across these slots and the [paired percentage table](percentages.md). See [the measured totals](../../formats/enemy-health.json) and [the synthetic boundary cases](../../../tests/test_enemy_health.py).

## Separate reduction

After the five calls, a positive amount at S+0x7A76 uses S+0x7A78. At expiry it loses five, down to zero, and reloads 600. A positive accepted increment in J12-15995 also sets 600. Three downstream services are controlled in this test. A tail adapter passes +0x548 to the shared countdown helper.

The [reaction study](reactions.md) traces the matching threshold and the branch that can return code three. Neither this clock nor code three alone establishes the final outcome. See VTF037–056.
