# Hunter state, gauges and reactions

Resolve the player and body pointers before checking a field. Distinguish a value being charged from the later reaction that uses it.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which player does a helper read?](body-and-skills.md) | `HSF001` Test whether local updates apply to this actor | 15 |
| [Follow a hunter HP or stamina change into the HUD](gauges.md) | `HSF007` Check whether the manager code equals 100 | 41 |
| [From impact to a guard reaction](guard-and-item.md) | `HSF017` Compute a guard impact score | 10 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/hunters.tsv)

[Offline checks](../../tools/README.md) · [`actor_probes.py`](../../tools/actor_probes.py) · [`replay_native.py`](../../tools/replay_native.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
