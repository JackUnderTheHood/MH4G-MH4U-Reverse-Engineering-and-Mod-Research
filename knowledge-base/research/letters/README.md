# Native glyph lookup, line breaks and spacing

Follow a character through the directory and its line layout. Measure spacing with the selected font and scale held fixed.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Find the row the game will use](directories.md) | `GUF001` Look up a font row or its inline default | 16 |
| [From text to a chain of leaves](lines.md) | `GUF050` Expand text into linked character leaves | 41 |
| [Measure the text the caller actually passes](spacing.md) | `GUF025` Read an indexed font slot | 12 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/letters.tsv) · [field widths and region offsets](../../fields/letters-values.tsv)

[Offline checks](../../tools/README.md) · [`glyph_probes.py`](../../tools/glyph_probes.py) · [`font_members.py`](../../tools/font_members.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
