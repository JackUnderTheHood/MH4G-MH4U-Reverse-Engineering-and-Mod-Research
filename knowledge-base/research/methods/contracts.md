# ABI and arithmetic boundaries

## Register and stack accounting

A native boundary can be demonstrated from encoded instructions even when the complete source prototype and ABI remain unknown. The Phase 2 P0 Life apply audit examined the final JPN v1.2 and USA/EUR v1.1 images independently. The native callsite shape, wrapper return, nested branch target and continuation were checked in the three images. Its purpose was to delimit the existing behavior and assess what the static evidence established about alignment and preservation. The Life-specific findings are developed in [the Life Honing studies](../life/). (XS025)

The three regions had the same 39-word executable wrapper shape. The wrapper saves four core registers and the outer LR, producing a 20-byte stack decrement, before reaching a nested call. Its common return restores those registers and loads PC from the saved outer LR. The caller's first continuation overwrites r0 and is unconditional; this supports a continuation path with no immediate observed dependency on a stable r0 return or incoming flags. The callee's full clobber set and later caller uses remain separate questions.

The native pre-call prologue saves 52 bytes of core registers, 64 bytes of VFP registers, and 140 bytes of locals. The sum is 256 bytes, preserving SP modulo eight. Corresponding raw prologue words were independently found for all three regions. Full regional source extents were available only for JPN, whose native owner still carries source-analysis grouping caveats. Treating the 256-byte local frame as proof of incoming alignment would therefore exceed the evidence. (XS025)

| Before the wrapper | At its nested call | Eight-byte alignment |
| --- | --- | --- |
| SP mod 8 = 0 | SP mod 8 = 4 | Misaligned |
| SP mod 8 = 4 | SP mod 8 = 0 | Aligned |

Both results follow from the observed 20-byte decrement. The actual entry parity, complete preservation set and concurrency assumptions were not proven in that audit. Shared timer-state use does not establish scheduler serialization or sole ownership. The archived P0 finding thus combines A-grade image and continuation evidence with a B-grade conditional alignment calculation and U-grade generalized ABI. Transfer of these regional observations to an arbitrary native caller would require its own incoming stack and register provenance. (XS025)

The same accounting applies to the prologue dispute in [the entry provenance study](entry-provenance.md). At 0x00941334 the local core and VFP saves produce a cumulative 0x38-byte decrement, which preserves eight-byte alignment if it was present at entry. Incoming alignment and the complete frame remain unknown in that case. (XS019)

## When a logical stage and a callable function share a misleading alias

The Phase 2 final-amount study separated a resolver's logical positive-damage stage from its native accumulator. Before the audit, two curated names both referred to 0x00919598. The static evidence located that address at an independently bounded function entry. Four mode-specific calls within the larger resolver pass a signed amount in r3, and the accumulator directs the amount to downstream accumulation work. A later function commits current HP. The logical final-positive gate relevant to Life is inside the resolver and consumes a local integer from the resolver frame. It requires its own local context and cannot be treated as a separately identified callable entry. (XS026, XS027)

| Stage | JPN image address, where directly established | Established role |
| --- | --- | --- |
| Resolver owner | 0x00BCFBEC | Multiple channel and mode paths |
| Final-positive gate | Within resolver | Logical block reading resolver-local +0x24 |
| Damage accumulator | 0x00919598 | Receives mode-specific signed amount argument |
| Accumulation helper | 0x0090C25C | Uses target fields near +0x298 |
| Later HP-commit function | 0x00925128 | Updates current HP near target+0x3E8 |
| Parallel category/status accumulator | 0x00919D0C | Category-0x10 auxiliary halfword path |

Independent regional evidence supported accumulator mappings at 0x0092FD6C in USA v1.1 and 0x0092FDA4 in EUR v1.1. The regional mapping therefore belongs specifically to the accumulator. The resolver-local block had no independently verified regional fingerprint of its own and was left without a regional address. The audit preserved its logical role while withdrawing the duplicate native-function identity. (XS026)

A robust function catalog gives separate identities to a callable address, its containing function, an interior positive gate, a stack-local value and a downstream object field. Following the relevant argument through each stage exposes where data is transformed, accumulated and later used. In particular, an accumulator's caller does not determine the original event producer's semantic type. A successful call or known amount remains distinct from the later HP change.

## Finite-width arithmetic and equal-offset collisions

