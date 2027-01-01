# Native text records and draw requests

Check a record before comparing text spans. Then follow its state bindings, capacity and submission order.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Build and inspect one HUD record](records.md) | `DPF001` Expand a source rectangle into UV axes | 19 |
| [Why two characters can cost one span or several](spans.md) | `DPF020` Resolve the two sources and update draw bindings | 22 |
| [Identify the state a packet actually references](bindings.md) | `DPF045` Reset a frame draw context | 22 |
| [Check entry capacity and sorting](ordering.md) | `DPF070` Stably merge unsigned eight-byte entries | 10 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/drawing.tsv) · [field widths and region offsets](../../fields/drawing-values.tsv)

[Offline checks](../../tools/README.md) · [`glyph_probes.py`](../../tools/glyph_probes.py) · [`letter_probes.py`](../../tools/letter_probes.py) · [`draw_probes.py`](../../tools/draw_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
