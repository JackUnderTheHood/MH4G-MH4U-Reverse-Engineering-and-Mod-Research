# When a system object is ready to inspect

Start at the [registered descriptor](../type_catalog/descriptor.md). The word at its table +0x08 is the creation method. A successful allocation tells us the requested size and alignment. A second check must establish what returned, which table it left in the object and whether it published a pointer.

The [creation table](../../objects/system-creation.tsv) covers all 63 allocating descendants of `cSystem` in each program. The common base itself returned zero without calling the allocator. These are attempts by region, including repeated class labels across programs.

| Outcome in isolated memory | JPN | USA | EUR | What the test establishes |
| --- | ---: | ---: | ---: | --- |
| Returned | 35 | 34 | 34 | Supplied pointer returned, stack balanced, guards intact, final type checked |
| Unmapped read | 10 | 10 | 10 | A required value could not be read |
| Unmodeled service | 9 | 10 | 10 | Another service was needed |
| CPU exception | 9 | 9 | 9 | The guest could not continue this path |

First force the allocator to refuse the request. A successful refusal returns zero and leaves both object and global memory unchanged. Then supply an aligned buffer with guards. The system survey keeps a complete result only if it reaches the return, writes within the tested bounds and calls the method at final table +0x14 to recover the original descriptor. It compares zero and nonzero initial fills and exercises a second request. Inspect [the repeat test](repeat.md) before assuming both calls do the same work.

Two independent memory setups address different questions. One keeps reconstructed descriptors in otherwise isolated program data. The other retains all the side effects of the selected registration bodies. All 103 returns have matching control summaries and marker results in both setups. On incomplete paths `last` is the last recorded program instruction in the isolated test. The table deliberately leaves the final state empty. A publication store can happen before failure. For example, the initial `sMhMain` trial reached a service boundary after storing the supplied base. With registration effects retained, the Japanese path instead exhausted a separate 160,000 instruction test. Reproduce the observed dependency before extending that investigation.

## Identifying separate constructor bodies

Ten successful methods in each program end their allocation path with a direct jump to a separate body. The test enters that destination independently and checks the full instruction sequence from the transfer to the return. Look up `SIF100` through `SIF109` for the ten roles. A base call inside an inline constructor is a different operation.

Use the [creation table](../../objects/system-creation.tsv) for the exact branch and destination. In particular, `sLtHID` transfers at +0x1C and the other nine at +0x3C. The `sGameControl` constructor has a [reference gap](peers.md). The measured addresses are available even where the main index leaves a pair open.

The controlled allocator, empty dependencies and guest setup are specific to this experiment. A successful return says nothing about a running session, a save, an on-screen element or hardware readiness.
