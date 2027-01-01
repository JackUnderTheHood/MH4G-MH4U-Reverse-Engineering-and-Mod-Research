# Action costs, scaling and repeated responses

## A fixed request in group 10

`J12-16294` maps a single action byte to a negative request. The [tests](../../tools/aftermath_probes.py) check all 256 possible inputs, including no call. Read [the shared gauge writer](../routing/gauges.md) for the separate admission and saturation rules.

| Requested change | IDs in decimal |
| ---: | --- |
| -15 | 7, 9 through 13, 16 through 20, 22, 24 through 26 |
| -50 | 8, 15, 21, 33, 35 through 37, 52, 54 through 57, 59 through 63, 65 through 67, 83, 86, 87, 90, 93, 94, 96, 103, 114, 115, 175, 176 |
| -200 | 27, 28 |

## Conditional adjustment outside group 10

Follow the current action parameters at `+0x30`, then read the list pointer at `+8`. Four-byte rows contain a group, action and signed step. Group 255 ends the scan. A matching group with a different action is insufficient.

The caller can scale the step if bit `0x20` at state `+0x7904` is set. With the corresponding reaction bit set, quest selector two gives 2 and the other tested selector gives 0.75. With that reaction bit clear and the byte at `+0x53A` set, the optional tuning at `+0x70` supplies the float at offset four. Raw selectors 42 and 113 additionally use a factor close to two thirds for quest selector six and above. The result is truncated before the owner tests.

The fixture starts at 49 with limit 120. It compares missing ownership, an inhibiting flag, an absent pair and a successful match, including both signs of the step. These results concern the first gauge. Current HP has its own consumer.

## Response duration

`J12-16085` selects a row from the pointer bank at active parameters `+0x58`. Read a signed halfword at row +2 for response modes one or two, otherwise +4 if the secondary predicate passes, otherwise +0. The table below gives the observed constants if no row is supplied.

| Mode | Bank word offset | Fallback | Per prior count | Floor | Counter |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 1800 | 600 | 480 | `+0x7A6C` |
| 1 | 8 | 600 | 300 | 300 | `+0x7A6D` |
| 2 | 0 | 1800 | 240 | 480 | `+0x7A6C` |
| 3 | 12 | 300 | 0 | 0 | None |

Subtract the decrease times the **previous** count. Apply the floor and store the float at `+0x7AC4`. The incremented count narrows to a byte before the cap of 20. A synthetic 255 therefore wraps to zero. No assumption about live counter validity or seconds is needed. Group 10 actions 96, 103, 110 and 111 request modes 0, 3, 1 and 1 respectively.
