# Poison, blast and repeated ticks

Start with the threshold that consumes an amount. Trace the next tick and its request separately when HP and the visible status appear to disagree.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Poison and blast buildup](thresholds.md) | `AMF001` Advance a status threshold and application count | 27 |
| [A periodic tick and a burst reach HP differently](ticks.md) | `AMF030` Reset blast buildup and advance its threshold | 13 |
| [A visual timer can fire without a damage tick](requests.md) | `AMF050` Return a remapped joint position pointer | 22 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/ailments.tsv) · [field widths and region offsets](../../fields/ailments-values.tsv)

[Offline checks](../../tools/README.md) · [`status_probes.py`](../../tools/status_probes.py) · [`enemy_damage.py`](../../tools/enemy_damage.py) · [`damage_math.py`](../../tools/damage_math.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
