# Which player does a helper read?

Start with the actor in R0. Read the pointer at `+0xE30` for the body and the pointer at `+0xA29C` for the work area. Both are 32-bit links. The [Life Honing constructor observation](../life/native.md) can put the body at actor +0xE38. The consumers tested here actually follow the link. A fixture puts stamina 909 and HP 999 in that inline area while the linked body holds different values. The linked body wins. This shows how to construct a discriminating test. It does not establish whether the game ever relocates this body.

## Local ownership

J12-24319 compares the body slot at +0x33 with a signed session byte at +0x2F. A session byte of 255 decodes as -1. It will fail even if the body byte is 255. In session mode 2 at +0x2B, eligibility instead requires slot zero and body kind +0x30 different from 3. The HP and stamina writers use this decision. A lookup in the selector lists can succeed without proving eligibility.

## Three adjacent arrays

| Offset on body | Extent | Consumer | Test that distinguishes the path |
| --- | --- | --- | --- |
| +0x2F8 | 4 bytes | J12-24315 | Reject zero and a key present only at position four. |
| +0x2FC | 20 unsigned halfwords | J12-24318 | Place a key with both bytes set in slots zero through twenty. Only the first twenty match. Zero never matches. |
| +0x324 | 20 bytes | J12-19306, J12-24316 | Pair each tag with the same index in the halfword list. The first matching tag returns the low byte of its halfword. Zero can also mean a miss. |

A query uses R0 for the actor and R1 for the key. The two tag readers agree even on duplicate tags. Their callers separate them. Calls from J12-20232 and J12-20233 land at the first copy. A call from J12-19609 lands at the other. A different small entry, J12-24317, falls into the halfword search. See the [listing discrepancies](../operations/stock-discrepancies.md) before assigning a callback.

## Reproduce the actor tests

Use the three private update programs identified in [targets](../../../catalog/targets.json), a [local configuration](../../../docs/rebuilding.md), Python 3.12 and Unicorn 2.1.4. The first command checks the public ledger. The second also runs the guest code.

```sh
python -B knowledge-base/tools/actor_probes.py
python -B knowledge-base/tools/actor_probes.py --config LOCAL-CONFIG
```

The [runner](../../tools/actor_probes.py) reads bounded stretches from the Japanese inventory. It searches the three texts again, leaves direct call destinations out of the byte comparison, resolves duplicates with callers and follows direct calls for helpers with regional offsets. It checks the new locations and counts against [hunter-replay.tsv](../../objects/hunter-replay.tsv) only after replay. Each region has 20 entry tests and 1,544 launches with synthetic memory. Nested calls do not count as additional launches. The short J12-19525 route has two caller checks and a different result from the adjacent entry under the same S0 and R1.

See [HSF001–006 and HSF021–031](findings.tsv), [widths and region offsets](../../fields/hunter-values.tsv), [HP and stamina](gauges.md) and [guard and item checks](guard-and-item.md). Each access is scoped to this caller and object lifetime. Reacquire body, work and session on character or scene change.
