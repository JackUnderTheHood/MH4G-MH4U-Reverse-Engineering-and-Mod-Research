# Text, child pools and CPU records

Check the state, workspace and leaf addresses first. Follow the requested size and actual scale into a CPU record. Verify distinct output ordinals separately.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Direct text and its two state objects](inputs.md) | `TYF001` Initialize a direct text request and update its children | 11 |
| [Which count survives a clear](children.md) | `TYF006` Resize a linked list of text children | 11 |
| [What the text interpreter saves](commands.md) | `TYF009` Interpret text commands and save or restore layout state | 7 |
| [From a paired group to a text record](drawing.md) | `TYF011` Walk a paired HUD group and emit text records | 15 |
| [Where the two glyph scale factors come from](defaults.md) | `TYF045` Zero pair | 2 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/typeset.tsv) · [field widths and region offsets](../../fields/typeset-values.tsv)

[Offline checks](../../tools/README.md) · [`typeset_probes.py`](../../tools/typeset_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`glyph_probes.py`](../../tools/glyph_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
