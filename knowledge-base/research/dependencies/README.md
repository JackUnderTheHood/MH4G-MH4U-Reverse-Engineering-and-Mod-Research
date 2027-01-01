# Effect directories and missing resources

Verify the member index before counting effects. A valid directory can still refer to a missing dependency.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [EFL directory and live dependency rows](members.md) | `EDF001` Resolve EFL row and tail dependencies | 20 |
| [What a missing dependency looks like](lookups.md) | `EDF006` Resolve optional strip and child effect names | 13 |
| [Counting effect resources across regions](coverage.md) | `EDF034` Repeated packing accounts for the different list counts | 3 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/dependencies.tsv) · [field widths and region offsets](../../fields/dependencies-values.tsv)

[Offline checks](../../tools/README.md) · [`effect_lists.py`](../../tools/effect_lists.py) · [`dependency_probes.py`](../../tools/dependency_probes.py) · [`effect_population.py`](../../tools/effect_population.py) · [`generator_probes.py`](../../tools/generator_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
