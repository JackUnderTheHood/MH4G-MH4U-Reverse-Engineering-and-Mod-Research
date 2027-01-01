# From a layout file to HUD slots

Check the bank counts against the number of typed payloads. Follow links and output positions separately, then distinguish the remaining work from a visible result.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [What a HUD layout manager reserves](allocation.md) | `HPF001` Initialize a HUD layout manager | 31 |
| [Three paired streams](buffers.md) | `HPF008` Reset the HUD stream descriptor | 11 |
| [Registering and replacing a HUD owner](owners.md) | `HPF011` Create or replace a HUD owner by slot | 22 |
| [Acknowledging work and retiring links](retirement.md) | `HPF019` Retire the full HUD child chain | 8 |
| [From LYT records to a runtime tree](tree.md) | `HPF024` Start a layout group and publish its owner | 15 |
| [Checking all effective layout members](stock.md) | `HPF030` Count ordinary groups and text companions together | 10 |
| [When requested text actually gets children](expansion.md) | `HPF098` Transform header link | 1 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/hudpool.tsv) · [field widths and region offsets](../../fields/hudpool-values.tsv)

[Offline checks](../../tools/README.md) · [`hudpool_probes.py`](../../tools/hudpool_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`typeset_probes.py`](../../tools/typeset_probes.py) · [`layout_chain.py`](../../tools/layout_chain.py) · [`layout_members.py`](../../tools/layout_members.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
