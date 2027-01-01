# Distinguish a departure request from an area change

The old [departure study](../monsters/ecology-departure.md) records native traces and counterexamples. The new [replays](../../tools/ecology_probes.py) let a developer vary one input at a time in all three programs. S means the current state reached through actor +0xE28. The actor's first pointer leads to the method table.

## Follow a sample

1. J12-16519 reaches the start of the first normal program with a saved sample. In the tested path a clear S+0x1F2 allows J12-16368 to pass it to the actor's +0x108 method. One earlier check and the action sink have controlled answers.
2. The fixture sets actor state bit 9 at +0x1B4 to skip a manager check. The +0x108 slot points to J12-16378, the shared reason-zero helper. Each real species must be checked separately. The observed callback arguments are the actor and the sample.
3. An ordinary false result clears four bytes at +0x1F1 through +0x1F4 to 0, 0, 0 and 255. Either result clears +0x7A66. A second draw replaces the sample. With the transition flag already set, the same program boundary skips the call and the second draw.
4. The draw routine J12-03637 selects a halfword at context +0x20 plus twice the lane index. It replaces a zero input with one and stores the product of the input and 176 modulo 65363. The tests cover three lanes. The joined interpreter case uses lane one with ten starting values in two states.

## How a peer changes the cutoff

A positive +0x1FC suppresses this attempt. Otherwise J12-16314 installs the next delay. With a positive +0x7A34, the delay is 720. In that timed path a mode at +0x34C other than one triggers the request immediately. In the ordinary path the delay is 2700, or 3600 with +0x53A set or bit 5 at +0x7E80 set.

The scan considers up to 32 slots, skips the current slot and requires an active peer in the same room outside groups 11, 12 and 14. Rank normally comes from EMD byte 17. For keys 112 through 115 and 119 through 122, bit 5 of +0x7E80 can substitute rank four. Seven explicit keys and the signed halfword list reached through EMD +0x64 follow another path. When bit 0 at +0x1B4 is set on both sides, that path can raise the first timed row to the second.

| Highest qualifying peer | Ordinary cutoff | Timed cutoffs for buckets 0 through 4 |
| --- | ---: | --- |
| None or lower | 0 | 10, 20, 40, 60, 100 |
| Equal | 15 | 40, 40, 60, 100, 100 |
| Higher | 30 | 60, 80, 100, 100, 100 |

For a positive timer subtract it from 3600, multiply by the single-precision reciprocal of 720, truncate to unsigned and cap at four. Bits 1 through 3 of +0x7A38 can force 100. The comparison is strict. A draw of 60 modulo 100 fails a cutoff of 60. A successful timed result sets +0x7E70. The cutoff table alone does not give the frequency of departures during play.

## Read all four bytes

| Reason or result | Evidence | Meaning in the tested path |
| --- | --- | --- |
| 0 | ECF004 | Peer or timer decision. Destination 255. |
| 1 | IF135 | HP ratio and other gates. |
| 2 | ECF022 | [Residence](residence.md) expired or crossed its threshold. |
| 3 or 4 | ECF005–006 | Check delay and eligibility. Compare a draw with the selected rate. The controlled peer record changes both reason and destination. |
| 6 | ECF008 | An explicit different room passes its admission test. |
| 9 | ECF007 | Prefer the closer eligible hunter room. In the two-person test an eligible hunter already present vetoes the request. |
| Existing reason | ECF009 | In scene 13 the first flag can set the request with no fresh reason or destination. |

A positive request does not establish acceptance, flight, disappearance or arrival. See [room publication](routes.md) and the [historical rollback experiment](../monsters/aggro-experiments.md). Recheck the actor, state, program cursor, action and authoritative room before treating a move as complete.
