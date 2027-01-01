# When a body moves a point

Use this path for a question about **position correction**. To test whether an attack actually reached the damage resolver, start at the [event and body pair](../contacts/geometry.md).

## From the roster to one body

In the J12-21359 control, mode one supplies a radius of 20. The point is in R1. With the second body centered at X = 10 and its radius one, the inclusive endpoints are −11 and 31. Positions just beyond them fail. The exact center moves to −11 in this orientation.

J12-20727 can take a separate radius in S0 and a level in R2. It inspects all 32 roster positions. The controlled actor must be active, have a matching area and have state +0x55A different from one. A nonzero byte at +0x556 forces the maximum accepted test level to nine. Otherwise the level comparison uses the definition byte at EMD +0x10. The fixture puts two there. A level of three then needs the override. An unsigned all-ones input fails even with it.

J12-20734 receives the actor in R2 and mode in R3. In mode zero use the primary list. Mode one first checks state +0x578 and falls back to +0x574 if the pointer is absent. Mode two leaves the point alone in the direct tests. A row with flags outside 0x7F4D fails this correction test. Its +0x0C field has another exclusion check. Use the [attack mask study](../contacts/filtering.md) for damage admission.

## Contacts can cancel

J12-21217 builds the scratch shape. The sphere test reports a signed gap. A gap of zero passes even though no displacement is needed. At squared separation below 0.001, small negative and positive X offsets exercise the same center fallback. Recheck this before trying to normalize a zero vector in an editor.

The routine keeps at most three accepted corrections. It adds their vectors and scales the direction of that sum to the largest penetration using J12-20731. The point starts at X = 1 in these unit-radius probes.

| Body center X values in order | Final X | What it distinguishes |
| --- | ---: | --- |
| 0, 0, 0, 0 | 2 | A repeated contact does not add four units |
| 0, 2 | 1 | Equal opposite responses cancel |
| 0, 0, 2, 2 | 2 | The fourth response has no vote |
| 0, 2, 2, 0 | 0 | Changing the first three changes the direction |
| 0, 1.25 | −0.75 | The stronger opposite response sets the distance |

The fourth float after the test point stays at 88. The successful return and the final position answer different questions. These cases do not establish a universal player movement rule. See IMF050–063 and [push_probes.py](../../tools/push_probes.py).
