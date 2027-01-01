# Projectile ownership and damage observation

Check who supplied the projectile and which area and seat each lookup uses. Use the fallback study for missing or conflicting ownership.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which hunter is in this area?](area.md) | `PJF001` Choose the starting area for a quest | 19 |
| [Follow a type 22 projectile](carriers.md) | `PJF020` Launch type 22 objects for a hunter or stage rule | 20 |
| [From one contact to one queued label](observer.md) | `PJF040` Replay a stock contact at the two display sites | 9 |
| [Great Desert siege ownership in v1.2.8](fallback.md) | `PJF050` Test the complete subtype byte | 4 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/projectiles.tsv) · [field widths and region offsets](../../fields/projectiles-values.tsv)

[Offline checks](../../tools/README.md) · [`siege_probes.py`](../../tools/siege_probes.py) · [`damage_policy.py`](../../tools/damage_policy.py) · [`linked_model.py`](../../tools/linked_model.py) · [`resolver_probes.py`](../../tools/resolver_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
