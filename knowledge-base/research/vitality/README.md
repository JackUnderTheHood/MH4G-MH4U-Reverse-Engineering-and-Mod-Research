# Monster HP, statuses and reactions

Identify the denominator and final writer before interpreting a percentage. Track decay and reaction conditions separately from the displayed damage.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Two percentages for one enemy](percentages.md) | `VTF008` Check thirteen quest codes or the current quest | 12 |
| [Which HP value did the tool observe?](hp-writers.md) | `VTF001` Apply a signed HP delta with two bounds | 6 |
| [Status amounts and decay clocks](decay.md) | `VTF037` Reduce a signed status amount at timer expiry | 20 |
| [What a reaction test can prove](reactions.md) | `VTF021` Recognize a restricted action subset | 16 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/vitality.tsv) · [field widths and region offsets](../../fields/vitality-values.tsv)

[Offline checks](../../tools/README.md) · [`vitality_probes.py`](../../tools/vitality_probes.py) · [`enemy_health.py`](../../tools/enemy_health.py) · [`enemy_parameters.py`](../../tools/enemy_parameters.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
