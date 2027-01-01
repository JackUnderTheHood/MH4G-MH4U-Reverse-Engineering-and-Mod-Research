# HUD animation clocks, binding and property writes

Trace the sampled position and source key to a typed destination. A pending stamp alone can overstate a property change.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [The position read now and the one used next](clock.md) | `TMF001` Sample active HUD tracks and advance the clock | 7 |
| [Choose a set of targets](targets.md) | `TMF005` Locate a key interval and apply a channel sample | 11 |
| [Evaluate one track](evaluation.md) | `TMF011` Evaluate a scalar pair of layout keys | 6 |
| [Where the value lands](channels.md) | `TMF013` Write a channel to a HUD transform header | 19 |
| [Compare every direct track](population.md) | `TMF044` Predict direct key and midpoint writes | 2 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/timelines.tsv) · [field widths and region offsets](../../fields/timelines-values.tsv)

[Offline checks](../../tools/README.md) · [`timeline_probes.py`](../../tools/timeline_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`layout_sampling.py`](../../tools/layout_sampling.py) · [`panel_links.py`](../../tools/panel_links.py) · [`panel_probes.py`](../../tools/panel_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
