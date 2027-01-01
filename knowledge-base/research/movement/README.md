# Moving items and stamina policy

Trace a movement input and the proposed ground point, then check ownership, the stamina ceiling and item settlement in the selected build.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [From a stick sample to a position update](travel.md) | `MVF003` Install a command table and reset its working state | 34 |
| [Does the proposed step leave the ground?](floor.md) | `MVF018` Select the short drop test | 17 |
| [Is an effect still scheduled?](ownership.md) | `MVF025` Acquire a recursive owner | 11 |
| [What do 150, 200 and 360 measure?](stamina.md) | `MVF001` Select the base stamina cost of guarding | 2 |
| [What the released moving-item callbacks decide](settlement.md) | `MVF066` Actor and ledge ownership | 4 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/movement.tsv) · [field widths and region offsets](../../fields/movement-values.tsv)

[Offline checks](../../tools/README.md) · [`movement_probes.py`](../../tools/movement_probes.py) · [`movement_policy.py`](../../tools/movement_policy.py) · [`control_probes.py`](../../tools/control_probes.py) · [`latch_probes.py`](../../tools/latch_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
