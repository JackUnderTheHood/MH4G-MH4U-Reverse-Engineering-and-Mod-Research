# Equipment assignment, preview and dyes

Resolve the slot, sex and pending equipment first. Then compare the model and material chosen for a preview with those on the saved item.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which equipment slot changes?](assignment.md) | `APF001` Assign a box index and report a weapon group change | 6 |
| [Pending equipment and the model change mask](pending.md) | `APF007` Queue armor data and reconcile the pending model bit | 16 |
| [Register a model and update its visibility bits](models.md) | `APF016` Read a model key through the actor and manager | 18 |
| [From a saved swatch to a material call](dyes.md) | `APF010` Read the armor swatch and select a pigment mode | 15 |
| [A matched material can still receive no parameter](parameters.md) | `APF022` Mark an attached part and its parent chain | 17 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/apparel.tsv) · [field widths and region offsets](../../fields/apparel-values.tsv)

[Offline checks](../../tools/README.md) · [`apparel_probes.py`](../../tools/apparel_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
