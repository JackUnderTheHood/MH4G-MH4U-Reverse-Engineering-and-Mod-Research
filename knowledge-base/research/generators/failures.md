# Reading a generator failure at the right boundary

Record the owner serial, resource, row count and **which function just returned** before interpreting owner +0xF0. Several causes share a bit.

| Observation | Controlled cause |
| --- | --- |
| 0x01000000 at J12-19138 | No accepted descriptor |
| 0x02000000 at J12-19138 | No storage or unsupported accepted class |
| 0x04000000 at J12-19138 | A constructed generator rejected initialization |
| 0x04000000 at J12-19135 | Ordinary scratch unavailable |
| 0x02000000 at J12-19135 | Member storage unavailable |
| 0x04000000 before the row builder | Missing list or zero rows in the owner initializer |

## Count the linked nodes too

With two accepted rows, force the second allocation to return zero. One node needs release. Now allocate both and force the second virtual initializer to fail. The builder has one success but two linked nodes. J12-19126 invokes the cleanup slot on failure. The second run returns both nodes in order to the pool. The enclosing [request](../owners/requests.md) can still leave a registered owner.

The rollback controls cover 18 ordinary kinds with both flag words and three separate failure points, 108 combinations per program. The constructor and deleting slots execute. Synthetic allocation and initialization results isolate each failure. The later active-particle loop is outside this check.

## What to check next

For the historical [dependency failure](../ring/resources.md), inspect the exact resource request and live dependency status before attributing an identical bit to a missing animation. A constructed object, a successful initializer, a draw submission and a visible layer each need their own evidence.
