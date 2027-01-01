# Material color selectors and overrides

Check which copy receives a change, how the next selector is decoded and when a later write can replace the value.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Decode the second program pass](selectors.md) | `COF023` Map a source token to four bits | 13 |
| [Check the two copies made during program refresh](overrides.md) | `COF001` Copy and update selected program state | 22 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/combiner.tsv) · [field widths and region offsets](../../fields/combiner-values.tsv)

[Offline checks](../../tools/README.md) · [`combiner_probes.py`](../../tools/combiner_probes.py) · [`draw_probes.py`](../../tools/draw_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
