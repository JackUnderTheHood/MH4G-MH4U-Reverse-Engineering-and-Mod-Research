# Owner tint and particle lifetime

Compare a stored color with the callback that actually reads it. Follow both banks, the two chains and the count after a failed scalar update.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Where the model defaults come from](defaults.md) | `TIF001` Reset a generator and select the owner color mode | 23 |
| [Which tint reaches a model](callback.md) | `TIF007` Sample three floating color values or a fallback | 16 |
| [Visits, removals and the last tint](update.md) | `TIF009` Reset the visit count and dispatch particle preparation | 7 |
| [Particle lifetime and list membership](lists.md) | `TIF011` Clear particle activity and conditionally release its handle | 9 |
| [How the motion pass changes the two positions](positions.md) | `TIF013` Swap bank selectors and advance particle age | 11 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/tints.tsv) · [field widths and region offsets](../../fields/tints-values.tsv)

[Offline checks](../../tools/README.md) · [`tints_probes.py`](../../tools/tints_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`particles_probes.py`](../../tools/particles_probes.py) · [`generator_probes.py`](../../tools/generator_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
