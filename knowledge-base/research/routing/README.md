# Script priority, action changes and HP bands

First trace the cursor. Check the actual action, applied scale and threshold separately before assigning a behavior.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [The first available program and the next cursor](programs.md) | `RTF001` Step the normal cursor or yield to a delay | 19 |
| [From requested action to published pair](publish.md) | `RTF009` Validate and publish the action pair and dependent state | 20 |
| [Which percentage is selected?](weights.md) | `RTF012` Select a percentage by weighted remainder | 6 |
| [Two bounded gauge paths](gauges.md) | `RTF014` Set a constrained monster mode and seed its scalar | 25 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/routing.tsv) · [field widths and region offsets](../../fields/routing-values.tsv)

[Offline checks](../../tools/README.md) · [`routing_probes.py`](../../tools/routing_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
