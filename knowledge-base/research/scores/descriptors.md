# Follow a candidate into the target vector

SCF042 through SCF054 test the distinction between choosing an index, writing a descriptor, resolving its coordinates and requesting an action. Work with one actor and the state S behind actor +0xE28.

## One complete controlled path

1. Enable the tested threshold branch, clear the eligibility masks and put 20000 in just one primary lane. Supply a populated program 3 directory and a separate program zero entry.
2. Call J12-15949. It installs program 3 and leaves the crossing lane in S+0x3E0. Run the normal interpreter on the same state, with a synthetic action command.
3. On the Japanese path through 0x00938DC4 the index arrives in R3 and the selector is zero on the stack. J12-15864 builds the column pointers. J12-16084 writes the triple and calls J12-15944. Mode 2 preserves the supplied index.
4. Inspect the bytes at S+0x278, +0x27A and +0x27C. They now read 1, 2 and the varied lane. The caller reaches J12-16056 and J12-16248. The vector at S+0x218 takes the position of that specific hunter. The test deliberately changes the vector with the lane.
5. The stream then requests group 7 and ID 18. The acceptance call is intercepted. No accepted action, sustained opponent, hitbox or HP result is inferred.

[The fixtures](../../tools/descriptor_probes.py) repeat this path for all four hunter slots in each program. The supplied manager contains an empty auxiliary list and the external filters are controlled. This closes a bounded edge left open in [the earlier caller study](../monsters/target-selection.md). A different program can use another route.

## Selector and type have separate jobs

The selector chooses parallel columns. For selector 1, add one to each byte base, four to +0x280, two to +0x288 and sixteen to +0x218. It need not equal the actor index. J12-16055 reads four operands for command one and can author then resolve the descriptor. A separate reuse path can retain a current descriptor.

| Descriptor type | Coordinates used in the test | Rejection control |
| --- | --- | --- |
| 1 | Hunter body +0x10 | Different area |
| 2 | Secondary state +8 | Different area |
| 3 | Active peer state +0x198 | Different area |

The cross-area controls leave a previously stored vector intact. Reading a plausible vector after a failed lookup can therefore be misleading. Record the caller, actor identity, current area, registry entry, actual stores and descriptor generation. For the earlier interventions see [the aggro experiments](../monsters/aggro-experiments.md).

## Ordering and count

J12-15798 snapshots the actor position and clears transient bytes. With the two tested gates open, the calls run in this order.

1. J12-15859 and J12-15858 update distances.
2. Two preparation calls include the mask author at Japanese 0x008FE96C.
3. J12-15810 updates six threshold quantities.
4. J12-16521 updates actor scores.
5. Another helper runs before J12-15949.

The order test intercepts these callees. Either a nonzero preceding result or a nonzero S+0x79B8 skips the sequence. It gives no fixed calls per second. The separate connection test runs the real selector, interpreter, normalizer and resolver before intercepting acceptance.

The regional ledger counts 62 direct tests for the six new entries per version. Four selector and four interpreter calls per version also run inside the connection check. They are excluded from that ledger total because those entries already have their own test families.
