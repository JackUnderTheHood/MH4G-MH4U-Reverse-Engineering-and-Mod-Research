# Is an effect still scheduled?

Q15 can follow a transient object that is no longer in its expected manager slot. Before treating it as active, check the manager, owner, effect type, generation and either the indexed slot or a separately qualified scheduler search. A stale address alone cannot establish identity.

J12-12558 reads a bucket count through the current scheduler root. It searches the receiver's heads at `+0x20 + 24 * index` and follows object `+0x0C` until a match or null. The synthetic global scheduler and receiver are the same object. The 576 controls per program cover empty lists, later buckets, first and deeper matches, absence and both lock switches.

| Entry | Tested path |
| --- | --- |
| J12-00316 | Read a synthetic thread token. Only the first acquisition by this owner goes to the underlying lock. Increment depth. |
| J12-00463 | Acquire an initially positive word using exclusive operations. The uncontended path changes its sign. |
| J12-00318 | Decrement depth. Clear the token and release the underlying lock on the last reference. |

The [scheduler test](../../tools/latch_probes.py) checks two owners separately at depths one through eight and verifies adjacent words. The local switch at scheduler `+0x10` and a shared switch independently require balanced acquisition and release. No wait path, thread race or OS service was simulated.

The [linked Q15 experiment](settlement.md) also tracks a real slot, a scheduler-only object and an absent object in synthetic memory. These CPU results do not establish particle visibility. See MVF025–028 and MVF059–065 in [the findings](findings.tsv).