The September 8 renderer storage correction arose in the published directory, where two address offsets had been added incorrectly. The saved bounded machine instructions already contained the correct immediate values. An arithmetic re-audit recovered the canonical manager fields. (XS028, XS029)

| Manager role | Observed effective offset derivation | Correct offset |
| --- | --- | --- |
| Base or bias | 0x6800 + 0x398 | +0x6B98 |
| Cursor | 0x6800 + 0x39C | +0x6B9C |
| Limit | 0x6000 + 0xBA0 | +0x6BA0 |

The former +0x7198 and +0x719C annotations were withdrawn. The correction was propagated through the maintained directory's function, field, object and graph views while preserving the original bounded machine windows. A concise replacement of the arithmetic values was necessary because the error originated in the derived documentation rather than the source bytes. (XS029)

The helper at 0x00BDE85C also shows why branch names should be translated into complete numeric cases. It adds the request to its cursor in a 32-bit register and performs an unsigned comparison against the limit. If the sum is strictly below the limit, the regular path supplies the requested extent. Equality goes to the second comparison, but with cursor below limit and a non-wrapping sum, the difference between limit and cursor equals the requested extent. The alternate branch can therefore return a full extent. If the sum exceeds the limit under that precondition, a short remainder is possible. The exhausted path applies when the first comparison is taken and the old cursor is at or above the limit. Zero request and wraparound are separate edge cases; no overflow guard was identified in the bounded helper. (XS029, XS030)

The adjacent rounding helper at 0x005C7C6C computes a 4 KiB-rounded request by unsigned 32-bit addition and shifts. Requests from 0xFFFFF001 through 0xFFFFFFFF wrap the addition and round to zero. These are static arithmetic outcomes rather than observations of normal game requests. The truth table retains the exceptional inputs so that an analysis or fixture can distinguish finite-width behavior from arbitrary-precision host arithmetic. (XS029, XS030)

One additional feasibility check follows from the saved table itself. Under unsigned 32-bit cursor and request inputs, a wrapped sum is strictly smaller than the old cursor. Its row combining wrap, old cursor below limit, and wrapped sum at or above limit is therefore unreachable. The row describes the subsequent comparison's outcome under an impossible input conjunction. The other wrap cases can still occur arithmetically, including a wrapped low sum when the old cursor is already at or above the limit. This is a derived consistency check on the historical case table; the original table has been retained and no machine experiment is needed for the inequality. (XS030)

The same directory update corrected another kind of offset error. At ACE504 and ACE82C, distinct incoming arguments represent producer input P, context V, scratch/state S and a record-chain input L. The relevant argument copies permit concrete local field identities. Offsets +0x34/+0x38 used on V and the same offsets on registry state R in a separate helper represent separate root-relative storage records. At +0x40/+0x44, registry initialization in R and input-side reads in P likewise need separate object identities. A further writeback shifts the active base by +0x1B8, so later use of that register at +0x10 denotes V+0x1C8. (XS028)

These audits yield a reusable standard for derived facts. Record the exact input root, follow each register's last definition, account for pre-index and post-index modifications, preserve word width and branch predicate, and compare the resulting actual read or write interval. A repeated numeric field offset or a nonzero returned pointer requires additional identity or capacity evidence. The corrected static contract does not establish the consumption and lifetime of a resource.

## Check the second word of a paired store

A field directory called `0x005CB668` a reader of the word at `+0x44`. The engine table listed it as a writer. The difference matters when checking whether a sort has enough scratch space. Start with the destination supplied at `0x00BDBA80`. This caller supplies the renderer embedded at manager `+0xA0`, a backing array and a capacity. Keep the destination separate from other arguments that also have a field at `+0x44`. [XS028, XS032]

The initializer retains the destination across its call to `0x005CDA7C`. That helper already writes the word at `0x005CDAF8`. Back in the caller, the word pair starts at destination `+0x40`. At `0x005CB690` the first word receives `floor(capacity / 2)`, and the second receives `backing + 8 * floor(capacity / 2)`. The second word therefore lands at `+0x44` even though the store uses a pointer to `+0x40`. A search for a literal displacement of `0x44` misses this write.

This confirms an initialization write. The value can change again during finalization. For the later phases see [packet preparation and retrieval](../renderer/producer-consumer.md). XF076 records the correction. The original aggregate field grade still describes the older, broader claim.
