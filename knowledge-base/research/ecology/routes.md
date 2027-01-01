# From an AI operand to the next room

J12-16183 receives a mode byte and a second byte in the command stream. For modes 1, 2 and 6 an operand of 253 takes the destination from S+0x1F4. Below, the synthetic actor starts in room 1, the destination is 5 and the selected hop is 2.

| Mode | S+0x201 | S+0x202 | Scope |
| --- | ---: | ---: | --- |
| 0 or unrecognized 7 | 255 | 255 | Clears the two operands in the tested cases. |
| 1 | 2 | 5 | Keeps the goal while publishing the next hop. |
| 2 | 2 | 2 | An accepting helper allows the intermediate room to replace the goal. |
| 3 | 3 | 3 | The position helper returns 3. |
| 4 | 3 | 3 | An absent lookup takes the same fallback as mode 3. A successful lookup follows another path. |
| 5 | 254 | 254 | Preserves a special value. |
| 6 | 5 | 5 | Publishes the goal directly. |

The 96 cases vary mode, operand, prior marker and request. A nonzero request, non-255 goal and a valid different next room set +0x1F2. Failure of this condition does not undo a prior marker. IF152 and IF153 show why an operand alone is a poor predictor of the requested area.

## Admission, hop and fallback

1. J12-16176 checks an optional room list for the scene before checking the row. A missing room in a present list can fail even when the matrix would allow it. The special scene and current room have separate handling.
2. J12-16426 uses the current manager's scene, obtains a graph through J12-13539 and passes the source and goal to J12-13567. Its first stack argument is the saved halfword at S+0x799E. The next carries the actor key.
3. For the ordinary path a same-room goal returns directly. A missing row, room sentinel or direct cell of minus one can yield 255. Values zero and one take the goal. For longer paths, scan source neighbors whose value is one, then minimize each neighbor's signed byte for the goal. In a tie, take the saved value modulo the count, in increasing room order.
4. A 255 result can turn back into the requested goal in the wrapper. The scene-13 test in that fallback reads the actor's scene byte. The admission result, raw hop result, fallback and published pair are four different observations.

J12-24179 returns the room index bound, which can include absent rows. Outside scene 13 the low byte selects a table for scene numbers below 22. In scene 13 it scans up to seven records at manager +0x71C with stride four. At zero-based index k, code one returns k+2 and code two returns k+1. No matching code returns seven. This dynamic case has additional route predicates and is outside the [ordinary graph sweep](field-graph.md).

See ECF037–046 and the [executable cases](../../tools/ecology_probes.py). A test of publication alone cannot settle when movement starts, which transition guard will win or whether a terrain obstruction permits arrival.
