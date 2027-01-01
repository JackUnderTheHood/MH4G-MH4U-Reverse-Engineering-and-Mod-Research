# A periodic tick and a burst reach HP differently

AMF030–042 separate three events that can happen close together. Poison stages an amount. Blast adds to a part ledger. The parent can make two distinct HP calls.

## Reproduce a poison step

Use an artificial duration of 60, period 12 and amount 8. J12-16261 clears the previous staged halfword. For an active application with a row, J12-19202 adds the actor's float step at +0x14 to the elapsed float at state +0x7970. Compare the integer quotients by the period before and after that addition. If they differ, store **one** amount at +0x7A6E. These are native step units. Keep them separate from wall-clock milliseconds.

| Initial elapsed | Step | Staged amount | Result with readiness set |
| ---: | ---: | ---: | --- |
| 10 | 1 | 0 | Active at 11 |
| 11.5 | 0.5 | 8 | Active at 12 |
| 11 | 37 | 8 | Active at 48 despite multiple intervals |
| 59 | 1 | 8 | Active at exactly 60 |
| 59 | 2 | 8 | Cleared after staging |
| 60 | 1 | 0 | Cleared without a new interval |

The duration test uses **greater than**. The unready control can clamp the timer to 60 instead. An active application with no parameters clears. None of these timer calls writes HP directly. The [attachment request](requests.md) has a different timer.

## Reproduce a mixed settlement

Choose a shot contribution of 50 in slot zero, a poison tick of 8, and a blast requirement of 53 with a fixed amount of 105 in slot one. Set HP to 1,000. In the ordinary control the sequence is as follows.

1. The shot reaches J12-15955. The tick is staged separately. HP stays at 1,000.
2. A buildup of 52 misses. With 53, J12-15871 writes the burst at its own +0x70. It also checks selector 126 for an optional ledger. State +0x7AB9 is three at the store and returns to zero later.
3. At J12-15953 +0x8F4 the staged poison amount reduces HP to 992. At +0x93C the two ordinary-bank values together remove 155. HP ends at **837**. The two helpers can each make [multiple stores](../vitality/hp-writers.md).
4. Bit zero at state +0x1B4 can allow restoration to one after a lethal intermediate result, even twice in the same test. At zero HP the tested tick remains staged through the reaction handoff. With mask 0x200 at +0x420 and the tick present the sampled code is 17. The ordinary lethal control uses one.

The controls cover seven starting HP values and 336 combinations per region. A later reaction transfer is intercepted. The test includes all eight blast slots and reverses the optional selector order. See [status_probes.py](../../tools/status_probes.py) and [the ordinary settlement](../impacts/settlement.md).

The [member check](../../tools/enemy_damage.py) also uses every present poison header to cross one actual period, commit its amount and test expiry. For each blast header a slot-zero case checks the fixed amount against HP. All eight attachment inputs are then tested separately. These are per-member controls with injected state, without game playback.
