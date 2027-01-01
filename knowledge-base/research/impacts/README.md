# From a hit to part and HP changes

Check the target body, physical and elemental contributions, part thresholds and HP write in that order. Motion away from a contact is a separate result.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [How a monster gets a body, hitzones and HP](body-setup.md) | `IMF001` Read the primary monster body list | 46 |
| [From a physical contact to a selected column](physical.md) | `IMF070` Fetch an active zone pointer by index | 29 |
| [Element amounts and feedback calls](elements.md) | `IMF100` Adjust one nonzero element byte by condition | 21 |
| [Part countdowns, thresholds and the extra ledgers](parts.md) | `IMF150` Read the selected part response byte | 24 |
| [What does one damage number measure?](settlement.md) | `IMF130` Resolve the ordinary monster definition | 15 |
| [When a body moves a point](separation.md) | `IMF050` Offer a radius twenty separation probe | 14 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/impacts.tsv) · [field widths and region offsets](../../fields/impacts-values.tsv)

[Offline checks](../../tools/README.md) · [`setup_probes.py`](../../tools/setup_probes.py) · [`push_probes.py`](../../tools/push_probes.py) · [`hitzone_probes.py`](../../tools/hitzone_probes.py) · [`resolver_probes.py`](../../tools/resolver_probes.py) · [`damage_math.py`](../../tools/damage_math.py) · [`enemy_damage.py`](../../tools/enemy_damage.py) · [`status_probes.py`](../../tools/status_probes.py) · [`enemy_parameters.py`](../../tools/enemy_parameters.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
