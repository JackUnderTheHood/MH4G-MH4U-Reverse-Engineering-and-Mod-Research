# Which HP value did the tool observe?

Start with the [ten outer call sites](../../data-tables/ai/hp-paths.tsv), the [earlier phase analysis](../monsters/combat-hp.md) and VTF001–006. The three programs use the same fields in this experiment. S is the state read through actor +0xE28. Values at S+0x3E8 and S+0x3EC are signed words. The floor factor at S+0x3F8 is a single-precision float.

## Delta helper J12-16251

R0 is the actor, R1 the signed change and R2 a proposed ceiling. This is an arithmetic oracle for bounded values. It does not model overflow, infinities or invalid actor lifetimes.

| Step | Value stored at +0x3E8 | Observation |
| --- | --- | --- |
| Raw | Old HP plus R1 | A negative result is possible. |
| Bound | Zero for a negative sum. Otherwise the lesser of the sum and the greater of old HP and R2. | Lowering R2 alone cannot force the old value down. |
| Floor | Greater of the bounded value and the truncated product of the stored limit and floor factor | Convert the signed limit to a single-precision float, multiply in that precision and truncate toward zero. R0 returns this result. |

The [memory callbacks](../../tools/vitality_probes.py) see three stores even when adjacent values agree. The negative path uses the second write at entry +0x30 and the other path uses +0x40. The raw write is at +0x20 and the final one at +0x6C.

For example, use old HP 37, a change of −148, limit 101 and factor 0.125. The stores are −111, 0 and 12. The HP decrease across this helper is 25. Reporting 148 as the final loss would be wrong. The older DF052 overkill example has another floor and another event history.

## Absolute setter J12-15909

R1 supplies a requested value. A negative input writes zero directly. An input above the stored maximum writes that maximum directly. Only the remaining path compares the requested value with the scaled floor. The tests deliberately include a factor greater than one to distinguish that order. Its use in an ordinary quest is unknown.

## Stop at the correct boundary

The outer routine can call a setter after a delta. One conditional path requests one when the first helper leaves nonpositive HP. A later contribution sum can take another route. Treat a contribution, a raw store, a helper return and the HP visible after the complete event as separate measurements. A monster can also leave the roster through other causes. Read [reaction evidence](reactions.md) before labeling death or capture.
